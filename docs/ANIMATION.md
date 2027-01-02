# Animation core

```sh
./bin/cannibal anim-test                 # synthetic + CesiumMan proof
./bin/cannibal anim-test assets/mpfb_male.atrium-asset
./bin/cannibal anim-test -               # synthetic only
./bin/cannibal play                      # blend/look/IK demo (below)
```

`src/anim.blood`. Everything is pose space: local TRS per
node in flat arrays, caller-owned scratch, clips as flat
binary-searched channels sampled into a pose. The blended
pose emits GPU joint bytes through `JointPrep` topology and
inverse-binds (`anim_pose_joint_bytes`), reusing the
joints.blood affine multiply; instances with evaluated
bytes (`CrowdInstance.joints`) bypass the phase pose cache,
empty bytes keep the old cache path (crowd bench, stream).

## Rig detection (name-free)

The bake drops node names, so the rig is found from rest
FK over skin joints: head = highest, feet = lowest pair
(toe promoted to ankle), knee/thigh/hips by parentage,
spine by ancestry, forward from toe offset, root = highest
skin ancestor of hips. Matrix ancestors (CesiumMan
`Z_UP`/`Armature`) are decomposed, so model space is Y-up,
forward +Z for both shipped rigs. A rig that fails
detection is `valid=false`: blending/root still run,
IK/look no-op. Parent scale is assumed ~1 in FK.

## Blend trees

- 1D speed (`anim_blend1d`): hat weights over sorted node
  speeds, clamped ends, sum 1. Loco nodes idle 0, walk
  1.45, run 4.2 m/s.
- 2D direction (`anim_blend2d`): gradient-band
  interpolation over (right, forward) velocity nodes —
  idle (0,0), walk, run, strafe ±1.3, back −1.1. Local
  support, exact at nodes, normalised.
- Clips share one loco phase in cycles (sync group); idle
  runs on wall-clock. Weights damp at ~8/s in `AnimState`;
  phase advances by ground speed over blended stride
  (renormalised over loco clips), so feet match ground
  speed at every blend — the no-foot-slide acceptance,
  asserted at 0.8/1.45/2.8/4.2 m/s in tests.
- In-place forward clips are stride-matched from the clip
  itself (`anim_clip_measured_stride`: ankle forward range
  = step length, cycle = two steps), not metadata speed x
  duration — the MPFB procedural walk swings wider than
  1.83-2.08 m/cycle, so metadata phase slid the feet.
  Measured stride drives phase/root (clamped 0.6-1.8x);
  blend node keeps its ground speed so NPC-speed walkers
  get the full pose at speed/stride cycles/s. Strafe/back keep
  metadata (forward ankle range is not their stride).
- Turn/accel lean: `AnimInput.facing_yaw` change gives a
  damped turn rate; roll into the turn (turn_rate x speed,
  clamped 0.22 rad) + accel/cruise pitch lean distribute
  over hips/spine/neck/head (`anim_layer_lean`), legs
  planted, IK after. NPC facing is rate-limited
  (`npc_turn_toward`, walk 3.2 / flee 5.0 / social 2.2
  rad/s) instead of snapping, so the blend reads the
  transient strafe and lean can engage. Pose-cache key
  carries a lean bucket.

Single-clip assets derive the set: idle = cycle-mean-damped
clip stretched to 2.6 s breath, walk = clip as authored,
run = 0.62× time-warp + 1.22× amplitude, strafe = walk
cycle with lateral root track (body facing vs velocity is
what reads as strafing), back = time-reversed cycle.

## Authored multi-clip bake

