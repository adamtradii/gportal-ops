# The white fuel towers as real fuel storage, the Camelus diesel dock, and the towers' side of the oil pipeline

**State (2026-12-25): two versions of one data pack.** The first (`fuel_pack.zip` of commit 59db0ef, sha256 `6bcf330b...`) was put on the server while it was off, 2026-12-24 about 11:30 PM Pacific;
the owner types the commands after the start. The second is the file in this folder of the repository: it does everything the first does and lays the pieces of pipe that take the diesel and the
gasoline of the new oil station (`oil_pack.zip`) to the towers. **It works on top of the first** (same file name; then type `/function fuel:start` once more: it adds only what is missing) and on
untouched towers, and before or after the pack of the oil station. Written by `scripts/fuel/fuel_towers.py` (never edit the zip), tests `python3 scripts/test_fuel_towers.py` (26, green), the truck on a
test server: `scripts/fuel/lab.py` or the lab farm. The pack does nothing until an operator types a command.

## What the owner wants
- "Can we turn the white fuel towers into actual fuel storage" (2026-12-24, 2:06 PM Pacific)
- "I want to connect the camelus diesel depot to the white tanks for easy Camelus filling. I'll connect it to the refinery" (3:03 PM). So the
  pipe refinery -> towers was the **owner's own work**, the pipe towers -> dock is ours.
- "1. With underground pipe and pumps." (11:25 PM, to the question which places get an oil station): one station north of the airfield, joined to the towers by an underground pipe with pumps that **we** lay.
- Chosen by the owner in a popup: the dock stands at the **south edge of the helipad**, and it is built **exactly as drawn** (with the red coal engine and the pump).
- "Camelus" is their tanker truck, name plate `EWMTT905`. The "diesel depot" is their own drawing `camelus_diesel_dock.nbt` (in the `schematics`
  folder of the game on their PC). The truck's file is a download: do not put it into this public repository.

## What it builds
| command | what it does |
|---|---|
| `/function fuel:start` | a real Create tank (3 x 3, 6 high) in each of the four towers, a window of framed glass towards the aisle, a sign, and under the ground the pipes from the two inlets to the tanks |
| `/function fuel:dock` | the dock at the south edge of the helipad and a buried pipe to it from the diesel towers 1 and 3. If the Camelus stands in the way it is parked in its bay |
| `/function fuel:park` | parks the Camelus in its bay, wherever it stands in the loaded area |
| `/function fuel:how` | the steps of filling, as text |
| `/function fuel:look` | the level of the towers, of the old refinery's tanks and of a docked Camelus; is the pipeline joined; and two seconds later: is the truck filling, how long will it take, or **what is missing** (coal, diesel, valve, pump lever) |
| `/function fuel:dock_off` | takes dock and pipe away and puts the ground back (what is in the pipe is lost, up to 110 buckets) |
| `/function fuel:undo` | takes tanks and pipes away and puts towers and ground back, once the dock is gone and the tanks are empty |
| `/function fuel:undo_full` | the same with fuel in the tanks: that fuel is lost. A line of its own, so that nobody loses fuel by typing `undo` twice |

Type them as an operator, standing at the towers (x -1091, z 4895), `fuel:start` first. **Each one can be typed again at any time:** it looks at every place first and does only what is still missing.
That is also the way on after a power cut, when the game has saved one part of the land and not the other. When something of somebody else is in the way it changes nothing and says where.

- 432 buckets in each tower, one liquid each, 1,728 in all. Tower 1 north-west, 2 north-east, 3 south-west, 4 south-east. The signs say diesel for 1 and 3,
  gasoline for 2 and 4 and can be rewritten by clicking them. The two diesel towers together hold 864 buckets, exactly one filling of the Camelus.
- **Inlets for the pipeline:** diesel -1099 67 4895, gasoline -1099 65 4895, both from the west; the last blocks of the oil station's pipes are -1100 67 4895 and -1100 65 4895. 47 Mekanism basic pipes lead on to
  the bottoms of tanks 1 + 3 and 2 + 4. The gasoline passes two blocks below the dock's pipe: Mekanism pipes that touch become one pipe, so there is a block of earth between any two of the three.
