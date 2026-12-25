# The lab: a real server that loads, places, builds and checks blueprints

`labtest.py` (one folder up) and the programs in `tests/` run a style pack on a real NeoForge 21.1.268 server with minecolonies 1.1.1368,
structurize 1.0.832, blockui 1.0.209, domum ornamentum 1.0.231, multipiston 1.2.58 and our own small mod `labharness` (sources in
`harness/src`). Nothing here is a third-party or Mojang file; `setup.py` fetches or checks those.

## Make a lab on a fresh machine
Needs: Linux, a JDK 21 (`java`, `javac`, `jar`), Python 3.9 or newer (standard library only), 300 MB of disk (a long run adds some), 4 GB of free RAM, one CPU
core per server. Web access for the installer: maven.neoforged.net, piston-meta.mojang.com, piston-data.mojang.com, libraries.minecraft.net.

1. The installer: `https://maven.neoforged.net/releases/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-installer.jar`
2. The five mod jars (names and checksums at the top of `setup.py`) in one folder. They are in `mods/` of the server pack of this repository's
   release `cus2-serverpack` (`docs/CUS2-PLAN.md`); any folder that has them will do, other jars in it are ignored.
3. `python3 setup.py ~/mc-lab --installer <installer> --mods <folder>` : installs, writes the flat test world's settings, compiles and
   installs the harness, starts once, dumps the block registry (`registry.json`). About a minute. It accepts the Minecraft EULA for you.

A lab lives in `~/mc-lab`, or in the folder named by `--lab` or `MC_LAB`. Another port and folder = a second, independent server.

## Test a pack
    python3 labtest.py <built pack folder> [--only alchemist,"military/"] [--jobs 4] [--json out.json]
Exit 0 clean, 1 findings, 2 something was not tested. A pack of 340 files takes about one minute, one family a few seconds.

