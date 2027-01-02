# Areas, triggers + quest events

HL2-style cinematics volumes and the root quest system
(docs/AAA-ROADMAP.md slices 7–8), one pure-CPU module
(`src/quest.blood`). Generic engine system: quests are data
documents like stamps, the same document runs in any game;
zero game code in the engine. Proof: `quest-test` verb
replays `quests/demo.quests` headless and asserts stage
transitions from the event log; unit tests per subsystem.

## Volumes (`area`)

Sphere/box areas, Godot Areas pattern. An area sees an actor
when `(area.mask & actor.layer) && (actor.mask & area.layer)`
(layers: player 1, NPC 2, prop 4). Actors are whatever the
host supplies per fixed step — player pawn, NPC pawns, any
pawn. Enter/exit are edges (exactly once per crossing, also
when an actor vanishes); stay counts ticks and publishes
`area_stay` at 1 Hz so predicates can count dwell without
flooding the bus. Events carry actor, area name, place, pos.

## Look-at triggers (`look`)

Gaze cone (`cone` = cos half-angle) or gaze ray within the
target `radius`, inside `dist`, held for `dwell` seconds →
`look_at` once. Looking away resets dwell and re-arms
(unless `once`). Player keeps control throughout — staging,
never a cinematic lock. Step returns dwell progress 0..1
for HUD feedback.

## Event bus

Typed events: `area_entered/exited/stay`, `look_at`,
`npc_greeted`, `item_taken/given`, `pawn_mounted/dismounted`,
`quest_stage/done`, `storylet`, `flag_set`, `custom`, plus
stealth senses (docs/STEALTH.md): `stealth_curious/
suspicious/spotted/searching/lost`, `noise_heard`,
`crime_committed/witnessed/reported`, `civilian_flee`,
`surrendered`, `actor_downed`.
Payload: actor + target pawn ids, name (target/item/area),
place, position, tick, value. Subscribers register with a
priority + kind mask; dispatch order is total: external
deliveries by priority, then memory hook, quests, storylets.
Effects that publish go through a FIFO queue — no recursion,
order is testable. Signal-based, change-only: nothing polls.

## Quest documents

Line format like stamps: keywords dispatch, numbers follow,
`#` comments, `"quoted text"`. Coordinates may be
`anchor <name>`-relative; the host supplies anchor positions
(play: pad/sign/spawn), so documents are world-agnostic.
Parse errors collect in `world.errors`, never crash.

```text
area town-pad box -20 -3 -20 20 15 20 anchor pad layer 1 mask 3 place town-pad
look town-sign 0 0 0 anchor sign radius 1.8 cone 0.94 dwell 0.7 dist 45
item parcel -11 0.5 10 anchor pad radius 3
flag pad-gate 0
quest fetch autostart title "Fetch the parcel"
stage reach objective "Reach the town pad" when area_entered actor=player place=town-pad do bark "..." do unlock pad-gate
stage take objective "Take the parcel" when item_taken actor=player item=parcel do spawn courier at town-pad do schedule town-pad 17.5
```

- Stages are predicates over events + flags:
  `when <kind> [actor=player|<id>] [target=|item=|name=]
  [place=] [flag=] [noflag=] [count=N]`, or passive
  `when flag <name>` / `when memory kind=<kind> actor=…
  min=<salience>`, re-evaluated after every event and tick.
- Effects fire on stage completion: `bark "…"`,
  `spawn <what> at <place>`, `unlock|lock <flag>`,
  `set <flag> [value]`, `schedule <place> <hour>`,
  `give <item>`. Flag effects apply in the quest world;
  all effects also queue for the host to drain
  (`quest_drain_effects`) — bark panel, spawn pawn,
  schedule hook are host policy.
- Bark attribution: `bark "…" [by <id|player>]
  [reason <name>]`. Authored attribution wins; omitted
  parts are cast from the triggering event's actor
  with reason `quest_stage`/`storylet` (passive stages
  cast to `player_actor`). A bark with still no source
  or reason is an orphan: dropped, counted
  (`orphan_barks`), never queued. Drained bark effects
  carry normalized `source`/`reason`; play pins the
  panel on that speaker's NPC record, player-spoken
  barks log only. `quest_last_bark` reads it back.
- Courtship events: `court_gift`, `rival_trace`,
  `search_pair` (household traces/search pairs publish
  here; witnesses remember them like any salient event).
- Last stage completion → quest done, `quest_done` event.
  Tracker lines (`> Title: objective`, `[x] Title`) render
  as a top-right HUD panel through the UI tree
  (`quest_tracker_ui`, docs/UI.md), last bark included.

## Storylets

Gated micro-scenes between authored beats (quality-based
narrative): `storylet id salience f cooldown sec [once]
[requires flag] [forbids flag] when <pred> do <fx>…`.
One fires per event — highest salience among eligible
(predicate + flag gates + cooldown + once), doc-order ties.
`quest_storylet_pick` selects the best passive
(flag/memory) storylet for host idle beats.

## Memory hook (Echoes pattern)

Hosts register witnesses each tick (NPC pawn positions +
radius). Salient events near a witness record who/what/
where with kind-based salience (theft 0.9, greeting 0.5,
area entry 0.3) and proximity falloff; salience decays
exponentially per kind (theft remembered for minutes, area
entry ~a minute), pruned below 0.02. `memory_query(owner,
kind, who, name)` reads current salience; quest `memory`
predicates and NPC dialogue share the same records — "NPC
saw you steal" is data, not a special case. Stealth/crime
events are the exception: memory is recorded precisely by
`stealth.blood` for actual witnesses/hearers only, and the
radius hook skips them.
saw you steal" is data, not a special case. Gossip
propagation/mutation, derived opinion, append-only town
chronicle + mural, and door face grammar: docs/MEMORY.md
(`memory-test`).

## Demo (play)

`quests/demo.quests` loads against pad/sign/spawn anchors:
pad + sign-ring areas, town-sign look trigger, parcel item
(E in reach takes it, prompt billboard), fetch quest
(reach → read sign → take → return to sign; spawn courier +
schedule effects), witness quest (be seen taking it, then
linger), three storylets. Character pawns are area actors,
NPC pawns are witnesses; mount/dismount/bark publish bus
events; quest tracker HUD top-right; effects print
`quest bark/spawn/schedule/…`; exit line adds
`quests-done=N/2 quest-events=N memories=N`. Missing
document = empty quest world, play continues.

## Proof

- `quest-test [doc]`: deterministic replay of the demo
  document — outside/enter pad, dispatch order, sign dwell,
  witnessed parcel take (memory + spawn/schedule effects),
  linger (stay), return to sign; asserts both quests done
  and event order enter < look < take < done.
- Unit tests: area edge/layers/stay/vanish, look dwell
  reset/once/cone/distance, bus order + kind mask, quest
  count/flag-gate/effects/done, storylet gating/salience/
  cooldown/once, memory decay/query/prune, parser
  errors/anchors, tracker lines + UI tree.

## Next

Dialogue trees reading memory, HTN only for NPC job/quest
execution (not authoring), save/load of quest+flag+memory
state, staging verbs for actors in volumes, area shapes beyond sphere/box (capsule, polygon),
storylet hour/place gates.
