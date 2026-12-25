#!/usr/bin/env python3
"""Equivalent Python + PyArrow baseline for empirical FlightTwin comparison."""
import hashlib
import math
import os
import pyarrow.compute as pc
import pyarrow.parquet as pq

PARQUET_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "telemetry.parquet")

pf = pq.ParquetFile(PARQUET_PATH)
total_rows = 0
sum_alt = 0.0
alt_samples = []

for g in range(pf.num_row_groups):
    tbl = pf.read_row_group(g, columns=["alt_m"])
    total_rows += tbl.num_rows
    sum_alt += pc.sum(tbl["alt_m"]).as_py()
    if g == 0:
        alt_samples = tbl["alt_m"].slice(0, 256).to_pylist()

mean_alt = sum_alt / total_rows

# Equivalent 1D Kalman filter
x, p, q, r = 1200.0, 1.0, 0.02, 0.4
for z in alt_samples:
    p = p + q
    k = p / (p + r)
    x = x + k * (z - x)
    p = (1.0 - k) * p

payload = f"rows={total_rows}|mean_alt={mean_alt:.6f}|kalman_last={x:.6f}"
digest = hashlib.sha256(payload.encode()).hexdigest()
print(f"PYTHON_SUMMARY:{payload}|sha256={digest[:16]}")
