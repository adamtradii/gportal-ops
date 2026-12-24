# Tunnels beside the airbase site

Picture: `tunnels.png`. All numbers: `tunnels.json`. Script: `scripts/terrain/tunnel_map.py`.
Data: world copy fetched 2026-12-23 23:52:56 Pacific (server autosave may lag about 5 minutes). Nothing here touched the server.

## Answer
Yes. There are **three connected bored tunnels**, all one size: **20 wide x 10 high, floor block y 68 (walk level y 69), roof block y 79**.

| | runs | from | to | length | notes |
|---|---|---|---|---|---|
| T1 | north-south | x -1236..-1217, z 4679 | x -1237..-1218, z 4849 | 171 | shifts one block west at z 4781 |
| T2 | north-south | x -1216..-1197, z 4765 | z 4849 | 85 | beside T1; open to T1 for z 4765..4780, then a one-block rock wall at x -1217 (94.6 % solid) |
| T3 | east-west | x -1302 (dead end) | x -1197 (mouth) | 106 | z 4850..4869; T1 and T2 open off its north side |

Together about 362 blocks of bore, one connected space. No other dug tunnel exists in the searched area (see "How sure").

## Ways in and out
- **Mouth (the only level entrance):** east end of T3 at x -1197, z 4850..4869, floor y 68, level with the yard and the iron pad (top y 68). The rock roof starts at x -1216; east of that T3 and the south-east corner of T2 are an open cut (445 columns with no roof).
- **North end of T1 (z 4679):** closed by an end wall 6 to 11 blocks high (top y 74..79). The roof is missing over the east half for 12 blocks (97 columns), so it is open to the sky, but there is no exit at floor level.
- **Natural pit:** one column at x -1226, z 4777 is open from the hilltop surface (y 103) straight down to the tunnel floor, a 35-block drop. It is a cave that existed before the bore (same hole in the regenerated terrain). Not dug.
- **West end of T3:** dead end, solid rock at x -1303 (99.5 % of the face).
- No shaft links the tunnels to the hilltop building.