| program | what it answers | needs |
|---|---|---|
| `../labtest.py` | every file placed by the mod's own code, every level as an upgrade, turned and mirrored, read back cell by cell | bpio.py, nbtio.py beside it |
| `tests/approach.py <pack> [--only a,b] [--levels all] [--above n] [--json f]` | does somebody outside find the way to every hut block, from eight sides, with the mod's own search; `<pack>` = folder or the name of a pack the server knows ("Medieval Oak") | labtest.py |
| `tests/live.py <pack> <scenario,..> [--skill 1-99] [--rate 1000] [--jobs n] [--nights] [--slow] [--json f]` | real citizens: a hired builder builds and upgrades (`all`, a family like `fundamentals/residence`, `builder`, `townhall`, `barracks`, `plantation`; `pieces` or one piece like `decorations/base/water_tower`; with `@R90` or `@MIR_NONE` behind the name turned or mirrored, with `:4-5` only these levels, level 3 is placed first), quarrier (`simplequarry`, `mediumquarry`), miner (`miner1`, `miner3`, `miner5`), planter (`plantfield`), `newcolony` = how every game begins (the town hall's block at level 0, a builder's hut beside it, the hired builder builds his own hut and then the town hall), guards (`guardsteps`, `guards3..5`, `archery`, `combatacademy`), `control` = an official building. After a gatehouse level: do the gates stand shut or open; at its last level one gate is knocked out and repaired. `--nights` = days, nights and beds, `--slow` = nothing researched | labtest.py |
| `tests/dry.py <pack> <names, ladders or all> [--without a,b] [--turns ..] [--modes stays,comes] [--levels 3-5] [--sample 100] [--thin 4] [--far 10] [--json f [--resume]]` | where can a builder get stuck WHILE he builds: the builder's own order of blocks and the mod's own search for a place to stand, without waiting, level after level, in all eight orientations; doubtful ways (an unfinished ladder, a step nobody can jump, no room, a shut gate) are walked by a citizen in the half-built building. Finds in minutes what a hired builder needs hours for. HANG lines name the block, the way and the cell; LATE = he got there only because the mod freed him; FAR lines the blocks he can only set from far away. Each level also says how many of his ways back with new material do not reach the place he works from (his own wall has grown under him and there is no way up from outside any more): the mod needs one to three minutes for each of these, then he gets another place or is set down on the old one. A whole pack: a quarter to half an hour with `--modes stays --thin 4`. It does not wait at ordinary fence gates and doors: for those see `gates.py` | live.py |
| `tests/headroom.py <pack folder> [text ..]` | upgrades in which a bed, slab or stair is set beside a lantern of the old level, so that a builder can be caught between the two for ever (dry.py cannot see it: he is caught while the block is set). No server needed, one second for a pack | registry.json of the lab, bpio.py |
| `tests/floors.py <pack> <files or families> [--turns ..] [--slow] [--above n] [--json f]` | the finished building: does everybody get to every floor, down again and from floor to floor; ticks per 4 blocks of height | dry.py, live.py, ladders.py |
| `tests/ladders.py <pack> [--only a,b] [--repeats n] [--slow] [--list] [--json f]` | real citizens climb every ladder to every place within 3 blocks of its ends: `up` from two places on the floor, `down` from two places on the deck, `turn` = first down to the ladder's lowest cell, then at once up again. Prints who does not arrive in 600 ticks and where he is; the JSON has these walks tick by tick. Why somebody hangs: see the top of the program | live.py, bpio.py |
| `tests/minewalk.py <pack> [--levels 3] [--hut 5] [--turns ..] [--repeats 2] [--slow] [--walls] [--json f]` | the long climb out of a mine: hut and shaft with so many mine levels laid out as the miner does it, citizens walk from eight places at the bottom to the outside and back; ticks of every walk. `--walls` tries cobblestone beside the ladder in the shaft pieces | live.py, dry.py |
| `tests/tops.py <pack> [--only a,b] [--walks 6] [--json f]` | places one or two blocks above a ladder's last rung (the wall beside it, a battlement) where a builder can be sent to and never gets off the ladder | live.py, ladders.py |
| `tests/colonists.py <pack> <files> [--citizens 20] [--hours 3] [--json f]` | ladders only for players: the search from the ground must find no way up, and a crowd without work that lives around these buildings for some hours of the game is never seen on one | live.py, ladders.py |
| `tests/steps.py <pack> [--only a,b] [--json f]` | steps up that the mod's path search takes although nobody can jump them (a carpet beside something two blocks high) | live.py |
| `tests/gates.py <pack> <files or families> [--turns ..] [--late 140,176,0] [--repeat n] [--goals 0] [--doors] [--at 9,2,5/12,2,14] [--parts n] [--json f]` | does everybody get through every fence gate (and door), wherever the way goes on behind it: the finished building, every gate in both directions, a citizen sent to every place near behind it. The mod opens a gate only for somebody who has run against it, up to 118 ticks later, picks one by chance when two are within 2.24 blocks of him, and moves his way on by a node after 120 ticks: he then slides along the outside of the fence and stands still for ever if he is less than 3 blocks from his goal. `--late 0` leaves the wait to chance, a number of ticks forces it | dry.py, live.py, ladders.py |
| `tests/again.py <pack> <family:level@turn,..> [--count 16] [--nights] [--json f]`, `<beekeeper file@turn,..> --harvests 40` | how often does somebody stand still for ever: the same upgrade by a hired builder again and again (or a beekeeper at his daily work), each time in a new colony. For everything that happens only now and then; a cure needs the same number of tries as the count that showed the fault | live.py |
| `tests/newversion.py <old pack> <new pack> [files, with @turn] [--json f]` | the server gets a new version of the pack while buildings of the old one stand: placed from the old pack, the folder exchanged under the same name, then *Repair* and *Upgrade* by a hired builder and compared with the new pack. Without file names: every file that differs. 6 at a time, 22 files in 8 minutes on one server | live.py |
| `tests/town/town.py up, routes, days, look, busy, calm` | the whole pack as one town people live in: every hut on its plot, 151 people with jobs and homes, animals, trees, a full warehouse. `routes`: every way between and inside the buildings by the mod's own search, and whether a body fits through each step; `days`, `look`: half days with a report on who misses what, sleeps, gets stuck or hurt; `busy`: orders for every workshop; `calm`: how often somebody counts as stuck at the game's own speed | the pack's `src/` and `requirements.txt`; its own server, it deletes the world |
| `tests/town/network.py fetch, craft, store, upgrade, late <folder>` | a Refined Storage network behind the hatch of the Warehouse: do couriers fetch from it, does it craft what is missing, does the colony store into it, does it stay there when the Warehouse is upgraded from 1 to 5; `late`: a Warehouse that stood before the two addons came | the town above, on a server with Refined Storage 2 and both addons (`docs/minecolonies/R3-compat-addons.md`) |
| `tests/broken.py <pack> <out folder>` | seven copies of the residence and builder, six with one deliberate fault each, to prove that labtest.py finds them | bpio.py |
| `tests/logruns.sh <known pack> <pack> <out>`, `tests/logkinds.py <log> [<baseline log>]` | which kinds of log lines appear only with the pack. A known pack is any official one, e.g. the folder `blueprints/minecolonies/medievaloak` unzipped from the minecolonies jar | labtest.py |
| `tests/prove_reload.py <pack>` | a changed blueprint is used after `lab reloadpacks`, without a restart | labtest.py |
| `tests/acceptance.py` | the harness itself. DELETES the lab's world, 4 minutes | labctl.py |

