<p align="center">
  <picture>
    <source media="(prefers-reduced-motion: reduce)" srcset="assets/hero-static.png">
    <img src="assets/hero.webp" width="100%" alt="Helios FlightTwin — Pure Helios telemetry, SI units, 3D/FFT visuals, WASM32 parity, and sealed Landlock/seccomp confinement">
  </picture>
</p>

<h1 align="center">Helios FlightTwin</h1>

<p align="center">
  <strong>A reproducible, zero-C-dependency telemetry &amp; physics digital twin built with <a href="https://github.com/cmarin78/helios-lang">Helios v4.13.1</a>.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Helios-v4.13.1-0f172a?style=flat-square" alt="Helios v4.13.1">
  <img src="https://img.shields.io/badge/C_deps-0-16a34a?style=flat-square" alt="0 C deps">
  <img src="https://img.shields.io/badge/binary-570_KB_sealed-fbbf24?style=flat-square" alt="570 KB sealed binary">
  <img src="https://img.shields.io/badge/WASM32_parity-SHA--256_identical-7c3aed?style=flat-square" alt="WASM32 parity">
  <img src="https://img.shields.io/badge/sandbox-Landlock_%2B_seccomp--BPF-2563eb?style=flat-square" alt="Landlock and seccomp-BPF">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-334155?style=flat-square" alt="MIT License"></a>
</p>

**Helios FlightTwin** ingests **500,000 rows** of Apache Parquet flight telemetry (`10` snappy row groups), enforces physical **SI units at compile time**, runs 1D Kalman filtering and 500 Hz FFT spectral analysis, renders native **3D trajectory + spectrogram SVGs**, verifies **byte-identical Native vs WASM32 parity**, and executes inside a **kernel-sealed Landlock + `seccomp-BPF` sandbox** emitting a verifiable **BLAKE3 receipt** — all in a **`570 KB`** self-contained binary with zero external C or Python dependencies.

---

## La idea en 30 segundos

<p align="center">
  <img src="assets/explainer-30s.svg" width="100%" alt="The idea in 30 seconds: Single .hl source -> Compile checks -> Dual targets -> Proof and Jail">
</p>

---

## Salida visual generada nativamente por Helios

<table>
<tr>
<td width="50%"><img src="assets/flight_3d.svg" width="100%" alt="Helios FlightTwin 3D Kalman Trajectory SVG"></td>
<td width="50%"><img src="assets/flight_spectrogram.svg" width="100%" alt="Helios FlightTwin 500 Hz Vibration Spectrogram SVG"></td>
</tr>
</table>

*Ambos gráficos se generan directamente desde [`src/flight_twin.hl`](src/flight_twin.hl) sin librerías externas (`std::signal::to_svg_spectrogram` + proyección 3D isométrica pura en Helios).*

---

## Cómo se mide (Resultados empíricos en la misma máquina)

<p align="center">
  <img src="assets/bench-comparison.svg" width="100%" alt="Empirical Benchmark Comparison: Helios v4.13.1 vs Python + PyArrow 26">
</p>

Medición reproducible con `/usr/bin/time -v` sobre `data/telemetry.parquet` (`500,000` filas, `21.38 MB`, `10` row groups) ejecutando `./scripts/verify_all.sh`:

| Métrica | **Helios `v4.13.1` (Sealed)** | Python 3 + PyArrow `26.0.1` | Notas honestas |
|---|---:|---:|---|
| **Wall Time** | `0.22 s` | **`0.07 s`** | PyArrow usa kernel C++ SIMD en `pc.sum`; Helios ejecuta todo el pipeline (`Parquet` + `Kalman` + `3D SVG` + `Spectrogram` + `Landlock/seccomp`) |
| **Max RSS** | `78.5 MB` | `78.1 MB` | Medido con `/usr/bin/time -v` en el mismo host |
| **Artefacto desplegable** | **`570 KB`** (binario único) | Runtime Python + PyArrow (`150+ MB`) | Helios no requiere intérprete ni dependencias C externas |
| **Confinamiento kernel** | **Landlock + `seccomp-BPF`** | Sin sandbox nativo | `--seal --capabilities` bloquea escrituras fuera de `assets/` |

---

## Demo de unidades SI, paridad WASM32 y jaula sellada

- **Unidades SI en compilación ([`src/si_mismatch_demo.hl`](src/si_mismatch_demo.hl)):** sumar `Real<meter> + Real<second>` falla en `helios check`:
  ```text
  error: `+` requires identical units, found `Real<length>` and `Real<time>`
  ```
- **Paridad bit-idéntica Native vs WASM32 ([`src/flight_parity.hl`](src/flight_parity.hl)):**
  ```text
  df10f6d7edf948d3d1b833882f1c37ad404413cb71c56d757b733b510a2dca82  (native)
  df10f6d7edf948d3d1b833882f1c37ad404413cb71c56d757b733b510a2dca82  (wasm32)
  ```
- **Jaula sellada sin `panic` ([`src/flight_twin.hl`](src/flight_twin.hl)):** al intentar escribir `/tmp/helios_escape_probe.txt` fuera de `landlock_paths`:
  ```text
  SUMMARY:rows=500000|groups=10|mean_alt=1221.1162168835942|si_check=1260|jail=DENIED_CLEANLY (cannot write file)
  RECEIPT_BLAKE3:8b05f192e25047137f29bdf03c840be4e22f008a6a790dd3fc6aa4b624e6236d
  ```

---

## Reproducir en local

Requiere `helios v4.13.1` en `PATH` y `python3` con `pyarrow` + `pillow` + `ffmpeg` (para regenerar el dataset y los visuales):

```bash
git clone https://github.com/cmarin78/helios-flight-twin.git
cd helios-flight-twin
./scripts/verify_all.sh
```

`verify_all.sh` regenera `data/telemetry.parquet`, valida el rechazo SI, verifica la paridad `native == wasm32`, compila `./build/flight_twin` sellado con `--capabilities`, corre los benchmarks empíricos y regenera `assets/bench-comparison.svg`, `assets/explainer-30s.svg`, `assets/hero.webp` y `assets/hero-static.png`.
