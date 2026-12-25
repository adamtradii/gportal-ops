# The turbolift: nine cabins that all look the same, and a ride of a few seconds between any two of them

**State (2026-12-25, 6:16 AM Pacific, 14:16 UTC): the file is on the server since 6:12 AM, nobody has typed the line yet.** `pack/datapacks/turbolift_pack.zip`, sha256 `b46a447beb31c271b7e5c67fb50aea44c044438a26e97703d91bd9fd6052e58e` ("pack f7aec15095" in its messages).
A pure data pack: no server script, no mod that a player would need beyond the server's own. It does nothing until an operator types a command. Never edit the zip: `scripts/turbolift/turbolift_pack.py` writes it; tests: `python3 scripts/test_turbolift_pack.py` (green, 15 seconds).
A later version with a tenth cabin (Factory) and the two cures of "Known" is being made; it is not in this repository yet. All numbers are **measured** unless it says *read in the code* or *offline* (played in a small model of the game).

## What the owner wants
"Can you make elevators go to other places not vertically", "Like turbo lift in Star Trek" (2026-12-25, 2:42 AM Pacific, after "elevators to various places"). Asked whether this or a real tram in tunnels: "Turbolift, no new backup" (2:45 AM).
Create's elevators only go straight up and down (*read in the code*); the three that do are in FACTORY.md and POWER.md. For every other way there is this one. **It is a teleport between identical cabins**, and the owner knows that: nothing heavy moves, nothing can derail.

## What stands where
Each cabin is 5 x 5 x 5 blocks outside, 3 x 3 inside, with a sliding door three blocks wide and a sign over it; centre and floor block:

| station | centre x, floor y, centre z | door looks | where that is |
|---|---|---|---|
| Great Hall | -1258 68 4946 | north | in the rock behind the south wall, between two pillars |
| Machine hall | -1260 68 4782 | north | in the wall at the cross street north of the machine hall |
| Supply depot | -1235 68 4848 | south | at the street in front of the depot, beside the parking bays |
| Hilltop | -1247 103 4908 | west | in the earth bank at the east edge of the landing square |
| Headquarters | -1166 69 4913 | south | lawn between headquarters and clinic |
| Hangars | -1127 69 4789 | east | lawn at the west fence, opposite of the alley between the hangars |
| Fuel towers | -1079 69 4909 | north | lawn south of the towers and the helipad |
| South gate | -1096 69 5021 | north | meadow outside, at the street in front of the gate |
| Oil station | -1109 69 4746 | east | lawn between north fence and hangar 1. Built only when the oil station's pump stands (-1106 75 4724) |

No cabin stands in a building's box, a road, a colonist's way or in a place of another pack (compared cell by cell). No land stays loaded, and nothing runs while nobody is near a cabin.

## A ride
1. Walk up to a door: it opens by itself. Inside, a panel shows all places that stand; the place where you are is grey.
2. Click a name (right or left), **or look at it and sneak**. The second way is for guests: the colony stops clicks of strangers, and more than 10 of them in 10 seconds give them 10 seconds of levitation (*read in the code*).
3. The doors shut after about half a second, lights run along the walls, and everybody in the cabin stands on the same spot of the other cabin. Door open 5.2 seconds after the click, 6.7 seconds over a long distance (more than 7 chunks; there it is dark for a moment, because the game does not know the land yet).

All who are inside travel together, each keeps place, view and what they hold; whoever sits on something gets off first. Animals, colonists, monsters, boats and carts never travel: they are put in front of the door. Two groups that want each other's place travel at the same time.
Somebody stands in the other cabin: both are told; after 15 seconds of waiting that person is moved in front of the door. Leaving the game in the middle of a ride does no harm: they come back in a cabin or in front of its door.

## Commands
Type them as an operator, in the game, in the normal world. **After an upload `turbolift:start` is the last line, after the oil station is done**; otherwise that cabin is missing until the line is typed again.

| command | what it does |
|---|---|
| `/function turbolift:start` | looks at every place, builds what is missing, opens and shuts every door once, compares all 1,017 blocks. 5.5 seconds, longest tick 18 to 96 ms. One cabin is one unit: when something is in the way of one, the others are built all the same |
| the same line again | "All is there. Nothing to do." and the cabins that were switched off work again |
| `/function turbolift:check` | only looks: which cabins are complete, which are switched off |
| `/function turbolift:stop` | switches it off. The cabins stay, their doors open by hand |
| `/function turbolift:undo` | asks first; typed again within a minute it takes the cabins away and brings the old land back. 5.6 seconds, longest tick 22 to 45 ms |

## Messages, and what to do
| message | what to do |
|---|---|
| `Done. 9 cabins stand and work.` and `Self-check passed ...` | `/save-all flush`, wait for "Saved the game" |
| `Oil station: no cabin yet, because that place is not finished.` | `/function oil:start`, wait for its Done, then `turbolift:start` again |
| `Great Hall: something that is not from me is at x y z.` then `not built. Please take these things away` | take it away, type the line again. **If the place is empty** and the cabin stood before: see "Known", point 1 |
| `a vehicle stands in the place of the cabin` | drive it away, type the line again |
| `somebody stands in the place of the cabin` or `somebody is in the cabin` | step out, it goes on by itself |
| `The server was stopped in the middle of my work. I go on with it now.` | nothing, wait for Done. If it does not come: type the line again |
| over the hotbar: `The turbolift here is out of order.` | the door is broken: `turbolift:start` |
| over the hotbar: `The cabin there cannot be used now: something stands in it, or it is broken.` | `turbolift:check` says which one |
| `this cabin stays. Please take these things away` (undo) | things of yours are in it: take them out, `turbolift:undo` again |
| `PROBLEM: the cabin at ... is not complete.` | type `turbolift:start` again; if it comes a second time, send it to Claude |

