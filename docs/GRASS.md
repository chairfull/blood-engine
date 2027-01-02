# Grass / plants

GPU-instanced blades + cards. The Godot pain points —
per-instance CPU cost, alpha sorting, no density LOD —
are designed out:

- **One instanced draw.** Geometry generated in the vertex
  shader from `vertex_index` (3-segment tapered strip,
  15 verts / 5 tris); no vertex buffer.
- **32 B/instance in world-anchored 16 m tiles** in a
  fixed GPU slot pool (med 112 slots × 3840). Buffers and
  pipelines are created once; walking places/uploads only
  new edge tiles, budgeted ~1 tile/frame, retained tiles
  bit-identical. No field regen, no recentre spike. Wind
  and interaction bend are vertex maths from uniforms
  (≤8 actors: player + near NPCs).
- **Alpha-test only** (`discard`), depth write on, no
  sorting, no transparency pass. Cards/impostors are
  procedural stripes in the fragment shader.
- **Placement from stamp data**: biome splat (grass 1.0,
  forest 0.65, sand 0.06, rock/snow 0), slope, road mask,
  water. Candidate grid is world-anchored (hash from world
  cell indices, never centre-relative): same world tile +
  tier = same instances forever, from any centre.
- **LOD density rings in the shaders**, not placement:
  tiles place full density; cull thins by phase hash vs
  continuous keep(dist) (1.0 <14 m → 0.35 → 0.12 → 0.04,
  smoothstep bands at 18/38/70 m), vertex scales blades
  in/out across the band and widens far cards (×1.7/3.2/
  5.5), card stripes fade in 30–46 m. Approaching grass
  grows; nothing pops at ring boundaries. Edge fade
  shrinks blades into the splat colour at the rim, where
  new tiles also arrive.
- **Compute cull → indirect draw** (`cs_cull` frustum +
  radius compaction, atomic count into indirect args).

## Tiers / R9 budget

| tier | radius | density | cap | target |
|---|---|---|---|---|
| low | 45 m | 14/m² | 60k | ≤0.8 ms |
| med | 75 m | 30/m² | 180k | ≤1.5 ms |
| high | 110 m | 55/m² | 420k | ≤3 ms |

Targets are 1080p frame cost on the R9, to be measured —
not claimed. Kill criteria: med >1.5 ms → cut density
before radius; visible ring pop → widen fade band.

## Verbs

```sh
./bin/cannibal bench-grass med 60
./bin/cannibal bench-grass low 60
./bin/cannibal play --uncapped --npcs 50 --grass
./bin/cannibal play --uncapped --npcs 50 --grass=high
```

`bench-grass` is a real GPU draw (offscreen, compute cull
+ indirect, encode/wait split). `play --grass` draws the
tiles in the main pass (`gpu_play_grass_init` once +
`gpu_play_grass_upload` per new tile, gpu.blood, play
format/MSAA). Exit line counters: `grass-recentres`,
`grass-tiles`, `grass-upload-bytes` (instance bytes for
new tiles only; a tile crossing should add ~one edge
column over a few frames, not a field).
