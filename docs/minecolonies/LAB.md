# US Military Base on two test servers and in the game (2026-12-24)

Real servers, same versions as the game server: Minecraft 1.21.1, NeoForge 21.1.268, MineColonies 1.1.1368, Structurize 1.0.832. Flat land; a
small test mod drives them from the console. After that a real game client with the same mods. Not covered by any of this: the pack together with the
other 300 or so mods of the server pack in one game, and the owner's own terrain (`INGAME-TEST.md`).

## What was run
| test | how | result |
|---|---|---|
| **Files and levels** (`scripts/minecolonies/labtest.py`) | all 340 files loaded by the mod, every building placed at level 1 and upgraded to the top on the same spot, turned and mirrored, read back block by block; hut type, level, corners, tags, racks, beds and furnaces as the mod registers them | 134 families; 11 had small findings, all fixed in the scripts |
| **Hired builders** | Warehouse, Barracks with four towers and Plantation built and upgraded by a builder from level 1 to 5, Simple Quarry and plantation fields too, material from the warehouse racks | 0 findings after the forklift fix below. They only ask for things that exist |
| **Mine** | a miner digs two levels, tunnel pieces of every kind | ladder and lamps stay |
| **Town, level 5** | 82 huts, 151 colonists, 1.5 days | happiness 9.9 of 10, nobody ill, 143 with a home, 53 of 72 workshop orders made and delivered |
| **Town, level 1** | 80 huts, 151 colonists, 1.5 days | nobody hurt or ill; 16 of 71 orders, because a level 1 Warehouse only takes 2 couriers |
| **Every way** | the mod's own path search from every building to every other (32,246 routes at levels 1 to 5), and inside each one from the hut block to every rack, bed, machine and tagged spot (8,011) | all found, each in one search; not reached are only fires on top of chimneys |
| **From all eight sides** | every hut at every level (262) reached from eight directions, with the mod's own search and its limits | all reached, 251 with the first search |
| **Guards** | 100,000 ticks at Barracks and towers of every level, on patrol and on the towers | nobody stuck or hurt |
| **Quiet hours** | the full towns at levels 1 and 5 at normal game speed and sped up, every "stuck" and every hurt person counted | nobody hurt, nobody teleported; only people standing still at their place who are sent for a few steps |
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
| Gatehouse 1 to 3 | the builder hung at the top of the ladder, nobody ever finished it | the climb was an even number of blocks high. People get off only in a tick that sees them just above the last rung, and on even climbs no tick does. Now there is a step at the foot |
| Guard towers, Barracks Tower 5, tower of Town Hall 5 | some hung at the top when they got on the ladder from the side | now one more rung, level with the upper floor: people walk off sideways |
| Fuel depot | the builder hung at the end of his own unfinished ladder | he had no place to stand near the last rungs, so the mod sent him up over the one still missing. Ladders nobody from the colony needs now have no lowest rung: the mod plans no way up, a player jumps on. Also at the radar station, water tower, control tower, supply ship, helipad of Hospital 5, tower of the rifle range and the training wall |
| Guard Tower 3 to 4 | with the tower turned a quarter the builder hung for good | the wall behind the ladder changes its colour, the builder takes the old wall away first, and the rungs on it fall off: a stump was left. Now the lowest rung goes first, so nobody gets on, and there are landings inside |
| Gatehouse 2 and 3 | the builder stood in front of the gate for good | he sets it row by row, two rows alone do not open yet, and wooden and iron rows do not open together. Now it is iron from level 2 on and goes in raised |
| Town Hall 3 to 5 | sometimes the builder jumped at a bookshelf without end | the mod takes a carpet for a floor one block higher and planned a way from the rug onto the shelf |
| 11 families | builders would replace the same blocks at every visit | walls beside stairs, note blocks, leaves and scarecrows saved in a state the game corrects |

## Not the pack's fault, and the same in every style pack
- **No menu in the Dining Hall = nobody eats**, and after a day the colony stands still. More such switches are in `INGAME-TEST.md`.
- Huts placed by command know their file name without the ending: `Error loading blueprint ... NoSuchFileException` in the log. For looking only.
- Guards stroll. The mod counts somebody who stands still a few blocks from the goal as stuck and sends them off for a few steps.
- Mirrored corner stairs may come out with the wrong corner (vanilla).
- Single holes in the lawn where tall grass or a sunflower stood one block lower. The mod takes two-high plants for solid ground and leaves them; then they break.
