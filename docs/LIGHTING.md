# Lighting — cascades, clustered lights, day/night (slice 6)

Shadow cascades with a static cache, clustered point/spot/
area lights, a day/night sun cycle and sky-probe ambient,
feeding the PBR BRDF (docs/PBR.md). Technique credit:
ThreeBlood organs census (docs/CANNIBALISE.md) — clustered
lighting, CSM practical splits, static shadow cache with
caster signature, LTC area lights. No code copied.

```
atrium bench-lights [n] [hour] [doc]   # CPU bench, default 256 @ 19.5
atrium play --lights N --time H [--cycle] [--stream]
```

Acceptance demo: `play --lights 256 --time 19.5 --uncapped`
— 256-light pad at dusk, frame-mean on the R9 is the number
that counts (not measured on the VM; no VM render exists
for this slice, by instruction).

## Model

State lives in `Lighting` (`src/lighting.blood`, carried by
`SceneDraw`): hour, sun/moon direction + radiance, sky
colours, probe ambient, light list, shadow far plane,
static caster signature. Pure CPU: cascade fitting,
froxel assignment and the cache plan are unit-tested
headless; `src/gpu.blood` owns buffers/textures/shader.

**Day/night.** `--time H` (0–24, sunrise 6, sunset 18;
default 10.2, near the old studio key so studio shots keep
their modelling). Sun elevation peaks ~53° at noon,
azimuth sweeps east→west; radiance is warm/dim at the
horizon, ~2.75 neutral at noon. Below the horizon the
shadow light becomes dim blue moonlight from the mirrored
azimuth at a safe elevation, so cascades stay well-formed
all night. Sky colours keyframe night/dawn/day by sun
elevation; the sky shader adds a sun/moon disc + halo and
hash stars at night. `--cycle` advances time (1 game hour
per 120 s); default is fixed at H for comparable benches.

**Probe ambient / GI probes.** Sky average pre-scaled
(0.48) is the fallback ambient. On top: a CPU-baked
irradiance probe grid (16×4×16, 8/4/8 m spacing, centred
on the camera target, snapped to cells) — sky ambient ×
height visibility + sun ground-bounce + clustered-light
bounce (same attenuation/spot/area mirrors), rebaked
only on time/light/centre-cell change. Sampled
trilinearly in the vertex shader (group 2 binding 2),
edge-faded to sky ambient; zeroed buffer = strength 0 =
fallback, never black. No occlusion term yet (interiors
leak sky, like clustered lights). Specular env stays
the procedural-sky lobe. Dawn/dusk sun↔moon is a smooth
blend (sun_up −0.05..0.18), no branch pop.

**Cascades.** 3 cascades, 2048² depth array, practical
(uniform/log, λ=0.9) splits over 0.5 m..shadow_far.
Each cascade ortho-fits its frustum slice's bounding
sphere and **texel-snaps** its centre in light space, so
sub-texel camera motion leaves the map bit-identical.
Fragment selects by view depth, blends across the tier
blend band before each split, fades to lit over the far
fade range, edge-fades at the cascade UV border (no hard
box line), 12-tap rotated Poisson PCF with PCSS-lite
radius growth per cascade layer, contact-shadow taps in
the near cascade, normal offset ~1.5 texels.
Set/terrain, dynamic props and characters all cast
(hair still does not).

**Shadow tiers** (`play --shadows low|med|high|ultra`,
default **high**; bench-lights prints the sweep). Map
size is 2048²×3 on every tier — tiers trade coverage and
softness, not VRAM. λ=0.9 keeps the near split tight
(~15 m) even as far stretches, so extra range lands in
mid/far where texels are coarse and the fade hides it:

| tier | far | splits m | blend | fade from | PCF r | NPC far |
|---|---|---|---|---|---|---|
| low | 140 m | ~8/29/140 | 18% | 112 m | 1.0 | no |
| med | 220 m | ~11/41/220 | 25% | 172 m | 1.5 | yes |
| high | 320 m | ~15/55/320 | 30% | 230 m | 2.0 | yes |
| ultra | 480 m | ~21/76/480 | 35% | 326 m | 2.5 | yes |

Before this, play ended shadows at 140 m and NPC shadows
at the ~39 m mid split — a visible hard cut close by.
Now NPCs cast into the far cascade on med+ (stagger +
dynamic budget keep redraws bounded; a coarse blob at
100 m beats a cut), and every boundary fades. Static far
shadows are cache hits until sun/drift, so the 320 m
coverage is near-free per frame; fragment cost is
≤36 compare taps in the near blend band
(2 cascades + contact), 12 elsewhere. A baked static far-shadow/lightmap layer is
the next step if far texels (~32 cm at high) read too
coarse — not built; the fade covers it for now.

