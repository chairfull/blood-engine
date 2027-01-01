# PBR materials — metallic-roughness, maps, env (slice 5)

glTF metallic-roughness PBR end to end: loader factors + maps,
bake-format material slots + texture bank, GGX direct lighting
and procedural-sky environment lighting in the GPU shader.
Acceptance demo: `shot-pbr` material grid (below), judged on
the R9 — no VM render exists for this slice, by instruction.

```
atrium shot-pbr [path] [w] [h] [gpu|sw]   # default 1920x1080 gpu
atrium bake in.glb atlas|- out.atrium-asset  # prints map/bank stats
```

## Model

Per material (SoA on `GltfModel`, `src/pbr.blood`):
base colour, metallic, roughness, normal scale, occlusion
strength, and four texture slots — base colour,
metallic-roughness, normal, occlusion — holding indices into
the model's texture bank (`textures: Vec<TexImage>`), -1 = no
map. glTF channel packing: MR map G=roughness B=metallic,
occlusion R, normal RGB tangent-space +Y; factors multiply
maps. Defaults are glTF's (metallic 1, roughness 1, scales 1,
white base) — pre-PBR code defaulted roughness to 0.85;
authored assets carry explicit factors either way. Factors
clamp to range at parse.

Loader (`src/gltf.blood`): every image a material slot
references is decoded once into the bank; shared images (the
common ORM packing, one image serving MR + AO slots) store
once. Unreferenced images are not decoded. Embedded images
only: external URIs and KHR_texture_basisu are bake-decoder
future work (docs/CANNIBALISE.md, ThreeBlood organs).
`tex_*` remains the primary base-colour view for the software
rasteriser and stats; an external atlas appends to the bank
and repoints the primary slot, never overwriting a shared
image.

## Bake format v3

23 sections (v2: 21). Materials grow 40 B → 72 B (rgb /
roughness / metallic / normal-scale / ao-strength f64 + four
slot i32). New sections: texture-bank headers (32 B each:
w/h/channels/format u32, offset/len u64; format 0 = RGBA8
raw, 1 = BC7 reserved) and bank pixels (RGBA8 concatenated).
The v2 single-texture section is written empty; the loader
rebuilds `tex_*` from the primary slot. **v2 files still
load** (factors/slots synthesise: metal 0, one-image bank),
so the shipped `assets/*.atrium-asset` stay valid; unknown
bank pixel formats reject the file rather than misread it.
Details: docs/BAKE.md.

Bake size is the honest cost: bank pixels are raw RGBA8
until BC7 lands, so a fully-mapped character bakes large.
`bake` prints materials, per-slot map counts, bank images
and bank bytes beside src → baked bytes, so the cost is
never silent. Measured numbers below.

## GPU shading

Vertex grows 80 B → 96 B (`GPU_VERTEX_SIZE`, contract-asserted
with the 272 B Globals uniform and 10,240 B joints window):
a `pbr` vec4 per vertex carries (metallic, roughness,
normal scale, ao strength), the MR-map gate packed into the
roughness sign (`pbr_pack`, tested roundtrip). Every material
shades with its factors; one map set uploads (bindings 5/6/7:
MR, normal, AO, linear Rgba8Unorm, ≤2048, 1×1 defaults) —
the material with the most maps (`pbr_map_material`), and
only its vertices carry map gates. Per-material texture
residency (array/streaming) is the next step, not this slice:
other materials' maps are preserved in the bake but not yet
sampled on GPU.

Fragment (`fs_main`): GGX direct for key/fill/rim
(Trowbridge-Reitz D, Schlick-GGX Smith G, Schlick F,
F0 = mix(0.04, albedo, metallic), kd = (1−F(ndv))(1−metallic)
— half-vector Fresnel in kd gains energy at grazing views,
caught by the CPU white-furnace test at 1.05× and fixed in
both mirrors). Wrap diffuse is gone except the skin SSS
terminator tint. Environment lighting is IBL-ish procedural
sky: gradient + ground bounce + sun lobe, blurred by
roughness the way a mip chain would (sun power 1024 → 5.7,
gradient pulled to its average); diffuse irradiance approx
plus specular env reflection, AO on the env term only
(glTF occlusion semantics). Tangent-space normal perturb
uses a derivative cotangent frame (no TANGENT attribute
needed), falling back to the geometric normal where UV
derivatives vanish. Skin pores/eyes/hair (looks v3) are
unchanged; pores skip where an authored normal map perturbs.

