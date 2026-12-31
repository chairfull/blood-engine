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

## Principle

Engine, game, world, and characters stay separate: engine is generic,
world is stamp documents, characters are flat assets, game is data +
rules. Formats outlive engines; portability is insurance.
