# The oil station north of the airfield, its two underground pipes, and where oil lies under the base

**State (2026-12-25): two versions of one data pack, `oil_pack.zip`.** The first is the file of the base kit, `pack/datapacks/oil_pack.zip`, sha256 `00ad917937d23efdaa68d4464d18ad6914fca129501606528b58a314196a4f10`
("pack d19bc538c1" in its messages). It goes onto the server in the night of 2026-12-24 to 25, together with version 5 of the building pack (the station itself), the script `oil_start.js` and the second version of
`fuel_pack.zip`. The second is what `scripts/oil/oil_site.py` writes now, sha256 `bb61b8086f9bf4162fcae862a77f9cef72d915d8f7195ff940e9e0aeadc50db8` ("pack 5da6cc9f66"): it is **not in the kit yet** and takes the place of the first at a later stop ("The next file" below).
Which one is on the server: the workflow "Base kit" in mode `check` compares the file, and the first line in the chat after typing names the version. Never edit the zip; tests: `python3 scripts/test_oil_pack.py` (green, 20 seconds).
The pack does nothing until an operator types a command.

## What the owner wants
- "Can you build multiple pumpjacks and refineries for me to copy in as buildings through Minecolonies instead of my current one near the iron pad? I'd like to have 2-3 throughout the base." (2026-12-24, about 10:20 PM Pacific)
- "1. With underground pipe and pumps." (11:25 PM, to the question which of the places below get a station): one station at place 1, joined to the white fuel towers by an underground pipe that **we** lay.
- "Put all in now while server is down don't wait" (11:31 PM).
- The owner's own plant beside the iron pad is not touched by anything here. Whether it goes is the owner's decision, after the new one works.

## What stands where
| what | where |
|---|---|
| the station, 24 x 24, file `decorations/oil/oil_station.blueprint` of the building pack, turned by 180 degrees | x -1124 to -1101, z 4717 to 4740, ground y 69, highest block y 86; its front (south) looks at the end of the hangar road |
| way in | the airfield's north fence is open from x -1126 to -1118 at z 4741, between two posts with lamps; gray drive to the hangar road. Two short fences (x -1128 and x -1100, z 4732 to 4740) close the airfield again on both sides |
| behind it | a small path at the back gate (x -1110 and -1109), steps up to the meadow, a lamp post. Earth and two trees are cut away, round the station the meadow falls by one block a step |
| the well | -1112 71 4725, under it one pipe and one block of bedrock, no deep pipe. The big bearing of the pump: -1106 75 4724 |
| filling by bucket | put it on the plate under the spout, diesel -1122 70 4733, gasoline -1117 70 4733 |
| levers | DIESEL PIPE -1121 71 4733, GASOLINE PIPE -1118 71 4733 (up = on), STOP beside the engine -1111 71 4722 |
| tanks | diesel x -1122 to -1120, z 4725 to 4727; gasoline z 4719 to 4721; both y 70 to 75 |
| the two pipes, 353 Mekanism basic pipes | x -1119 straight south between the hangar road and the hangars to z 4895, then east. Diesel y 67, last block -1100 67 4895; gasoline y 65, last block -1100 65 4895: two and four blocks under the ground, a block of earth between them |
| the last 47 pieces, under the towers | from the inlets -1099 67 4895 and -1099 65 4895 to the tanks. They belong to the fuel towers (`docs/airbase/FUEL.md`). Whoever comes first, `oil:start` or `fuel:start`, lays them |
| land that stays loaded | six chunks, x -1136 to -1089, z 4704 to 4735. A pumpjack is a moving thing: without this the station would stand still as soon as nobody is within 10 chunks |

The station makes 20 buckets of diesel and 20 of gasoline a minute. Gasoline rises in the towers 2 and 4 at once, diesel in 1 and 3 after 10 to 15 minutes, because the engine's own tank, the reserve and the dock's pipe
fill first. When everything is full, the gasoline flare burns the surplus and the refinery rests; it goes on by itself. What the parts do and how a player uses them: "The oil stations, for players" in `pack/us-military-base/CLAUDE.md`.

## Commands
Type them as an operator, in the game, from anywhere in the normal world. Every line can be typed again at any time.

