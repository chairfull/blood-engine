# Play — window, input, fixed-step loop

```sh
./bin/cannibal play                      # 1920x1080, 20 NPCs, terrain/demo.stamps
./bin/cannibal play --demo               # Lantern Row night demo (docs/DEMO.md)
./bin/cannibal play --npcs 0             # old empty scene, no asset load
./bin/cannibal play --npcs 50 --npc-asset asset.atrium-asset
./bin/cannibal play terrain/demo.stamps 1280 720
./bin/cannibal play --uncapped           # Immediate/Mailbox present, no pacing
./bin/cannibal replay                    # headless proof, no display
```

WASD walk (6 m/s), Shift run (18 m/s), Space jump, E uses the
nearest pawn (prompt billboard: Sit/Lie/Drive a chair/bed/cart
at the town pad, Stand/Wake/Get out while mounted, Talk to an
NPC otherwise), F possesses the nearest pawn (NPC, cart, even a
chair) and F again returns to your body — camera/WASD follow
the possessed pawn, HUD shows `PAWN <name>` (docs/PAWN.md). Mouse click shoots
(hitscan, crosshair), R reloads; civilians flee, guards
aggro and return fire; death respawns at spawn
(docs/COMBAT.md).
Animation (docs/ANIMATION.md): body faces aim yaw, so A/D
strafe and S backpedals through the 2D blend tree; NPCs
look at you inside 14 m, feet plant on terrain (IK), far
NPCs reuse quantised pose-cache buckets. Exit line adds
`anim-evals/cache/buckets/transitions`. Systems v1:
P profile HUD, F5 save / F9 load (`save.cannibal`), crate
stack + cloth banner + particle emitter at the pad, audio
mixer (ALSA or null sink, label on startup), gamepad probe,
`--dynres` dynamic resolution (default off). Exit prints
the profile report. See docs/SYSTEMS.md.
NPCs occasionally sit on the spawn chair through the same
mount verb. V toggles
first/third person (third default, body visible, walk phase by
distance), mouse orbit/look (pointer
grabbed, click re-grabs), Esc/Q/window-close quit.
Alt-tab / focus loss ALWAYS unlocks the cursor and drops
held keys (hard rule, X11 + Wayland); refocus never
re-grabs -- click or Esc only. I/Tab opens the inventory
panel (cursor free, Esc/I closes + re-locks); hover NPC
gets a gold outline, last talked/possessed cyan
(docs/OUTLINE.md). On exit:
frames, sim ticks, position, distance, frame-mean/p50/p95/p99/
worst ms, present mode, adapter name. HUD top-left (3D-native UI tree, docs/UI.md): frame ms
large, fps, rolling 64-frame graph; crosshair centre
(hitmarker on hit, no damage numbers), health bar + ammo
bottom-left, OUTFIT
button bottom-right (clickable when mouse unlocked via Esc;
clicking elsewhere re-grabs). World UI: town sign at the pad,
NPC nameplate/bark billboards, E prompt (Sit/Drive/Talk/...).
Pawn props (chairs/bed/cart) draw as dynamic triangles; the
cart drives with WASD while mounted or possessed (Space
handbrake, S brakes before reverse, slope gravity, spoked
wheels spin/steer, driver+passenger bench, 9 m follow boom,
HUD speed — docs/PAWN.md). Capped mode
prefers Fifo + 16 ms pacing; --uncapped negotiates Immediate,
else Mailbox, else FifoRelaxed, and the startup/exit lines print
the mode actually negotiated. Simulation is the existing fixed 60 Hz accumulator;
rendering presents every frame through a bgpu surface
(Vulkan/GL, MSAA 4x when the surface format offers it, Fifo
present preferred). Scene: stamp terrain (256 tile, stride 1,
~130k baked-colour tris) + plaza set x4 on the pad. Player is
a kinematic capsule (r 0.35 m): gravity, jump, slope limit
~42deg, step-up 0.45 m, town-box push-out; third-person boom 5 m: exact
segment-vs-box/terrain sphere cast (r 0.28, no length
floor -- eye never inside a wall), snap-in, spring
ease-out, body hides when boom collapses < 0.75 m.
Physics: bbox3d world (terrain heightfield + town boxes)
stepped 60 Hz, see docs/PHYSICS.md.

## NPCs in play (`src/npc.blood`)

`--npcs N` (default 20, `--npcs 0` = old behaviour) spawns
CesiumMan characters (`--npc-asset`, `.glb` or baked
`.atrium-asset` via `load_any`; default `assets/CesiumMan.glb`)
walking nav paths over the play tile's walkable mask
(docs/NAV.md). Groups, not solo wanderers: pairs by default,
every third group a trio. The leader owns the goal; companions
path to a formation offset of it (0.95 m right/behind, mirrored
for the third), walk slightly faster to keep up, and follow the
leader if they arrive early and it is still far off. On leader
arrival the group picks a new goal. Steering is
`nav_agent_next_velocity` + `nav_avoidance_velocity` neighbour
repulsion; y grounds to `tile_sample`, yaw faces travel
(model forward +Z), animation phase is per-NPC and advances
with speed. Exit line adds `npcs=`/`npc-arrivals=`; frame
stats format otherwise unchanged.

Spawn/goal choice is reachability-checked, never assumed: the
demo mask's town pad does not connect to the road component at
256²/512² (NAV.md), so candidates are random walkable cells
biased toward the player spawn and a goal is accepted only
when `nav_find_path` returns cost >= 0 (45-220 m from the
leader, at most 8 A* checks per pick, widening anchor radius).
NPCs therefore live on the road/valley component near spawn,
not on the pad — the bake threshold is the knob if that must
change, not the pathfinder. One seeded LCG (seed 12345) drives
spawn/goals/speed/phase: same tile + seed, same walk.

