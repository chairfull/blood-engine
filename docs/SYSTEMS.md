# Remaining AAA systems v1 (slice 10)

Cores for roadmap slices 6 (NPC depth), 9 (profiling),
10 (audio), 11 (particles/VFX/post), 12 (save; UI was v1
already), 13 (physics depth), 14 (platform). Honest scope:
each is a working core with tests and a verb, not the final
AAA form. Numbers are VM CPU unless named; R9/FX-6300
verdicts owed for everything visual/audible.

```sh
./bin/cannibal systems-test   # all cores below
./bin/cannibal audio-test     # + ALSA/null output label
./bin/cannibal particles-test # pool + post reference
./bin/cannibal save-test      # roundtrip hash + apply
./bin/cannibal phys-test      # crate stack/joint/cloth
./bin/cannibal npc-test       # depth + 500 census ms/tick
./bin/cannibal stealth-test   # senses/suspicion/crime
./bin/cannibal platform-test  # pad/dynres/backend probe
./bin/cannibal profile [frames]
./bin/cannibal play [--dynres]  # P profile HUD, F5/F9 save/load
./bin/cannibal replay script.txt  # save [path] / load [path]
```

## Profiling (`src/profile.blood`)

Fixed-slot CPU zones (frame/sim/npc/phys/quest/anim/ui/
gpu-submit/audio/particles/stream/save), nesting stack,
calls/mean/max/last-frame per zone. Frame pass ring: last
240 frames of per-pass ms + frame ms, mean/p95/max per pass,
coverage = pass-mean sum / frame mean. `profile` verb runs
zones over a real systems workload (32-voice mix, ~20k
particles, cloth) and prints the report. In play, P toggles
HUD lines (frame mean/p95, coverage, pass + zone ms); exit
prints the full report. Passes wired in play: sim, ui,
gpu-submit. **Not v1:** GPU timestamp queries — `gpu-submit`
is CPU submit+present-wait wall time, labelled as such;
bgpu pass timestamps are the next profiling slice, and the
roadmap acceptance (passes sum to frame ±10% on R9) needs
them plus the user's frame numbers.

## Audio (`src/audio.blood`)

Spatial mixer depth: 64 fixed voices (tone / noise / WAV
clip / procedural synth), buses sfx/music/voice/ambience
with dialogue ducking of music (attack/release smoothed,
ambience half-depth) and a soft-knee limiter (pre-limiter
peak/clips still reported). 3D: inverse/linear/exponential
distance models, equal-power pan, behind-listener
attenuation + pan compression, air-absorption lowpass,
doppler-lite from source+listener velocity, and occlusion
by wall AABBs (segment-vs-box, absorption stacks, gain cut
+ muffling; host-fed factor max()es with walls). Reverb
zones (AABB wet/decay/damp, room/hall/cave/outdoor presets,
listener-in-zone blends) feed a Schroeder reverb (4 combs
+ 2 allpass per ear); per-voice send auto by distance/bus
or explicit. Procedural nature synth, no samples: wind
(gusting filtered noise), rain (bright noise + droplet
patter), footstep (thump + surface noise, 0 grass..1
gravel), bird chirp, thunder rumble. WAV load: RIFF PCM
8/16/24/32 + float32/64 + WAVE_FORMAT_EXTENSIBLE, 1-8ch
downmixed to mono/stereo, linear-resample at mix time
(pitch/doppler multiply the cursor). Voice stealing is
priority-first (dialogue > important > normal > ambience;
then quietest, then oldest) and a newcomer is rejected if
every active voice outranks it. Ideas cf. Fletch (priority
stealing, sub-bus ducking); implementation is ours.
Mixing is pure CPU into a stereo f64 block; the s16
conversion of that block is what output receives and what
tests assert. Output: ALSA via dlopen (`libasound.so.2`,
non-blocking S16_LE stereo 48 kHz) — no link-time
dependency; any failure = null sink with the reason in the
label (`audio-test` prints it; VM = null, no device).
Play: pad tone on music bus, wind ambience synth, bark
blips on voice bus at dialogue priority (ducks music),
footsteps by distance travelled, listener pos/fwd/velocity
follow the player. **Not yet:** streaming decode (music/TTS
are clip voices when a decoder lands), HRTF, occlusion
portals/diffraction, device selection, occluder/zone
authoring from scene data (API exists; play registers none
yet). Acceptance numbers in `audio-test`: doppler factors,
wall occlusion, cave-vs-outdoor reverb tail, duck depth,
synth energies, 64-voice mix ms with walls+zones (VM CPU);
audible verdict is the user's machine.

## Particles/VFX/post (`src/particles.blood`)