| command | what it does |
|---|---|
| `/function oil:start` | builds the station, the land round it and both pipes, then looks at every block and every machine and says so. 14 seconds, longest tick 120 to 170 ms. Typed again on a finished station it only looks (the first file: see "The next file", point 2) |
| `/function oil:again` | puts back what is missing in a finished station. All that stands stays, with its fuel |
| `/function oil:undo` | asks first; typed a second time within a minute it takes station and pipes away and brings the old meadow, the trees and the fence back. The fuel in the station is lost, the towers keep theirs |
| `/function oil:stop` | only for emergencies: ends a run at once |

Afterwards `/save-all flush` and wait for "Saved the game". The game saves changed land within seconds, but what a pack remembers only every five minutes.

## Messages, and what to do
| message | what to do |
|---|---|
| `Done. The oil station stands ...`, `Self-check passed ...` | nothing, only save |
| `The white towers have no tanks yet: stand beside them and type /function fuel:start.` | do that, before or after makes no difference |
| `If the pump does not move: right-click the big bearing at -1106 75 4724 once with an empty hand.` | comes only when the script `oil_start.js` is not on the server |
| `Something of yours stands at x y z.` or `On the site stands: ...`, then `STOPPED` | take it away, type the line again. Nothing was changed |
| `STOPPED ... a vehicle stands on or over the site` | drive it away (it is found by its blocks, not by its middle), type again |
| `Please step off the site ...` | step off, it goes on by itself |
| `STOPPED ... the building pack on this server has no oil station yet` | version 5 of the building pack is missing (base kit) |
| `I find work of mine from before, but no record of it (was there a power cut?). I go on with it.` | nothing. After an undo the 47 pieces under the towers stay in this case, because nobody knows any more who laid them |
| the server stopped or lost power in the middle | nothing goes on by itself. Type the same line again |
| `I looked at everything: 3 places are not as I built them. I leave them as they are.` or `PROBLEM: 60 blocks of the finished station are missing ...` or `Machines with other settings than I gave them: 1.` | wanted? Then nothing. Not wanted: `/function oil:again` |
| `PROBLEM: ... Type /function oil:start again. If this line comes a second time, send it to Claude.` | exactly that |
| `STOPPED: I could not look at everything. Send this line to Claude.` | first file: also when 1 to 40 blocks of the finished station are missing; then `/function oil:again` is the answer. Otherwise a function of the pack did not load: the log of the server start says which |
| `Done, but 5 places are not as they were before.` (after the undo) | look there; send the line to Claude |

## The next file, sha256 `bb61b8086f9bf4162fcae862a77f9cef72d915d8f7195ff940e9e0aeadc50db8`
It works on a station that the first file has built; that station stays as it is. It cures what the first one does not do well:
1. **`oil:undo` leaves the owner's own things alone, also those of a kind that the station has too.** The first file names a chest, a furnace or a torch and stops, but it takes a barrel (with everything in it), a lantern or a door that the
   owner has put into the station for its own and takes them away without a word (measured: `oil-first-1`); `oil:again` too, when blocks of the station are missing. So with the first file: **take your own things out before `oil:undo` or `oil:again`,
   above all barrels.**
2. `oil:start` typed again on a finished station only looks: a truck at the pumps, somebody in the yard or a chest in the hall does not stop it, and nothing at all is changed. The first file asks everybody to go away and puts missing
   pieces of the fence, the path and the pipes back.
3. After a power cut that has kept one part of the 47 pieces under the towers and not the other, `oil:start` lays the rest. With the first file `/function fuel:start` does it.
4. The undo leaves these 47 pieces to the towers when the towers have their tanks. (`fuel:start` puts them back when the first file has taken them.)
5. 1 to 40 missing blocks: the right message instead of "I could not look at everything".
6. Three places in the corners of the diesel tank (-1123 73 4728, -1123 74 4728, -1119 74 4728) are looked at too. One lantern no longer falls on the floor in the undo.

## How it works, for whoever changes it
- **Order:** load the land (130 chunks, so that parked vehicles are there too) and look at every place that the work touches; a trial question that proves that the looks really ran; the building tool "places" the station far above
  the world, only to see whether the file is there; then the record begins and only then the first block changes. The work goes in steps of two ticks: clear, plain blocks, machines without data, the building tool for the rest, the land,
  the pipes, all looks again, the data of 94 machines.
