#!/usr/bin/env python3
"""Apples-to-apples Python + PyArrow baseline for FlightTwin (Parquet + Kalman + FFT + 2 SVGs)."""
import cmath
import hashlib
import math
import os
import pyarrow.compute as pc
import pyarrow.parquet as pq

ROOT = os.path.join(os.path.dirname(__file__), "..")
PARQUET_PATH = os.path.join(ROOT, "data", "telemetry.parquet")
OUT_DIR = os.path.join(ROOT, "build")
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Columnar Parquet ingestion (500,000 rows across 10 row groups)
pf = pq.ParquetFile(PARQUET_PATH)
total_rows = 0
sum_alt = 0.0
alt_samples = []
vib_samples = []

for g in range(pf.num_row_groups):
    tbl = pf.read_row_group(g, columns=["alt_m", "vib_g"])
    total_rows += tbl.num_rows
    sum_alt += pc.sum(tbl["alt_m"]).as_py()
    if g == 0:
        alt_samples = tbl["alt_m"].slice(0, 256).to_pylist()
        vib_samples = tbl["vib_g"].slice(0, 256).to_pylist()

mean_alt = sum_alt / total_rows

# 2. 1D Kalman filter
x, p, q, r = 1200.0, 1.0, 0.02, 0.4
filtered_alt = []
for z in alt_samples:
    p = p + q
    k = p / (p + r)
    x = x + k * (z - x)
    p = (1.0 - k) * p
    filtered_alt.append(x)

# 3. STFT Spectrogram (64-sample window, hop 16)
win, hop = 64, 16
hann = [0.5 * (1.0 - math.cos(2.0 * math.pi * i / (win - 1))) for i in range(win)]
frames = []
for start in range(0, len(vib_samples) - win + 1, hop):
    seg = [vib_samples[start + i] * hann[i] for i in range(win)]
    # DFT magnitudes for positive bins
    mags = []
    for k in range(win // 2):
        s = sum(seg[n] * cmath.exp(-2j * math.pi * k * n / win) for n in range(win))
        mags.append(abs(s))
    frames.append(mags)

# 4. Render equivalent 2 SVGs (Spectrogram + 3D Trajectory)
spec_lines = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 400" width="720" height="400">',
    '<rect width="720" height="400" fill="#0d1117"/>',
]
cw = 680.0 / max(1, len(frames))
ch = 340.0 / (win // 2)
for fi, mags in enumerate(frames):
    for bi, mag in enumerate(mags):
        v = min(255, int(mag * 14))
        spec_lines.append(
            f'<rect x="{20 + fi * cw:.1f}" y="{360 - (bi + 1) * ch:.1f}" '
            f'width="{cw:.1f}" height="{ch:.1f}" fill="rgb({v // 3},{v},{180})"/>'
        )
spec_lines.append("</svg>")
with open(os.path.join(OUT_DIR, "py_spectrogram.svg"), "w") as f:
    f.write("\n".join(spec_lines))

traj_lines = [
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 400" width="720" height="400">',
    '<rect width="720" height="400" fill="#0d1117"/>',
]
px = py = 0.0
n_pts = len(filtered_alt)
for idx, alt_val in enumerate(filtered_alt):
    frac = idx / (n_pts - 1)
    t = frac * 18.8495
    rad = 2.6 - frac * 0.7
    x3, y3 = rad * math.cos(t), rad * math.sin(t)
    z3 = -1.2 + frac * 2.5 + (alt_val - 1200.0) * 0.08
    xr, yr = x3 * 0.866 - y3 * 0.5, x3 * 0.5 + y3 * 0.866
    y2, z2 = yr * 0.82 - z3 * 0.57, yr * 0.57 + z3 * 0.82
    sc = 360.0 / (9.5 + y2)
    sx, sy = 360.0 + xr * sc, 215.0 - z2 * sc
    if idx > 0:
        traj_lines.append(f'<line x1="{px:.2f}" y1="{py:.2f}" x2="{sx:.2f}" y2="{sy:.2f}" stroke="#38bdf8" stroke-width="2"/>')
    px, py = sx, sy
traj_lines.append("</svg>")
with open(os.path.join(OUT_DIR, "py_flight_3d.svg"), "w") as f:
    f.write("\n".join(traj_lines))

payload = f"rows={total_rows}|mean_alt={mean_alt:.6f}|kalman_last={x:.6f}|frames={len(frames)}"
digest = hashlib.sha256(payload.encode()).hexdigest()
print(f"PYTHON_SUMMARY:{payload}|sha256={digest[:16]}")