Bake format v5 (docs/BAKE.md) carries every authored clip
by name: a GLB with idle/walk/run/sit animations bakes the
whole set, and `gltf_add_animations` appends clips from
animation-only GLBs (same name replaces) before baking.
`anim_clip_set` is the actor entry point: loco set +
sit/lie/drive mount clips + authored gesture clips
(`gestures[kind]`, empty name = procedural fallback) +
`authored_mask` (1 idle, 2 walk, 4 run, 8 sit, 16 lie,
32 drive, 64 talk, 128 wave, 256 nod, 512 shake, 1024
shrug, 2048 point, 4096 reach). Name matching is
normalised-contains over aliases (idle/stand, walk,
run/sprint, strafeleft/right, backpedal, sit/seated/chair,
lie/sleep/bed, drive/cart, talk/conversation/chat,
wave/greeting, point, reach/pickup/opendoor/door, shrug,
nod, headshake); gesture slots claim after loco/mount and
skip claimed clips, so one baked clip fills one slot.
Authored clips replace derivation clip-for-clip through
the same `AnimClip` shape, root track extracted per clip;
missing slots derive from the authored walk (or the
legacy single clip). A travelling authored loco clip
moves its blend node to its natural speed (stride /
duration, clamped walk 0.5-2.4, run 2.4-7.0 m/s) so
playback is ~1x at the node; phase still divides ground
speed by stride, feet match at every blend. Seat-origin
authored sit/drive clips (ankles below ground) are
root-shifted so feet land at rest ankle height.
Legacy `channels`/`duration` mirror clip 0 everywhere.

## Mount poses (sit / lie / drive)

Authored sit/lie/drive clips win; otherwise a procedural
pose clip is built from the rig by limb-direction targets
(thighs forward + shins down + hips at seat height for
chair/cart, whole-body pitch-back for bed, hands forward
for drive, hands to thighs for chair) with a breath key.
Pose origin is the ground under the seat and hips are
already lowered in the pose. A mounted pawn pos is the
seat point, so instance placement subtracts
`pawn_pose_drop` exactly once as the seat→ground
conversion — that is not a second lowering, and nothing
may apply another drop on top of the clip.
`anim_state_set_pose` enters/leaves a pose: entry runs the
foot-plant transition solver against the current loco clip
(feet stay planted while hips drop), `anim_state_pose_step`
eases the crossfade, `anim_state_pose_set` builds
loco → mount crossfade → gesture → look → foot IK (IK
fades out as the mount takes over).

## Dialogue gestures

Additive layers over any base pose: nod, shake, shrug,
wave, point, reach (handle/seat/table), talk-hands
(`anim_gesture_layer`, one-shot sin envelope ~1.1 s, talk
loops, weight eases in/out). Authored gesture/talk clips
win over the procedural layer and blend upper-body-masked
(spine/neck/head/arms; hips/legs stay with the base), so
a standing talk clip gestures over a seated or walking
base without standing the actor up; while moving,
gesture weight shrinks to 0.4. Arms are detected in
the rig (lateral spine branches: upper arm/elbow/hand per
side, T- and A-pose alike) and driven by limb-direction
targets, no bone axes. `anim_gesture_for_line` maps a
bark/dialogue line to a gesture by keyword (greeting →
wave, directions → point, uncertainty → shrug, short
negation → shake, else nod/talk) so NPC talk animates
without authored data. `anim_state_gesture` plays one on
an actor state.

## Additive layers: look / aim

`AnimLayer` = per-node delta rotation/translation + mask;
apply is `q = frac(dq, weight·mask) · q`, weight 0 an exact
no-op, mask 0 nodes never move. Layers build from a clip
relative to a reference pose (`anim_layer_from_clip`) or
from a look/aim direction (`anim_layer_look`): the world
delta (yaw clamp ±1.05 rad, pitch ±0.60) distributes spine
0.35 / neck 0.25 / head 0.40, arms follow the chest share,
converted to local space against the current pose — no bone
axis assumptions. Legs are mask 0 and stay planted.

## Root motion

Extraction: the root node's translation channel becomes a
model-space root track (`anim_extract_root_track`); when it
actually travels (>5% of height), `root_in_pose` is set and
horizontal travel is stripped from the sampled pose — the
actor owns that displacement, bob/sway stay. In-place clips
carry authored stride metadata instead (speed × duration /
place scale, direction per blend node), the Bloodlathe
foot-plant-data pattern. `anim_root_delta` gives per-tick
displacement across loop wraps; `anim_root_apply` moves a
world position by it (root-authoritative actors). Play is
controller-authoritative (capsule/nav own position), so
root delta there is phase accounting: phase rate is derived
from it, which is what kills foot-slide. Tests assert root
travel equals ground travel and extracted hips stay at
origin while the cycle delta carries the full stride.

