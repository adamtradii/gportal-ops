# The underground factory below the Great Hall: machines, elevator, storage line, line to the fuel towers

**State (2026-12-25, 8:01 AM Pacific, 16:01 UTC): the files are on the server since 6:12 AM (the third upload left them as they are); nobody has typed the line yet.** The pack is `pack/datapacks/factory_pack.zip`, sha256 `47d78d66510a4e513a3cb58462a24517fccb9dd25bb4d46d8583a774c8e6455e`
("pack 13df5ef34f" in its messages). The server script `oil_start.js` (sha256 `aaa908ca42ea...`) belongs to it: it hangs the elevator's cabin on its rope. A first version (`e270715b...`, "pack d393a7d070") lay there from 4:35 AM on while the server was off.
The pack does nothing until an operator types a command. Never edit the zip: `scripts/factory/factory_pack.py` writes it; tests: `python3 scripts/test_factory_pack.py` (green, 1 minute).
All numbers here are **measured** (lab farm: the complete server pack on the owner's land; or a small server with the real mods), unless it says *read in the code*, *calculated* or *guess*.

## What the owner wants
- They sent a finished design for an underground Create factory with one word: "Incorporate" (2026-12-25, 1:57 AM Pacific). They do not want to print it: for them it is one typed line. What came with it is not in this repository; `scripts/factory/factory.json`, the finished and
  repaired list of all blocks, is the source from now on. In the game the design did not run as drawn: nine faults were found by measuring and are cured in the list (fans that pulled instead of blowing, crushers at half speed, open lava, chests that fell apart ...).
- "Is there a better spot for this with elevators through create" (1:59 AM), then place A of a map: "a. I want to access the farm via elevator too" (2:13 AM). So: below the Great Hall and the camp, one elevator with three stops.
- "Can you put the cable in or a wireless one" (2:15 AM): the cable, because it costs no energy. "Can you build scaffolding and walk ways in so I can access everything" (2:33 AM). "Explain to me why you don't fix the farm" (2:36 AM: crops grow only near a player): two chunk loaders do it now.
- "When this passes QA, put it up asap. No new backup required." (2:07 AM)

## What stands where
| what | where |
|---|---|
| the halls | x -1250 to -1189, y 42 to 57, z 4920 to 4944, in solid rock. West to east: engine room, foundry with eight bays, farm hall (kitchen and fuel plant below, field above). Place in the list = plan of the design + (-1250, 43, 4932) |
| elevator | x -1255 to -1251, z 4926 to 4930, from the pit up into the Great Hall. Stops, height of the feet: Factory y 44, Farm y 53, Great Hall y 69. Every door looks east, the call button is beside it. Rides 6.0 s (hall, factory), 4.2 s (hall, farm), 2.8 s (farm, factory). Its own motor never stops |
| cabin "Factory" of the turbolift | in the west wall of the engine room, centre -1252 43 4922, door east; 24 blocks of the wall belong to it (`docs/airbase/TURBOLIFT.md`) |
| ladder | in the corner of the shaft, from the factory to the hatch in the floor of the Great Hall |
| gallery | from the stop Farm over the roof of the foundry to the farm's west wall, floor y 52 |
| engine fuel | engine tank, 128 buckets, comes full of biodiesel; hatch above the sign at -1245 44 4924. Hall tank, 288 buckets, x -1207, z 4928: the surplus |
| storage line | cable from below the owner's storage controller (-1273 69 4876) down to y 42 and into the factory; an importer under each of the 11 output chests, a limit switch for each kind of goods |
| power for the storage | six Mekanism heat generators in lava, x -1278 to -1266, y 58 to 60, z 4871 to 4874: 233 FE a tick for a need of 122. The energy cube (-1274 68 4876) had no source before and lost about 45 FE a tick |
| line to the four white fuel towers | 199 places: an External Storage under each tank (x -1094 and -1088, y 69, z 4891 and 4899), cable y 67 along z 4927, down to y 42 at x -1200. Take only: fuel can be taken out in the grid, nothing goes in |
| land that stays awake | chunks x -79 to -75, z 307 to 309, by two chunk loaders in the factory (-1245 48 4942 and -1211 48 4942), only while its engines run. No `/forceload` |

| lever | at | after the build | goods a minute (2 hours, everything on) | stops by itself at |
|---|---|---|---|---|
| iron | -1237 48 4941 | off | 26.7 ingots, 26.6 nuggets | 4,096 ingots in the storage |
| copper | -1230 48 4941 | off | 53.5 ingots, 53.7 nuggets | 4,096 |
| zinc | -1223 48 4941 | off | 19.5 ingots, 19.9 nuggets | 2,048 |
| gold | -1216 48 4941 | off | 13.4 ingots, 13.0 nuggets (no electrum on this server) | 2,048 |
| andesite alloy | -1237 48 4923 | off | 26.4, and 26.7 crushed iron | 4,096 |
| gravel, sand, glass | x -1230, -1223, -1216, y 48, z 4923 | off | 66.7, 66.7, 66.6 | 4,096 each |
| biodiesel; bone meal | -1204 48 4923; -1202 48 4923 | **on** | 65 buckets an hour more than the engines burn (7.5) | tank full |
| food and engine fuel | -1204 48 4941 | **on** | 8.5 baked potatoes (the first after 35 to 45 minutes), 8.1 cardboard | 2,048 each |
| farm arm | -1208 47 4942 | **on** | wheat, potatoes, bamboo; the lever beside the field, -1212 54 4931, stops the arm at once | |
| wheat into its chest | -1203 48 4933 | off | | 2,048 |

Nothing is used up but biodiesel, and the farm makes that (*read in the recipes*). The lamp at a bay's lever burns when the bay has stopped **by itself**: enough in the storage, chest full, or fuel low. Lever off = lamp dark. By-products (nuggets, crushed iron) stop a bay at 16,384.
Fuel guard: under 40 buckets in the engine tank the bays and one engine stop and two big red lamps burn; over 80 all starts again by itself. Quite empty: pour 10 buckets of biodiesel into the hatch, the rest comes alone (from one bucket to 80 in 70 minutes).

## Commands
Type them as an operator, in the game, in the normal world, not inside the halls and not on the elevator's place in the Great Hall. After an upload the order is: `fuel:start`, `fuel:dock`, `oil:start`, `factory:start`, `power:start`, and **`turbolift:start` last**; then `/save-all flush`.

| command | what it does |
|---|---|
| `/function factory:start` | looks at every place first, builds the walls, digs out the halls behind them, sets machines, liquids, plants, storage line, elevator, compares all 17,566 places, switches four levers on. 44 to 47 seconds, longest tick 85 to 194 ms |
| the same line again | looks at every block: "All is there. Nothing to do." after 7 seconds. Puts missing blocks, a lost cabin or a lost farm arm back; lays the line to the towers when their tanks stand now; gives a factory of the first version its bright signs. What the owner has changed stays |
| `/function factory:look` | brings the player to the next of six places, with one line of text |
| `/function factory:undo` | asks first; typed again within a minute it takes everything away and fills the place with the old rock, block for block. 17 seconds, longest tick 42 to 238 ms. **Afterwards type `/function power:start` and `/function turbolift:start` once each**: the first sets the two cables again that station and factory share, the second takes its cabin out of the rock |
| `/function factory:stop` | only for emergencies: ends a run at once |

## Messages, and what to do
| message | what to do |
|---|---|
| `Done. The factory stands ... Self-check passed: all 17566 places are as planned.` | `/save-all flush`, wait for "Saved the game" |
| `The line to the four white fuel towers is not laid yet: their tanks are not there.` | `/function fuel:start` at the towers, then `factory:start` once more |
| `Something that is not from me stands at x y z.` then `STOPPED, nothing was changed` | take it away, type the line again |
| `Somebody stands where I work.` or `Somebody stands in the field of the farm.` | step out, it goes on by itself |
| `a vehicle stands on the place of the lift in the Great Hall` | drive it away, type the line again |
| `I find work of mine from before, but no record of it (was there a power cut?). I go on with it.` | nothing |
| the server stopped or lost power in the middle | type the same line again. Sometimes it goes on by itself, then it says `Already at work` |
| `PROBLEM: the lift does not hang on its rope.` | `oil_start.js` on the server is missing or too old (base kit). Then type the line again |
| `PROBLEM: 3 places are not as planned. Type /function factory:start again. If this line comes a second time, send it to Claude.` | exactly that |
| `This block is yours, I leave it where it is` or `This one holds things ...` (after the undo) | wanted: chests with goods, the owner's own blocks and the turbolift's cabin stay, inside the rock. Empty the chests before the undo |

## How it works, for whoever changes it
- **The lists.** `factory.json` (halls, machines, walkways, signs), `link.py` (storage, limits, cables, power, towers), `lift.py` (elevator, gallery); where two name the same place the later one is right. `factory_pack.py` turns them into about 430 command files.
  Its own tricks: walls stand before anything is dug; holes in the rock behind them are closed and opened again by the undo; gravel above a gap becomes stone; one wall block in every chunk is set in the tick in which the record begins, so that work without a record is known as our own.
- **One step every 2 ticks, every step can run twice.** So a stop or a power cut needs no special care: the line is typed again and the same steps run once more. A place is only changed when it holds natural rock, air or a liquid; everything else belongs to the owner.
- **What moves is no block.** The farm arm and the cabin are entities as soon as they run: their places are empty in the world. The pack stops engines and bearings first, in the same tick as the moving part. A belt goes and comes only as a whole.
- **The cabin** is hung on by `oil_start.js`, which sees a marker in the pulley, lets the cabin ride once past all stops (before its first ride a cabin never opens its door) and then gives the marker a second tag. The pack waits for that tag, 75 seconds at most.
- **Colonists** open every door and hatch. The thresholds and the hatch are of two kinds of block that the pack puts into MineColonies' list of dangerous blocks: they walk up to them and never onto them. Nobody has got into the shaft in any test.
- **Limits** can be changed without building: `data modify block <x y z> amount set value 8192.0d` at the three switches of a bay (iron: -1237 46 4941, -1238 46 4941, -1238 42 4934; the others: the list `limits` in the `link.json` that `python3 scripts/factory/link.py <folder>` writes). Tried with iron.
- **The old land** is `oldland.json`: only the 24,681 places that the generator reads, from the copy of the world of 2026-12-24, 10:12 PM Pacific. The undo puts exactly this back.
- **A line of chat over 256 characters makes the game leave out the whole function**; the generator refuses it.

## How to change it, and how to test it
1. Change a list or the generator, then `python3 scripts/factory/factory_pack.py /tmp/new.zip`. A plan that reaches new places: `OLD_LAND=<copy of the world> ... --record` (workflow "Copy world regions"; only new places are read, a copy of today's world will do).
   **As soon as a factory stands,** new blocks need lines that bring it up to date, as `better()` does for the first version, and the undo has to know the old blocks (`WAS`).
2. Offline: `python3 scripts/factory/play_factory.py /tmp/new.zip` (6 minutes: build, undo, the owner's things, stops, power cuts, elevator, field, older factory) and `... random 50 1` (random stops and cuts). Liquids and machines do not run there.
3. Lab farm (`docs/minecolonies/LAB.md`; its sender with a manual: branch `lab-farm`, `lab/farm/sender/GUIDE.md`): start line twice, undo, a night with monsters, everything switched on for half an hour, power cuts. Every change of machines: measure the goods a minute again.
   **The drivers of the runs below are kept:** every run is a commit on the branch `lab-farm`. `git show <commit>:lab/job/job.json` shows its commands, `git archive <commit> lab/job | tar -x -C <folder>` brings its files. Goods a minute 5b1e8e5, nobody near and fuel guard e000409, power cuts and dry tank c41a9fe,
   walk 087aa14, tick time 3323507, limits of the storage e4c8d61, towers' line 5bdbc79, elevator 7431063, nights ca00566, the owner's things c1dcc30, power cuts of this pack 9f947cd and 672700f, full round dbc5771.
4. The round before an upload: `scripts/release_round/round.py` (its first lines are its manual): `base <round>` freezes what the generators write now, `all <round>` sends an evening, power cuts, a day of the colony and the undo to the farm, `wait` and `judge` compare the whole land and the data of every machine.
5. Write the new sha256 into `scripts/test_factory_pack.py`, `python3 scripts/base_kit.py add --replace pack/datapacks/factory_pack.zip`, one commit; `docs/airbase/BASE-KIT.md` for the way onto the server.

## What was tested
| test | result |
|---|---|
| start and undo, 12 farm runs with these bytes | 17,566 of 17,566 places right; after the undo 0 different but the 9 chests that hold goods; in the whole land nothing else changed |
| power cuts and clean stops, 17 farm runs with this version and the first one; offline 130 random runs with these bytes | the line typed again finishes, the undo typed again brings the land back (one case: "Known", point 1) |
| monsters | the game itself asked for 10,133 places: none can appear. Two nights with everything on, nobody near: nobody inside, no fire. 13 hours of lava in 20 minutes: no fire |
| everything on for 2 hours, a restart in the middle; nobody within 4,000 blocks; chests full; storage full; tank dry | the goods of the table; the farm grows without a player; every bay stops and starts again by itself; load 19,660 of 24,576 |
| elevator | 70 rides over all three stops on the farm and 35 with a real game client, 0 bad; restart at each stop and in mid-ride, power cut at a stop and in mid-ride; animals and colonists in the door unhurt |
| the towers' line | 400 buckets of diesel and 600 of gasoline show in the grid; buckets filled there; nothing goes in; the dock still gets its diesel; the undo takes only the line, the fuel stays in the towers |
| walkways | the test player walks to 30 of 30 parts, 316 blocks, without a jump |
| the release rounds of the second and the third upload (all packs together) | evening, evening on free land, day of the colony, two power cuts, undo of the other two packs: PASS. 25 of 25 people, 6 vehicles unharmed. `factory:undo` while the others stand, then `power:start` and `turbolift:start` once each: as described above |
| cost | 0.4 ms a tick standing, 1.1 ms with everything on (another machine: 0.8 and 1.6) |

## Known and still open
1. Two power cuts within seconds of the moment in which the cabin is hung on left 15 loose blocks of the cabin in the shaft, and the pack did not notice (1 of 110 random offline runs, never on the farm). Cure: `factory:undo`, then `factory:start`. For a later version: `lift/look` should also ask the 42 places of the cabin.
2. By-products fill up: after about 5 hours (copper) to 21 hours (gold) of running a bay stops at 16,384 nuggets, and its lamp stays dark (*calculated*). Take nuggets out, raise the limit, or later: one press that turns nuggets into ingots (*idea, not tried*).
3. An animal or villager that somebody **brings** onto the ring round the field jumps over the railing and dies by the saws. By themselves none gets there. Cure for later: a second row of railing.
4. In the alloy, gravel and sand bays the lamp stays dark when only the chest is full. They stop all the same.
5. The colony's mine digs without asking what is there. Its hut is 100 blocks away and digs far below; only somebody who sets its floor between y 42 and y 57 could bring it here, after hundreds of rooms (*read in the code*).
6. Not tried: two players in one cabin; a game with all client mods and shaders.
