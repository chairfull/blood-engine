# AAA roadmap audit

Goal: generic engine to AAA standard for varied high-quality
games. Buildings/interiors/world content are per-game, not
engine priority. Floor: FX-6300 generic CPU + R9 200 (GCN 1.0)
1080p; tiers scale up, never design only for the floor.
Measured baseline (R9, Dec 31–Jan 1): terrain play 1.71 ms
uncapped, 50 NPCs 3.26 ms, crowd 500 = 20.9 ms (wait-bound),
single character 1.36 ms. No number, no claim: every slice
lands with its acceptance test measured on R9 + generic build.

## Architecture direction (user, Jan 1 2027 — binding)

- **PBR materials: yes.**
- **Networking: not important, no multiplayer planned.**
  Deprioritised/removed from the roadmap. Revisit only if a
  game demands it; do not design systems around replication.
- **Lighting + face blending + hair: high priority.** Papers
  in godot-plus `docs/RESEARCH.md`: Kajiya-Kay → Huang
  elliptical GGX hair shading, deep opacity maps, guide/wisp
  strand skinning, far-field hair LODs (arXiv:2405.10565),
  NeDO (arXiv:2612.31513), d'Eon & Luebke skin SSS wrap.
- **Scene system is questionable: streaming for EVERYTHING,
  no loading bars.** No scene-swap loading screens; world,
  assets, characters stream by residency budget. Portals
  (Villainitis pattern) = streaming another region/scene
  seamlessly through a doorway, not a load.
- **Root NPC system shared across games, super efficient.**
  One basic NPC core (person records, needs, schedule,
  perception, memory); advances in one game apply to the
  rest. NPC *types* vary per game on top of the root.
- **Pawn system (Unreal-style).** Controller-agnostic pawns;
  player/AI possess any pawn. Mounting system any pawn can
  use: vehicles, chairs, beds, mounts — one verb, any pawn.
- **Cinematics HL2-style: never break for a cinematic.**
  In-world scenes via look-at triggers + area/volume system
  (Godot Areas pattern): volumes fire events, actors stage
  themselves, player keeps control.
- **Root quest system, game-agnostic.** Listens to game
  events, triggers things. Design proposal below.

## Current vs AAA, per system

| System | Current | AAA gap |
|---|---|---|
| Animation/face | **Animation v1: 1D/2D blend trees, additive look/aim, root motion, foot IK + look-at, foot-plant transition solver, ACL-style packing + quantised pose cache (`anim-test`, docs/ANIMATION.md)**; face blending v1 (docs/FACE-HAIR.md); **authored multi-clip bake v5 (idle/walk/run/sit by name), mount pose clips + dialogue gestures + solver entry (docs/ANIMATION.md)** | Ragdoll, hand/weapon IK, play wiring of mount/gesture; anim + face R9 verdicts owed |
| Hair | 460 cards, strand grooves, **elliptical GGX + shifted KK, deep-opacity approx, card LOD tiers + shell impostor (docs/FACE-HAIR.md)** | True deep opacity maps, guide/wisp strand skinning, per-instance hair in play, hair shadows |
| Lighting | Lighting v1: 3 cascades + static cache/stagger, clustered point/spot/area (256, CPU froxels), day/night, sky-probe ambient (docs/LIGHTING.md) | GI probes, volumetrics, shadowed spots, true LTC tables, albedo set relight |
| Materials | PBR v1: MR/normal/AO maps + slots/bank, GGX + procedural env, shot-pbr grid (docs/PBR.md) | BC7 bake, per-material residency, anisotropy, SSS, decals |
| Streaming | Cells v1: 4x4x2 regions, budget tiers FULL/HLOD/evict, bake-on-demand, portal prefetch+swap (`stream-test`, docs/STREAMING.md) | **Streaming everything**: async bake/upload, portal stencil, texture streaming, nav/physics per cell, no loading bars |
| Geometry | Whole meshes, per-instance draws | **Nanite-lite clusters** (docs/NANITE.md): v1 CPU partition/LOD/select landed; GPU cull + indirect + DAG cut gated on R9 dense-scene bench |
| Pawn/mount | Pawn v1: controller possesses any pawn (capsule/NPC/cart/seat), one mount verb chair/bed/vehicle, NPC sits (docs/PAWN.md) | Play wiring of sit/lie/drive clips (core landed), multi-seat, vehicle dynamics, AI driving |
| NPC root | Brains v1 + depth v1: types (worker/guard/social), memory, relationships, dialogue (`npc-test`, docs/SYSTEMS.md) | Dialogue trees, jobs beyond post, per-game type data, R9 census |
| Quest | Quest v1: event bus, data quest documents (fetch+witness), storylets, witness memory (`quest-test`, docs/QUEST.md) | Dialogue trees, save, HTN execution |
| Cinematics | Volumes v1: sphere/box areas enter/exit/stay, look-at cone+dwell, pad/sign demo in play (docs/QUEST.md) | Actor staging verbs, bark/dialogue presentation depth |
| Physics | bbox3d + dynamic crates, distance joints, verlet cloth (`phys-test`); kinematic capsule | Vehicle dynamics, other joint kinds, destruction, ragdoll |
| Particles/VFX | CPU pool + billboards, post reference bloom/SMAA-lite/TRAA-lite (`particles-test`, docs/SYSTEMS.md) | GPU particles/post passes, trails, decals, weather |
| Audio | Mixer v1: 64 voices, 3D attenuation/pan, occlusion approx, WAV, ALSA/dlopen or null sink (`audio-test`) | Streaming music/TTS decode, reverb/HRTF, audible verdict |
| UI/text | 3D-native UI v1: one tree screen+world, SDF stroke text, layout, raycast/mouse pointer, nameplates/barks/prompt/sign (docs/UI.md) | MSDF typeface, menus/focus/gamepad, localisation, wrapping/scroll |
| Save | Save v1: versioned world/person/quest document, checksum, F5/F9 + replay verbs (`save-test`) | Slots, pawn/streaming state, migration |
| Tooling/profiling | CPU zones + pass ring, `profile` verb, P HUD (docs/SYSTEMS.md) | GPU pass timestamps, hot reload, inspector |
| Platform | X11/XWayland + gamepad stub (probe/parser/merge), dynres controller `--dynres`, Wayland probe/design | Native Wayland, Windows, pad device read, dynres R9 verdict |
| Networking | None | **Removed — no multiplayer planned** |

