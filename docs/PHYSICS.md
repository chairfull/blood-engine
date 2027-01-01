# Physics — bbox3d measured (2026-12-31, VM 4 cores)

500 boxes, 600 steps @ 60 Hz, 4 substeps, single thread.
Demo: atrium-work/physics/demo (bbox3d v0.2.4 via blood pkg).

| build | mean step | p95 step | binary | AVX ymm instrs | checksum |
|---|---|---|---|---|---|
| default | 0.072 ms | 0.464 ms | 1.15 MB | 25,877 | 3751100 |
| BLOOD_CPU=generic | 0.235 ms | 1.773 ms | 1.50 MB | 0 | 3751100 |

Generic build is bit-identical and AVX-free: FX-6300 floor holds,
~3.3x slower step. Build time ~32-37 s cold for the demo.

## Integration (player body slice)

`src/physics.blood` seam: bbox3d v0.2.4 package dep
(caps Scheduler), world = terrain heightfield shape from stamp
bake + town static boxes, stepped fixed 60 Hz in play. Player
capsule is kinematic analytic (gravity/jump/slope/step-up/box
push-out) for deterministic replay; boom obstruction analytic
+ `phys_ray_clear` bbox3d raycast available. Dynamic crates /
mover-planes character are next. User test:
`./bin/cannibal play --uncapped --npcs 50` (Space jump, V view).

## Depth v1 (slice 10)

Dynamic crate stack + distance joints (bbox3d) and verlet
cloth; `phys-test` stack/joint/cloth asserts + step ms.
See docs/SYSTEMS.md.
