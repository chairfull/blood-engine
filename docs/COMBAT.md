# Combat v1 — hitscan, health, flee/aggro

`src/combat.blood` is pure CPU; `src/play.blood` wires input,
HUD, dynamic tris and the audio hook; replay drives the same
verbs headless. **No damage numbers** (user binding): feedback
is the hitmarker, flinch, fall, tracers, particles and sound.

## Controls (play)

- **Mouse click** (while grabbed) — hitscan shot along the
  crosshair ray, 120 m, 9-tick cooldown. The click that
  re-grabs the mouse or hits a UI widget never fires.
- **R** — reload (90 ticks, 12-round mag, 60 reserve; dry
  click on empty also starts a reload).
- HUD bottom-left: health **bar** (no number), ammo
  `mag / reserve`, `RELOADING` / `R RELOAD` states.
  Crosshair: white `+`, red `x` hitmarker on hit, grey
  while reloading, amber on empty.

## Model

- NPC capsule ray test (r 0.38, feet honour `pose_drop`),
  zones by hit height: head (one hit), torso (three),
  limb (five). Terrain march + town-box slab test occlude;
  nearest of NPC/world wins. Impact particles (dust world,
  dark red NPC), muzzle burst, 5-tick tracer quad in the
  dynamic Tri stream — no new GPU pipeline.
- NPC health 100. Hit: flinch (18 ticks, knockback, lean in
  the instance matrix, surprised face), relation drop,
  `MEM_SHOT` episodic memory. Alarm: victim + group +
  bystanders within 14 m — civilians **flee** (4.4 m/s away
  from the player, 7 s), guards **aggro** (close to 9 m,
  return fire every ~1.3 s, seeded hit chance by range,
  LOS-gated, 9 damage). Expiry returns to idle and the
  brain decides; group-state writes never overwrite
  flee/aggro/dead members.
- Death: `NPC_DEAD`, corpse falls in the instance matrix
  (pitch over the feet to ~83° over 0.75 s, decaying flop
  wobble, idle joints breathing under the tilt —
  ragdoll-lite, no physics bodies yet), leader promotion
  keeps the group brain alive, mounted corpses dismount,
  dead NPCs skip brain/nav/talk/nameplate/possess.
- Player health 100, regen 6/s after 8 s undamaged. Death
  respawns at the spawn anchor: full health, fresh mag,
  3 s invulnerability, alarm cleared, unpossess/dismount.
- Sound hook: combat queues `SND_*` events (shot/dry/
  reload/hit/kill/hurt/respawn) with positions; the play
  loop drains them into the mixer (noise burst / tone).
  Clip voices can replace the synth per kind later.

Two 60 Hz clocks: weapon/player timers on
`CombatState.tick`, NPC timers on `NpcWorld.ticks`.

## Replay proof

Verbs: `shoot`, `reload`, `aim-npc [idx]`, `goto-npc [idx]`,
`damage-player N` (proof verb; guard fire is the in-game
path), `input CLICK` / `input R`. Expects: `ammo reserve
reloading shots hits kills guard-shots player-health
player-deaths hit-zone tracers combat-particles sounds
npc-health npc-dead npc-fleeing npc-aggro npc-flinch
npc-fall`. The built-in script ends with a combat section:
shoot a civilian (flee), three hits kill, fall settles,
reload refills, shoot a guard (aggro, return fire drops
player health), lethal damage respawns.

Unit tests in `src/combat.blood`: ray zones, fire/flinch/
alarm/reload, headshot kill + fall + corpse not re-hit,
guard return fire + respawn + invulnerability.

## Not yet

Physics-body ragdoll (bbox3d joints exist; corpse is a
tilted instance), weapon viewmodel/aim-down-sights, NPC
weapons beyond guard hitscan, cover/LOS perception beyond
the shot LOS check, health/ammo in the save document,
corpse looting/dragging, player hit direction indicator.
