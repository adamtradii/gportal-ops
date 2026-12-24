# structure_file: military_airbase.nbt (read-only findings, 2026-12-24)

S = /tmp/claude-0/s/964308353904/scratchpad. All scripts and raw outputs are in S/wf/structure_file/.
Jars: SRG = S/labsrv/libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar,
PATCHED = S/labsrv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar.

## 0. Three things the brief did not know

1. **The running code for 1,613 classes is in PATCHED, not SRG.** PATCHED holds the mod loader's rewritten copies of
   StructureTemplate, Block, BlockBehaviour(+BlockStateBase), BlockState, Level, LevelChunk, ServerLevel, DoorBlock, ChestBlock,
   SpreadingSnowyDirtBlock, Blocks, SharedConstants, BlockEntity (bytes differ from SRG; patched.py). Not patched (SRG is the
   running code): StructureTemplateManager, StructurePlaceSettings, PlaceCommand, NbtUtils, DataFixTypes, IronBarsBlock,
   FenceBlock, WallBlock, LadderBlock, BedBlock, ButtonBlock, LanternBlock, StairBlock, Rotation.
   For the methods used here the patched code is equivalent: StructureTemplate.load / loadPalette differ only `ldc` -> `ldc_w`,
   transform only in case order, placeInWorld has the same call sequence (mdiff2.py, piw2.txt); Block.updateFromNeighbourShapes,
   isExceptionForConnection, ChestBlock.updateShape/rotate have identical instructions.
