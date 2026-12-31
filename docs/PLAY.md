# Play — window, input, fixed-step loop

```sh
./bin/cannibal play                      # 1920x1080, terrain/demo.stamps
./bin/cannibal play terrain/demo.stamps 1280 720
./bin/cannibal play --uncapped           # Immediate/Mailbox present, no pacing
./bin/cannibal replay                    # headless proof, no display
```

WASD walk (6 m/s), Shift run (18 m/s), mouse look (pointer
grabbed, click re-grabs), Esc/Q/window-close quit. On exit:
frames, sim ticks, position, distance, frame-mean/p50/p95/p99/
worst ms, present mode, adapter name. HUD top-left: frame ms
large, fps, rolling 64-frame graph (16.6 ms guide). Capped mode
prefers Fifo + 16 ms pacing; --uncapped negotiates Immediate,
else Mailbox, else FifoRelaxed, and the startup/exit lines print
the mode actually negotiated. Simulation is the existing fixed 60 Hz accumulator;
rendering presents every frame through a bgpu surface
(Vulkan/GL, MSAA 4x when the surface format offers it, Fifo
present preferred). Scene: stamp terrain (256 tile, stride 1,
~130k baked-colour tris) + plaza set x4 on the pad; eye height
1.7 m over `tile_sample`. No character/collision yet — the
player is a camera that follows terrain height.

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
set triangles only, non-sRGB surface format preferred (the
shader already tonemaps).

## Headless proof: replay

`replay` drives the identical `play_step` from a script and
renders software shots from the player's eye — the proof that
runs with no display:

```
shot play-start.png
input W --ticks 240        # combos W+D, W+SHIFT; NONE
expect dist ~ 24           # x z yaw pitch dist height ticks
look 320 -20               # mouse pixels, one step
expect yaw ~ 0.8           # ops > < ~  (~ = +-0.75)
step 60
```

`./bin/cannibal replay` runs the built-in script
(start/mid/end shots + expects, nonzero exit on failure);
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
machine, plus whether WASD/mouse/Esc feel right.
