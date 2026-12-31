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
