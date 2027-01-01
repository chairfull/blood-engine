# Bake: flat binary runtime asset — measured (2026-12-31, VM 4 cores, no GPU, load avg ~3)

Authoring GLB (+ external atlas) → `atrium bake` → `.atrium-asset`
→ runtime loads blind. No JSON, no JPEG, no accessor logic at load.
Software rasteriser numbers throughout (GPU path: docs/GPU.md).

```
atrium bake in.glb atlas.jpg|- out.atrium-asset
atrium shot-baked out.png asset.atrium-asset - yaw mode w h   # = shot-studio framing
atrium bench-load in.glb atlas|- baked.atrium-asset iters
atrium bench-skin asset atlas|- iters
atrium bench-crowd asset atlas|- count frames w h shot|-
atrium-runtime shot-baked|bench-crowd ...   # baked only, no parser/image linked
```

## Format v5 (authored multi-clip; v2/v3/v4 still load)

v5 adds a clip table + clip names section (26 sections):
every authored animation clip bakes by name, channel
headers carry their clip index in the former spare field,
meta carries the clip count. The loader groups channels
into `model.clips` and mirrors clip 0 into the legacy
`channels`/`duration`. Older files load as one unnamed
clip. See docs/ANIMATION.md for name-based clip selection.

## Format v4 (morph names; v2/v3 still load)

v4 adds a morph-names section (u32 len + bytes per morph row,
from glTF mesh `extras.targetNames`) so expression/viseme
mapping survives the bake (docs/FACE-HAIR.md). Directory grows
to 24 sections. The loader accepts v2, v3 and v4; morph names
are empty for older files.

## Format v3 (PBR slots + texture bank; v2 still loads)

v3 adds metallic-roughness PBR (docs/PBR.md): materials grow
to 72 B with factors + four texture-slot indices, and two
sections carry the texture bank (headers + pixels). The v2
texture section is written empty. The loader accepts v2 and
v3; shipped v2 assets stay valid. Bank pixels are now BC7
mip chains (format 1, channels field = mip count; format 0
raw RGBA8 from older bakes still loads) — docs/TEXSTREAM.md.
`bake` prints map counts and bank bytes.

## Format v2 (historical)

Header 64 B (`ATRMASST`, version, flags, counts) + directory of
21 sections × 24 B `{kind, pad, offset u64, length u64}`. Sections
16 B-aligned, little-endian, SoA — mmap-ready layout; the loader
mmaps the file (`Fs.mmap_ro_os`) and expands sections into the
in-memory model. A future zero-copy model can view sections in
place with no format change.

| section | layout |
|---|---|
| meta | duration/base-colour f64, tex material, prim count |
| positions / normals | f32[3V] each |
| uvs | f32[2V] |
| joints / weights | u16[4V] / f32[4V] |
| indices / tri_material | u32[I] / u16[T] |
| materials | v3: rgb/rough/metal/normal-scale/ao-strength f64 + 4 slot i32, 72 B each (v2: 40 B) |
| texture bank | headers 32 B (w/h/channels/format, offset/len) + pixels; format 1=BC7 mip chain (channels=mips), 0=RGBA8 raw |
| material names | u32 len + bytes per material (eye looks survive bake) |
| nodes | 240 B each: parent/mesh/skin, child range, rest TRS + matrix f64 |
| children / skin_joints | u32[] |
| inverse_bind | f32[16J] |
| channel headers + data | 32 B each + f32[] (times, values) |
| morph CSR | row_ptr u32[M+1], entry_vert u32[E], entry_dpos f32[3E], entry_dnrm i16[3E] @1/16384 |
| morph names | v4: u32 len + bytes per morph row |
| clip headers + names | v5: 32 B each (duration, channel range) + u32 len/bytes names |
| texture | RGBA8[w·h·4], raw |

Fidelity: everything that was f32 in the GLB is bit-exact; node
TRS/matrix and material colours (JSON f64) are stored f64. Morph
normal deltas are the one lossy field (i16, step 6.1e-5). Morphs
are parsed from glTF dense + sparse accessors into CSR at bake
time; the runtime applies them sparse, CPU and GPU
(docs/FACE-HAIR.md). BC7 + mips landed (docs/TEXSTREAM.md).
Reserved future work: zero-copy section views.

