# Night demo — Lantern Row

```sh
./bin/cannibal play --demo            # dusk village, 3-quest chain
./bin/cannibal play --demo --time 12  # same village, noon
./bin/cannibal quest-test             # both quest docs, headless
./bin/cannibal replay                 # incl. full demo chain expects
```

`--demo` turns the town pad approach into an authored small
area: a lamp-lit lane south of the pad (bakery, storehouse,
inn, cottages, market stalls, well, bell tower, fences,
crates/barrels, entrance + place signs, 8 lamps with real
clustered point lights). Set triangles join the static scene
(shadow cache covers them); building/well/stall colliders join
the town boxes. Default hour is dusk (19.6, cycling) unless
`--time` is given; `--lights N` adds the spiral rig on top.
Normal `play` is unchanged.

## The chain (`quests/night.quests`, `src/demo.blood`)

1. **Light the Row** — enter the village, read the town sign,
   take the lantern oil at the storehouse, stand by the first
   lamps. Sets `row-lit`.
2. **Moths for the Lamps** — catch the glow-moths at the
   well, bakery and market, release them at the lamps. Sets
   `moths-free`.
3. **Ring in the Night** — read the bell sign, take the bell
   rope, ring in the bell yard, return to the town sign. Sets
   `demo-won`: centred win panel, `demo-won=true` on the play
   exit line.

Quests 2/3 start only when the previous flag lands
(`demo_chain_step`, host policy like effect draining); taking
a moth early reconciles instead of soft-locking. Collectibles:
3 moths + 3 optional star-shards (sign/well/bell), counted in
the top-centre HUD objective panel with a progress bar; the
quest tracker still lists all quests top-right. Item markers
show every untaken item (cap 8); moths/shards draw as glowing
diamonds, oil/rope as props.

NPCs: the first ten get village roles on the existing brain —
lamplighter + pair (guard/social), baker, storekeeper,
innkeeper, bell warden (guard), market pair — with posts and
homes at the authored places. Dusk schedule: socials talk,
workers have finished at their posts, guards patrol once
night falls (22:00). Spawn/nav are unchanged.

## Proof

- `quest-test`: demo document replay + night chain replay
  (gating, early-moth reconciliation, collectibles 6/6, win).
- `replay` built-in script: `demo` verb swaps in the night
  document/village/roles, then `goto-place` / `goto-item` /
  `look-at` staging walks the whole chain with expects
  (`quests-done`, `collectibles`, `demo-won`, `hour`), plus a
  `demo-night.png` software shot down the lane.
- Unit tests in `src/demo.blood`: village tris/emissive
  windows, lamp lights = fixtures, colliders keep the lane
  walkable, roles/kinds/posts/schedule reading, chain gating.

## Procedural town (`town_generate`, src/demo.blood)

Seeded grid or radial town as playable-landing data: street graph
(nodes/edges), lots, buildings (home/shop/inn/workshop/hall) with
street-facing doors, lamps, tables/stalls/crates/barrels/trees/
well/sign props, NPC home/workplace assignments (pairs share a
home, slots respected), spawn point. `town_validate` gates the
landing: streets connected, zero footprint overlaps, every door
reachable from a street without crossing a building.
`town_tris`/`town_boxes`/`town_lamp_lights`/`town_apply_assignments`
wire it into scene/colliders/lights/NPCs like the authored village.
`town_dawn_refresh(town, day)` returns deterministic day-rollover
data: per-building restock, table resets, residents/workers due.
Not yet host-wired into a verb (play integration is the next slice);
radial colliders are conservative AABBs.
