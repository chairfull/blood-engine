# AGENTS.md

- **CLI/headless first.** Every feature reachable from a verb:
  `shot`, `bench`, `check`, `test`. No editor, ever.
- **Screenshot proof.** Visual work lands with a rendered PNG,
  inspected, not described. Show, don't tell; minimal labels/text.
- **No number, no claim.** Frame ms, build time, binary size —
  measured, machine named. Never invent fps.
- **Weak-hardware floor.** Generic-CPU build must pass; old-GPU
  path must exist. A win that needs new hardware is not a win.
- **Cannibalise with credit.** Licence first, copy second, mark
  copied code, record in ATTRIBUTION.md. Prefer techniques over code.
- **Blood laws:** run `blood guide` before guessing syntax;
  `blood check` + `blood test` after edits. Blood is pre-alpha:
  pin the version, expect breakage, keep our code small enough to port.
- **Everything self-times-out.** Builds, runs, benches.
- Generic engine only. No game-specific content or references.
- **Build cache is per checkout path.** Blood's cache
  (`~/.cache/blood`, override `BLOOD_CACHE_DIR`, absolute and
  outside the checkout) is shared, but each checkout path gets
  its own store under `v1/ws/<key>/`. A fresh copy of this tree
  therefore builds cold (~130 s generic release at
  `BLOOD_JOBS=2`, VM, Dec 31 2026) even though the object cache
  is shared; rebuilding in the same copy is ~1 s. Reuse one
  tree path for repeated builds; expect one cold build per new
  slice copy. Do NOT point several copies at one `BLOOD_DB`:
  it binds to a single workspace, other copies fail closed,
  and `blood load .` rebinding rechecks everything (~123 s +
  18 s build measured — no win). `build.sh` pins
  `BLOOD_CACHE_DIR` so shells with different `XDG_CACHE_HOME`
  still share. Stale stores pile up (~0.5–1.5 GB each):
  `blood cache prune --dry-run` before pruning for real.
- **`bin/cannibal` ships in the same push as source** (user
  binding Jan 1: binary included in pull, no CI wait). Build
  generic locally, commit binary with the slice; CI is
  check/release only.
- **No ship without `validate-gpu` green.** Black screens
  shipped repeatedly because pipelines were first created
  on the user's R9 (MSAA2 without adapter-specific feature,
  grass vertex-writable storage, duplicate builtin, bind
  group theft). `validate-gpu` creates every play/bench
  pipeline+bindgroup and draws one 64x64 frame per arm
  (scene/play/grass/cluster) draining error scopes; run it
  on lavapipe before every push, exit nonzero = do not ship.
