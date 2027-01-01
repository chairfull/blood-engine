# Pawn + mounting

Unreal-style split: a **Controller** (player input or AI)
possesses a **Pawn**; pawns are controller-agnostic. Any
character pawn **mounts** a seat/vehicle pawn with one verb,
whoever drives it. `src/pawn.blood` is pure CPU (possess /
mount / dismount / drive / prop geometry); `src/play.blood`
wires input, AI, camera and UI; replay drives the same verbs
headless. No replication design (networking removed, see
AAA-ROADMAP.md).

## Model

- Pawn kinds: `PAWN_CHARACTER` (player capsule, NPCs),
  `PAWN_VEHICLE` (cart stub), `PAWN_CHAIR`, `PAWN_BED` (seat
  pawns). Every pawn: pos/yaw, controller
  (`CTRL_NONE/PLAYER/AI`), pose (`POSE_STAND/SIT/LIE/DRIVE`),
  mount/rider links, local seat offset, travel distance.
- Yaw matches the player capsule: 0 faces -Z, right is
  `(cos, sin)` in XZ. NPC model yaw is pawn yaw + pi; sync
  converts both ways (`pawn_sync_npcs`).
- **Possess** (`pawn_possess`): player controller takes any
  pawn. Previous pawn reverts to AI (NPC) or none
  (vehicle/seat); an NPC taken from AI returns to AI on
  unpossess. Refused while the home pawn is mounted — E
  (dismount) first, so rider and driver can never disagree.
- **Mount** (`pawn_mount`, the one verb): character/vehicle
  rider onto chair/bed/vehicle. Occupied seat and self-mount
  refuse; mounting while mounted transfers and frees the old
  seat. Rider snaps to the seat point, takes the mount's pose
  (sit/lie/drive), and `pawn_sync_mounted` glues it to the
  mount transform every tick. `pawn_dismount` exits to the
  mount's right side, standing.
- **Vehicle stub**: cart with bench, rails, four wheels,
  shafts. `pawn_drive_step`: W/S throttle (12 m/s, 18 Shift,
  reverse capped 4), A/D steer only while rolling, drag stops
  an unpowered cart, grounded to terrain, town-box push-out.
  Real vehicle physics (bbox3d dynamics) is the physics slice;
  the pawn contract does not change.
- Pose is state + body drop + frozen walk phase in play.
  Sit/lie/drive clips now exist in the animation core
  (authored bake clips or procedural rig poses, solver
  entry, crossfade — docs/ANIMATION.md); wiring them into
  play (and dropping `pawn_pose_drop` for clip poses,
  whose hips are already lowered) is the integration step.
  Eye height follows pose: stand 1.70, drive 1.55,
  sit 1.30, lie 0.85 m.

## Play demo

Props: two chairs, a bed and the cart at the town pad; one
chair by the spawn. Home capsule, all NPCs, cart and seats are
pawns in one `PawnWorld`.

- **E** — context prompt (UI billboard, always-on-top):
  Sit / Lie / Drive near a free seat, Stand / Wake / Get out
  while mounted, Talk near an NPC otherwise. Dismount beats
  mount beats talk, nearest within 3.5 m.
- **F** — possess nearest pawn within 14 m (characters and
  vehicle first; a chair/bed only if nothing else is in
  reach), F again returns to the home capsule. Camera and
  WASD follow the possessed pawn; your old body stays standing
  where you left it. Possessed NPC walks with the capsule
  mover, its brain/nav paused; possessed cart drives with no
  rider. HUD shows `PAWN <name>` (+ `F RETURN`).
- **NPCs mount too**: every ~30 s a companion is ordered to
  the spawn chair over nav, mounts on arrival with the same
  `pawn_mount`, sits ~15 s, stands and rejoins its group.
  Mounted/possessed NPCs pause brain + nav; the pawn layer
  owns their transform. If the seat is unreachable (pad chairs
  are off the nav component, docs/NAV.md) staging mounts only
  when the player is >30 m away — honest stub until nav
  covers the pad.

Rendering: props are dynamic triangles (`pawn_tris`, ~1k)
through a per-frame GPU stream (`dyn_tri_bytes` in
`src/gpu.blood`, same 80 B baked-colour vertex as the static
set, cap 4096 tris, size-asserted). The cart therefore moves
without touching the static set buffer.

## Replay proof

Built-in `replay` script now also: mounts a pad chair (sit),
bed (lie), cart (drive 3 s, rider-gap expect), dismounts,
possesses the cart directly and drives it, returns, possesses
an NPC and walks it, returns, stages an NPC mount on the
spawn chair, holds it seated, stands it. Verbs: `interact`,
`possess`, `goto-pawn chair|bed|cart`, `npc-sit`, `npc-stand`,
`input E|F`. Expects: `mounted pose pawn-kind pawn-npc
pawn-dist possesses mounts dismounts npc-mounted
vehicle-dist vehicle-speed cart-x cart-z rider-gap`.

## Not yet

Play wiring of sit/lie/drive clips (core landed, see
above), multi-seat vehicles, vehicle dynamics/collision
beyond push-out, AI driving, mountable animals, save of
pawn state.
