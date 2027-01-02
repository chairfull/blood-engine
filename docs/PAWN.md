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
- **Vehicle**: cart with bench, rails, four spoked wheels,
  shafts; **two seats** — driver (left, DRIVE pose) and
  passenger (right, SIT pose), `pawn_mount_seat` picks a slot,
  `pawn_mount` fills driver first; E prompt reads Drive/Ride,
  driver exits left, passenger right. `pawn_drive_step_ex`
  (W/S throttle, A/D steer, Space handbrake, terrain grade):
  engine accel tapers to top speed (12 m/s, 18 Shift, reverse
  capped 4), S brakes before reversing (W out of reverse),
  bicycle-model steering (yaw = v/wheelbase·tan(steer), lock
  shrinks with speed, no turn at standstill), slope gravity
  rolls an unpowered cart downhill (gentle grades hold parked,
  handbrake holds any), rolling+aero drag, town-box push-out
  scrubs speed on impact. Grade is sampled ahead/behind the
  axles on the tile the bbox3d heightfield was baked from;
  body/seats pitch with it. Wheels spin (`wheel` = dist/r)
  and front wheels steer with the smoothed steer angle.
  Camera: 9 m boom while driving (5 m on foot), heading
  gently follows the cart while rolling, mouse overrides.
  HUD shows cart speed + controls. bbox3d rigid-body vehicle
  dynamics remain a later slice; the pawn contract does not
  change.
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
- **NPC passenger**: `play_npc_ride_now` stages a companion
  into the passenger seat through `pawn_mount_seat` (replay
  `npc-ride`; nav order-to-cart is the AI follow-up, same
  staging honesty as the chair). Passenger rides through
  driving/braking, exits via `npc-stand` or E while possessing
  the cart.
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
bed (lie), stages an NPC cart passenger, E-drives with W+D
(wheel/steer/boom/passenger-gap expects), Space-brakes to a
stop, exits (passenger stays), stands the passenger,
possesses the cart directly and drives it, returns, possesses
an NPC and walks it, returns, stages an NPC mount on the
spawn chair, holds it seated, stands it. Verbs: `interact`,
`possess`, `goto-pawn chair|bed|cart`, `npc-sit`, `npc-stand`,
`npc-ride`, `input E|F|SPACE`. Expects: `mounted pose
pawn-kind pawn-npc pawn-dist possesses mounts dismounts
npc-mounted vehicle-dist vehicle-speed vehicle-wheel
vehicle-steer vehicle-slope passenger passenger-gap boom
cart-x cart-z rider-gap`.

## Not yet

Play wiring of sit/lie/drive clips (core landed, see
above), bbox3d rigid-body vehicle dynamics, AI driving/nav
order-to-cart, mountable animals, save of
pawn state.
