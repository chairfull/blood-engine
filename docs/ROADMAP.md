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