- The lowest block of each window stays open: a place for a pipe of the owner's own. In survival a bucket in the hand does nothing at a Create tank (a Spout over a Depot fills buckets).
- Dock: 74 blocks, compared with the drawing block for block, corner -1072 70 4894, turned so that the cab points east. One small tank (1 x 1 x 2) is added at
  its "Diesel in": Create's pump cannot suck out of Mekanism's pipe itself, only out of a tank in between.
- Pipe: 47 Mekanism basic pipes, two blocks below the ground (y 67), pull ends under the towers 1 and 3. Needs no power.

## Filling, as the owner will do it
1. Park (`fuel:park`, or by hand 3 blocks in front of the connector, 1 block of tolerance, up to 5 degrees crooked). Take the seat, press **R**: the filling port comes out.
2. Lever at the dock: it docks.
3. On the truck, standing on the yellow and black curb: **one click on the round red wheel** opens the "Pipeline valve" (clicking an open one changes nothing, Shift + click shuts it). Then the
   lever **"Switch power pump" beside it: off, wait a second, on**.
4. Coal into the red engine.
5. Full: lever at the dock again, then R. The wheel may stay open, nothing runs out.

26.7 mB a tick: an empty truck takes 27 minutes and 21 pieces of coal (80 seconds each), and empties both diesel towers. It stops by itself at 864 buckets and nothing is lost. The engine has no switch: it
burns all the coal it holds; a creative blaze cake burns for ever (measured, same speed). `fuel:dock` and `fuel:park` print these steps, `fuel:how` shows them again.
Faster, the owner's choice, not needed: with the two rear connectors of the truck switched in (its small levers 32 128 80 and 32 129 80, in the bay at -1068 73 4899 and -1068 74 4899) it takes **42 mB a tick = 17 minutes**
(measured). They stand out without being docked, and every 11 ticks they make the straight pipes beside them start anew. A hand reaches the two levers from above, standing on the back of the truck (worked out from its
blocks, not tried in the game).

**The one trap: from the second time on nothing flows until the pumps are switched on AFTER docking** (step 3). Measured on the test server, 2026-12-24, 10:35 PM Pacific:

| what was done after docking again | diesel |
|---|---|
| nothing, 2 to 14 seconds | stands still, every time |
| red wheel shut and opened again | stands still |
| "Switch power pump" off, 0.5 to 2 seconds, on | flows, 10 of 10 times: after the lever at the dock, after key R in and out, and after full - released - emptied - docked |
| the same within 0.1 second | flows once, stands still once: hence "wait a second" |
| the same with the wheel left open all the time | flows |
| pumps switched off before leaving, on after docking | flows |
| pumps off and on while released, then docked | stands still |

**Why (read in the mods and measured, 2026-12-25):** at every docking and every release the mod *Create Crafts & Additions* (createaddition 1.7.2, `compat.simulated.DockEnergyStorage`, called from the connector's
`setDock` / `unDock`) calls `level.invalidateCapabilities` for the truck's port. That cancels all doors of this block, also the one for fluids. Create's pipe asks for a new door, but the `FluidNetwork` that is running beside
the port keeps the old one for ever (its field `source` is never cleared) and moves nothing any more. It is thrown away only when the flow beside the port ends for a moment: port empty (that is why the first docking
works) or pumps standing still (that is what the lever does). The numbers of the network objects in the test logs show exactly that. The dock is not the cause; a restart of the server helps too, because the game does not save the stuck network.

## The way onto the server
Kit entry `{"kind":"datapack","source":"pack/datapacks/fuel_pack.zip","destination":"world4/datapacks/fuel_pack.zip","replace":true}` (the first version is on the server under the same name) and a new manifest in the same commit:
`python3 scripts/base_kit.py add --replace pack/datapacks/fuel_pack.zip` (`docs/airbase/BASE-KIT.md`), server stopped, new G-Portal backup. The commands were typed or not, tanks full or not, truck docked or not: all of it may stay as it is.
After the start: `fuel:start` (also when the first version was used already), `fuel:dock` if there is no dock yet, `fuel:look`, then `/save-all flush`. With the oil station: `oil:start` before or after, both orders work; if `oil:start` came first
it has laid the pieces under the towers itself and `fuel:start` says that they are there. Gasoline rises in the towers at once. **The diesel towers start to rise about 13 minutes later**: the dock's own pipe (110 buckets), its small tank (16) and the tanks of the station fill first. That is right and no fault.
`GROUND_WAS` and `UNDER_WAS` in the generator are what lay in the ground in the copy of 2026-12-24, 10:12 PM: if somebody has dug there since, the commands say where and change nothing; then take a new copy and compare.

