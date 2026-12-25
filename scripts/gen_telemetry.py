#!/usr/bin/env python3
"""Generate deterministic Apache Parquet flight telemetry for Helios FlightTwin."""
import math
import os
import pyarrow as pa
import pyarrow.parquet as pq

OUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "telemetry.parquet")
ROWS_PER_GROUP = 50_000
NUM_GROUPS = 10  # 500,000 rows total

schema = pa.schema([
    ("t_sec", pa.float64()),
    ("alt_m", pa.float64()),
    ("vel_mps", pa.float64()),
    ("pitch_rad", pa.float64()),
    ("vib_g", pa.float64()),
])

os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
with pq.ParquetWriter(OUT_PATH, schema, compression="snappy") as writer:
    for g in range(NUM_GROUPS):
        base = g * ROWS_PER_GROUP
        t_sec = []
        alt_m = []
        vel_mps = []
        pitch_rad = []
        vib_g = []
        for i in range(ROWS_PER_GROUP):
            idx = base + i
            t = idx * 0.002  # 500 Hz sampling
            # Deterministic trajectory + realistic sensor ripple
            alt = 1200.0 + 180.0 * math.sin(t * 0.015) + 0.8 * math.sin(t * 17.0)
            vel = 240.0 + 18.0 * math.cos(t * 0.02)
            pitch = 0.08 * math.sin(t * 0.05)
            vib = 0.65 * math.sin(2.0 * math.pi * 42.0 * t) + 0.35 * math.sin(2.0 * math.pi * 115.0 * t)
            t_sec.append(t)
            alt_m.append(alt)
            vel_mps.append(vel)
            pitch_rad.append(pitch)
            vib_g.append(vib)
        table = pa.table(
            {"t_sec": t_sec, "alt_m": alt_m, "vel_mps": vel_mps, "pitch_rad": pitch_rad, "vib_g": vib_g},
            schema=schema,
        )
        writer.write_table(table)

size_mb = os.path.getsize(OUT_PATH) / (1024 * 1024)
print(f"Generated {OUT_PATH}: {NUM_GROUPS * ROWS_PER_GROUP:,} rows across {NUM_GROUPS} row groups ({size_mb:.2f} MB)")