**Static cache + stagger.** Per-cascade cache state
(sun direction, snapped centre, radius, static caster
signature sampled from the set tri stream). A cascade
redraws when an input changed — sun move, centre cell
change, set rebuild (streaming residency) — or, if it
contains dynamic casters, on its stagger interval
(3/6/12 frames + max 1 dynamic redraw/frame: R9 measured
1.43 redraws/frame at 1/2/4, target <0.6 typical).
A cascade with no dynamic casters and unchanged inputs
is a cache hit indefinitely: static terrain/set shadows
cost nothing per frame until the sun moves. This is the
ThreeBlood static-cache organ adapted to one shared map
per cascade (no separate static/dynamic maps: 3×2048²
Depth32 = 50 MB; a second set would double it).

**Clustered lights.** Cap 256 lights (point/spot/area).
CPU froxel assignment: 16×9 screen tiles × 16 log depth
slices (0.5–256 m), ≤48 lights/cluster, overflow counted
and dropped. A light's view-space bounding box is
projected conservatively; the shader distance-culls
exactly. Lists + lights upload as read-only storage
buffers (16 KiB + 451,584 B), cache-keyed by camera/
lights signature so a still camera uploads nothing.
Fragment reads only its cluster: windowed inverse-square
attenuation, spot smoothstep cone, area lights via an
**LTC approximation** — closest rect point, form factor
`area/(area+πd²)`, facing term, roughness-widened rect —
no fitted LTC tables (the tables are the upgrade path).
Clustered lights feed the same GGX `pbr_direct` as the
sun; they cast no shadows (shadowed/area split matches
ThreeBlood's).

**Lit set.** Terrain/set triangles are baked-colour, not
albedo, so they relight by modulation (mode 8): baked
colour × day factor × cascade-shadow term + clustered
diffuse pools + night ambient floor. Day look is
preserved at the default hour; night dims and torches
pool. A colour channel >1.05 is the emissive convention
(demo fixtures, unlit at any hour). Full set relighting
needs an albedo set stream — roadmap below.

**Demo rig.** `--lights N` places N deterministic lights
around the town pad (golden-angle spiral): 5/8 torch
points, 2/8 down-spots on posts, 1/8 area rects as lit
windows/doorways facing the pad, with post + emissive
head fixtures (static set in play, dynamic stream in
`--stream`). Default `--lights 0` preserves the old
baseline exactly.

## Uniform/storage contract

Globals grew 272 B → **512 B** (5 mat4: view-proj, 3
cascade VPs, model; 12 vec4: camera, sky, params, sun,
ambient, splits, radii, camera basis), stride = size.
Group 1: cascade depth array + comparison sampler.
Group 2: lights + froxel storage buffers. All sizes are
contract-asserted in tests (the 272 B lesson).

## Measured (VM, Jan 1 2027; no GPU numbers)

`bench-lights` on the VM (shared/contended, spawn camera
over the pad, 200 reps): 256 lights (160 point/64 spot/
32 area) assign mean **0.20 ms**, 8,808 assignments over
439 nonempty froxels, overflow 994 attempts (nearest
lights claim slots first); 64 lights assign **0.052 ms**,
overflow 3. Cascades at 140 m far: splits 14.2/39.4/140 m,
texels 1.17/3.61/12.4 cm; plan simulation 240 frames:
dynamic worst case redraws 240/120/60, fully static 1/1/1
(cache hits thereafter). Draws/frame: main 27, shadow
avg 40.25 worst case (set 141k tris, ~247k shadow tris/
frame avg excl. characters — per-cascade caster culling
is roadmap). `blood check` ok, `blood test` 485 passed
(479 + 6 lighting), generic build `atrium` 10,149,288 B /
`atrium-runtime` 372,472 B, 0 AVX ymm/zmm in both.
R9 frame ms for the 256-light dusk scene, cascade shadow
cost vs the old single map, and storage-buffer cost on
RADV/GL are owed — no VM render exists for this slice.

## Caveats

- No VM render: shader/storage/array paths are
  compile-checked and unit-tested only. First render is
  the R9 verdict (black screen = check Globals 512 B
  binding, group 2 storage, depth-array sampling first).
- Storage buffers in the fragment stage need Vulkan or
  GL 4.3-class; the old GL 3.3 floor no longer holds for
  the lit path (R9 RADV is Vulkan; GL fallback unproven).
- Set modulation is not relighting: baked shading/fog
  stay in the colour, sun direction does not re-shade
  terrain facets, clustered pools use the tri normal.
- Far-cascade dynamic shadows update at 15 Hz (stagger);
  a fast NPC crossing the far split can lag its shadow.
- Per-cluster cap 48: dense torch clusters overflow
  (counted in bench-lights) and dropped lights pop by
  assignment order, not importance.
- Area lights are an LTC approximation, not LTC: no
  fitted tables, rect tangent derived from the normal
  (no authored rect orientation), no specular streak
  shaping beyond the closest-point GGX.
- Clustered lights cast no shadows; interiors leak light
  through walls within radius.
- Shadow array is 50 MB VRAM; cascade size is fixed
  2048² regardless of tier.

## Current state, plainly

What exists today: PBR GGX direct + procedural-sky env on
characters/props (docs/PBR.md, one sampled map set, no
baked probes), 3 cascade shadow maps with static cache +
stagger, up to 256 clustered point/spot/area lights (no
shadows on those), day/night sun/moon + sky, terrain/set
relit by baked-colour modulation (not true relighting).
What does not exist: occluded/baked GI (probes above are
analytic, no geometry term), shadowed clustered
lights, height fog, and any volumetric pass in play --
cloud/smoke below is CPU reference + standalone WGSL,
not wired, no R9 number yet.

Draw distances: camera far plane 2500 m (play), shadow
cascades 0.5 m..320 m in play at high tier (12 m studio), clustered
lights assigned over 0.5..256 m, cloud march clamped at
2200 m with distance fade over the last 25% so the slab
never pops at the far plane. Beyond the tier far (320 m high) shadows
are fully faded; beyond 256 m no clustered lights; the sky/cloud
layer is the only thing meant to read at kilometre range.

## Volumetric cloud / smoke v1 (design, not wired)

`src/cloud.blood`: CPU reference raymarch of a height-slab
density field (220..420 m default) -- deterministic tileable
fbm value noise (no textures), coverage remap, wind
advection, per-step sun transmittance march (self-shadowed
bases, bright tops), Henyey-Greenstein phase (g 0.55
default, silver lining toward the sun), front-to-back
premultiplied composite, distance fade before the march
clamp. Smoke is the same integrator over an analytic plume
(`SmokeEmitter`: radius/height/density/rise/wind/erosion/
tint/soft-fade) with `smoke_soft_fade(scene_depth,
smoke_depth, fade_dist)` -- geometry at/in front of the
smoke gives 0, fade_dist behind gives 1, smoothstep
between -- plus a near-camera fade so standing in smoke
does not white out. `cloud_bench()` times the CPU march
over a 24x14 ray grid per tier; that is a reference cost,
never a GPU frame number.

Quality tiers (`cloud_quality_steps`): low 16 view steps
at quarter res, medium 32 at half res, high 64 at half
res + temporal reprojection; sun march 4/6/8 steps.
`CLOUD_WGSL` is a standalone fragment module (own
`CloudUniforms`, entry `fs_cloud`, premultiplied output,
scene-depth texture for soft fade + march clamp) for the
wiring slice: half/quarter-res fragment or compute pass,
blue-noise start offset rotating per frame, temporal
reprojection with history clamp (TRAA-lite pattern,
particles.blood), depth-aware bilateral upsample to full
res, composite over sky+scene. Sun colour/direction and
ambient come from this lighting cycle so clouds, PBR
direct and probe ambient agree; cloud cover feeding back
into probe ambient / sun dimming is a later coupling, not
v1. Kill criteria: medium half-res over ~2 ms on the R9
at 1080p, or visible temporal ghosting on fast turns at
64 steps, drops to quarter-res 16-step + stronger
temporal, or sky-only clouds with no smoke volume. A
full-res march on GCN 1.0 is never the plan.

## Roadmap

1. R9 numbers: 256-light dusk frame ms, cascade redraw
   cost, assign+upload on FX-6300; tier cascade size /
   cluster cap from those.
2. Importance-sorted cluster overflow; compute-shader
   assignment if CPU assign ms matters at 256.
3. True LTC tables + authored rect orientation; shadowed
   spot lights (atlas) for hero interiors.
4. Albedo set stream (terrain/set relight properly,
   per-vertex normals already there); hair shadow casting.
5. Occlusion-aware probes (geometry visibility term);
   volumetrics for torch glow.
6. Separate static/dynamic shadow maps if the stagger
   shows; per-cascade caster culling (set tris are drawn
   whole into every redrawn cascade today).
