# GPU path — slice A

Software rasteriser and GPU path share one scene description
(`src/seam.blood`); `src/gpu.blood` is the only file naming bgpu
types. Shot verbs select the backend:

```sh
./atrium shot-studio shot.png assets/CesiumMan.glb - 0.35 0 1920 1080 sw
./atrium shot-studio shot.png assets/CesiumMan.glb - 0.35 0 1920 1080 gpu
# looks args: [anim|-] [anim_index] [t] [hair] before the backend
./atrium shot-studio shot.png in.glb atlas.jpg 0.35 0 1920 1080 idle.glb 0 1.0 1 gpu
./atrium shot-gpu shot-gpu.png assets/CesiumMan.glb - 0.35 0 1920 1080
./atrium bench-gpu 60 assets/CesiumMan.glb -
```

## What the GPU frame does

- bgpu 0.1.5 (pinned tag + lock hash, MIT — see ATTRIBUTION.md),
  wgpu model over Vulkan (1.0 floor) or OpenGL 3.3. Device asks
  for downlevel limits, resolution raised to the adapter's.
- Offscreen `Rgba8Unorm` target, MSAA 4x + resolve when the
  adapter advertises it, copy-to-buffer readback, PNG.
- Character: bind-pose vertices, GPU skinning in WGSL from a
  uniform array of 160 joint matrices (10 KiB, inside the 16 KiB
  downlevel uniform limit — no vertex storage buffer needed).
  Models with more joints clamp indices; 160 covers G9 (143).
- Shading: wrap diffuse + fill + rim (mirrors `shade_studio`),
  warm terminator tint, GGX specular (roughness 0.35), one
  2048² directional shadow map (3x3 PCF, character casts, studio
  ground receives), sky gradient, ACES + gamma in-shader — same
  tonemap as software, so shots are directly comparable.
- Albedo `Rgba8UnormSrgb`, linear filtering, no mipmaps yet
  (minification aliasing at distance; mip generation is next).
  Atlases over 2048 are nearest-downsampled to the downlevel cap.
- Eye-named materials sample the procedural eye texture
  (looks.blood, second texture binding); hair cards draw after
  the character. Hair is built for the shot's pose/time (static
  across bench-gpu frames) and, like set triangles, does not
  cast shadows yet.

## Looks v3 (GPU fragment)

Per-pixel detail the software path cannot afford, all in
`fs_main` (gpu.blood) plus card geometry in looks.blood:

- Eyes (mode 3): synthesised in the fragment shader from the
  looks.blood UV disc convention -- bright amber iris with
  radial fibres, dark limbal ring, near-black pupil, bright
  sclera with pink corners, a light floor + small emissive lift
  so eyes read at full-body distance, and tight key + soft fill
  GGX catchlights. The v2 eye was dark because the baked
  texture's amber is ~0.18 in linear light.
- Hair (mode 4): 460 narrower cards tapered to a point at the
  hem over a darker scalp shell; fragment strand stripes with
  dark grooves (derivative-faded at distance), per-strand shade
  with occasional chestnut strands, tip lightening, narrow
  Kajiya-Kay sheen band along the hanging tangent, cool fresnel
  rim, and groove discard near the hem so the bob edge breaks
  into strand tips. v2 baked the sheen per-vertex and the whole
  fringe sat in the band: one pale slab curtain.
- Skin (mode 1, skin-hued pixels only): procedural pore normal
  perturbation + grain from UV value noise, faded out by UV
  derivative when a pore cell drops below a pixel; roughness
  0.40 with softer specular; the v2 wrap-diffuse SSS terminator
  tint is retained and strengthened on skin.

Software path keeps v2 shading (baked hair colour, eye texture)
but shares the tapered/narrower cards. Strand angle is about
the placed character centre and pores are UV-anchored, so both
are stable under skinning; hair still does not cast shadows.
- No culling yet (double-sided safety); set triangles draw unlit
  with baked colours and do not cast shadows yet.

## Integration shape (why vendored, not `blood pkg add`)

`blood pkg add https://github.com/Joseluk/bgpu --path=pkg/bgpu
--tag=v0.1.5` resolves and locks fine, but `blood check` then
refuses: bgpu's HAL needs `std.Unsafe` services (dxgi.Com etc.)
that no manifest can grant an external fetched package. bgpu's
README prescribes a workspace dependency for exactly this.
So: `vendor/bgpu` is v0.1.5 (commit 320d8dc0) pruned to the 9
packages Atrium links (bgpu, bgpu-core, bgpu-hal, bgpu-types,
bgpu-vk, bgpu-gl, bgpu-d3d12, bgpu-metal, bnaga; 177,517 lines,
12 MB with licence/notices), root `workspace.blood` lists
`vendor/bgpu/pkg/*`. A git submodule at the same tag is the
alternative if vendoring 12 MB is unwanted; the workspace
manifest is identical either way.

Cost, measured on the agent VM (4 cores, ~1 GB free):
cold release build exceeded the old 300 s build timeout
(build.sh now allows 900 s); warm rebuild ~1-2 min. Binary
7.78 MB with bgpu vs 1.15 MB software-only. That size/build
cost is the main thing the R9 proof has to justify.

## Numbers (measured, machine named)

