# The turbolift: ten cabins that all look the same, and a ride of a few seconds between any two of them

**State (2026-12-25, 8:01 AM Pacific, 16:01 UTC): the file is on the server (third upload of the day, read back identical); nobody has typed the line yet.** `pack/datapacks/turbolift_pack.zip`, sha256 `cefa2bc0791e2faa3b656c3f791aca0fb0e6fa876cc5cf59c52fafc44ed16d09` ("pack c55bcdd385" in its messages).
A pure data pack: no server script, no mod that a player would need beyond the server's own. It does nothing until an operator types a command. Never edit the zip: `scripts/turbolift/turbolift_pack.py` writes it; tests: `python3 scripts/test_turbolift_pack.py` (green, 50 seconds).
The pack before it (nine cabins, "f7aec15095") lay on the server from 6:12 to 8:01 AM and was never started there. All numbers are **measured** unless it says *read in the code* or *offline* (played in a small model of the game).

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
| Factory | -1252 43 4922 | east | in the west wall of the factory's engine room, beside its elevator. Built only when the factory is finished |
| Headquarters | -1166 69 4913 | south | lawn between headquarters and clinic |
| Hangars | -1127 69 4789 | east | lawn at the west fence, opposite of the alley between the hangars |
| Fuel towers | -1079 69 4909 | north | lawn south of the towers and the helipad |
| South gate | -1096 69 5021 | north | meadow outside, at the street in front of the gate |
| Oil station | -1109 69 4746 | east | lawn between north fence and hangar 1. Built only when the oil station's pump stands (-1106 75 4724) |

No cabin stands in a building's box, a road, a colonist's way or in a place of another pack (compared cell by cell), with one exception that is meant: 24 blocks of the factory's wall belong to the Factory's cabin. No land stays loaded, and nothing runs while nobody is near a cabin.

## A ride
1. Walk up to a door: it opens by itself. Inside, a panel shows all places that stand; the place where you are is grey.
2. Click a name (right or left), **or look at it and sneak**. The second way is for guests: the colony stops clicks of strangers, and more than 10 of them in 10 seconds give them 10 seconds of levitation (*read in the code*).
3. The doors shut after about half a second, lights run along the walls, and everybody in the cabin stands on the same spot of the other cabin. Door open 5.2 seconds after the click, 6.7 seconds over a long distance (more than 7 chunks; there it is dark for a moment, because the game does not know the land yet).

All who are inside travel together, each keeps place, view and what they hold; whoever sits on something gets off first. Animals, colonists, monsters, boats and carts never travel: they are put in front of the door. Two groups that want each other's place travel at the same time.
Somebody stands in the other cabin: both are told; after 15 seconds of waiting that person is moved in front of the door. Leaving the game in the middle of a ride does no harm: they come back in a cabin or in front of its door.

## Commands
Type them as an operator, in the game, in the normal world. **After an upload `turbolift:start` is the last line, after the oil station and the factory are done**; otherwise their cabins are missing until the line is typed again.

| command | what it does |
|---|---|
| `/function turbolift:start` | looks at every place, builds what is missing, opens and shuts every door once, compares all 1,130 blocks. 6 seconds, longest tick 19 to 109 ms. One cabin is one unit: when something is in the way of one, the others are built all the same |
| the same line again | "All is there. Nothing to do."; what somebody has broken is put back, and cabins that were switched off work again |
| `/function turbolift:check` | only looks: which cabins are complete, which are switched off |
| `/function turbolift:stop` | switches it off. The cabins stay, their doors open by hand |
| `/function turbolift:undo` | asks first; typed again within a minute it takes the cabins away and brings the old land back. 6 seconds, longest tick 50 to 95 ms. Leave the pack on the server afterwards: whoever left the game in a cabin and comes back into rock is brought out by it (*offline*) |