GPU: NPCs draw through the crowd dynamic-offset windows
(one globals slot + one 160-joint window per NPC, joints
evaluated per frame from phase, real albedo/eye textures).
Software replay shots do not draw NPCs (sim + expects only).

Lighting in play, plainly: PBR GGX + procedural-sky env on
characters/props (docs/PBR.md), terrain/set by baked-colour
modulation, 3 shadow cascades (static cache + stagger,
exit line prints `shadow-redraws`/`shadow-skips`) to
140 m, clustered lights to 256 m with `--lights N`,
day/night with `--time H [--cycle]` (docs/LIGHTING.md).
Camera far plane is 2500 m, so terrain/sky read to
kilometre range but shadows end at 140 m and clustered
lights at 256 m -- past that, day factor + sky only.
Volumetric fog/light shafts + bloom are in play:
`--volumetric off|low|med` (default low, docs/VOLUMETRIC.md).
Volumetric clouds are in play: `--clouds off|low|med`
(default low = quarter-res 16-step march, med = half-res
32-step), composited premultiplied after sky, terrain
overdraws. Exit line reports `gpu-cloud` mean CPU encode
ms plus upload/shadow/main/ui/wait breakdown; R9 frame
cost is the verdict owed. Smoke soft-depth not wired yet.

## How the window works (no bgpu_window)

Vendored bgpu has surface creation from raw handles
(`bgpu_core.WindowHandle`) but no window package. `src/window.blood`
is a thin X11 layer: libX11 is dlopen'd at run time (like bgpu
loads Vulkan), so headless verbs never load it and a missing
DISPLAY is a clean `play unavailable: ...` line, not a loader
failure. XWayland serves KDE/Wayland sessions. Native Wayland,
gamepad, and key rebinding are later slices behind the same
`WinInput` shape. `src/gpu.blood` (`gpu_play_*`) is the only
bgpu-naming present path; it reuses the shot shader/pipelines,
set triangles + NPC character draws, non-sRGB surface format
preferred (the shader already tonemaps).

## Headless proof: replay

`replay` drives the identical `play_step` from a script and
renders software shots from the player's eye — the proof that
runs with no display:

```
npcs 6 12345               # spawn NPC pairs/trios, seed
shot play-start.png
input W --ticks 240        # combos W+D, W+SHIFT; NONE
expect dist ~ 24           # x z yaw pitch dist height ticks
look 320 -20               # mouse pixels, one step
expect yaw ~ 0.8           # ops > < ~  (~ = +-0.75)
step 7200                  # NPCs step every tick too
expect npc-dist > 40       # npcs npc-dist npc-arrivals
expect npc-arrivals > 0    # npc-pair-gap npc-goal-left
expect npc-pair-gap < 12
goto-pawn cart             # chair|bed|cart (docs/PAWN.md)
npc-ride                   # NPC passenger seat
interact                   # E: drive; again: get out
input W+D --ticks 240      # drive+steer; riders follow
expect vehicle-dist > 5
expect passenger-gap < 0.1
input SPACE --ticks 180    # handbrake to a stop
expect vehicle-speed ~ 0
possess                    # F: nearest pawn / return home
save [path] / load [path]  # versioned save document
npc-sit                    # AI mount, same verb
shoot / reload             # combat click / R (docs/COMBAT.md)
aim-npc [idx]              # crosshair onto npc chest
expect ammo ~ 11           # shots hits kills npc-dead
expect npc-fleeing > 0     # npc-aggro guard-shots
expect player-health < 100 # player-deaths after respawn
expect npc-mounted ~ 1
demo                       # Lantern Row night demo swap-in
goto-place lamp-ring       # teleport to an area/place centre
goto-item moth-well        # teleport beside a quest item
look-at bell-sign          # face a look trigger / place
expect demo-won ~ 1        # quests-done collectibles hour
```

`./bin/cannibal replay` runs the built-in script (NPC spawn,
start/mid/end shots, walk/look/run, 7200 NPC ticks, expects
incl. leader arrival + pair gap; nonzero exit on failure).
Replay's tile is 512², so NPC spawn/goal cells differ from
play's 256² grid but are deterministic per seed;
`./bin/cannibal replay script.txt [doc]` runs a file.

`play [doc] [w] [h] [frames]` with frames > 0 is the
self-terminating window proof (Xvfb/CI): synthetic W + slow look
injected through the same `WinInput`, labelled
`mode=proof(synthetic-input)` on exit. It proves window +
surface + present + loop; it does not prove real key/mouse
events — that verdict is the interactive run.

## Numbers

Agent VM, Xvfb + lavapipe CPU adapter (path proof only, never
discrete-GPU data): window opened, surface presented 120 and
400 frames at 1280x720, MSAA 4, 139,288 tris, frame-mean
~186 ms (CPU rasteriser; sim accumulator correctly caught up
multiple 60 Hz ticks per presented frame). Replay: 4/4 expects
PASS, start/mid/end shots inspected. Generic build: 0 AVX ymm.
The R9 number that matters is the interactive `frame-mean`
line from `./bin/cannibal play` on the FX-6300 + R9 200
machine, plus whether WASD/mouse/Esc feel right. NPC slice:
no VM render/bench by user call — R9 verdict owed on
`./bin/cannibal play` (20 NPCs default), `--npcs 0` (old
scene), and `--npcs 50`; check pairs walking together on the
road/valley, facing, grounding, and the exit `frame-mean`
against the `--npcs 0` line.
