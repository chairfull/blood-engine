# Nanite-lite: virtualized geometry prototype

Goal: dense static geometry (buildings, props, terrain detail,
crowd bodies at distance) whose cost tracks **screen pixels, not
source triangles**, on the floor GPU: R9 200-series PITCAIRN,
GCN 1.0, Vulkan, ~1280 shader cores, **no mesh shaders**, compute
+ indirect draws available through bgpu/wgpu. Everything below is
shaped by that floor; tiers scale up, the floor path must exist.

Status: **v1 CPU prototype + v2 GPU cull path landed**
(`src/cluster.blood`, `src/cluster_gpu.blood`,
`bench-cluster`, `shot-cluster`, `bench-cluster-gpu`).
No R9 numbers yet. No number, no claim: the only measured
numbers in this doc are CPU selection/build on the VM,
labelled as such; GPU arms print their own ms on the R9.

## Research base

- **Nanite (Karis, Stubbe, Wihlidal, SIGGRAPH 2021 course notes,
  "A Deep Dive into Nanite Virtualized Geometry").** The design
  we are lite-ing: meshes partitioned into **128-triangle
  clusters**; clusters grouped, the group simplified with
  **locked boundary vertices**, split back into clusters —
  repeated to build a **DAG** where each cluster knows its parent
  error; a per-frame **screen-space error cut** through the DAG
  picks clusters whose error is under ~1 px while their parent's
  is over, so adjacent regions differ by at most one level and
  locked boundaries make the cut crack-free. Visibility is
  **two-pass Hi-Z occlusion**: rasterize last frame's visible
  clusters into a depth pyramid, test all clusters against it,
  rasterize the newly-visible remainder. Micro-triangles go to a
  **software rasterizer** in compute (hardware raster quad
  overdraw kills sub-pixel tris); larger tris use hardware.
  Output is a **visibility buffer**: 64-bit atomic depth+ID per
  pixel, shading deferred to a material pass that reads IDs.
- **meshoptimizer `clusterlod.h` (Arseny "zeux" Kapoulkine, MIT)**
  is the open reference implementation of the DAG half:
  `meshopt_partitionClusters` (spatially compact clusters),
  `meshopt_simplify` with border locking, recluster, and
  **monotonic error** propagation so the screen-error cut is
  well-defined. If we vendor anything, it is this algorithm
  (reimplemented in Blood at bake time; MIT credit in
  ATTRIBUTION.md if code is copied). Foundation / NADE demos
  show the same shape in open engines: cluster DAG + GPU culling
  + indirect draws, no mesh shaders required.
- **ThreeBlood's meshlet pipeline** (census in CANNIBALISE.md):
  `src/pipelines/meshlets.blood`, a port of three r188's
  MeshletDrawingPipeline / VisibilityBufferDrawingPipeline —
  64-tri clusters with bounding spheres, six-level table per
  geometry, compute writes visible (row, first-index) pairs, one
  indirect draw per material run, occlusion culling, impostor
  transition. Proof the compute+indirect shape works in Blood
  today, on wgpu; ours must run on bgpu.

## Honest limits on GCN 1.0

- **No mesh/task shaders.** Cluster rasterization is either
  indirect indexed draws (one per material run, index buffer
  built by compute) or compute software raster. Both exist on
  Vulkan 1.0-class hardware; neither needs new silicon.
