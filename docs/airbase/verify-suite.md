# Airbase terrain pack: the verification suite (second design)

`scripts/terrain/airbase_verify.py` checks one lab run of the datapack against the world copy it started from. It reads
both worlds itself and trusts the generator only for two things: which columns it said it may edit, and the surface it
promised. Needs python3, numpy, pillow; about 6 s and 560 MB.

    python3 airbase_verify.py --before <regiondir> --after <world dir> --plan <plan2.npz> --pack <zip> --out <dir>

Exit code 0 only when no check FAILED. `--out` gets result.json (machine readable; report.json is the same), report.md
and PNG maps. Unit tests: `python3 scripts/terrain/test_airbase_verify.py` (46 tests, synthetic worlds).

Optional flags: `--placement` (placement.json; default: beside the pack zip, then the generator's folder),
`--routes` (routes.json), `--route-option` (default: the option placement.json names, else `combined` when it exists,
else `yard`), `--original` (the owner's schematic), `--protected` (the site audit's boxes), `--tunnels`, `--before-entities`.

## What each check proves
| check | passes when |
|---|---|
| T0 | placement.json, the pack's `place template` line and the structure file in the zip agree, and the placed file fills the same cells with the same ids as the owner's schematic |
| T1 | every one of the 69,762 blocks of the owner's schematic stands at its cell (original + clockwise_90 at -969 69 4600, whichever file the pack places) |
| T2 | those blocks carry the properties the game's rotation gives them (facing, half, axis, waterlogged ...) |
| T3 | walls, bars and fences joined their neighbours exactly as in the game's own placement of this schematic (26 cells, read from four lab placements) |
| T4 | the 127 block entities are at their cells (56 barrels, 60 bed halves, 6 chests, 3 lecterns, 2 blast furnaces), none extra in the footprint |
| T5 | in the 51,625 footprint columns nothing but structure blocks, the 12 megatorches and air from y 69 up (the structure stores no air, so it clears nothing) |
| T6 | nothing above y 69 in the columns within 2 of the footprint (the apron) |
| M1..M5 | the 12 megatorch cells hold a megatorch; every megatorch the run put down is `waterlogged=false`; no water within 2; each stands on the structure's block with nothing above; no other megatorch in the footprint |
| R1..R4 | every listed road cell holds the listed block and state; a solid full block under each; 5 cells of air above drive cells; no step above half a block between neighbouring road cells |
| R5, R6 | the road is flush (half a block at most) with the gate cells and with the owner's pad cells; the road columns at x -1168..-1163 are exactly `yard_strip_cells` |
| R7..R9 | no road material anywhere else (the dropped hill road is gone); lamp posts complete and on solid ground; `keep_clear` boxes are air |
| P1 | no changed cell at any y in the pad box x -1196..-1169, z 4843..4874 |
| P2 | no changed cell at x <= -1169 (left out and counted: the 48-block rim of the copy and chunks that were unfinished before, which a lab changes without any pack) |
| P3 | in the yard strip only listed road cells, solid support at most 6 under them and air above them changed, and only where the block before was natural |
| P4, P5 | no changed cell within 8 blocks of a tunnel box; none in a box of protected.json except listed road cells (the two wheel boxes stop counting once the entity data shows the wheels gone) |
| P6 | the megatorches that stood in the before-copy are unchanged |
| P7..P9 | changes outside the edit columns are explained; nothing built changed inside them and the junk pass stayed inside the old slab; no block entity lost |
| E2, E3 | no new falling blocks and no new dropped items that count: an item is explained (listed, not counted) when no cell changed within 16 blocks of it, or when the before-copy holds within about 4 blocks a mob of a kind that drops it which was at health 4 or less or inside a solid block and is gone after the run; placed or kept entities in protected boxes, tunnels and pad are all there and have not moved (wheels: counted only) |
| G1..G4 | no shell over air or water; ground ends at y 68 under the structure and at the plan's height elsewhere; no water above y 62 and no air beside water; no new plants within 5 of the footprint or on the road |

A check that cannot be proven (no entities folder in the lab world, a missing input file) FAILS; only the road checks
are SKIPPED when there is no route.

## Tested on
- The game's own placements in the template lab worlds (original + clockwise_90, and the pre-rotated file with rotation
  none): T1 69,762 of 69,762, T2 0 wrong, T3 26 of 26, T4 127 of 127, T5 0.
- A perfect synthetic build of the real route lists (yard 454 cells, combined 1,435 cells): R1..R6, R8, R9 pass.
- First lab run of the reworked pack (snapshot runs/1, pack 20fca65628, 2026-12-24 09:45 UTC): 33 PASS, 2 FAIL, 1 SKIPPED.
  Airbase 69,762 of 69,762 with the 26 joined cells exactly as the reference, 127 block entities, 12 megatorches
  `waterlogged=false`, yard road 454 of 454 cells, flush at gate and pad, 0 changed cells in the pad box, west of the pad
  edge and near the tunnels, strip 76 changed cells all explained by the road, no hollows, surface 100 %.
  FAIL P8: 5 farmland blocks of the buried ruin (x -1106..-1105, y 64, z 4884..4887) became dirt, because the pack
  filled the air cell above each. FAIL E2: 19 dropped items count (11 kelp and 3 gravel at x -955..-936, z 4907..4935; 5 more gravel,
  one of them on the airbase at -972 69 4703); 4 are explained (a porkchop beside a pig that the before-copy shows buried
  at health 2; 2 glow ink sacs and an essence 100 blocks below any change, from squid lying out of water).
  SKIPPED R9: the yard option has no keep-clear list.
- Lab run 1 (the first pack): FAIL as it must: no airbase (T1 0 of 69,762), 14,815 hollow columns (G1), 13 megatorches
  placed with `waterlogged=true` (M2), the hill road found as stray road material (R7 1,784 cells), 8,261 changed
  cells west of the pad edge (P2). Details of that run under the first version: verify-run1.md.
