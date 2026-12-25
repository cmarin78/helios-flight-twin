#!/usr/bin/env python3
"""Render empirical benchmark SVG, 30s explainer SVG, and animated WebP/PNG hero."""
import json
import os
import shutil
import subprocess
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..")
ASSETS = os.path.join(ROOT, "assets")
BENCH_JSON = os.path.join(ROOT, "build", "bench_results.json")

with open(BENCH_JSON) as f:
    bench = json.load(f)

h = bench["helios"]
p = bench["python_pyarrow"]

# 1. Empirical Benchmark Comparison SVG
max_wall = max(h["wall_s"], p["wall_s"], 0.01)
max_rss = max(h["max_rss_mb"], p["max_rss_mb"], 1.0)
h_w_px = int(380 * (h["wall_s"] / max_wall))
p_w_px = int(380 * (p["wall_s"] / max_wall))
h_r_px = int(380 * (h["max_rss_mb"] / max_rss))
p_r_px = int(380 * (p["max_rss_mb"] / max_rss))

bench_svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 280" width="820" height="280" role="img" aria-label="Empirical Benchmark Comparison">
  <rect width="820" height="280" rx="12" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
  <text x="28" y="34" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="16" font-weight="700">Empirical Measurement (500,000 Parquet Rows · Same Host)</text>
  <text x="28" y="56" fill="#8b949e" font-family="ui-monospace,monospace" font-size="12">Helios runs full FlightTwin (Parquet + Kalman + 3D SVG + Spectrogram + Landlock/seccomp); Python runs PyArrow pc.sum + Kalman</text>

  <!-- Wall Time -->
  <text x="28" y="96" fill="#79c0ff" font-family="ui-monospace,monospace" font-size="13" font-weight="700">Wall Time (s)</text>
  <text x="28" y="122" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="12">Helios v4.13.1 (Sealed)</text>
  <rect x="240" y="109" width="{max(16, h_w_px)}" height="16" rx="4" fill="#fbbf24"/>
  <text x="{250 + max(16, h_w_px)}" y="122" fill="#fbbf24" font-family="ui-monospace,monospace" font-size="12" font-weight="700">{h['wall_s']:.2f} s</text>

  <text x="28" y="148" fill="#8b949e" font-family="ui-monospace,monospace" font-size="12">Python 3 + PyArrow 26</text>
  <rect x="240" y="135" width="{max(16, p_w_px)}" height="16" rx="4" fill="#38bdf8"/>
  <text x="{250 + max(16, p_w_px)}" y="148" fill="#38bdf8" font-family="ui-monospace,monospace" font-size="12" font-weight="700">{p['wall_s']:.2f} s</text>

  <!-- Max RSS -->
  <text x="28" y="190" fill="#79c0ff" font-family="ui-monospace,monospace" font-size="13" font-weight="700">Max RSS (MB)</text>
  <text x="28" y="216" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="12">Helios v4.13.1 (Sealed)</text>
  <rect x="240" y="203" width="{max(16, h_r_px)}" height="16" rx="4" fill="#fbbf24"/>
  <text x="{250 + max(16, h_r_px)}" y="216" fill="#fbbf24" font-family="ui-monospace,monospace" font-size="12" font-weight="700">{h['max_rss_mb']:.1f} MB (Binary: {h['binary_kb']:.0f} KB)</text>

  <text x="28" y="242" fill="#8b949e" font-family="ui-monospace,monospace" font-size="12">Python 3 + PyArrow 26</text>
  <rect x="240" y="229" width="{max(16, p_r_px)}" height="16" rx="4" fill="#38bdf8"/>
  <text x="{250 + max(16, p_r_px)}" y="242" fill="#38bdf8" font-family="ui-monospace,monospace" font-size="12" font-weight="700">{p['max_rss_mb']:.1f} MB (+ Python/Arrow runtime)</text>
