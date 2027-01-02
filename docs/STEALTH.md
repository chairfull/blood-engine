# Stealth senses v1

Vision/hearing/suspicion core (`src/stealth.blood`), pure CPU,
feeding the quest event bus + memory (`src/quest.blood`) and
NPC episodic memory (`src/npc.blood`). Generic engine system;
crime kinds, concealment volumes and LOS geometry are host
policy/data.

```sh
./bin/cannibal stealth-test   # senses/suspicion/crime proof
./bin/cannibal systems-test   # includes stealth-test
./bin/cannibal play           # Ctrl crouch (ground), Shift run
./bin/cannibal replay -       # fields below
```

## Shared exposure model

One profile per target drives both senses
(`stealth_profile`): **lit** (light level at the body),
**silhouette** (pose × concealment × motion), **loud**
(movement noise). Vision exposure = lit × silhouette;
hearing reads loud. Crouching in shadow is quiet *and*
small; running in daylight is loud *and* obvious — same
numbers, no per-sense tuning drift.

Light level (`stealth_light_level_at`): sun via
`day_factor` with a moonlight floor (~0.04), local
point/spot/area lights add through the renderer's own
attenuation/spot/area factors, so a torch pool at night
really exposes you (measured in `stealth-test`: noon >0.9,
midnight <0.12, torch 2 m 0.37).

## Vision

Cone (core ~62° half-angle, weak periphery to ~100°, blind
behind, proximity sense ≤2 m) against an effective range
shrunk by darkness, low pose (stand 1.0 / crouch 0.58 /
prone 0.35), concealment (host-fed 0..1: bush/closet/shadow
volume) and stillness. Score 0..1 drives meter fill
(170·score^1.5 /s): centre-frame daylight alerts in <1 s,
dark crouched concealed at 8 m never registers.

Fairness, both halves binding:

- **Raycast LOS**: `stealth_los_clear` segment-vs-AABB
  against host boxes; play feeds town boxes every tick.
  Hosts with a physics raycast set `los_clear` directly.
- **Reaction delay**: continuous stimulus (12-tick flicker
  grace) must exceed the observer's reaction time before
  the meter moves — guard 18 ticks (~0.3 s), civilian 36,
  resting +30. Discrete noise/crime meter jumps queue
  behind the same delay. A brief glimpse is free.

## Hearing

Noise radii in the open: crouch-step 2.5 m, walk 7, door
11, run 16, door-slam 20, break 25, shout 35, shoot 80.
Walls attenuate (`stealth_wall_muffle`: per-wall + thickness
→ muffle 0..1, radius × (1−0.78·muffle)); a shot through
two walls still carries, a crouched step through one does
not. Motion hearing in the step (running feet / guard on
watch) fills slower than vision and alone caps at
suspicious — a sound is not an identity. Discrete noises
(`stealth_emit_noise`: door/shoot/shout/break) bump per
hearer, publish `noise_heard`, loud kinds record memory.

## Suspicion states

Meter 0..100 per observer×target, hysteresis thresholds
(curious 25/15, suspicious 60/45, alerted 100/80), decay
after 1.5 s unseen grace. **Searching**: alerted + target
lost → investigate last seen/heard
(`stealth_investigate`), reacquire refills at double rate,
search given up → `stealth_lost`. Seeing a normal person
is not suspicion: meters fill only for guarding observers
(guards) or conspicuous targets (running/crouched/
airborne/weapon out — host flags it); civilians cap at
suspicious, they witness and report rather than go hostile.

**Body telegraph only, no detection meter UI.** Transitions
stop the NPC, turn it to face you and bark the state
("Hmm?" / "Hey— what are you doing?" / "Stop!" /
"Where did they go?") via `npc_telegraph`. The meter is
internal state; replay `stealth-meter` is a headless debug
field, not a HUD element.

## Crime, flee-and-report, surrender/downed

`stealth_commit_crime` (steal/trespass/assault/shoot/
break-in/vandal, severity-scaled): only observers whose
vision actually registers the actor **witness** it —
identity memory in quest memory + NPC memory, relationship
hit (groupmates hear it diluted), meter jump. Heard-only
observers get suspicion + a no-identity heard memory. The
bus radius-memory hook deliberately skips stealth/crime
events, so a blind bystander never "remembers" a crime.

Civilian witnesses **flee and report**: flee target away
from the actor (play paths them there), report files after
~8 s into guard memory (`crime_reported`, guard alert +
dialogue). Never instant, never cut. Downing the reporter
before it lands cancels it — that is the counterplay.

`stealth_surrender` / `stealth_down`: witnesses stand down
(meters capped, threat over), memory records it;
surrendered/downed observers neither perceive nor search,
surrendered/downed targets stop filling meters.

Bus events: `stealth_curious/suspicious/spotted/searching/
lost`, `noise_heard`, `crime_committed/witnessed/reported`,
`civilian_flee`, `surrendered`, `actor_downed` — quest
predicates read them like any event
(`when crime_witnessed actor=player`).

## Play / replay

Play: NPC observers (guards guard, resting barely perceive)
with town-box LOS, player target, light from the live
lighting state; Ctrl crouch on the ground (1.6 m/s cap,
1.15 m eye, crouch-step noise), Shift run is conspicuous
and loud. Exit line: `stealth-spotted/heard/flee/reports`.
Replay fields: `crouch`, `stealth-meter/state/seen/spotted/
heard/light`; `time H` moves the light level, `input CTRL`
crouches.

## Not v1

Pursuit/search movement in the NPC brain (investigate point
is exposed; guards telegraph and hold), concealment volumes
in play (host-fed factor exists, no bush/closet volumes
placed), door/shoot noise emitters in play (no door/weapon
systems yet — API + tests), crouch animation clip (eye/
speed/noise only), suspicion save state (transient),
500-observer census (pairs are capped at 4096 with counted
refusals).
