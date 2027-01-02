# Household, doors, rota, courting, sleep

`src/household.blood`. Pure CPU, generic. Who lives where,
which door is theirs, who clears the snow, how a suitor
earns approval, what the world does overnight.

Verbs: `household-test`, `shot-household [path]`,
`soak` (30/100-sleep town + scale, docs/SOAK.md)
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
| identity chip + foot ticks | household identity colour/pattern |
| lintel pips | status tier (material/pips = status) |

Door layers, one record, no disagreement
(`hh_door_layers`, `hh_door_layers_consistent`): unique
identity (door id + household colour/knocker-shape/
pattern-count from the memory grammar, decodable back
to the household for every id), status paint/material/
pips, household bands/studs/standing-knocker/wreath/
lamp/threshold, and access (locked = bar, open,
knocker, admitted). `hh_knock_preview` /
`hh_enter_preview` / `hh_can_set_locked` are pure;
`hh_knock` / `hh_enter` / `hh_set_locked` execute the
same previews, so preview and outcome cannot diverge.
`hh_door_registry_sync` mirrors household truth into
the memory `DoorRegistry` (`house-<id>` records,
idempotent); registry status 0–5 is the wider mural
scale, household status the canonical 0–3 subset.
Wreath is live state in both grammars, never id math.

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
deed weight, deed weight capped (tasks 4, gifts 4, days
7, +50 max) so a score lead stays losable; ties go to
the most recent trace, not the first beginner. A >15
approval lead is reachable in days (talk +2, liked gift
+8, task +12 daily) and losable by rival deeds, neglect
decay (-3/night to the stage floor), approval-cap
compression at 100, disliked gifts (-2..-6), or
trespass (-15). Proposal waits while a rival leads by
>15 approval; a betrothal refuses every rival on
record; a late suitor against a betrothed/married rival
gets "another was chosen". Every refusal carries a
reason code (`HH_REFUSE_*`, `hh_refuse_label` — minimal
text).

Rival traces: every courtship deed leaves an observable
trace at the target's door (`HhTrace`: interest/meet/
talk/gift/work/knock/propose/refused, day, door pos,
value, gift kind), with peripheral witnesses named —
family, elder, guest and child in the house plus
neighbours home and awake within 20 m, never suitor or
target (cap 8). Cap selection rotates by trace sequence
(stride coprime to the eligible count), so over a cycle
every eligible person witnesses exactly equally often,
whatever their role, household, or distance inside the
radius. `hh_rivals_for` ranks the field with trace
counts; `hh_traces_at_door` reads a door's history.
Traces fade after 14 days in the sleep reckoning; the
`HH_EV_RIVAL_TRACE` events never do. Traces publish to
the quest bus (`hh_trace_publish_quest` →
`rival_trace`, plus `court_gift` for gifts) so
witnesses/gossip/quest predicates see rivalry; bus
actor id is the person's npc link when set.

Search pairs (`hh_search_pairs`, derived, never
stored): who searches for whom, where (the household
door), why, priority. Suitor → target (`court`),
trailing suitor → leading rival (`rival`), head/elder
→ each suitor (`family_vet`, peripheral), and recent
trace witnesses → trace-leaver (`trace`, peripheral,
3-day window). Children witness traces but never
search; guest/neighbour witnesses search equally with
family. One pair per (searcher, sought) — vetting and
witnessing the same suitor is one search. Peripheral
pairs are capped at twice the suitor pairs (floor 2),
selected by exact daily rotation within each reason
stratum, and priority is banded (court > rival > vet >
trace) so no peripheral pair outranks a suitor pair at
any score. Pairs publish with
`hh_search_pair_publish_quest` (`search_pair`).

Gift preferences: each person likes one gift kind and
dislikes another (flowers/food/tool/cloth/keepsake/
drink; deterministic by id, authored with
`hh_set_gift_prefs`). `hh_court_gift(suitor, target,
kind, value)`: liked = boosted approval (cap +8/day),
disliked = approval falls and no generosity-proof
credit, neutral/legacy untyped (`hh_court_act` gift)
unchanged. Result carries reaction + the target's
attributed reaction bark. Tastes are discoverable:
meet/talk results carry a hint bark ("Likes flowers,
not tool."), and `hh_gift_hint_bark` answers only for
speakers who know (self, same household incl. guest,
introduced suitor) — strangers get silence, not a guess.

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

Append-only log, 30 stable kinds (`HH_EV_*`; rival
trace + gift reaction appended as 28-29), seq
monotonic, never edited/trimmed. Jobs are working
state, pruned nightly to today+tomorrow (ids monotonic,
never reused); the log keeps rota history. Shape:
`seq/day/kind/actor/target/household/value`.
`hh_memory_for(person)` projects it, capped 64 newest —
log is truth, memory is a view. Memory lane can consume
the same shape without this module knowing its storage.

## Not wired yet

Play-mode doors/NPC linkage (`HhPerson.npc` is the join
key), save/load, interior goals. Demo world is three
houses on a lane: poor cottage, comfortable family,
grand house in mourning, one homeless suitor.
