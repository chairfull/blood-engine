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
Joint evaluation landed: shared quantised pose cache (1 bucket per
1/60 s of clip, cap 240) + flat f32 zero-alloc evaluator for crowd
and NPC play, reference-pinned to 1e-4 (src/joints.blood,
docs/GPU.md). R9 joints-cpu retest owed (was 15.3 ms at crowd 500;
estimate now upload-bound, well under that).

## 4. World
Physics (bbox3d), streaming, audio, input, save. Each with a bench.
Navigation landed: grid A* over the terrain walkable mask
(bloodengine organ, adapted), dynamic obstacles/cost,
string-pulling, agent following + avoidance, `nav-test` verb.
See docs/NAV.md. NPC in play landed: `--npcs N` (default 20)
CesiumMan pairs/trios walking nav paths with avoidance,
reachability-checked goals, crowd joint-window GPU draws,
replay NPC expects. See docs/PLAY.md. Next: NPC shadows in
play, interiors/buildings on the grid, player collision.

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
  R9 (RADV PITCAIRN): bench-gpu 1080p MSAA4 frame-mean 1.70 ms, looks v3 1.36 ms; play 20.4 ms mean/42.4 worst 139k tris,
  single character. Crowd bench `bench-gpu-crowd [n]` landed
  (grid, per-instance joints/draws, joints-cpu/encode/wait
  split); R9 scaling numbers owed — run 10/50/100/250/500,
  see docs/GPU.md. No lavapipe crowd table by user call.
- Bake: GLB->flat asset load 20-33x faster (CesiumMan), skinning
  5-8x (f32 SoA), PNG byte-identical parity, generic 0 AVX.
- Looks: procedural eyes, card hair, GGX specular, idle pose.
- Play: X11 window + bgpu surface present, WASD/mouse, fixed
  60 Hz, terrain/plaza 139k tris; Xvfb/lavapipe path proof
  only (~186 ms CPU frame), replay expects 4/4. R9 verdict owed.
  See docs/PLAY.md.
  V3 (GPU fragment): per-pixel bright iris/limbal/catchlight,
  strand-striped tapered hair with narrow Kajiya-Kay sheen,
  skin pore detail with SSS wrap retained. R9 frame cost of
  the fragment detail is unmeasured (llvmpipe proof only);
  bench-gpu on the R9 is the number that counts.

## GPU kill criteria (R9 proof)
Keep bgpu if R9 1080p bench-gpu frame-mean is comfortably inside
16.6 ms with headroom; kill/rethink on device-creation failure,
validation errors, wrong image, or CPU-validation-dominated frame.
See docs/GPU.md.

- NPC brains v1 + input fix (Esc lock toggle, keymap-edge V/O): docs/NPC.md. AAA audit: docs/AAA-ROADMAP.md (buildings/interiors per-game, not engine priority).
- Lighting/PBR state: GGX direct + procedural-sky env, one sampled map set, 3 shadow cascades to 140 m in play, 256 clustered lights to 256 m, camera far 2500 m; set is baked-colour modulation, no baked GI/probes yet (docs/PBR.md, docs/LIGHTING.md). Volumetric cloud/smoke v1 landed as CPU reference + standalone WGSL (`src/cloud.blood`): fbm slab raymarch, HG phase, sun transmittance march, soft-depth smoke fade, 16/32/64-step quarter/half-res tiers. Next is the wiring slice (half-res pass + temporal reprojection + depth-aware upsample) judged on the R9; kill criteria in docs/LIGHTING.md. No cloud render or GPU number exists yet.
