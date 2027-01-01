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

Single-clip assets derive the set: idle = cycle-mean-damped
clip stretched to 2.6 s breath, walk = clip as authored,
run = 0.62× time-warp + 1.22× amplitude, strafe = walk
cycle with lateral root track (body facing vs velocity is
what reads as strafing), back = time-reversed cycle. An
authored multi-clip bake replaces derivation clip-for-clip
through the same `AnimClip` shape; derivation is the
honest fallback, not authored content.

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

## Play demo

Player body faces aim yaw while moving (strafe/backpedal
read through the 2D tree; previously body faced velocity).
Player instance rotation now maps model +Z onto pawn
forward (`rot_y(pi - face_yaw)`, same fix in stream) — the
body previously faced backward. NPCs look at the player
head inside 14 m, player upper body aims with camera
pitch/yaw, feet IK on terrain for both. Near (<25 m) actors
evaluate exactly per frame; far NPCs use the pose cache.
Exit line: `anim-evals`, `anim-cache`, `anim-buckets`,
`anim-transitions`. R9 verdict owed: strafe/back feel,
NPC look-at, foot planting on slopes, frame-mean vs the
pre-anim build at 20/50 NPCs.

## Numbers

`anim-test` prints pose-eval µs (blend+look+IK+joint bytes,
200 reps) on the machine that runs it — VM numbers are path
proof only. The R9 number that matters is play frame-mean
with the exit-line anim counters beside it.
