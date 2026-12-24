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
