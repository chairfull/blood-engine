# Text audit (Avelune batch 3)

Every player-facing string in play/ui/quest/npc/household/demo
(+ inventory hotbar, quest docs). Rules, enforced where feasible
by `ui_text_ok` caps + the `text audit` unit test in
`src/ui.blood`:

- Minimal text. One fact, shown once, in one place.
- No name in an action when the name is already shown
  (`E Talk`, `E Take` under a named marker).
- Single action = direct prompt, never a popup/menu.
- Printable ASCII only — the stroke font draws `?` otherwise.
- Caps: bark 48, objective 40, prompt 16, label 24 chars.
- Ids are not labels: `lantern-oil` reads `lantern oil`
  (`ui_pretty_id`).
- Transient text fades: barks 5 s everywhere, nameplates fade
  out by 28 m (nearest 10).

## Cut / fixed

- Crosshair: the hitmarker/reload/empty crosshair was built but
  never emitted; a second plain `+` was drawn instead. Now the
  state crosshair is the one emitted.
- Hotbar said `R USE` — R is reload, U is use. Fixed; tail
  shortened, empty-inventory line removed.
- Quest tracker: bark sat there forever (now 5 s), item
  distance duplicated the world marker (cut), `QUESTS` head cut.
- Demo HUD objective repeated the tracker title + the word
  `collectibles`; now objective + `* n/total` only.
- Perf HUD: fps line cut (ms implies it), ms 34px -> 22px.
- Pawn label: always-on key tutorial (`PAWN YOU - F POSSESS -
  G FLY`, cart/house shout-lines duplicating the prompt) ->
  state only, empty when home.
- Town sign: `NPCS n HOUR h` debug line cut.
- Nameplates: 14 within 45 m fading to 0.12 (never gone) ->
  10 within 28 m fading to 0; bark 15px > name 14px.
- Dawn: morning line used `·` (renders `?`) and repeated every
  dawn-panel row; line shortened to ASCII, panel row cut,
  `Work done/missed` -> `Work done/total`.
- NPC barks: five longest shortened (47 -> <=40 chars).
- Night quest bark 55 -> 45 chars. All other barks <=45,
  objectives <=30 — already inside caps.
- Prompt `E Take lantern-oil` -> `E Take` (marker names it,
  prettified). Ground pickup keeps its name (nothing else
  shows it).

## Kept (in)

- Prompts `E Talk/Sit/Drive/Lie/Wake/Stand/Ride/Get out`:
  single-action, bare verb, no popup. Correct already.
- Ammo `12 / 57`, `R RELOAD`, health bar without number,
  hitmarker `x` without damage numbers.
- Signs: one word each (`BAKERY`, `INN`, `BELL`...).
- Settings/dialogue-choice/refusal labels: all <=21 chars.
- Tracker `[x] Title` done lines: completion feedback, capped
  by quest count.
- Chronicle mural on the sign: 3 lines, diegetic, minimal.

## Stub / owed

- `OUTFIT (O)` button always bottom-right: clickable
  affordance, but permanent clutter. Fade with mouse unlock?
  Verdict owed.
- Dialogue/minimap/settings/dawn trees are pure logic, not yet
  wired into play (docs/UI.md) — audited as strings only.
- No text wrapping on nameplate barks; cap keeps them one line.
- Localisation: none; caps assume English.
- Nameplate range/cap change needs an R9 visual verdict.
