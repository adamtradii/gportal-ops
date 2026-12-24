# Yard road: airbase rear gate -> the owner's iron pad (design notes)

Status 2026-12-24: FINAL design, as data for the terrain generator. Design only: no generator edit, no server, nothing sent anywhere.
The owner's choice (their words): "Road to my yard". The earlier road up the hill is dropped (kept in routes.json as `hilltop_dropped`, record only).

Files
- `docs/airbase/routes.json`: `options.yard` = explicit cells `[x, z, y_top, "block id with state", kind]` + P, width, length, height_change,
  max_step, yard_strip_cells, under_entities, support_needed, notes (and helpers: profile, start, arrival, materials, lamp_posts, earthwork).
- `docs/airbase/routes.png`: the picture for the owner (map north up + side view).
- `scripts/terrain/yard_road.py` (design), `check_yard.py` (self-check), `yard_picture.py` (picture),
  `yard/statewin.py` + `yard/schem.py` (read the world copy and the airbase schematic WITH block states).
  They read the working copies in the session scratch folder (paths at the top of each file); no world data is in the repo.

## The road in numbers
- From the gate pad (schematic: gray concrete, x -1132, rows z 4838..4848, y 69, drive surface 70.0) to the pad's east edge
  (copy: x -1169, rows z 4850..4860, top y 68, drive surface 69.0). Road columns x -1133..-1168 (36 columns).