- **Only nature and our own blocks are ever replaced** (`#oil:nature`). Everything else belongs to the owner. The questions "is there a vehicle?" ask every place, not the middle of the vehicle.
- **The long tick:** the building tool sets a whole building in ONE tick, and the game loads every kind of machine at its first use. All at once: 742 ms on the slowest test machine. So the pack sets everything without data itself, in 22 steps, and
  lets one machine of every other kind stand for two ticks in the way of its own pipe. And: a function with `$` in it is read anew for every place it is called for. One with 82 such lines, called 500 times in a tick, took 0.7 seconds; so long lists of
  kinds stand in functions without `$`.
- **The trap in it:** the building tool passes over a block whose state stands there already **and gives it none of the data in the file** (settings of a switch, fuel, text). A machine that was set beforehand kept its defaults, and no diesel ever
  left the station. So nothing that has data is set before the tool, and the self-check compares the data, not only the blocks. The same trap makes a second paste over a building useless as a repair.
- **Power cut:** land is saved within seconds, the record of a pack only every five minutes. So in the tick in which the record begins one block of ours is set in each of the 19 chunks. After a cut they say that the bare land round them is our work.
- **The old land for the undo** is in the pack itself, as it was in the copy of the world of 2026-12-24, 10:12 PM Pacific. What was different on the day of the work is remembered. The generator reads the old land out of the pack
  in the kit again. A plan that needs places which are not on record stops with a message: then give it a copy of the world (`OIL_LAND=<folder>`, workflow "Copy world regions").
- **One line of chat over 256 characters makes the game leave out the whole function** without a word to the player. The generator refuses such a line.
- A new station file in the building pack = write this pack again; both go up together. `scripts/test_oil_pack.py` plays the commands in a small model of the game: there and back, stopped and cut off at many moments, the owner's things, machines that lost their data.

## The way onto the server
Kit entries (`docs/airbase/BASE-KIT.md`): the building pack, `oil_pack.zip`, `oil_start.js`, `fuel_pack.zip`; server stopped, new G-Portal backup. After the start: `fuel:start`, then `fuel:dock`; `oil:start` before or after them; at last `/save-all flush`.
For the next file: `python3 scripts/oil/oil_site.py`, then `python3 scripts/base_kit.py add --replace pack/datapacks/oil_pack.zip` (the first one is on the server under the same name), tests, one commit. Nothing has to be typed after that stop; `/function oil:start` says "All is there and as planned".
Bytes of a zip depend on the version of the compressor: when the sha256 is another one, the test compares the texts.

## What was tested
Lab farm: all 364 mods of the server, the land of 2026-12-24, 10:12 PM, colony of 25 living beside it. "0 cells" = all 85,000 places of the site and of the pipes' way compared one by one.

| test, first file | result |
|---|---|
| `oil-ticks-4a`, `oil-data-1`, `oil-full-3` | built in 14 seconds, longest tick 126, 128 and 159 ms, undo 38 ms, every block and the data of all 94 machines as in the station's file |
| `oil-full-3`: both packs, 25 minutes | after 16 minutes 55 buckets of diesel in each of the towers 1 and 3, 155 of gasoline in 2 and 4, rising by 12 and 10 a minute; goes on after a restart; a hole of 57 blocks and a lost pump beam: said, `oil:again` repairs both, the tanks keep their fuel |
| `oil-hard-3` (the build before) | no station in the building pack, a chest, a stone in the way of the pipe, a vehicle on the site, over its edge and in the opening of the fence, somebody on the site, typed three times: stops or waits as it should, 0 cells changed |
| `oil-hard-4`, `-5` (the build before), `-6` | power cut 9 to 13.6 seconds after typing (six times, the record lost each time), stop at 11 seconds, undo cut off by a stop and by power cuts, the player 3,000 blocks away: typed again, all good, undo 0 cells different |
| `rel-oil-h1a` to `h1h` (release tests with all files of the night) | evening with restart, power cuts, all levers, everything full, people and animals beside the machines, a day of the colony, tanker at the dock: all good; the tick time of the server does not change |