## Foot IK + look-at head

Two-bone analytic IK per leg against terrain height deltas
under each foot (model units): pelvis drops to the lower
foot plus the geometric reach deficit at stride extremes
(clamped ±18% height), then hip/knee solve so the ankle
lands on its ground target, reach-clamped to leg length,
pole toward model forward. Weight fades the correction
(airborne/mounted). Look-at is the additive layer above.
Ground deltas smooth at 12/s in state; play samples terrain
at last frame's foot XZ (one-frame lag, invisible at 60 Hz).

## Foot-plant transition solver

Bloodlathe technique (docs/CANNIBALISE.md, credited there):
transitions keep the planted foot planted. Contacts are
detected from the clip itself (ankle-height minima over the
cycle); on a stable dominant-clip change the solver
searches 48 phase offsets for the incoming clip minimising
planted-weighted foot displacement at the switch instant
(low foot = planted = high weight) and folds the offset
into phase permanently. `anim-test` prints score
before/after; tests assert improvement on idle→walk,
walk→run, walk→strafe and contact phases ~half a cycle
apart. Far-tier actors skip the solver (cached poses).

## ACL-style crowd compression + pose cache

Policy from ThreeBlood/ACL (docs/CANNIBALISE.md): crowd
clips pack, hero/app-readable values stay exact, a clip
that cannot hold the error gate is not packed. Implemented
core (`anim_pack_quat`/`anim_pack_vec3`/`anim_acl_estimate`):
smallest-three quaternions at 32 bits/key, 16-bit/component
translation over track range, constant-track and
default-track elimination, measured round-trip error per
clip in `anim-test` (gate: quat `1-|dot| < 0.001`).
Design for the bake landing spot: packed clips become a
new `.atrium-asset` section (channel headers gain a codec
field; format 0 = raw f32 as today, 1 = packed), decoded
at load into the same flat `AnimClip` — runtime sampling
never sees the codec, hero clips stay raw. Full ACL adds
per-track bitrate search against bone-space error,
segmenting and range reduction; that is bake-time work
behind the same gate, no C++ decoder in the runtime.

Runtime crowd reuse is the quantised pose cache
(`AnimPoseCache`): far actors share evaluated joint bytes
by quantised state (velocity 0.5 m/s buckets, phase 1/30
cycle, look 15° buckets), ring-evicted at 256 buckets.
Same discipline as the joints.blood phase buckets, keyed on
full blend state. 500 synthetic crowd states quantise to
far fewer buckets (asserted); play prints
`anim-cache=uses/lookups anim-buckets=N` on exit.

## Play

Play runs the full clip set (`play_anim_new` →
`anim_clip_set`): authored idle/walk/run/strafe/back in
the blend tree, pawn pose drives sit/lie/drive mount
clips for NPCs and the player body (mounted loco input
zeroes — cart velocity is not legs), mount entry reaches
for the seat, and barks drive dialogue gestures (line →
wave/point/shrug/shake/nod, then talk hands for the bark
panel, fade out; seated speakers gesture over the sit
clip). During the mount crossfade, fill adds back the
uneased share of the placement pose-drop so the body
sinks once. Mounted/gesturing actors always evaluate
exactly (the far pose cache key carries neither pose nor
gesture); other far NPCs use the cache. Player body faces
aim yaw while moving (strafe/backpedal read through the
2D tree). NPCs look at the player head inside 14 m,
player upper body aims with camera pitch/yaw, feet IK on
terrain for both. Exit line: `anim-evals`, `anim-cache`,
`anim-buckets`, `anim-transitions`, `anim-authored`
(mask), `anim-gestures`, `anim-mounts`. No table/door
interactable exists in play yet — reach is wired to
mount entry and ready for them. R9 verdict owed: sit/talk
read, strafe/back feel, NPC look-at, foot planting on
slopes, frame-mean at 20/50 NPCs.

## Numbers

`anim-test` prints pose-eval µs (blend+look+IK+joint bytes,
200 reps) on the machine that runs it — VM numbers are path
proof only. The R9 number that matters is play frame-mean
with the exit-line anim counters beside it.
