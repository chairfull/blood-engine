# Face blending + hair

Sparse morph runtime, expression/viseme layers, blink/breath
idle, elliptical-GGX hair with deep-opacity approximation and
card LOD tiers. Code: `src/face.blood`, hair in
`src/looks.blood` + `hair_shade` in `src/gpu.blood`.

```
atrium crowd-test [asset] [n]  MPFB crowd stress, no render
atrium face-test [asset|-]     headless proof, no render
atrium shot-face [path] [asset] [atlas|-] [expr] [t] [hair-lod] [sw|gpu] [w] [h]
                               expr: neutral|happy|angry|surprised|blink|talk|cycle
replay: face happy|talk|cycle|...   expect face-happy|face-aa|face-disp|...
play: NPCs cycle expressions, greet = smile + talk visemes
```

No render was run for this slice on the VM; `shot-face` is
implemented for the R9. Numbers owed: hero closeup frame ms
and the visual verdict per expression/hair tier.

## Morph storage and apply

Bake already stored morphs as CSR (row per target, entries =
touched verts only, docs/BAKE.md). Bake **v4** adds a
morph-names section (glTF mesh `extras.targetNames`); v2/v3
assets still load, with empty names. Names are the mapping
contract: without them a shape's meaning is unknowable, so
unnamed morphs are never driven by index guesswork.

- **CPU** (`morph_apply`, `face_prep_morphed`): morph-major
  sparse apply into bind-space pos/nrm before skinning (glTF
  order). Zero weight = one compare; untouched verts are
  never visited; touched normals renormalise once. The
  software backend applies into a `SkinPrep` copy, so neutral
  faces pay nothing. Exact vs a dense vert-major reference
  (unit test, dyadic values so order cannot round).
