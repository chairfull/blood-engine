# GNM Body export (playtest)

Source: google/GNM Body v4, Apache-2.0 © Google, user-approved run 2027-01-02.
Exporter: export_gnm.py (venv: numpy/absl/etils/etc, weights cached ~/.cache/gnm).

Assets (assets/):
- gnm_body.glb 6.84 MB — template 1.708 m, 38,978 welded verts, 74,000 tris,
  64-joint skin (top-4), UDIM atlas embedded, 4 identity morphs
  (gnm_identity_1..4, sampled seeds 11/23/37/53 at 0.8 sigma).
- gnm_identity1..4.glb 3.10 MB each — sampled identities baked into geometry+joints.
- gnm_atlas.png 3584x512 — 7 UDIM tiles; procedural clothing painted into
  skin tile (shirt/pants/shoes by dominant joint), eye iris/pupil, teeth, tongue.
- gnm_body.atrium-asset 9.12 MB — flat bake (bake gnm_body.glb - ...).

Verified (shipped bin 32654a8, VM):
- bake tex_ok (atlas arg) verts=38978 tris=74000 joints=64 morphs=4 entries=155912
- bench-load parse 231 ms, baked mmap-load 433 ms (morphs+BC7 bank; slow, note)
- bench-skin fast SoA 5.93 ms/char VM CPU (74k tris hero tier, not crowd)
- anim-test rig valid=true nodes=65 joints=64 fwd=+Z, pass=20 fail=1
  (head inferred as left_eye node 6, height 1.59 — rig inference needs
  eye-joint exclusion; IoError tail)
- validate-gpu PASS (llvmpipe, shipped bin)

Playtest: copy assets/gnm_body.glb (+identities) to repo assets/, then
  ./bin/cannibal play --demo --uncapped --npcs 20 --npc-asset assets/gnm_body.glb

Caveats: no hair, painted-on clothing, no expression morphs yet (383-dim
basis available), A-pose procedural anim only, 74k tris/char heavy for crowd.
Attribution: add GNM Apache-2.0 notice to ATTRIBUTION.md on ship.