| test, next file | result |
|---|---|
| `oil-last-1`: the first file builds, the server stops, the next file takes its place | typed again: "All is there", nothing changed; one lantern taken away: said and left, `oil:again` brings it back; the pump's bearing taken away while it runs: the beam comes down at its own 65 places, `oil:again` repairs it; all 94 machines right; undo 0 cells different, nothing on the floor |
| the same test: the owner's barrel with coal, a chest and an armor stand in the hall, a vehicle at the pumps, himself in the yard | `oil:start`: "All is there"; `oil:again` and `oil:undo` name the vehicle or the things and change nothing, the coal is still there, the station still counts as finished |
| `oil-last-2` | first build with a vehicle at three places, a chest, a stone in the way of the pipe, somebody on the site: stops or waits, 0 cells changed; a switch set differently, two machines without data, a lost beam: said, `oil:again` or `oil:start` sets them right; two undos, 0 cells different each time |
| `oil-last-3`, with the fuel pack | 12 of the 47 pieces under the towers and the record gone: `oil:start` lays them again (longest tick 88 ms, 676 ms before the cure); after the undo the towers keep their 47 pieces |
| `oil-last-4`, `-6` | power cut 10, 12 and 13.6 seconds after `oil:start`, 9 and 11 seconds after `oil:undo`, stop 9 seconds after `oil:undo`, the player 3,000 blocks away: typed again, everything built or 0 cells different |
| `oil-last-5`, both packs, 22 minutes | 548 places of the site had changed since the copy, all natural: longest tick 113 ms, the undo brings exactly those back. Built again, after 15 minutes 100 buckets of diesel in each of the towers 1 and 3 (without the dock), 142 of gasoline in 2 and 4; goes on after a restart; typed again: "All is there" |
| longest tick in these six tests | `oil:start` 170 ms (once 259: the game's own five-minute save fell into it), `oil:again` 91, `oil:undo` 195 (once, 20 seconds after a server start; else 120 at most) |

Not measured: the real server's own long tick. On the farm it was 120 to 190 ms, once 485 ms on the slowest machine when the line was typed 7 seconds after the server start. So wait a minute after a start.

## Where oil lies (found for the choice of the places)
**How:** Create Diesel Generators works the amount of a chunk out of the world's seed and its biomes; plains, deserts and oceans have more. The mod's own function was asked on a test server for all 1,755 chunks round the base (test `oil-map-1`), an own sum
from the copy of the world agreed, and a small working pumpjack with its hole at each place brought up real crude oil (`oil-wells-1`, `-2`, `oil-pipe-1`). The amounts here are rounded on purpose: this repository is public.
"Endless" chunks never get less, the others run dry. An operator asks with `/cdg oil get` and makes a chunk endless with `/cdg oil set infinity`.
**Trap of that command (measured): with our negative x it works one block too far east.** Stand in the middle of the chunk.

| | place | lot | oil | pipe to the towers |
|---|---|---|---|---|
| **1, built** | north of the airfield, end of the hangar road | 24 x 24, x -1124 to -1101, z 4717 to 4740 | endless | 200 blocks each |
| 2 | South gate, meadow between the south road and the airfield fence, front to the north | 24 x 24, x -1078 to -1055, z 5048 to 5071, ground y 70, well about -1067 5060 | endless | about 220 |
| 3 | rear gate of the airfield, green strip beside the east gate road, front to the north, the slim station | 8 x 24, x -1140 to -1133, z 4811 to 4834, ground y 69, well about -1137 4832 | nearly 10 million mB, about 6 hours at full power | about 130, one street to cross under the ground |
| reserve | grass strip beside the white towers, the slim station, quarter turn | x -1088 to -1065, z 4907 to 4914 | about 5 million | about 20 |
| reserve | hilltop, wood west of the landing square, the slim station | x -1308 to -1301, z 4896 to 4919, ground y 94 | nearly 7 million | too far |

All five lie inside the colony's border on free ground. The files are decorations of the building pack: an engineer of the colony can build them there, or an operator pastes them. Only place 1 has a pack for land and pipes.
The well must stand in the chunk that has the oil: before placing one at 2 or 3, ask `/cdg oil get` there.

## Open
1. The owner's plant beside the iron pad stands still since 2026-12-24, 1:52 PM, because its gasoline tank is full. Its ground is the main drive from the main gate to the rear gate: when it goes, the road needs its surface back. In its tanks: about 575 buckets of gasoline, 260 of diesel, 650 of crude oil.
2. The next file has to go up at a later stop (see above).
3. The tests ran on copies of the world of 2026-12-24, 10:12 PM. If somebody has built on the site since, `oil:start` says where and changes nothing.
