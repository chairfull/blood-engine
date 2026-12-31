# Cannibalise — census, 31 Dec 2026

Read-only census of shallow clones in `~/workspace/atrium-work/census/`
plus the existing Bones clone. **Nothing cloned was built or run:**
each clone tripped an execution-risk check that forbids building,
running, or git/package commands inside it until the user explicitly
says to go ahead after that notice. So below, *measured* = counted or
inspected here; *claimed* = the repo's own numbers, machine named
where they name it. No fps or step-time of ours exists yet.

VM facts (measured): Blood 0.0.26, ~1.2 GiB RAM available, CPU has
AVX2/AVX-512 (cannot prove a no-AVX2 floor by running here), no
`/dev/dri`, no Vulkan ICD in `/usr/share/vulkan/icd.d` (loader only),
Mesa GLX + swrast present, no `libEGL`. Headless GPU proof here will
need a lavapipe ICD or EGL, neither present.

## bbox3d — Take (physics), pinned

- Licence: MIT, © 2026 José García. Derived from Box3D, MIT © 2026
  Erin Catto; rapidhash port, MIT © 2025 Nicolas De Carli. Credit all
  three in ATTRIBUTION.md.
- Measured: 51,845 lines of Blood, 7.1 MB, package version 0.2.4,
  Blood ≥ 0.0.22. Pure Blood, no FFI, no dependencies; only asks for
  the Scheduler capability, and only multi-threaded stepping uses it.
- API shape: one persistent `World`; create bodies, attach hull /
  sphere / capsule / mesh shapes, `step(dt, substeps)` (or threaded
  variant), read positions back. Character mover, sensors, rays,
  casts, 13 joint kinds, snapshots/recordings, debug-draw trait.
  Names mirror Box3D, so Box3D docs apply. API may still change
  (their words); no double precision, no phased step for an external
  scheduler yet.
- CPU floor — open question, the one real risk: solver and collision
  code is written in 8-wide SIMD (`simd<f32, 8>`) throughout. No AVX
  intrinsics or FFI in source, so the floor is whatever Blood's
  generic target lowers 8-wide vectors to. Unproven until we build
  `BLOOD_CPU=generic` and inspect the binary for AVX instructions.
- Claimed (theirs, Ryzen 7 9800X3D, 1 thread, best of 5): up to
  2.9× Box3D, 14 of 16 scenes faster, bit-identical results to
  Box3D including event order, CI compares >2.5 billion values.
  Plausible shape, unverified by us.
- Why take: exactly Atrium's physics slot, pure Blood keeps the
  binary small and the build one step, determinism is free for
  replay/save. Skip: their bench/parity/scene packages.

## bgpu — Take (GPU layer), pinned, behind our own thin seam

- Licence: MIT, © 2026 José García. Port of wgpu/naga (MIT chosen
  from MIT/Apache-2.0, © 2026 The gfx-rs developers); generated
  bindings from ash, glow, khronos-egl and Khronos registries, and
  allocators after gpu-allocator/range-alloc — all MIT as used, full
  list in its THIRD-PARTY-NOTICES.md. Carry that file's credits if
  vendored.
- Measured: 217,407 lines of Blood, 18.9 MB, release 0.1.5,
  Blood ≥ 0.0.23. 31 packages; the ones Atrium needs are `bgpu`,
  `bgpu-core`, `bgpu-hal`, `bgpu-types`, `bgpu-vk`, `bgpu-gl`,
  `bnaga` (shader compiler, pure Blood, no FFI). The rest — D3D12,
  Metal, C ABI, examples, trace player — is skip for now.
- API shape: wgpu's model in Blood dress. Instance → adapter →
  device; buffers/textures/pipelines/bind groups as small copyable
  handles, calls go through the device; command encoder → render or
  compute pass → submit; WGSL (also SPIR-V/GLSL) shaders compiled by
  bnaga. No async, no callbacks; linear types force close/finish/
  present. Root must provide the GPU capability plus unsafe.
- FFI/native: yes, but dlopen-style — Vulkan and OpenGL loaders are
  loaded at run time through FFI symbols, no link-time driver
  dependency. Our package must declare `allow_ffi` and the Env
  capability. Window creation is a separate package; Atrium's
  headless path needs none of it.
- GPU floor (from source): Vulkan instance requests API 1.0 when
  the loader is pre-1.1, caps at 1.3, feature-gates everything
  above 1.0 — an old-Vulkan path exists on paper. OpenGL backend
  needs GL 3.3 or GLES 3.0. Browser = WebGPU. That covers the R9
  class twice over, if it works as read.