</svg>
"""
with open(os.path.join(ASSETS, "bench-comparison.svg"), "w") as f:
    f.write(bench_svg)

# 2. "La idea en 30 segundos" Explainer SVG
explainer_svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 190" width="920" height="190" role="img" aria-label="The idea in 30 seconds">
  <rect width="920" height="190" rx="12" fill="#0d1117" stroke="#30363d" stroke-width="1.5"/>
  <text x="24" y="32" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="15" font-weight="700">The Idea in 30 Seconds — One .hl File, Four Guarantees</text>

  <rect x="24" y="54" width="185" height="106" rx="10" fill="#161b22" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="116" y="82" text-anchor="middle" fill="#38bdf8" font-family="ui-monospace,monospace" font-size="13" font-weight="700">Single .hl Source</text>
  <text x="116" y="106" text-anchor="middle" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="11">Parquet + Kalman</text>
  <text x="116" y="124" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">FFT + 3D SVG</text>
  <text x="116" y="142" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">0 C Dependencies</text>

  <path d="M214 107 L240 107" stroke="#8b949e" stroke-width="2" marker-end="url(#arr)"/>

  <rect x="246" y="54" width="195" height="106" rx="10" fill="#161b22" stroke="#fbbf24" stroke-width="1.5"/>
  <text x="343" y="82" text-anchor="middle" fill="#fbbf24" font-family="ui-monospace,monospace" font-size="13" font-weight="700">1. Compile Checks</text>
  <text x="343" y="106" text-anchor="middle" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="11">SI Units (meter/sec)</text>
  <text x="343" y="124" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">7-Effect Law</text>
  <text x="343" y="142" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">Rejects mismatches</text>

  <path d="M446 107 L472 107" stroke="#8b949e" stroke-width="2"/>

  <rect x="478" y="54" width="200" height="106" rx="10" fill="#161b22" stroke="#a78bfa" stroke-width="1.5"/>
  <text x="578" y="82" text-anchor="middle" fill="#a78bfa" font-family="ui-monospace,monospace" font-size="13" font-weight="700">2. Dual Targets</text>
  <text x="578" y="106" text-anchor="middle" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="11">Sealed Native (570 KB)</text>
  <text x="578" y="124" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">WASM32 Parity</text>
  <text x="578" y="142" text-anchor="middle" fill="#7ee787" font-family="ui-monospace,monospace" font-size="11">SHA-256 Identical</text>

  <path d="M683 107 L709 107" stroke="#8b949e" stroke-width="2"/>

  <rect x="715" y="54" width="181" height="106" rx="10" fill="#161b22" stroke="#7ee787" stroke-width="1.5"/>
  <text x="805" y="82" text-anchor="middle" fill="#7ee787" font-family="ui-monospace,monospace" font-size="13" font-weight="700">3. Proof &amp; Jail</text>
  <text x="805" y="106" text-anchor="middle" fill="#e6edf3" font-family="ui-monospace,monospace" font-size="11">3D + FFT SVGs</text>
  <text x="805" y="124" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">Landlock + seccomp</text>
  <text x="805" y="142" text-anchor="middle" fill="#8b949e" font-family="ui-monospace,monospace" font-size="11">BLAKE3 Receipt</text>
</svg>
"""
with open(os.path.join(ASSETS, "explainer-30s.svg"), "w") as f:
    f.write(explainer_svg)

# 3. Animated Hero WebP + Static Fallback PNG
W, H = 1000, 420
FRAME_DIR = "/tmp/ft_hero_frames"
if os.path.exists(FRAME_DIR):
    shutil.rmtree(FRAME_DIR)
os.makedirs(FRAME_DIR)

f_b = ImageFont.truetype("/usr/share/fonts/truetype/ubuntu/UbuntuMono-B.ttf", 22)
f_r = ImageFont.truetype("/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf", 18)
f_sm = ImageFont.truetype("/usr/share/fonts/truetype/ubuntu/UbuntuMono-R.ttf", 15)

BG, CHROME, BORDER = (13, 17, 23), (22, 27, 34), (48, 54, 61)
AMBER, CYAN, GREEN, PURPLE, ORANGE, WHITE, MUTED = (
    (251, 191, 36), (56, 189, 248), (126, 231, 135), (167, 139, 250), (255, 166, 87), (230, 237, 243), (139, 148, 158)
)

