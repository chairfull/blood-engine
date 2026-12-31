# Navigation — grid A* over the terrain mask

Cannibalised from virajshoor/bloodengine
`engine/scene/src/navigation.blood` (MIT, © 2026 Viraj Shoor;
ATTRIBUTION.md, census in CANNIBALISE.md), adapted to our
types. Their arbitrary-graph/multi-map server is not taken:
one grid per terrain tile is the v1 shape. No navmesh from
geometry — the bake's walkable mask is the graph, so render,
collision and nav read one bake and cannot disagree
(TERRAIN.md). Recast-style navmesh stays a later port for
buildings + terrain together.

## Shape (`src/nav.blood`)

- `NavGrid`: cols×rows cells, `cell` metres, world origin at
  cell (0,0)'s min corner. Neighbours are implicit (8-way,
  diagonals never cut a blocked corner) — no edge list, which
  at 512×512 would be ~2M edges for zero extra information.
- Layers: `base` (terrain walkable) + `blocked` (dynamic
  obstacles) + `base_cost` (roads 0.6, else 1) × `cost_mult`
  (dynamic). Clearing obstacles touches only the dynamic
  layer: a removed prop can never unblock water or a cliff.
- `NavScratch`: generation-stamped g/came/closed arrays +
  binary heap. After the first query sizes it, queries
  allocate nothing except growth of the caller's out path;
  reset is O(1) (stamp bump). One scratch per querying
  thread/agent-group; share it across sequential queries.
- Waypoint y is the bake height at the cell; exact start/goal
  positions are kept when the first/last segment stays
  walkable. The mover still grounds the character
  (`tile_sample`) — nav is XZ truth, not a floor.

## API (slice 2: NPC in play)

```blood
let grid = nav_from_doc(doc, 256u64)   // or nav_from_tile(tile)
let scratch = nav_scratch_new()
let raw = Vec.new<V3>()
let cost = nav_find_path(grid, mut scratch, from, to, mut raw)
                                       // -1 = unreachable
nav_smooth_path(grid, raw, mut smooth) // string-pulling

let agent = nav_agent_new(speed, arrival, radius)
nav_agent_set_target(mut agent, grid, mut scratch, pos, to, mut raw)
let vel = nav_agent_next_velocity(mut agent, pos)  // XZ, y=0
nav_agent_finished(agent)
nav_agent_distance_left(agent, pos)
nav_avoidance_velocity(pos, vel, neighbours, radius)

nav_set_walkable(mut grid, ix, iz, false)        // door/prop
nav_set_walkable_at(mut grid, pos, false)
nav_set_box_obstacle(mut grid, min_x, min_z, max_x, max_z, false)
nav_clear_obstacles(mut grid)
nav_set_cost(mut grid, ix, iz, mult)  // mud, crowds, danger
nav_set_cost_box(mut grid, min_x, min_z, max_x, max_z, mult)
nav_nearest_walkable(grid, pos)       // snap out of blocked
nav_segment_walkable(grid, a, b)      // line-of-walk test
nav_walkable_at(grid, pos)
```

Endpoints snap to the nearest walkable cell (expanding ring),
so an NPC standing in a doorway cell or a target inside a
lake still gets the closest honest path; cost is in
cost-metres (length × multipliers), `nav_path_length` is
plain metres.

Avoidance is neighbour repulsion + stable right-hand
deflection, speed-clamped — not RVO/ORCA. Enough for pairs
passing in a street; revisit if crowds jam.

## Verb

```
./atrium nav-test [doc] [tile_n]   # default terrain/demo.stamps 256
```

Prints grid/walkable counts, bake + grid-build ms, three
sample queries (cost, smoothed length, raw/smooth waypoint
counts, query µs), a 20× repeat mean (scratch reuse), then a
box-obstacle wall across the map, re-query, clear, re-query.
CPU timing only; no render. Numbers name the machine that
ran them — VM numbers are not R9/FX-6300 numbers.

## Not yet

Multi-tile stitching (border cells as portals), interior
grids merged with terrain, path invalidation when an obstacle
lands on a live path (agent re-query is the caller's call),
flow fields for crowds, navmesh. Each lands with a number.

## Measured (VM, generic build, 2026-12-31)

`nav-test` demo doc, 256² (3.9 m cells, 42,244/65,536
walkable): west-road→east-road 890 m, 211 raw → 7 smoothed
waypoints, repeat mean ~1.3 ms/query; town-pad→east-valley
1,292 m, 316 → 12. 512²: same routes, repeat mean ~8.3 ms.
Cross-map queries are occasional NPC repaths, not per-frame;
per-frame cost is agent following + avoidance.

Connectivity finding: the demo mask's road is a causeway —
a 20×40 m box on it seals west↔east entirely (cost −1,
clearing restores the exact prior cost), and the town pad
does not connect to the road component at 256² or 512².
Nav reports the mask honestly; if NPCs must walk pad→road,
the bake's slope threshold / road shoulder is the knob, not
the pathfinder.
