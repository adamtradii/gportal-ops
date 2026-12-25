# The power station: machine hall, wind turbines and sun panels on the hilltop, two elevators

**State (2026-12-25, 8:01 AM Pacific, 16:01 UTC): the files are on the server (third upload of the day, read back identical); nobody has typed the line yet.** The pack is `pack/datapacks/power_pack.zip`, sha256 `0675658412404407d650f69d862f27389df5df9fabe0ed7ce610ab64e0e38ba7` ("pack 9ea02a165c" in its messages).
The server script `oil_start.js` (sha256 `aaa908ca42ea...`) has to be there with it: it hangs the cabins of both elevators on their ropes. With an older script the pack says so, and nothing breaks.
The pack does nothing until an operator types a command. Never edit the zip: `scripts/power/power_pack.py` writes it; tests: `python3 scripts/test_power_pack.py` (green, half a minute).
The pack before it ("8dbda4b3b5") lay there from 6:12 to 8:01 AM and was never started. It is the same station, block for block; this one also looks after the two cables that station and factory share. All numbers are **measured** on the lab farm (complete server pack, the owner's land) unless it says *read in the code*, *calculated* or *guess*.

## What the owner wants
- "Also design a mekanism generator station" (2026-12-25, 2:16 AM Pacific). To the question how big: "Option A" (2:20 AM) = power for a full set of Mekanism machines: ore line, infuser, crusher, enrichment, digital miner, charging.
- To the first picture: "Sync to storage in game and also elevators to various places", then "After that, approve no new backup" (2:40 AM). So the hall hangs on their storage network, and two elevators belong to the station.
- "Can you build scaffolding and walk ways in so I can access everything" (2:33 AM) counts here too: every machine can be reached on foot.

## What stands where
| what | where |
|---|---|
| machine hall (it stood empty before) | x -1264 to -1241, z 4783 to 4828, floor y 68. South half: the station. North half: room for the owner's machines |
| five sockets | wall z 4783, signs SOCKET 1 to 5 at x -1256, -1253, -1250, -1247, -1244: put a machine on the yellow block, front to you. The box on top of it: choose what the machine gets out of the storage; what it makes goes back by itself. 6,200 FE a tick come out of one socket |
| charge pad | -1242 69 4784: stand on it, it charges what you carry |
| battery | induction matrix 7 x 7 x 7, x -1262 to -1256, y 70 to 76, z 4811 to 4817. Fifteen lamps beside it, x -1264, y 70, z 4801 to 4815: the more burn, the fuller it is |
| main switch of the sockets | -1257 71 4809, handle down = no power in the socket wall |
| gas stop | -1251 72 4811, handle down = the generators get no gas |
| bamboo house | x -1246 to -1240, z 4802 to 4824: 40 stalks, cut by themselves every 5 minutes |
| gas line, all at x -1250, y 70 | crusher z 4804, gas maker z 4805, water splitter z 4806, pump z 4808, gas tank z 4810, four gas generators z 4812 to 4818 |
| by-product (substrate) | a drawer at -1250 69 4805, seen in the storage network |
| hilltop | ten wind turbines x -1245 to -1239, z 4852 to 4876, floor y 107; ten sun panels x -1245 to -1240, z 4886 to 4902, two terraces |
| elevator to the turbines | x -1247 to -1243, z 4843 to 4847, behind the hall; stops y 69 and 108; doors east; 8.8 s |
| ladder way beside it | x -1246 to -1243, z 4837 to 4841, closed and lit |
| elevator from the Great Hall to the hilltop | x -1248 to -1244, z 4938 to 4942, in the south-east corner of the hall; stops y 69 and 100; doors west; 7.2 s. On the hill a bridge to the path. An empty decoration barrel, a lantern, some blocks of the vault and six of the stair tower's roof edge gave way to it |
| cables to the storage | through the cable passage to the energy cube (-1274 68 4876) and the storage controller. Two of them, -1274 67 4876 and -1273 68 4876, are cables of the factory too: whoever comes first sets them |
| land that stays awake | none on purpose: see "How it runs" |

## Numbers
| | FE a tick |
|---|---|
| needed by a full set of machines, storage and factory (*calculated from the settings*) | 6,200 |
| wind, day and night, rain too | 740 |
| sun at noon | 1,064 |
| wind and sun, mean of a whole day, after the station's own use | 1,146 |
| everything with gas, a whole day | about 12,000 (11,900 over 48,000 ticks with a restart; up to 14,050 while stored gas burns too) |

- A full battery carries 6,200 FE a tick through a rainy night for 7.9 hours, with the wind only. At 7 % the sockets are cut off so that storage and station go on; they come back by themselves.
- Starts from nothing: battery 0, night, rain, no gas: it runs by itself, the first bamboo is cut after 5 minutes. Bamboo is the narrow place: more stalks = more power.
- The server's tick time: 0.4 ms more. The elevators: 0.5 to 0.9 ms each, too little to measure well.

## Commands
Type them as an operator, in the game, in the normal world; not in the machine hall, not on the hilltop at x -1248 to -1236 and not on the elevator's place in the Great Hall.
The order after an upload: `fuel:start`, `fuel:dock`, `oil:start`, `factory:start`, **`power:start`**, `turbolift:start` last; then `/save-all flush`. The station also works without the factory.

| command | what it does |
|---|---|
| `/function power:start` | looks at every place first, builds hall, ladder way, hilltop and both elevators, each cabin makes one ride by itself, then it compares all 8,103 places and asks the battery. 37 to 41 seconds, longest tick 70 to 250 ms, twice about 300 to 340 (the first Mekanism cables after a server start) |
| the same line again | "All is there. Nothing to do." after 3.4 seconds, or puts back what is missing. **Type it once after every `/function factory:undo`**: that takes the two shared cables along, and without them the station does not feed the storage. Then it says "Blocks of the power station that are missing: 2" and sets them, 14.7 seconds |
| `/function power:look` | brings the player to the next of eight places |
| `/function power:undo` | asks first; typed again within a minute it takes the station away and puts hall and hill back as they were. 14 seconds, longest tick 130 to 240 ms. The energy in the battery, bamboo, gas and by-product are lost; blocks and machines of the owner stay, also the two shared cables when the factory stands |
| `/function power:stop` | only for emergencies |

## Messages, and what to do
| message | what to do |
|---|---|
| `Done. The power station runs. Self-check passed: all 8103 places are as planned, the battery answers.` | `/save-all flush` |
| `Something that is not from me stands at x y z.` then `STOPPED, nothing was changed` | take it away, type the line again |
| `a vehicle stands in the machine hall or on the hilltop where I build` | drive it away, type the line again |
| `Somebody stands where I work.` | step out, it goes on by itself |
| the server stopped or lost power in the middle | type the same line again (the undo: twice). Sometimes it goes on by itself, then it says `Already at work` |
| `PROBLEM: a lift does not hang on its rope.` | `oil_start.js` on the server is missing or too old. Then type the line again |
| `PROBLEM: the battery does not answer (its first lamp is dark).` or `PROBLEM: 3 places ...` | type the line again; if it comes a second time, send it to Claude |
| `Places with something of yours that I left alone: 2.` (after the undo) | nothing, they are named above |

## How it runs, and why
- **Bamboo, gas, power:** bamboo becomes bio fuel, with water and hydrogen it becomes ethylene, the gas generators burn it only when the battery has room. 1 bamboo = 2.82 MJ (*read in the code*).
- **Nobody near:** the colony keeps hall, hilltop and storage awake for 17 to 22 minutes after the last player has left, then all of it sleeps, makers and users alike, and the charge is still there afterwards. So no chunk loader is needed.
- **Two sources on one cube:** the factory's six small heat generators alone still fill the cube; nothing flows back into the station; both together fill it at once.
- **Output ports** of the battery need their setting in the block data (`active_state:1b`); the block state alone gives nothing. The battery's one cell is set last, otherwise the lamps stay dark until the charge changes.

## How it works, for whoever changes it
- `station.py` holds the plan of hall and hilltop and writes the list of blocks; `scripts/factory/lifts.py` writes both elevators (same cabin and rules as the factory's); `power_pack.py` turns them into about 420 command files, with the same frame as the factory (`docs/airbase/FACTORY.md`, "How it works").
- Grass and dirt count as the same ground everywhere, because the game changes one into the other; leaves that hang on a tree which had to go are put back by the undo.
- The elevators' cabins have markers of their own, so that the undo of one pack never takes the cabin of another.
- `oldland.json` holds the 21,134 places (and 679 heights of the ground) that the generator reads, from the copy of the world of 2026-12-24, 10:12 PM Pacific. No other land is in it.

## How to change it, and how to test it
1. Change `station.py` or `lifts.py`, then `python3 scripts/power/power_pack.py /tmp/new.zip`; places that are not on record: `OLD_LAND=<copy of the world> ... --record` (only new places are read, a copy of today's world will do).
2. Offline: `python3 scripts/power/play_power.py /tmp/new.zip` (1.5 minutes; parts by name: build changed before inside stop powercut lifts typed factory; `OLDER=<older zip> ... older` plays the exchange of the pack). It prints one line for each question.
3. Lab farm (`docs/minecolonies/LAB.md`; branch `lab-farm`, `lab/farm/sender/GUIDE.md`): start twice, undo, power cuts, two nights, a black start, the loads at a socket, a walk to every part. The hall must stay free of monsters: ask the game for every place.
   The drivers are kept as commits on the branch `lab-farm` (how to get them: FACTORY.md, same point): black start and loads 1d7eeed, day and night, tick time d5d5b49, walk fcc57a1, two nights bf7abc2, power cuts 0662df6 and 008289c, elevators f5cbf6a (turbines) and f0d21a4 (hilltop); with the factory in every order 6aa69eb and 193cea1.
4. The round before an upload: `scripts/release_round/round.py` (as in FACTORY.md). It counts the burning lamps at every look.
5. New sha256 into `scripts/test_power_pack.py`, then `python3 scripts/base_kit.py add --replace pack/datapacks/power_pack.zip`.

## What was tested
| test | result |
|---|---|
| build, typed again, undo, built and undone a second time | 8,103 of 8,103 places; after the undo 0 different but the two cables that belong to the factory |
| power cuts at 9, 13, 17, 26 seconds after the start line, right after the end, after a save, and 4 to 11 seconds after the undo; two clean stops | typed again: finished, or everything back |
| two nights with monsters, nobody near, a restart | the game asked for 5,176 places: no monster can appear; colony 25 of 25, battery and lamps go on |
| on foot | 50 of 50 parts reached, 474 blocks of way, no jump; the turbolift's cabins beside it block nothing (*calculated*) |
| elevators | 38 rides each on the farm and 9 with a real game client, 0 bad; restart, power cut, motor taken away in mid-ride; colonists and animals in the door unhurt |
| the factory comes and goes while the station stands: station first or factory first, both undo lines in both orders, a station of the pack before and then this one | not one block of the station changes; the two cables come back, and the owner's energy cube fills from 113 to 256 MJ (full) in 12 seconds by the station alone; nothing is set twice; at the end 0 places different |
| power cut and clean stop with these bytes: in the build, right after the two cables were set again, in the undo | typed again: finished, or everything back |
| the release rounds of the second and the third upload (all packs together) | PASS: evening, evening on free land, day of the colony, two power cuts 20 seconds after this line, undo |

## Known and still open
1. Between the two terraces of the sun panels (about x -1240, y 104, z 4881) the open cable niche shows earth at its sides. Only looks.
2. The sockets rely on the sides that the mod gives a machine when a player sets it: in at the top, out on the right. A machine that is set by a command has no sides at all.
3. Not tried: a full set of real machines for hours. In the tests heaters drew the power, and one smelter worked at a socket (32 raw iron in, 32 ingots back in the storage).
