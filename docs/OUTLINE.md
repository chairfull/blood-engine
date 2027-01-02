# Outlines

Every game needs hover/select/NPC outlines; built once,
agnostic: games assign object ids + style kinds
(hover/select/npc/hostile/custom), engine does the rest.

## Technique comparison (R9, GCN 1.0, 1080p)

| technique | cost | thickness | per-object colour | occluded | verdict |
|---|---|---|---|---|---|
| Inverted hull | extra skinned draw per outlined mesh | varies w/ distance+normals, breaks hard edges | yes | no (depth test) / always (no depth) | cheap for 1 hero, wrong look |
| Depth/normal edge post | fullscreen | constant-ish | **no** — outlines everything | no | toon look, not selection |
| Godot separate surface | redraw outlined meshes to 2nd target + dilate | constant, resolution-bound aliasing | yes | flag | works, pays geometry twice |
| **Mask + jump-flood (chosen)** | fullscreen compute, log2(thickness)+1 steps | constant screen px | yes, from id+kind in mask | dashed flag in composite | cost independent of outlined count |

Mask texel: u32 = style kind (8 bits) | object id
(24 bits). Seed compute → JFA ping-pong (3×3 at step
16,8,4,2,1 for 16 px; 2 steps for 3 px) → composite
where nearest seed within thickness and pixel isn't
that object. Occluded styles (select/hostile) draw
dashed through walls; hover/NPC solid, depth-respecting.
Half-res mask option quarters pixels (thickness scales).

## Styles

hover gold 2px solid · select cyan 3px occluded-dashed ·
npc white 1.5px · hostile red 2.5px occluded-dashed.
Alpha fades slightly with distance from edge.

## Budget / verbs

Target ≤0.5 ms at 1080p R9 (bench decides, not claimed).
Kill: >0.5 ms → half-res mask default.

```sh
./bin/cannibal bench-outline 60 3
./bin/cannibal validate-gpu   # outline arm included
```

## Wiring (play)

Mask-only redraw of the outlined character draws into
an Rgba8Uint mask (sample count = scene MSAA; integer
targets don't resolve, seed reads sample 0). Hover =
prompt talk target, depth-tested (LessEqual vs scene
depth), gold 2px. Select = last talked-to / possessed
NPC, depth-always mask so the cyan 3px ring shows
through walls (solid ring; dashed-occluded not in the
play composite). JFA steps [2,1], composite after
froxel post before top UI; volumetric off = load pass
over the surface (ring can cross HUD corners). Zero
cost when nothing hovered/selected. Mount/item/quest
hover stays prompt-label only. Uniform slots use
dynamic offsets, one write per frame (rewriting one
uniform between passes in an encoder never worked --
queue writes land before submit; bench fixed too).
validate-gpu exercises the exact play objects.
