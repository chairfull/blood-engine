# Interiors — portal rooms

```sh
./bin/cannibal play --time 21        # demo house east of the pad
./bin/cannibal interior-test         # headless proof
./bin/cannibal shot-house shot-house.png outside
./bin/cannibal shot-house shot-house-inside.png inside
./bin/cannibal shot-house shot-house-kitchen.png kitchen
```

One generic demo house in `play` (east of the town pad, front
door facing spawn): 12×9 m shell, pitched roof, porch,
chimney, glazed windows on every facade, and three furnished
rooms — living (sofa, fireplace, shelf, rug), kitchen
(counter/sink, stove, fridge, table), bedroom (bed, wardrobe,
desk) — joined by door-gap portals. A resident NPC lives
there: sofa → kitchen counter → desk routine, routed through
the portal centres, drawn as a real skinned instance.

**Seamless enter.** No load, no teleport, no interior scene:
the house is in the same world, walls/glass/furniture are
AABB colliders in the same push-out as the town boxes, the
front door swings open as anyone approaches, the camera drops
to first-person head height inside (boom would clip walls),
and the capsule clamps to the floor slab. HUD shows
`HOUSE <room> - RESIDENT <room> - LAMPS ON/OFF`; exit line
adds `house-room/entries/transitions/vis-tris` and resident
state.

**Portal occlusion.** Rooms + portals (door / interior gap /
window) form a graph (`src/interior.blood`). The visible set
is the eye's room plus one portal hop; from outside beyond
30 m the interior culls whole and only shell + emissive lit
windows draw. From the kitchen the bedroom's props and the
resident are not drawn. Room props ride the dynamic tri
stream (door panel moves, culling set changes); the shell is
static set geometry.

**Interior lighting.** Five clustered lights: ceiling points
in living/kitchen, bedroom + living floor lamps, porch spot.
Lamp shades, fireplace and window glass are emissive vertex
colour (>1.05 = unlit in the GPU mesh builder), so lit
windows read at night from anywhere. Lamps are on at night
or whenever the player is inside (`--time 21 --cycle` shows
the schedule).

Data, not code paths: `HouseRoom`/`Portal`/`HouseProp`
structs are the authoring surface — a game builds its own
house the same way. `interior-test` walks the capsule
through the front door and both interior portals, proves
wall/glass/sofa block, checks culling sets and tri counts
against the dynamic cap, and runs the resident 90 s through
all three rooms.
