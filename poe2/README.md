# Path of Exile 2 notes

Facts for building PoE 2 templates. Checked against game data version 1.0.0.5.3 unless a line says otherwise.

## The .hideout file

- JSON, UTF-8 with a BOM, two-space indent, LF line endings, no newline at the end.
- `hideout_name` and `hideout_hash` name the base hideout. A file only imports into that base.
- `doodads` repeats the same key once per copy, so read it as a list of pairs, not a map.
- Each piece has `hash`, `x`, `y`, `r` and `fv`:
  - `hash` is the decoration (see `data/poe2/decorations.json`). Names change between patches, hashes don't.
  - `r` is rotation: `degrees / 360 * 65536`.
  - `fv` is the variation in its low 7 bits, plus 128 to flip.
- There is no height or scale field, and the game data has no decoration sizes. Keep pieces at least 10 apart.

## Base hideouts

| Base | `hideout_hash` |
|---|---|
| Felled Hideout | 13526 |
| Canal Hideout | 60415 |
| Shrine Hideout | 26805 |
| The Dreadnought | 30315 |
| Vastiri Plains Hideout | 2292 |
| Limestone Hideout | 12394 (unconfirmed) |

The area where pieces can go differs per base and isn't in the file. Outlines traced by the community are in
[fre-sch/poe2-hideout-editor](https://github.com/fre-sch/poe2-hideout-editor) (`public/bounds/*.svg`, with x and y
swapped: file x is the SVG's y). Felled's outline held 59 of 62 pieces from a real export; the 3 outside were edge
markers. Keep pieces 8 or more inside it.

## Camera

The camera is isometric, at 45 degrees to the file's grid. Screen right runs along `x - y` and screen up along
`x + y`. This comes from overlay tools' grid-to-screen math and isn't confirmed in game yet.

## Map device and portals

Portals open around the map device. No source gives the space they need. In 12 real hideouts, including two compact
builds, NPCs and stations sat 25 to 35 from the device. Keep 40 clear, and that whole circle inside the hideout.

## Stations

Stash, Guild Stash, Waypoint, Ziggurat Map Device, Relic Locker, Forgemaster's Bench (once called Reforging Bench),
Salvage Bench, Well and Wardrobe Decoration are all sold by vendors. The Recombinator isn't in the game anymore.

Older imports ignored the saved positions of stations like the stash and waypoint. Not yet checked in PoE 2 1.0.

## NPCs

Each appears only once the player has unlocked them. What they do in 1.0, from community guides:

| NPC | Does |
|---|---|
| Doryani | Identifies items (confirmed in game). Buys and sells waystones, sells jewellery, staves and wands, refunds atlas passives. |
| Ange | Currency exchange, your shop, buying items. |
| Alva | Currency exchange. |
| Hilda | Currency exchange. |
| Oswald | Buys the gear you find, sells armour and weapons. |
| Sebastian Carroway | Buys and sells general goods. |
| Farrow | Sells unidentified runes. |
| Navali | Divination cards. |
| Jado | Anomaly atlas tasks. |
| Varric | Supply caches and fortress building. |

Zelina, Zolin and the Expedition NPCs (Dannig, Gwennen, Rog, Tujen) are still in the game data, but the 1.0 guides
don't list them as hideout NPCs.

## Paid decorations

`data/poe2/decorations.json` marks whether vendors sell each piece. Pieces they don't sell are shop items, pets, or
earned rewards like Challenger trophies.

## Sources

- Game data: [repoe-fork/dat-export](https://github.com/repoe-fork/dat-export)
- File format: [gdoteof/poe2-hideout-editor](https://github.com/gdoteof/poe2-hideout-editor) (`docs/hideout-format.md`)
- NPCs: [PoE2 1.0 NPC guide](https://ninthskygames.com/en/poe2/guides/poe2-npc-guide),
  [PoE 2 hideout guide](https://pathofexile2guide.com/hideouts/)
- Portal spacing complaint: [forum thread](https://www.pathofexile.com/forum/view-thread/3662505)