- **GPU** (`morphed` in the vertex shader): bake CSR is
  transposed once at mesh build to vertex-major ranges
  `u32[verts+1]` + entries (32 B: dpos xyz + row, dnrm xyz)
  in read-only storage buffers (vertex stage; downlevel
  allows 4, we use 2). Per-instance weights ride in a uniform
  (params vec4 + 32 vec4 = 528 B, 768 B dynamic-offset
  stride, ≤128 morph rows on GPU; CPU is uncapped) selected
  by dynamic offset beside globals/joints — group 0 is now
  11 bindings. Slot 0 is disabled (set/ground/hair/sky pay
  one branch). Uploads are **change-only**: identical weight
  bytes write nothing, a moving face writes 768 B.
  `params.z` carries the character's vertex base in the
  combined mesh buffer, so ranges stay character-sized and
  streaming set rebuilds never invalidate the morph buffers
  (the next frame's bytes differ and re-upload).
- **ThreeBlood organ**: morph sparse updates
  (`src/render/morph.blood`, docs/CANNIBALISE.md) — one buffer
  for all targets, weights in an existing per-instance
  buffer, unmorphed meshes pay nothing, a weight change
  writes a few numbers. Their storage is dense; the update
  discipline is what we took, onto our CSR. No code copied.

Uniform contract is regression-asserted (weights size/stride,
entry size, group-0 binding count, transpose completeness) —
the 272 B Globals drift must not repeat here.

## Channels and layers

Semantic channels are asset-agnostic: expressions
`neutral happy angry surprised blink` + 15 visemes
`SIL AA EE IH OH OO MM FV TH DD KK CH SS NN RR`. A `FaceRig`
maps channels to morph rows by normalised name (ARKit/Oculus
aliases first: `mouthSmile*`→happy, `browDown*`→angry,
`eyeBlink*`→blink, `viseme_aa`/`jawOpen`→AA, `viseme_PP`→MM,
`viseme_FF`→FV, …; short codes must match exactly or carry
the `viseme` prefix). One shape per primitive = several rows
with one name; all take the channel weight. Priority when a
name matches several: blink, expressions, then visemes.

Layers compose in `face_compose`:

1. **Expression** base (crossfaded; `FaceState` for a hero
   face, pure cycle function for crowds).
2. **Viseme** mouth shapes add on top and suppress the happy
   mouth share by up to half — speech wins the mouth, cheeks
   keep smiling.
3. **Blink** is `max(expression blink, idle blink)`.
4. **Breath** (4.2 s cycle) is returned for chest/head
   micro-motion and adds a whisper of AA at full inhale when
   not speaking.

Idle is deterministic in (t, seed): blink close 70 ms / hold
40 ms / open 120 ms, period 2.8–4.6 s per seed, so replay
and NPCs agree without state. Viseme tracks are timed events
sampled with coarticulation windows (40 ms attack, 70 ms
release, sum capped at 1) — the surface TTS timing will
drive; the demo phrase loop (AA EE MM OO FV SS AA OH) stands
in until then.

Play wiring: NPCs cycle neutral→happy→surprised→angry
(2.5 s each, seed-offset, 0.8 gain), greet overrides with a
smile envelope plus talk visemes, talk state runs visemes,
rest is neutral; blink/breath always. The player body gets
blink/breath only. Per-instance weights flow through
`CrowdInstance.face`; the single-character seam carries
`CharacterDraw.face`.

Replay expects read the same pose play draws:
`face happy` → `expect face-happy > 0.8`,
`expect face-disp > 0.005` (weights→max vertex displacement
in metres on the synthetic demo rig), `face talk` →
`expect face-aa > 0.3` (viseme timing from the verb tick).

## Eye / lash / brow / hair materials

`mat_kind` (src/looks.blood) classifies materials by name:
eye (procedural iris + cornea roughness 0.07 + catchlights),
lash/brow (dark albedo, roughness 0.50, GPU mode 10), hair
mesh (dark albedo, sheen roughness 0.38, GPU mode 11).
glTF import tags materials from their node name
(eyes/hair/eyebrows/eyelashes) when unshared, and legacy
MPFB names (`body.low-poly`, `body.bob01`/`short01`)
classify directly — shipped MPFB bakes previously matched
nothing and rendered white eyes/hair at roughness 0.7.
White authored factors (texture not the uploaded map) get
a dark fallback albedo; authored dark factors are kept.
Brow morph aliases cover ARKit `browInnerUp`/`browOuterUp*`
(surprised) and `eyeSquint`/`cheekSquint` (angry). Shipped
MPFB assets still have no brow/lash geometry and no morph
targets; the bake tool now adds/renames them, rebake owed.

## Hair

Cards + scalp shell as before (strand grooves retained:
angular stripes, dark groove lines, hem-teeth discard,
derivative-faded contrast). Shading upgraded, CPU and WGSL
mirrors:

- **Elliptical GGX primary** (Huang et al. direction):
  roughness tight along the strand tangent (αt 0.16), broad
  across it (αb 0.42), Schlick F0 0.04. The highlight
  stretches across the strand flow instead of blobbing.
- **Shifted Kajiya-Kay secondary**: tangent shifted toward
  the normal, warm tint, narrow — the Marschner TRT-ish lobe
  KK alone used to fake with one broad wash.
- **Deep-opacity approximation**: true deep opacity maps
  (Yuksel & Keyser) store per-light opacity layers from the
  light's view. Ours is analytic: layer count from root
  proximity + groove depth, Beer-Lambert transmittance,
  folded with the cascade shadow factor, plus forward
  scatter through the tips when the sun is behind the hair.
  It omits per-light directionality through the volume and
  self-shadow structure inside the card stack; a real DOM
  pass is the upgrade if the R9 shot shows it matters.
- **LOD tiers** by eye distance (`hair_lod_for_distance`):
  0 near <6 m (460 cards × 11 segs), 1 mid <15 m (230 × 7,
  wider cards), 2 far <35 m (96 × 4), 3 impostor ≥35 m
  (groove-shaded shell only, fuller hem, no cards). Approx
  tris ≈ 11k / 3.8k / 1.2k / 0.33k, unit-tested against
  the actual builds. Studio/shot-face pick the tier by eye
  distance or explicit `hair-lod` arg.

Not yet: per-instance hair cards in play (cards are
placed-space, single character), guide/wisp strand skinning,
true deep opacity maps, hair shadow casting. Far-field
impostor is the shell tier above, not a baked atlas.

## Proof

`face-test` (synthetic, no asset, no render): rig mapping,
per-expression displacement, talk AA timing, hair LOD
counts, GPU uniform sizes. With an asset argument it also
prints that asset's morph count/names/mapped channels and
per-channel displacement — the first thing to run on a real
character asset. Unit tests: sparse-exact-vs-dense, layer
blend + greet envelope, viseme timing, blink/breath bounds,
hair LOD shrink + elliptical anisotropy + deep-opacity
ordering, GPU transpose completeness, uniform asserts.