## Quest system design proposal

Research lines: event-driven quest (publish/subscribe game
events, quest graph as data), **storylets** (quality-based
narrative: small content units gated by world state, Failbetter
pattern), **HTN/planning** (quest as goal decomposition the
NPC/quest planner solves), **Echoes memory** (event memory
with salience/decay feeding dialogue + quest triggers).
Citations to expand in RESEARCH style before building.

Proposed root design (game-agnostic, data-driven):
- **Event bus**: typed game events (`npc_greeted`,
  `item_taken`, `area_entered`, `pawn_mounted`, …) with
  actor/target/place payload; every system publishes, quest
  + NPC memory + cinematics subscribe. Signal-based,
  change-only (standing rule).
- **Quest records**: id, stages as predicates over events +
  world flags, triggers as effects (spawn, bark, unlock,
  schedule change). Authored as data documents like stamps,
  not code; same document runs in any game.
- **Storylet layer**: optional pool of gated micro-scenes
  selected by state predicates + salience, for ambient/
  emergent quests between authored beats.
- **Memory hook**: events write to person memory (who/what/
  where, salience, decay); quest predicates can query memory
  ("NPC saw you steal") — Echoes pattern, shared with NPC
  root so dialogue and quests read the same truth.
- **Planning**: HTN only where it pays (NPC job/quest
  execution), not as the quest authoring model.
Accept: two different sample quests (fetch, witness) run from
data documents in replay, event log asserts stage transitions,
zero game-specific code in engine.

## Ranked slices (acceptance test each)

1. **Lighting + hair + face** — lighting v1 landed:
   cascades/static cache, clustered lights, day/night
   (`bench-lights`, `play --lights 256 --time 19.5`;
   docs/LIGHTING.md, R9 ms owed); face/hair v1 landed:
   elliptical-GGX hair + deep-opacity approx + LOD tiers,
   sparse morph face blending + visemes (`face-test`,
   `shot-face`, replay face expects weights→displacement;
   docs/FACE-HAIR.md). Accept: 256-light scene + hero
   closeup shots, R9 ms + visual verdict owed.
2. **PBR materials** — v1 landed: maps/slots/bank, GGX +
   procedural env, `shot-pbr` grid (R9 verdict owed). Next:
   BC7 bake. Accept: material grid shot judged on R9;
   bake ≥3× smaller than raw (BC7).
3. **Animation core** — v1 landed: blend trees, additive
   look/aim, root motion, foot/look IK, transition solver
   (`anim-test` weights/root/IK asserts, no foot-slide at
   4 speeds; docs/ANIMATION.md). Next: authored multi-clip
   bake + packed-clip section. Accept: R9 play verdict
   (strafe/look/planting, frame-mean at 20/50 NPCs).