## Parity

1920×1080 studio shot, GLB path vs baked path vs runtime binary:
**PNG byte-identical** (sha256 equal) for CesiumMan and for a
47,487-vert / 143-joint / 36-morph character with external atlas
(local asset, not in repo). Generic-CPU build shot also identical.

## Numbers (VM, load avg ~3 from parallel work; ratios from
interleaved in-process loops, absolutes will drop on a quiet box)

Load vs parse (`bench-load`, mean):

| asset | source | parse | baked | mmap load |
|---|---|---|---|---|
| CesiumMan 3,273 v | 438,044 B GLB | 21–29 ms | 4,499,600 B | 0.87–1.21 ms (~20–33×) |
| G9-class 47,487 v, 36 morphs, 2048² atlas | 8,422,773 B GLB+JPEG | 108–128 ms | 26,282,656 B | 15.4–18.9 ms (~7×) |
| G9-class LOD3 5,513 v | 1,625,193 B | — | 17,824,848 B | — |

Baked size is dominated by raw RGBA texture (1024² = 4.19 MB,
2048² = 16.78 MB) and, for the full character, morph CSR
(268,005 entries × 22 B ≈ 5.9 MB). Bake write itself: 0.4 ms
CesiumMan, ~23 ms full character (parse dominates bake time).

Skinning (`bench-skin`, mean; reference f64 AoS with per-influence
Mat4 clone vs f32 SoA joint matrices + prepared SoA verts,
weights pre-normalised, caller buffers reused):

| asset | reference | fast | max pos diff |
|---|---|---|---|
| CesiumMan 3,273 v / 19 j | 0.91 ms | 0.14 ms (6.4×) | 3.8e-7 m |
| G9-class 47,487 v / 143 j | 9.7–12.4 ms | 1.60–2.23 ms (~5–8×) | 4.3e-7 m |

Prep (one-time per model): 0.11 ms / 0.74 ms. Normal diff ≤2.9e-7.

Crowd yardstick (`bench-crowd`, 1920×1080 software, instances
tiled to fill the frame — covered pixels ~constant, tri/vertex
work scales with N; skin = f32 fast path):

| crowd | skin ms | raster ms | frame ms |
|---|---|---|---|
| CesiumMan ×1 | 0.12 | 30.5 | 30.6 |
| CesiumMan ×10 | 1.56 | 154.8 | 156.4 |
| CesiumMan ×50 | 6.18 | 182.4 | 188.6 |
| CesiumMan ×100 | 12.41 | 238.3 | 250.7 |
| G9 LOD3 ×1 | 0.20 | 50.9 | 51.1 |
| G9 LOD3 ×10 | 2.47 | 180.0 | 182.5 |
| G9 LOD3 ×25 | 5.89 | 189.9 | 195.8 |
| G9 full ×1 | 1.84 | 79.1 | 80.9 |

Skinning is no longer the wall — raster is (≥92% of crowd frame).
Per-pixel f64 bilinear + f64 framebuffer is the cost; see next slice.

Binary size: full bake tool 1,245,296 B; runtime-only
(`atrium.runtime.main`, parser + image dead-stripped) 338,144 B
(−73%). Generic build (`BLOOD_CPU=generic`): full 1,384,632 B, runtime
328,104 B, 0 AVX `ymm`/`zmm` in either (objdump), shot identical.

## Next perf slice (recommendation)

1. Raster: f32 framebuffer + f32 textured-tri path, span
   rasterisation (covered pixels only, not bbox scan), mipmaps in
   the bake for minified crowd textures. Then tile-parallel across
   cores. This is 10–50× the remaining frame.
2. Zero-copy baked views over the mmap (load → mmap+validate,
   texture straight to GPU upload when bgpu lands); BC7/mips to
   cut baked size ~4×.
3. GPU skinning + raster (bgpu) judged against this software
   yardstick; CPU fast skin stays the far-tier/fallback path.