## How it works, for whoever changes it
- **The game itself asks** every player once a second where they are (an advancement); near a cabin a small loop wakes up. The panel, its touch fields and the lights are entities that exist only while somebody is there. A ride is a chain of functions booked for the next tick; the game keeps them over a restart.
- **The state of every cabin** is a handful of scores, listed at the top of `turbolift_pack.py`. A heartbeat notices a loop that died in a power cut: then every ride ends where it is, all doors go back to normal, no land stays loaded.
- **The jump** sends only the difference between the two cabins, so walking and view go on. Before it, the land of the other cabin is held (one chunk a tick) and the cabin has to be whole, awake and empty.
- **The door trap:** the nine parts of the sliding door find their middle by the mod's own formula, and "left" is clockwise of it. Mirrored they look right, but the side thirds stay solid when the door is open. `cabin.py` holds the formula, the generator refuses a wrong door, and a test asks it.
- The threshold is of a kind that colonists never step on (a list of MineColonies, as at the elevators); it stands nowhere else in the base.
- Every line of start and undo looks at the land itself, not at a record. What was different from the copy of the land on the day of the start is remembered and comes back with the undo.
- `oldland.json` holds the 1,881 places that the generator reads, from the copy of the world of 2026-12-24, 10:12 PM Pacific.

## How to change it, and how to test it
1. **One more station** = one more line in `stations.py` (number, name, centre, door, place on the panel, condition). Then `OLD_LAND=<copy of the world> python3 scripts/turbolift/turbolift_pack.py /tmp/new.zip --record`. Compare its places with the lists of the other packs: `scripts/release_round/round.py freeze` does it ("CLASH").
   On the server: exchange the zip, one `/reload` or a restart, `turbolift:start` once: only the new cabin is built.
2. Offline: `python3 scripts/turbolift/play_turbolift.py /tmp/new.zip` (typed lines, 20 seconds) and `python3 scripts/turbolift/play_rides.py /tmp/new.zip 1-100 20` (players who come, click, sneak, leave; stops and power cuts; about 5 minutes). `play_rides.py broken` shows which mistakes the model can see: 5 of 11 packs that were broken on purpose showed a fault, the other 6 did not.
3. In the game: `--lite` writes a pack for a small test server with a few mods. How the door, the panel and the jump look needs a real game client. Then the lab farm (`docs/minecolonies/LAB.md`) with every ride between any two cabins. Its drivers are kept as commits on the branch `lab-farm`
   (how to get them: FACTORY.md, same point): the full list 8943bc9, stops and power cuts in the middle of a ride 59c2281.
4. The round before an upload: `scripts/release_round/round.py`, as in FACTORY.md. New sha256 into `scripts/test_turbolift_pack.py`, then `python3 scripts/base_kit.py add --replace pack/datapacks/turbolift_pack.zip`.

## What was tested
| test | result |
|---|---|
| farm, complete server pack, towers, oil station, factory and power station standing, these bytes | 9 cabins, 72 of 72 rides from every cabin to every other one; 2,430 looks at names from 30 spots in each cabin: always the right one; two players, changing places, a busy cabin, a guest, creative, a colonist in the door; the start lines of 11 other packs typed again: all blocks stay; undo exact |
| stop and power cut in the middle of a ride, of the start and of the undo, 11 server starts (the version before) | nobody hurt, in a block, falling or locked in; no land stays loaded |
| real game client | doors, panel, lights as planned; walks in and out along the whole width of the door; 3 cuts in mid-ride: the player is on the same spot again; a pig on a lead, a boat, a horse wait in front of the door |
| offline | 100 plays of 20 minutes, 10,088 jumps, 725 clean stops, 1,437 power cuts: 0 faults |
| ways of the colony round all cabins | open; the longest detour 16 steps, at the Fuel towers |

## Known and still open
1. **A broken cabin is not always repaired** (*offline*, 2026-12-25). Where solid blocks stood before the build, `turbolift:start` takes the empty place for something foreign: a broken door in the Great Hall, the Machine hall or on the Hilltop, a broken wall, floor or lamp in the Great Hall, floor or lamp in the Machine hall, the floor at the Supply depot.
   Cure: `turbolift:undo` twice, then `turbolift:start`. The other cabins work meanwhile. (The farm had broken only the door at Headquarters, and there it is repaired.)
2. After a **repaired** floor block on the lawns or on the Hilltop, a later undo leaves a hole there instead of grass or earth (*offline*).
3. There is no Factory stop yet: the elevator in the Great Hall goes there. When it comes: undo the turbolift before the factory.
4. Not tried: many players at once (only two), a very slow connection.
