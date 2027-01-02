# Inventory / items

`src/inventory.blood`, pure CPU. Proof: `inv-test`
(also in `systems-test`), `blood test`.

- Registry: `inv_register` by single-token id (re-register
  returns the existing index). Def: kind
  (misc/consumable/tool/quest), weight kg, stack cap,
  value, effect tag + amount, tool charges.
- Carry: one `Inventory` per pawn id — player and NPCs are
  the same record; possessing an NPC uses their inventory.
  NPC seed carry by kind (worker food+torch, guard bandage,
  social apple). Weight cap 30 kg, adds are all-or-nothing.
- Ground: `inv_spawn_ground` / pickup nearest in 2.2 m /
  drop (keeps dropper as owner; quest items refuse).
- Hotbar 1-5: slots hold def ids, selected slot marked `*`
  in the HUD line; first pickup claims the selected slot.
- Use (R): consumable consumed, tool spends a charge and
  breaks at 0, misc/quest refuse. Returns
  (code, effect, amount); applying heal/food/light is a
  host/game rule.
- Give (T): nearest NPC within 3.5 m; receiver weight
  refusal leaves both inventories untouched.
- Ownership/steal: taking another pawn's owned ground item
  succeeds and publishes `item_stolen` (actor, target=owner,
  value=item value) on the quest event bus, plus
  `item_taken`; drop/give/use publish
  `item_dropped`/`item_given`/`item_used`. Witnesses,
  goodwill and quest predicates react host-side — the
  engine neither forbids nor forgives silently.
- Save: `inv`/`hotbar`/`ground` lines in the v1 document
  (`save_capture_inv`/`save_apply_inv`), defs by id so
  registry order may change; roundtrip byte-identical.
- Play: E pick up (quest take keeps priority), 1-5 select,
  U use (R reloads), X drop, T give; bottom-centre hotbar HUD; ground
  items are kind-coloured boxes. Demo ground items by spawn.
- Replay: `input E|1..5|R|X|T`, expects `inv-apples`,
  `inv-ground`, `inv-pickups`, `inv-uses`.