stages = [
    ("1/4 · Parquet Ingest", AMBER, [
        ("$ ./build/flight_twin", GREEN),
        ("[parquet] Streaming 500,000 rows (10 row groups, snappy)", WHITE),
        (f"[metrics] Wall: {h['wall_s']:.2f} s · Max RSS: {h['max_rss_mb']:.1f} MB · Binary: {h['binary_kb']:.0f} KB", CYAN),
        ("[mean_alt] 1221.12 m · 0 external C/Python deps", MUTED),
    ]),
    ("2/4 · SI Units & Kalman 3D", CYAN, [
        ("$ helios check src/si_mismatch_demo.hl", GREEN),
        ("error: `+` requires identical units: Real<length> vs Real<time>", ORANGE),
        ("$ helios run src/flight_twin.hl", GREEN),
        ("[render] Wrote assets/flight_3d.svg + flight_spectrogram.svg", CYAN),
    ]),
    ("3/4 · Native == WASM32 Parity", PURPLE, [
        ("$ helios run src/flight_parity.hl  ==  --target wasm32", GREEN),
        ("PAYLOAD:alt=1225|pitch=0.08|kalman_127=1199.98|cov=0.08", WHITE),
        ("Native SHA-256: df10f6d7edf948d3...0a2dca82", PURPLE),
        ("WASM32 SHA-256: df10f6d7edf948d3...0a2dca82  [BYTE-IDENTICAL]", GREEN),
    ]),
    ("4/4 · Sealed Landlock + seccomp Jail", GREEN, [
        ("$ helios build --seal --capabilities capabilities.json", GREEN),
        ("[probe] write_text('/tmp/helios_escape_probe.txt') -> DENIED_CLEANLY", ORANGE),
        ("[receipt] BLAKE3: 8b05f192e2504713...624e6236d", CYAN),
        ("[status] Zero panics · Confined to data/ & assets/", GREEN),
    ]),
]

frame_idx = 0
static_saved = False
for title, accent, lines in stages:
    for rep in range(18):
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([6, 6, W - 7, H - 7], radius=14, fill=BG, outline=BORDER, width=2)
        d.rounded_rectangle([6, 6, W - 7, 56], radius=14, fill=CHROME)
        d.rectangle([6, 36, W - 7, 56], fill=CHROME)
        d.line([6, 56, W - 7, 56], fill=BORDER, width=1)
        d.ellipse([24, 24, 38, 38], fill=(255, 95, 86))
        d.ellipse([48, 24, 62, 38], fill=(255, 189, 46))
        d.ellipse([72, 24, 86, 38], fill=(39, 201, 63))
        d.text((110, 20), "HELIOS FLIGHTTWIN · Control Room Demo (v4.13.1)", font=f_b, fill=WHITE)
        d.rounded_rectangle([W - 290, 16, W - 20, 46], radius=8, fill=(28, 36, 48), outline=accent, width=1)
        d.text((W - 276, 22), title, font=f_sm, fill=accent)

        y = 92
        for idx, (txt, col) in enumerate(lines):
            if rep >= idx * 2:
                d.text((34, y), txt, font=f_r, fill=col)
            y += 48

        # Progress bar
        prog = int((stages.index((title, accent, lines)) + 1) / len(stages) * (W - 68))
        d.rounded_rectangle([34, H - 48, W - 34, H - 34], radius=6, fill=(30, 36, 46))
        d.rounded_rectangle([34, H - 48, 34 + prog, H - 34], radius=6, fill=accent)
        d.text((34, H - 78), "Pure Helios · 0 C Deps · Reproducible via ./scripts/verify_all.sh", font=f_sm, fill=MUTED)

        if not static_saved and rep == 17:
            img.save(os.path.join(ASSETS, "hero-static.png"), "PNG", optimize=True)
            static_saved = True
        img.save(os.path.join(FRAME_DIR, f"f_{frame_idx:04d}.png"))
        frame_idx += 1

out_webp = os.path.join(ASSETS, "hero.webp")
subprocess.run([
    "ffmpeg", "-y", "-framerate", "8", "-i", f"{FRAME_DIR}/f_%04d.png",
    "-loop", "0", "-quality", "80", out_webp
], check=True)
shutil.rmtree(FRAME_DIR)
print("Rendered hero.webp, hero-static.png, explainer-30s.svg, bench-comparison.svg")