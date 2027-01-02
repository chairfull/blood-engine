# Snow

`src/snow.blood` — CPU field + Tri-stream emission (particles
contract; no GPU pipeline). Verbs: `snow-test`, `shot-snow`.

- Field per cell: `depth` m, `cleared` 0..1 mask, `indent`
  0..1, `obstacle` 0..1, `base` height (seat on terrain tile).
- `snow_step(dt)`: accumulation (`rate`, slower on cleared /
  obstacle tops), melt, wind drift, indent fill, cleared
  refill, footprint ageing.
- Drift: cells shed loose snow downwind; obstacle lee sheds
  less, so drifts pile there. Mass-conserving.
- Clearing hook: `snow_clear` / `snow_clear_path` write the
  mask, cut depth, bank removed snow on the rim, return m³.
- Footprints: `snow_walk_step` (alternating, footfall-timed by
  caller) stamps boot-ellipse indent + decal record; no print
  on cleared ground; fills under snowfall, expires.
- Queries: `snow_surface_y` (foot IK), `snow_speed_factor`
  (deep uncleared snow slows), depth/cleared/indent samplers.
- Snowfall: constant-count flakes in a camera box, terminal
  fall + sway + wind, wrap; billboards fade to sky by distance.
- Breath: cold-air exhale puffs, exertion cycle, expand/rise/
  wind; none above 8 °C.
- Ground mesh: cover blend earth→snow, cleared packed grey,
  indent blue-shadowed hollow, sparkle glints, print decals.

Next: GPU upload of the four arrays (depth/cleared/indent/
obstacle) as a terrain-detail texture; play wiring (footfall
events, shovel interaction, weather rate/wind).
