# Airbase template: the pre-rotated copy (proven identical, 2026-12-24)

## Result

`pack/datapacks/parts/military_airbase_rot.nbt` (sha256 `82369c7320d4395384ff26d72aba66d0f1354356a17f79b3fe0eaedf341def5d`,
201,191 bytes, size 164 x 35 x 457, 69,762 blocks, 66 palette states, no block nbt, no entities, DataVersion 3955)
placed with

    place template terra:military_airbase_rot -1132 69 4600 none

gives, cell for cell and block entity for block entity, what the original gives with

    place template terra:military_airbase -969 69 4600 clockwise_90

It needs only its own 330 chunks loaded (chunk x -71..-61, z 287..316):

    forceload add -1136 4592 -961 4847      (176 chunks)
    forceload add -1136 4848 -961 5071      (154 chunks)

In a datapack the file goes to `data/terra/structure/military_airbase_rot.nbt` (`structure`, singular, in 1.21.1).
The game answers `Loaded template "terra:military_airbase_rot" at -1132, 69, 4600`; while a chunk of the box is not
loaded yet it answers `That position is not loaded` and places nothing, so a caller repeats the command until the first
reply shows.

## Why a copy

`place template <id> <pos> clockwise_90` first requires every chunk of pos .. pos + UNROTATED size (457 x 35 x 164)
to be loaded: x -969..-512, z 4600..4764, about 319 chunks of open sea east of the base beside the base's own
(PlaceCommand.placeTemplate -> checkLoaded, read from the server jar). Seen in the lab: with only the base's own area
force-loaded the original is refused (`That position is not loaded`, four times in two server runs), the copy is placed.

## How the copy is made (variant R, pure rotation)

`scripts/terrain/rotate_template.py` writes the same file as the original with three changes:
`size` [457, 35, 164] -> [164, 35, 457]; every block's `pos` (x, y, z) -> (163 - z, y, x); every palette entry's
Properties replaced by what the game's own `BlockState.rotate(CLOCKWISE_90)` returns for it. Palette order, block order,
state indexes, tag names, tag types and key order are the original's.

The rotated states are not computed by the script. `scripts/terrain/RotateStates.java` runs the game's code (the
Minecraft 1.21.1 server jar, no world) on each of the 66 palette entries and writes a table
(`docs/airbase/template-proof/rotate_CLOCKWISE_90.tsv`); the script only copies from it. 27 states change under
rotate() (3,121 blocks use them): facing of ladders, doors, beds, barrels, chests, stairs, buttons, lecterns, anvils,
the furnace and stonecutter, and iron bars east/west <-> north/south.

This is the state the game holds for a block right BEFORE it touches the world: StructureTemplate.placeInWorld calls
`state.mirror(..).rotate(rotation)` and then `setBlock`. rotate() cannot look at neighbours: its signature is
`rotate(BlockState, Rotation)`, without a world or a position. For walls (WallBlock.rotate) and for iron bars and fences
(CrossCollisionBlock.rotate; IronBarsBlock and FenceBlock do not override it) the CLOCKWISE_90 case only moves the four
side values: north <- west, east <- north, south <- east, west <- south (javap extract:
`docs/airbase/template-proof/rotate_extract.txt`).

26 blocks end up different in the world from what the file holds, with the original and with the copy alike, because
the game updates shapes after placing: 16 iron bars (8 gain a side toward a full block, 8 lose a side that points into
air), 8 polished deepslate walls (north none -> low, beside a full block), 2 spruce fences (gain south toward wool).
The file must NOT hold those end states (see "The dead end").

## What the game does with a template (read from the jar, StructureTemplate)

- On load the block list is SORTED: three groups (full cubes; other shapes; blocks with nbt), each by y, then x, then z
  of the template's own coordinates (`buildInfoList`: comparingInt(pos.getY).thenComparingInt(pos.getX)
  .thenComparingInt(pos.getZ); `addToLists`: full = !hasDynamicShape && isCollisionShapeFullBlock). The order in the
  file therefore has no effect. It also means the copy is processed in another world order than the original
  (world x then z, instead of world z then x backwards); only y-before-everything is common to both.
- placeInWorld: (1) every block `setBlock(pos, rotated state, 2)`, which sends shape updates to the six neighbours;
  (2) `updateShapeAtEdge`: faces between a template block and a cell that is not in the template; (3) every block in
  list order `Block.updateFromNeighbourShapes`, written back with flag 16, i.e. WITHOUT telling its neighbours.
- So a result can depend on the order only where a block's shape depends on a neighbour that is still going to change.
  In this structure that is one spot: a pole of 9 polished deepslate walls at copy cells (14, 2..10, 229) with a full
  block north of y 2..9. Pass (3) goes up the pole (y first in both orders), and each wall is settled while the wall
  above it is still a bare post, so its north side becomes `low`, not `tall`. Bars and fences take each side from the
  kind of the neighbour only, so their end state does not depend on the order. Other touching pairs of non-full blocks
  (bars-bars, slabs, beds, doors, ladders, 11 straight stairs all facing one way) have nothing order-dependent.
  This was the prediction; the lab runs below are the proof.

