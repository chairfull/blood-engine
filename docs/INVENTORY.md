# Inventory / equipment

`src/inventory.blood`, pure CPU. Proof: `inv-test`
(v1+v2), `blood test -k inventory`.

## Survey: what varies, what's common

Every inventory in game history is the same five questions
with different answers:

| axis | variants seen |
|---|---|
| capacity | weight (Fallout), volume (cargo), grid cells (Diablo/RE4), slot count (stealth/hotbar), unlimited list (JRPG), body slots only |
| stacking | per-def cap, unique instances (durability/quality) |
| equipment | paperdoll, 2-weapon, tool-in-hand, clothing layers, none |
| item identity | def+count; def+instance state; rarity tiers |
| transfer | ground, containers (chest/corpse/shop/stash), give/trade, steal+witnesses |
| views | list, grid drag, hotbar, radial, paperdoll, HUD line |

Common core, always: **item defs, stacks in a container,
capacity check before mutation, atomic transfer, equipment
as named slots accepting categories, stats summed from
equipped, ownership that can make taking a crime.**
Everything else is policy — capacity/equipment/views are
data; no game forks the engine to differ.

## v1 (shipped, unchanged API)

Registry by id, per-pawn carry (player = NPC record),
weight cap all-or-nothing, ground pickup/drop, hotbar 1-5,
use consumable/tool-charges, give, steal event on quest
bus, save lines. Play: E/1-5/U/X/T.

## v2 agnostic layer

- **ItemDef** gains volume, grid footprint, rarity
  (common..legendary/quest), durability max. `item_def()`
  helper = sane defaults.
- **Tags + stats**: comma tags per def (`weapon,blade`),
  stat modifiers per def (`damage +12`); stat ids are game
  data, engine sums. Tags drive slot acceptance, container
  allow/deny, crafting stations.
- **ContainerPolicy** = capacity as data: max weight /
  volume / distinct slots / grid w×h, allow+deny tags,
  locked. 0 = unlimited axis; mix freely. `inv_can_add`
  pure check, `inv_add_policy` gated add. Encumbrance
  level + speed multiplier from weight ratio.
- **Equipment**: slot defs per game (`equip_define` name,
  accepted tags, max items — rings ×2). Equip swaps oldest
  back; unequip respects capacity; equipped stat sum
  ignores broken (durability 0); `inv_wear`.
- **Containers**: chest/corpse/shop/stash/vehicle = one
  record, own policy, grid placement first-fit + rotation.
  Deposit/withdraw atomic; withdrawing from another pawn's
  container publishes `item_stolen`. Quest items refuse
  deposit (no soft-lock).
- **Crafting**: inputs → output + station tag, atomic.
- **Views**: `inv_view(owner, mode)` rows for list / grid /
  hotbar / paperdoll. Widgets render rows; radial/drag/
  minimal HUD are host presentations of the same data.

## Presets (proof, not canon)

- `inv_preset_survival` — 35 kg + 40 L, encumbrance,
  hand/back/body.
- `inv_preset_rpg` — 10×6 grid, full paperdoll
  (head/chest/legs/feet/weapon/shield/ring×2/amulet).
- `inv_preset_stealth` — 8 kg, 6 stacks, deny heavy/armour,
  hand/body only.

Uniqueness comes from defs/tags/slots/view, not new code.

## Host/game rules (deliberately)

Prices/economy (value is a hook), effect application,
repair, quality/mods generation, sort/filter UI, drag
gestures, encumbrance consequences beyond speed. Save:
v1 lines cover carry/hotbar/ground; containers/equipped/
policy save is next slice (defs by id, same pattern).

Play panel: I/Tab toggles a centre panel (list rows,
selected marked, weight, key hints; equipment rows
when slots exist), cursor unlocks while open, Esc/I
closes and re-locks. Owner = controlled pawn.
