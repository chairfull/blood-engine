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
everywhere). Per frame the CPU uploads only the model's real joints
(CesiumMan 19 joints = 1216 B/instance) from a shared quantised
pose cache (`src/joints.blood`, below); that cost is inside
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

## Joints-CPU optimisation (pose cache + flat f32 eval)

R9 crowd numbers that motivated it: n=100 frame 13.7 ms
(joints-cpu 6.9), n=500 frame 32.3 ms (joints-cpu 15.3,
encode 0.7, wait 16.4). The old path evaluated
`gltf_joint_matrices` per instance per frame: f64, a heap matrix
per node/joint, linear channel-key scans, trig slerp -- ~30 us
per CesiumMan instance (22 nodes, 19 joints, 57 channels).

Now (`src/joints.blood`, used by both `bench-gpu-crowd` and NPC
play; bench output format and the joints-cpu/encode/wait split
unchanged):

- Shared pose cache: all instances play one clip, so phase is
  quantised to one bucket per 1/60 s of clip (cap 240 buckets;
  CesiumMan's 2 s clip = 120 buckets, 146 KiB). Each bucket is
  evaluated once ever into ready-to-upload bytes; the warmup
  frame fills the buckets the crowd spans, timed frames are
  cache hits plus the 1216 B/instance upload. Error: pose is
  sampled at the bucket centre, so animation time is off by at
  most half a bucket (<= 8.3 ms for clips up to 4 s; longer
  clips `duration/(2*240)`). A bucket is one 60 fps frame of
  phase, so no visible stepping -- a constant sub-frame phase
  offset per instance. No other visual change intended.
- Cache misses use a flat f32 evaluator: rest pose/channels/
  inverse-binds flattened at prep, scratch reused (zero alloc
  per eval), binary-search channel keys, parent order resolved
  once at prep, affine-only (3x4) matrix multiplies. Unit tests
  pin it to the f64 reference within 1e-4 per matrix element at
  equal time, plus cache hit/wrap/quantisation behaviour.
- Expected effect (**estimate, not measured** -- VM renders/
  benches are not R9 data): joints-cpu at n=500 should fall
  from 15.3 ms to the cost of 500 small `write_buffer` uploads
  of 1216 B, plausibly ~0.5-2 ms; frame then dominated by
  `wait` (16.4 ms GPU vertex/fragment at 500x2 draws), which is
  the LOD/instancing question, not joints. NPC play
  (`--npcs 50`) gets the same cache; its per-frame joint cost
  was 50 reference evals (~1.5 ms at the crowd rate), now hits
  plus uploads.

Retest on the R9:

```sh
./bin/cannibal bench-gpu-crowd 100
./bin/cannibal bench-gpu-crowd 500
./bin/cannibal play --npcs 50
```

Compare joints-cpu against 6.9 / 15.3 ms above; encode/wait
should be unchanged within noise. If joints-cpu is still
multi-ms at 500, the remaining cost is `write_buffer` itself
(500 calls) and the next slice is one assembled upload or a
joint storage buffer, not evaluation.

## Upload budget (perf3, Jan 1 R9: 1.05 MB/frame)

Per-stream counters in the play exit line (`up-globals`,
`up-joints`, `up-morph`, `up-dyn`, `up-ui`, `up-cloud`,
`up-lights`). Cuts: UI local-space compact indexed quads
(52 B x 4, slot-cached by content hash, surface transforms
in storage ~64 B/surface); dyn tris compact 40 B vertex,
static segment hash-cached, animated segment only per frame,
static index patterns uploaded once; globals dirty-slot runs.
Target <100 KB/frame at 50 NPCs, R9 verdict owed.
Quality defaults for the R9 floor: MSAA2 (`--msaa 4` to
restore), cloud low marches alternate frames.

## GPU timestamp queries (per-pass ms in play)

Play frames time six buckets on the GPU — `shadow`
(cascade passes summed), `cloud` (march; composite is in
main), `froxel` (inject+integrate compute + bloom +
post composite), `main` (sky/set/dyn/characters),
`ui` (world batch in main + top/screen batches in post),
`grass` (cull compute + indirect draw). Reported as
`ts-*` mean ms per harvested frame in the play/stream
exit line (inside `gpu_breakdown`) and last-frame in the
P profile HUD. Shadow/cloud read low on frames their
pass is skipped (cascade cache, alternate-frame cloud):
that is the per-presented-frame budget share.

Feature-gated, never required (`gpu_ts_new` in
gpu.blood, 4-deep query-set/resolve/staging ring, async
map harvest, no added wait):

- `ts-mode=inside`: `TIMESTAMP_QUERY` +
  `TIMESTAMP_QUERY_INSIDE_PASSES` granted — pass
  begin/end plus inside-pass marks splitting the
  grass draw and UI segments out of main/post.
- `ts-mode=pass`: `TIMESTAMP_QUERY` only — pass
  begin/end; main includes grass-draw + world UI,
  froxel includes post + top/screen UI, grass is cull
  only, `ts-ui` stays 0.
- `ts-mode=off`: neither granted (or timestamp period
  0) — no query set created, CPU `gpu-*` encode/wait
  breakdown is the fallback, unchanged.

`validate-gpu` play arm creates the ring and runs
writes/marks/resolve/readback through its one frame, so
the path validates on lavapipe before the R9; its line
prints the negotiated `ts-mode`. Which mode RADV/R9
grants, and the bucket numbers, are owed from the next
play exit line.