- **64-bit atomics** (Nanite's visibility buffer) are not a
  GCN 1.0 / Vulkan 1.0 guarantee. A visibility buffer here would
  need 32-bit packed depth+ID (depth precision or ID space
  suffers) or a two-pass depth-then-ID scheme. **Deferred**:
  v1/v2 shade forward like the current renderer; visibility
  buffer only if overdraw measurements demand it.
- **Software raster for micro-tris** pays only when tris are
  truly sub-pixel and dense; on 1280 cores it competes with
  everything else. Measure hardware-raster overdraw first
  (R9 bench below); do not build it on faith.
- **Hi-Z two-pass** costs a depth prepass + pyramid build every
  frame. Worth it when occlusion actually hides most clusters
  (interiors, dense town); pure overhead in open terrain. Gate
  on measured culled fraction.
- **Skinned/morphing geometry** does not cluster in bind pose
  for free: bounds must pad by pose extent, and LOD error in
  bind pose is not error in pose. Crowd bodies are the tempting
  case and the dangerous one. Static first; characters keep the
  current path until padded-bound selection is measured.
- **Vertex-clustering simplification (v1)** rounds sharp
  features, welds across gaps thinner than a cell, ignores
  material/UV seams, and its max-displacement error bound is
  loose (selection stays finer than necessary). It is a
  prototype simplifier, not a shipping one. Quadric edge
  collapse with locked borders (meshoptimizer shape) is the v2
  bake upgrade; the runtime data layout does not change.

## v1 prototype (landed, CPU-first)

`src/cluster.blood`, bake path in-process (not yet in the
`.atrium-asset` format — see below):

- **Partition**: greedy BFS over edge adjacency (shared-edge
  neighbours via vertex→tri CSR; vertex-only contact does not
  leak), cap **128 tris/cluster**. Adjacency is computed on
  **position-welded** vertices: authoring meshes split vertices
  at UV/normal seams, and unwelded adjacency fragmented
  CesiumMan into 370 clusters averaging 12.6 tris (measured;
  welding is the fix, geometry untouched). Every source tri in
  exactly one L0 cluster (tested). Disconnected components /
  tail remainder form smaller clusters.
- **Bounds**: bounding sphere (centroid + max corner distance,
  contains all tris — tested) and **normal cone** (area-weighted
  axis, `cone_cos` = min dot over tri normals; −1 = no useful
  cone, never culled by it).
- **LOD chain**: vertex clustering, cell doubling per level from
  diag/128 (doubling further within a step if reduction < 2%),
  re-partition each level. Level error = accumulated max vertex
  displacement — **monotonic non-decreasing by construction**
  (tested), tris strictly shrink per level (tested).
- **Selection (CPU)**: per instance, coarsest level whose
  projected error `error·scale·focal/dist ≤ 1 px`, then
  sphere-vs-frustum cull per cluster, optional normal-cone
  backface cull (opaque single-sided only; hair cards/cloth
  must disable). Instance transform is offset + uniform scale.
- **Emit**: kept clusters into the dynamic `Tri` stream (pawn
  slice path), flat-shaded or per-cluster debug colours.
  `shot-cluster [path] [asset] [dist]` renders that in software;
  `bench-cluster [asset] [n]` sweeps camera distance over an
  n-instance grid and prints kept clusters/tris vs the
  draw-all-L0 baseline plus mean CPU select ms.

**What v1 is not**: per-instance discrete LOD + cluster culling,
not a DAG cut. Mixing levels inside one instance would
double-draw/crack without locked-boundary parent groups, so v1
never mixes. Popping at level switches is expected; the DAG cut
(v2) is the fix, not cross-fades.

### Measured (VM CPU only — not GPU, not R9)

`bench-cluster`, generic-CPU release build (9,942,232 B, 0 AVX
`ymm`/`zmm` by objdump), 1920×1080, 1 px budget, cone cull on,
grid instances, mean of 200 selects. VM load was not controlled;
treat absolutes as order-of-magnitude, ratios as the signal.

CesiumMan (3,273 v / 4,672 tris): cluster build 10.3 ms, 6 levels
(tris 4672 → 3994 → 2180 → 840 → 224 → 34; error 0 → 0.011 →
0.034 → 0.078 → 0.164 → 0.333 m). L0 = 58 clusters, mean 80.6
tris. 100 instances: select 0.09 ms @3 m, 0.14 ms @25 m,
0.035 ms @200 m. Kept tris vs draw-all-L0: 19% @3 m (frustum
dominated), 64% @25 m (all in frame, L1), 35% @100 m (L2),
12% @200 m (L3).

MPFB female baked asset (24,035 v / 41,490 tris): build 104 ms,
6 levels (41490 → 17113 → 7466 → 2165 → 491 → 72 tris; error
0 → 0.015 → 0.038 → 0.085 → 0.192 → 0.343 m). L0 = 596 clusters,
mean 69.6 tris. 200 instances: select 1.26 ms @3 m, 2.05 ms
@12 m (worst: L0/L1 mix, most clusters tested), 0.13 ms @200 m.
Kept tris: 22% @3 m, 45% @25 m, 28% @50 m, 3.2% @200 m.

Honest read:

- **L1 simplification is weak** on low-tri content (CesiumMan
  −15% tris): vertex clustering at diag/128 barely merges, and
  the max-displacement error bound keeps selection fine. This
  is the quadric-simplifier argument, measured.
- **CPU select does not scale to dense crowds**: ~2 ms for 200
  MPFB-class instances before emit/draw. Fine for a prototype
  and for static-scene measurement; the shipping path is GPU
  compute cull + indirect (v2), or CPU select only for
  instance counts in the low hundreds.
- Frustum + cone culling does most of the near-field work;
  LOD error does the far-field work. Both are needed; neither
  alone is Nanite.

## v2 GPU path (landed, R9 numbers owed)

`src/cluster_gpu.blood`, verb `bench-cluster-gpu [asset] [n]
[frames] [dist] [hiz]`:

- **Geometry pool**: all LOD levels in one vertex/index buffer,
  flat-shaded, per-cluster debug colour, each cluster a
  contiguous index range = one indirect draw unit.
- **Work items**: CPU picks each instance's level by screen
  error (`cluster_pick_level`), packs one 80 B work item per
  (instance, cluster): bounds sphere, normal cone, offset,
  draw range. Level pick is O(instances x levels); the
  per-cluster work moves to GPU. No DAG cut yet, so levels
  never mix inside an instance (no cracks, popping remains).
- **Compute cull** (`cs_cull`, 64/workgroup): frustum sphere,
  normal-cone, Hi-Z occlusion; survivors atomic-append
  (32-bit) into indirect args + counters. One dispatch, no
  CPU readback in the frame loop (counters read once, after
  the bench, for the report line).
- **Draw**: one `multi_draw_indexed_indirect_count` for every
  surviving cluster; vertex shader reads the work item by
  `instance_index` (= first_instance) for the instance offset.
  MSAA off in the bench: Hi-Z needs sampleable depth, MSAA
  depth resolve is a later slice.
- **Hi-Z** (`cs_hiz`): max-depth pyramid, quarter-res base
  (4x4 blocks) + 2x2 max mips to 1x1 in one storage buffer,
  built from the previous frame's depth (Nanite two-pass
  folded across frames). Cluster occluded when its nearest
  depth is behind the max occluder depth over its screen
  rect's mip texels (+0.0005 bias). Frame 0 / hiz=0:
  frustum+cone only, the correctness fallback. Moving-camera
  use needs the previous view-proj + conservative rect
  dilation; bench camera is static, play integration is its
  own slice.
