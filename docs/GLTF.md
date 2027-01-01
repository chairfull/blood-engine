# glTF character import — measured (2026-12-31, VM 4 cores, no GPU)

`atrium shot-gltf [path] [asset] [time]` renders a skinned,
animated, textured glTF character in the plaza set, software
rasteriser, same lighting/ACES as `shot`. `bench-gltf` times it.

Sample: CesiumMan (Khronos glTF Sample Assets), CC-BY 4.0 © 2017
Cesium, logo is a Cesium trademark. 438,044 B GLB, 3,273 verts,
4,672 tris, 19 joints, 2 s walk clip, 1024×1024 JPEG base colour.

| step | measured |
|---|---|
| GLB parse (JSON DOM + accessors + JPEG decode) | ~24–31 ms |
| CPU skinning, 3,273 verts × 19 joints | ~0.69–0.83 ms mean |
| Character rasterise, textured, 960×540 | ~6.3–10.8 ms mean (VM load varies) |
| Binary, default / `BLOOD_CPU=generic` | 1.13 MB / 1.27 MB |
| Generic build | 0 AVX `ymm`, PNG byte-identical |

Binary grew from 274 KB: the first-party `image` package
(JPEG/PNG/WebP/…) links whole. That cost belongs in the bake
step, not the runtime — see pipeline below.

## Pipeline shape

Authoring glTF/GLB → **bake** → flat binary runtime asset
(mmap, no parse, no JSON, textures pre-decoded to a GPU-ready
format, sparse blendshapes, SoA rig) → runtime loads blind.
The parser here is the bake step's front half, run at load only
because the spike has no baker yet. Spike scope: first mesh
primitive, first skin, first clip, base-colour texture only.

## What a DAZ Genesis 9 export needs beyond this

- **Scale**: ~10–30× the verts, multiple primitives/materials
  (skin, eyes, lashes, clothing), 4K textures. CPU skinning at
  0.7 ms / 3.3k verts extrapolates to ~7–20 ms — GPU skinning
  is mandatory, CPU stays as reference/fallback for far tiers.
- **Morphs**: facial expressions + corrective joint morphs as
  sparse CSR blendshapes (prototype measured 16.6× smaller than
  dense), driven by rig controls, not baked per-frame.
- **Rig**: ~100+ bones, twist bones, IK, retargeting, additive
  layers, root motion. This spike samples one clip, no blending.
- **Materials**: metallic-roughness PBR with base/MR/normal/AO
  maps into the texture bank (docs/PBR.md). Skin SSS is still
  the wrap terminator tint; hair is its own system (cards
  first, strands later), not part of the body mesh.
- **Licence**: DAZ content terms govern redistribution; the
  engine stays generic, assets stay out of the public repo.

## Next renderer slices

1. bgpu GPU path: skinned mesh + texture, shot parity vs software.
2. ~~PBR + shadows, normal/roughness maps~~ — landed (docs/PBR.md, docs/GPU.md); BC7 + per-material residency next.
3. Baker: GLB → flat binary, drops `image` from the runtime.
4. Hair cards + alpha; vegetation instancing after characters.
