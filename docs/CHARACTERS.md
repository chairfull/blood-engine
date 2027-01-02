# Characters — open test asset (MPFB)

Own games use DAZ; this is the pushable open test character.

```sh
./bin/cannibal play --uncapped --npcs 50 --npc-asset assets/mpfb_male.atrium-asset
./bin/cannibal play --uncapped --npcs 50 --npc-asset assets/mpfb_female.glb
./bin/cannibal bench-gpu-crowd 100 30 - assets/mpfb_male.atrium-asset -
./bin/cannibal crowd-test assets/mpfb_female.atrium-asset 500
```

O cycles outfit0/1/2 in play (material-slot discard in shader),
V first/third person, Space jump.

Baked headless: Blender 5.2.2 + MPFB2 2.0.19 extension +
makehuman_system_assets CC0 pack, `tools/make_mpfb_character.py`.
Male/female base, 53-bone game_engine rig, skin texture, eyes,
hair, 3 suit outfits + shoes as separate skinned meshes,
procedural walk clip. Textures downscaled 1024. The tool now
also adds eyebrows/eyelashes and renames eye/hair/brow/lash
materials to the engine classification contract
(`mat_kind`, src/looks.blood); shipped bakes predate that, so
import tags materials from node names and legacy names
(`body.low-poly` eyes, `body.bob01`/`short01` hair) classify
directly -- before this the crowd rendered white eyes/hair.
Rebake owed for brow/lash geometry + morph targets (shipped
assets have neither; `crowd-test` logs both gaps).

Sizes: male GLB 11,408,840 B / baked 6,882,854 B, 32,913 verts,
57,998 tris, 53 joints. Female GLB 11,319,824 B / baked
6,154,596 B, 24,035 verts, 41,490 tris, 53 joints.
Caveat: loader keeps one base-colour texture (tex_ok=false on
multi-texture bake); outfit/skin texture fidelity is the next
asset slice. Assets on LFS.

Licence: MPFB2 bundled assets + system assets pack CC0 1.0;
MPFB2 code GPL-3.0 (tool only, not redistributed). Output
unrestricted. Sources: files.makehumancommunity.org
mpfb2-latest.zip, makehuman_system_assets_cc0.zip.
