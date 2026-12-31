# Cannibal Engine

A game engine in [Blood](https://github.com/anomalyco/blood), built
agent-first: no editor, CLI verbs, headless everything, screenshots
as proof.

Why: compile times in seconds, binaries in kilobytes, and full
ownership of the hot paths — characters, visibility, lighting —
instead of renting them from a general engine.

## Floor

Weak hardware is the design target, not an afterthought:

- CPU: `BLOOD_CPU=generic` builds must work (no AVX2 assumption).
- GPU: old Vulkan hardware must run it; quality tiers scale up.
- Every feature ships with a number: frame ms, build s, binary KB.

## Cannibalise, with credit

The Blood ecosystem is days old and full of good work. We take
techniques and, where licences allow, code — credited precisely in
`ATTRIBUTION.md`, marked where copied. See `docs/CANNIBALISE.md`.

## Status

Slice 1: skeleton, headless `shot` verb, first character render.
Slice 2: glTF character import — `shot-gltf` renders a skinned,
animated, textured sample character; see `docs/GLTF.md`.
Slice 3: bake — GLB → flat `.atrium-asset`, f32 SoA skinning,
crowd yardstick, runtime-only binary; see `docs/BAKE.md`.
Slice A (GPU): renderer seam + bgpu offscreen path — GPU
skinning, GGX + wrap shading, shadow map, MSAA; `shot-gpu` /
`bench-gpu`, backend selectable on `shot-studio`. Proven on
llvmpipe (CPU adapter); R9 proof pending, see `docs/GPU.md`.
Looks: procedural eyes, card hair, GGX specular, idle-pose
studio shots (`shot-studio ... [anim] [index] [t] [hair]`).
Terrain: stamp-stack documents baked to tiles, `shot-terrain`;
see `docs/TERRAIN.md`.
Play: `play` window (X11 + bgpu surface, WASD/mouse, fixed
60 Hz) walking terrain/plaza; `replay` headless proof;
see `docs/PLAY.md`.

## Build

`bin/cannibal` is the generic x86-64 build, committed by CI on
every relevant push to main — pull and run it, no local build
needed. To build yourself: `./build.sh` (Blood 0.0.26). First
build in a fresh checkout is cold (~2 min; Blood's store is
per checkout path, see `AGENTS.md`), rebuilds are seconds.

## Principle

Engine, game, world, and characters stay separate: engine is generic,
world is stamp documents, characters are flat assets, game is data +
rules. Formats outlive engines; portability is insurance.
