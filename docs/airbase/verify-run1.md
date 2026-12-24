# Airbase terrain pack: independent check of lab run 1

Script: `scripts/terrain/airbase_verify.py` (needs python3, numpy, pillow; about 5 s).

    python3 airbase_verify.py --before <regiondir> --after <world dir> --plan <plan2.npz> --pack <zip> --out <dir>

Exit code 0 only if every check passed. `--out` gets report.json, report.md and PNG maps.

## Defects, most serious first
1. V1: the airbase schematic is not there at all: 0 of 69,762 blocks (footprint about x -1132..-969, z 4600..5056, y 69+).
   Unverified guess at the cause: `/place template` found part of its area not loaded (the pack force-loads only x -1219..-938).
2. V3, east (old sea): new ground is a thin shell over water and air. 13,380 columns, 37,190 cells (11,083 water),
   x -984..-938, y 27..65, z 4590..5078.
3. V3, west slope: the raised hill inside the old slab area is a shell over air. 1,435 columns, 7,625 cells,
   x -1166..-1143, y 22..84, z 4696..4819 (nearly all inside `box`).
4. V4: 796 columns (0.65%) not at planned H (431 higher, 365 lower, -9..+7). Largest: x -1117..-1086 y 44..48 z 4576..4607
   (412), x -941..-938 y 30..44 z 4990..5066 (203). The plan itself has 257 neighbour steps over 3 blocks.
5. V5c / V5b junk: inside the mask 4 block entities were removed (2 smokers, one holding 1 item stack; 2 cutting boards),
   and 376 junk-tag blocks, mostly x -1142..-1102, y 42..72, z 4880..4922 (cut crimsite, spruce stairs/slabs, mossy
   cobblestone, crates). The lead should decide whether that is a worldgen ruin or something built.
6. V8: 164 new plants/leaves within 5 blocks of the footprint (mostly kelp and grass patches; 9 oak leaves at x -964 z 4776..4778).
7. V3 items: 13 dropped items (11 wheat seeds and a toadstool at x -1219..-1202, y 97..102, z 4755..4782; 1 pumpkin seed).
8. V7: 38 new air cells beside water at x -1132..-1125, y 40..46, z 5099..5104 (by the missing-neighbour rim).
9. V5a: 12 unexplained changes outside the mask, all gravel/water swaps, x -937..-936, y 42..50, z 4887..4906.
10. V6: gate not flush: the 11 cells at x -1132 are grass at y68, not y69 (follows from defect 1).

## Passed
- V2: 13/13 megatorches placed; the 4 that existed before are still there.
- V5b: no non-natural, non-junk block changed inside the edit columns. The keep-list worry is confirmed only for junk-tag ids.
- V5c outside the mask: no block entity lost (ignored: 2 orphan lever records on air in BEFORE, 2 dungeon chests
  converted to Lootr chests by the server).
- V6 otherwise: 1,279/1,279 road columns right, no step over 0.5, nothing blocking, 9/9 lamps; about 182 long, climbs 32.
- V3: no falling_block entities. V7: no water above y62. V8: nothing on the road, megatorches uncovered.

## Not checked
- V5d: 106 placed-type entities of BEFORE (96 offroad borehead contraption entities, 5 super glue, 3 item frames,
  1 minecart, 1 stationary contraption; x -1227..-1159, z 4784..4870, one frame at -1107 66 4889) are in chunks that have
  no entity record at all in the lab world. It seems the lab world was not given the before `entities` folder.
  Copy it in for the next run.
- Sable sublevels, biomes (fillbiome), connection states of fences/bars/walls.
- Player-built logs or leaves would count as natural.