## For a pipe of the owner's own
- Connect gasoline as well as diesel: Create Diesel Generators stops when ONE product has no room. Leave some diesel for the refinery's own engines (192 buckets was enough).
- Mekanism pipes need no pump: the end at the source is set to pull with a Configurator. A basic pipe holds 2 buckets in each block and one pulling end takes 250 mB a tick.

## What was tested on 2026-12-25 (this version; lab farm, all mods of the server, finished base and the land of 2026-12-24, 10:12 PM, with the real truck, colony of 25 living beside it)
| test | result |
|---|---|
| filling, released, docked again with the step: ten times in a row (three of them after driving off and `fuel:park`) | 10 of 10, 26.3 to 27.1 mB a tick; without the step 0 mB every time |
| the same with a half full truck; after full - released - emptied; with the lever off for only 0.15, 0.5 and 1 second; with the pumps off before docking and on after it | 4 of 4, 1 of 1, 5 of 5, 4 of 4 |
| clean restart and power cut while docked; dockings after them | goes on by itself; 5 of 5 with the step |
| empty truck to full in one go with 21 pieces of coal | 864,000 mB after 32,512 ticks = 27.1 minutes, nothing lost, both diesel towers empty |
| `fuel:look` in eleven states (cold engine, valve shut, lever off, second docking, filling, almost full, full, towers empty, ...) | says the right thing in each |
| tanks and dock of the first version stand, truck docked and filling, then this version: `fuel:start` | adds the 47 pieces of pipe, tanks keep everything, the truck goes on filling; `fuel:dock_off` + `fuel:undo` bring everything back |
| pipeline of 200 blocks from the place of the oil station, laid before or after `fuel:start` | 0.7 seconds after the first bucket both towers of a kind get it, evenly; each tower holds only its own liquid; goes on after a restart; the truck fills meanwhile; `fuel:undo_full` leaves the other pack's pipe alone |
| whole world after start, dock, dock_off, undo (twice), compared block by block with the start | none of our blocks left; only leaves, crops, crystals and doors of the living world differ |
| clean stop and power cut in the moment of each of the four commands; land saved only in part (worked out for all 64 combinations offline, three of them on a server) | the same line typed again finishes it, or the way back brings everything back |
| two players type at the same moment (nine pairs of commands), every line typed twice | nothing breaks, no block twice or missing |
| vehicle, person or animal in the way, asked by the blocks of a vehicle and not by its middle | refused with the reason, nothing changed; a vehicle right beside the bay does not disturb |
| another vehicle docked; the owner's helicopter of blocks (798) put together by its lever beside the dock and taken apart again | `fuel:look` says it is not the Camelus; the lever takes no block of the dock, and afterwards every block of the helicopter is back |
| longest tick of any command, on machines of four kinds | 20 to 140 ms (the first version: up to 335 ms for `fuel:start`) |

## What was tested on 2026-12-24 (first version, all mods of the server, copy of the real world of 3:14 PM with the real truck)
| test | result |
|---|---|
| four tanks form, stop at exactly 432 buckets, window and `fuel:look` seen in a real client | works |
| the truck stands where it stood in the copy (-1059.18 74.83 4895.41, right where the dock comes), then `fuel:dock` | truck and rear arm jump 5 blocks into the bay, dock appears, nothing breaks |
| first filling through the real pipe, tank up to exactly 864,000 mB, sum of all tanks the same before and after | works |
| engine without coal, wheel shut, pumps off, each with everything else on | no flow, nothing runs backwards, nothing lost |
| wheel and lever turned **by hand in the real game**, standing on the curb in survival mode | one click opens, Shift + click shuts, both in reach |
| released while filling (lever or key R) | nothing lost |
| server stopped while filling | goes on by itself after the start, still docked |
| docked a second time (and again, 10 times) | flows, once the pumps are switched on after docking: "The one trap" |
| `fuel:dock_off` + `fuel:undo`, then 225,000 blocks (x -1130 to -1031, y 55 to 99, z 4870 to 4919) compared with the copy of 9:46 PM | no difference. Cross-check: with tanks and dock standing the same comparison finds 364 |
| refused, nothing changed: dock before tanks, truck docked (here or elsewhere), another vehicle or a person in the bay, a block in the bay, coal left in engine or barrel | all as intended |
| truck far away: `fuel:dock` leaves it alone, `fuel:park` fetches it | works |
| weight and middle of the truck with an empty and a full tank | the same, so the parking numbers always fit |
| room: helicopter on the pad, rotor, the raised tank of the truck | 2.8 blocks between rotor and tank |

