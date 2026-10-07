# Photographic input stress check — 2026-09-25

Fixed known synthetic intrinsics: PINHOLE 640, 640, 480, 360. Same commands/settings
for every scenario, no parameter tuning, sparse-only, no app database writes.

| Input | Photos | Registered cameras | Sparse points | Outcome |
|---|---:|---:|---:|---|
| Original photo 01 | 1 | 0 | 0 | UNKNOWN: no sparse model |
| Original photos 01–02 | 2 | 0 | 0 | UNKNOWN: mapper could not initialize a valid pair |
| Original photos 01–05 | 5 | 5 | 737 | ESTIMATED reconstruction |
| Same five, brightness multiplied by 0.15 | 5 | 5 | 53 | ESTIMATED; substantially reduced support |
| Same five, central 50% × 50% pixel region masked | 5 | 5 | 370 | ESTIMATED; reduced support |
| Wider viewpoints 01, 05, 09, 13, 16 | 5 | 4 | 156 | ESTIMATED; one input unregistered |

All source-image SHA-256 checks remained unchanged. Raw command arrays, exit codes,
elapsed times, hashes and logs: `demo/validation/input-matrix-20260925/report.json`
and each scenario's directory.

Reproduce with a **new output directory**:

```text
python -m demo.benchmark_input_conditions --output NEW_DIRECTORY --intrinsics 640 640 480 360 --timeout 120
```

These are synthetic raster perturbations, not a physical lighting/occlusion study.
The mask can introduce artificial edges; darkening does not simulate sensor noise.
This does not measure YOLO accuracy, dense coverage, or object-position accuracy.
No calibrated reconstruction-confidence probability is available. Point count is
not an accuracy score. One failed two-photo example does not prove all two-photo
reconstructions fail. Ground truth was never substituted for failed geometry.
