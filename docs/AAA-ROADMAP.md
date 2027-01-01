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
| Animation/face | Single clip, phase, pose cache, GPU skinning, sparse morphs stored | Blend tree, additive, IK, root motion, **face blending** (sparse morph apply, visemes, expression layers), ragdoll |
| Hair | 460 cards, strand grooves, KK sheen | Elliptical GGX, deep opacity shadows, guide/wisp tiers, far-field LOD/impostor |
| Lighting | 1 dir light, 2048 shadow, wrap+GGX skin, ACES | Cascades + static cache, clustered point/spot, area lights, GI probes, volumetrics, day/night |
| Materials | Base colour, procedural detail | **Full PBR** normal/rough/metal/AO, BC7, anisotropy, SSS, decals |
| Streaming | Whole 1 km tile resident | **Streaming everything**: clipmap, async residency, portals, HLOD, texture streaming, no loading bars |
| Pawn/mount | Player capsule only, NPCs separate path | Possess any pawn, mount vehicles/chairs/beds, controller swap player↔AI |
| NPC root | Brains v1 needs/schedule/perception | Memory, relationships, dialogue, jobs, types per game, 500-thinker census |
| Quest | None | Event-driven root quest system (below) |
| Cinematics | None | Look-at triggers, area volumes, staging, bark/dialogue presentation |
| Physics | bbox3d, kinematic capsule | Dynamics, joints, vehicles (as pawns), cloth, destruction |
| Particles/VFX | None | GPU particles, trails, decals, weather, post/TAA |
| Audio | None | Mixer, 3D spatial, occlusion, music, voice/TTS hook |
| UI/text | Bitmap-digit HUD, bark log | MSDF text, layout, menus, gamepad, localisation |
| Save | None | Versioned world/person/quest save |
| Tooling/profiling | Verbs, replay, frame HUD | Hot reload, inspector, GPU pass timestamps, CPU zones |
| Platform | Linux X11/XWayland Vulkan | Native Wayland, Windows, gamepad, dynamic res |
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

1. **Lighting + hair + face** — cascades/static cache,
   clustered lights; elliptical-GGX hair, deep opacity,
   far LOD; sparse morph face blending + visemes.
   Accept: 256-light scene + hero closeup shots, R9 ms;
   face blend replay expects (weights→landmarks).
2. **PBR materials** — maps + BC7 bake. Accept: material
   grid shot; bake ≥3× smaller than raw.
3. **Animation core** — blend tree, root motion, foot/look
   IK. Accept: no foot-slide 3 speeds, replay weights.
4. **Streaming everything** — residency budgets, async
   tiles/assets, portal volumes. Accept: 4×4 km traversal
   p99 + memory ceiling, portal crossing no hitch >1 frame.
5. **Pawn + mounting** — possess any pawn, mount
   chair/bed/vehicle. Accept: replay possess/mount/dismount
   expects; NPC mounts same verb.
6. **NPC root depth** — memory, relationships, dialogue,
   types. Accept: day-cycle replay, remember expects,
   500-thinker census ms.
7. **Quest root** — event bus + quest documents + storylets.
   Accept: proposal test above.
8. **Cinematics volumes** — areas, look-at triggers, staging.
   Accept: HL2-style scene replay, player never locked.
9. **Profiling** — GPU pass timestamps, CPU zones.
   Accept: passes sum to frame ±10% R9.
10. **Audio** — mixer/3D/occlusion. Accept: 64-voice CPU ms.
11. **Particles/VFX/post** — GPU particles, bloom, TAA.
    Accept: 100k bench, ghosting shot pair.
12. **UI/text + save** — MSDF, layout, gamepad; versioned
    save. Accept: dialogue shot scales; save hash round-trip.
13. **Physics depth** — dynamics/joints/cloth (vehicles via
    pawn). Accept: stack bench, replay.
14. **Platform** — Wayland/Windows/gamepad/dynamic res.
    Accept: verbs green per platform.

Removed: networking/multiplayer (no game planned).
Buildings/interiors: per-game content on streaming+portal+
volume systems, not engine slices.