Agent VM, adapter `llvmpipe (LLVM 20.1.2, 256 bits) [cpu]`,
Mesa 25.2.8 — **CPU rasteriser, not R9 data.** It proves the
path end to end (device, pipelines, GPU skinning, shadow,
MSAA 4x, readback) and nothing about discrete-GPU speed.
1920x1080, studio scene:

| | setup | frame-mean (30f) | readback+PNG |
|---|---|---|---|
| CesiumMan (19 joints, 4,736 tris) | 108 ms | 188 ms | 82 ms |
| G9 local (143 joints, 64,600 tris) | 144 ms | 312 ms | 125 ms |

Software same scene/machine for scale: CesiumMan char-render
29 ms, G9 59 ms at 1920x1080 (plus ~65 ms PNG). llvmpipe
losing to the software rasteriser is expected; the R9 run
below is the first real GPU number.

## R9 proof (the kill/keep test)

On the FX-6300 + R9 200 machine, from a clean pull:

```sh
./build.sh ./atrium
./atrium shot-gpu shot-gpu-cesium.png assets/CesiumMan.glb - 0.35 0 1920 1080
./atrium bench-gpu 120 assets/CesiumMan.glb -
./atrium shot-studio shot-sw-cesium.png assets/CesiumMan.glb - 0.35 0 1920 1080 sw
```

Expected: `shot-gpu` prints the adapter name (must name the R9 /
RADV, not llvmpipe), `msaa=4` (or 1 with a note), setup ms,
frame-mean ms, and writes a 1920x1080 PNG showing the character
lit like the software shot, with a real cast shadow on the
ground disc. `bench-gpu` frame-mean at 1920x1080 is the number
that decides: keep bgpu if the frame is comfortably inside
16.6 ms with headroom for a real scene (this slice is one
character + ground); kill/rethink if device creation fails on
the R9, validation errors print, the image is wrong (inverted,
unskinned bind pose, black), or frame-mean is dominated by
per-draw CPU validation rather than GPU work.

If it fails, capture the exact `gpu unavailable: ...` line and
try forcing backends before concluding:

```sh
WGPU_BACKEND=vulkan ./atrium shot-gpu shot-gpu.png assets/CesiumMan.glb - 0.35 0 1920 1080
WGPU_BACKEND=gl     ./atrium shot-gpu shot-gpu.png assets/CesiumMan.glb - 0.35 0 1920 1080
```

Software path needs no device: `sw` shots and
`bench`/`bench-gltf` never create a device.

## Crowd bench (`bench-gpu-crowd`)

N skinned instances of one character on a ground grid (varied
yaw/jitter/animation phase, deterministic), camera dollying back
to frame the grid, 1920x1080 MSAA 4x, one 2048² shadow cascade
covering the whole grid (texel size grows with N — visible in
the shot at large N, cascades are future work). Per instance:
one shadow draw + one main draw, model matrix in a globals
dynamic-offset slot, joint matrices in their own 160-matrix
uniform window selected by dynamic offset (one shared window
rewritten between draws in a submit would show the last write
everywhere). Per frame the CPU evaluates every instance's joint
matrices and uploads only the model's real joints
(CesiumMan 19 joints = 1216 B/instance); that cost is inside
the frame timing and printed separately (`joints-cpu`), next to
`encode` (command encode + submit) and `wait` (poll to GPU
completion), so the scaling split — CPU joints vs draw-call
encode vs GPU vertex/fragment — is read off one line. One
untimed warmup frame, then `frames` timed frames; last frame
is the shot. Asset may be GLB or baked `.atrium-asset`
(animation channels survive bake; see docs/BAKE.md).

```sh
./bin/cannibal bench-gpu-crowd 10
./bin/cannibal bench-gpu-crowd 50
./bin/cannibal bench-gpu-crowd 100
./bin/cannibal bench-gpu-crowd 250
./bin/cannibal bench-gpu-crowd 500
# bench-gpu-crowd [n] [frames=30] [shot=bench-gpu-crowd.png|-]
#                [asset=assets/CesiumMan.glb] [atlas|-]
./bin/cannibal bench-gpu-crowd 100 30 crowd100.png
./atrium bake assets/CesiumMan.glb - cesium.atrium-asset
./bin/cannibal bench-gpu-crowd 500 30 - cesium.atrium-asset -
```

Draws/frame = 2N+2 (sky + ground + N shadow + N main);
tris/frame counts the shadow pass. Reference single-character
R9 number: `bench-gpu` frame-mean 1.70 ms, looks v3 1.36 ms (RADV PITCAIRN,
1080p MSAA4). The crowd question is where frame-mean leaves
that floor: if `joints-cpu`+`encode` grows linearly and
dominates, the next slice is instancing / joint-matrix storage
buffer; if `wait` dominates, it is vertex/fragment throughput
and LOD tiers are next. No lavapipe crowd table: CPU-adapter
scaling would measure llvmpipe, not the engine (user call,
2026-12-31 — R9 runs above are the numbers that count).

R9 verdicts 2026-12-31: looks v3 bench-gpu 1.36 ms (vs 1.70
baseline); play terrain 1080p frame-mean 20.4 ms, worst 42.4,
139k tris, 1504 frames, exited Alt+F4 (Esc may not have been
tried); quit path hardened with input focus + XQueryKeymap
polling, retest Esc/Q. Crowd first
run failed validation: joints bound whole-buffer (n*10240 B)
exceeding 16 KiB uniform limit; binding is now window-sized,
dynamic offsets select instances. Retest crowd scaling on R9.
