# NPC brains v1

Person records on the nav/cluster layer (`src/npc.blood`).
Generic engine system; game content (names, schedules, barks)
is data a game replaces.

## Record

Name, home pad (spawn), needs as urgencies 0..100
(hunger/energy/social), state, brain stagger, promotion flag,
greet/notice cooldowns. Groups stay pairs, occasional trio;
the leader thinks, companions share state and formation goals.

## Brain

- Slow tick 1–4 Hz per leader (15–60 ticks, staggered by
  index); companions drift needs only. Demoted leaders think
  every 240 ticks.
- Schedule by hour (1 game hour = 60 s, starts 09:00):
  22–06 rest, 06–09 idle, 09–17 walk/work, 17–22 talk.
- Needs override schedule: energy > 78 rest (walk home first
  if > 6 m away), hunger > 80 eat/idle at pad, social > 75
  talk. Relief: rest −energy, talk/greet −social, idle-eat
  −hunger; all needs creep up otherwise.
- States: walk (nav), talk (face partner), rest (sit offset
  −0.45 m), greet (face player, 2.5 s), idle.
- Perception (promoted leaders): player ≤ 9 m and facing
  (or ≤ 4 m) → greet bark once per 60 s; player running
  (> 10 m/s) or airborne ≤ 18 m and facing → notice bark,
  30 s cooldown. Barks print `bark Name: line` in play;
  replay field `npc-barks`.
- Bark attribution: every bark has a source person and
  a reason (`Bark {source, reason, line}`, `BARK_*`:
  greet/notice/dialogue/memory/suspicion/searching/
  harm/quest_stage/storylet/gift_*/rival_trace/door).
  `npc_bark_reason` is the one door: bad source, no
  reason, or empty line drops the bark and counts it
  (`bark_orphans`) — never pinned on NPC 0. Live bark
  source starts at none; `npc_live_bark` reads it back.
  Dialogue, greet, notice, stealth telegraph, combat
  harm, memory and quest barks all carry attribution.
- Promote/demote at 180 m from player: demoted = record +
  nav movement, no avoidance, slower brain; still arrives.

## Proof

Unit tests: needs/schedule desired-state matrix; greet once
then notice-running; demoted arrival + night rest with energy
relief. Replay: `time H`, `goto-npc`, fields `npc-barks`,
`npc-state`, `npc-hunger`, `npc-promoted`, `hour`.

## Stealth senses

Vision/hearing/suspicion, witnessed crime, civilian
flee-and-report, surrender/downed: docs/STEALTH.md
(`stealth-test`). Guards guard, civilians cap at suspicious
and report; suspicion telegraphs on the body, no meter UI.

## Next

Dialogue trees, jobs/roles,
Relationships, dialogue trees, jobs/roles,
interior goals (per-game), bark HUD text (needs font atlas),
turned/Affected memory-off mode, 500-thinker census bench.

## Depth v1 (slice 10)

Types on the root brain (social/worker/guard), episodic
memory with decay, relationships, dialogue lines by
type/rel/memory/needs. See docs/SYSTEMS.md; `npc-test`
includes the 500-thinker census.
