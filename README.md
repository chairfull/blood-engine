# Cannibal Engine

A game engine in [Blood](https://github.com/anomalyco/blood), built
agent-first: no editor, CLI verbs, headless everything, screenshots
as proof.

Why: compile times in seconds, binaries in kilobytes, and full
ownership of the hot paths — characters, visibility, lighting —
instead of renting them from a general engine.

## Floor

Weak hardware is the design target, not an afterthought:

- CPU: `BLOOD_CPU=generic` builds must work (no AVX2 assumption).
- GPU: old Vulkan hardware must run it; quality tiers scale up.
- Every feature ships with a number: frame ms, build s, binary KB.

## Cannibalise, with credit

The Blood ecosystem is days old and full of good work. We take
techniques and, where licences allow, code — credited precisely in
`ATTRIBUTION.md`, marked where copied. See `docs/CANNIBALISE.md`.

## Status

Slice 1: skeleton, headless `shot` verb, first character render.
Slice 2: glTF character import — `shot-gltf` renders a skinned,
animated, textured sample character; see `docs/GLTF.md`.
Slice 3: bake — GLB → flat `.atrium-asset`, f32 SoA skinning,
crowd yardstick, runtime-only binary; see `docs/BAKE.md`.
Slice A (GPU): renderer seam + bgpu offscreen path — GPU
skinning, GGX + wrap shading, shadow map, MSAA; `shot-gpu` /
`bench-gpu`, backend selectable on `shot-studio`. Proven on
llvmpipe (CPU adapter); R9 proof pending, see `docs/GPU.md`.
Looks: procedural eyes, card hair, GGX specular, idle-pose
studio shots (`shot-studio ... [anim] [index] [t] [hair]`).
Terrain: stamp-stack documents baked to tiles, `shot-terrain`;
see `docs/TERRAIN.md`.
Play: `play` window (X11 + bgpu surface, WASD/mouse, fixed
60 Hz) walking terrain/plaza; `replay` headless proof;
see `docs/PLAY.md`. Night demo: `play --demo` Lantern Row
village + 3-quest chain; see `docs/DEMO.md`.
Nanite-lite: 128-tri clusters, LOD chain, CPU screen-error
select (`bench-cluster`); see `docs/NANITE.md`.
PBR: metallic-roughness maps/slots/bank, GGX + procedural
env, `shot-pbr` material grid; see `docs/PBR.md`.
Streaming: 4x4 cells x2 portal-linked regions by residency
budget, bake-on-demand stamp tiles, HLOD ring, no loading
bars (`stream-test`, `play --stream`); see
`docs/STREAMING.md`.
Face + hair: sparse morph apply (CPU + GPU vertex shader),
expression/viseme layers, blink/breath idle, elliptical-GGX
hair + deep-opacity approximation + card LOD/impostor tiers
(`face-test`, `shot-face`; docs/FACE-HAIR.md).
Animation: blend trees (1D speed, 2D strafe/back),
additive look/aim, root motion, foot IK + look-at head,
foot-plant transition solver, ACL-style packing policy +
quantised crowd pose cache (`anim-test`, play demo;
docs/ANIMATION.md).
Systems v1: profiling zones/pass ring, audio mixer
(ALSA/null), CPU particles + post reference, versioned
save, dynamic crates/joints/cloth, NPC memory/relationships/
dialogue/types, gamepad stub + dynamic resolution
(`systems-test`, `profile`; docs/SYSTEMS.md).
Inventory: item registry, per-pawn carry (NPCs included),
pickup/drop/give, hotbar 1-5, consumable/tool use, weight
cap, ownership/steal events on the quest bus, save lines
(`inv-test`; docs/INVENTORY.md).
Household: door layers (unique identity/status paint/
lock/knock/enter previews consistent), rota snow-
clearing as visible work, courting by deeds with family
veto, rival traces + search pairs (peripheral witnesses
included), per-person gift likes/dislikes discoverable
by dialogue, attributed barks (source + reason, no
orphans), fixed-order sleep reckoning
(`household-test`, `shot-household`; docs/HOUSEHOLD.md).
Soak: seeded town through 30/100 sleep reckonings
(household+NPC+memory distributions, bounded/no-NaN
asserts) + tick scale at 50/200/500/1000 persons
(`soak`; docs/SOAK.md).
Interiors: portal-room demo house in play — shell with door/
windows, furnished living/kitchen/bedroom, seamless enter,
interior lamps, portal occlusion culling, resident NPC home
(`interior-test`, `shot-house`); see `docs/INTERIORS.md`.
Lighting: 3 shadow cascades + static cache/staggered far
redraw, clustered point/spot/area lights (256 cap, CPU
froxel assignment), day/night sun cycle, sky-probe ambient
(`bench-lights`, `play --lights N --time H`); see
`docs/LIGHTING.md`.

Murals: seeded procedural wall-mural candidates for
household/town walls (status/story motifs, figure row,
story ticks), pick-by-eye gallery (`mural-list`,
`shot-mural`; docs/MURAL.md). Counterweight pulley/platform
is a labelled STUB prototype (`counterweight-test`,
`shot-counterweight`; docs/COUNTERWEIGHT.md).
Editor: stamp edit verbs, `play --watch` hot reload,
`shot-diff` QA gate, `inspect` scene JSON
(docs/EDITOR.md).

## Build

`bin/cannibal` is the generic x86-64 build, committed by CI on
every relevant push to main — pull and run it, no local build
needed. To build yourself: `./build.sh` (Blood 0.0.26). First
build in a fresh checkout is cold (~2 min; Blood's store is
per checkout path, see `AGENTS.md`), rebuilds are seconds.

## Principle

Engine, game, world, and characters stay separate: engine is generic,
world is stamp documents, characters are flat assets, game is data +
rules. Formats outlive engines; portability is insurance.
