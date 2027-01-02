# Save

`src/save.blood`: versioned text document (v2; v1 migrates),
slots + autosave ring, derived opinions.

- **Document**: milli-quantised (actor-memory fields micro),
  FNV-1a checksum over the body, `end` terminator. Refusals
  carry `doc.error`: magic / version / truncated / checksum /
  structure (ranges, caps, duplicate person idx — corruption a
  valid checksum cannot rule out). Nothing half-applies:
  callers check `checksum_ok` before `save_apply`.
- **v2 over v1**: metadata (`meta`: saved_unix, playtime_sec,
  location, label — set via `save_set_metadata`), quest clock
  + player_actor (`qstate`), actor memories (`amem`,
  QuestWorld.memories), per-person opinion-at-capture. v1
  dropped actor memories, so opinions reset on load; migrated
  saves (`migrated_from=1`) keep saved rel scalars.
- **Opinion recompute**: opinions are derived, never trusted
  from file. `save_apply` restores memories + quest tick, then
  `save_recompute_opinions` shifts each NPC's `rel_player` by
  (recomputed opinion − opinion-at-capture) from the saved
  base: direct rel adjustments survive, repeat calls are
  idempotent, decay since capture is accounted. NPCs with no
  memory of the player keep saved rel.
- **Slots**: 8 manual + 3 autosave ring under a caller dir
  (`slot-<n>.cannibal`, `autosave-<n>.cannibal`).
  `save_slot_write/read/delete`, `save_slots_list` (fixed
  order, metadata + ok/error per slot, corrupt slots listed
  not hidden), `save_autosave_write` (oldest/corrupt first),
  `save_latest` (Continue). Writes are atomic + read-back
  verified (re-parse + hash match) or report an error code.

Not yet wired (play/atrium): F5/F9 still use single
`SAVE_PATH`; slot UI, autosave triggers, metadata values
(wall clock, playtime, location name) are caller-supplied.
