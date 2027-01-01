# Grass / plants

GPU-instanced blades + cards. The Godot pain points —
per-instance CPU cost, alpha sorting, no density LOD —
are designed out:

- **One instanced draw.** Geometry generated in the vertex
  shader from `vertex_index` (3-segment tapered strip,
  15 verts / 5 tris); no vertex buffer.
- **32 B/instance**, uploaded once per field rebuild
  (ring recentre), never per frame. Wind and interaction
  bend are vertex maths from uniforms (≤8 actors:
  player + near NPCs).
- **Alpha-test only** (`discard`), depth write on, no
  sorting, no transparency pass. Cards/impostors are
  procedural stripes in the fragment shader.
- **Placement from stamp data**: biome splat (grass 1.0,
  forest 0.65, sand 0.06, rock/snow 0), slope, road mask,
  water. Deterministic: same tile + centre + tier = same
  field. CPU placement is the parity reference; compute
  placement uses the same acceptance rule.
- **LOD density rings**: blade <18 m (keep 1.0), thinned
  blade <38 m (0.35, width ×1.7), card <70 m (0.12, ×3.2),
  impostor to radius (0.04, ×5.5). Hash thinning + width
  compensation keeps coverage while count falls ~d².
  Edge fade shrinks blades into the splat colour.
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
field in the main pass (`gpu_play_set_grass` in
gpu.blood, same pipeline/buffers at play format/MSAA),
recentring + re-uploading when the player leaves the
inner 0.35-radius ring. Banner reports instance count.