## What is inside
- No track: 0 plain rail blocks in the whole area. The drill cart carries deployers and ploughs, the usual way such a cart lays its track ahead and lifts it behind (likely).
- Powered rails on the floor: (-1226, 69, 4681..4684) with four redstone torches beside them (north end of T1), and (-1206, 69, 4766..4770) (north end of T2).
- Megatorches: (-1236, 69, 4738) in T1 and (-1234, 69, 4857) in T3.
- Three super glue entities in T1 at z 4784..4794, where the drill cart was assembled.
- A world-generated cobblestone dungeon (two loot chests) was cut through by T1 at z 4773..4796.
- Holes in the floor where caves run underneath: T1 270 columns (worst drop 7), T2 51, T3 24. For a vehicle 7 wide and 5 high the clear strip is at least 11 wide in T3 and 9 wide in T2; in T1 it narrows to 5 at z 4775..4780 (the lanes are open to each other there, so T2's side can be used).
- Roof: 20 to 30 blocks of rock under the hilltop; natural caves open into the roof of T1 (423 columns) and T2 (176).

## The machines
- **Tunnel drill (certain):** a minecart carrying a Create contraption with a wall of **200 drills, 20 wide x 10 high** (plus 20 chests, 4 deployers facing down, 2 ploughs). It was assembled at (-1226, 69, 4784), inside T1. It now sits on one powered rail at (-1185.5, 76, 4817.4) on the terrace with the Mekanism machines; saved facing north. Its wall is exactly the tunnels' cross-section.
- **Loose borer heads:** two walls of 48 `offroad:borehead_contraption_entity` each (rock-cutting wheels facing west), at x -1195.6 (z 4847.7..4869.7) and x -1159.2 (z 4845.5..4867.7), from y 70 to y 103. Their parent vehicle is not stored in this copy. Size matches the face of the owner's schematic `m_earthworm_2` (23 x 33). **The x -1195.6 wall hangs right across the mouth** (lowest wheel y 69.8, drive level y 69). Whether they are solid to a vehicle was not tested.
- The pumpjack's pipe is a 1 x 1 string at x -1188, z 4870 from the pad down to y -61 (129 pipe blocks). It is a well, not a shaft a person can use.
- Owner's schematic `big_drill_megabore`: 27 wide x 14 high x 31 long, one borer head with a 27-long row of cutting wheels. No bore of that shape exists in the copy.

## Which place is the "industrial area"?
- The hilltop building at x -1257..-1232, z 4791..4816, y 100..128 is **world-generated**: the terrain regenerated from the seed holds the same 2,090 man-made-type blocks.
- The iron pad with the pumpjack, tanks and engines at x -1189..-1168, z 4845..4872 is **player-built** (the regenerated terrain has nothing there).
- Nothing was dug west of the hilltop building. The tunnels start at the west side of the pad's yard and pass under the east side of the hilltop building. So "tunnels to the west of the industrial area" fits the pad, not the hilltop building (likely; only the owner can confirm).

## How sure
- **Certain** for x -1392..-1163, z 4608..5007, every depth from y -64: compared block by block with the same chunks regenerated from the world's seed on the lab server (400 chunks, 97.6 % of blocks identical; the rest is trees, ore patches and the builds). Dug there: 64,413 blocks in one body (the tunnels and the levelled yard). Everything else is small: 57 + 9 blocks at the terrace, a 28-block surface cut at x -1189..-1179 z 4774..4775, gravel that fell (36, 6, 6 blocks), 6 blocks of coal beside T1's wall, 61 pieces under 6 blocks.
- **Likely** for the rest of the copy west of x -1150 (1,050 finished chunks): no bore signature anywhere (two chunks at x -2032 and -2016, z 5040 match in 11 to 12 columns; they are one natural cavern with 4 seconds of player time), and players spent at most 3.0 minutes near any chunk there.
- Under the slab-edge strip x -1162..-1137 below y 60 the same comparison shows 3 single blocks: no digging there either.
- Not told apart from regeneration noise: hand-dug holes under 6 blocks.
- No digging happened between the 23:14 and 23:52 copies (only the Humvee was re-placed two blocks west with a gun, and megatorches were moved).

## Clearance against the plan (`plan2.npz` of 23:39 Pacific)
No flags.
- T1: 51 columns under edit columns; ground now y 97..103, planned y 100..102 (cut up to 2, fill up to 4); at least 22 blocks of rock stay above the tunnel.
- T2: 325 columns under edit columns; ground now y 94..102, planned y 95..101; at least 17 blocks stay.
- T3: no column within 12 blocks of an edit column.
- Provisional road over T2 and T1 at x -1216..-1208, z 4765..4786: road surface y 99..101, 21 blocks above the tunnel air. The road end (-1213, 4783) is 14 blocks from the natural pit; the pit is 7 blocks from the nearest edit column.
- The mouth is 35 blocks west of the edit mask (edge x -1162). The open cut, the pad and the north end are outside the mask; no fill reaches any opening.

## Tie-in facts for the road (facts only)
- One drivable entrance: the mouth at x -1197, z 4850..4869, 20 wide, drive level y 69. From it: T3 west 106 blocks to the dead end; T2 north 85 blocks; T1 north 171 blocks to the closed north end.
- Levels: gate road surface y 69, slab now y 70, iron pad top y 68, tunnel floor y 68.
- Gate (-1133, 69, 4843) to the mouth: 64 blocks in a straight line; ground now y 66..70, planned y 66..73 (the plan puts a rise of up to y 73 around x -1153..-1142, between the airbase and the yard).
- In the way: the iron pad x -1189..-1169, z 4845..4872 (pad rows z 4846..4851 and 4859..4864 are clear to 5 high; the Humvee stands on z 4852..4858, the pumpjack and tanks on z 4865..4872); the loose borer heads at x -1159.2 (inside the edit mask) and at x -1195.6 (across the mouth).

## Run it again
```
python3 scripts/terrain/tunnel_map.py --fresh <copy with region/ and entities/> --pristine <lab world>/region \
    --plan plan2.npz --scan-all --out <dir> --note "World copy fetched ..."
```
Pristine copy: private lab folder (`mklab.sh`), `world/` holding only the copy's `level.dat`, lab lock, boot, `forceload add -1264 4608 -1137 5007` and `forceload add -1392 4608 -1265 5007`, wait until `execute if loaded` passes for all 400 chunks, `stop`, release the lock. One cycle took 3 minutes.
