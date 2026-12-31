# Physics — bbox3d measured (2026-12-31, VM 4 cores)

500 boxes, 600 steps @ 60 Hz, 4 substeps, single thread.
Demo: atrium-work/physics/demo (bbox3d v0.2.4 via blood pkg).

| build | mean step | p95 step | binary | AVX ymm instrs | checksum |
|---|---|---|---|---|---|
| default | 0.072 ms | 0.464 ms | 1.15 MB | 25,877 | 3751100 |
| BLOOD_CPU=generic | 0.235 ms | 1.773 ms | 1.50 MB | 0 | 3751100 |

Generic build is bit-identical and AVX-free: FX-6300 floor holds,
~3.3x slower step. Build time ~32-37 s cold for the demo.
