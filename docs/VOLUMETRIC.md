# Volumetric fog / light shafts (froxel)

GTA-style many-light volumetrics sized for the R9
(GCN 1.0): a camera froxel grid lit by the sun and the
same clustered point/spot/area lights as the surface
shader, composited with scene depth, plus emissive
bloom. `play --volumetric off|low|med` (default low),
`bench-volumetric [tier] [frames] [lights]`.

## Pipeline

1. **Inject** (compute, 1 thread/froxel): height-fog
   density (exponential falloff, 18 m scale, 2-octave
   value-noise breakup, wind drift) × lighting —
   sun with Henyey-Greenstein phase (g 0.45) and
   cascade-shadow sampling (manual 4-tap compare in
   compute, so shafts break around occluders),
   clustered lights from the 16×9×16 froxel lists
   (spot cones read as shafts; area lights use the
   same LTC-approx closest point as the surface),
   sky ambient. Temporal: last frame's inject grid is
   reprojected into this frame's froxels and blended
   (0.87 low / 0.90 med, history clamped to a band
   around current). Jitter is a static per-froxel hash
   (no time term): the old golden-ratio time jitter
   sawtoothed ~4 Hz through the steep near-lamp
   gradient -- lamp shimmer, worse closer. Lamp
   attenuation is prefiltered by froxel cell footprint
   for the same reason; cluster assignment carries a
   +1 m margin (shaders cull exact) so cached lists
   can't pop a lamp at a tile/slice edge.
2. **Integrate** (compute, 1 thread/column):
   front-to-back inscatter + transmittance over
   exponential depth slices, 0.5–128 m.
3. **Post** (fullscreen): scene renders offscreen when
   volumetric is on — Rgba8Unorm LDR by default, or
   Rgba16Float linear HDR with `CANNIBAL_HDR=1` (opt-in:
   grass/tree/world-UI/cloud passes write raw LDR-range
   colour into the scene target and would shift under a
   default-on tonemap move; Rgba16 MSAA unverified on
   R9). Post samples scene + depth, trilinearly reads
   the integrated column at scene depth,
   `out = scene·T + inscatter`. LDR: soft shoulder, then
   bloom. HDR: bloom from linear HDR (threshold
   1.0–1.8 vs LDR 0.82–1.0), then ACES + exposure
   (`CANNIBAL_EXPOSURE`, default 1) + gamma here; main
   shader skips its in-shader ACES (params2.y sign).
   Quarter-res bloom, separable 5-tap blur.
   World-tested UI draws in the scene pass (fogged
   naturally); top/screen UI draws after post, crisp.

Storage buffers, not 3D storage textures: rgba16f
storage-image write is feature-gated on downlevel
devices; buffers + manual trilinear run everywhere
the clustered lights do.

## Tiers / R9 budget

| tier | grid | froxels | target |
|---|---|---|---|
| low | 96×54×32 | 166k | ≤ 0.8 ms |
| med | 128×72×48 | 442k | ≤ 1.8 ms |

Targets, not measurements: `bench-volumetric` on the
R9 decides (encode+wait split, 64 demo lights default).
Play exit line reports `gpu-vol` encode ms and
`up-vol` upload bytes/frame (uniform only, 448 B).
Off = direct-to-surface render, zero post cost.

## Honest limits

- Default scene is LDR (ACES in the main shader), so
  default bloom is an LDR bright-pass. HDR post exists
  behind `CANNIBAL_HDR=1` (above); making it default
  needs grass/tree/UI/cloud colour-space fixes + an R9
  Rgba16-MSAA verdict. Volumetric off = direct LDR
  always (no composite to tonemap in).
- Sun shadow in inject is 1 cascade, 4 taps, no PCF
  radius/blend — shafts are soft by grid resolution.
- Fog far is 128 m; beyond that the sky/horizon fade
  carries atmosphere. Density fades 96–128 m, no pop.
- Temporal history is inject-space: fast turns can
  smear for a few frames; reprojection validity
  (frustum/depth range) cuts history outside view.

Ship gate: `validate-gpu` play arm forces volumetric
med + HDR (Rgba16Float scene + inject/integrate/bloom/
post at 64×64, MSAA picked against Rgba16Float) and a standalone froxel arm runs
`bench-volumetric` shape at 64×64. No ship without it.
