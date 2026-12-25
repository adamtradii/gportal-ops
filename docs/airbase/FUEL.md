# The white fuel towers as real fuel storage, and the Camelus diesel dock

**State: READY TO SHOW, NOT ON THE SERVER. All of it is with the base lead since 2026-12-24 in the evening (Pacific)**, owner: "Can you pass this work off to the base lead
session", then "Send all work to main session", "ALL work". Every test is green, also filling a second time (that was open in the first hand-over, see "The one trap"). What
is left: the owner looks at the pictures and says OK, a new backup, the kit entry ("Open"). Data pack `pack/datapacks/fuel_pack.zip`, written by
`scripts/fuel/fuel_towers.py` (never edit the zip), tests `python3 scripts/test_fuel_towers.py` (14, green), the truck on a test server: `scripts/fuel/lab.py`.
The pack is not in the base kit yet and does nothing until an operator types a command.

## What the owner wants
- "Can we turn the white fuel towers into actual fuel storage" (2026-12-24, 2:06 PM Pacific)
- "I want to connect the camelus diesel depot to the white tanks for easy Camelus filling. I'll connect it to the refinery" (3:03 PM). So the
  pipe refinery -> towers is the **owner's own work**, the pipe towers -> dock is ours. An earlier version of this pack had a pipe to the refinery; it is gone.
- Chosen by the owner in a popup: the dock stands at the **south edge of the helipad**, and it is built **exactly as drawn** (with the red coal engine and the pump).
- "Camelus" is their tanker truck, name plate `EWMTT905`. The "diesel depot" is their own drawing `camelus_diesel_dock.nbt` (in the `schematics`
  folder of the game on their PC). It was not built in the world yet at 9:46 PM. The truck's file is a download: do not put it into this public repository.

## What it builds
| command | what it does |
|---|---|
| `/function fuel:start` | a real Create tank (3 x 3, 6 high) in each of the four towers, a window of framed glass towards the aisle, a sign |
| `/function fuel:dock` | the dock at the south edge of the helipad and a buried pipe to it from the diesel towers 1 and 3. If the Camelus stands in the way it is parked in its bay |
| `/function fuel:park` | parks the Camelus in its bay, wherever it stands in the loaded area |
| `/function fuel:look` | the level of the towers, of the refinery's tanks and of a docked Camelus |
| `/function fuel:dock_off` | takes dock and pipe away and puts the ground back (what is in the pipe is lost, up to 110 buckets) |
| `/function fuel:undo` | takes the tanks away and puts the towers back, once the dock is gone and the tanks are empty |

Type them as an operator, standing at the towers (x -1091, z 4895), `fuel:start` first.

- 432 buckets in each tower, one liquid each, 1,728 in all. Tower 1 north-west, 2 north-east, 3 south-west, 4 south-east. The signs say diesel for 1 and 3,
  gasoline for 2 and 4 and can be rewritten by clicking them. The two diesel towers together hold 864 buckets, exactly one filling of the Camelus.
- The lowest block of each window stays open: there a pipe is connected. In survival a bucket in the hand does nothing at a Create tank (a Spout over a Depot fills buckets).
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

26.7 mB a tick: an empty truck takes about 27 minutes and 21 pieces of coal (80 seconds each). It stops by itself at 864 buckets and nothing is lost. The engine has no switch: it
burns all the coal it holds. `fuel:dock` and `fuel:park` print these steps.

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

Why, as far as known (Create's code, `FluidNetwork` / `PipeConnection`): the port keeps its last bucket after release, so the pipe beside it keeps its old network, which no longer moves
anything; pumps that stop end it. The dock is not the cause. A restart of the server while docked helps too.

## Open, in this order
1. **Pictures for the owner, a new G-Portal backup and their OK come before anything goes on the real server.** They have not seen the dock in place or given an OK for it. Pictures from the
   real game are ready, in the private repository: `adamtradii/tfgworkers`, branch `claude/tfg-workers-handoff-xpnbzz`, folder `docs/archive/usmb-fuel-lab-01AJA3/pictures`.
2. Then: kit entry `{"kind":"datapack","source":"pack/datapacks/fuel_pack.zip","destination":"world4/datapacks/fuel_pack.zip"}` and a new manifest in the same commit
   (`docs/airbase/BASE-KIT.md`), best at the same stop as version 4 of the building pack. After the start: `fuel:start`, `fuel:dock`, `fuel:look`.
3. `GROUND_WAS` in the generator is what lay in the ground in the copy of 9:46 PM: if somebody has dug between the towers and the helipad since then, take a new copy and compare.
4. Not tried: `fuel:look` with a foreign vehicle docked, several players at once.

## To tell the owner for their own pipe from the refinery
- Connect gasoline as well as diesel. The refinery stood still because its gasoline tank was full: Create Diesel Generators stops when ONE product has no room.
- Leave some diesel for the refinery's own engines (192 buckets was enough: a Threshold Switch under the tank that closes the pipe).
- Mekanism pipes need no pump: the end at the source is set to pull with a Configurator.

## What was tested (2026-12-24, all mods of the server, copy of the real world of 3:14 PM with the real truck)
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
