# US Military Base: a MineColonies style pack

342 blueprints: 52 building types at every level, two oil stations with working machines, plus roads, fences, airfield pieces, fields, mine tunnels and quarry pits.
All designs are original, based on our own airbase schematic (`src/airport.py`). Do not copy layouts from the packs that ship with MineColonies.

**Status: version 5 (2026-12-25).** It is version 4 with two new buildings, `decorations/oil/oil_station` (24 x 24) and `decorations/oil/oil_station_slim` (8 x 24); the 340 other files are byte for byte the same.
On test servers both were built by hired builders, and people walked to every door, lever, sign and filling plate and back. On the complete server pack (all mods) both stood in all eight ways without a wrong block, started by themselves and went on after a normal stop and after a power cut; one station costs about 0.26 ms a tick.
Version 4 (2026-12-24, on the server since that evening) was version 3 with 22 changed files, so that nobody gets stuck at a gate or a door (rule 18): all 340 files were placed, upgraded and turned again, and hired builders built those 22 again;
everything else below was tested with version 3.
On three real test servers (same Minecraft, NeoForge and MineColonies versions, one of them with all 334 mods of the server pack) every file was placed, upgraded level by level, turned, mirrored and read back; hired builders built huts from level 1 to 5; a
town of 82 huts with 151 colonists lived for several days. In a real game client (those mods only) every building was looked at from outside and inside, and camp, town hall, builder and
the first upgrade were done by hand. Still open: the owner's own game with all its other mods, and their opinion. The steps are in the testing guide
(`docs/minecolonies/INGAME-TEST.md` in the repository, `Testing guide.txt` in the zip).