- Headless/offscreen (from source): first-class. Their example kit
  renders to a texture, copies texture→buffer, reads pixels back;
  there is also a no-op backend/device for validation-only runs.
  That is precisely Atrium's `shot` verb. Unproven on this VM (no
  ICD/EGL, see top) and unproven on the R9.
- CPU floor: almost no SIMD in source (2 files); validation layer
  is wgpu-style, so per-draw CPU cost is the thing to measure.
- Claimed (theirs): shader compile 1.3–3.0× naga, core CPU work
  1.6–5.0× wgpu-core on a no-op backend. Unverified by us.
- Why take: writing a Vulkan layer + WGSL compiler ourselves is
  the whole project; this is that, in Blood, MIT. Risk is size and
  churn (API still evolving) — vendor a pinned copy, wrap it in a
  seam we own, never let bgpu types leak into engine code.

## Systole — Take the wiring, skip the engine

- Licence: MIT, © 2026 Timur Turatbekov. Vendors bgpu and bbox3d
  (MIT, above), Box2D parts (MIT), IBM Plex letters (SIL OFL 1.1 —
  only if we take its font/theme code; don't).
- Measured: 258,423 lines of Blood total, but 175,909 is vendored
  bgpu and 43,617 is vendored bbox3d 0.2.3. Its own engine is
  ~15.2k lines (`systole` pkg) + 8.5k renderer (`view`) + 5.4k CLI
  + 4.8k physics glue (`box`). Pins Blood **0.0.26 exactly** — our
  toolchain. Self-described experimental; played by humans on one
  Mac and one Linux PC.
- How it wires bbox3d+bgpu (the useful part):
  - Renderer is the only GPU-touching package. Offscreen shot =
    instance from env, adapter, device with *downlevel* limits,
    render to texture, read back to PNG. Same shape Atrium wants.
  - Physics glue rebuilds a fresh bbox3d world **every tick**,
    feeds it last tick's state, steps once, reads back; triggers
    handled outside. Simple, stateless, rollback-friendly — and
    throws away warm-starting/sleep state. Fine at demo scale,
    wrong for Atrium's crowd scale: take the character-controller
    semantics (capsule, slope/step/snap, moving floors, push
    crates), keep a persistent world.
  - Agent verbs worth stealing wholesale as design: start paused
    at tick 0, `step N`, `input ACTION --ticks N`, `expect PATH
    op VALUE` with exit code, `shot FILE --view quad --around ID
    --compare`, `get PATH`, `schema`, `reload` keeping the old
    code running if the new build fails, `record` of a session.
- Characters: yes, but primitive. The climb demo's walker is a
  red cylinder + sphere head + visor box on a capsule character
  controller; its checked-in screenshot (inspected) shows stairs,
  ramp, shadows, label — proof of wiring, not of character
  rendering. Separately, its glTF loader does parse skins,
  4-joint weights and animation clips (joint cap tied to uniform
  limits) — worth reading before writing our asset path, not
  worth taking as-is.
- Skip: JSON scenes + component system (Atrium is not a
  scene-file engine), 2D, networking, web export, its vendored
  copies (pin upstream directly, newer: bbox3d 0.2.4, bgpu 0.1.5).

## Bones — Take verbs and patterns, skip the engine

- Licence: MIT, © 2026 spacemandev. Long third-party list (fonts
  OFL, wgpu-native MIT/Apache, SDL3 zlib, more) — only matters if
  code is copied; pattern-stealing needs just the MIT credit.
- Measured: 520,879 lines of Blood, 85 MB, 2,503 Blood files.
  Pins Blood 0.0.28 — ahead of our 0.0.26. Renderer talks to
  wgpu-native 29 + SDL3 fetched/built by script: native deps
  Atrium exists to avoid. Its physics is its own, not bbox3d.
- Steal these patterns:
  - `shot`: build, run headless N frames at a named size via env,
    fail if no PNG. One verb, screenshot as proof.
  - `go`: check + tests + playtest + one picture in a single call;
    `look at`: contact sheet, exit 1 on findings; `preflight`:
    everything at once before shipping.
  - Playtest as scripted real input (`hold W 2s, Space, shot
    finish`) plus goal markers the game itself declares; faults
    come back with a picture and a replay. Deterministic sim, so
    native and browser runs compare bit-for-bit.
  - Hotload: dev loop watches sources, rebuilds a versioned
    module, running game picks it up and restores state; a failed
    build leaves the old version running.
  - Profile as one screen naming the one bottleneck; numbers in
    docs always name the machine, losses published too.
  - Renderer structure: one package (`rhi`) touches the GPU,
    everything else goes through `gfx`; depth-first pass, batching,
    TAA, GI as separate named passes. The seam discipline, not
    the passes.
- Claimed (theirs): 10k-body heap 15.8 ms/tick single-thread
  browser, Core Ultra 9 285K, vs Havok 21.1. Their machine, their
  scene; not our number.
- Skip: the engine, the library of generated content, Node tooling
  mass (24k lines of .mjs), web/phone/multiplayer. At 521k lines
  it is a reference, never a dependency.

## Integration order

1. **bgpu offscreen shot** — pinned vendor, our seam, render one
   lit triangle/character-proxy to PNG headlessly; measure build
   time, binary size, frame ms. Needs a GPU path: lavapipe/EGL
   here, or first proof on the R9. Kill criterion lives here.
2. **bbox3d persistent world** — drop-a-box + character capsule
   demo, timed step; generic-CPU build checked for AVX in the
   binary. Independent of 1, can swap order if GPU access stalls.
3. **Systole verb set** — `shot/step/input/expect/get` over our
   own loop, designed from theirs, written by us.
4. **Bones patterns** — `go`/`look`/`preflight`, playtest goals,
   hotload, one-screen profile, as each becomes the bottleneck.

## Blockers

- Building/running any of the three clones is blocked by the
  execution-risk notice on each clone until the user explicitly
  approves going ahead after that notice. All performance figures
  above are therefore theirs, not ours.
- This VM has no Vulkan ICD and no EGL, so even approved, a bgpu
  headless render here needs lavapipe/EGL provided or the R9.
- Bones needs Blood 0.0.28 + fetched wgpu-native/SDL3; not run,
  reading was sufficient.
## virajshoor/bloodengine — take navigation, skip the rest

MIT (© 2026 Viraj Shoor). 40,218 LOC Blood measured (74 files; README claims
40,170/67), 6 packages, Godot-architecture clone, macOS/Windows/headless —
Linux is an enum value only, no backend. Blood v0.0.20 claimed. No glTF,
no skinning, no character rendering.

- **Navigation — take.** `engine/scene/src/navigation.blood` (1,435 LOC,
  tests 845 LOC/256 asserts). Depends only on `be_math` Vec3/Aabb, so it
  lifts clean. Grid graph (`NavGraph.from_grid`, diagonals with corner-cut
  prevention) + arbitrary weighted directed graphs; generation-stamped
  binary-heap A* with reusable `NavQueryScratch` (zero-alloc queries,
  O(1) reset claimed); string-pulling smoothing with segment-walkable
  safety; `NavigationAgent3D` waypoint following; steering avoidance
  (`compute_avoidance_velocity`, neighbour repulsion + side-step, not
  RVO/ORCA); dynamic obstacles via `set_walkable`/`set_box_obstacle`/
  `set_cost_mult` at runtime; generational `NavMapId` multi-map server
  facade. **No navmesh generation from geometry** — grid or hand-built
  graph only; multi-floor/3D links are manual edges. For interiors/towns
  a grid at agent radius is a fine v1; bake navmesh later if needed.
- **Renderer — skip, reference only.** Software GGX rasterizer + PCF
  shadows + BVH raytracer/path tracer + HDR post (9,009 LOC). Our bgpu
  GPU path is the right bet for 1080p/R9; their post chain (bloom/SSAO/
  FXAA, `engine/render/src/postprocess.blood` 679 LOC) is a useful
  reference for shader ports.
- **Physics — skip.** Own OBB SAT + move_and_slide (1,406 LOC); bbox3d
  already measured better (generic AVX-free, bit-identical).
- **Animation — maybe semantics.** AnimationPlayer/state machine/
  BlendSpace1D (`animation.blood` 328 + `anim_tree.blood` 946 LOC), no
  skeletal skinning — steal state-machine shape when we build ours.
- **Scene/UI/platform — skip.** Godot Node/Control clones (15,459 +
  5,689 LOC), macOS/Windows only; agent-first Cannibal doesn't need them.
- **Math — reference.** FastNoise, SpatialHash3D, Curve3D in
  `engine/math` (3,201 LOC) if we need them piecemeal.
