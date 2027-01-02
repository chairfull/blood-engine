# Soak + scale

`src/soak.blood`. Long-run town soak and tick-cost scale
bench for household / NPC / memory together.

Verbs: `soak [seeds] [all|dist|scale]` (default 8 seeds,
both). Nonzero exit when a bound breaks.

## Town soak

Seeded town, deterministic in (seed, sleeps): 12 houses
(status/wealth/standing/warmth varied, two in mourning),
head/spouse/child/elder/adult-lodger mix, 11 homeless
suitors paired onto six targets so rivals share a
target (one engineered diligent-but-vetoed leader +
medium rival to exercise the >15 lead rule, one late
suitor for rival-chosen), 3 rotating
guests. The host is ordinary, not frozen: food restock
by wealth (poor houses run short), wealth/standing/
warmth drift, status repainted from wealth, festivals,
knocks, rota work stepped visibly, courting by deeds
with neglect, two family vetoes (one lifted at day 25),
house events witnessed into actor memory, gossip rounds
with decay/prune, NPC ticks + talks, then
`hh_sleep_reckon`. 30 and 100 sleeps, several seeds.

Report: mean/min/max per metric across seeds, plus a
per-seed courtship line at each horizon — begins, acts
by kind (meet/talk/gift/task/propose/marry), acts ok,
gifts liked (approval gain >= 5 of the 0..8 lever) vs
disliked, refusals split veto / rival-ahead /
rival-chosen / other, vetoes laid/lifted, betrothals,
marriages, and rival lead in approval units (the
proposal rule blocks at rival > proposer + 15): max
lead observed, target-days over 15, leader changes,
and leads lost (rival-ahead refusal later overcome).
Also relationships (`rel_home`, NPC rel), courtships by
stage,
rota done/missed/fraction, hungry nights, guests,
quarrels, household events + events/day, household
memory max, quest memories + per-owner max, chronicle,
gossip told, derived opinion, quest events, deliveries
peak, needs, food, status distribution, wealth,
standing, violations, largest |field|.

Invariants every night: every tracked field finite (no
NaN) and inside its documented range; memory caps
(household view 64, actor 64/owner, NPC 16); jobs kept
bounded independent of sleeps; event logs at most
linear in sleeps (they are append-only truth — rate is
the bound, not size); deliveries bounded.

## Scale bench

50/200/500/1000 persons, VM numbers (label the machine,
never extrapolate to the R9): `hh_step` quiet and
answering a knock at every door, `hh_rota_step`,
`hh_sleep_reckon` x30 (mean + first/last five nights,
jobs/events kept), NPC tick promoted (player at anchor)
and demoted, gossip step (8 memories/owner, 4 m talk
radius).

## What the soak found (fixed in this lane)

- Jobs grew forever: one per house per day, and sleep
  reckoning cloned every historical job (patches
  included) nightly — O(houses x days) time and memory.
  Jobs are working state: pruned nightly to
  today+tomorrow, ids monotonic via `next_job_id`
  (never `jobs.len()`, so pruning cannot reuse an id).
  The event log keeps the history.
- Nightly rescans: eat and relationship drift were
  O(houses x persons); rota assignment O(houses x
  (jobs + persons)); dawn table O(houses x persons);
  knock answers O(doors x courts). All single-pass or
  today-suffix now; outcomes and event order preserved.
- NPC avoidance was all-pairs: an (n-1)-neighbour vec
  built and scanned per walker per tick, O(n^2). The
  500-thinker census demoted everyone, hiding it.
  Spatial hash at the 1.2 m avoidance range; neighbour
  indices re-sorted so the velocity sum is unchanged.
  Group lookups (rel/state/leader) scanned the whole
  world for 2-3 groupmates; groups are contiguous
  ranges now.
- Gossip was O(tellers x memories + tellers x contacts)
  plus a contacts clone per teller; memory store
  scanned all memories three times. Memories group by
  owner once per step, contacts spatial-hash, store is
  one pass. Remaining term: `actor_memory_store` still
  scans all memories per store (dedupe), so a gossip
  step where everyone tells is O(tellers x memories)
  in the store — measured in the scale line, not hidden.
- Departed guests re-departed nightly: role stays
  guest while homeless, and sleep reckoning counted +
  emitted GUEST_LEFT every night after expiry
  (guests-left 222 per 100 nights for 3 guests).
  Departure now requires still being in a house.
- Quest deliveries had no drain and no cap: play
  registers 3 subscribers, every event appended forever.
  `quest_drain_deliveries` + `DELIVERIES_CAP` (8192,
  oldest half drops undrained).

Append-only logs (household events, quest events,
chronicle) still grow linearly by design; the soak
asserts the rate. `hh_memory_for` scans backwards to
its 64 cap, so a person with few events scans the log.

## Measured (VM, release, 8 seeds, contended)

Distribution identical before/after the gossip
indexed-store change (deterministic). Headlines:
marriages 5/11 courts every seed by day 30 (4 rivals
refused-stage, 2 still active: vetoed + late);
courtship refusals 30d mean 47.9 (veto 32.0,
rival-ahead 1.0 max 3, rival-chosen 4.0, other 10.9),
100d mean 156.6 (veto 85.1, rival-chosen 59.6) --
no give-up rule, so blocked suitors propose daily
forever in the soak host; a real host must stop.
Rival lead: max observed 75.992 approval units
(mean of seed maxima 58.574, min 30.543), over-15 on
mean 22.125 target-days, leader changes mean 3.875,
lead-lost mean 0.25 -- >15 is reachable and losable,
but only with shared targets + a blocked leader;
with unique targets it never fired. Gifts liked
(gain>=5) 32.375 vs disliked 24.25 at 30d.
Jobs kept 24 at both horizons; quest memories ~125
both horizons (decay equilibrium); hh events
90.2/day (30d) and 84.7/day (100d), linear.
Household needs saturate under sleep-only driving:
energy mean 3.1, social 91-93 -- daytime host
drain/relief is missing, not a reckoning leak.
Quarrels 0 in all seeds (food<=0 and warmth<35
never coincide under the soak economy).

Scale best-of-4 VM runs (load 3-15, huge variance;
best is the least-contended sample, not R9):
persons 50/200/500/1000 -- hh-step 0.20/0.59/1.56/
3.32 us, hh-knock 0.61/1.84/4.56/9.99 us, rota
0.85/3.42/8.75/18.8 us, sleep first5 0.03/0.09/
0.24/0.52 ms, npc-promoted 0.04/0.23/3.37/5.61 ms,
npc-demoted 0.02/0.19/0.54/0.44 ms, gossip
0.13/0.68/3.54/3.57 ms (was 22-54 ms at 1000
before the listener-indexed store). NPC promoted
is the remaining big tick term at 500+; gossip
grouping is O(memories) per step by design.
