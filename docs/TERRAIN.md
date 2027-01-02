# Terrain — stamp stack

Authored intent as data, procedural detail as masked layers,
deterministic bake. One document, two runtimes: Cannibal consumes
tiles directly; zlf bakes the same document into Terrain3D regions.
Authoring is shared forever; neither game re-sculpts.

## Document format (`.stamps`, text, agent-editable)

```
seed 42
size 1000          # world square edge, metres, origin at centre
water 1.5          # water level, metres
detail 11 55       # procedural detail amplitude, feature scale
# stamp kind height falloff detail biome count x z ...
#   kind: 0 mountain, 1 valley, 3 biome-only
#   biome: 0 grass 1 rock 2 sand 3 snow 4 forest
stamp 0 88 170 1.0 1 6 -500 -500 60 -500 ...
pad 9 55 0 0 4 -150 90 30 70 ...   # flatten pad (town site)
road 9 0.07 6 -500 330 -300 250 ... # width, max grade, spline pts
```

Stamps are non-destructive and reorderable: polygon region +
target height/profile + falloff (signed-distance influence) +
detail mask + biome. Fine control lives here; nobody sculpts
noise by hand.

## Bake pipeline (`terrain_bake`, deterministic)

1. Base rolling land (seeded fbm).
2. Region stamps in stack order: mountains raise toward a ridged
   profile, valleys carve, biome/detail masks accumulate.
3. Procedural detail: ridged crevice noise + grain fbm, scaled
   by the accumulated detail mask — craggy mountains, calm pads.
4. Flatten pads over the detail.
5. Roads: node heights sampled from the field, grade-limited
   along the spline, carved with a shoulder; road mask recorded.
6. Splat rules (sand at waterline, rock on steep, snow high)
   and nav mask (slope + water + road) from the same bake, so
   render/collision/nav can never disagree.

Output tile: heightfield (collision), dominant biome per sample
(splat), road mask, walkable mask. Demo: 512×512 over 1 km
(~2 m/sample), bake ~250–300 ms on the VM. Tiles are independent:
rebuild only tiles an edit touches (not yet implemented — the
demo bakes one tile; stamp influence radius gives the dirty set).

## Consumers

- **Cannibal**: tile → clipmap LOD mesh (spike: stride-4 grid,
  ~37k tris at 1080p software), splat shader, scatter from biome
  masks, bbox3d heightfield collision, grid nav from walkable
  mask (bloodengine A* organ).
- **zlf**: same document → height/splat arrays → Terrain3D
  regions + its existing stamp tooling reads/writes `.stamps`.
- **Villainitis**: whichever runtime, same authoring.

Nav: grid mask now (terrain is a heightfield; walkable is a
mask). Recast later, when buildings + terrain must navmesh
together — port file-by-file like bbox3d ported Box3D.

## Cannibalise check: osfv/basalt

MIT (Tersa Labs), 12,763 LOC Blood, CPU terrain engine: seeded
noise, runoff/erosion (`engine/terrain/drainage.blood`,
`generate.blood`), rivers, chunk LOD with shared edge vertices.
Take later: erosion/drainage organs for the detail layer and
chunk-edge LOD discipline. Skip: its renderer/flight/camera —
bgpu + our seam own that. Nothing copied in this spike; our
noise is own code (value-noise fbm + ridged).

## Next slices

1. Clipmap LOD rings + splat texture blending (GPU path).
2. Erosion proper (Basalt drainage) inside detail mask;
   river splines carving like roads.
3. Scatter system: instanced trees/rocks/grass from masks,
   density by biome, exclusion by road/pad.
4. Multi-tile world + dirty-tile rebake; stamp editor verbs
   (`stamp add/move`, preview shot per edit).
5. zlf exporter: `.stamps` → Terrain3D region data.

## Far distance

Terrain LOD is an image pyramid: clipmap rings are mip levels of the
heightfield, sampled at screen-error rate. Far field is one low-res
heightfield ring to the horizon (silhouette preserved, detail carried
by normal/splat shading + aerial perspective), not baked fake chunks.
Fancy mountains keep ridged silhouettes via detail-normal shading and
impostor cards for hero peaks. Altitude (blimp) just shifts ring radii;
draw cost stays constant.

Splat blending (Jan 2): `splat_weights` in `src/terrain.blood` —
grass/dirt/rock/sand/snow/forest-floor weights from height, slope,
authored biome, seeded moisture (`terrain_moisture`) and road
shoulder wear; every rule a smoothstep band, weights normalised.
Road/water stay separate masks. `terrain_splat_bake` is the flat
`n*n*6` side bake (TerrainTile shape unchanged), 
`terrain_splat_sample` bilinear. CPU vertex colour already blends
via `splat_color` (moisture approximated from height there).
GPU consumption TODO (gpu.blood untouched): upload bake as two
RGBA textures (grass/dirt/rock/sand, snow/forest/road/water) or a
6-layer array, bilinear-sample in terrain fragment shader, blend
per-layer albedo/roughness, road colour over by road mask, water
mask to shore foam. Verify in game.
