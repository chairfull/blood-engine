# Weather v1

States, transitions, wet ground, gusts, lightning. One
`Weather` value (`src/weather.blood`), no clock of its own:
`weather_step(dt)` advances everything, seeded LCG, so
headless tests are deterministic.

```sh
./bin/cannibal weather-test
./bin/cannibal play --weather rain
./bin/cannibal play --weather storm --time 22
./bin/cannibal play --weather auto   # rotating states
```

States: `clear overcast rain storm snow fog wind` (+ `auto`
CLI rotation, weighted, 75–165 s per state, 25 s blends).
Default clear reproduces the pre-weather frame exactly
(fog sigma = old froxel constant 0.014, cloud coverage =
old default 0.45, sun/grey untouched) — asserted in
`weather_self_test`.

## Model

- **Transitions** blend per-state params (precip, fog
  sigma, coverage, sun dim, sky grey, wind, gustiness,
  lightning rate) with smoothstep; re-targeting mid-blend
  restarts from the nearer state, params never jump.
- **Ground lags sky.** Wetness rises in rain (~25 s to
  soaked), dries over ~3 min; puddles lag wetness both
  ways; snow cover accumulates over minutes, melts slower,
  faster under rain/sun. Starting in rain/snow starts
  part-wet/part-covered.
- **Wind** is one vector (`weather_wind_vector`): mean
  speed × gust envelope (random-walk, retargeted every
  1.5–5 s, amplitude by state), direction veering slowly.
  Every consumer reads the same vector, so gusts agree:
  grass bend (uniform row patched in `gpu.blood`;
  `grass.blood` untouched), cloud drift + coverage, cloth,
  precip slant, thunder position.
- **Lightning** (storm): strike every ~4–15 s, distance
  250–3200 m. Flash is immediate (double-pulse envelope,
  ~0.9 s), thunder is delayed by distance/343 m/s and
  delivered via `thunder_due` + `thunder_gain`; play voices
  it as a spatial noise burst. `weather_force_strike` for
  scripted moments/tests.

## Rendering hooks

`weather_apply_lighting` runs on fresh hour lighting each
frame (it compounds if re-applied): grey/dim sky + sun,
snow-bounce ambient, flash wash, and copies wetness /
puddle / snow / fog sigma / coverage / wind / flash into
`Lighting`. From there:

- `gpu.blood` packs wet/puddle/snow/fog into spare Globals
  `.w` slots (512 B contract unchanged). Lit-set fragment:
  up-facing darkening by wetness, puddle mask from world
  noise (threshold falls as puddle grows, patches spread
  and join) reflecting sky at grazing angles, snow
  whitening with drift noise. PBR fragment: up-facing
  darken + roughness cut (wet sheen), snow dusting.
- **Fog**: froxel inject takes sigma from lighting
  (near field, volumetric tiers); analytic far fog beyond
  100 m in the main fragment, only for sigma above the
  clear baseline, so volumetric-on never double-fogs near
  and clear is byte-identical in behaviour.
- **Precipitation**: CPU particle pool capped at 1100
  (2 tris each in the shared 4096-tri dyn stream). Rain =
  velocity-aligned streaks, snow = eye-facing flakes;
  spawn box follows the player, biased upwind. A GPU
  instanced precip pass is the scale-up path, gated on
  R9 numbers like the rest.

## NPC hook

`weather_shelter_urgency` (rain/storm high, snow mild,
fog/wind ~0) + `npc_weather_shelter(world, urgency)`:
orders group leaders home (companions follow via slot
goals), skips mounted/possessed/already-home. Play calls
it throttled (≥0.45 urgency, every 6 s) and logs orders;
when weather clears the brain's decide-on-arrival resumes
wandering. Shelter = home anchor for now; roofed-volume
shelters replace the target when interiors exist.

## Not v1

Temperature/seasons, wetness on characters beyond PBR
sheen, rain sound loop (thunder only), splashes/ripples,
snow footprints, weather save/load, per-region weather
(ring worlds), GPU precip. R9/FX-6300 verdict owed for
look + frame cost; VM numbers are CPU-only.
