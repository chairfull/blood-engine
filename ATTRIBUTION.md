# Attribution

- Blood compiler + stdlib — MIT, Anomaly. Toolchain, not vendored.
- bbox3d — MIT, © 2026 José García; derived from Box3D (MIT,
  © 2026 Erin Catto) and a rapidhash port (MIT, © 2025 Nicolas
  De Carli). Not yet vendored; keep THIRD-PARTY-NOTICES if it is.
- bgpu 0.1.5 — MIT, © 2026 José García; port of wgpu/naga
  (MIT chosen from MIT/Apache-2.0, © 2026 The gfx-rs developers)
  plus MIT components (ash, glow, khronos-egl, gpu-allocator,
  range-alloc and Khronos registries) listed in bgpu's
  THIRD-PARTY-NOTICES.md. Vendored at `vendor/bgpu` (tag
  v0.1.5, commit 320d8dc0f6cac5428bd3a4b7a96ba4095af1cdbd,
  pruned to the 9 linked packages) because a fetched package
  cannot be granted the Unsafe its HAL needs on Blood 0.0.26;
  its licence and notices are in the vendored tree. See
  `docs/GPU.md`.
  GPU seam/offscreen shape follows bgpu's own examples (MIT,
  same author); no example code copied verbatim.
- Systole — MIT, © 2026 Timur Turatbekov. Wiring/verbs studied;
  no code copied. Its IBM Plex font (OFL 1.1) not taken.
- Bones — MIT, © 2026 spacemandev. Verbs/patterns studied;
  no code copied.
- bloodengine navigation — MIT, © 2026 Viraj Shoor
  (virajshoor/bloodengine, `engine/scene/src/navigation.blood`
  + tests). Adapted into `src/nav.blood`: generation-stamped
  A* scratch/heap, corner-cut prevention, DDA segment test,
  string-pulling, agent following, avoidance, dynamic
  obstacles. Changed: implicit grid neighbours (no edge
  list), f64/V3 types, dynamic layers over the terrain mask.
  See docs/NAV.md.

- CesiumMan sample character (`assets/CesiumMan.glb`) — CC-BY 4.0,
  © 2017 Cesium, via Khronos glTF Sample Assets
  (github.com/KhronosGroup/glTF-Sample-Assets). The Cesium logo on
  the model is a trademark of Cesium; no affiliation claimed.
  Spike stand-in only, not shipped game content.
- Blood `image` package — MIT, Anomaly (first-party, via
  `blood pkg add image`). JPEG texture decode at import time.

Copied code is marked at the copy site with source + licence.
Techniques are credited in docs/CANNIBALISE.md.
