# MineColonies style pack "US Military Base" (work in progress, started 2026-12-24)

Owner ask (2026-12-24): "can you make a minecolonies structure pack for US military base ... matching the theme of the airport you
designed earlier", and "I want to automate a lot of the base with minecolonies and make it feel like a living world".
The airport = the `military_airbase` structure of the airbase job (branch `wip/airbase-snapshot-1224`, `wip/airbase-1224/terra/`).

**Status: research + generator being written. Nothing is on the game server. Nothing here is proven in game yet.**
Work happens in session 01AJA3 (cloud); this file is the hand-over if another session continues.

## Target (read from the server pack itself, release `cus2-serverpack`, 13.9.0)
Minecraft 1.21.1, NeoForge 21.1.268. Jars in the pack: `minecolonies-1.1.1368-1.21.1.jar`, `structurize-1.0.832-1.21.1.jar`,
`blockui-1.0.209-1.21.1.jar`, `domum-ornamentum-1.0.231-main.jar`, `multipiston-1.2.58-1.21.1.jar` (+ `towntalk-1.2.0.jar`).
`config/structurize-server.toml`: `allowPlayerSchematics = true`.
The MineColonies Compatibility addon and Tweaks addon are NOT in 13.9.0 (owner wants them; to be verified + boot-tested, then his OK).

## Verified format facts (decompiled from the jars above; class names are Structurize's)
- **Where a pack lives:** `ServerStructurePackLoader.onServerStarting`: every folder under `<server root>/blueprints/` that holds a
  `pack.json` is a pack (owner "Local", not immutable). `handleClientUpdate`: a pack the client lacks, or has with another `version`,
  is zipped and sent to the player at login. So: **server-side install only; players get it automatically.**
- **pack.json** (`StructurePackMeta`): all of `name` (string, also the pack's KEY everywhere), `icon` (file name), `authors` (array),
  `desc`, `mods` (array of mod ids; a missing one = pack skipped with "Missing Mod"), `version` (number), `pack-format` (must be 1).
- **Categories** (`StructurePacks.getCategories`): folders; a folder with `icon.png` shows an icon (`icon_disabled.png` beside it in the
  official packs); a folder without sub-folders is terminal. Official tree: `fundamentals/`, `agriculture/{horticulture,husbandry}/`,
  `craftsmanship/{carpentry,luxury,masonry,metallurgy,storage}/`, `education/`, `military/`, `mystic/`, `decorations/{misc,supplies}/`,
  `infrastructure/{mineshafts,...}/`, `walls/`. `StructurePacks.findBlueprint(path, name)` takes the FIRST file with that base name in
  the whole pack: base names must be unique in a pack.
- **.blueprint** = gzip NBT (`BlueprintUtil.writeBlueprintToNBT` / `readBlueprintFromNBT`), root compound:
  `version` Byte 1; `size_x`,`size_y`,`size_z` Short; `palette` List of block states ({Name, Properties}); `blocks` IntArray =
  palette indices as 16-bit values packed two per int (first in the high half), order y, then z, then x (x fastest), length
  ceil(n/2); `tile_entities` List of compounds each with Short `x`,`y`,`z` (blueprint coordinates); `entities` List;
  `required_mods` List of String (must exist); `name` String; `mcversion` Int (3955 for 1.21.1);
  `optional_data.structurize.primary_offset` {x,y,z Int} = the anchor.
- **Anchor** = the hut block (e.g. `minecolonies:blockhuttownhall[facing=south]`) with its block entity `minecolonies:colonybuilding`
  carrying `blueprintDataProvider` {`schematicName`, `corner1`, `corner2` (box corners relative to the anchor), `posTagMap`
  [{`tagPos` relative to the anchor, `tagNameList` [{`tagName`}]}], `pack`, `path`}.
- Official blueprints use `structurize:blocksubstitution` (leave what is there) and `structurize:blocksolidsubstitution`
  (ground fill) around/under buildings; palette index 0 is `minecraft:air`.

## Airbase theme (read from military_airbase.nbt, 69,762 blocks, 66 vanilla states)
Walls green_terracotta on a cyan_terracotta base course; roofs green_concrete (stepped gable, arched on hangars) with
polished_deepslate ribs/trim/parapets; gray_stained_glass windows 2 wide x 2 high; white_concrete + red_concrete bands (tower,
tanks); stone_bricks for secure/heavy buildings and the fence base; iron_bars fence with polished_deepslate posts; floors
spruce_planks (living), polished_andesite (work), smooth_stone (aprons), gray/light_gray concrete (roads); yellow/black hazard
stripes; sea_lantern + lantern + froglight lighting; green beds with barrel foot lockers; iron doors + stone buttons (secure),
spruce doors (normal); spruce log guard towers with dark_oak roofs.

## Files
- `scripts/minecolonies/nbtio.py` typed NBT reader/writer (round-trips the airbase file byte for byte).
- `scripts/minecolonies/bpio.py` blueprint reader (checked on official blueprints), block packing.
- `scripts/minecolonies/rangezip.py` pulls single files out of the 827 MB server pack release asset by HTTP range.