CPU mirror (`pbr_brdf`, `pbr_env_color` in src/pbr.blood) is
the same maths, tested: white-furnace hemispherical integral
≤ 1.02 across metal/rough/view (180×144 quadrature; the
rough-0.1 metal peak needs it), metal F0 tint, env blur
monotonic. The software rasteriser stays the parity/fallback
path: authored roughness + metallic-boosted GGX specular, no
maps/env.

## Demo: shot-pbr

Procedural grid model (`pbr_grid_model`): rows metallic
0 → 1, columns roughness 0.05 → 1, constant albedo so the
axes read cleanly, plus a mapped row (copper spheres sharing
one material with procedural ORM + normal checker maps,
factors 1/1 so the maps drive). Studio framing/ground/shadow.
The verb prints materials/maps/bank/baked bytes before
rendering. Implemented, **not run on the VM** — first render
is the R9 verdict. `sw` renders the same model through the
software fallback for comparison.

## Measured (VM, Jan 1 2027; no GPU numbers)

- `blood check` ok; `blood test` 479 passed, 0 failed
  (new: material defaults, pack roundtrip, GGX white
  furnace, env blur, grid shape, bake slot roundtrip,
  uniform/vertex contract asserts).
- Generic build (`BLOOD_CPU=generic`): atrium 10,081,576 B,
  atrium-runtime 370,808 B, 0 AVX `ymm`/`zmm` in either
  (objdump).
- Bake size: CesiumMan 438,044 B GLB → 4,499,792 B baked
  (1 material, base map only, bank 4,194,304 B; v2 was
  4,499,600 B). MPFB female 11,319,824 B GLB → 48,098,368 B
  baked (10 materials, base=10 normal=4, bank 11 images /
  46,137,344 B raw RGBA8) vs 6,154,596 B for the shipped v2
  asset, which kept only the primary texture. That 7.8x is
  the BC7 case in one number: raw bank pixels dominate
  everything. Parse also pays decode: MPFB GLB parse mean
  438 ms (11 PNGs) vs baked mmap-load 4.2 ms; CesiumMan
  parse 55 ms vs load 2.0 ms. Bake once, load baked.
- v2 load proof: `bench-load` against the shipped v2
  `assets/mpfb_female.atrium-asset` loads under the v3
  loader (24,035 verts).
- R9 frame ms for shot-pbr and studio/crowd under PBR
  shading are owed — the vertex grew 20% and the fragment
  does three GGX direct terms + env, so crowd-500
  wait-bound numbers will move; measure, don't assume.

## Current state, plainly

Characters/props shade with GGX direct (sun key/fill/rim
plus clustered lights, docs/LIGHTING.md) and procedural-sky
env; one material's map set samples on GPU, other
materials use factors only (their maps survive in the
bake). Terrain/set is baked colour modulated by day/
shadow/cluster terms, not PBR albedo relighting. Shadows:
3 cascades to 140 m in play, clustered lights unshadowed.
Draw distance: camera far 2500 m; PBR detail (maps, env)
is a near/mid-field read, shadows end at 140 m, clustered
lights at 256 m. Volumetric cloud/smoke v1
(`src/cloud.blood`, docs/LIGHTING.md) is CPU reference +
standalone WGSL, not wired: its inscatter takes sun/ambient
from the same lighting cycle as this BRDF (phase scaled so
sun radiance keeps its meaning), but cloud cover does not
yet dim the sun or feed probe ambient -- that coupling is
roadmap, and no R9 cloud number exists.

## Roadmap

1. BC7 bank pixels (format 1) + mip chains at bake — the
   ≥3× bake-size acceptance; KTX2/Draco/meshopt as bake-time
   decoders feeding the bank (ThreeBlood organs, future).
2. Per-material texture residency: texture array or streamed
   slots so every material's maps sample, not one set;
   TANGENT attribute parse where authored (derivative frame
   is the fallback).
3. Baked env probes / prefiltered env replacing procedural
   sky; clustered lights + CSM feed the same BRDF.
4. Clearcoat/sheen/SSS extensions (KHR_materials_*), anisotropy,
   decals — after lighting slice proves the BRDF at scale.