**Factory and turbolift.** The factory has an undo of its own, so its cabin can lose its place. The order of the two undo lines does not matter: at the end the old rock is back, block for block.
After `factory:undo` alone the cabin stands closed in the rock and still works for whoever is in it: no panel shows the name "Factory" any more, but they can ride away. Type `turbolift:start` once: it takes the cabin away and puts the rock back; people, animals and things in it come up to the Great Hall. Until then `factory:start` says STOPPED, because foreign blocks stand in its wall. When the factory stands again, `turbolift:start` builds the cabin anew.

## Messages, and what to do
| message | what to do |
|---|---|
| `Done. 10 cabins stand and work.` and `Self-check passed ...` | `/save-all flush`, wait for "Saved the game" |
| `Oil station: no cabin yet, because that place is not finished.`, the same with `Factory:` | type the line of that place (`/function oil:start`, `/function factory:start`), wait for its Done, then `turbolift:start` again |
| `Factory: that place is gone, so I take its cabin away.` | nothing (see above) |
| `Factory: somebody builds or clears that place right now ...` | wait for the factory's Done, then type the line again |
| `Great Hall: something that is not from me is at x y z.` then `not built. Please take these things away` | take it away, type the line again |
| `a vehicle stands in the place of the cabin` | drive it away, type the line again |
| `somebody stands in the place of the cabin` or `somebody is in the cabin` | step out, it goes on by itself |
| `The server was stopped in the middle of my work. I go on with it now.` | nothing, wait for Done. If it does not come: type the line again |
| over the hotbar: `The turbolift here is out of order.` | the door is broken: `turbolift:start` |
| over the hotbar: `The cabin there cannot be used now: something stands in it, or it is broken.` | `turbolift:check` says which one, `turbolift:start` repairs it |
| over the hotbar: `That place is not there any more.` | the factory was taken away: `turbolift:start` once |
| `this cabin stays. Please take these things away` (undo) | things of yours are in it: take them out, `turbolift:undo` again |
| `PROBLEM: the cabin at ... is not complete.` | type `turbolift:start` again; if it comes a second time, send it to Claude |

## How it works, for whoever changes it
- **The game itself asks** every player once a second where they are (an advancement); near a cabin a small loop wakes up. The panel, its touch fields and the lights are entities that exist only while somebody is there. A ride is a chain of functions booked for the next tick; the game keeps them over a restart.
- **The state of every cabin** is a handful of scores, listed at the top of `turbolift_pack.py`. A heartbeat notices a loop that died in a power cut: then every ride ends where it is, all doors go back to normal, no land stays loaded.
- **The jump** sends only the difference between the two cabins, so walking and view go on. Before it, the land of the other cabin is held (one chunk a tick) and the cabin has to be whole, awake and empty.
- **The door trap:** the nine parts of the sliding door find their middle by the mod's own formula, and "left" is clockwise of it. Mirrored they look right, but the side thirds stay solid when the door is open. `cabin.py` holds the formula, the generator refuses a wrong door, and a test asks it.
- The threshold is of a kind that colonists never step on (a list of MineColonies, as at the elevators); it stands nowhere else in the base.
- Every line of start and undo looks at the land itself, not at a record. What was different from the copy of the land at the first build is remembered and comes back with the undo; later repairs do not touch this note.
- **A place that can go** (`GONE` in `stations.py`, today only the factory): two questions to the other pack's record, "is it gone" and "is somebody working there". Everything about it follows from that: name on the panel, refusal of a ride, taking the cabin away.
- `oldland.json` holds the 2,061 places that the generator reads, from the copy of the world of 2026-12-24, 10:12 PM Pacific. At the Factory's cabin that is the natural rock; what the finished factory has there comes from the factory's own list (`scripts/factory/factory_pack.py`), so both always fit together.