4. **Streaming everything** — v1 landed: residency budgets,
   bake-on-demand cells, portal volumes + prefetch
   (`stream-test` headless, `play --stream`; docs/STREAMING.md).
   Next: async bake/upload, portal stencil, texture residency.
   Accept: 4×4 km traversal p99 + memory ceiling, portal
   crossing no hitch >1 frame (R9 numbers owed).
5. **Pawn + mounting** — v1 landed: possess any pawn, mount
   chair/bed/cart, NPC mounts same verb, replay
   possess/mount/dismount/drive/NPC-sit expects green
   (docs/PAWN.md). Next: pose clips/IK, vehicle dynamics.
6. **NPC root depth** — v1 landed: memory/relationships/
   dialogue/types on root brain, 500 census in `npc-test`
   (docs/SYSTEMS.md). Next: dialogue trees, per-game types.
7. **Quest root** — v1 landed: event bus + quest documents
   + storylets + memory (`quest-test` replay asserts fetch/
   witness transitions, docs/QUEST.md). Next: dialogue, save.
8. **Cinematics volumes** — v1 landed: areas + look-at
   triggers, pad/sign demo in play, player never locked.
   Next: actor staging verbs.
9. **Profiling** — v1 landed: CPU zones + pass ring,
   `profile` verb, P HUD. Next: GPU pass timestamps.
   Accept: passes sum to frame ±10% R9.
10. **Audio** — v1 landed: mixer/3D/occlusion approx/WAV,
    ALSA dlopen or null sink (`audio-test`, 64-voice ms).
    Next: streaming/TTS, audible R9 verdict.
11. **Particles/VFX/post** — v1 landed: CPU pool +
    billboards, post reference bloom/SMAA-lite/TRAA-lite.
    Next: GPU particles/post. Accept: 100k bench, ghosting
    shot pair (TRAA first, SMAA only if TRAA fails).
12. **UI/text + save** — 3D-native UI v1 landed (screen+world
    same tree, SDF stroke text, raycast pointer; `ui-test`).
    Save v1 landed: versioned document, hash round-trip
    (`save-test`), F5/F9. Next: MSDF typeface, menus/gamepad.
13. **Physics depth** — v1 landed: dynamic crate stack,
    distance joints, verlet cloth (`phys-test`). Next:
    vehicle dynamics. Accept: stack bench, replay.
14. **Platform** — v1 landed: gamepad stub, dynres
    controller, Wayland probe/design (`platform-test`).
    Next: native Wayland, pad read, Windows.
15. **Nanite-lite geometry** — v1 CPU prototype landed
    (`src/cluster.blood`, `bench-cluster`, docs/NANITE.md):
    128-tri BFS clusters, sphere+cone bounds, vertex-clustering
    LOD chain, monotonic error, screen-error select + frustum/
    cone cull. Next: quadric group-simplify-split DAG at bake,
    GPU compute cull + indirect draws. Accept: R9 dense-scene
    bench (docs/NANITE.md) — frame ms tracks pixels not source
    tris, beats draw-all-L0 at 500+ instances, no visible
    popping at 1 px. Kill criteria in docs/NANITE.md.

Removed: networking/multiplayer (no game planned).

## Benchmark discipline (ThreeBlood census, Jan 1 2027)

ThreeBlood claims ~3× Godot 4.7.1's best arm (1309 vs 441 FPS,
RTX 2080, 1280×720 stress scene; docs/CANNIBALISE.md) — with
static-shadow caching Godot doesn't do and different lighting.
**AAA target: 2–3× Godot on matched scenes, measured not
claimed.** Rules, adopted from their discipline:

- **Matched bench scenes**: crowd / interior / overdraw /
  terrain, same assets, camera path, resolution, MSAA in both
  engines; frame ms mean + p95, CPU/GPU split, tris + draws
  submitted. Compare against the godot-plus baseline when the
  user's R9 numbers land; VM/lavapipe numbers never substitute.
- **Alternating A/B pairs**, quiet machine, warm-up + sample
  windows named, discarded runs and caveats printed beside the
  numbers (lighting/shadow differences named, not buried).
- **Digest-verified streams**: optimisation must prove it draws
  the identical thing — hash command words + upload payloads
  before/after (ThreeBlood practice), or byte-identical shot.
- **Adopted techniques** (census organs, in slice order):
  retained draw/command stream with generation invalidation,
  static shadow cache with caster signatures, clustered
  lighting + CSM + LTC area lights, per-instance culling +
  impostors, ACL-style crowd clip compression policy, KTX2/
  Draco/meshopt as bake-time decoders, TRAA/SMAA, morph sparse
  updates. Skip: scene graph, TSL, browser host, patched std.
Buildings/interiors: per-game content on streaming+portal+
volume systems, not engine slices.