## Target
- Minecraft 1.21.1, NeoForge, MineColonies 1.1.1368, Structurize 1.0.832
- CurseForge pack "Create Ultimate Selection 2 _ Create Aeronautics  Create Addons & Aeronautics Addons", run on a G-Portal server
- Client instance: `%USERPROFILE%\curseforge\minecraft\Instances\<pack name>\`
- The oil stations also need Create 6.0.10, Create Diesel Generators 1.3.15, TFMG 1.2.0 and Mekanism 10.7.19, and the server script `oil_start.js` of the base kit (`kubejs/server_scripts/`).

## Install
- `python src/pack.py` writes `dist/US Military Base v<VERSION>.zip`: its folder `blueprints/` goes into the server or game folder as it is; the test town and the testing guide lie beside it.
- `dist/US Military Base/` is the finished pack. Copy that folder to `<server or game folder>/blueprints/US Military Base/` so `pack.json` sits directly inside it, then restart. The folder is read once at startup.
- On a server only the server needs it. It sends the pack to players when they join.
- In game: build tool, Switch Pack, heading "Local", US Military Base.
- `logs/latest.log` must say `Registered structure pack: US Military Base`.

## Commands (Python 3.11+, `pip install -r requirements.txt`)
```
python src/build.py                       build everything into build/blueprints
python src/build.py h_fund townhall       one module, one filter
python src/check.py [filter] [-v]         reachability, tight spots, beds, racks, light, floating blocks, levels lining up
python src/audit/all.py                   file format, upgrades, barracks towers
python src/machinecheck.py [filter] [-v]  working machines: every shaft turns, no gears fight, every pump finds both tanks, no open pipe end; every door, lever, sign and filling plate reached on foot
python src/pit_test.py                    quarry yard stacked on its pit, walked to the bottom
python src/modwalk.py military/           second walking test with the mod's own path rules
python src/between.py [filter]            half-built states: nothing that stops a builder in the middle of an upgrade, no falling lamp
python src/render.py out.png fundamentals/townhall5 military/barracks3
python src/pack.py                        icons, pack.json, dist folder and zip
python src/testtown.py [out.zip]          data pack that lays out every building along streets, by command
python src/preview.py                     preview.png
python src/mats.py fundamentals/builder1  material list
```
After any change: build, check (0 problems), between (0 places), audit (all PASS), look at a render, raise `VERSION` in `src/pack.py`, pack. Players only download again when the version differs.
In the repository there are more tools in `scripts/minecolonies/`: a second checker (`validate.py`), level pictures (`strip.py`), the site list
(`manifest.py`) and the test server (`labtest.py`).
Never edit `.blueprint` files by hand. Change the module and rebuild.

## Source map (`src/`)
- `engine.py` writes blueprints (class `BP`: put, box, shell, pad, tag, hut, deco, frame, save). `connect.py` sets how fences, bars, panes, walls, stairs, leaves and note blocks join, exactly as the game does; never write such states by hand. `shapes.py` has material tiers `M(level)`, hangar, gable and flat shells, furniture rows and props.
- `h_fund` core huts, `h_craft` storage, metal and stone, `h_craft2` workshops, `h_agri` farms, `h_mil` military, `h_misc` school, lab and mystic, `h_quarry` quarries, `h_deco` everything that is not a hut.
- `data/` holds block state tables. `iso.py` is the preview renderer.
- Coordinates: x west to east, z front (north, road side) to back, y=0 ground layer, y=1 where feet stand.
- `h_oil` the oil stations; `machines.py` their parts (pipes, pumps, shafts, tanks, pumpjack, tower, engine, flare, start of a long pipe) with the reason beside each part; `data/machine_blocks.json` the blocks of those mods as the running game knows them.

## Rules that keep upgrades working
1. Lot size, hut block position and hut facing are the same on every level of a hut.
2. A rack placed at one level stays in the same spot at all later levels.
3. Lots are multiples of 8. Roads are 8 wide.
4. Doors are wooden and 1x2. Every bed, rack, furnace, seat and tagged spot must be reachable on foot.
5. No walkable indoor spot at light 0. No floating blocks.
6. Sand and gravel only on a solid full block: everywhere else the builder puts stone below, which crushed the lamp of the mine tunnel underneath.
   Mine levels are 4 blocks apart and the pieces 5 high, so the ceiling layer of a tunnel is the floor layer of the level above.
7. The Warehouse keeps one free floor cell, 2 blocks in front of the hut block (yellow and black frame), at every level: the hatch for a storage
   network, cable up through the cell and the one below it, link block on top. All of it is `structurize:blocksubstitution`, so upgrades leave what stands
   there. Next to it, right under the floor, builders put earth.
8. A body is 0.6 wide and 1.8 high, and the mod's path search does not look closely: it takes closed trapdoors for open space. So no closed trapdoor
   over a spot somebody could stand on (use a slab), and no hanging lamp right in front of a seat. A forklift with a trapdoor roof kept a
   builder from ever finishing Warehouse 5. `check.py` refuses both.
9. A wall that closes all the way round needs a gate on two opposite sides. The mod stops searching for a way after about 1,000 to 8,000 spots, then
   sends people to the nearest point outside the wall and they stand there. Barracks 4 and 5 had only the front gate; now there is a back gate.
10. One of the four spots right beside the hut block stays free, at every level (`check.py` refuses otherwise).
11. Where people from the colony go up, build a winding stair (`winding()`, a shaft of 2 x 2), not a ladder. Whoever hangs at the end of a ladder hangs there
    for good, the mod never frees a builder. Ladders stopped hired builders in Guard Tower 3 to 5, the Barracks Towers, the Gatehouse and the cab of
    Town Hall 5; those have stairs now. For the ladders that are left, `check.py` refuses all of these:
    - Nobody from the colony has to go up? Leave out the lowest rung (`jumpladder()`). The mod plans no way up there, a player jumps on. Keep everything
      one block high, such as a barrel, away from the foot: from there the mod does send people on.
    - People go up? Then at most 4 blocks from one floor or landing to the next. Else the builder has no place to stand near the last rungs, and the
      mod sends him up over the rung that is still missing. That stopped the Fuel Depot.
    - They rise 0.12 a tick and get off only in a tick that sees them 0 to 0.1 above the last rung. So the top rung stands an odd number of blocks above
      the floor. Does not fit? Set one more rung level with the upper floor and a block behind it (`climb(..., post=)`): from there they walk off sideways
      at any height. An even climb kept the first Gatehouse 1 from ever being finished.
    - The wall behind the ladder changes from one level to the next? Then behind every rung or behind none. The builder takes the old wall away first and
      the rungs on it drop. If a piece of the ladder stays, he walks onto it, from below or from an upper floor, and hangs.
    `check.py` does not see this one, the lab does (`lab/tests/tops.py` and `dry.py`): the top of a wall or post right beside the ladder, one block above the
    last rung. If the builder has to set a block near it, he goes there over the end of the ladder.
12. A gate keeps its place and its kind, wood or iron, at every level, and it goes into the blueprint raised (`portcullis()`). The builder sets it row by
    row. One or two rows never open, from three on they do, and rows of two kinds do not open together. The path search takes every gate for open, so he
    stands in front of it for good. A raised gate drops by itself when something beside it changes (`check.py` refuses both).
13. No carpet right beside something two blocks high that can be climbed from another side, such as a shelf with a barrel next to it. The mod takes
    the carpet for a floor one block higher and jumps at the shelf for ever. Town Hall 3 to 5 had it (`check.py` refuses it).
14. An upgrade goes through states that no finished level shows: solid blocks from the bottom up (beds, slabs, stairs and racks too), then the old rest is
    cleared from the top down, then doors, lamps, carpets and ladders. So for a while new blocks stand among old ones, and two things stop a builder for good:
    - A new bed, slab, stair or seat right beside a spot where a lamp of the old level hangs two blocks above the floor. He steps off the low block, his head
      meets the lamp, his feet stay on the edge. It stopped a hired builder in Barracks Tower 2 to 3. Hang lamps where no later level puts such a block beside.
    - A slab in front of a block one block higher, such as a new roof edge before the old ridge: 1.5 up, a body jumps 1.25. It stopped people on the roof of
      Town Hall 2 to 3. Use whole blocks there.
    `between.py` finds both. A third one it does not see, the lab does: a builder on top of a wall or tank he is just raising goes away for material and
    comes back over a bed or slab beside it, again 1.5 up. So no bed right beside an outer wall (a locker there), and whole blocks round a tank.
15. The server pack has the mod Amendments: a hanging lamp that loses its hold falls, and from more than 2.4 blocks it sets a fire where it lands. In an upgrade
    that happens in two ways, with a hired builder as well as with a paste, and `between.py` finds both (FIRE):
    - The old rest is cleared from the top down, so the block above an old lamp goes first. Put a solid block of the next level in the lamp's place, or hang the
      lamp on a chain two blocks above whatever stands below.
    - A block that is swapped for another kind is gone for a moment. So the block above a lamp stays the same kind at every level: `hang()` sets a plate of
      stone bricks there, in a quonset the lamps hang beside the ribs under the skin, and no skylight comes where the level before has a lamp.
16. A ladder that colonists climb every day has walls on both sides (Miner pit). Beside a free one they slide off now and then: a minute instead of ten seconds.
17. The server pack has the mod HopoBetterMineshaft, which makes chains climbable, and colonists climb whatever can be climbed once the colony has researched
    vines. They can get caught at the end of a loose chain. So chains only where nobody gets at them; ropes and nets within reach are iron bars. `check.py` walks every
    building a second time with chains that can be climbed and refuses such places.
18. No second door or fence gate within reach of somebody who waits in front of a shut one. The mod opens only one of those he can reach at a time, by chance (reach is
    2.24 blocks to the nearest corner of the cell). A gate on its own opens within 6 seconds. With a second one in reach it took up to 33, and after 6 the mod
    skips a step of his way: he slides off beside the gate and can stand there until he goes to bed. It stopped a hired builder at the Beekeeper in 9 of 70 upgrades. So:
    - A fence gate with another gate or door in reach has a full block at both ends. The other leaf of a double gate counts as well. A fence on top of the block
      keeps the animals in. `gateway()` and `backgate()` in `h_agri.py` build it that way.
    - Two doors in one line have at least 3 free cells between them, and so have a door and a gate on the side where its leaf hangs. Blocks beside a door do not
      help: he waits in front of the wall, not in it. The two leaves of a double door are fine.
    `check.py` refuses both, however the building is turned. Its one exception is measured: the two doors at a right angle in the Stable, 3,702 walks, nobody stuck.
19. Working machines (`machines.py`, checked by `machinecheck.py`). All of this was measured on a server:
    - A building can be turned and mirrored, so no block data may name a direction. `pumpjack_bearing_b` does not turn with a building: there are two at the tail of the beam, one along it and one across it, each with its own crank.
    - Pipes are TFMG pipes with `Locked`, so they keep the openings of the file. A plain Create pipe opens its far end by itself and spills.
    - A Create pump gives nothing to a Mekanism pipe and gets nothing out of one. There is always a small tank between them, and the first Mekanism pipe pulls (`connection` 2 on all six sides).
    - The engine drinks through one pulling Mekanism pipe out of a tank above it, never through a pump it has to turn itself: a hired builder sets the tank long after the engine has burnt its first bucket, and then nothing would ever turn again.
    - Start fluid never in the top layer of a tank: the last block would stay a tank of its own.
    - The levels of the tower stand in the file as freshly set blocks; the mod sets the rims itself. A comparison with the file always shows these 27 cells and the 22 cells of the moving beam.
    - The refinery stops when ONE product has no room. So each tank has a flare that burns what does not fit. When both are nearly full nothing is burnt and the plant rests until somebody takes fuel.

## What the mod needs (read from its source)
- File: gzipped NBT, `blocks` is an int array in y, z, x order with two ids per int (first in the high 16 bits), palette id 0 is air, anchor in `optional_data.structurize.primary_offset`.
- Beds per level: residence, hospital, archery, combat academy, barracks tower, stable. Tavern always 4.
- Real `furnace` blocks per level: baker, cook, kitchen, smeltery, stone smeltery, glassblower.
- Archery: `target` blocks plus `work` tags. No glowstone in that lot, the mod reads it as a firing spot.
- Alchemist: no `work` tags. This worker walks to the hut block and to the tag in turns, so no potion is ever finished (`check.py` refuses them).
- Combat academy dummies: carved pumpkin on a hay block.
- Barracks: tower huts at the corners load `military/barrackstower`. Rotating is fine, mirroring puts them one block off.
- Gatehouse: at least 2 `knight`, 2 `archer` and the `gate` tags (3 from level 2). Miner: `ladder` and `cobble` tags. Netherworker: `portal` tag on the frame.
- Quarry: `<name>shaft1.blueprint` in the same folder hangs two blocks below the hut block and shares its footprint.
- Supplies must be `decorations/supplies/supplycamp` and `supplyship`.

## The oil stations, for players
- Nothing has to be done after a paste or after a builder has finished: with `oil_start.js` the pumpjack starts by itself. Without the script: right-click its big bearing with an empty hand (a second click stops it), and the gasoline flare does not burn.
- The well needs oil below it. An operator can make the spot endless: stand in the middle of the well's chunk and type `/cdg oil set infinity`.
- Fill a bucket: put it on the plate below a spout, wait about four seconds, take it off with an empty hand. A pipe or a truck's pump can begin at the tank beside the spout.
- Big station only: the two big levers at the pump house, up = that fuel goes into the underground pipe, down = it stops. The pipes begin right in front of the building, two blocks below the ground.
- The lever with the sign STOP beside the engine: pulled = the engine and all pumps stop, back = everything goes on.
- Diesel leaves the station only above 60 buckets and stops below 30: that, and 64 buckets in the engine's own tank, stay for the station itself.
- With nobody near the pumpjack stands still (it is a moving thing) unless its land is kept loaded; nothing is lost.

## Known limits
- The Stable hut has no recipe in MineColonies 1.1.1368. Get it from creative.
- Colonists can step off a few high ledges (crusher roofs, tower parapets). The mod avoids long drops, so this should be rare.
- The sea pickle field needs live brain coral blocks.
- The Dining Hall needs a menu ticked by the player. Without it nobody eats and after a day the colony stands still. Same in every style pack.
- Oil stations: 1 bedrock lies under the well and has no survival source. When a builder asks for it, an operator types `/give @s minecraft:bedrock`, opens the builder's hut and presses + beside Bedrock on the page with the material list.

## Test in this order (creative copy of the world, never the live one first; details in the testing guide)
1. Pack shows up under Local with its icon and nine category icons.
2. Place the supply camp, then the Town Hall and a Builder. Let the builder finish level 1 and upgrade to 2.
3. Paste level 5 of each hut and look for missing blocks, wrong facings, floating pieces and dark rooms.
4. Barracks 1 to 5 with its towers. Archery and Combat Academy with a guard training.
5. Miner tunnels, simple quarry pit, a farm field, one plantation field.
6. Search `latest.log` for `structurize`, `minecolonies`, `Couldn't find structure`, `ERROR`.
