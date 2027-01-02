# Household, doors, rota, courting, sleep

`src/household.blood`. Pure CPU, generic. Who lives where,
which door is theirs, who clears the snow, how a suitor
earns approval, what the world does overnight.

Verbs: `household-test`, `shot-household [path]`
(software render, demo lane mid-rota). Also in
`systems-test`.

## Door face grammar

Appearance is public state; no labels. `hh_door_face`
derives, `hh_door_face_tris` draws; nothing stored twice.

| mark | meaning |
|---|---|
| paint | status 0 poor wood, 1 green, 2 blue, 3 oxblood |
| pale bands | members (cap 6); guests add none |
| brass studs | wealth rows 0–4 |
| knocker | standing: none / ring ≥35 / hand ≥70 |
| wreath | rose courting, black mourning, gold festival |
| lamp + windows | someone home and awake |
| bar | locked |
| threshold | stone = today's snow/sweep done, white = not |

Knock: members never knock. Night, mourning, or approval
far under the house bar (`20 + standing·0.3`) refuses at
the door; nobody home/awake = no answer; else answered
after a walk-to-door delay, admitted if approval clears
the bar (festival daytime admits all). Entering unlocked
without right is trespass: logged, approval −15, never
silent. Only members lock/unlock.

Registry: `hh_add_household/person`, `hh_guest_arrive`
(stay with expiry; eats/sleeps, no key, no band),
`hh_move_person`, `hh_set_status` (repaints).

## Rota: visible work

One job per kind per house per day; assignee rotates among
able members — children never, elders light work only
(sweep/water). Nobody able = unassigned, stays open, missed
at night; no ghost worker. Worker walks patch to patch and
shovels: swing phase drives bend/lift (`hh_shovel_pose`),
each swing clears a third of a patch, patches render
snow-white → dark stone, worker body + shovel drawn
(`hh_rota_tris`). Snow, wood, water, sweep kinds.

## Courting v1: deeds, not talk

Stages never skip: interested → introduced (meet the
family, daytime, someone home) → courting (approval ≥30)
→ approved → betrothed → married-in (next day; suitor
joins the household, door bands +1, festival wreath).

Proof categories, all required for approved/proposal:
approval ≥70, ≥2 rota tasks helped, ≥1 gift, ≥3 distinct
days seen. Levers, each once a day: talk +2 (binding cap,
never more), gift +0–8 by value, task +12 (finishes
today's open job). Night refuses talk/gift/propose;
mourning refuses all. Children neither court nor are
courted; members don't court their own house.

Family veto (head/elder only, set and lifted): blocks
approved, proposal, and marriage at any stage, however
high approval climbs. Never bypassed.

Rivals court openly. `hh_court_leading` ranks approval +
deed weight. Proposal waits while a rival leads by >15
approval; a betrothal refuses every rival on record; a
late suitor against a betrothed/married rival gets
"another was chosen". Every refusal carries a reason code
(`HH_REFUSE_*`, `hh_refuse_label` — minimal text).

## Sleep reckoning: fixed order

`hh_sleep_reckon`, one overnight tick. Order is binding;
tests prove it by event sequence. Reordering breaks them
on purpose.

1. Night lock — doors lock, admissions/knockers clear.
2. Guests depart — expired stays leave before eating.
3. Rota reckoning — unfinished today → missed, done
   counted, patches re-snow (`cleared ×0.25`).
4. Eat — 1 food per member/guest home; shortfall hungry.
5. Sleep — energy restored by warmth, less if hungry;
   hunger/social rise.
6. Relationships — `rel_home` drifts to household mean;
   hungry+cold houses quarrel; courtship neglect −3 if
   suitor absent yesterday (floor at stage gate); wreaths
   expire.
7. Day++, 07:00, wake.
8. New day rota assigned; morning summary (one line).

## Events / memory interface

Append-only log, 28 stable kinds (`HH_EV_*`), seq
monotonic, never edited/trimmed. Shape:
`seq/day/kind/actor/target/household/value`.
`hh_memory_for(person)` projects it, capped 64 newest —
log is truth, memory is a view. Memory lane can consume
the same shape without this module knowing its storage.

## Not wired yet

Play-mode doors/NPC linkage (`HhPerson.npc` is the join
key), save/load, interior goals. Demo world is three
houses on a lane: poor cottage, comfortable family,
grand house in mourning, one homeless suitor.