2. **The file was not written by Minecraft or Create.** gzip header `1f 8b 08 08 a1 a9 2c 6b 02 ff` + `military_airbase.nbt\0`:
   FLG=8 (FNAME), MTIME 1798089121 = 2026-12-24 05:12:01 UTC, XFL 2, OS 255 (gz.py). Java's writer gives FLG 0 / MTIME 0
   (the neighbour file m_earthworm_2.nbt has `1f8b08000000000000ff`). Blocks are stored in y, z, x order (x fastest; 1,268 order
   breaks against the game's y,x,z sort), and no block carries `nbt` although 127 are block-entity blocks. So the states were
   never normalised by a game: 26 of them are not what the game computes (section 5).
3. **A real placement of this exact file with the full pack already exists** in the template helper's lab snapshot
   S/template/c1/region (console S/template/c1/out.txt lines 3466-3467:
   `Loaded template "terra:military_airbase" at -969, 200, 4600` and `... at -969, 120, 4600`, both clockwise_90).
   labcmp.py compares my static prediction (rotate rule + the 26 changes) with that world:
   `S1 open air y200 : structure cells 69762 match prediction 69762 mismatch 0 | predicted-change cells confirmed 26 of 26 |
   non-air cells elsewhere in the 164x35x457 box 0 | block entities {chest 6, blast_furnace 2, barrel 56, bed 60, lectern 3}`
   and the same line for `G1 on dirt floor y120`. No `Unable to read property` line in that console log.

## Q1. Top-level tags, DataVersion, datafixers

sha256 file = zip member = `ccf247c8b3866fd9d23e6b21a0995809d734b059647822a0f489cf7d7be861c8` (198,684 bytes; h.py prints
`same bytes: True`). Uncompressed 2,516,027 bytes, fully consumed by the typed reader (tnbt.py, q1.py):

| tag | type | value |
|---|---|---|
| (root) | Compound, name "" | |
| size | List of Int, 3 | 457, 35, 164 |
| entities | List of Compound, 0 | empty |
| blocks | List of Compound, 69,762 | every entry exactly {pos: List of Int[3], state: Int}; no `nbt` anywhere |
| palette | List of Compound, 66 | 40 entries {Name: String, Properties: Compound of String}, 26 entries {Name} |
| DataVersion | Int | 3955 |

No `palettes`, no author, nothing Create-specific. Block positions x 0..456, y 0..32, z 0..163 (layers 33 and 34 are empty
although size y = 35). No duplicate positions, no duplicate palette entries, all 66 entries used.

Game data version: `public static final int WORLD_VERSION = 3955;` (SharedConstants, SRG and PATCHED) and
`"world_version": 3955` in version.json of server-1.21.1-20240808.144430-extra.jar.

Loader, SRG StructureTemplateManager.readStructure(CompoundTag):
```
 9: sipush        500
12: invokestatic  #640  // Method net/minecraft/nbt/NbtUtils.getDataVersion:(Lnet/minecraft/nbt/CompoundTag;I)I
21: getstatic     #646  // Field net/minecraft/util/datafix/DataFixTypes.STRUCTURE
30: invokevirtual #650  // Method net/minecraft/util/datafix/DataFixTypes.updateToCurrentVersion:(Lcom/mojang/datafixers/DataFixer;Lnet/minecraft/nbt/CompoundTag;I)Lnet/minecraft/nbt/CompoundTag;
33: invokevirtual #653  // Method .../StructureTemplate.load:(Lnet/minecraft/core/HolderGetter;Lnet/minecraft/nbt/CompoundTag;)V
```
DataFixTypes.updateToCurrentVersion -> update(fixer, tag, version, currentVersion()) -> DataFixer.update.
datafixerupper-8.0.16.jar, DataFixerUpper.update(TypeReference, Dynamic, int, int):
```
 0: iload_3
 1: iload         4
 3: if_icmpge     89      <- version >= newVersion: skip everything
...
89: aload_2
90: areturn               <- the input is returned unchanged
```
3955 >= 3955, so no fixer runs and no name or state can be rewritten by datafixers.

What the loader reads (PATCHED StructureTemplate.load, same as SRG): `getList("size", 3)`, `getList("blocks", 10)`,
`contains("palettes", 9)` else `getList("palette", 10)`, `getList("entities", 10)`; per block `getList("pos", 3)`,
`getInt("state")`, optional `nbt`. All types in the file match.

NbtUtils.readBlockState (SRG): an id that is not registered becomes AIR with no log line
(`36: HolderGetter.get ... 43: Optional.isEmpty ... 49: getstatic Blocks.AIR`), an unknown property name is skipped
(`153: ifnull 173`), an unparsable value logs `Unable to read property: {} with value: {} for blockstate: {}`.
Not triggered here: all 66 ids are `minecraft:`, and the lab world shows every cell with the expected state.

The loader re-sorts the blocks (addToLists / buildInfoList, PATCHED): blocks with nbt last; `!hasDynamicShape &&
isCollisionShapeFullBlock` first; the rest in between; each list by Y, then X, then Z. The file's own order does not matter.

## Q2. Palette and special blocks

Full table with counts: section "Palette" below. All 66 ids are vanilla `minecraft:`.

- **waterlogged=true: none.** 14 entries have the property, all `false` (misc.py: `{'-': 52, 'false': 14}`); no other boolean
  is true except connection sides, wall `up` and lantern `hanging`. The file places no water.
- **But existing water would waterlog them.** `/place template` uses default settings: StructurePlaceSettings.<init>
  `26: getstatic LiquidSettings.APPLY_WATERLOGGING / 29: putfield liquidSettings`; placeInWorld reads
  `ServerLevelAccessor.getFluidState` before `setBlock`, then `LiquidBlockContainer.placeLiquid`;
  SimpleWaterloggedBlock.placeLiquid: `13: ifne 82` (not already waterlogged), `21: getstatic Fluids.WATER / 24: if_acmpne 82`
  -> `42: iconst_1 ... setValue(WATERLOGGED) ... 53: setBlock`. 3,434 blocks of the file are waterloggable
  (iron bars 2,895, slabs 350, ladders 78, walls 54, lanterns 27, fences 12, stairs 11, chests 6, lightning rod 1), all at
  layers 1..29 = world y 70..98. Fresh copy: 0 water cells at y 69..103 inside the footprint columns (site.py).
- **No air in the palette.** The template clears nothing. Any block already standing in the 164 x 35 x 457 box where the file
  has no block stays. Fresh copy today, inside the footprint columns at y 69..103 where the file has no block: 42,430 non-air
  cells (grass_block 42,354, almost all the slab surface at y 70; spruce_stairs 17, thorium/coal/lead/zinc ore 47, dirt 7, dark_oak_fence 3,
  carved_pumpkin 1, oak_planks 1). After lab run 1 the same cells were all air except the 13 torches (site.py).
- **Doors:** 6 spruce + 4 iron, every lower half has its upper half directly above with equal facing/hinge/open/powered, and a
  full block below (polished_andesite, spruce_planks, stone_bricks, grass_block) (support.py).
- **Beds:** 30 green beds = 30 head + 30 foot, each partner present in the right direction with the same facing; all on spruce_planks.
- **Support:** 78 ladders (block behind: spruce_planks 28, white_concrete 37, red_concrete 8, gray_stained_glass 4,
  polished_deepslate 1), 8 wall buttons (polished_deepslate 4, cyan_terracotta 4), 27 hanging lanterns (block above:
  polished_deepslate 12, green_concrete 8, dark_oak_planks 4, stone_bricks 2, green_terracotta 1), 2 anvils on
  polished_andesite, lightning rod at (243,29,113) on iron_block. All supports are full cubes; 0 failures.
- **Chests:** 6, all `type=single`, none next to another chest. No double chest.
- **Stairs:** 8 polished_blackstone (facing south, top) + 3 dark_oak (facing south, bottom), all `shape=straight`; all face
  the same way, so the game keeps them straight.
- **Connections are stored, and 26 are not what the game computes**: iron bars only exist as `east+west` (2,343) or
  `north+south` (552); fences (12) and walls (54) are stored with no connection at all. Recomputing with the game's rules
  (conn.py, wallfence.py): 2,879 of 2,895 bars agree; 16 bars, 8 walls and 2 fences change (section 5).
- **Grass under blocks:** 272 layer-0 grass_block cells have an opaque block on top (grass 198, stone_bricks 50,
  polished_deepslate 24); they turn to dirt with random ticks later (cosmetic, hidden).

## Q3. Block entities

No block in the file has an `nbt` tag (q1.py: `block entry shapes Counter({(('pos','List<Int>'),('state','Int')): 69762})`).
So no Items, no LootTable, no mod reference. Block-entity blocks in the file: barrel 56, chest 6, green_bed 60 halves,
blast_furnace 2, lectern 3 = 127. The game creates empty defaults (be.py on the lab world):
`60 bed {keepPacked:0}`, `56 barrel {Items:[] , keepPacked:0}`, `6 chest {Items:[], keepPacked:0}`, `3 lectern {keepPacked:0}`,
`2 blast_furnace {BurnTime 0, CookTime 0, CookTimeTotal 0, Items [], RecipesUsed {}}`.

## Q4. Geometry

- Rectangle 457 x 164 = 74,948 columns. Footprint (any block) = 51,625 columns = columns with a layer-0 block.
  **Footprint columns with no layer-0 block: 0** (q4.py). Nothing can show a hole under the airbase.
- Footprint shape: x 0..456 for z 0..80 (37,017) plus x 140..315 for z 81..163 (14,608). The 23,323 empty columns are
  z 81..163 with x 0..139 and x 316..456. World (clockwise_90 at -969 69 4600): x = -969 - sz, z = 4600 + sx, so the full
  part is x -1049..-969, z 4600..5056 and the stem is x -1132..-1050, z 4740..4915.
- Layer 0 = 51,625 full cubes: gray_concrete 21,405, grass_block 9,169, light_gray_concrete 5,957, smooth_stone 4,034,
  white_concrete 3,614, polished_andesite 3,521, yellow_concrete 1,539, stone_bricks 1,336, spruce_planks 656, froglights 242,
  sea_lantern 109, black_concrete 43. 44,605 columns have nothing above layer 0.
- **Layer 0 is the ground surface itself** (lawn, runway, floors); walls start at layer 1; there is no foundation below and
  no air. It fits flush only if the ground around it has its top at the same y as layer 0 (y 69 in the plan); what lies
  under layer 0 (y 68) is never seen.
- Outer ring of the footprint (1,236 columns): layer 0 only (grass 1,123, gray_concrete 59, verdant_froglight 44,
  white_concrete 8, yellow_concrete 2), nothing at layer >= 1. The perimeter wall (stone_bricks + iron bars) stands one
  column inside. No connectable block touches the outside.
- The rear gate: road of gray_concrete at sx 238..248 through the fence line sz 161 to the edge sz 163
  = world z 4838..4848 at x -1130..-1132; gate hut walls sx 250..254, sz 156..160 (roof at layer 4: sx 249..255, sz 155..161); striped gate posts at (237,159) and (249,159).

## Q5. clockwise_90

Position: PATCHED StructureTemplate.transform, switch map `COUNTERCLOCKWISE_90 -> 1, CLOCKWISE_90 -> 2, CLOCKWISE_180 -> 3`
(StructureTemplate$1), case 2:
```
146: new BlockPos
150: iload 8 / 152: iload 9 / 154: iadd / 155: iload 6 / 157: isub      -> x' = px + pz - z   (locals: 4 = x, 5 = y, 6 = z, 8 = pivot x, 9 = pivot z)
158: iload 5
160: iload 9 / 162: iload 8 / 164: isub / 165: iload 4 / 167: iadd      -> z' = pz - px + x
```
Pivot is BlockPos.ZERO, so (x,y,z) -> (-z, y, x), then + (-969, 69, 4600).
Direction: Rotation.rotate `ordinal 1 (CLOCKWISE_90) -> 54: Direction.getClockWise`; Direction.getClockWise
`2 (NORTH) -> EAST, 3 (SOUTH) -> WEST, 4 (WEST) -> NORTH, 5 (EAST) -> SOUTH`; Y axis returned unchanged.
State: PATCHED BlockStateBase.rotate = `getBlock().rotate(asState(), rotation)`; base BlockBehaviour.rotate = `aload_1; areturn`.

Classes of the palette that implement rotate (javap, jp/*.txt): CrossCollisionBlock (iron bars, fence; case 3 = CLOCKWISE_90:
`NORTH <- WEST, EAST <- NORTH, SOUTH <- EAST, WEST <- SOUTH`), WallBlock, LadderBlock, DoorBlock, HorizontalDirectionalBlock
(bed, button), BarrelBlock, ChestBlock, AnvilBlock, StonecutterBlock, AbstractFurnaceBlock (blast furnace), LecternBlock,
StairBlock, RodBlock (lightning rod), RotatedPillarBlock (froglights, log). No rotate needed: SlabBlock, LanternBlock,
GrassBlock, plain blocks, stained glass, tables.

27 palette states change (table below, column "after clockwise_90"): 2 ladders, 6 door states, 4 bed states, 4 barrels
(the `facing=up` barrel stays), chest, stonecutter, anvil, blast furnace, 2 iron bars (they swap), 2 buttons, 2 stairs, lectern.
39 stay the same (no direction, `axis=y`, `facing=up`, or all sides equal). All are vanilla; every state maps to a valid state
of the same block; nothing is inexpressible. Proof by result: 69,762 of 69,762 cells in the lab world equal this rule plus
the 26 neighbour changes.

### The neighbour pass (why 26 cells differ from the file)

PATCHED placeInWorld, after all blocks are set with flag 2:
```
 833: invokevirtual StructurePlaceSettings.getKnownShape:()Z      (false for /place template)
 965: invokestatic  updateShapeAtEdge
1032: invokestatic  Block.updateFromNeighbourShapes
1051: bipush -2 / 1053: iand / 1054: bipush 16 / 1056: ior / 1057: invokeinterface ServerLevelAccessor.setBlock
1071: invokeinterface ServerLevelAccessor.blockUpdated
```
Rules: IronBarsBlock.attachsTo = `!isExceptionForConnection && sturdy face || instanceof IronBarsBlock || BlockTags.WALLS`;
FenceBlock.connectsTo = `!isExceptionForConnection && sturdy || isSameFence || fence gate`;
WallBlock.connectsTo = `BlockTags.WALLS || !exception && sturdy || IronBarsBlock || fence gate`, makeWallState LOW unless the
block above covers the arm.
- 6 bars at (1,2..4,3) and (455,2..4,3): `south` true -> false (fence end, nothing south).
- 2 bars at (249,2..3,161): `west` true -> false (gate opening).
- 8 bars at (250,251,252,254; 2..3; 161): `north` false -> true (hut wall polished_deepslate behind the fence).
- 8 walls at (229,2..9,149): `west` none -> low (polished_deepslate at x 228). Each is computed once, bottom-up, while the
  wall above still has no arm, so all eight end as `low` (a natural rebuild would give `tall` under an arm). Cosmetic.
- 2 fences at (100,6,59) and (356,6,59): `east` false -> true (orange_wool of the windsock).
World-frame states are in the table "The 26 cells" below. Everything else keeps its stored (rotated) state; no block is removed.

## Q6. Mega torch cells

Table "Mega torch cells" below. Row A (sz 59): all eight on grass_block, nothing above, nothing at layers 1..3 within 3;
nearest block at layer >= 1 is 12 away for sx 88 (windsock pole at sx 100) and 8 away for sx 368 (windsock sx 356..360),
more than 12 for the rest. Only layer-0 difference within 3: one sea_lantern at (dx +2, dz +3) of each cell.

Row B (sz 158), within 3 at layers 1..3 (q6.py):
- sx 144: perimeter wall at sx 141 (dx -3: stone_bricks layer 1, iron bars layers 2..4, deepslate posts) and at sz 161 (dz +3).
- sx 200: wall at sz 161 only (dz +3).
- sx 256: gate hut. spruce_door lower (254,1,158) and upper (254,2,158) at dx -2, dz 0 (the torch stands in front of the
  door with one free cell between); polished_deepslate walls at dx -2 and -3, gray_stained_glass at dx -3; green_terracotta roof at
  layer 4 reaches sx 255 (dx -1). Wall at sz 161 (dz +3). (The hut lantern (252,3,158) is 4 away.)
- sx 312: iron bars at sx 314 (dx +2), layers 2..4 on stone_bricks; wall at sz 161 (dz +3).

Facts for a better row B (q6b.py, q6c.py; "clear" = Chebyshev distance to the nearest block at any layer >= 1):
- With the four columns kept exactly (sx 144, 200, 256, 312) the only rows where all four cells are grass with nothing above
  are sz 156..160 and 162..163 (and 0, 2..4, 56..62 in the main part). None reaches clear >= 3: sx 256 is 1 from the hut roof
  and 2 from the door on every row 156..160, sx 312 is 2 from the bars on every row.
- A common shift of all four cannot work: sx 312 needs dx <= -1, sx 256 needs dx >= +2 (west of the hut is the road, not grass).
- Smallest per-torch shifts for clear >= 3: **sx 144, 200, 258, 311** (dx 0, 0, +2, -1) on sz 158 (clear 3,3,3,3),
  sz 157 (3,4,3,3) or sz 156 (3,5,3,3). World on sz 158: x -1127, z 4744, 4800, 4858, 4911. Door then 4 away.
- Smallest shifts for clear >= 4: **sx 145, 200, 259, 310** (dx +1, 0, +3, -2) on sz 157 (clear 4,4,4,4) or sz 156 (4,5,4,4).
  World on sz 157: x -1126, z 4745, 4800, 4859, 4910. Not possible on sz 158 (wall at sz 161 is 3 away).
- The grass strip is only sz 156..160 (road sz 151..155 north of it, wall sz 161 south of it).
- Row A can follow: (145,59), (258,59), (259,59), (310,59), (311,59) are all grass, nothing above, clear > 12. Moving the
  matching row-A torches by the same dx keeps both rows on the same columns.

## Mods that hook this code (mixscan.py, mixdet.py)

334 jars, 446 mixin configs, 4,096 mixin classes read. Hooks into StructureTemplate.placeInWorld: ars_nouveau (HEAD: sets
IGNORE_WATERLOGGING only if its own processor is in the settings), blueprint (replaces the BlockState through
StructureRepaletterManager.getBlockState), chisels-and-bits lib (around BlockEntity.loadWithComponents: only for blocks with
nbt), create_pattern_schematics (setBlock redirect that calls the original), electroenergetics (wire list, no cancel),
loconautics (beginPlacing/endPlacing around the call). Into load / loadPalette: copycats (migration), electroenergetics,
sable. Into StructureTemplateManager.get: blueprint, modernfix. Into processBlockInfos: Create-Structures-Arise.
moonlight hooks PlaceCommand.placeStructure only. Their bodies were not all read; the lab placement with the same jars shows
the net result on this file is the vanilla one.

## Not verified

- Placement at the real target (y 69 on the prepared ground, real entities and Sable sub-levels present). The lab placements
  were at y 200 (open air) and y 120 (dirt floor) at the same x, z.
- Blueprint's repaletter conditions (read only the hook, not the manager). Lab: no replacement at y 120 / 200.
- Who or what wrote the file (only the gzip header and the block order were read).
- isFaceSturdy / canSupportCenter were not run for partial shapes: not needed, every support and every bar neighbour in the
  file is a full cube, a bar, or empty.

## Palette (index, count, layers, state) and its state after clockwise_90

| # | count | layers | stored state | after clockwise_90 | class |
|---|---|---|---|---|---|
| 0 | 9747 | 0..6 | grass_block[snowy=false] | same | GrassBlock |
| 1 | 2823 | 0..5 | stone_bricks | same | Block (no properties) |
| 2 | 21405 | 0..0 | gray_concrete | same | Block (no properties) |
| 3 | 171 | 0..0 | ochre_froglight[axis=y] | same | RotatedPillarBlock |
| 4 | 4646 | 0..32 | white_concrete | same | Block (no properties) |
| 5 | 44 | 0..0 | verdant_froglight[axis=y] | same | RotatedPillarBlock |
| 6 | 1555 | 0..7 | yellow_concrete | same | Block (no properties) |
| 7 | 5957 | 0..0 | light_gray_concrete | same | Block (no properties) |
| 8 | 179 | 0..27 | sea_lantern | same | Block (no properties) |
| 9 | 4034 | 0..0 | smooth_stone | same | Block (no properties) |
| 10 | 27 | 0..0 | pearlescent_froglight[axis=y] | same | RotatedPillarBlock |
| 11 | 3530 | 0..1 | polished_andesite | same | Block (no properties) |
| 12 | 63 | 0..9 | black_concrete | same | Block (no properties) |
| 13 | 776 | 0..7 | spruce_planks | same | Block (no properties) |
| 14 | 12 | 1..6 | spruce_fence[east=false,north=false,south=false,waterlogged=false,west=false] | same | FenceBlock (CrossCollisionBlock.rotate) |
| 15 | 160 | 1..11 | spruce_log[axis=y] | same | RotatedPillarBlock |
| 16 | 50 | 1..22 | ladder[facing=north,waterlogged=false] | ladder[facing=east,waterlogged=false] | LadderBlock |
| 17 | 2892 | 1..14 | green_terracotta | same | Block (no properties) |
| 18 | 3077 | 1..27 | polished_deepslate | same | Block (no properties) |
| 19 | 5 | 1..1 | spruce_door[facing=south,half=lower,hinge=left,open=false,powered=false] | spruce_door[facing=west,half=lower,hinge=left,open=false,powered=false] | DoorBlock |
| 20 | 5 | 1..1 | bookshelf | same | Block (no properties) |
| 21 | 3 | 1..1 | cartography_table | same | Block (no properties) |
| 22 | 438 | 1..3 | cyan_terracotta | same | Block (no properties) |
| 23 | 14 | 1..1 | green_bed[facing=north,occupied=false,part=head] | green_bed[facing=east,occupied=false,part=head] | BedBlock (HorizontalDirectionalBlock.rotate) |
| 24 | 14 | 1..1 | green_bed[facing=north,occupied=false,part=foot] | green_bed[facing=east,occupied=false,part=foot] | BedBlock (HorizontalDirectionalBlock.rotate) |
| 25 | 28 | 1..7 | ladder[facing=west,waterlogged=false] | ladder[facing=north,waterlogged=false] | LadderBlock |
| 26 | 16 | 1..1 | green_bed[facing=south,occupied=false,part=foot] | green_bed[facing=west,occupied=false,part=foot] | BedBlock (HorizontalDirectionalBlock.rotate) |
| 27 | 16 | 1..1 | green_bed[facing=south,occupied=false,part=head] | green_bed[facing=west,occupied=false,part=head] | BedBlock (HorizontalDirectionalBlock.rotate) |
| 28 | 22 | 1..2 | barrel[facing=up,open=false] | same | BarrelBlock |
| 29 | 6 | 1..1 | crafting_table | same | Block (no properties) |
| 30 | 6 | 1..1 | chest[facing=north,type=single,waterlogged=false] | chest[facing=east,type=single,waterlogged=false] | ChestBlock |
| 31 | 4 | 1..1 | barrel[facing=south,open=false] | barrel[facing=west,open=false] | BarrelBlock |
| 32 | 4 | 1..1 | smithing_table | same | Block (no properties) |
| 33 | 8 | 1..1 | barrel[facing=east,open=false] | barrel[facing=south,open=false] | BarrelBlock |
| 34 | 8 | 1..1 | barrel[facing=west,open=false] | barrel[facing=north,open=false] | BarrelBlock |
| 35 | 4 | 1..1 | iron_door[facing=north,half=lower,hinge=left,open=false,powered=false] | iron_door[facing=east,half=lower,hinge=left,open=false,powered=false] | DoorBlock |
| 36 | 14 | 1..1 | barrel[facing=north,open=false] | barrel[facing=east,open=false] | BarrelBlock |
| 37 | 2 | 1..1 | stonecutter[facing=north] | stonecutter[facing=east] | StonecutterBlock |
| 38 | 2 | 1..1 | anvil[facing=east] | anvil[facing=south] | AnvilBlock |
| 39 | 2 | 1..1 | blast_furnace[facing=north,lit=false] | blast_furnace[facing=east,lit=false] | BlastFurnaceBlock (AbstractFurnaceBlock.rotate) |
| 40 | 1 | 1..1 | spruce_door[facing=west,half=lower,hinge=left,open=false,powered=false] | spruce_door[facing=north,half=lower,hinge=left,open=false,powered=false] | DoorBlock |
| 41 | 2343 | 2..4 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | IronBarsBlock (CrossCollisionBlock.rotate) |
| 42 | 552 | 2..4 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | IronBarsBlock (CrossCollisionBlock.rotate) |
| 43 | 54 | 2..10 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | same | WallBlock |
| 44 | 428 | 2..16 | gray_stained_glass | same | Block (no properties) |
| 45 | 5 | 2..2 | spruce_door[facing=south,half=upper,hinge=left,open=false,powered=false] | spruce_door[facing=west,half=upper,hinge=left,open=false,powered=false] | DoorBlock |
| 46 | 3 | 2..2 | red_wool | same | Block (no properties) |
| 47 | 4 | 2..2 | stone_button[face=wall,facing=north,powered=false] | stone_button[face=wall,facing=east,powered=false] | ButtonBlock (HorizontalDirectionalBlock.rotate) |
| 48 | 4 | 2..2 | iron_door[facing=north,half=upper,hinge=left,open=false,powered=false] | iron_door[facing=east,half=upper,hinge=left,open=false,powered=false] | DoorBlock |
| 49 | 4 | 2..2 | stone_button[face=wall,facing=south,powered=false] | stone_button[face=wall,facing=west,powered=false] | ButtonBlock (HorizontalDirectionalBlock.rotate) |
| 50 | 1 | 2..2 | spruce_door[facing=west,half=upper,hinge=left,open=false,powered=false] | spruce_door[facing=north,half=upper,hinge=left,open=false,powered=false] | DoorBlock |
| 51 | 27 | 3..20 | lantern[hanging=true,waterlogged=false] | same | LanternBlock (no rotate) |
| 52 | 175 | 3..31 | red_concrete | same | Block (no properties) |
| 53 | 250 | 5..10 | polished_deepslate_slab[type=bottom,waterlogged=false] | same | SlabBlock (no rotate) |
| 54 | 3704 | 5..15 | green_concrete | same | Block (no properties) |
| 55 | 4 | 6..6 | orange_wool | same | Block (no properties) |
| 56 | 4 | 6..6 | white_wool | same | Block (no properties) |
| 57 | 148 | 8..12 | dark_oak_planks | same | Block (no properties) |
| 58 | 4 | 8..8 | smooth_stone_slab[type=bottom,waterlogged=false] | same | SlabBlock (no rotate) |
| 59 | 35 | 8..29 | iron_block | same | Block (no properties) |
| 60 | 96 | 12..12 | dark_oak_slab[type=top,waterlogged=false] | same | SlabBlock (no rotate) |
| 61 | 8 | 23..23 | polished_blackstone_stairs[facing=south,half=top,shape=straight,waterlogged=false] | polished_blackstone_stairs[facing=west,half=top,shape=straight,waterlogged=false] | StairBlock |
| 62 | 3 | 23..23 | lectern[facing=south,has_book=false,powered=false] | lectern[facing=west,has_book=false,powered=false] | LecternBlock |
| 63 | 3 | 23..23 | dark_oak_stairs[facing=south,half=bottom,shape=straight,waterlogged=false] | dark_oak_stairs[facing=west,half=bottom,shape=straight,waterlogged=false] | StairBlock |
| 64 | 132 | 24..26 | light_blue_stained_glass | same | Block (no properties) |
| 65 | 1 | 29..29 | lightning_rod[facing=up,powered=false,waterlogged=false] | same | LightningRodBlock (RodBlock.rotate) |

## Blocks per layer

| layer | world y | blocks |
|---|---|---|
| 0 | 69 | 51625 |
| 1 | 70 | 2394 |
| 2 | 71 | 2019 |
| 3 | 72 | 1935 |
| 4 | 73 | 1985 |
| 5 | 74 | 1094 |
| 6 | 75 | 947 |
| 7 | 76 | 901 |
| 8 | 77 | 447 |
| 9 | 78 | 691 |
| 10 | 79 | 376 |
| 11 | 80 | 400 |
| 12 | 81 | 575 |
| 13 | 82 | 750 |
| 14 | 83 | 943 |
| 15 | 84 | 1850 |
| 16 | 85 | 49 |
| 17 | 86 | 25 |
| 18 | 87 | 25 |
| 19 | 88 | 25 |
| 20 | 89 | 26 |
| 21 | 90 | 49 |
| 22 | 91 | 169 |
| 23 | 92 | 62 |
| 24 | 93 | 48 |
| 25 | 94 | 48 |
| 26 | 95 | 48 |
| 27 | 96 | 225 |
| 28 | 97 | 6 |
| 29 | 98 | 2 |
| 30 | 99 | 7 |
| 31 | 100 | 9 |
| 32 | 101 | 7 |
| 33 | 102 | 0 |
| 34 | 103 | 0 |

## The 26 cells the game changes after placing (schematic x,y,z -> world x,y,z at -969 69 4600 clockwise_90)

| schematic | world | stored | placed (world frame) |
|---|---|---|---|
| 1,2,3 | -972,71,4601 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=false] |
| 1,3,3 | -972,72,4601 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=false] |
| 1,4,3 | -972,73,4601 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=false] |
| 455,2,3 | -972,71,5055 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=false] |
| 455,3,3 | -972,72,5055 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=false] |
| 455,4,3 | -972,73,5055 | iron_bars[east=false,north=true,south=true,waterlogged=false,west=false] | iron_bars[east=true,north=false,south=false,waterlogged=false,west=false] |
| 100,6,59 | -1028,75,4700 | spruce_fence[east=false,north=false,south=false,waterlogged=false,west=false] | spruce_fence[east=false,north=false,south=true,waterlogged=false,west=false] |
| 356,6,59 | -1028,75,4956 | spruce_fence[east=false,north=false,south=false,waterlogged=false,west=false] | spruce_fence[east=false,north=false,south=true,waterlogged=false,west=false] |
| 229,2,149 | -1118,71,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,3,149 | -1118,72,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,4,149 | -1118,73,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,5,149 | -1118,74,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,6,149 | -1118,75,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,7,149 | -1118,76,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,8,149 | -1118,77,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 229,9,149 | -1118,78,4829 | polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none] | polished_deepslate_wall[east=none,north=low,south=none,up=true,waterlogged=false,west=none] |
| 249,2,161 | -1130,71,4849 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=false,north=false,south=true,waterlogged=false,west=false] |
| 249,3,161 | -1130,72,4849 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=false,north=false,south=true,waterlogged=false,west=false] |
| 250,2,161 | -1130,71,4850 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 250,3,161 | -1130,72,4850 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 251,2,161 | -1130,71,4851 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 251,3,161 | -1130,72,4851 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 252,2,161 | -1130,71,4852 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 252,3,161 | -1130,72,4852 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 254,2,161 | -1130,71,4854 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |
| 254,3,161 | -1130,72,4854 | iron_bars[east=true,north=false,south=false,waterlogged=false,west=true] | iron_bars[east=true,north=true,south=true,waterlogged=false,west=false] |

## Mega torch cells (torch block goes at layer 1 = world y 70)

| row | schematic x,z | world x,z | layer 0 | above | nearest block at layer>=1 (Chebyshev) | nearest door | nearest iron bars |
|---|---|---|---|---|---|---|---|
| A | 32,59 | -1028,4632 | grass_block | nothing | >12 | >12 | >12 |
| A | 88,59 | -1028,4688 | grass_block | nothing | 12 | >12 | >12 |
| A | 144,59 | -1028,4744 | grass_block | nothing | >12 | >12 | >12 |
| A | 200,59 | -1028,4800 | grass_block | nothing | >12 | >12 | >12 |
| A | 256,59 | -1028,4856 | grass_block | nothing | >12 | >12 | >12 |
| A | 312,59 | -1028,4912 | grass_block | nothing | >12 | >12 | >12 |
| A | 368,59 | -1028,4968 | grass_block | nothing | 8 | >12 | >12 |
| A | 424,59 | -1028,5024 | grass_block | nothing | >12 | >12 | >12 |
| B | 144,158 | -1127,4744 | grass_block | nothing | 3 | >12 | 3 |
| B | 200,158 | -1127,4800 | grass_block | nothing | 3 | 10 | 3 |
| B | 256,158 | -1127,4856 | grass_block | nothing | 1 | 2 | 3 |
| B | 312,158 | -1127,4912 | grass_block | nothing | 2 | 11 | 2 |