## The complete server pack
For everything that needs the other 330 mods (Create, Refined Storage, vehicles). 8 GB of free RAM, 3 GB of disk, two minutes for a start. Make a lab as above in its **own** folder, stop it, then:

    SERVERPACK=<serverpack-13.9.0.zip> STAGE=~/cus2/stage CACHE=~/cus2/cache python3 scripts/build_cus2.py      # checks the file, leaves out what only players need: 334 mods, 30 seconds
    cp -r ~/cus2/stage/. ~/mc-full/srv/ && echo "-Xmx5G -Xms2G" > ~/mc-full/srv/user_jvm_args.txt
    python3 ~/mc-full/labctl.py start

- The server pack is the file of this repository's release `cus2-serverpack` (827 MB); its checksum stands in `scripts/build_cus2.py`.
- The two storage add-ons are not in it: put both jars of `docs/minecolonies/ADDONS.md` into `srv/mods` when the test is about them, the real server has them.
- A data pack goes into `srv/world/datapacks`; `reload` takes 50 seconds with all mods. A copy of the real world: move the flat `srv/world` away, make a new one and
  put `level.dat` and `region/` of the copy into it, before the start.
- The server loads the land around the place where the test player JOINED (`lab town player <name> x y z`), a later `tp` does not move it. Other land: `forceload add`.
- What only a start with all mods shows: `docs/minecolonies/LAB.md`.

## The game itself
`client.py` runs the real game on a machine without screen or graphics card and takes pictures (its first lines explain every command):

    python3 client.py ~/mc-game install <neoforge-21.1.268-installer.jar>          # 220 MB, one minute
    # mods, config, kubejs, defaultconfigs into ~/mc-game/game, a world into ~/mc-game/game/saves/<name>
    python3 client.py ~/mc-game start --quickPlaySingleplayer "<name>"
    python3 client.py ~/mc-game cmd "/gamemode spectator" "/time set noon"
    python3 client.py ~/mc-game look front 10 72 -20 0 66 0                        # shots/front.png
    python3 client.py ~/mc-game stop

- With the five colony mods it is in the world after half a minute and 2.6 GB are enough. With the whole pack: `start --heap 7G --wait 600`, four minutes, 11 GB of RAM in all: do not run
  the complete server beside it on a machine with 16 GB.
- The whole pack for the game is `mods/` of the server pack with the ending `.disabled` taken off the switched-off mods, and the two storage add-ons. For screens of a server it has to be the
  same set of mods as there, otherwise the join is refused.
- A world copied from the server needs commands allowed and no stored player: `python3 client.py ~/mc-game world <name>` sets that.
- Pictures use the software renderer: right in shape, colour and light, 2 to 5 pictures a second. No shaders, no sound.

