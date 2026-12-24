# US Military Base on three test servers and in the game (2026-12-24)

Real servers, same versions as the game server: Minecraft 1.21.1, NeoForge 21.1.268, MineColonies 1.1.1368, Structurize 1.0.832. Flat land; a
small test mod drives them from the console. Two of them have MineColonies and its libraries only, the third has all 334 mods of the server pack 13.9.0.
After that a real game client with MineColonies only. Not covered by any of this: the owner's own game with its client mods, and their own terrain
(`INGAME-TEST.md`).

## What was run
| test | how | result |
|---|---|---|
| **Files and levels** (`scripts/minecolonies/labtest.py`) | all 340 files loaded by the mod, every building placed at level 1 and upgraded to the top on the same spot, turned and mirrored, read back block by block; hut type, level, corners, tags, racks, beds and furnaces as the mod registers them | 134 families; 11 had small findings, all fixed in the scripts |
| **Hired builders** | every hut from level 1 to 5 and every road, wall and airfield piece, built by colonists and compared block by block after each level; Guard Tower in all eight directions, Gatehouse in five, Barracks with its four towers in four, Town Hall in three | 923 levels built in all, 26 repairs after a raid, and one doubtful upgrade 256 times more. Early rounds stopped builders for good at ladders, gates, beds and lamps; every such place was changed and built again (next table). In the last rounds nothing was missing. 328 of the 340 files were built this way and compared, nothing wrong, 327 of them in exactly the form of version 3 (the medium quarry's first file differs in the kind of some full blocks); the 22 that version 4 changed were built again, see "A new version". The other 12 are no builder's job (supply camp and ship, mine tunnels, quarry pits) |
| **Every half-built state** | every upgrade layer by layer in all eight directions: from every place somebody can stand at that moment, the mod's own path search to wherever the builder has to go next; doubtful ways walked by a real colonist | 5,727 runs (one level in one direction), 2.5 million blocks, 3.3 million searches, 6,814 doubtful ways walked; the last 1,023 of them with version 3 found nothing new. The six families that version 4 changed, again: 384 runs, 770 doubtful ways walked, nobody hangs. What is left: see "What is left" |
| **Gates and doors** | the finished buildings, a colonist sent through every fence gate and many doors in both directions, to every place near behind them, with the pause the mod makes before it opens one | more than 11,000 walks with version 3: where two gates or doors lay within reach of each other, now and then somebody was left standing beside them until the evening. Version 4 cures that: 9,408 walks through every gate and every door of the 22 files it changed, nobody left standing |
| **A new version while the buildings of the old one stand** (`lab/tests/newversion.py`) | the 22 changed files stand as in version 3, then the pack is exchanged under the same name as an upload does; a hired builder gets *Repair*, then *Upgrade*; compared with version 4 block by block | 21 repairs, one piece asked for again at the same place, 16 upgrades: all finished, no block wrong. 12 of the files again on the complete server pack (334 mods): 12 repairs and 9 upgrades, all finished, nothing missing; one fence of the Cowhand's Hut joins the cauldron beside it there (mod Amendments, `connect_to_fences = true`, looks only; the same two blocks stand in version 3). What stands stays as it is until somebody presses *Repair* or *Upgrade* |
| **Mines and quarries** | a miner digs two levels with tunnel pieces of every kind; two Quarriers dig both pits down to the bottom | ladders, lamps and floors stay, nobody falls |
| **Town, level 5** | 82 huts, 151 colonists, 1.5 days | happiness 9.9 of 10, nobody ill, 143 with a home, 53 of 72 workshop orders made and delivered |
| **Town, level 1** | 80 huts, 151 colonists, 1.5 days | nobody hurt or ill; 16 of 71 orders, because a level 1 Warehouse only takes 2 couriers |
| **Every way** | the mod's own path search from every building to every other (32,246 routes at levels 1 to 5), and inside each one from the hut block to every rack, bed, machine and tagged spot (8,011) | all found, each in one search; not reached are only fires on top of chimneys |
| **From all eight sides** | every hut at every level (262) reached from eight directions, with the mod's own search and its limits | all reached, 251 with the first search |
| **Guards** | 100,000 ticks at Barracks and towers of every level, on patrol and on the towers | nobody stuck or hurt |
| **Quiet hours** | the full towns at levels 1 and 5 at normal game speed and sped up, every "stuck" and every hurt person counted | nobody hurt, nobody teleported; only people standing still at their place who are sent for a few steps |
| **Complete server pack** | all 334 mods at once: every file placed, upgraded, turned and read back; the town at level 5 with 151 people for half a day; hired builders | all 340 files load, nothing missing, no fire. In 5 of the 134 families a fence, bar or wall joins a neighbour that it leaves alone without the mod Amendments (looks only). 6,642 of 6,642 ways found, happiness 9.9, nobody hurt or stuck. Builders: 22 levels (Gatehouse 1 to 3, Residence and Hospital 1 to 5, School, Library and Florist 1 to 3), all finished, nothing missing |
| **Storage network** | the same town with Refined Storage and the two addon mods, a network under the hatch of the Warehouse | couriers fetch from it, it crafts what is missing, the colony stores into it; also with a Warehouse that stood before the addons came: `R3-compat-addons.md` section 11 |
| **In the game** | a real client, single player: pack list, icons, preview; all 53 huts at level 5 from the front, the back and inside; the complete airbase by day and night; steps 1 and 2 of the guide by hand on natural land, a river across the lot included | no errors in the log, nothing missing or floating; the guide had five unclear spots, corrected |
| **Does a body fit** | every step of those routes checked with the real block shapes for a person 0.6 wide and 1.8 high who jumps 1.25 | three seats with a lamp in front, fixed |

## Faults it found, all fixed in the scripts
| where | what happened | cause |
|---|---|---|
| Warehouse 4 and 5 | the builder never finished level 5, people got stuck | the forklift had closed trapdoors as a roof. The mod's path search takes them for open space, a body does not fit below |
| Alchemist | no potion was ever finished | two `work` tags: this worker then walks between hut block and tag without end |
| Miner | the miner kept falling down the shaft | open shaft; now a floor with a manhole and a rail |
| Mine tunnels | the lamp of a tunnel vanished when the level below was dug | gravel in the floor: builders put stone under it, and that is the ceiling of the tunnel below |
| Residence 2, 4, 5 | no way onto one seat | a lamp hung right in front of it at head height |
| Barracks 4 and 5 | guards coming from behind stood outside the wall until the mod teleported them (10 of 20 tries) | four towers and walls close the ring, the only gate was in front, and the mod gives up its search before it has gone round. Now there is a back gate: 20 of 20 arrive |
| Cowhand's Hut 3 to 5 | the worker needed several searches to get to the hut block | a cauldron filled the last free spot beside it |
| Gatehouse 1 to 3 | the builder hung at the top of the ladder, nobody ever finished it | the climb was an even number of blocks high. People get off only in a tick that sees them just above the last rung, and on even climbs no tick does. A step at the foot cured that but not every direction; now the guard rooms have winding stairs too |
| Guard Tower 3 to 5, Barracks Towers, cab of Town Hall 5 | in some directions the builder hung on the ladder during an upgrade, for good | an upgrade that changes part of the wall behind a ladder leaves a piece of the ladder hanging, and the top of a wall right beside its end sends the builder over the end. After three cures that did not hold in every direction these places have a winding stair. A stair has no such spot and is set from the bottom up |
| Fuel depot | the builder hung at the end of his own unfinished ladder | he had no place to stand near the last rungs, so the mod sent him up over the one still missing. Ladders nobody from the colony needs now have no lowest rung: the mod plans no way up, a player jumps on. Also at the radar station, water tower, control tower, supply ship, helipad of Hospital 5, tower of the rifle range and the training wall |
| Gatehouse 2 and 3 | the builder stood in front of the gate for good | he sets it row by row, two rows alone do not open yet, and wooden and iron rows do not open together. Now it is iron from level 2 on and goes in raised |
| Town Hall 3 to 5 | sometimes the builder jumped at a bookshelf without end | the mod takes a carpet for a floor one block higher and planned a way from the rug onto the shelf |
| Barracks Tower 3 | a hired builder hung on the edge of a bed, for good, halfway through the upgrade from level 2 | his head met a lamp of the old level that hung beside the new bed. It is gone a minute later, but he never got that far. Lamps moved; also at the Stable and Residence 3 |
| Town Hall 3 | halfway through the upgrade from level 2 people on the roof could not get back up to their place | the new roof edge was half a block high, right in front of the old ridge: 1.5 blocks up, a body jumps 1.25. Now whole blocks; the same at the Cowhand's Hut, Sawmill and Alchemist. The new check `src/between.py` walks through all half-built states of the 206 upgrades and finds such places |
| 59 of the 206 upgrades | **only on the complete server pack:** a lamp fell from the ceiling and set the room on fire, 117 lamps in all | the mod Amendments lets a hanging lamp fall when its support goes, and a block that is swapped for another kind is gone for a moment. The block above a lamp now stays the same at every level, and `src/between.py` finds such lamps |
| School swings, fishing nets | **only on the complete server pack:** colonists could climb the chains and get caught at their end (found by the script check, nobody was seen hanging there) | the mod HopoBetterMineshaft makes chains climbable, and colonists climb once vines are researched. Now iron bars |
| Alchemist, Stable, Combat Academy 1 | a builder on top of the tank or wall he was raising went away for material and could not get back up | a slab or a bed right beside it: 1.5 blocks up. Whole blocks and a locker there now |
| Miner | now and then the miner slid off the ladder and needed a minute instead of ten seconds | the ladder stood free. Now it has walls on both sides |
| Beekeeper, Rabbit Hutch and Stable, Cowhand's Hut 3 to 5, Tavern, control tower | now and then a builder or colonist stood beside a fence gate or a door until the evening. Worst at the gate of the bees: 9 of 70 upgrades from level 3 to 4 | two gates or doors close together. The mod opens one of them at a time, by chance, and after 6 seconds it skips a step of his way, so he slides off beside the gate. Now such a gate has a full block at both ends, the two bedroom doors of the Tavern are not opposite each other any more, and the control tower has one door instead of two. After that 7,936 walks through the gates and doors of 9 of these 22 files, and 40 levels built by hired builders: nobody stuck. `src/check.py` finds such places |
| 11 families | builders would replace the same blocks at every visit | walls beside stairs, note blocks, leaves and scarecrows saved in a state the game corrects |

## What is left
Two places where a hired builder can stand still for good. Both are rare, the cause is the mod, and the way out is the hut window, *Recall Worker*:
- **Gatehouse 2**, while the iron gate goes in row by row: if he comes back from outside in exactly that moment, he waits in front of the lower half. Seen in one of eight directions in the
  dry run; hired builders finished it every time.
- **Courier's Hut 1**, the way back into the pit under the hut block while its first three blocks are set: one of eight directions.

And one that only costs time, in any building of any pack: a builder works from the top of the wall he is raising, goes away for material and finds no way back up.
He then stands beside the wall until the mod puts him back in his place, mostly after 1 to 2.5 minutes, after 3.5 at the latest (583 such walks, all arrived but one, and
that one was a fault of the lab). No reason to worry, nothing to do. Counted for comparison, every fourth block, one direction: in 8 % of the ways in our whole pack, 268 of 341 levels
have none; in the same 14 buildings 18 % in ours, 12 % in "Medieval Oak", a pack that ships with the mod. A builder is hardly slower for it (34.6 ticks a block in the levels with
the most of them, 31.7 in those with none).

Not covered by any test here: looks and light in the player's own game, raids and monsters in the middle of a build, hills and water (all ground in the lab is flat), a server
restart in the middle of a build, a neighbour building right at the edge of the lot. In the lab the builder gets every material at once, in the game he waits for it.

## Not the pack's fault, and the same in every style pack
- **No menu in the Dining Hall = nobody eats**, and after a day the colony stands still. More such switches are in `INGAME-TEST.md`.
- Huts placed by command know their file name without the ending: `Error loading blueprint ... NoSuchFileException` in the log. For looking only.
- **Do not mirror the Barracks** (turning is fine). The mod never mirrors a building inside a building, so in a mirrored Barracks all four towers stand one block off along the wall. A hired builder
  finished every level that way, it only looks wrong at the corners. Most packs that ship with the mod have the same, by 1 to 5 blocks.
- Guards stroll. The mod counts somebody who stands still a few blocks from the goal as stuck and sends them off for a few steps.
- Mirrored corner stairs may come out with the wrong corner (vanilla).
- Single holes in the lawn where tall grass or a sunflower stood one block lower. The mod takes two-high plants for solid ground and leaves them; then they break.