- Centre line (-1133, 4843) -> (-1168, 4855): 38.5 long, 39.5 with the half block at each end. An S-bend of two arcs, radius 17.1
  (tightest measured on the smoothed line 16.0; the Humvee's tightest turn is about 12.1), straight for the first 3 and the last 6 blocks,
  so the whole yard strip is straight and square to the pad.
- Width: 9 columns to drive on + one kerb column each side, level with the road = 11, exactly the gate opening in the fence.
- Height: 70.0 (full blocks at y 69) for the first 11 blocks along the line, 69.5 (bottom slabs at y 69, each on a solid block at y 68)
  from 11 to 23, 69.0 (full blocks at y 68) from 23 to the pad. Two half-block steps, both square across the road, 12 blocks apart
  (more than the Humvee's wheelbase of 7, so only one axle is on a step at a time). No other step anywhere: max 0.5 along, across,
  diagonally, at the gate, at the pad and against the untouched yard beside the road.
- 434 surface cells (249 full, 109 slabs, 76 kerb) + 4 lamp posts of 5 blocks. 66 cells lie on the yard strip x -1168..-1163.
- Earthwork: the cleared slab (grass at y 70 today) is cut 1 to 2 blocks in the road cells (486 blocks above the new surface);
  on the yard strip the road is laid ON the yard ground: 1 block up, and 10 single blocks of fill where the ground is one lower.

## Why the road arrives at rows z 4850..4860 (centre z 4855)
Read from the newest world copy (block states):
- The pad's edge column x -1169 is at pad height (y 68) only for z 4850..4867: a `create_connected:six_way_gearbox` at z 4850 and
  `tfmg:heavy_casing_encased_shaft[axis=z]` from z 4851 south, set in the floor. For z 4845..4849 the pad ends at x -1170 and x -1169 is a
  slot one block lower (grass, one industrial iron block at y 67): a road that stops at x -1168 cannot meet the pad flush there, and nothing
  at x <= -1169 may change.
- South: a six-way gearbox at (-1168, 68, 4867), a creative crate at (-1165, 69, 4867) and a schematicannon at (-1165, 69, 4868) stand ON
  the strip, diesel engines at x -1170..-1168, z 4868..4870. Keeping 3 clear, road cells must stay at z <= 4864.
- So an 11-wide road fits only between rows 4850 and 4864. The northernmost place (4850..4860) needs the smallest bend (12 rows south of
  the gate centre), keeps the north kerb on the grass causeway that already crosses the strip at pad height (rows 4848..4851), and its
  centre row 4855 is the middle of the bay where the Humvee stands as blocks (x -1184..-1173, z 4852..4858): it drives straight on and
  off, and the same line continues west to the tunnel mouth (x -1197, z 4850..4869).
- Above the pad floor nothing stands at x -1172..-1169 for these rows; the nearest machine block is the Humvee, 5 columns from the road.

## Materials (every state is an exact palette entry of the airbase schematic)
- drive surface `minecraft:polished_deepslate`, ramp `minecraft:polished_deepslate_slab[type=bottom,waterlogged=false]`
- centre marks `minecraft:yellow_concrete`, 3 on / 3 off like the airbase ring road, one cell wide, none on the ramp
- kerb `minecraft:smooth_stone`; half-height kerb `minecraft:smooth_stone_slab[type=bottom,waterlogged=false]` beside the ramp and on the
  south side of the yard strip (row 4860, y 68), where it is the half step down to the yard (68.0)
- lamp post: `minecraft:polished_deepslate` base level with the kerb, 3 x `minecraft:polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]`,
  `minecraft:sea_lantern` on top (the airbase's own light mast in small). Posts at (-1137, 4837), (-1137, 4849), (-1156, 4847), (-1152, 4859):
  none on the yard strip, none within 3 blocks of the borer-head plane.
- Not used: gray concrete like the gate pad. There is no half-height block of it in the schematic or the copy, so the ramp would be
  another material anyway; the road changes material exactly at the airbase edge instead.

## For the generator
- `cells`: one entry per column for the surface (kind full | slab_bottom | shoulder); surface height = y_top + 1, or y_top + 0.5 when the
  block is a bottom slab (kerbs are kind `shoulder`: their id says full or slab). Lamp posts: one entry per block, kind `lamp`.
- Everything above a surface cell must be air. Under every slab the block at y_top - 1 must be solid: today it is ground everywhere;
  `support_needed` lists the 10 columns `[x, z, from_y, to_y]` where the block under the new one is open today.
- `yard_strip_cells`: the 66 cells on the owner's strip (approved by the owner). Nothing at x <= -1169 is in any list.
- `under_entities`: the 22 road cells in or beside the columns of the 48 loose `offroad:borehead_contraption_entity` (x -1159.28..-1159.03,
  z 4845.5..4867.7, y 72.9..99.1 in the copy). The owner is removing them; the design assumes they are gone.
- East of x -1163 the ground beside the road is the generator's to shape (today grass at y 70, one or two blocks above the road).

## Proven and assumed
- Proven from data: every height and block named above (schematic with states; newest world copy with states; entity file);
  the self-check below. The Humvee facts (12 x 7, wheel spring travel 0.65, tightest turn about 12.1) were read from the Offroad jar and the
  Humvee schematic earlier in this work.
- Assumed: the gearbox and the encased shafts in the pad floor are full cubes to drive over (the lead's brief says driving over them is
  fine); the airbase is placed as the generator places it (schematic (sx, sy, sz) -> world (-969 - sz, 69 + sy, 4600 + sx)).
- Not measured: the road has not been driven; no server was started for this design.
- Left as it is: north of the road on the strip the old ground drops into a pit (y 64..66, x -1168..-1163, z 4834..4847) two blocks
  beyond the kerb, behind the grass causeway rows 4848..4849 that stay. The road does not change it.

## Self-check (`python3 scripts/terrain/check_yard.py`, 2026-12-24)
```
ok   format: 434 surface cells, 20 lamp blocks in 4 posts, 5 fields each, known kinds, one surface block per column
ok   kinds match blocks (slab_bottom <-> bottom slab; full <-> full block)
ok   options present: yard + hilltop_dropped (record only, 28 control points)
ok   every cell inside x -1168..-1133 (found x -1168..-1133, z 4837..4860)
ok   no cell at x <= -1169 (pad and machines untouched)
ok   yard_strip_cells = the 66 surface cells at x -1168..-1163; no lamp post on the strip
ok   max step between side-by-side road cells (along and across) = 0.5
ok   max step between diagonal road cells = 0.5
ok   surface heights used: [68.5, 69.0, 69.5, 70.0]
ok   height change gate -> pad = -1.0
ok   gate end: rows z 4838..4848 all meet ['minecraft:gray_concrete'] at x -1132, y 69 with nothing on it (schematic); road surface 70.0 = gate surface 70.0
ok   gate end: the road is exactly as wide as the gate pad (rows beside it at x -1132 are not gate pad)
ok   pad end: rows z 4850..4860; pad edge x -1169 top y [68] (create_connected:six_way_gearbox, tfmg:heavy_casing_encased_shaft), nothing above it; drive cells flush (69.0 = 69.0), kerb cells within 0.5
ok   yard strip: max step from a road or kerb cell to the untouched yard beside it = 0.5 (12 joins)
ok   machines: nearest machine block to any cell is 5 columns away (copycats:copycat_stacked_half_layer at (-1173, 70, 4853))
ok   block entities: nearest one that is not pad floor is 5 columns away (copycats:multistate_copycat at (-1173, 70, 4854))
     pad-floor blocks touching the road (unchanged, only driven over): create:industrial_iron_block x -1169 z 4849..4856, create_connected:six_way_gearbox x -1169 z 4850..4850, tfmg:heavy_casing_encased_shaft x -1169 z 4851..4861
ok   nothing built stands in or above a road cell or lamp post today (only ground and plants are replaced or cut): []
ok   every block state exists in the airbase schematic or the world copy (7 states)
     minecraft:polished_deepslate                                                                           schematic palette
     minecraft:polished_deepslate_slab[type=bottom,waterlogged=false]                                       schematic palette
     minecraft:polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] schematic palette
     minecraft:sea_lantern                                                                                  schematic palette
     minecraft:smooth_stone                                                                                 schematic palette
     minecraft:smooth_stone_slab[type=bottom,waterlogged=false]                                             schematic palette
     minecraft:yellow_concrete                                                                              schematic palette
ok   support_needed lists exactly the 10 columns with nothing solid under the new block today (10 blocks to fill): []
ok   every bottom slab has its solid block underneath (existing ground or listed support)
ok   lamp posts: 4, each an unbroken column of [5] blocks beside a kerb block, its base level with that kerb
ok   under_entities = the 22 road cells in or beside the columns of the 48 loose borer heads (x -1159.2, y 72.9 and up)
ok   no lamp post within 3 blocks of the borer-head plane
ok   centre line from P: 38.5 long (+ half a block at each end = 39.5), tightest radius 16.0 (the Humvee needs 12.1)
ok   width: drive surface 9..13 cells per column (9 on the straights), with kerbs 11..15 (11 on the straights)
ok   a kerb runs along both sides of the whole drive surface: []
     drive surface 70.0 at x -1133..-1145, 69.5 (slabs) at x -1142..-1155, 69.0 at x -1151..-1168
RESULT: ALL CHECKS PASS
```


# Door road: an apron for a future base door and a road from it to the yard road (added 2026-12-24)

The owner answered "Yes" to: "Should the new hillside leave room for a base door facing the airbase, with a road to the gate?"
Design only, same rules as above. The owner digs the bore later: x -1196..-1164, z 4778..4797, floor block y 68, opening y 69..78.
Nothing at x <= -1163 is in any list.

Files
- `docs/airbase/routes.json`: `options.door` (the new cells, P, keep_clear, slope_room, junction, drive_lines, notes) and
  `options.combined` (the complete list the generator uses when the door is wanted). `options.yard` is byte-for-byte what was pushed
  before (the self-check compares its sha256).
- `docs/airbase/routes-door.png`: the picture for the owner.
- `scripts/terrain/door_road.py` (design), `check_door.py` (self-check), `door_picture.py` (picture).

## Layout
- APRON x -1162..-1141, rows z 4778..4797 (the door's 20 rows), top block y 68 = 69.0, level with the tunnel floor; a flush smooth-stone
  border; 22 deep. A Humvee leaving the middle of the door on a radius-13 bend is heading south at x -1149; its front corner swings to
  x -1143, so the east side of the road is up to 3 wider for the first 12 rows.
- ROAD south from the apron along centre column x -1149: 9 to drive on + a kerb column each side, the yard road's blocks, yellow
  centre marks 3 on / 3 off, 3 lamp posts on the open east side at rows 4803, 4811, 4819.
- At z 4828 it splits. GATE BRANCH: a left bend of radius 14 to (-1135, 4842), where it has merged into the yard road two blocks
  outside the gate, one row north of the yard road's centre row. YARD BRANCH: straight on south into the yard road.
- Why column x -1149: new cells must stay 5 clear of the fence line (x <= -1138), a bend of 13 to 14 has to end before the gate, and the
  west kerb (x -1154) has to stay out of the wheel-wall box (x -1164..-1156). That leaves 8 columns (x -1162..-1155) for the hillside.

## Heights and where it joins the yard road
- 69.0 (full blocks at y 68) on the apron and down to row 4819; 69.5 (bottom slabs at y 69) from row 4820 through the junction;
  70.0 (full blocks at y 69) on the gate branch past a step line square across the bend, 43 degrees before its end.
- The yard branch meets the yard road's own slab section (69.5) on its north side, x -1154..-1147: level. The gate branch meets its top
  section (70.0), x -1146..-1138: level. 24 of the 26 touching places are level, 2 differ by half a block (where the two step lines meet).
- Door to gate = two half steps up, 20 blocks apart. Door to yard = half a step up, then the yard road's own half step down: the yard
  road is on its slabs where the door road reaches it, and its low section (69.0) lies in the wheel-wall columns and the yard strip.

## What changes of the yard road in the combined list
- 17 kerb blocks inside the junction become driving surface at the same height (`changed_from_yard`).
- Three of its four lamp posts move 1 to 4 blocks (`moved_from_yard`): with a junction they stood 0.2 to 0.8 of a block from the body
  of a 12 x 7 vehicle on the drive lines. After the move the nearest post, pole or fence is 1.0 away on every way through.

## For the generator
- `keep_clear`: boxes [x0, y0, z0, x1, y1, z1] that must be air: the space in front of the door (the whole apron, y 69..78) and the 5
  blocks above every other cell. Today they hold only ground, ore and plants, and ONE jack o'lantern at (-1149, 72, 4828), a
  pumpkin-patch leftover floating over the road line (`blocks_to_remove_first`).
- `slope_room`: no cell in x -1162..-1155, rows 4798..4846, none north of row 4778: free for the hillside. At x -1163 the hill stands at
  y 74..77 for rows 4798..4803, y 71..73 for rows 4804..4810 and y 69..70 (slab height) for rows 4811..4815, so the rock face is
  needed down to about row 4810.
- At x -1163 the hill over the door rows stands at y 78..84: at rows 4795..4797 it is only y 78, so the bore's roof (y 79) has
  nothing above it there. The terrain work cannot change x -1163; the owner or the lead decides (move the door 3 rows north, or accept).

## Roof over the bore: should the door move along the cliff? (lead's question, 2026-12-24)
Answer: no. The door stays on rows 4778..4797; routes.json only gained `door_rows`, `version` and `door_rows_note` (every cell list is
identical to the commit before). `scripts/terrain/door_rows_scan.py` reads NATURAL ground heights (the highest natural-ground block of a
column, trees and plants ignored) and counts the rock above the opening (y 69..78) over the bore's last 8 columns (x -1171..-1164), for
every 20-row window with its north edge between z 4766 and z 4786; caves and built blocks are counted in the first 12 columns from the
face (x -1175..-1164).

| rows | least rock above y 78 | columns (of 160) under 3 | least at the face x -1163 | air cells inside the opening | cells of cave above the opening | built blocks |
|---|---|---|---|---|---|---|
| 4766..4785 | 1 | 69 | 1 | 125 | 0 | 0 |
| 4767..4786 | 1 | 69 | 1 | 125 | 0 | 0 |
| 4768..4787 | 1 | 69 | 1 | 125 | 0 | 0 |
| 4769..4788 | 1 | 68 | 1 | 126 | 1 | 0 |
| 4770..4789 | 1 | 61 | 1 | 132 | 5 | 0 |
| 4771..4790 | 1 | 53 | 1 | 145 | 8 | 0 |
| 4772..4791 | 1 | 45 | 1 | 161 | 10 | 0 |
| 4773..4792 | 1 | 38 | 1 | 173 | 10 | 0 |
| 4774..4793 | 1 | 32 | 1 | 183 | 10 | 0 |
| 4775..4794 | 1 | 26 | 1 | 192 | 10 | 0 |
| 4776..4795 | 1 | 21 | 0 | 197 | 10 | 0 |
| 4777..4796 | 0 | 19 | 0 | 199 | 10 | 0 |
| 4778..4797 (present) | 0 | 21 | 0 | 195 | 10 | 0 |
| 4779..4798 | 0 | 24 | -1 | 189 | 10 | 0 |
| 4780..4799 | -1 | 28 | -1 | 177 | 10 | 0 |
| 4781..4800 | -1 | 33 | -2 | 160 | 10 | 0 |
| 4782..4801 | -2 | 39 | -3 | 146 | 10 | 0 |
| 4783..4802 | -2 | 46 | -3 | 133 | 10 | 0 |
| 4784..4803 | -3 | 54 | -4 | 125 | 10 | 0 |
| 4785..4804 | -4 | 62 | -5 | 122 | 10 | 0 |
| 4786..4805 | -5 | 70 | -6 | 126 | 10 | 0 |

- No window has 3 blocks everywhere; the best reach 1. The present rows have 0: at x -1164, rows 4796..4797 the ground top is y 78.
- The hill's nose is 3 or more thick over all 8 columns only on rows 4781..4791 (11 rows: 4, 5, 6, 6, 6, 6, 6, 6, 5, 4, 3).
- Best alternative if a sound roof matters more than width: a door mouth of 10 or 11 rows on rows 4781..4791; or the full 20 rows with
  the roof built up by hand over the last 1 to 5 columns of rows 4778..4780 and 4792..4797.
- A natural cave at y 72..78 crosses the bore's line (195 air cells inside the opening of the present rows, nothing built, floor y 68
  solid); it reaches above the opening at 10 cells (x -1166..-1164, y 79..80, rows 4788..4791), with 2 to 6 blocks of rock over them.

## Self-check (`python3 scripts/terrain/check_door.py`, 2026-12-24, file version "3 (2026-12-24): yard road + door road; door rows 4778..4797 kept after the roof scan")
```
ok   options.yard is exactly the pushed one (sha256 0faf8ec08d26...)
ok   format: door 979 surface cells + 15 lamp blocks in 3 posts; combined 1413 surface cells + 7 posts; 5 fields, known kinds, one surface block per column
ok   kinds match blocks (slab_bottom <-> bottom slab)
ok   no door cell is also a yard cell (door and yard lists do not overlap)
ok   combined surface = every yard cell (with the 17 changed_from_yard kerb blocks replaced by road at the same height) + every door cell
     changed_from_yard: 9 smooth stone -> polished deepslate, 8 smooth stone slab -> polished deepslate slab; x -1153..-1139, z 4838..4846
ok   combined lamp posts = the door road's 3 + the yard road's 4, of which 3 moved ([-1137, 4837] -> [-1137, 4836], [-1137, 4849] -> [-1141, 4850], [-1152, 4859] -> [-1152, 4860]); the moved posts' old blocks are listed as removed; no post on a road cell
ok   every door cell inside x -1162..-1138 (found x -1162..-1138, z 4778..4846); none at x <= -1163
ok   fence: nearest door cell is 5 columns from the fence line x -1133..-1130
ok   apron: all 440 columns x -1162..-1141, rows 4778..4797 are full blocks at y 68 (surface 69.0)
ok   apron flush with the tunnel floor at the door: x -1162, rows 4778..4797 all y 68
     the hill at x -1163 over the door rows stands at y 78..84 today (the opening needs y 69..78; rows where it is below y 79: [4795, 4796, 4797])
ok   door_rows [4778, 4797] and version "3 (2026-12-24): yard road + ..." are in the file; door_rows = the apron rows
ok   roof scan: least natural rock above y 78 over x -1171..-1164 is 0 for rows 4778..4797; no 20-row window (north edge 4766..4786) has 3 everywhere (best 1), so the door stays
ok   combined: max step between side-by-side cells = 0.5, between diagonal cells = 0.5
ok   junction: 26 places where a door cell touches a yard cell; 24 level, 2 with half a block, none more
     yard cells met: 69.5 at x -1154..-1147; 70.0 at x -1146..-1138
ok   door heights used: [69.0, 69.5, 70.0]; apron and road start 69.0, merge at the gate 70.0
ok   wheel wall: no door cell in the columns of the 48 loose borer heads, nor in the audit box x -1164..-1156, z 4841..4871; under_entities unchanged (22 yard cells)
ok   site audit: no door cell within 2 columns of any of its protected boxes that reach the surface (the wheel wall is checked above): []
ok   nothing built within 2 columns of a door cell (not ground, ore or plant): 0 found besides the 1 listed in blocks_to_remove_first [[-1149, 72, 4828, 'jack_o_lantern']]: []
ok   no block entity within 2 columns of a door cell: []
ok   every block state exists in the airbase schematic or the world copy (7 states): []
ok   supports: every new block has solid ground under it today (0 listed in support_needed); combined list = yard + door: []
ok   lamp posts: 3 on the door road, each 5 blocks beside a kerb block at its level; [(-1143, 4811), (-1143, 4819), (-1141, 4803)]
ok   keep_clear: 19 boxes (combined 31); the first is the space in front of the door [-1162, 69, 4778, -1141, 78, 4797]
ok   keep_clear covers the 5 blocks above every door cell, and in the combined list above every cell: ([], [])
ok   no keep_clear box contains a road, kerb or lamp block: []
ok   keep_clear holds today only ground, ore and plants to dig away, and the listed jack o'lantern: grass_block 969, dirt 468, stone 230, coal_ore 24, copper_ore 5, tin_ore 2, iron_ore 2, jack_o_lantern 1
ok   room for the hillside: no cell in x -1162..-1155, rows 4798..4846 (west of the road, 8 columns wide) and none north of row 4778
ok   straight part (rows 4810..4828): [9] to drive on + kerbs = [11] wide, centre column -1149
ok   a kerb or border runs round the whole driving surface (open only at the door, the gate and the pad): []
     door -> gate  109 blocks, all tyres on paving: yes; nearest thing to the body: fence at (-1130, 4837), 1.0 away; largest step under the front axle 0.5
     door -> yard  124 blocks, all tyres on paving: yes; nearest thing to the body: lamp post at (-1152, 4860), 1.0 away; largest step under the front axle 0.5
     gate -> door  109 blocks, all tyres on paving: yes; nearest thing to the body: gate pole at (-1128, 4837), 1.0 away; largest step under the front axle 0.5
     yard -> door  124 blocks, all tyres on paving: yes; nearest thing to the body: lamp post at (-1152, 4860), 1.2 away; largest step under the front axle 0.5
ok   a 12 x 7 body on the drive lines door <-> gate and door <-> yard (tightest bend 12.8, the Humvee can do 12.1): tyres always on paving, body 0.5 or more from every post, pole and fence, no step above 0.5
     gate branch 69.9 long from the door line to the merge at [-1135.0, 4842.0] (surface 70.0); the yard branch leaves it at [-1149, 4828.0] and meets the yard road at 69.5
RESULT: ALL CHECKS PASS
```