## Start, stop, one command
    python3 ~/mc-lab/labctl.py start          # boots (15-40 s), returns when the log says "Done ("; nothing happens when it runs
    python3 ~/mc-lab/labctl.py status         # "running pid 24583" / "not running"
    python3 ~/mc-lab/labctl.py cmd lab packs  # one console command, prints its result line; exit code 1 on LAB-FAIL
    python3 ~/mc-lab/labctl.py run <file>     # one command per line
    python3 ~/mc-lab/labctl.py stop           # clean stop (saves the world)
    python3 ~/mc-lab/labctl.py fresh          # stop + delete the world (next start makes a new flat one)
    python3 ~/mc-lab/restart_idle.py 60       # restart as soon as no labtest.py caller holds a piece of land (new harness jar)
From Python: `sys.path.insert(0, lab); import labctl; line = labctl.cmd('lab packs'); labctl.kv(line)['count']`.
Console log: srv/out.txt (also srv/logs/latest.log). After a change in `harness/src`: `bash harness/build.sh [server folder]` (8 s), then restart.
RAM: 1.3 GB after boot, up to 3.5 GB in long runs (heap limit 3 GB). Speed: `tick rate 100` in labtest.py, up to `--rate 1000` in live.py
(800-1000 ticks a second, 40-50 times the game's speed).

## Several programs on one server
- `labctl.cmd()` holds srv/.labctl.lock from sending a command to its answer line. labtest.py does not wait for others: it sends
  `lab tag <own tag> <sub> ...` and waits for the line with its own `#tag`, so callers run side by side (seven at once: 27 s for all).
- Land: labtest.py takes plots by file locks in srv/labtest (`site_*.lock` inside a colony's claim, `bare_*.lock` for town halls). A lock dies
  with its process, the next caller cleans the plot. `packs.lock` guards the staged copies in srv/blueprints, `start.lock` the start.
- Only force-loaded chunks live. `lab flat` releases them; a test with walking people sends `forceload add` for the whole site first
  (`lab walkable` tells when they are ready).
- Do not run labtest.py while live.py uses the same server: both set the tick rate. Make a second lab for that.

## Commands
Every command answers with exactly ONE line `LAB-OK <sub> ...` or `LAB-FAIL <sub> <reason>`. Pack names and paths are quoted; paths are
pack-relative without `.blueprint`; `rotmir` is NONE R90 R180 R270 MIR_NONE MIR_R90 MIR_R180 MIR_R270; coordinates are plain integers.
Output files: absolute path, or relative to the server folder.

### Packs and files
| command | real answer |
|---|---|
| `lab packs` | `LAB-OK packs count=23` (0.05 s) |
| `lab reloadpacks` | `LAB-OK reloadpacks packs=24 local=["Lab Proof Pack"] added=[..] removed=[] folders_with_pack_json=1 not_registered=[] folder=<L>/srv/blueprints` : new and changed files count at once, no restart (proof: tests/prove_reload.py) |
| `lab loadall "<pack>" <out>` | `LAB-OK loadall pack="Medieval Oak" files=435 ok=435 fail=0 huts=361 ms=1447 bytes=227059 out=..` |
| `lab blueprint "<pack>" "<path>" <rotmir> <out>` | `LAB-OK blueprint pack="Medieval Oak" path=fundamentals/residence1 rotmir=R90 size=15,19,14 anchor=9,2,2 palette=59 block_entities=22 entities=0 bytes=20696 out=..` |
| `lab needs "<pack>" <out>` | `LAB-OK needs pack="US Military Base" files=340 items=222 without_recipe=49 errors=0 ..` (what a builder asks for, with recipes) |
| `lab registry <out>` | `LAB-OK registry blocks=1251 states=30965 ... bytes=3838292` (0.3 s) |

### Placing and reading back
| command | real answer |
|---|---|
| `lab place "<pack>" "<path>" x y z <rotmir> <level 0-9> [owner]` | `LAB-OK place pack="Medieval Oak" path=fundamentals/townhall1 pos=8,-59,8 rotmir=NONE mode=founded-colony-1 hut=true anchor=minecolonies:blockhuttownhall[facing=south] box=-1,-64,-5..13,-39,16 type=minecolonies:townhall colony=1 setup_level=1 .. level=1 max_level=5 schematic='townhall1' tag_positions=1 children=0 containers=1 ticks=1`; on a standing hut of the same type `mode=upgrade(from=1)` |
| `lab wait` / `lab ticks <n>` | `LAB-OK wait queue=0 placements=0 ticks=0` / `LAB-OK ticks waited=100 ticks=100` |
| `lab blocks x1 y1 z1 x2 y2 z2 <out>` | `LAB-OK blocks min=6,-61,-45 size=14,19,15 blocks=3990 non_air=896 palette=61 block_entities=73 entities=7 bytes=35326 out=..` |
| `lab shapecheck x1 y1 z1 x2 y2 z2 <out>` | `LAB-OK shapecheck checked=896 shape_mismatch=0 cannot_survive=0 partner_findings=0 errors=0 ..` (what a block update would change, what falls off) |
| `lab match "<pack>" "<path>" x y z <rotmir> <out>` | `LAB-OK match cells=245 not_matching=0 outside_build_height=0 ..` (the builder's own question "is this cell done?") |
| `lab building x y z <out>` | `LAB-OK building type=minecolonies:mediumquarry level=1 max_level=1 colony=4 children=0 bytes=3628 out=..` |
| `lab dump <out>` / `lab colony <id> <out>` | `LAB-OK dump colonies=1 buildings=2 citizens=0 ..` / `LAB-OK colony id=1 buildings=1 extensions=24 citizens=0 ..` |
| `lab colonyat x z` | `LAB-OK colonyat id=5 name="Lab" owner=LabBare0 center=2096,66,-2080 townhall_level=5 buildings=1 claimed_chunks=121` |
| `lab claim x z <chunks>` | `LAB-OK claim colony=6 range=10 chunks_checked=441 claimed_before=81 claimed_after=441 x=4448..4783 z=-160..175` |
| `lab supplies "<pack>" "<path>" x y z <rotmir> <owner>` | `LAB-OK supplies path=decorations/supplies/supplycamp .. allowed=true ground_layer=1 not_solid=0 needs_air_above=0 limit=85 item_used=true ..` (the player's supply camp / ship item) |
| `lab clear <box>` / `lab flat x1 z1 x2 z2` / `lab fill <box> <state>` | `LAB-OK clear .. blocks_cleared=75 buildings_unregistered=0 []` / `LAB-OK flat x=2072..2131 z=-64..10 surface_y=63 blocks_changed=10718 unforced_chunks=12 entities_removed=6 ..` / `LAB-OK fill .. changed=75` |
| `lab delcolony <id>` / `lab reset` | `LAB-OK delcolony id=5 buildings=3` / `LAB-OK reset colonies_deleted=1 buildings=1 unforced_chunks=14` |

### Real citizens
| command | real answer |
|---|---|
| `lab activate <id> on` | `LAB-OK activate id=5 active=true owner=LabBare0 rank=Owner chunks_forced_now=36 citizens=0 state=INACTIVE` (as if the owner were near) |
| `lab creative on` | `LAB-OK creative creativeresolve=true` (the mod's own switch: requests are filled from nothing) |
| `lab citizens <id> <n>` / `lab skills <id> <1-99>` | `LAB-OK citizens id=5 before=0 now=8 with_entity=8` / `LAB-OK skills id=7 citizens=8 level=99` |
| `lab research <id>` | `LAB-OK research id=9 unlocked=[archery, barracks, ...]` (without it: no work order for these huts) |
| `lab hire x y z` / `lab hirejob x y z <job>` | `LAB-OK hire type=minecolonies:builder worker_modules=1 assigned=1 1:builder` / `LAB-OK hirejob type=minecolonies:miner worker_modules=2 assigned=1 2:quarrier` |
| `lab honey x y z` | `LAB-OK honey hives=4 of=8 emptied=1` (a beekeeper's hut: registers its hives as a player does with the tool and fills them all; emptied = harvests since the last call) |
| `lab build "<pack>" "<path>" x y z <rotmir>` | `LAB-OK build type=minecolonies:residence level=0 work_order=1 type=BUILD path=fundamentals/residence1.blueprint target_level=1 claimed_by=nobody` |
| `lab upgrade x y z` / `lab repair x y z` | `LAB-OK upgrade level=0 work_order=1 type=BUILD path=fundamentals/builder1.blueprint target_level=1 claimed_by=nobody` |
| `lab waitlevel x y z <level> <max ticks>` | one line when the hut has the level |
| `lab status <id> <out>` | `LAB-OK status id=5 state=ACTIVE citizens=8 work_orders=1 asked=0 bytes=2684 out=..` |
| `lab watch <id> <ticks> <out>` | `LAB-OK watch citizens=8 asked=21 ticks=24000 bytes=46364 out=..` (states, places, damage with the way before it, teleports, standstills) |
| `lab mine x y z <out>` / `lab minelevel x y z <index>` | `LAB-OK mine type=minecolonies:mediumquarry finished=false ..` / `LAB-OK minelevel current=0 depth=54 waited=7787 ticks=7787` |
| `lab build` for a piece without a hut | `LAB-OK build decoration work_order=1 type=BUILD path=decorations/airfield/control_tower.blueprint target_level=1 claimed_by=nobody` |
| `lab walk <id> x1 y1 z1 x2 y2 z2 <ticks> <out>` | `LAB-OK walk citizen=17 planned_nodes=3 arrived=true after=396 end=2655,64,-2071 out=..` (a citizen without a job really walks; a square touching the goal counts as there; who stands on the first place already goes on from where he stands) |
| `lab gatelate <ticks>` | `LAB-OK gatelate ticks=140` (a gate or door opens for a citizen of `lab walk` only so many ticks after he ran against it, and then stays open; 0 = as the mod does it, by chance) |
| `lab steps <id> x1 y1 z1 x2 y2 z2 <out>` | `LAB-OK steps places=1 searches=80 false_steps=1 ms=35 out=..` (steps up of more than 1.25 blocks that the mod's search takes) |
| `lab way <id> x1 y1 z1 x2 y2 z2 <out>` | `LAB-OK way nodes=19 reaches=true out=..` (the way the mod's search finds, cell by cell with its ladder and corner nodes) |
| `lab dry <id> "<pack>" "<path>" x y z <rotmir> <clear 0-2> <tries> <comes 0-1> <sample> <every> <out>` | `LAB-OK dry placed=211 removed=0 searches=240 walks=0 cases=0 cases_with_a_hang=0 ticks=27 ms=357 out=..` (one level played by the dry builder, see tests/dry.py; clear 1 = a new building with the clearing stage, 0 = an upgrade, 2 = new without clearing; every 4 = the ways from outside only for every fourth block). It begins when somebody outside finds a way to the hut on every side. For experiments, in the environment of the server: `LAB_DRY_LIMIT=40000` = ticks a walk may take before it counts as a hang (6000), `LAB_DRY_BACKS=30` = so many ways back that do not reach his place are walked per level (0) |
| `lab foundhall "<pack>" "<path>" x y z <rotmir> <owner>` | `LAB-OK foundhall colony=7 type=minecolonies:townhall level=0 max_level=5 path=fundamentals/townhall1.blueprint rotmir=NONE hut_item_used=true` (the way of a new game: the player sets the town hall's block with the build tool, the colony starts with an unbuilt hall) |
| `lab grow x1 y1 z1 x2 y2 z2 <speed>` | `LAB-OK grow box=2080,61,-2104..2191,75,-1993 speed=3 boxes=1` (3 = random ticks as near a player, 0 ends) |
| `lab walkable x1 z1 x2 z2` | `LAB-OK walkable ready=true chunks=132 not_ready=0` |
| `lab approach x y z x1 z1 x2 z2 <dist> <repeats> <out>` | `LAB-OK approach worst=1.0 from=north/to_block walks_not_there=0 of=48 ..` : from eight sides of the box to the hut block with the mod's own path search, partial ways followed leg by leg, at most 21 searches (about what fits before the mod teleports a stuck citizen) |

### A living town (used by `tests/town/town.py`)
| command | real answer |
|---|---|
| `lab town player <name> x y z` | `LAB-OK town player joined name=Commander .. pos=8,61,8 online=1` (a creative operator who counts as online and never leaves; again = moves) |
| `lab town found x y z` | `LAB-OK town found colony=1 pack="US Military Base" path=fundamentals/townhall5.blueprint building=minecolonies:townhall level=5` (what the button of the town hall window sends) |
| `lab town paths` | `LAB-OK town paths paths_corrected=81` (huts from `/structurize paste` get the file ending they miss) |
| `lab town research` | `LAB-OK town research finished=204 max_citizens=109` (all of it, so every job and house is open) |
| `lab town stock x y z <file>` | `LAB-OK town stock building=minecolonies:warehouse racks=125 put=17858 no_room=0 unknown_items=0` (lines `item count`) |
| `lab town seeds <item> ..` / `lab town children <n>` | `LAB-OK town seeds fields=8 farm_fields_seeded=5` / `LAB-OK town children children=8` |
| `lab town prep <0-20>` / `lab town supply on` / `lab town orders <n>` | hives, sifter mesh, compost and study lists as a player sets them, and everybody's food level / every request is filled at once / up to n recipes and one order each for every workshop |
| `lab town people <out>` / `lab town orderstate <out>` | `LAB-OK town people citizens=151 asleep=119 homeless=8 jobless=50 buildings=82 state=ACTIVE ..` / `LAB-OK town orderstate orders=72 done=53 ..` |
| `lab town watch start` / `lab town watched <out>` | `LAB-OK town watched samples=2565 stuck_places=93 seats_used=213 beds_used=120 hurt=0 teleports=0 ..` (`free_time` in the file: how often anybody has it and what they do in it) |
| `lab town routes <every n-th> <out>` / `lab town spots <out>` | ways from every building to every other / inside each one from the hut block to every rack, bed, machine and tagged spot; `rows` = not reached, `tight` = steps a body 0.6 wide and 1.8 high does not get through |

### Failures and what they mean
- `place no colony claims 300,-59,300: the mod refuses a minecolonies:builder hut outside a colony ...`: place a town hall first.
- `place the mod refused the minecolonies:townhall hut at .. (AbstractBlockHut.setup returned false ... e.g. a second town hall)`.
- `place LabOwner already owns colony 1 ... run 'lab reset' first`; `.. already holds a minecolonies:residence building (level 1) .. run 'lab clear' over it first`.
- `place level 7 is above the maximum 5 of minecolonies:residence (nothing was placed)`; `blueprint not found or unreadable: pack=".." path=...blueprint`.
- `build hut placed (level 0) but the mod made no work order: no builder in range, or the builder's level is too low` (also: research missing, see `lab research`).
- `waitlevel timeout after 2001 ticks`; `status no colony 7`; `walk no grown citizen without a job`.
- No answer at all: an unquoted pack name or path in `lab place` (the console prints "Unknown or incomplete command").

### Log lines that only the harness causes
`Adding fakeplayer as (important) subscriber: this should not happen` + stack trace, `Handling Survival Placement in Colony`, `lab: colony N tick`,
ERROR lines of labharness after a LAB-FAIL, `Can't keep up!` when several programs share the machine.

## Output files (JSON)
- `loadall` {pack,count,ok,failed,blueprints:[{path,file,ok,error,size,anchor,anchor_block,palette_size,tile_entities,entities,is_hut,building_type,
  schematic_name,corner1,corner2,tags,groundlevel_tag_y,surface_layer,anchor_above_surface,missing_mods}]}. `anchor_above_surface` is exact with a
  groundlevel tag; without one (many official files) it is a guess: give the height yourself.
- `blocks` {min,size,palette,blocks (index = (y*sz+z)*sx+x),block_entities[{pos in the WORLD,id,nbt}],entities}; `blueprint` has the same layout in
  blueprint cells after the rotation, plus anchor, tags (relative to the anchor), is_hut, anchor_above_surface.
- `shapecheck` {checked,shape_mismatch[{pos,is,expected,source}],cannot_survive[{pos,state}],errors}; `match` {cells,outside_build_height,
  not_matching[{pos,blueprint,world,handler,error?}]}.
- `building` / `dump` / `colony` records: type,class,hut_state,pos,level,max_level,rotmir,pack,path,is_built,corners,parent,child_buildings,te_*,tags,
  containers,modules,module_blocks,towers,position_fields,assigned_citizens,nbt; a colony also extensions (fields), citizens, work_orders, claimed_chunks.
- `status` {id,state,tick,age,citizens[..job,job_state,ai_state,pos,holds,path,work,home,skills,inventory],work_orders,needed,asked,damage,jumps,stuck,
  cured,no_room}; damage entries carry `trail` (the last 300 ticks); `stuck` entries (somebody who wants to go on and has not moved for 200 ticks) the
  blocks around, who else stands there, `way_there` (his places tick by tick, up to 40 ticks after he stopped) and for a builder `builder`
  {next_block, breaks, works_from = the place the mod chose for him to stand on}.
- `watch` per citizen job_states, ai_states, job_statuses, held, places [[x,y,z,ticks]]; `mine` {finished,current,ladder,levels[{depth,built,nodes}]}.
- `dry` {placed,removed,searches,walks,cases[{kind,at,to,climb,stage,first,last,target,target_block,here,outside,back,way,arrive,hang,
  trials[{start,works_from,arrived,ticks,end,freed (how often he took another place because he was stuck),leaps (teleports by the mod),moves,next,
  trail (tick by tick when he is late or never arrives),mind (beside it: what he wants, the search, the path and how stuck the mod thinks he is, a line
  per change),own_will_came_late (he had just appeared; what he wants himself is kept away until the walk is over)}]}],far[{block,state,stage,from,flat,high}] (blocks without a place in reach),cut_off[{place,ends,stage,first,last,times}] (places he works
  from that he does not reach from outside any more),ways_back,no_way_back (how many ways back were asked for, how many of them end elsewhere),
  unreachable,nowhere,rungs,outside (where the ways from outside begin)}; `way` {nodes[{at,ladder,corner,block,
  below}],reaches}.
- `walk` {citizen,planned[],planned_reaches,arrived,ticks,end,places,path_at_end,trace[one line per tick: x y z, next node, on the ground, pushing against
  a wall, node = index of the next one; the first 400],gates[what happened at the gates and doors he ran against: "15 before 9,64,5", "297 opens ..",
  "317 shuts ..", "271 away from .."],stuck (true = he had not moved for 600 ticks less than 3 blocks from his goal: nobody frees him there)}; `steps` {places,false_steps[{low,high,rise,low_block,high_block,ways,for_ever,start,goal}],searches}; `approach` {hut,range,rows[{start,pos,to_block[{searches,arrived,
  steps,nodes,ends}],to_building[..]}]}.

## Good to know about the lab world
Always day: a builder never goes home to sleep, so who hangs somewhere hangs for good; `live.py --nights` lets him sleep.
No sun, weather or random ticks (nothing changes by itself), so crops grow only with `gamerule doDaylightCycle true` and `lab grow`, and a planter
looks at a field once per colony day. Peaceful: no raids, no monsters.
The mod makes a place unattractive for 200 seconds after a path search has ended there (RecentTargetCache), by the computer's clock. At 50 times the
game's speed that would be hours of the game, and nobody would be sent to the same good (or bad) place twice. The harness therefore lets it run
out after 4000 ticks (RecentPlaces.java), and the dry builder of `lab dry` after 60 blocks, counting only the places he really takes.