- **Arms**: `all` (every L0 cluster, no cull), `cpu`
  (`cluster_select`-equivalent kept set, args uploaded; CPU
  select ms printed), `gpu` (compute cull + indirect, Hi-Z
  from frame 1). Same scene/camera/resolution; per arm:
  work items, visible, culled frustum/cone/hiz, tris,
  frame-mean ms split encode+wait.
- **Tests**: WGSL validated + SPIR-V 1.0 written headless
  (bnaga, capabilities 0), packing/index-range tiling,
  CPU cull == `cluster_select` kept clusters/tris, Hi-Z CPU
  pyramid max + occlusion rule, params lanes decoded as
  the WGSL struct sees them (below).

Hi-Z culled 0 on the R9 (Jan 1): `screen`/`hiz` are
`vec4<f32>` in WGSL but `hiz_w`/`hiz_h`/`mips` were packed
as u32 lanes. 480's bits read as f32 ≈ 7e-43, the shader's
`u32()` conversion read 0, `cs_hiz` built a 1×1 pyramid
(top-left 4×4 block only), and `hiz_occluded` compared
every cluster against `hiz[0]` — sky depth 1.0, so nothing
was ever behind it. Frustum/cone lanes were correctly
typed, which is why only Hi-Z read zero. Fixed by packing
every `screen`/`hiz` lane f32 (bias stays the one bitcast
lane in `misc.w`, now actually read by the shader);
occlusion sampling also walks the whole mip rect instead
of corners only. R9 retest owed:
`bench-cluster-gpu ... 1` should now report `hiz>0` in an
occluded view; `validate-gpu` cluster arm exercises the
pyramid build on lavapipe (64×64, 2 frames).

