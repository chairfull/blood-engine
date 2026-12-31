# Roadmap

## 1. First light (now)
Skeleton, fixed-step loop, headless `shot` PNG, articulated
character in a lit set, physics demo timed. Numbers table.

## 2. Renderer
GPU path (bgpu/Vulkan) beside the software fallback; visibility-first
shading; shadows; tonemap. Judged on the character scene, weak GPU.

## 3. Characters
Flat binary assets, SoA rig evaluation, sparse blendshapes, strand
hair tiers. Hero / near / far from one asset format.

## 4. World
Physics (bbox3d), streaming, audio, input, save. Each with a bench.

## Kill criteria
- Generic-CPU or old-GPU path impossible → stop, keep the lessons.
- Blood breaks us faster than we build → pin, fork, or leave.
- A slice with no number doesn't land.

## Measured (2026-12-31, VM unless named)
- Terrain stamp bake 512x512/1km: 284 ms VM, 367 ms FX-6300;
  1080p software render 110 ms VM, 98 ms FX-6300, byte-identical.
- GPU (bgpu vendored, llvmpipe CPU adapter only): CesiumMan 1080p
  frame-mean 188 ms — path proof, not GPU data. Binary 7.78 MB
  vs 1.15 MB software-only; cold build >300 s (900 s allowed).
- Bake: GLB->flat asset load 20-33x faster (CesiumMan), skinning
  5-8x (f32 SoA), PNG byte-identical parity, generic 0 AVX.
- Looks: procedural eyes, card hair, GGX specular, idle pose.

## GPU kill criteria (R9 proof)
Keep bgpu if R9 1080p bench-gpu frame-mean is comfortably inside
16.6 ms with headroom; kill/rethink on device-creation failure,
validation errors, wrong image, or CPU-validation-dominated frame.
See docs/GPU.md.
