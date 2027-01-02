# Wall murals: seeded candidates

`src/mural.blood`. Pure CPU, generic, deterministic. Pictorial
paint on household/town walls — no text. (The chronicle text
sign is `memory.blood`, docs/MEMORY.md; different surface.)

Verbs: `mural-test`, `mural-list [seed] [status] [wreath] [n]`,
`shot-mural [path] [seed] [status] [wreath] [n]` (candidate
gallery PNG, software render). Wreath: 0 none, 1 courting,
2 mourning, 3 festival. Also in `systems-test`.

## Candidates, not a roll

`mural_candidates(seed, status, wreath, figures, ticks, gold,
border, wall_kind, n)` deals ≤16 deterministic options.
Candidate 0 is always house style (motif from the wreath,
palette from status, fresh paint); the rest vary
motif/palette/layout/weathering by seeded integer hash.
`mural_pick` (best score, lowest index on ties) is only the
default — the gallery exists so a human/collaborator picks by
eye. Same seed + state ⇒ same list, hashes in `mural-list`
prove it; different seed ⇒ different gallery.

Rules: mourning houses are never dealt bunting/rings/sun
(veil first); festival ⇒ bunting, courting ⇒ rings. Palette
wanders at most one status tier — a poor house cannot deal
itself grand oxblood. Score = motif/ground contrast + motif
fit − weathering; a heuristic, not taste.

## Grammar (extends the door face)

| mark | meaning |
|---|---|
| motif | hearth / sun / river / tower / rings / veil / bunting / winter |
| palette | status 0 ochre, 1 green, 2 blue, 3 oxblood+gold |
| layout | arch / bands / medallion / diptych |
| figure row | members (cap 6) |
| gold studs | wealth rows 0–4 |
| border rows | standing 0–2 |
| sill ticks | story so far: household events (cap 24), town chronicle (cap 48), slanted every fifth |
| weathering | fade to wall grey + seeded paint chips |

`mural_for_household(world, id, seed)` derives from live
household state + event log, nothing stored twice; invalid id
is a safe blank. `mural_for_town(seed, status, story_events,
standing)` picks a seeded story motif (tower/sun/river/
winter/bunting). `mural_tris(m, centre, yaw, w, h)` paints
flat layered shapes proud of the wall (<900 tris/panel,
asserted for every motif×layout).

## Not wired yet

Play/demo-lane placement (panel beside the door; demo windows
sit where it would go), repainting when state changes,
ageing over days, GPU path (tris are the dynamic-Tri stream
shape, no new pipeline, validate-gpu surface unchanged).