Still open from the v2 shape: DAG bake (group-simplify-split,
locked boundaries, quadric error) serialized into
`.atrium-asset`; per-cluster screen-error cut against parent
error in the compute pass; software raster / visibility
buffer only on measured overdraw evidence.

## R9 bench design (dense scene, tris vs ms)

The acceptance bench, run by the user on the R9 (pull-and-run
binary; VM numbers never substitute):

- Scene: dense static set filling 1920×1080 — e.g. 500 instances
  of the highest-tri asset available (or a baked dense prop
  scatter), camera paths: (a) static wide, (b) slow dolly
  100 m → 3 m, (c) interior-style occluded view if available.
- Arms, same scene/camera/resolution (MSAA off, sampleable
  depth): `bench-cluster-gpu` runs all three in one process —
  1. `all`: draw everything at L0;
  2. `cpu`: CPU select + indirect draw of kept clusters;
  3. `gpu`: compute cull (frustum+cone+Hi-Z) + indirect.
  Sweep: `./bin/cannibal bench-cluster-gpu assets/mpfb_female.atrium-asset 500 30 25 1`
  and `... 2000 30 50 1`, plus hiz=0 to price the pyramid.
- Report per arm: frame ms mean/p95 (CPU select, encode, GPU
  wait split like `bench-gpu-crowd`), tris submitted, clusters
  kept/culled, draw count. Sweep instance count
  50 / 200 / 500 / 2000 to find where each arm bends.
- Success shape: arm 2/3 frame ms grows with **pixels covered**,
  not source tris; at 500+ instances it must beat arm 1 by a
  margin that survives p95, with no visible popping at 1 px
  budget on the dolly (user's eyes, screenshot pair).

## Kill criteria

Kill or park Nanite-lite if any of these measure true
(GPU-path specifics first, R9 bench above):

- `gpu` arm frame-mean is not below `cpu` arm at 500+
  instances, or not below `all` at any count where kept tris
  are < 50% of L0 — compute cull + indirect then buys nothing
  over CPU select on this hardware.
- Hi-Z (hiz=1 vs hiz=0) culls < 5% extra clusters in the
  occluded view or costs more frame ms than it saves —
  drop the pyramid, keep frustum+cone.
- Indirect multi-draw count itself is the bottleneck
  (visible clusters in the tens of thousands, wait ms flat
  while tris fall) — then merge args per material run /
  larger clusters (256) before more culling.

- CPU select (v1) costs more than the GPU time it saves at
  realistic instance counts on FX-6300-class CPU, **and** GPU
  cull (v2) does not close the gap on the R9.
- Kept-tri reduction at 1 px budget is < 2× on dense scenes
  (error bound too loose / content too low-tri for clusters to
  matter) after the quadric simplifier lands.
- Popping/cracks at the DAG cut are visible in normal play
  distances and need error budgets so fine the tri saving dies.
- Bake time or baked size grows > 3× the flat asset for the
  same content (streaming budget eats the win).
- The same frame budget is reached cheaper by per-instance
  culling + discrete LOD + impostors (ThreeBlood organs,
  CANNIBALISE.md) — then ship that instead and keep clusters
  only where they measurably win.

## Open questions

- Cluster size on GCN 1.0: 128 (Nanite) vs 64 (ThreeBlood /
  meshlet convention). Smaller = finer cull, more cull work.
  Bench both in v2; v1 constant is one line.
- Error metric: max displacement (v1, loose) vs quadric +
  normal/UV error terms. Silhouette error dominates popping;
  measure on the dolly bench.
- Terrain: stamp terrain already LODs by tile; clusters are for
  props/buildings/characters-at-distance, not a terrain rewrite.
- Streaming: cluster DAG is naturally streamable (coarse levels
  resident, fine clusters paged by screen error) — fits the
  streaming-everything direction, but residency policy is its
  own slice.