CPU particle pool: dense swap-remove slots, capacity
65536 with counted refusals, emitters (rate accumulator,
cone sampling, speed variance), gravity/drag, life fade,
billboard quads into the existing dynamic Tri stream (play
emitter at the pad; software rasteriser in tests). Pool
layout is the upload shape for a future GPU compute pool;
100k GPU particles are **not** v1 — `particles-test`
reports the CPU step ms at 65536 honestly.
Post reference passes over f64 RGB: bloom (threshold +
separable blur + add), SMAA-lite (luma edge + directional
blend; not SMAA pattern/area search), TRAA-lite (history
clamp to 3x3 neighbourhood + alpha accumulate, Halton
jitter sequence exposed). This is the design contract +
reference math for the GPU post chain. **Not v1:** GPU
bloom/TRAA/SMAA passes, trails, decals, weather. ThreeBlood
note (docs/CANNIBALISE.md census): TRAA/SMAA are adopted
techniques there; our order is TRAA first (jitter +
reprojection + clamp), SMAA only if TRAA ghosting/softness
fails the R9 shot-pair verdict — running both by default
pays twice for one problem.

## Save (`src/save.blood`)

Versioned text document (`cannibal-save 1`): tick/hour,
player, persons (pos/yaw/needs/state/kind/relationships/
alert/dialogue stage/home/post), person memories, quest
states by id, flags, item taken flags. Floats quantised to
milli-units: serialise → parse → serialise is byte-identical,
FNV-1a checksum in the document verifies the body; wrong
magic/version/checksum refuses the load (never half-applies).
Unknown lines ignored (forward-compatible within v1).
Play: F5 save / F9 load `save.cannibal`, hash printed.
Replay: `save [path]` / `load [path]` verbs (replay has no
quest world, so its quests save empty — play saves real
quest state). **Not v1:** multiple slots, pawn/mount state,
streaming residency, compression, migration beyond version
refusal.

## Physics depth (`src/physics.blood`)

Dynamic crates are real bbox3d bodies in the play world
(3x3x2 stack at the pad, drawn oriented via body rotation
through the dynamic Tri stream; stack bench in `phys-test`:
27 crates settle, checksum + step ms printed). Distance
joints wrapped for real (rod + spring variant); other
bbox3d joint kinds unwrapped until a game needs them.
Cloth: verlet patch, pinned top row, wind acceleration,
structural distance constraints, tri emission (banner at
the pad in play). **Not v1:** vehicle dynamics (pawn cart
is still kinematic), destruction, cloth collision/shear/
bend, ragdoll. Player capsule stays kinematic-analytic for
deterministic replay.

## NPC depth (`src/npc.blood`, root brain)

Types on the shared brain: social/worker/guard
(deterministic mix, index 0 social). Worker: at post
(idle/work) 09–17, walks to post first. Guard: night
patrol instead of rest; notice-running raises alert,
warns, dings relationship. Episodic memory per person
(kind/who/tick/salience, cap 16 with weakest eviction,
refresh instead of dupes, exponential decay half-life ~6
game hours). Relationships: rel_player/rel_group −100..100,
groupmates hear diluted changes, talking bonds the group.
Dialogue: E-talk line by type + relationship tier +
strongest memory ("I saw you running earlier") + needs,
rotated by dialogue stage; talk records memory and raises
relationship. `npc-test` includes the 500-thinker census
(synthetic grid, demoted records, ms/tick on VM).
**Not v1:** dialogue trees/choices, jobs beyond post,
HTN, turned/Affected memory-off mode, per-game type data
documents (types are engine enums until a game forks them).

## Stealth senses (`src/stealth.blood`)

Shared lit/loud/silhouette exposure model, vision cone x
light level, hearing radii with wall attenuation, suspicion
states incl. searching, raycast LOS + reaction delay,
witnessed crime into bus/NPC memory, civilian flee-and-
report, surrender/downed. Body telegraph only, no meter UI.
Full contract: docs/STEALTH.md.

## Platform (`src/platform.blood`, `src/wayland.blood`)

Gamepad: Linux joystick API — `/dev/input/js0..3` opened
`O_RDONLY|O_NONBLOCK` (libc dlopen), drained every frame in
`pad_merge` (never blocks), hotplug reprobe ~2 s, 8-byte
js_event parser, deadzone with rescale, merge into WinInput
(left stick WASD, right stick look, A jump held, X interact/
Y possess/B view/back+start lock as rising edges). Evdev is
the long-term API (rumble/touchpad); js records are
fixed-size. Dynamic resolution: controller (EMA vs target,
hysteresis, cooldown, 0.5-1.0 scale) + `play --dynres`
applies it via surface resize; default off until R9 verdict.

Native Wayland (`src/wayland.blood`): libwayland-client
dlopen, wl_compositor + xdg-shell toplevel + wl_seat
pointer/keyboard (evdev codes), zwp_relative_pointer +
zwp_pointer_constraints locked pointer for mouse lock,
hand-built xdg/zwp wl_interface tables (not in libwayland),
@c_fn listeners into a std.hot state box, deferred
ack/pong/seat-bind in poll. Same WinInput as X11; surface
via bgpu RawWindowHandle.Wayland. Opt-in: `CANNIBAL_WAYLAND=1`
or Wayland-only session; any failure falls back to X11/
XWayland, `CANNIBAL_X11=1` forces X11. Caveats: no wl_shm
loading frame yet (surface transparent until first present,
never black), no set_cursor (compositor cursor), keymap not
parsed (evdev codes are layout-stable for game keys),
compositor verdict owed on KDE. Windows: not started.