## How to change it, and how to test it
1. **One more station** = one more line in `stations.py` (number, name, centre, door, place on the panel, condition). Then `OLD_LAND=<copy of the world> python3 scripts/turbolift/turbolift_pack.py /tmp/new.zip --record`: only the new places are read in the copy, so a copy of today's world will do.
   Compare its places with the lists of the other packs: `scripts/release_round/round.py freeze` does it ("CLASH"). A cabin inside something that another pack has built needs that pack's list as its old land, as the Factory's (`at` in `turbolift_pack.py`).
   On the server: exchange the zip while the server is stopped, start it, `turbolift:start` once: only the new cabin is built, rides between the others go on meanwhile.
2. Offline: `python3 scripts/turbolift/play_turbolift.py /tmp/new.zip` (the typed lines, together with the factory's real pack; 4 minutes; `OLDER=<older zip> ... older` plays the exchange of the pack) and `python3 scripts/turbolift/play_rides.py /tmp/new.zip 1-60 10` (players who come, click, sneak, leave; stops and power cuts; a factory that comes and goes; 3 minutes).
   `play_rides.py broken` (14 minutes) shows which mistakes that model can see: 10 of 18 packs that were broken on purpose in one place showed a fault within 30 plays. The other 8 did not: such a mistake heals by itself, or this model does not ask for it, and then only the farm can find it.
3. In the game: `--lite` writes a pack for a small test server with a few mods. How the door, the panel and the jump look needs a real game client. Then the lab farm (`docs/minecolonies/LAB.md`) with every ride between any two cabins. Its drivers are kept as commits on the branch `lab-farm`
   (how to get them: FACTORY.md, same point): exchange of the pack, doors, looks and all rides 435a981; stops, power cuts and broken cabins d8980fb; the factory comes and goes b25de4e.
4. The round before an upload: `scripts/release_round/round.py`, as in FACTORY.md. New sha256 into `scripts/test_turbolift_pack.py`, then `python3 scripts/base_kit.py add --replace pack/datapacks/turbolift_pack.zip`.

## What was tested
| test | result |
|---|---|
| farm, complete server pack, everything of the upload before standing, these bytes: exchange of the pack, then the line once | only the tenth cabin is built, 5.9 seconds; its name is at once on a panel that somebody has open; 90 of 90 rides from every cabin to every other one; 3,000 looks at names from 30 spots in each cabin: always the right one; two players, changing places, a busy cabin, colonists, cow, chicken and pig in the cabin and in the doorway; the start lines of 11 other packs typed again: all blocks stay; undo exact |
| stop and power cut while the tenth and while all ten are built, and in the middle of rides to and from the Factory; in each of the ten cabins a player breaks door, floor block and lamp; 16 server starts | nobody hurt, in a block or locked in; no land stays loaded; typed once more: whole, rides through all ten, undo exact |
| `factory:undo` with somebody in the cabin, start, the factory again, both undo lines in both orders, no factory, power cut in its building | as described above; the rock round the place: 0 of 1,089 blocks differ |
| release round of 2026-12-25 with these bytes (evening, two power cuts, undo) | PASS |
| real game client | doors, panel, lights as planned; walks in and out along the whole width of the door; 3 cuts in mid-ride: the player is on the same spot again; a pig on a lead, a boat, a horse wait in front of the door |
| offline | rides: 60 plays of 20 minutes, 4,403 jumps, 456 clean stops, 967 power cuts: 0 faults. Typed lines: every part of every cabin broken and repaired, 280 power cuts, stops at every ninth tick: the undo is always exact |
| ways of the colony round all cabins | open; the longest detour 16 steps, at the Fuel towers; none at the Factory |

## Known and still open
1. Not tried: many players at once (only two), a very slow connection. How long it is dark on a far ride in the players' own games is a *guess*.
2. After every `factory:undo`: `turbolift:start` once (and `power:start` once, POWER.md). `factory:undo` names the 24 blocks of the cabin as "yours" and leaves them; that is right.
3. Cured in this version: a broken door, wall or floor where rock had been before was not repaired, and after a repaired floor block the undo left a hole.