## Proof (lab world = copy of the real site, pack Create Ultimate Selection 2 13.9.0, NeoForge 21.1.268)

All comparisons: `scripts/terrain/compare_template.py`, straight from the region files after a clean stop; every one
of the 2,623,180 cells of the 164 x 35 x 457 box: block id and every property (typed NBT of the palette entry); block
entities: same cells, same NBT without x, y, z. Reports in `docs/airbase/template-proof/`.

| what | result |
|---|---|
| S1 original clockwise_90, open air y 200 (run 1) vs R copy `none`, open air y 160 (run 3) | 0 cells differ, 127 of 127 block entities equal (`proofR_S1_R`) |
| G1 original clockwise_90 on a dirt floor (run 1) vs RG copy on a grass floor, structure y 120 (run 3) | 0 cells, 127 of 127 (`proofR_G1_RG`) |
| S2 original clockwise_90, open air y 240, SAME server run as R, vs R | 0 cells, 127 of 127 (`proofR_S2_R`) |
| S2 vs RG | 0 cells, 127 of 127 (`proofR_S2_RG`) |
| control: S1 (run 1) vs S2 (run 3), both the original | 0 cells, 127 of 127 (`control_S1_S2`) |
| the file placed in the lab vs the file here | same sha256 (zip entry read back) |
| one cell around each box, and the floor | all air, floor 74,948 of 74,948 grass blocks, no block entity outside, no entity (no popped-off item) (`shell_check`) |

Each box holds 69,762 blocks (the original's count) in 71 states. Block entities: 56 barrels, 6 chests, 60 bed halves,
3 lecterns, 2 blast furnaces, all empty defaults (the original stores no block nbt at all).

Console of run 3 (`cycle3.log`): 330 chunks force-loaded (`Marked 176` + `Marked 154`), `execute if loaded` passed at
both corners of the box and failed at three points of the far sea; original + clockwise_90:
`That position is not loaded`; copy: `Loaded template "terra:military_airbase_rot" at -1132, 160, 4600` (rotation
`none` written out) and `... at -1132, 120, 4600` (rotation left out); far-sea probe failed again and the original was
refused again; only then was the far sea loaded for the control S2
(`Loaded template "terra:military_airbase" at -969, 240, 4600`).

The bottom layer: layer 0 of the structure is 51,625 full cubes (concrete, grass block, smooth stone, stone bricks,
planks, froglights, sea lantern, andesite), nothing in it depends on the ground below; open air, dirt floor and grass
floor give the same result (S1 = G1 = RG).

## The dead end (kept as a warning)

The first idea was to CAPTURE the pre-rotated copy from the world after the game had placed the original with
clockwise_90 (`scripts/terrain/capture_template.py`). That file holds the END states of the 26 updated blocks. Placed
with `none` it differed from the original's result in 7 cells: the walls of the pole at y 2..8 came out north=`tall`
instead of `low`, because each wall now saw a wall above that already had its arm. A hybrid (the capture with the
walls put back to raw) is identical too (`hedge_S1_H`), but the pure rotation is the one to use: it makes the game
repeat exactly what it does with the original.

## Not covered here

- Water or terrain inside the box on the real ground: a waterloggable block (bars, fences, walls, slabs, stairs,
  ladders, chests, lanterns) placed into a water source becomes waterlogged, and bars, fences and walls join any solid
  neighbour that the terrain leaves beside them. Both happen with the original as well; the lab runs were in air.
- Loading in a datapack function is not tested here (console commands were used); `forceload` loads over several
  ticks, so the place command has to be retried until it answers `Loaded template`.
- What happens later with players near (random ticks: for example grass under a solid block turning to dirt, known
  game behaviour, not read from the jar here) is the same for either file and did not occur in the lab (no player; the
  grass floor was read back whole).

## Rebuild

    CP=<Minecraft 1.21.1 server jar and its libraries>
    javac -cp "$CP" -d out scripts/terrain/RotateStates.java
    java -Xmx400m -cp "out:$CP" RotateStates military_airbase.nbt CLOCKWISE_90 > rotate_CLOCKWISE_90.tsv
    python3 scripts/terrain/rotate_template.py --original military_airbase.nbt --table rotate_CLOCKWISE_90.tsv \
        --out military_airbase_rot.nbt

The output is reproducible (gzip without a time stamp): the same sha256 every time. Original used:
`military_airbase.nbt` sha256 `ccf247c8b3866fd9d23e6b21a0995809d734b059647822a0f489cf7d7be861c8`.
Other tools: `nbt_typed.py` (typed NBT reader and writer, byte-exact on the structure and on 1,024 chunks),
`compare_template.py` (the comparisons above), `capture_template.py` (the first idea; still useful to read a placed
structure back from a world).
