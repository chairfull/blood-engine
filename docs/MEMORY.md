# Actor memory, gossip, chronicle, doors

One pure-CPU module (`src/memory.blood`) over the quest event
bus (docs/QUEST.md). Generic engine system; names/places are
host data. Proof: `memory-test [png|-]` (mural PNG default
`memory-mural.png`) + unit tests.

## Event type registry (46 types)

Kinds 1–46 (`EV_*` in quest.blood, names roundtrip through
documents): areas/look/greet/items/pawn/quest/storylet/
custom/flag, stealth senses + crime, inventory, social
(help…death), and courtship (`court_gift`, `rival_trace`,
`search_pair`). `event_type_info(kind)` is the registry
row: base salience, decay/s, valence −1..1, memorable /
gossipable / chronicle flags. Subscriber kind masks are
u64 bit-per-kind, so 46 fits with room.

## Actor memory (sparse, cap 64)

Witnesses the host registers each tick (NPC pawn positions +
radius) store memorable events near them: who/what/where,
event id + tick, salience (base × proximity falloff),
confidence 1, hops 0. Sparse: only memorable kinds, salience
floor, one record per owner+event (a more confident copy
refreshes). Cap 64 per owner; at cap the weakest effective
memory (salience × confidence, decayed) is evicted, and a
new memory weaker than everything kept is dropped. Salience
decays exponentially per kind; prune below 0.02 on the quest
tick. Quest `memory` predicates query the same records.

## Gossip (propagation + mutation)

`memory_gossip_step(world, contacts)` — contacts are actor
positions with a talk radius (play: NPC pawns, 4 m, 1 Hz).
Each teller retells at most one memory per step, the
strongest eligible (salience ≥ 0.12, hops < 4, past its
stagger: 5 s after learning, 15 s between tells), to the
nearest listener in radius — never the remembered actor.
Mutation is deterministic from (event, teller, listener,
hops):

- confidence ×0.82 − jitter (witness 1.0 → hearsay < 1)
- valence ×1.18 clamped ±1 (the story sharpens)
- salience dilutes: bad news ×~0.92, good news ×~0.72,
  ±0.05 jitter — harm out-travels help
- detail loss: place dropped from hop 2; name garbles to
  "something" once confidence < 0.55 (seeded)

A listener who already knows the event more confidently
keeps their copy; gossip never overwrites a witness.

## Opinion + barks (derived, memory only)

Opinion is never stored: `memory_opinion(owner, who)` sums
valence × effective salience × confidence over the owner's
memories of `who`, scaled to −100..100, computed at query.
Decay/prune the memories and opinion moves with them.
`memory_bark(owner)` speaks the strongest memory only —
"I saw …" witnessed, "Heard about …" hearsay, "Maybe …?"
low-confidence — and returns "" when there is no memory:
no canned fallback line. `memory_bark_attributed(owner)`
returns the same line as a `Bark` sourced to the
rememberer with reason `memory`; no memory = invalid
bark (silence), never an orphan.

## Chronicle (append-only town log + mural)

Notable kinds (registry `chronicle` flag: taken/given, help,
harm, threat, trade, trespass, rescue, insult, praise, lie,
arrival, departure, door_forced, celebration, death, custom,
quest_done) append one immutable entry per dispatch: id,
tick, kind, actor/target, name, place, pos, salience,
witness count at append time. No code path edits, reorders
or removes entries; memory prune/gossip do not touch the
log. Persistence is a checksummed text document
(`cannibal-chronicle 1`, one `event …` line per entry,
milli-quantised): `chronicle_serialize` / `chronicle_load`
(append-merge by id, bad checksum refuses), and save.blood
carries the same lines inside the save document.

Mural: `chronicle_mural_lines(world, n)` is the recent tail,
minimal text (`+ help cart pad`, `! item_taken parcel
town-pad`, newest first). `chronicle_mural_ui` builds the
panel as a UI tree — play draws the tail on the town sign —
and `chronicle_mural_frame` software-rasterises panel + door
strip for the headless PNG proof.

## Door registry + face grammar

`door_register(reg, name, household, status, pos)`;
`door_face(household, status)` derives the appearance, and
the face reads back (`door_face_decode`):

- household = colour band (8) × knocker shape (6: ring/hand/
  lion/key/bell/disc) × pattern count (drawn modulo 4
  panel styles) — exact for every household id
- status 0–5 = material (pine/oak/painted/ironbound/bronze/
  marble) + lintel pips, exact (household status is the
  canonical 0–3 subset; `hh_door_registry_sync` mirrors
  it, `hh_door_layers` unifies identity/status/access)
- same household rising in status keeps colour/knocker,
  gains material/pips and a richer finish of the same colour
- wreath is live household state (`door_face_wreath`),
  never derived from the household id

So a door is an address: whose house and how it stands,
legible from the face alone (`door_face_label`:
`painted/blue/key/2`).

## Play wiring

NPC pawns are witnesses (30 m) and gossip contacts (4 m,
1 Hz); the town sign shows the mural tail; exit line adds
`gossip=N chronicle=N`. Demo events (parcel take, mounts,
barks) feed memory/chronicle through the bus as before.

## Next

Dialogue reading opinion/gossip, chronicle day pages + mural ageing/fading,
door faces on real house geometry (needs houses), turned/
Affected memory-off mode, gossip relationship weighting.
