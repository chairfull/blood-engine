# Trees / foliage

GPU-instanced procedural pine + birch. Same architecture
as grass (docs/GRASS.md), separate system
(src/trees.blood; grass.blood untouched):

- **One instanced draw.** Geometry generated in the
  vertex shader from `vertex_index` (126 verts/tree, no
  vertex buffer): 3-sided tapered trunk + pine cone
  tiers (3/4/5 by variant) or birch canopy blobs (2/3).
  Variant, lean, tint, height and canopy radius come
  from the instance hashes — 3 procedural variants per
  species, no assets.
- **32 B/instance in world-anchored 32 m tiles** in a
  fixed GPU slot pool (med 192 slots x 28). Buffers and
  pipelines created once; walking places/uploads only
  new edge tiles, budgeted 400 candidates/frame,
  retained tiles bit-identical.
- **LOD in the same draw**: full geometry <70 m,
  crossed alpha-test cards 95-170 m, camera-facing
  impostor quad >210 m. Bands crossfade by screen-door
  dither (`discard` vs weight), rim dither-fades at the
  field radius. No sorting, no transparency pass;
  card/impostor silhouettes are procedural (tiered
  triangle pine, ellipse-blob birch, pale birch trunk).
- **Compute cull -> indirect draw**: bounding-sphere
  frustum test (tall trees never cull on root alone) +
  radius, atomic compaction into indirect args.
  Render bind group excludes the args buffer (the grass
  usage-conflict lesson); visible is read-only in
  vertex (no VERTEX_WRITABLE_STORAGE).
- **Placement from stamp data**: biome (forest 0.92,
  grass groves only where clump value-noise runs high,
  rock 0.05, sand 0.02, snow 0.01), slope (full to
  0.45 rise/run, zero at 0.85), road mask, water.
  Species by biome/slope: steep/rock pine, grass
  groves and shore birch. Candidate grid world-anchored
  (hash from world cell indices): same tile + tier =
  same trees forever, from any centre.
- **Wind sway** in vertex maths: gust + per-tree phase,
  bend ~ height^2 scaled by tree height, root pinned;
  birch canopy adds fast flutter. Cards/impostors sway
  by the same curve so silhouettes never detach.

## Tiers / R9 budget

| tier | radius | spacing | cap | target |
|---|---|---|---|---|
| low | 140 m | 9 m | 2.5k | <=0.5 ms |
| med | 220 m | 7 m | 6k | <=1.0 ms |
| high | 320 m | 5.5 m | 12k | <=2 ms |

Targets are 1080p frame cost on the R9, to be measured
by `bench-trees` there — not claimed. Kill criteria:
med >1.0 ms -> cut radius before spacing; visible LOD
dither shimmer -> widen bands / temporal hash.

## Verbs

```sh
./bin/cannibal bench-trees med 60
./bin/cannibal bench-trees low 60
./bin/cannibal shot-trees trees.png med
./bin/cannibal play --uncapped --npcs 50 --trees
./bin/cannibal play --uncapped --npcs 50 --trees=high --grass
```

`bench-trees` is a real GPU draw (offscreen, compute
cull + indirect, encode/wait split, last frame to
`bench-trees.png`) and prints the pine/birch + LOD
census. `play --trees` draws the tiles in the main
pass (`gpu_play_tree_init` once +
`gpu_play_tree_upload` per new tile, gpu.blood, play
format/MSAA). Exit line counters: `tree-recentres`,
`tree-tiles`, `tree-upload-bytes`. `validate-gpu`
includes a trees arm (bench pipelines, 64x64).

Not yet: tree shadows (not in shadow cascades), trunk
collision/nav blockers, seasonal colour, falling
leaves. Next slice candidates, in that order.
