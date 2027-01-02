# Editor — agent tooling, no GUI

The world document (`.stamps`, docs/TERRAIN.md) is the editor
surface. Agents edit it with verbs or any text editor;
`play --watch` rebakes it live. Screenshot-diff is the QA
gate; inspect dumps the scene as JSON for `jq`.

## Edit verbs (in place, atomic; `--out path` to copy)

```sh
./bin/cannibal edit list terrain/demo.stamps
./bin/cannibal edit add-stamp doc.stamps mountain 70 120 1 rock \
    -300,-300 -100,-300 -100,-100 -300,-100
./bin/cannibal edit add-stamp doc.stamps pad 9 55 0 grass \
    -150,90 30,70 55,205 -120,235
./bin/cannibal edit add-road doc.stamps 9 0.07 \
    -500,330 -60,155 470,300
./bin/cannibal edit move-stamp doc.stamps 0 40 -20
./bin/cannibal edit move-road  doc.stamps 0 0 15
./bin/cannibal edit delete-stamp doc.stamps 5
./bin/cannibal edit delete-road  doc.stamps 0
./bin/cannibal edit paint doc.stamps forest 100 100 80 [falloff]
./bin/cannibal edit set-biome  doc.stamps 2 snow
./bin/cannibal edit set-height doc.stamps 0 95
./bin/cannibal edit validate   doc.stamps
```

Kinds: `mountain|valley|pad|biome` (0-3). Biomes:
`grass|rock|sand|snow|forest` (0-4). Points are `x,z` pairs,
metres, origin centre. `paint` adds a biome-only disc stamp
(kind 3, 12-gon): splat changes, height does not. Every edit
validates the result and refuses (nonzero, file untouched)
on bad kind/biome/index/points; writes are canonical form
(comments dropped) via atomic rename. Confirmation line
prints counts + content hash before/after.

## Hot reload in play

```sh
./bin/cannibal play --watch terrain/demo.stamps
# in another shell: ./bin/cannibal edit paint ... (or $EDITOR)
```

Polls the document every 30 frames by content hash (FNV-1a;
identical rewrites do not rebake). On change: parse +
validate (invalid = refused line, old world kept), rebake
the 256 tile, rebuild terrain+plaza+fixture set triangles
(`gpu_play_rebuild_set`, shadow cache invalidated by static
signature), rebuild physics heightfield + crate stack, nav
grid (NPC records/goals kept, paths replan on the new grid),
grass field, re-ground player/pawns/NPCs. Reload line prints
bake+rebuild ms and stamp/road counts; exit line adds
`watch-reloads=N watch-refused=M`. World `size` must not
change mid-session (spawn/pad anchors); `--watch` with
`--stream`/`--world` is refused at startup (streamed cells
are a later slice).

## Screenshot-diff QA

```sh
./bin/cannibal shot-diff before.png after.png \
    [--threshold 8] [--max-changed-frac 0] [--out diff.png]
```

Decodes both PNGs, compares RGB per pixel. Prints one line:
dimensions, changed/total, changed-frac, mean-abs delta,
max-delta, PASS/FAIL. Exit nonzero when changed-frac
exceeds the budget (default 0: any change over threshold
fails — the regression gate) or dimensions differ.
`--out` writes the visual diff: red = changed, dim grey =
unchanged structure.

## Scene inspect JSON

```sh
./bin/cannibal inspect terrain/demo.stamps [tile_n] | jq .
```

One JSON object, nothing else on stdout: document fields,
validity, stamps/roads with kind/biome names, centroids and
points, baked tile stats (height min/max/mean, walkable,
road cells, per-biome cell counts).

## Proof

`./bin/cannibal editor-test [doc]` — headless: edit ops on
the loaded doc in memory (add/move/paint/delete + serialize
round-trip), bake before/after (mountain raises, paint
re-splats), shot-diff identical vs changed, inspect JSON
shape, watch-hash change detection. Nonzero on failure.
Unit tests live in `src/editor.blood`.
