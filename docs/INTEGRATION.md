# Integration

Playable landing first: systems compose headless before
new features.

## 10-minute playable loop

`playable_loop_replay` (`src/quest.blood`), named test
`playable loop 10-minute town talk quest gossip sleep save`:
spawn demo households + npc town + quest document ->
talk (npc interact, household meet/talk/knock) -> quest
step (area enter, witnessed item taken) -> gossip spread
2->3->4 -> 10 simulated minutes (36000 quest ticks, npc
and rota stepped per simulated second) -> sleep reckoning
+ dawn door/table refresh -> save/load (quest, chronicle,
recomputed opinion survive; serialise round-trips).

## Probes (named tests, exact)

- `talk-spam` (`src/npc.blood`): E-talk relationship gain
  once per game hour (`NPC_TALK_REL_COOLDOWN`); lines
  still cycle. Courting talk separately once/day.
- `family veto` (`src/household.blood`): head/elder veto
  blocks proposal/marriage at any approval; only the
  same authority lifts it.
- `gossip mutation` (`src/memory.blood`): confidence
  falls, valence exaggerates, place drops at hop 2,
  chain stops at `GOSSIP_MAX_HOPS`.
- `civilian report` (`src/quest.blood`): civilian flees,
  report files after the run to a guard, never instant;
  guard memory/alert/dialogue land once. Behaviour in
  `src/stealth.blood`, probe composes it.
- `reaction delay` (`src/quest.blood`): brief glimpse /
  discrete noise move no meter until the delay passes;
  sustained exposure alerts.
- `sleep idempotence` (`src/household.blood`): dawn
  refresh after one sleep never re-eats, re-decays,
  duplicates rota or appends events.

## Dawn door/table

`hh_dawn_refresh` / `hh_dawn_table` (`src/household.blood`):
one HUD-facing row per household derived from the door
grammar (`hh_door_face`), so table and door agree:
bands, awake/members, food, lamp, lock bar, threshold
(re-snowed), wreath, open jobs, one minimal line.
`hh_sleep_reckon` calls it last; hosts may call it on
load/wake. Idempotent at a given dawn.

## Opinion recompute after load

Opinions are never serialized. `save_apply` calls
`memory_rebuild_from_save` (`src/memory.blood`, the only
`src/save.blood` change in this lane — merge note for
the save lane): actor memories rebuild deterministically
from the document's per-person memories, replacing stale
live memories, so `memory_opinion` recomputes. Serialized
`rel_player` is a deeds ledger, never an opinion input.
Test: `memory opinion recompute after load`.

## Wiring owed (not in this lane)

- Household state (persons/doors/courts/rota/day) is not
  in the save document yet; dawn table is live-only.
- Play host does not call `hh_dawn_refresh` on wake/load
  or draw the dawn table (play/ui not owned here).
- Quest actor memories beyond npc `MEM_*` records
  (gossip hearsay, names/places) do not survive save;
  opinion rebuild covers the npc-memory subset.
