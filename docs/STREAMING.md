# Streaming cells — residency, no loading bars

Goal (AAA-ROADMAP slice 4): world, assets and characters
stream by residency budget; portals stream another region
through a doorway. No scene-swap loading screens, ever.

## v1 (landed, CPU/headless proof)

`src/stream.blood`, verbs `stream-test [doc]` and
`play --stream [doc] [w] [h] [frames]`.

- **Cells.** Two regions, each 4×4 cells of 250 m over the
  1 km stamp document (32 cells total). Region 1 is a
  deterministic variant of the same document (mirrored
  stamps/roads, seed +777, water +0.8); a second authored
  document drops in unchanged.
- **Tiers.** FULL ring (Chebyshev ≤1 around the player:
  tile + scatter props + characters), HLOD ring (≤2: tile
  only, stride from the slice-3 cluster screen-error model —
  `cluster_pick_level` on a proxy grid chain scaled to the
  cell, clamped stride 4–8), evicted beyond. Player cell
  stride 1, FULL ring stride 2.
- **Bake on demand.** `terrain_bake_at(doc, n, ox, oz, size)`
  bakes one cell window (65×65) of the stamp field. Noise and
  stamps are world-coordinate, so neighbouring cells agree on
  shared edges (asserted in `stream-test`). Deterministic:
  evict + rebake reproduces the identical heightfield hash
  (asserted). At most 2 bakes per residency update,
  nearest-first, player cell first — crossing a boundary
  amortises the ring instead of hitching on it. Frees and
  downgrades are immediate.
- **Budget.** Resident bytes = tile arrays + tri estimate
  (240 B/tri) + FULL props + resident character records +
  shared character asset counted once while any character is
  resident (asset residency by refcount). Default 16 MB (holds both portal rings).
  Wants are capped to budget before applying (farthest want
  reduced first; player + portal-destination cells never),
  so residency is stable — no upgrade/downgrade thrash or
  per-frame tris rebuild. A tight 4 MB budget is asserted in
  `stream-test`.
- **Characters.** 2 records per cell (64 total), home point
  deterministic per cell. Resident only while their cell is
  FULL; phase advances only while resident and is preserved
  dormant across eviction and portal crossings (asserted).
  In `play --stream` resident characters draw through the
  crowd instances with deterministic wander; the nav NPC
  world is not part of stream mode yet.
- **Portal.** Doorway volume at the town pad (posts, lintel,
  glow quad; colour flips per region). Within 70 m the
  destination region's ring prefetches under the same budget,
  so crossing needs no bake burst (asserted ≤2, typically 0).
  Crossing swaps region + cell set in place: player
  yaw/pitch/dist/ticks and character records preserved, exit
  south of the far doorway (no bounce), residency recomputed
  around the exit. No load, no scene swap.
- **Render path.** Resident current-region tris rebuild the
  GPU set buffer only when residency changes
  (`gpu_play_rebuild_set`), never per frame; portal prop and
  HUD (frame ms, cells FULL/HLOD, memory MB, region, chars,
  pending) are per-frame. Prefetched other-region cells are
  resident but not drawn — no portal stencil view yet.

## Caveats (honest)

- Road node heights sample the cell window clamped outside
  it, so a road crossing a cell edge can seam by the clamp
  error. Fix: analytic road height field shared by cells.
- Set-buffer rebuild on residency change is a CPU mesh build
  + buffer upload; measured tris build in `stream-test`, GPU
  upload cost is an R9 number still owed. Async/double-buffer
  upload is the next step if it hitches.
- No physics boxes / pawn props / nav NPCs in stream mode;
  terrain grounding + slope rules only (same constants as
  `play_step`).
- Bake is synchronous-but-amortised (≤2 cells/update), not a
  worker thread. Blood scheduler offload is the upgrade path
  if bake ms/cell grows with richer stamps.
- Memory accounting is an estimate (tile arrays exact, tris
  at 240 B/tri), not an allocator census.

## Numbers

`stream-test` prints traversal residency per waypoint,
resident min/max, bytes vs budget, bakes/evictions/
downgrades, bake ms avg/max per cell, max bakes per update,
shared-edge gap, HLOD strides, tight-budget result, portal
prefetch/crossing bakes, resident tris + build ms. VM CPU
numbers are labelled as such; the R9 acceptance is
`play --stream` frame-mean/p95 + crossing hitch on the
FX-6300 + R9 machine (owed).

## Roadmap

1. Async bake + upload (worker, double-buffered set), portal
   stencil view-through, analytic road heights.
2. Texture/asset streaming by the same budget (mip residency),
   character asset eviction when refcount hits zero for real
   (today: accounting only, asset stays loaded).
3. Nav/physics per cell (walkable mask already bakes per
   cell), NPC root records on cell residency, pawn props as
   cell content.
4. Bigger worlds: cell grid from document size, HLOD merged
   far ring (one draw), clipmap terrain inside FULL cells.
5. Save: resident set is derived state; save player + region
   + character records only.
