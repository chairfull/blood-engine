# 3D-native UI

One widget tree renders as a 2D screen overlay **and** as
world-space panels — diegetic signs, NPC nameplates/barks,
interaction prompts — with the same widgets, layout and pointer
logic. No viewport-quad tricks: a surface is an origin +
right/down basis + scale; the screen overlay is the degenerate
case (screen axes, pixel-space ortho). `src/ui.blood` is pure
CPU (layout, hit-test, raycast, projection); `src/gpu.blood`
draws the quad stream. Headless proof: `ui-test` verb.

## Model

- **Widgets**: panel (column + background), row, column, label,
  button, progress (track+fill; also the HUD graph bars).
  Fields: explicit/auto size, pad, gap, cross `align`,
  main-axis `justify` (start/center/end/space-between),
  `grow` share of extra main-axis space, corner radius,
  border, fg/bg/border colours, stroke `weight`.
- **Layout** is a pure function of the tree in local units
  (pixels by convention). Root placement: 9-point screen
  anchors with margin, or world anchoring (below).
- **Surfaces** (`UiSurface`): `ui_surface_screen`,
  `ui_surface_world` (fixed yaw panel), `ui_surface_billboard`
  (camera-facing, anchor fraction e.g. bottom-centre over a
  head). Scale is metres-per-local-unit: fixed for world-scale
  panels (sign), or `ui_screen_constant_scale(dist, fov, h)`
  for nameplates (1 unit = 1 px at that distance; callers clamp
  distance so plates neither balloon nor vanish).
- **Depth**: per surface, `UI_DEPTH_TESTED` (occluded by world
  geometry — sign, nameplates) or `UI_DEPTH_TOP` (HUD, prompt).
  Two pipelines, one shader; batches draw tested → top →
  screen. UI never writes depth.
- **Pointer**: world = ray vs surface plane → local point →
  topmost hit rect (`ui_raycast`, `ui_raycast_all` nearest).
  Screen = mouse point vs hit rects. `UiPointer` turns
  hit+down into hot/active/click (press+release same widget).
  In play: centre-ray hover tints the prompt button, E talks,
  mouse clicks screen widgets when unlocked (Esc); a click
  that misses UI re-grabs the mouse as before.
- **Projection**: `ui_project` world→screen px + depth +
  visibility, for games that want screen-space markers over
  world anchors without a panel.

## Text

Stroke font, full printable ASCII (`src/ui_font.blood`,
hand-authored 4×6 grid, monospace advance 5, x-height 4,
descenders). Each glyph stroke is one quad; the fragment
shader evaluates the exact distance to the segment — SDF text
with round caps, resolution-independent at any world scale or
distance, no atlas bake. Panels/buttons are rounded-rect SDF
quads (border ring in-shader) in the same stream. A baked
MSDF atlas can replace the segment source later behind the
same label widget if a real typeface is wanted; layout,
surfaces and pointer do not change.

SDF atlas (augment, `ui_font.blood`): same stroke table
CPU-rasterised to a signed-distance atlas -- 16x6 tiles of
24x40, tile covers glyph x -1..5 / y -3..7, byte 128 = edge,
spread 1 unit, stroke half-width 0.35. `sdf_atlas_build`,
`sdf_atlas_uv`, `sdf_atlas_sample` (bilinear, glyph units),
`sdf_atlas_coverage` (AA width in glyph units). One quad +
one fetch per glyph where a surface wants it; ink area
scale-stable 12-192 px (unit test). GPU upload/shader wiring
owed; segment path remains the live renderer.

## GPU contract

- Vertex 76 B: pos3, a2, b2, col4, border4, misc4
  (kind/radius/border/half-width). Rect: a=pos-in-rect,
  b=size. Segment: a=pos rel. start, b=segment vector.
- Uniform 80 B: view-proj mat4 + params vec4, three
  dynamic-offset slots at 256 B stride (world-tested,
  world-top, screen). Sizes are constants in `ui.blood`,
  regression-asserted in `gpu.blood` tests (272 B lesson).
- One dynamic vertex stream, cap 8192 quads/frame
  (~3.7 MB), rewritten per frame, alpha-blended, MSAA-matched.
  Overflow truncates (nameplates already cap at nearest 14).
- UI colours are display-referred (not tonemapped), matching
  the old bitmap HUD.

## Play demo

- HUD migrated from the `fs_hud` bitmap shader to a UI tree:
  frame ms / fps labels + 64-bar rolling graph, top-left.
  Crosshair and an OUTFIT button (bottom-right) are screen
  widgets.
- Town sign at the pad's south edge: fixed world panel,
  depth-tested, day-progress bar.
- NPC nameplates: billboards over heads (nearest 14 within
  45 m), screen-constant size, bark line appears for 5 s when
  that NPC speaks.
- Interaction prompt within 3.5 m of an NPC: billboard
  "E Talk" button + name, always-on-top, centre-ray hover;
  E makes the group greet and bark.

## Not yet

Real typeface/MSDF atlas, text wrapping/ellipsis, scroll,
focus/gamepad navigation, localisation, retained-mode diffing
(trees rebuild per frame; measured cheap at demo scale —
revisit if menus grow), UI in offscreen shot verbs.

- Upload: local-space compact indexed quads, slot-cached by
  content hash; only changed text/graph slots re-upload.
  Surface transforms upload per frame (~64 B each). Fade and
  graph heights are quantised so hashes hit.

## Dialogue, minimap, settings, dawn (pure logic)

In `src/ui.blood`, headless-tested via `ui-test`
(`ui_panels_self_test` folded in). Play wiring owed (below);
no GPU/play changes in this slice.

- **Dialogue** (`UiDialogue`): speaker, typewriter line
  (`ui_dialogue_tick`/`visible`), choices as buttons
  (keyboard up/down skips disabled, digits, Enter, Esc;
  mouse hover/click by hit id), capped history + history
  tree. **Talk-spam safe**: open while open or re-talk to
  the same speaker within 0.35 s of closing is suppressed
  and counted — no restart, stacking, or history dupes.
  Advance completes the line before any choice fires.
- **Dawn state** (`UiDawnState`): after `hh_sleep_reckon`,
  door locked/open/admitted and table food are explicit UI
  fields + a minimal panel (day, door, table, work, hungry),
  not buried in a summary line.
- **Minimap** (`UiMinimap`): world→map projection (north-up
  or rotate-to-facing), 4 zoom levels (400/200/100/50 m
  half-extent), compass label + north rim marker, explored
  fog mask (`ui_map_reveal`), markers player/NPC/quest/
  door/table — NPC/door/table hide unexplored, quest clamps
  to the rim. `ui_minimap_emit` draws fog cells, dots, "N"
  into the existing quad stream.
- **Settings** (`UiSettingsMenu`): graphics/audio/controls
  options (choice/slider/toggle), pending vs applied with
  Apply/Cancel/reset, dirty flag, keyboard (arrows/Tab/
  Enter/Esc) + mouse rows, text persistence
  (`cannibal-settings 1`, milli values, clamp on parse,
  unknown keys ignored, bad magic refused to defaults).

Wiring owed in play/gpu (not in this slice): map real keys/
mouse to `UI_KEY_*`/hit ids, feed NPC lines + choices,
centre minimap on player + reveal per step + quest/door/
table marker sources, show dawn panel after sleep, apply
settings to renderer/audio/input and load/save the file,
render these trees in the overlay batch.