## Facts about the truck that cost time
- It is two vehicles: the truck and its rear arm (no name; `volume=72`, weight 19). **Both must be moved in the same tick, the arm first**, or the arm drags the truck crooked. `truck/move` does it.
- `sable teleport` sets the middle of mass. Parked: truck -1059.23 74.92 4900.03 yaw -180, arm -1071.79 74.08 4900.03 yaw -270.
- **Never forceload the chunks its blocks are stored in** (x 20481008 and up): the server locks up. While the truck is loaded, `data get block` and `setblock` work there.
- `world-region-copy.yml` with `sable=true` hung for nine minutes over FTP and blocks the queue of the other workflows: do not use it again.
- An undocked connector has no `OtherConnector` in its data, a docked one has. The coal of the engine is `Inventory.item` (small i).
- By hand on a test server (blocks of the truck in the copy of 3:14 PM):

| what | command |
|---|---|
| dock lever on | `setblock -1067 72 4894 minecraft:lever[face=wall,facing=west,powered=true]`, then set -1066 72 4894 to another block and back to gray concrete |
| key R out / in | `setblock 20481025 127 20487179 create:powered_toggle_latch[facing=west,powering=true,powered=false]` / `powering=false` |
| "Pipeline valve" open | `data merge block 20481025 129 20487181 {Pointer:{Speed:0f,Target:1f,Value:1f,Force:1b}}` |
| "Switch power pump" | the lever at 20481027 129 20487183 (`face=wall,facing=south`); not powered = the pumps run |
| "Pipeline valve" | two red wheels, on top (20481025 130 20487181, there a plain click SHUTS) and at the side (20481026 128 20487182, there it opens). Both turn the same shaft and with it two valves: filling line 20481025 129 20487181, emptying line 20481025 127 20487181 |
| truck's tank, port, dock | `data get block 20481023 130 20487178 TankContent.Fluid.amount`, `data get block 20481030 128 20487182 Tank.Amount`, `data get block -1066 73 4894` |
| coal | a hopper with coal above the engine (-1064 73 4891), then take it away; `item replace` does not work on it |
| pipe from port to tank | 20481030 128 20487181, then y 129 z 20487181 from x 20481030 to 20481024 (pumps at 29 and 26, valve at 25), then 20481024 130 20487181 |

Keys in the seat: W/S drive, A/D steer, SPACE whistle, R filling port, F outlet port, T/G connectors of the arm, C top connector, SHIFT swivel.

## A test server for this
1. A lab with all mods of the server: `scripts/minecolonies/lab/README.md`, "The complete server pack".
2. The world: a copy of the regions `-3.9 -3.8 -2.9 -2.8` (workflow "Copy world regions", everything else at its default, never `sable=true`: it hung for 9 minutes and blocked the queue).
   Move the lab's own flat world away (`mv <lab>/srv/world <lab>/srv/world_flat`), make a new folder `<lab>/srv/world`, put `level.dat` and `region/` into it.
3. The vehicles, the Camelus among them: unpack `vehicles-2026-12-24-1514.tar.xz` from the private repository (folder as in "Open" 1) into `<lab>/srv/world`, it holds the folder `sublevels`.
   That is the truck as it stood on 2026-12-24, 3:14 PM Pacific. Start the lab.
4. `python3 scripts/fuel/lab.py <lab> pack`, then `build`, then for example `again pumps` (docks a second time, shows the trap and the cure) or `show`. The file explains the rest.

Tried from an empty folder on 2026-12-24 in exactly this order: 1 minute for the lab, 133 seconds for the first start, 1 minute for `pack`, 20 seconds for `build`. Pictures from the real game: `scripts/minecolonies/lab/README.md`, "The game itself".
