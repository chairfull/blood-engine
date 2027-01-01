# BC7 bake + mip streaming v1 — and virtual-texture-lite design

## What shipped (this lane)

- **BC7 in the bake.** Bank textures compress at `bake` to
  BC7 mip chains (format 1 in the bank header; channels
  field = mip count). Loader accepts format 0 (raw RGBA8,
  older v3/v4 bakes) and format 1; v2/v3 files still load.
  Re-baking a loaded BC7 asset passes chains through
  byte-exact.
- **Encoder:** BC7 mode 6 only (single subset, RGBA
  endpoints 7 bit + p-bit, 4-bit indices), PCA axis +
  least-squares endpoint refinement, in `src/bc7.blood`.
  1 B/texel. A full multi-mode encoder (bc7enc_rdo / ISPC)
  would win on partition-friendly blocks; mode 6 is the
  honest v1 — decode MAE is printed by the bench.
- **Mips:** full chain to 1x1, box filter, stored in the
  chain. Chain = 4/3 x mip0 bytes; raw RGBA8 + mips would
  be 16/3 x mip0. Bank shrink ~4x at equal mip coverage.
- **GPU upload:** `Bc7RgbaUnormSrgb` (albedo) /
  `Bc7RgbaUnorm` (MR/normal/AO) with all levels when the
  adapter offers `TEXTURE_COMPRESSION_BC` (requested at
  device creation; R9/GCN1.0 supports BC7 in hardware).
  No-BC adapters: CPU decode mip0 to RGBA8. Samplers:
  linear mip filtering (was: no mips, minification alias).
- **CPU consumers** (software renderer, legacy tex view):
  loader decodes BC7 mip0 into `tex_pixels`; bank keeps
  the chain.

## Mip streaming v1 (built, planner + pager)

Godot-style whole-image mip residency, not virtual
texturing:

- **Placeholder:** smallest mip(s) always resident; a
  texture always draws, blurry before sharp.
- **Feedback:** `tex_desired_mip(w, h, texels_per_pixel)`
  maps screen texel density to desired base mip. Play
  wiring (projected size per material) is the next slice;
  the mapping + planner are pure and tested.
- **Budget:** `tex_stream_plan(entries, budget)` starts
  from placeholders, pages in toward desired, highest
  screen-error priority first, never over budget.
- **Async page-in:** `tex_stream_step(entries, planned,
  byte_budget)` bounds upload bytes per frame (hitch
  bound); page-out is instant. GPU side when wired:
  texture created at placeholder size, recreated larger
  (or `base_mip_level` view shift on a full-size texture
  with sparse levels — wgpu has no sparse residency, so
  recreate + copy is the portable path; copy cost is the
  resident bytes, bounded by the same budget).

Acceptance: `bench-texstream [asset]` prints per-texture
raw vs BC7, bank shrink, bake ms, decode MAE, and resident
bytes + page-in steps at 4/16/64/256 MiB budgets.

## Vs Godot

Godot 4 texture streaming is also mip-level residency:
imported textures (VRAM-compressed BC/ETC/ASTC with mips)
stream by desired mip from screen coverage, budget in
project settings, placeholder low mip while loading.
Strengths: integrated with import pipeline + renderer
feedback. Weaknesses we can beat: feedback granularity is
per-texture (same as v1 here), residency changes recreate
GPU textures, and there is no page-level virtual
texturing. Our v1 matches the model; our edge is the bake
(flat chain, mmap, no import step at runtime) and budget
accounting in exact bytes.

## Virtual-texture-lite (design, not built)

When per-texture residency is too coarse (huge terrain
splat/atlas, many unique 4K maps):

- **Pages:** 128x128 texel tiles (+4 texel border for BC7
  block + bilinear), BC7, mip chain per texture as now.
- **Page table:** indirection texture (virtual UV -> atlas
  slot + mip), updated on page-in; shader samples atlas
  with derivatives scaled by page mip. One atlas texture
  (e.g. 8192x8192 BC7 = 64 MiB) = fixed VRAM ceiling.
- **Feedback:** low-res feedback pass (1/8 res, MRT or
  second pass) writing desired page+mip per pixel;
  readback every N frames, dedupe on CPU, request queue
  prioritised by screen area. R9 cost: feedback pass is
  the tax; 1/16 res + every 4th frame keeps it small.
- **Streaming:** pages from the baked chain on disk
  (mmap, page = contiguous block rows — needs a tiled
  bake layout variant), upload bounded bytes/frame,
  LRU eviction, placeholder = coarsest mip resident
  whole (as v1).
- **Kill criteria:** feedback+indirection shader cost on
  R9, page thrash under fast camera moves, border
  bleeding at mip transitions. Build only when a scene
  actually exceeds mip-streaming budgets — measure with
  bench-texstream first.

## Numbers

See bench output in the lane report; run:
`./bin/cannibal bench-texstream assets/mpfb_female.glb`
(and `_male`). MPFB banks were the 46 MB raw case in
docs/PBR.md.
