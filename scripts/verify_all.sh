#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
mkdir -p build assets data

echo "[1/5] Generating 500k-row Apache Parquet telemetry..."
python3 scripts/gen_telemetry.py

echo "[2/5] Verifying compile-time SI unit mismatch rejection..."
if helios check src/si_mismatch_demo.hl >/dev/null 2>&1; then
  echo "ERROR: si_mismatch_demo.hl unexpectedly compiled" >&2
  exit 1
fi
echo "OK: SI unit mismatch caught at compile time."

echo "[3/5] Verifying Native vs WASM32 byte-identical parity..."
helios run src/flight_parity.hl > build/parity_native.txt
helios run --target wasm32 src/flight_parity.hl > build/parity_wasm32.txt
diff -u build/parity_native.txt build/parity_wasm32.txt
PARITY_SHA=$(sha256sum build/parity_native.txt | awk '{print $1}')
echo "OK: Native == WASM32 SHA-256 = $PARITY_SHA"

echo "[4/5] Building sealed FlightTwin binary (--opt-speed --seal --capabilities)..."
cat <<EOF > build/capabilities.json
{
  "effects": ["fs"],
  "max_arena_mb": 128,
  "landlock_paths": [
    "$ROOT/data",
    "$ROOT/assets"
  ]
}
EOF
helios build --opt-speed --seal --capabilities build/capabilities.json src/flight_twin.hl -o build/flight_twin

echo "[5/5] Running empirical benchmarks (Helios vs Python + PyArrow)..."
python3 - <<'PYEOF'
import json, os, re, subprocess

def measure(cmd):
    proc = subprocess.run(["/usr/bin/time", "-v"] + cmd, capture_output=True, text=True, check=True)
    combined = proc.stdout + "\n" + proc.stderr
    m_time = re.search(r"Elapsed \(wall clock\) time.*:\s*(?:(\d+):)?(\d+):([\d.]+)|Elapsed \(wall clock\) time.*:\s*(\d+):([\d.]+)", combined)
    if m_time:
        groups = [g for g in m_time.groups() if g is not None]
        wall_s = float(groups[-2]) * 60.0 + float(groups[-1]) if len(groups) == 2 else float(groups[0]) * 3600 + float(groups[1]) * 60 + float(groups[2])
    else:
        wall_s = 0.0
    m_rss = re.search(r"Maximum resident set size \(kbytes\):\s*(\d+)", combined)
    rss_kb = int(m_rss.group(1)) if m_rss else 0
    return wall_s, rss_kb, proc.stdout.strip()

h_wall, h_rss_kb, h_out = measure(["./build/flight_twin"])
p_wall, p_rss_kb, p_out = measure(["python3", "benchmarks/bench_python.py"])
bin_kb = os.path.getsize("build/flight_twin") / 1024.0

results = {
    "helios": {"wall_s": round(h_wall, 3), "max_rss_mb": round(h_rss_kb / 1024.0, 2), "binary_kb": round(bin_kb, 1), "output": h_out},
    "python_pyarrow": {"wall_s": round(p_wall, 3), "max_rss_mb": round(p_rss_kb / 1024.0, 2), "output": p_out},
}
with open("build/bench_results.json", "w") as f:
    json.dump(results, f, indent=2)
print(json.dumps(results, indent=2))
PYEOF

python3 scripts/render_visuals.py
rm -f /tmp/ft_*.png
echo "ALL GATES PASSED."
