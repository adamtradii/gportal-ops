# R1 - MineColonies 1.1.1368 / Structurize 1.0.832 (MC 1.21.1): mechanics a generated style pack must respect

Read-only research in the decompiled sources. Every fact carries `file:line` and a short quote.

Path roots used below:

- `MC/` = `/tmp/claude-0/s/443615287592/scratchpad/mc/src/minecolonies/minecolonies/`
- `ST/` = `/tmp/claude-0/s/443615287592/scratchpad/mc/src/structurize/com/ldtteam/structurize/`
- `JAR` = `/tmp/claude-0/s/443615287592/scratchpad/mc/jars/minecolonies-1.1.1368-1.21.1.jar` (official packs under `blueprints/minecolonies/<pack>/`)
- `PKL` = `/tmp/claude-0/s/443615287592/scratchpad/mc/official_medievaloak_fortress_spacewars_colonial_original.pkl` (2,213 official blueprints)

"bdp" = the `blueprintDataProvider` compound inside a block-entity compound. "anchor" = the blueprint's primary block.
"fancy" = `fancyPlacement()` true (builder AI always; paste with `pretty=true`). Line numbers are those of the decompiled files.

---------------------------------------------------------------------------------------------------

## TOP FACTS FOR A GENERATOR AUTHOR

1. Levels are separate files `<folder>/<base><N>.blueprint`; the next level's path is the current path with the last character before `.blueprint` replaced by N. All levels share folder and base. (A1)
2. The building's level comes from the LAST character of the anchor block entity's `schematicName`, not from the file name: `schematicName` must equal the file base name. (A4)
3. Base name: exactly one digit, at the very end. The build tool takes ALL digits of `schematicName` as the level and strips them to group files. (A5, A6)
4. Ship every level 1..max: 5 for most huts; tavern 3, gatehouse 3, simplequarry/mediumquarry 1, postbox 1, stash 0. A missing file hides the Build button and drops the work order. (A3, A8)
5. The anchor hut must have a block-entity compound containing `blueprintDataProvider`; without it the build tool throws a NullPointerException. (A6, B5)
6. `corner1`/`corner2` are read from NBT, never recomputed: write `-anchor` and `size-1-anchor` as `{x,y,z}` int compounds. (B3)
7. Write `optional_data.structurize.primary_offset`; auto-detection fails once a second anchor-like block (child hut, decoration controller, tag substitution) exists. (B3)
8. Root needs `version`=1 plus the lists `required_mods`, `palette`, `tile_entities`, `entities` (dereferenced unconditionally); set `mcversion` 3955. (B5)
9. Of the anchor's block entity, only bdp `schematicName`, corners and `posTagMap` reach a builder-built building; `pack`, `path`, `type`, `colony`, `pos`, `inventory` are overwritten or never loaded. (B1, B2)
10. No "null" substring in a hut path (it is replaced by a default path); no dots in pack name or paths if `/structurize paste` is to be used. (A5, E1)
11. Items inside hut, rack, chest and barrel NBT are placed AND demanded from the builder as resources: keep containers empty, except the supply camp/ship. (C6)
12. `blocksubstitution` = keep terrain; `blocksolidsubstitution` = keep a good floor block, else the builder's fill block (default dirt); `blockfluidsubstitution` = dimension fluid; `air` = cleared. (C1)
13. The builder places the exact blockstate; only walls, fences, iron bars and Domum Ornamentum pillars are recomputed. Write complete, correct properties. (C8)
14. Beds, doors and tall plants: put both halves in the blueprint; only FOOT/LOWER is placed and charged. (C5)
15. Domum Ornamentum blocks need their block entity with `textureData`; without it they never match and cost nothing. (C5)
16. Falling blocks need a solid block below in the blueprint, or the builder adds (and charges) a support block. (C5)
17. No `groundlevel` tag: the layer directly below the anchor counts as ground surface. The tag only shifts build-tool placement; the builder AI ignores it. (C2, C3)
18. Entities: item frames, armor stands and paintings are spawned and their items required; mobs only in creative paste. (C7)
19. Child huts: `schematicName` `<base>0` (unbuilt) or `<base>N` with real corners (pre-built); their level files are resolved in the PARENT's folder and `<base>1` must exist. (B6)
20. Categories are folders, shown by literal folder name (no translation keys); icons are `icon.png` + `icon_disabled.png` inside the folder. (D1)
21. Founding a colony with the pack needs `decorations/supplies/supplycamp.blueprint` and `supplyship.blueprint` (no fallback) holding the town hall item, plus `fundamentals/townhall1..5`. (D4)
22. The miner hut needs tags `cobble` and `ladder` on horizontally adjacent blocks; shaft pieces in `infrastructure/mineshafts/` fall back to pack "Minecolonies Original". (D5)
23. A quarry `<name>1.blueprint` needs `<name>shaft1.blueprint` beside it (or an anchor tag `shaft=...`). (D6)
24. Only `/structurize paste <pos> <pack> <path> <rotMir> true <onlinePlayer>` turns a blueprint into a real building; it needs an online player and an existing colony. No command founds a colony or sets a level. (E1-E3)
25. Grep the server log for: "Registered structure pack", "Wrong Pack Format", "Missing Mod", "Error loading blueprint", "Couldn't find structure with name", "Failed placement at". (E4)

Everything not settled by the code is collected in the last section, "UNKNOWN / NOT SETTLED".

---------------------------------------------------------------------------------------------------

## A. LEVELS AND NAMES

### A1. Which file is loaded for level N (server)
- `MC/core/colony/workorders/WorkOrderBuilding.java:29-44` - target level: BUILD = 1, UPGRADE = level+1, REMOVE = 0 (REMOVE and REPAIR load the CURRENT level's file):
  `int targetSchematicLevel = type == WorkOrderType.REMOVE ? building.getBuildingLevel() : targetLevel;`
  `String schemPath = building.getBlueprintPath().replace(".blueprint", "");`
  `schemPath = schemPath.substring(0, schemPath.length() - 1) + targetSchematicLevel + ".blueprint";`
  So: strip `.blueprint`, drop the LAST character, append the level, append `.blueprint`. Folder and base are kept; the pack is `building.getStructurePack()` (`:45-54`).
- The building's stored path is whatever the build tool selected (`MC/core/placementhandlers/main/SurvivalHandler.java:194-196` `building.setStructurePack(packName); building.setBlueprintPath(blueprintPath); building.setBuildingLevel(level);`). Because BUILD always targets 1, the first build uses `<base>1.blueprint` whichever level file the player previewed.
- Request gating: `MC/core/colony/buildings/AbstractBuilding.java:565-588` (`requestUpgrade`): BUILD when level 0, else UPGRADE unless `this.getBuildingLevel() >= this.getMaxBuildingLevel()` or a parent holds it back (see B6); `:313-345` checks builder availability, distance, build height.
- Builder eligibility: `MC/core/colony/workorders/WorkOrderBuilding.java:118-127` (builder hut level >= target level, or builder level 5, or the builder's own hut).

### A2. Which file is loaded for level N (client hut GUI)
- `MC/core/client/gui/WindowBuildBuilding.java:218-225`:
  `int nextLevel = this.building.getBuildingLevel(); if (this.canBeUpgraded()) { nextLevel = this.building.getBuildingLevel() + 1; }`
  `String name = this.building.getStructurePath().replace(".blueprint", "");`
  `name = name.substring(0, name.length() - 1) + nextLevel + ".blueprint";`
  Same rule as the server; the resource list shown to the player is computed from that file (`:237-257`, `Operation.GET_RES_REQUIREMENTS`).
- Style choice in that GUI is limited to the building's own pack (or its parent's): `:188-207` `this.styles.add(this.building.getStructurePack());`. The pack of a building can only be changed while unbuilt: `MC/core/network/messages/server/colony/building/BuildingSetStyleMessage.java:35-36` `if (building.getBuildingLevel() <= 0 || building.isDeconstructed()) { building.setStructurePack(this.structurePack);`.

### A3. What happens when the file does not exist
- Client: `MC/core/client/gui/WindowBuildBuilding.java:231-234` `if (blueprint == null) { ...("build"...).hide(); ...("repair"...).hide(); ...("pickup"...).show();` - the player cannot request the build at all.
- Server/builder: `MC/core/entity/ai/workers/AbstractEntityAIStructure.java:419-429`:
  `if (blueprint == null) { this.handleSpecificCancelActions(); Log.getLogger().warn("Couldn't find structure with name: " + workOrder.getStructurePath() + " in: " + workOrder.getStructurePack() + ". Aborting loading procedure");`
  and `MC/core/entity/ai/workers/AbstractEntityAIStructureWithWorkOrder.java:455-458` `this.building.getColony().getWorkManager().removeWorkOrder(this.building.getWorkOrder()); this.building.setWorkOrder(null);` - the work order is silently removed.
- Loader messages: `ST/storage/StructurePacks.java:217-222` `Log.getLogger().error("Error loading blueprint: " + pack + ":" + path, var6);` (IOException, e.g. file missing; suppressed when `suppressError`), `MC/api/util/ColonyUtils.java:31-60` (warn "Couldn't find structure with name: <pack> in: <path>. Aborting loading procedure").
- A file above the hut's max level is simply never requested (`AbstractBuilding.java:576`) and never raises the level (`level <= this.getMaxBuildingLevel()`, A4).

### A4. How the building level is actually set
- After a build: `MC/core/colony/workorders/AbstractWorkOrder.java:538-582` (`onCompleted`) walks every block-entity compound of the blueprint that contains `blueprintDataProvider`, and loads it into the world block entity at that position:
  `BlockPos tePos = this.getLocation().subtract(blueprint.getPrimaryBlockOffset()).offset(offset);`
  `tagData.putString("pack", blueprint.getPackName());`
  for the anchor only: `tagData.putString("path", StructurePacks.getStructurePack(blueprint.getPackName()).getSubPath(Utils.resolvePath(blueprint.getFilePath(), tagData.getString("schematicName"))) + ".blueprint");`
  `blueprintDataProviderBE.readSchematicDataFromNBT(compoundNBT);` (failure: `Log.getLogger().warn("Broken deco-controller at: {}", offset);`)
- That call reaches `MC/api/tileentities/AbstractTileEntityColonyBuilding.java:147-158` `building.onUpgradeSchematicTo(old, this.getSchematicName(), this); this.version = 2;` -> `MC/core/colony/buildings/AbstractSchematicProvider.java:395-397` -> `:361-392`:
  `level = Integer.parseInt(blueprintDataProvider.getSchematicName().substring(blueprintDataProvider.getSchematicName().length() - 1));`
  `if (level > 0 && (level > this.getBuildingLevel() || this.isDeconstructed) && level <= this.getMaxBuildingLevel()) { ... this.setBuildingLevel(level); this.onUpgradeComplete(null, level); this.isDeconstructed = false; }`
  The same method also copies the corners: `this.setCorners(blueprintDataProvider.getInWorldCorners().getA(), ...getB());` and returns early when `getSchematicName().isEmpty()`.
- Fallback only when the world hut's schematicName is still empty: `MC/core/entity/ai/workers/AbstractEntityAIStructureWithWorkOrder.java:376-380` `if (te instanceof AbstractTileEntityColonyBuilding && ((IBlueprintDataProviderBE)te).getSchematicName().isEmpty()) { building.onUpgradeComplete(wo.getBlueprint(), wo.getTargetLevel()); building.setBuildingLevel(wo.getTargetLevel());`
- Creative paste: `MC/api/util/CreativeBuildingStructureHandler.java:52-79` `colonyBuilding.getBuilding().setDeconstructed(); ... blueprintDataProviderBE.readSchematicDataFromNBT(teData);` - same level rule, so pasting `townhall3` yields level 3.
- New hut found in the world (child huts, paste): `MC/core/colony/managers/RegisteredStructureManager.java:463-467` `IBuilding building = IBuildingDataManager.getInstance().createFrom(this.colony, tileEntity); ... building.upgradeBuildingLevelToSchematicData();`
- Consequences for a generator:
  - `schematicName` last char != file level (e.g. file `x2.blueprint` carrying `x1`): after the upgrade the level stays where it was (`level > getBuildingLevel()` false), and the hut's stored path is rewritten to `<folder>/x1.blueprint` (path is rebuilt from `schematicName`).
  - `schematicName` ending in a non-digit: `NumberFormatException` swallowed, level 0 -> nothing set (`:372-374`).
  - `setBuildingLevel` itself refuses levels above max: `AbstractSchematicProvider.java:323-325` `if (level <= this.getMaxBuildingLevel()) {`.

### A5. Constraints on the base name
- Must end in the level digit (single character): A1/A2/A4; also `MC/api/util/Utils.java:104-106` `Pattern.compile("[0-9]$").matcher(schematicName.replace(".blueprint", ""))` (returns -1 without a trailing digit) and `MC/core/client/gui/WindowBuildingBrowser.java:272-274` `if (name.length() > 0 && Character.isDigit(name.charAt(name.length() - 1))) { levels.add(Integer.parseInt(name.substring(name.length() - 1))); name = name.substring(0, name.length() - 1);`.
- Must contain no other digit: the build tool's level is ALL digits of schematicName, `MC/api/blocks/AbstractBlockHut.java:153-165`:
  `return Integer.parseInt(beData.getCompound("blueprintDataProvider").getString("schematicName").replaceAll("[^0-9]", ""));` (on failure `Log.getLogger().error("Couldn't get level from hut: " + this.getHutName() + ". Potential corrubt blockEntity data."); return 0;`), and the group name is the file name with that number removed, `ST/client/gui/WindowExtendedBuildTool.java:408-416`:
  `int level = leveledAnchor.getLevel(blueprint.getTileEntityData(..., blueprint.getPrimaryBlockOffset()));`
  `String tempName = this.getCustomName(blueprint, blueprint.getFileName().replace(Integer.toString(level), ""));`
  (`house2b1` would give level 21 and never group.)
- File base name must equal `schematicName` (A4: the stored path is rebuilt from `schematicName`; the file name is what `Blueprint.getFileName()` returns, `ST/storage/StructurePacks.java:213` `blueprint.setFileName(path.getFileName().toString().replace(".blueprint", ""));`).
- No "null" anywhere in the path: `MC/core/tileentities/TileEntityColonyBuilding.java:260-262` `if ((path == null || path.isEmpty() || path.contains("null")) && this.getBlockState().getBlock() instanceof AbstractBlockHut<?> abstractBlockHut) { path = BlueprintMapping.getPathMapping("", abstractBlockHut.getBlueprintName()) + "1.blueprint";`
- Not under a top-level folder `scans/`: `MC/core/placementhandlers/main/SurvivalHandler.java:109` `if (clientPack || !StructurePacks.hasPack(packName) || blueprintPath.startsWith("scans/")) {` -> message `com.minecolonies.coremod.structures.buildingmissing`.
- Second-to-last character should not be a digit: creative `setup` parses it as the initial level, `MC/api/blocks/AbstractBlockHut.java:207-216` `String num = adjusted.substring(path.replace(".blueprint", "").length() - 2, adjusted.length() - 1); ... try { building.setBuildingLevel(Integer.parseInt(num)); } catch (NumberFormatException var14) { building.setBuildingLevel(1); }` (normally a letter -> level 1, then corrected from `schematicName`).
- Otherwise the base is free; nothing ties it to the hut type (the hut type comes from the anchor BLOCK). Official packs use e.g. `altresidence`, `house`, `restaurant` (given as established).

### A6. Build tool: grouping `townhall1..5`, level shown
All in `ST/client/gui/WindowExtendedBuildTool.java`:
- Per folder, blueprints are loaded sorted by file name (`ST/storage/StructurePacks.java:274` `blueprints.sort(Comparator.comparing(Blueprint::getFileName));`).
- `:406` `if (Minecraft.getInstance().player.isCreative() || !BlueprintTagUtils.isInvisible(blueprint))` - survival players do not see blueprints tagged `invisible`.
- `:408-416` anchors implementing `ILeveledBlueprintAnchorBlock` (huts: `MC/api/blocks/AbstractBlockHut.java:60-68`; decoration controller: `MC/core/blocks/BlockDecorationController.java:52-57`) are grouped under `fileName` minus the level number; other anchors under the full file name.
- `:426-439` second grouping: `if (anchor.getBlock() instanceof INamedBlueprintAnchorBlock) name = anchor.getBlock().getDescriptionId(); else name = entry.getKey();` -> ONE button per hut block per folder; the inner map (keyed by base name) holds the alternatives.
- `:557-564` hut button text = `namedBlock.getBlueprintDisplayName()`, tooltip `getDesc()` (the hut's translation, `AbstractBlockHut.java:140-151`); non-hut buttons show the file name. `:611-615` a tag starting with `name=` at the anchor position (0,0,0) overrides the displayed name.
- `:496-529` level buttons: `button.setText(Component.literal("Level: " + (index + (hasAlternatives ? 0 : 1))));` - the label is the INDEX in the file-name-sorted list, not the parsed level. A gap (levels 1,2,4) therefore shows "Level: 3" for file 4.
- `:577` `BlueprintTagUtils.isInvisible(blueprints.get(0))` is called for every button; with a hut anchor that has no block-entity compound this is an NPE: `ST/blueprints/v1/BlueprintTagUtils.java:23-27` `... instanceof IInvisibleBlueprintAnchorBlock invis && !invis.isVisible(anchor.getTileEntityData())` -> `MC/api/blocks/AbstractBlockHut.java:95-99` `IBlueprintDataProviderBE.readTagPosMapFrom(beData.getCompound("blueprintDataProvider"))` (no null check).
- Greyed-out (locked) hut: `:50-57` predicate `IRequirementsBlueprintAnchorBlock.areRequirementsMet`, tested on the FIRST blueprint of the group (`:582-596`, image `button_blueprint_disabled...png` + requirement tooltip). For huts `MC/api/blocks/AbstractBlockHut.java:101-139`: not in a colony (`com.minecolonies.coremod.hut.incolony`), hut block not in inventory (`com.minecolonies.coremod.hut.cost`), research missing (`com.minecolonies.coremod.research.item1/2`); `return player.isCreative() ? true : this.getRequirements(level, pos, player).isEmpty();`.

### A7. Alternative designs (alttownhall)
- Alternatives are simply additional base names for the same hut block in the same folder (`:426-439`, `:474-494` - one button per alternative, text = the base name literal). Each alternative needs its own complete level series under its own base.
- Different folders give separate buttons (grouping is per folder).
- Legacy mapping of old style names to `alt<hut>` paths exists only for old saves: `MC/api/compatibility/newstruct/BlueprintMapping.java:20-26` `pathMapping.put(style + ":" + hut, entry.getKey() + "/alt" + hut);`.

### A8. Building type ids and max level
Default `MC/core/colony/buildings/AbstractBuilding.java:846-847` `public int getMaxBuildingLevel() { return 5; }`. Registrations in `MC/apiimp/initializer/ModBuildingsInitializer.java` (54 entries; ids from `MC/api/colony/buildings/ModBuildings.java:7-61`). Extracted by script from the initializer plus each class's `getMaxBuildingLevel()`:

| max | building ids (registry path = `AbstractBlockHut.getBlueprintName()`, `AbstractBlockHut.java:252-254`) |
|---|---|
| 5 | archery, baker, barracks, barrackstower, blacksmith, builder, chickenherder, combatacademy, composter, cook, cowboy, stable, crusher, deliveryman, farmer, fisherman, guardtower, residence, library, lumberjack, miner, sawmill, shepherd, sifter, smeltery, stonemason, stonesmeltery, swineherder, townhall, warehouse, florist, enchanter, university, hospital, school, glassblower, dyer, fletcher, mechanic, plantation, rabbithutch, concretemixer, beekeeper, mysticalsite, graveyard, netherworker, alchemist, kitchen |
| 3 | tavern (`ModBuildingsInitializer.java:647` `new DefaultBuildingInstance(colony, blockPos, "tavern", 3)`), gatehouse (`MC/core/colony/buildings/workerbuildings/BuildingGateHouse.java:31-32` `return 3;`) |
| 1 | simplequarry (`ModBuildingsInitializer.java:772` `"simplequarry", 1`), mediumquarry (`:782` `"mediumquarry", 1`), postbox (`MC/core/colony/buildings/workerbuildings/PostBox.java:48-49` `return 1;`) |
| 0 | stash (`MC/core/colony/buildings/workerbuildings/Stash.java:38-39` `return 0;`) |

Notes: residence is `DefaultBuildingInstance(colony, blockPos, "residence", 5)` on block `blockHutHome` (`:326-327`); `largequarry` has an id and block but NO registration in the initializer (see UNKNOWN). Barracks towers can only be upgraded as children of a barracks (B6).

### A9. Default paths (only relevant when a hut has no stored path)
- `MC/api/compatibility/newstruct/BlueprintMapping.java:17-19` `return pathMapping.getOrDefault(style + ":" + hut, pathMapping.get(":" + hut));`, default folders `:69-80` + `:105` (`runForStyle(foldersToHuts, "")`):
  agriculture/horticulture: composter, farmer, florist, plantation; agriculture/husbandry: beekeeper, chickenherder, cowboy, fisherman, rabbithutch, shepherd, swineherder; craftsmanship/carpentry: fletcher, sawmill; craftsmanship/luxury: alchemist, baker, concretemixer, dyer, glassblower; craftsmanship/masonry: crusher, sifter, stonemason, stonesmeltery; craftsmanship/metallurgy: blacksmith, mechanic, smeltery; craftsmanship/storage: deliveryman, warehouse; education: library, school, university; fundamentals: builder, residence, cook, hospital, lumberjack, miner, tavern, townhall; military: archery, barracks, barrackstower, combatacademy, guardtower; mystic: enchanter, netherworker, mysticalsite, graveyard; infrastructure/mineshafts: simplequarry, mediumquarry.
- Used as `<folder>/<hut>1.blueprint` when a hut's path is empty or contains "null" (`TileEntityColonyBuilding.java:260-262`, `AbstractSchematicProvider.java:139-141`). Unmapped ids (stable, kitchen, gatehouse, postbox, stash) yield the string `null1.blueprint`.
- A generated pack that keeps the official folder/base names (`fundamentals/townhall1` ...) is therefore also found by these fallbacks; other names work through the build tool only.

---------------------------------------------------------------------------------------------------

## B. HUT BLOCK ENTITY DATA

### B1. What happens at the anchor, per placement route
1. Survival build tool (the normal route): `MC/core/placementhandlers/main/SurvivalHandler.java:131-133`
   `world.destroyBlock(blockPos, true); world.setBlockAndUpdate(blockPos, anchor); anchorBlock.onBlockPlacedByBuildTool(world, blockPos, anchor, player, null, rotMir, packName, blueprintPath);`
   `anchor` is the blueprint's (rotated) anchor blockstate (`:81-82`). Only the BLOCK is placed; no blueprint block-entity NBT is loaded here. `MC/api/blocks/AbstractBlockHut.java:76-93` then sets rotation, pack name and path on the fresh hut entity and calls `setPlacedBy` (building registered at level 0).
2. Builder AI: the anchor cell is skipped in every stage - `MC/core/entity/ai/workers/AbstractEntityAIStructure.java:76-83`
   `return worldState.getBlock() instanceof IBuilderUndestroyable || worldState.getBlock() == Blocks.BEDROCK || info.getBlockInfo().getState().getBlock() instanceof AbstractBlockHut && handler.getCenterPos().equals(worldPos) && worldState.getBlock() instanceof AbstractBlockHut;`
   (hut blocks are `IBuilderUndestroyable` via `MC/api/blocks/AbstractColonyBlock.java`; the CLEAR stage skips them too, `:351-357`). On completion only the bdp data is pushed into the existing hut entity (A4, `AbstractWorkOrder.java:538-582`).
3. Creative/instant paste (`/structurize paste`, creative build tool): `MC/api/blocks/AbstractBlockHut.java:172-228` (`setup`) places the anchor block first (`world.destroyBlock(pos, true); world.setBlockAndUpdate(pos, anchor); ...onBlockPlacedByBuildTool(...)`), only `if (anchor.getBlock() instanceof AbstractBlockHut && (fancyPlacement || !player.isCreative()))`. The paste then finds the anchor already matching and only fires `triggerSuccess`: `ST/placement/structure/AbstractStructureHandler.java:38-52` (anchor: `setBlueprintPath(... getSubPath(filePath.resolve(fileName)) + ".blueprint")`, `setPackName(...)`) and `MC/api/util/CreativeBuildingStructureHandler.java:52-79` (bdp read + `registerBlockPosition`).
4. A hut block that is NOT the anchor (child hut), any route: `MC/core/placementhandlers/HutPlacementHandler.java:44-93` - block placed with flag 3 (`:48`), the FULL blueprint block-entity NBT is loaded (`:53` `PlacementHandlers.handleTileEntityPlacement(tileEntityData, world, pos, placementContext.getRotationMirror());`), path/pack rewritten (`:56-81`), and with fancy placement the building is registered (`:82-84` `blockState.getBlock().setPlacedBy(...)`). The whole block is skipped when `tileEntityData == null` (`:51`): a child hut without block-entity data stays an unregistered, empty hut.

### B2. Which block-entity fields are used, overwritten, ignored
Loading code: `MC/core/tileentities/TileEntityRack.java:313-345` -> `MC/api/tileentities/AbstractTileEntityColonyBuilding.java:141-145` -> `MC/core/tileentities/TileEntityColonyBuilding.java:218-275`.

| NBT key | Effect | Evidence |
|---|---|---|
| bdp `schematicName` | USED: level (last char), build-tool level/grouping, path rebuild | A4, A5; `ST/blockentities/interfaces/IBlueprintDataProviderBE.java:84` `this.setSchematicName(compoundNBT.getString("schematicName"));` |
| bdp `corner1`, `corner2` | USED verbatim (relative to the hut), rotated with the blueprint | B3 |
| bdp `posTagMap` | USED: list of `{tagPos:{x,y,z}, tagNameList:[{tagName}]}` relative to the hut | `IBlueprintDataProviderBE.java:92-115`; `:88` `this.setPositionedTags(readTagPosMapFrom(compoundNBT));` |
| bdp `pack`, `path` | IGNORED by hut entities on read (only written, `:49-58`); overwritten at completion (A4). Read only by the decoration controller (`MC/core/tileentities/TileEntityDecorationController.java:95-101`) | |
| top-level `pack`, `path` | Read on load (`TileEntityColonyBuilding.java:237-238` `packName = compound.getString("pack"); path = compound.getString("path");`) but overwritten for the anchor (routes 1-3) and for non-`invisible` children (`HutPlacementHandler.java:60-81`). Kept only for children tagged `invisible`. | B6 |
| `type` | Read (`:270-272`) but the block always wins: `MC/api/blocks/AbstractColonyBlock.java:169-170` `if (hut.getBuildingName() != this.getBuildingEntry().getRegistryName()) { hut.registryName = this.getBuildingEntry().getRegistryName();` | |
| `colony` | `:220-221` `if (compound.contains("colony")) { this.colonyId = compound.getInt("colony");` then overwritten by `tileEntity.setColony(this.colony)` (`RegisteredStructureManager.java:461`); id 0 = look up by position (`:101-122`). Write 0 or omit. | |
| `rotMir` (byte) | `:222-224` read if present; absent -> computed lazily from hut `facing` (B4). Official files carry the legacy key `mirror`, which is not read. | |
| `style` | Legacy: non-empty `style` switches to the old-style mapping (`:227-235`). Do not write it. | |
| `version` | `AbstractTileEntityColonyBuilding.java:144` `this.version = compound.getInt("version");`; `< 2` only triggers a re-read from the schematic for built buildings (`MC/core/colony/buildings/AbstractBuildingContainer.java:143-149`, `AbstractSchematicProvider.java:220-247`). Harmless. | |
| `inventory`, `tagSIze`, `inWarehouse` | Rack data (`TileEntityRack.java:313-345`): missing `inventory` = empty list; `tagSIze` only when present; `inWarehouse` absent = false. Non-empty `inventory` becomes a builder REQUIREMENT (C6). | |
| `pos` | `TileEntityRack` reads it if present, then `TileEntityColonyBuilding.java:274` `this.buildingPos = this.worldPosition;`. Ignored. | |
| `Item` | Not read by the hut load code read here; `ST/blueprints/v1/BlueprintUtil.java:295-297` rewrites it for ids containing "minecolonies": `nbt.putString("Item", nbt.getString("Item".toLowerCase(Locale.US)));`. Harmless to omit. | |
| `id` | Needed whenever the NBT is actually instantiated (`BlockEntity.loadStatic`, `ST/placement/handlers/placement/PlacementHandlers.java:162`): `minecolonies:colonybuilding` (warehouse: `minecolonies:warehouse`, enchanter: `minecolonies:enchanter` in official files). | PKL statistics |

In routes 1-3 the anchor's block-entity NBT is never instantiated in the world; only its bdp sub-compound is read. Everything else in the anchor's NBT is dead weight there (but is read by the build tool, A6).

### B3. Corners and anchor position
- Corners come from NBT, relative to the hut, no recomputation: `ST/blockentities/interfaces/IBlueprintDataProviderBE.java:85-87` `BlockPos corner1 = BlockPosUtil.readFromNBT(compoundNBT, "corner1"); ... this.setSchematicCorners(corner1, corner2);`; world corners = hut position + corners (`:42-45`). Position format: `ST/api/BlockPosUtil.java:21-35` (compound with ints `x`,`y`,`z`).
- They are rotated together with the blueprint (`ST/blueprints/v1/Blueprint.java:397-409`, transforms `posTagMap` positions and `corner1`/`corner2` inside the block-entity NBT).
- The scanner writes `corner1 = -primaryOffset`, `corner2 = (size-1) - primaryOffset`, `schematicName = file base name` (`ST/blueprints/v1/BlueprintUtil.java:51-168`). Official check (`JAR` `medievaloak/fundamentals/townhall1.blueprint`): size (15,26,22), anchor (9,5,13), corner1 {-9,-5,-13}, corner2 {5,20,8}.
- The building takes them over at completion/registration (`AbstractSchematicProvider.java:367` `this.setCorners(...)`); they drive construction tape, chunk claims (`AbstractBuilding.java:216`) and height checks (`:332-335`). Zero corners make a zero-size building.
- Primary offset: `ST/blueprints/v1/BlueprintUtil.java:479-485` reads `optional_data.structurize.primary_offset`. Without it `ST/blueprints/v1/Blueprint.java:318-327`:
  `.filter(blockInfo -> blockInfo.getState().getBlock() instanceof IAnchorBlock || blockInfo.hasTileEntityData() && blockInfo.getTileEntityData().contains("blueprintDataProvider"))`
  `return list.size() != 1 ? new BlockPos(this.getSizeX() / 2, 0, this.getSizeZ() / 2) : list.get(0).getPos();`

### B4. Does the hut's `facing` matter?
- For the anchor in the normal flow: the block is placed with the blueprint's rotated state and the rotation is stored explicitly (`AbstractBlockHut.java:76-93`), and the builder never re-places it (B1.2). Any consistent `facing` works.
- It matters whenever the rotation has to be reconstructed (no `rotMir` in NBT, e.g. every child hut, legacy data): `MC/core/tileentities/TileEntityColonyBuilding.java:358-359` `if (this.rotationMirror == null) { this.calcRotation(StructurePacks.getBlueprint(this.packMeta, this.path.replace("0.blueprint", "1.blueprint"), ...));` and `:495-519`:
  `int structureRotation = ((Direction)structureState.getValue(AbstractBlockHut.FACING)).get2DDataValue(); int worldRotation = ...world hut FACING...; rotation = worldRotation - structureRotation (mod 4)`; `blueprint == null` -> `RotationMirror.NONE`.
  So the rotation of a child building = facing of the child hut inside the (rotated) parent minus facing of the hut in the child's own `<base>1.blueprint`. Keep the anchor `facing` identical in all levels of one building.
- In paste, a hut cell matches only on exact state: `HutPlacementHandler.java:116` `return worldState.equals(blueprintState);`.
- Default block state `facing=north` (`AbstractColonyBlock.java`, FACING default NORTH).

### B5. Minimal block-entity NBT for a generated blueprint
Anchor hut entry in `tile_entities`: position shorts `x`,`y`,`z` (established layout), `id` = `minecolonies:colonybuilding`, and
`blueprintDataProvider: { schematicName: "<file base name>", corner1: {x,y,z}, corner2: {x,y,z}, posTagMap: [ {tagPos:{x,y,z}, tagNameList:[{tagName:"..."}]} ... ] }`.
- Omitting `inventory`, `colony`, `pos`, `Item`, `version`, `tagSIze`, `inWarehouse`, `type`, `pack`, `path`: not harmful (table B2). Do NOT write a non-empty `inventory`, `style`, or a `colony` id other than 0.
- Omitting the whole block-entity compound: build tool NPE (A6), level read 0, no corners.
- Blueprint root (`ST/blueprints/v1/BlueprintUtil.java:430-461`): `byte version = nbtTag.getByte("version"); if (version != 1) { return null; }`; `ListTag modsList = (ListTag)nbtTag.get("required_mods"); short modListSize = (short)modsList.size();` (NPE if absent); `fixTileEntities(oldDataVersion, (ListTag)nbtTag.get("tile_entities"))` and `fixEntities(..., (ListTag)nbtTag.get("entities"))` call `.size()` on the list (`:287-288`, `:313-314`); `int oldDataVersion = nbtTag.contains("mcversion") ? nbtTag.getInt("mcversion") : DEFAULT_FIXER_IF_NOT_FOUND;` - a missing/older value runs vanilla data fixers over palette and `minecraft:` block entities. Official 1.21.1 files carry `mcversion` 3955.
- Unknown palette entries silently become air: `:247-249` `palette.add(i, Blocks.AIR.defaultBlockState()); Log.getLogger().warn("Blueprint reader: something went wrong loading block at position: " + i, var8);`. Missing mods only warn (`:445-447` "Found missing mods for Blueprint, some blocks may be missing: ").

### B6. Child huts (hut blocks inside another hut's blueprint)
- First placement (`HutPlacementHandler.java:60-84`), for a child WITHOUT tag `invisible` at its own (0,0,0):
  - `schematicName` empty -> path = parent folder + last path element of the child's own NBT `path` (`:62-65`); otherwise path = parent folder + `schematicName` (`:67-68`), then `setBlueprintPath(partialPath + ".blueprint")` (`:77`).
  - if the blueprint's anchor is not a colony building: `:71-75` `setBlueprintPath(partialPath.substring(0, partialPath.length() - 1) + "1.blueprint"); setSchematicName("");`.
  - children WITH `invisible` keep the `path` from their own NBT; all get the parent's pack (`:81`).
  - fancy placement registers the building (`:82-84`) -> level from `schematicName` (A4): `<base>0` stays level 0, `<base>N` becomes level N at once.
- Parent link: every successfully handled cell calls `building.registerBlockPosition(...)` (`MC/core/entity/ai/workers/util/BuildingStructureHandler.java:111-116`; creative: `CreativeBuildingStructureHandler.java:77-78`) -> `MC/core/colony/buildings/AbstractBuildingContainer.java:111-120`: `building.setStructurePack(this.getStructurePack()); building.setParent(this.getID());`. Racks are linked the same way (`:121-125` `this.addContainerPosition(pos); rackEntity.setBuildingPos(this.getID());`). The parent finds children by scanning buildings whose parent is itself (`AbstractSchematicProvider.java:209-217`).
- Later parent upgrades: existing hut blocks are never touched (B1.2), but `AbstractWorkOrder.onCompleted` re-reads the child's bdp from the new parent blueprint -> a child written as `<base>N` in parent level N is raised to N with the parent; a child written as `<base>0` is unaffected.
- Upgrade rule for children (`AbstractBuilding.java:574-586`): BUILD only once the parent is built; no upgrade while `this.getBuildingLevel() >= parentBuilding.getBuildingLevel() && parentBuilding.getBuildingLevel() < parentBuilding.getMaxBuildingLevel()` (message `com.minecolonies.coremod.worker.noupgrade`). Children cannot be picked up (`:601-602`).
- Barracks: `MC/core/colony/buildings/workerbuildings/BuildingBarracks.java:74-85` `if (block.getBlock() == ModBlocks.blockHutBarracksTower) { ... ((BuildingBarracksTower)building).addBarracks(this.getPosition()); ... this.towers.add(pos);`; a tower without barracks cannot be built: `MC/core/colony/buildings/workerbuildings/BuildingBarracksTower.java:43-45` `if (building == null || buildingLevel >= this.getMaxBuildingLevel() || buildingLevel >= building.getBuildingLevel()) { ...("com.minecolonies.coremod.worker.needbarracks")`. The barracks-tower hut item is not charged (`HutPlacementHandler.java:100`).
- The child's rotation needs `<parentfolder>/<base>1.blueprint` to exist (B4; `0.blueprint` -> `1.blueprint`).
- Official patterns (read from `JAR` with `/tmp/claude-0/s/443615287592/scratchpad/r1work/children.py`; 59 official blueprints hold more than one hut):
  - colonial `military/barracks1..5`: `blockhutbarrackstower` children, `schematicName` `barrackstower0`, corners (0,0,0), no tags; files `military/barrackstower1..5` exist, no `barrackstower0` file.
  - colonial `craftsmanship/storage/warehouse1..5`: `blockhutdeliveryman` child `courier0` + tag `invisible`, own NBT path `craftsmanship/storage/courier0.blueprint`; colonial `education/university2..5`: school child `unischool0` + `invisible`.
  - fortress `fundamentals/miner1..5`: guard-tower child `mineguardN` (N = parent level) with real corners; files `fundamentals/mineguard1..5` exist.
  - medievaloak/fortress barracks: `schematicName` '' with a legacy path -> default name resolved in the parent folder.

---------------------------------------------------------------------------------------------------

## C. PLACEMENT SEMANTICS

### C0. Pipeline
- Handler choice: first handler whose `canHandle` accepts the blueprint state, cached per block (`ST/placement/handlers/placement/PlacementHandlers.java:108-124`; failure message "Unable to find any PlacementHandler for {}; this should be impossible."). Order: Structurize Air, SolidSubstitution, Substitution (`:212-235`), then the MineColonies handlers inserted at index 3 (`:101-106` `handlers.add(3, handler);`; registration order reversed, `MC/core/placementhandlers/PlacementHandlerInitializer.java:9-31`): WeatheredCopper, Infested, Hut, Lectern, Netherrack, Gate, WayPoint, NamedGrave, Grave, Rack, DimensionFluid, Field, BarracksTower, DoDoor, DoBlock, BuilderIgnore, Jigsaw, Beehive; then Structurize BlockTagSubstitution, BlackListed, FluidSubstitution, Fire, GrassPath, Grass, Door, Bed, DoublePlant, SpecialBlockPlacementAttempt, FlowerPot, HopperClientLag, DripStone, FallingBlock, Banner, DoBlock, DoDoorBlock, Container, and the MineColonies General handler (replaces Structurize's).
- A cell whose world state already "matches" is never touched: `ST/placement/AbstractBlueprintIterator.java:53-60` `if (this.isRemoving() || !IPlacementHandler.doesWorldStateMatchBlueprintState(...) || info.getEntities().length != 0) { return ...NEW_BLOCK; } structureHandler.triggerSuccess(progressPos, Collections.emptyList(), false);`. A cell with block-entity data cannot match while the world has no block entity there (`ST/placement/handlers/placement/IPlacementHandler.java:24-28`).
- Placement of one cell: `ST/placement/StructurePlacer.java:180-243` - `sameBlockInWorld` (`:186` `worldState.getBlock() == localState.getBlock() && tileEntityData == null`) means no items are required or consumed; otherwise `getRequiredItems` minus "free" stacks (`:202-211`), missing -> `MISSING_ITEMS`; `DENY` -> `FAIL` ("Failed placement at: <pos>", `AbstractEntityAIStructure.java:266-268`); `PASS` -> nothing consumed.
- Builder AI stages (`MC/core/entity/ai/workers/AbstractEntityAIStructure.java:434-473`): new building `CLEAR, BUILD_SOLID, WEAK_SOLID, CLEAR_WATER, CLEAR_NON_SOLIDS, DECORATE, SPAWN`; upgrade or child (`colonyBuilding.getBuildingLevel() <= 0 && !colonyBuilding.hasParent()` false): the same without `CLEAR`; removal `REMOVE_WATER, REMOVE`. Stage filters `:196-264`, `:341-357`: BUILD_SOLID = cells with `BlockUtils.canBlockFloatInAir` and not deco; WEAK_SOLID = `BlockUtils.isWeakSolidBlock`; CLEAR_NON_SOLIDS = blueprint AIR cells where the world is not empty; DECORATE = everything not solid plus deco items (`MC/core/generation/defaults/DefaultBlockTagsProvider.java:23-40`: coral blocks, bell, lantern, gates, banners, signs, campfires); SPAWN = entities.
- Builder handler flags (`MC/core/entity/ai/workers/util/BuildingStructureHandler.java:180-230`): `fancyPlacement()` true; `allowReplace()` = stage != CLEAR; free stacks = empty, leaves (`itemStack.is(ItemTags.LEAVES)`), decoration placeholder; `isCreative()` = `Constants.BUILDER_INF_RESOURECES` (static false, `MC/api/util/constant/Constants.java:94`).
- Instant placement (`ST/operations/PlaceStructureOperation.java:38-99`): phase 0 solid, 1 weak solid, 2 `clearWaterStep`, 3 everything that is not solid (this is where AIR cells delete world blocks), 4 entities. No CLEAR stage, no resources (`CreativeStructureHandler`).
- Solid classes (`ST/util/BlockUtils.java:111-126`, `:477-498`, `:520-526`): "true solid" = survives without support, not replaceable, has collision, not Fallable/air/liquid, not in tag `structurize:weak_solid_blocks` (leaves, sand, gravel, anvils, concrete powder, ...); leaves count as solid only when not randomly ticking (`persistent=true`).

### C1. Substitution blocks and air

| Blueprint cell | Builder AI / pretty paste (fancy) | Non-pretty paste | Evidence |
|---|---|---|---|
| `structurize:blocksubstitution` | Nothing placed, world block kept, no resource, always "matches" (so never cleared either) | the substitution block itself is placed | `PlacementHandlers.java:991-995` `if (!placementContext.fancyPlacement()) { world.setBlock(pos, blockState, 3); } return ...PASS;`, `:1002-1004`, `:1011` `return placementContext.fancyPlacement() \|\| worldState.equals(blueprintState);` |
| `structurize:blocksolidsubstitution` | World block kept if it is a good floor block (full cube, not leaves; or farmland); otherwise replaced by `getSolidBlockForPos` and that block is REQUIRED | the block itself | `:924-929`, `:936-940`, `:947` `return worldState.equals(blueprintState) \|\| placementContext.fancyPlacement() && BlockUtils.isGoodFloorBlock(worldState);`. Builder's block: `AbstractEntityAIStructure.java:680-682` = hut setting FILL_BLOCK, default dirt (`MC/core/colony/buildings/modules/BuildingModules.java:572-581`). Creative: worldgen-derived block, fallback dirt (`BlockUtils.java:128-140`) |
| `structurize:blockfluidsubstitution` | Places the dimension's fluid, or sets `waterlogged=true` on the existing block; "matches" when the world cell is a fluid source, waterloggable or solid; never cleared; a lava bucket is required only where the dimension fluid is lava | the block itself | `:778-785`, `:802-812`, `:820`; `AbstractEntityAIStructure.java:352-353` `if (info.getBlockInfo().getState().getBlock() == ModBlocks.blockFluidSubstitution.get()) { return true; }` |
| `structurize:blocktagsubstitution` | Replaced by the block stored in its block entity (`captured_block {state, entity?, item}`, legacy `replacement {b,e,i}`); without stored data the replacement is AIR. Warnings: "Blueprint contains faulty tag substitution block with recursive data." / "...without data." | the tag block itself + NBT | `ST/placement/handlers/placement/BlockTagSubstitutionPlacementHandler.java:36-67`; `ST/blockentities/BlockEntityTagSubstitution.java:88-110`; `ST/component/CapturedBlock.java:25` `EMPTY = new CapturedBlock(Blocks.AIR.defaultBlockState(), Optional.empty(), ItemStack.EMPTY)` |
| `minecraft:air` | World block and non-living, non-item entities in the cell are removed; matches only real air; no resource. The builder mines the block first (CLEAR for new builds, CLEAR_NON_SOLIDS always) | same | `PlacementHandlers.java:253-266`, `:280` `return worldState.is(Blocks.AIR);`; `StructurePlacer.java:129-137` |

- Water in the footprint: `ST/placement/StructurePlacer.java:314-360` removes world fluid from every cell whose blueprint state has no fluid and is neither `blocksubstitution` nor `blockfluidsubstitution`.
- Official usage (PKL): `blocksubstitution` in 2,036 of 2,213 blueprints (840,519 cells), `blocksolidsubstitution` in 1,829 (1,012,852 cells), `blockfluidsubstitution` in 102, `air` in 2,202.

### C2. Tag `groundlevel`
- Defined as a global tag option (`ST/api/TagManager.java:38-41`: "groundlevel", "invisible"). Read only through `ST/blueprints/v1/BlueprintTagUtils.java:48-60`:
  `getNumberOfGroundLevels`: `return groundLevelPos != null ? blueprint.getPrimaryBlockOffset().getY() + groundLevelPos.getY() + 1 : defaultGroundLevels;`
  `getGroundAnchorOffset`: `return groundLevelPos != null ? -groundLevelPos.getY() : defaultGroundOffset;`
- Build tool: opened at the block adjacent to the clicked face with ground style 1 (`ST/items/ItemBuildTool.java:22` `openBuildToolWindow(context.getClickedPos().relative(context.getClickedFace()), 1, ...)`); `ST/client/gui/AbstractBlueprintManipulationWindow.java:385-394` `setGroundOffset(--(switch (this.groundstyle) { default -> BlueprintTagUtils.getGroundAnchorOffset(blueprint, 1); case 2 -> ...FromGroundLevels(blueprint, getNumberOfGroundLevels(blueprint, 1)); case 3 -> ...(blueprint, 3)); }))` (the value minus 1; confirmed earlier with `javap`), applied as `this.pos = this.pos.above(this.groundOffset);` (`ST/storage/rendering/types/BlueprintPreviewData.java:81-85`).
  - No tag: offset 0 -> the anchor sits in the cell on top of the clicked block; the layer at anchorY-1 is level with the clicked ground block, everything below the anchor is below the surface.
  - Tag at relative y = g: the anchor is raised by (-g - 1); the tagged layer is the one level with the clicked ground block. A tag at -1 equals the default.
- Other readers: supply camp (default 1) and ship (default 3): `MC/core/items/ItemSupplyCampDeployer.java:104`, `MC/core/items/ItemSupplyChestDeployer.java:105`; raid ship spawning (default 4) `MC/core/colony/managers/EventStructureManager.java:54`; `MC/core/colony/buildings/workerbuildings/BuildingStable.java:139`.
- Official hut blueprints (PKL, 1,506 hut-anchored): 584 have the tag (411 at relative y -1; range -8..+16), 922 have none; anchor height inside the blueprint ranges 0..15 (455 at y=1).

### C3. Layers below ground level
- The builder AI never reads `groundlevel` (only the readers listed in C2; `grep` for "groundlevel" over `MC/core` and `MC/api`). Below-ground layers are processed like any other: non-matching world blocks are mined (CLEAR) and the blueprint block is placed. Terrain is preserved only where the blueprint has `blocksubstitution` (always matches) or `blocksolidsubstitution` over a good floor block, or (for `grass_block`/`dirt` cells) where the world has any `#minecraft:dirt` block (`PlacementHandlers.java:889` `return placementContext.fancyPlacement() ? worldState.is(BlockTags.DIRT) : worldState.equals(blueprintState);`).
- CLEAR skips cells whose world block is air, fluid, bedrock or undestroyable (`AbstractEntityAIStructure.java:351-357`).

### C4. Tag `invisible` at the anchor position (0,0,0)
- Hides the blueprint from non-creative players in the build tool: `ST/blueprints/v1/BlueprintTagUtils.java:23-30` (`anchorTags.contains("invisible")`), `MC/api/blocks/AbstractBlockHut.java:95-99`, `WindowExtendedBuildTool.java:406`.
- On a child hut: keeps the child's own NBT `path` instead of resolving it in the parent's folder (`HutPlacementHandler.java:60`). Shown as "invisible" in the building browser (`MC/core/client/gui/WindowBuildingBrowser.java:298-300`).
- No effect on the builder AI.

### C5. Blocks with special handling / problematic blocks

| Block | Handling | Evidence |
|---|---|---|
| Beds | Only the FOOT cell places and costs one bed; the HEAD cell is a no-op (`PASS`). The head is expected to come from the block's own `setPlacedBy` (vanilla, not in these sources). | `PlacementHandlers.java:335-337`, `:344-349`; helper `:148-154` `placementFunction.execute(world, pos, blockState, flags); ... blockState.getBlock().setPlacedBy(world, pos, blockState, null, ...)` |
| Doors | Only the LOWER half places/costs; pretty placement ignores `open`/`powered` when matching | `:481-483`, `:491-492`, `:502-514` |
| Tall plants | Only LOWER is placed; as decompiled the item is added for both halves (`:539`) | `:529-531` |
| Chests, barrels, signs, furnaces, campfires... (`BaseEntityBlock`) | Block placed with exact state, then block-entity NBT loaded (contents and sign text included); required = block item + every contained item. Double chests have no special case: each half is its own cell with its own NBT. | `:428`, `:435-448`, `:457-459`; `:160-180` |
| Banners | Never "match" (`return false;`) so they are re-processed on every pass; required items come from the NBT, the banner item itself is added only `if (world.getBlockState(pos).equals(blockState))` (as decompiled) | `:294-300`, `:308-311`, `:321` |
| Flower pots | Pot item (unless an empty pot is already there) + the potted plant item | `:736-740`, `:748-752` |
| Falling blocks (`FallingBlock`/`Fallable`) | If the block below is not solid a support block is placed below first and charged; warning "Unable to use: ... as support for a falling block..." | `:633-651`, `:665-679` |
| Fire | Needs flint and steel | `:707` |
| `grass_block` / `dirt` | Pretty: charged as DIRT, matches any `#minecraft:dirt` | `:866`, `:880-882`, `:889` |
| Dirt path | Pretty: needs DIRT unless the world already has dirt | `:406-409` |
| Liquids (`LiquidBlock`, bubble column) | Pretty: non-source cells are skipped; water is free; lava free in nether-type dimensions; other sources need the bucket | `MC/core/placementhandlers/DimensionFluidHandler.java:39-51`, `:62-67` |
| Spawner, end portal, dragon egg | Never placed, always "match" | `PlacementHandlers.java:954-956`, `:963`, `:977` |
| Tag `structurize:blueprint_blacklist` | Never placed, always "match"; the tag ships EMPTY | `:364`, `:371`, `:385`; structurize jar `data/structurize/tags/block/blueprint_blacklist.json` |
| Structure block / structure void | Pretty: not placed, no cost | `MC/core/placementhandlers/BuilderIgnorePlacementHandler.java:27`, `:38`, `:63` |
| Domum Ornamentum blocks (`IMateriallyTexturedBlock`) | Matching requires the block entity with `textureData` (or `originalTextureData`); required item only `if (tileEntityData != null)` | `MC/core/placementhandlers/DoBlockPlacementHandler.java:57`, `:124`, `:164-176`; `ST/placement/handlers/placement/DoBlockPlacementHandler.java:115-131` (`} else { return false; }`) |
| Hut blocks | see B; hut item is charged for children (not barracks towers), anchor is skipped | `HutPlacementHandler.java:96-110` |
| Racks | own handler (`MC/core/placementhandlers/RackPlacementHandler.java:26`); linked to the building in `registerBlockPosition` (B6) | |
| `minecraft:light`, barrier | NO special case found (`grep` over handlers and worker AI): the general handler would demand the block's own item, which survival cannot obtain. Official packs contain none (0 of 2,213 for light, barrier, structure_void). | `MC/core/placementhandlers/GeneralBlockPlacementHandler.java:96-115`; `ST/util/BlockUtils.java:327-332` |
| Leaves | Item is free for the builder (`BuildingStructureHandler.java:198`); only `persistent=true` leaves count as solid (C0) | |

### C6. Block-entity contents (chest/barrel items)
- Placed: yes, the whole NBT is loaded into the new block entity (`PlacementHandlers.java:160-174` `BlockEntity newTile = BlockEntity.loadStatic(pos, world.getBlockState(pos), tileEntityData, world.registryAccess()); ... world.setBlockEntity(newTile);`).
- Required as resources: yes, recursively (`ST/api/ItemStackUtils.java:37-58`, `deepExtractItemHandler`), added by the container handler (`PlacementHandlers.java:458`), the hut handler (`HutPlacementHandler.java:104-105`) and the general handler (`GeneralBlockPlacementHandler.java:105-107`).
- Block-entity NBT on a block without block entity: `GeneralBlockPlacementHandler.java:68-80` warns "Schematic with invalid blockentity data for block:... in pack:... schematic:... blockentitydata:..." and returns `PASS`.
- Official supply camp: plain `Items` lists in barrels/chest (C/D4).

### C7. Entities
- Spawned from their NBT at `entity pos + (centerPos - primaryOffset)` with a fresh UUID; skipped when an entity of the same class already sits at exactly that position: `ST/placement/StructurePlacer.java:249-277`.
- `:275-277` `&& (!(entity instanceof Mob) || this.handler.isCreative()) && (!(entity instanceof TextDisplay) || this.handler.isCreative() && !this.handler.fancyPlacement())` - mobs only in creative placement; text displays only in non-pretty creative paste.
- Required items for the builder: `ST/api/ItemStackUtils.java:105-116` spawn item (item frame -> frame item; otherwise the entity's pick result; spawn eggs excluded) plus contents (`:120-159`: inventories, the framed item, item entities). Missing -> `MISSING_ITEMS` (`StructurePlacer.java:288-289`). Failure to restore logs "Couldn't restore entity" (`:305-306`).
- Entities are also processed when the block of their cell is placed (`:193`) and in the SPAWN stage.
- Official packs (PKL): item_frame in 169 blueprints, armor_stand 52, painting 26, text_display 2, minecarts 5.

### C8. Exact blockstate or recomputed?
- Exact: `MC/core/placementhandlers/GeneralBlockPlacementHandler.java:62-64` places `placementState` (= the blueprint state) with flag 3, and matching is exact (`:121-129` `return worldState.equals(blueprintState) ? true : ...`).
- Exceptions, recomputed at placement with `getStateForPlacement`: `:45-57` `if (blockState.getBlock() instanceof WallBlock || ... FenceBlock || ... PillarBlock || ... IronBarsBlock)` (`PillarBlock` is Domum Ornamentum's, import `:3`); these and fence gates also match on block identity alone (`:123-129`). Same for the Domum Ornamentum variants (`DoBlockPlacementHandler.java:69-85`, `:167-176`).
- A same-block/different-state cell without block-entity data is re-placed without consuming an item (`StructurePlacer.java:186`, `:202`, `:234`).
- What vanilla does to neighbours after `setBlock(..., 3)` (stair shapes, connections) is not in these sources: see UNKNOWN.

---------------------------------------------------------------------------------------------------

## D. PACK UI AND FIXED PATHS

### D1. What the build tool needs from a pack
- Categories = sub-directories: `ST/storage/StructurePacks.java:292-312` - `if (subFile.endsWith("icon.png")) { newCategory.hasIcon = true; } else if (Files.isDirectory(subFile)) { newCategory.isTerminal = false; }`; a folder holding both blueprints and sub-folders gets an extra "current folder" category (`:317-319`). Files must end in `blueprint` to be listed (`:256`).
- Icons: `ST/client/gui/WindowExtendedBuildTool.java:242-251` - `icon.png` and `icon_disabled.png` inside the category folder, else (or on exception) `textures/gui/buildtool/default.png`. Official packs ship both files for the top-level folders only (agriculture, craftsmanship, decorations, education, fundamentals, infrastructure, military, mystic, walls); sub-categories have none (`JAR` listing).
- Names: literal folder name with the first letter upper-cased - `:258` `Component.literal(id.substring(0, 1).toUpperCase(Locale.US) + id.substring(1))`; sub-categories `:636-638` (last path element). There are NO translation keys: neither `assets/minecolonies/lang/en_us.json` (3,898 keys) nor `assets/structurize/lang/en_us.json` (236 keys) contains a key or value for fundamentals/craftsmanship/husbandry/horticulture/infrastructure/mineshafts/decorations.
- Folder names known from official packs (`JAR`, medievaloak): agriculture/{horticulture,husbandry}, craftsmanship/{carpentry,luxury,masonry,metallurgy,storage}, decorations/{misc,supplies}, education, fundamentals, infrastructure/{canal,crossroads,mineshafts}, military, mystic, walls/{corner,gate,segment,tower}. Only the paths in D3 are hard-coded; all other names are free.
- Pack list (`ST/client/gui/WindowSwitchPack.java:84-88`, `:110-134`, `:160-183`): name, description, authors as literals, icon from pack.json.

### D2. Hut blueprint vs decoration; greyed out
- Decided by the anchor BLOCK only: hut blocks (`AbstractBlockHut`, named + leveled + requirements) get one button per hut type with levels/alternatives (A6); `minecolonies:decorationcontroller` is leveled but unnamed (`MC/core/blocks/BlockDecorationController.java:52-57`, level = all digits of `schematicName`, `:193-200`); anything else is a plain blueprint listed by file name.
- Official anchor statistics (PKL): 1,506 hut blocks, 372 `minecolonies:decorationcontroller`, 145 `structurize:blocksolidsubstitution` (no block entity), 47 `minecraft:air`, 36 plantation field, 29 `structurize:blocktagsubstitution`.
- Survival placement of non-hut blueprints opens the decoration build window (`SurvivalHandler.java:213-223`); with a leveled anchor the request starts from `blueprintPath.replace(levelx + ".blueprint", "1.blueprint")`. The decoration work order then rebuilds its path from `schematicName` (A4), so a decoration controller's `schematicName` must equal its file name. Decoration requests need a built builder hut (`MC/core/colony/workorders/WorkOrderDecoration.java:49-51`); a missing file logs `"Schematic %s doesn't exist on the server."` (`MC/core/network/messages/server/DecorationBuildRequestMessage.java:102-103`).
- Greyed out: A6 (requirements of the hut block; creative never locked).

### D3. Every hard-coded blueprint path/name found

| Path / name | Feature | Pack searched | If missing | Evidence |
|---|---|---|---|---|
| `decorations/supplies/supplycamp.blueprint` | Supply Camp item | client's selected pack | Pack is not offered in the supply pack switcher; no preview, nothing placed. No fallback. | `MC/core/client/gui/WindowSupplies.java:55` `pack -> Files.exists(pack.getPath().resolve("decorations/supplies/" + type + ".blueprint"))`, `:61-62`; `MC/core/items/ItemSupplyCampDeployer.java:85-89` |
| `decorations/supplies/supplyship.blueprint` | Supply Ship item (overworld) | same | same | `MC/core/items/ItemSupplyChestDeployer.java:86` `String name = WorldUtil.isNetherType(world) ? "nethership" : "supplyship";` |
| `decorations/supplies/nethership.blueprint` | Supply Ship item in nether-type dimensions | same | same; only the official `warped` pack ships it | same line; `JAR` |
| `infrastructure/mineshafts/minermainshaft.blueprint` | Miner main shaft | miner hut's pack | FALLBACK to pack "Minecolonies Original" | `MC/core/entity/ai/workers/util/MineNode.java:201`; `MC/core/colony/workorders/WorkOrderMiner.java:34-41` |
| `infrastructure/mineshafts/minerx2top`, `minerx4`, `minerx2right`, `minerx2left`, `minerx3leftright`, `minerx3topleft`, `minerx3topright` (`.blueprint`) | Miner tunnel nodes | same | same fallback | `MineNode.java:203-210`; `MC/core/colony/buildings/workerbuildings/BuildingMiner.java:167-170` `new WorkOrderMiner(structurePack, style + ".blueprint", style, rotMir, structurePos, false, buildingMiner.getPosition())` |
| `<quarry path minus "1.blueprint">shaft1.blueprint` (default `infrastructure/mineshafts/<schematicName>shaft1.blueprint`) | Quarry pit | quarry's pack | same `WorkOrderMiner` fallback to "Minecolonies Original" with the SAME path (exists there only for the official names) | `MC/core/entity/ai/workers/production/EntityAIQuarrier.java:129-151` |
| `decorations/ships/{small_,medium_,big_}{pirate_ship,sunk_ship,norsemen_ship}.blueprint` | Ship raids | ALWAYS "Minecolonies Original" | n/a (never looked up in a custom pack) | `MC/core/colony/events/raid/AbstractShipRaidEvent.java:91-93`; `MC/core/colony/events/raid/pirateEvent/ShipBasedRaiderUtils.java:62-64` |
| `infrastructure/misc/waypoint.blueprint`, `infrastructure/misc/patrolpoint.blueprint` | Client waypoint / patrol-point previews | ALWAYS "Minecolonies Original" | n/a. Trigger: selected blueprint's path contains "infrastructure" | `MC/core/client/render/worldevent/ColonyWaypointRenderer.java:17-21`; `ColonyPatrolPointRenderer.java:23-24` |
| `<folder>/<hut>1.blueprint` default mapping | Huts with empty/"null" path | hut's pack | path stays, later load fails as in A3 | A9 |
| `"Colonial"` | Default pack of a building/colony with empty pack | | | `MC/api/util/constant/Constants.java:34` `DEFAULT_STYLE = "Colonial"`; `AbstractSchematicProvider.java:37`, `:147-150` (warn "Loaded empty style, setting to Default") |
| `scans/` prefix | Refused for hut placement | | message `...structures.buildingmissing` | `SurvivalHandler.java:109` |
| `"supplyship"` / `"supplycamp"` substring in the path | Chooses which item is consumed | | | `MC/core/placementhandlers/main/SuppliesHandler.java:65`, `:71` |
| file name containing `minermainshaft` | Miner decides "new level" vs "node finished" | | | `MC/core/entity/ai/workers/production/EntityAIStructureMiner.java:656-694` |

Grep also covered "field", "walls", "gate", "graveyard", "barrackstower": no further hard-coded pack paths (those are block/building ids or tag names). The official `walls/`, `infrastructure/fields|roads|...` folders are ordinary content.

### D4. What a pack needs so a player can START a colony with it
1. Supply item: `decorations/supplies/supplycamp.blueprint` and/or `supplyship.blueprint` in the pack (D3). Placement is refused for client-side packs or packs unknown to the server: `SuppliesHandler.java:54` `if (!clientPack && StructurePacks.hasPack(packName)) {` else `com.minecolonies.coremod.structures.nocustomcamps`; one per player (`:57-61`, `...error.supplychestalreadyplaced`). Placed with pretty creative placement (`:89`).
2. Placement checks (client side, skipped with config `nosupplyplacementrestrictions`): camp - `ItemSupplyCampDeployer.java:104-105` `int groundHeight = BlueprintTagUtils.getNumberOfGroundLevels(blueprint, 1) - 1;`, the world block under each column must be solid unless the blueprint cell at ground height is `blocksubstitution`, the cell above must not be solid, one third tolerance (`:111-123`). Ship - `ItemSupplyChestDeployer.java:105` `int waterLevel = BlueprintTagUtils.getNumberOfGroundLevels(ship, 3);`, water below, no solids up to waterLevel+7 unless the cell is `blocksubstitution` (`:110-122`).
3. The camp/ship must itself contain the town hall: official `medievaloak/decorations/supplies/supplycamp.blueprint` (size 11x10x12, anchor (6,1,8) = `structurize:blocktagsubstitution` with entity `structurize:tagsubstitution`, bdp `schematicName` "supplycamp", tags `invisible` at (0,0,0) and `groundlevel`) holds a barrel with `Items: [minecolonies:blockhuttownhall, structurize:sceptergold, 16 paper]`, more barrels/chest with logs, stone, food, tools, and two `minecolonies:rack`. The ship has the same loadout. No code adds these items.
4. Town hall: the player places `fundamentals/townhall<N>` with the build tool (town hall allowed outside colonies, `MC/core/event/EventHandler.java:423-452`), then founds the colony in the town hall GUI: `MC/core/client/gui/townhall/WindowTownHallColonyManage.java:71-76` sends `CreateColonyMessage(..., StructurePacks.selectedPack.getName(), ((TileEntityColonyBuilding)entity).getBlueprintPath())`; server `MC/core/network/messages/server/CreateColonyMessage.java:77-78` `hut.setStructurePack(StructurePacks.getStructurePack(pack)); hut.setBlueprintPath(this.pathName);` and `:101-102` `createColony(world, this.townHall, sender, this.colonyName, pack); ...addNewBuilding(...)`. The colony's pack is the client's selected pack; clients entering the colony auto-select it (`MC/core/colony/ColonyView.java:468-475`).
5. Everything else is per-building: for each hut the player wants, the level series in the pack (A).

### D5. Miner
- Hut tags: `BuildingMiner.java:151-156` `Set<BlockPos> cobblePos = map.getOrDefault("cobble", new HashSet<>()); Set<BlockPos> ladderPos = map.getOrDefault("ladder", new HashSet<>()); if (!cobblePos.isEmpty() && !ladderPos.isEmpty()) {` (first of each). Missing -> the miner never works: `EntityAIStructureMiner.java:126-140` interaction `entity.miner.invalidmineshaft`.
- Geometry from the two tags: `BuildingMiner.java:188-199` rotation from `ladder - cobble` (x=+1 R90, z=+1 R180, x=-1 R270, else NONE) - they must be horizontal neighbours; shaft placed at `ladderPos + 3*vector`, y = last ladder + 2 (`EntityAIStructureMiner.java:493-500`); the ladder column is followed downward with `WorkerUtil.getLastLadder` (`MC/core/util/WorkerUtil.java:201-203`).
- Level layout constants: `MC/core/entity/ai/workers/util/MinerLevel.java:46-58` (cobble centre = cobble - 3*vector, ladder centre = cobble + 4*vector), node spacing 7 (`MineNode.java:23`), mining depths `{48, 16, -16, -100}` (`BuildingMiner.java:38`).
- Level sign: a sign in `minermainshaft` whose first line is `level_placeholder` (`WorkerUtil.java:143-164`).
- Official pieces (`JAR`, medievaloak): `minermainshaft` 9x4x9 anchor (4,0,4); all seven node pieces 7x5x7 anchor (3,0,3); anchor block `structurize:blocktagsubstitution`, `schematicName` = file name, corners = full box, tag `invisible`. medievaloak ships exactly these 8 files; colonial/fortress/spacewars/original add `simplequarry1`, `simplequarryshaft1`, `mediumquarry1`, `mediumquarryshaft1`.
- A pack may omit all eight files (fallback, D3). Sizes are not validated by code (UNKNOWN).

### D6. Quarry
- `EntityAIQuarrier.java:110-119` work order at `quarry.getPosition().below(2)` with the quarry's pack and rotation; path `:129-151`: `path = quarry.getBlueprintPath().replace('\\', '/').replace("1.blueprint", "shaft1.blueprint"); if (!path.endsWith("shaft1.blueprint")) { path = path.replace(".blueprint", "shaft.blueprint"); }`; first tag at the anchor starting with `shaft=` overrides (`:140-145`; with "/" a full path, else same folder); `.blueprint` appended if missing.

### D7. Position tags read by code (function degrades when absent; consequences not traced one by one)
- Names: `MC/api/util/constant/SchematicTagConstants.java:4-47` (sit, work, sit_in, sit_out, stand_in, stand_out, building_sign, groundlevel, knight, archer, gate, patrol_point, cobble, ladder, leisure, plantation field tags ...).
- Call sites: cook `sit`/`sit_in`/`sit_out` (`BuildingCook.java:47-70`), school `sit` (`BuildingSchool.java:83`), archery `work` (`BuildingArchery.java:70`), any worker `work` (`MC/core/entity/ai/workers/AbstractEntityAIBasic.java:431`), crafters `sit*`/`stand_in`/`stand_out` (`MC/core/entity/ai/workers/crafting/AbstractEntityAICrafting.java:110-146`), gatehouse `knight`/`archer` >= 2 each and `gate` (`BuildingGateHouse.java:80-91`, `TavernBuildingModule.java:144`, `TeleportToColonyMessage.java:91`), stable `stall`/`patrol_point`/`groundlevel` (`BuildingStable.java:45,132,139`), nether worker `portal` (`BuildingNetherWorker.java:186`), plantation work tags (`BuildingPlantation.java:79`), `building_sign` sign text (`TileEntityColonyBuilding.java:307`), miner `cobble`/`ladder` (D5).

---------------------------------------------------------------------------------------------------

## E. TESTING HOOKS

### E1. Structurize commands
Root `structurize`, registered for all environments, NO permission requirement on any node (`ST/commands/EntryPoint.java:11-20`, `ST/commands/AbstractCommand.java:20-22` `return CommandSelection.ALL;`; `grep` finds no `requires`/`hasPermission` in `ST/commands`).

| Command | Syntax | Checks | Console (no player) | Evidence |
|---|---|---|---|---|
| paste | `/structurize paste <pos> <pack> <path> [<rotation_mirror> [<pretty> [<player>]]]` - pack/path are Brigadier `string()`; dots in path become `/`, dots in pack become spaces; `.blueprint` is appended; rotation_mirror in NONE, R90, R180, R270, MIR_NONE, MIR_R90, MIR_R180, MIR_R270 (`ST/api/RotationMirror.java:17-25`); defaults NONE / pretty=true | player source must be creative (`PasteCommand.java:46-47`); a `ServerPlayer` is mandatory (`:49-50` `com.structurize.command.playernotfound`); unknown pack `:77-78` `...paste.no.pack`; missing file `:81-83` `...paste.no.blueprint` | Only the 6-argument form, with an ONLINE player's name (`:140-152` `getPlayerList().getPlayer(profile.getId())`). The shorter forms use `source.getPlayer()` = null. | `ST/commands/PasteCommand.java:44-102`, `:108-175` |
| pasteFolder | `/structurize pasteFolder <pos> <pack> <path> [<rotation_mirror> [<pretty> [<plotSize 16..128>]]]` (default plot 34) | needs a creative player as SOURCE | No | `ST/commands/PasteFolderCommand.java:48-144`, `:180-198`; passes the FOLDER as the hut path (`:117`), so pasted huts cannot be upgraded later |
| scan | `/structurize scan <pos1> <pos2> [<anchor_pos>]` or `<pos1> <pos2> <player> [<filename> [<anchor_pos>]]` | creative check; result is sent to that player's CLIENT to save | No (needs an online client) | `ST/commands/ScanCommand.java:36-62`, `:101-120` |
| DO | `/structurize DO <start> <end> <world>` | none | Yes; prints blockstates with `System.out.println`; loop counters are not reset, so only the first row is printed | `ST/commands/UpgradeCommand.java:22-56` |
| updateSchematicPack | `/structurize updateSchematicPack <pack>` (greedy string) | none | Yes; "Failed to find pack: <name>" for an unknown pack; reads every `.blueprint` with `NbtIo.readCompressed`, reports "Error loading blueprint: ..." per bad file, ends "Finished updating schematics in pack: <name>". Rewrites files whose `mcversion` differs (see UNKNOWN). | `ST/commands/UpdateSchematicPackCommand.java:31-96` |
| updateschematics | `/structurize updateschematics` | integrated server only | No | `ST/commands/EntryPoint.java:13`; `ST/commands/UpdateSchematicsCommand.java:44-66` |

Paste of a hut-anchored blueprint (`PasteCommand.java:89-94`): `specialAnchor.setup((ServerPlayer)player, world, pos, blueprint, rotMir, pretty, packName, path)` then `getStructureHandler(...)`. `setup` (`AbstractBlockHut.java:177-222`): needs `pretty=true` (or a non-creative player) to do anything; requires `canPaste` (`:230-250`: colony at the position, else only a town hall; the player needs PLACE_HUTS; `canPlaceAt`); errors "BuildTool: building is null!" / "No colony for <player>". Result: a registered building whose level comes from `schematicName` (A4). A town hall pasted outside a colony stays a structure without a colony (`:189-194`).

### E2. MineColonies commands
Roots `/minecolonies` and alias `/mc` (`MC/core/commands/EntryPoint.java:61-137`); no Brigadier `requires`; precondition per class: `IMCCommand` = player or permission 4 (`MC/core/commands/commandTypes/IMCCommand.java:39-41`), `IMCOPCommand` = permission 4 or op player, else `com.minecolonies.command.notop` (`IMCOPCommand.java:11-25`), `IMCColonyOfficerCommand` = permission 4, op, or colony officer (`IMCColonyOfficerCommand.java:12-24`). The dedicated-server console has permission 4.

- colony: `addOfficer <colonyID> <player>` (officer), `setRank <colonyID> <player> <rank>` (OP), `setowner <colonyID> <player>` (officer), `claim <colonyID> <range 0..10> <add>` (OP; needs a Player sender: `MC/core/commands/colonycommands/CommandClaimChunks.java:25-26` `if (!(sender instanceof Player)) { return 0;`), `claiminfo [<location>]` (OP), `teleport <colonyID>` (officer), `delete <colonyID> [<delete buildings> [<confirm>]]` (officer), `canSpawnRaiders <colonyID> <bool>` (OP), `raid ...` (OP), `home`, `list [<page>]`, `setDeleteable <colonyID> <bool>` (OP), `reclaimchunks <colonyID>` (OP, player), `loadBackup <colonyID>` (OP; `MC/core/commands/colonycommands/CommandLoadBackup.java:15-16` `BackUpHelper.loadColonyBackup(colonyId, ...dimension(), true, true)`), `loadAllColoniesFromBackup` (OP), `info <colonyID>` (officer; prints id, name, mayor, citizens, coordinates: `CommandColonyInfo.java:38-53`), `printStats`, `resetStats`, `raidhistory`, `export <colonyID>` (OP), `chunkstatus <colonyID>` (officer), `requestsystem-reset <colonyID>`, `requestsystem-reset-all` (OP), `setAbandoned <colonyID>` (officer).
- citizens: `info|kill|reload <colonyID> <citizenID>`, `list <colonyID> [<page>]`, `modify <colonyID> <citizenID> saturation =|+|- <value>`, `spawnNew <colonyID>` (OP; console-usable: `MC/core/commands/citizencommands/CommandCitizenSpawnNew.java:19-20`), `teleport`, `walk`, `trackPath`, `trackPathType`.
- general: `kill animals|chicken|cow|monster|pig|raider|sheep` (OP), `whereami`, `whoami`, `ranks <player> [<page>]` (OP), `forceunloadchunks`, `backup` (OP), `resetsupplies <player>` (OP), `help`, `scan ...` (same syntax as Structurize scan, `MC/core/commands/generalcommands/ScanCommand.java:65-225`), `prune-world-now [<stage> [<radius 100..5000>]]` (OP); under `/mc` only: `trackPath <entity>`, `toggleDebugging <player>` (OP).
- Flagged: NONE of them creates a colony, places a hut, upgrades a building or sets a building level. `createColony` has exactly one caller, the player-sent network message (`grep "\.createColony("`: `MC/core/network/messages/server/CreateColonyMessage.java:101`; implementation `MC/core/colony/ColonyManager.java:78-98`, log "New Colony Id: %d by %s"). `colony claim` only adds chunk claims to an existing colony. `colony loadBackup` restores a colony from a backup file (not traced further).

### E3. What a headless dedicated server can and cannot exercise
- Without any client: pack registration (log), `updateSchematicPack` (every file readable), `DO` (read back block states). No building can be created.
- With one logged-in player who founded a colony through the GUI: from the console `structurize paste <x> <y> <z> "<Pack Name>" <folder.base1> NONE true <player>` creates a real, registered building per blueprint (level from `schematicName`); `minecolonies colony info <id>` and `citizens spawnNew <id>` are console-usable. Builder-driven upgrades need the GUI (hut GUI sends the build request; no command).
- Config switches relevant to tests (`MC/api/configuration/ServerConfiguration.java`): `blueprintbuildmode` (`:136`; `AbstractBlockHut.java:178-187` skips the paste permission check and the building registration), `nosupplyplacementrestrictions` (`:92`), `allowinfinitesupplychests` (`:77`), `allowinfinitecolonies` (`:78`). Builder infinite resources is a static constant, not a config (`Constants.java:94`).

### E4. Log / chat messages worth grepping
Pack and file level (Structurize):
- "Registered structure pack: <name>" (info, `ST/storage/StructurePacks.java:359`); "Wrong Pack Format: <name>" (`:338`); "Missing Mod: <modId> for Pack: <name>" (`:344`); "Error Reading pack: " (`:378`); "Error Reading Json: <path>" (`:381`).
- "Error loading blueprint: <pack>:<path>" (`:188`, `:219`); "Error loading individual blueprint: <file>" (`:266`); "Error loading blueprints from folder: <path>" (`:271`); "Error loading category: " (`:307`); "Error loading categories from folder: " (`:314`); "Error reading blueprint data: " (`:237`).
- "Found missing mods for Blueprint, some blocks may be missing: <mod>" (`ST/blueprints/v1/BlueprintUtil.java:446`); "Blueprint reader: something went wrong loading block at position: <i>" (`:249`), "...loading tile entity at position: <i>" (`:306`), "...loading entity at position: <i>" (`:324`).
- "Couldn't retrieve blueprint: <path>" (`ST/storage/BlueprintPlacementHandling.java:48`); "Unable to find any PlacementHandler for {}; this should be impossible." (`PlacementHandlers.java:121`); "Blueprint contains faulty tag substitution block with recursive data." / "...without data." (`BlockTagSubstitutionPlacementHandler.java:45`, `:49`); "Unable to use: ... as support for a falling block..." (`PlacementHandlers.java:648-649`); "Couldn't restore entity" (`StructurePlacer.java:306`).

Building level (MineColonies):
- "Couldn't find structure with name: <path> in: <pack>. Aborting loading procedure" (`AbstractEntityAIStructure.java:421-428`; `ColonyUtils.java:31-60` prints pack and path the other way round).
- "Failed placement at: <pos>" (`AbstractEntityAIStructure.java:267`); "Unable to place TileEntity" (`HutPlacementHandler.java:87`, `GeneralBlockPlacementHandler.java`, `DoBlockPlacementHandler.java:107`); "Schematic with invalid blockentity data for block:..." (`GeneralBlockPlacementHandler.java:68-80`).
- "Couldn't get level from hut: <hut>. Potential corrubt blockEntity data." (`AbstractBlockHut.java:153-165`); "BuildTool: building is null!" (`AbstractBlockHut.java:192`, `SurvivalHandler.java:181`); "No colony for <player>" (`AbstractBlockHut.java:200`).
- "Colony %d unable to create AbstractBuilding for %s at %s" (`RegisteredStructureManager.java:459-512`); "Unknown building type '%s'." (`MC/core/colony/buildings/registry/BuildingDataManager.java:52-68`).
- "TileEntity with invalid data, restoring correct data from schematic." (`AbstractSchematicProvider.java:226`); "Failed to load blueprintfuture for: pack:... name:..." (`:264`); "Loaded empty style, setting to Default" (`:148`); "Broken deco-controller at: {}" (`AbstractWorkOrder.java:538-582`).
- "Builder (%d:%d) ERROR - Finished, but missing building(%s)" (`AbstractEntityAIStructureWithWorkOrder.java:362-369`); "Schematic %s doesn't exist on the server." (`DecorationBuildRequestMessage.java:103`); "Could not load structure!" (`CreativeBuildingStructureHandler.java:88-103`); "Handling Survival Placement in Colony" (warn on every survival placement, `SurvivalHandler.java:225`; not an error); "New Colony Id: %d by %s" (`ColonyManager.java:90`); "Error during running command:" (`IMCCommand.java:30-37`).
- Chat keys: `com.minecolonies.coremod.invalidbuilding`, `...structures.buildingmissing`, `...structures.nocustomcamps`, `...structures.nocustomhuts`, `entity.miner.invalidmineshaft`, `com.minecolonies.coremod.worker.noupgrade`, `...worker.needbarracks`, `com.structurize.command.paste.no.pack`, `.no.blueprint`, `.no.perm`, `.success`, `com.structurize.command.playernotfound`.

---------------------------------------------------------------------------------------------------

## UNKNOWN / NOT SETTLED BY THE CODE READ

1. Vanilla behaviour outside the two decompiled mods (the vanilla jar `/tmp/claude-0/s/443615287592/scratchpad/mc/vanilla/server-1.21.1.jar` was not decompiled): what neighbour updates after `setBlock(..., 3)` do to stair shapes and fence/wall/pane connections of already placed blocks; that `setPlacedBy` of beds/doors/tall plants creates the second half; exact behaviour of `BlockPosArgument.getSpawnablePos` and of Brigadier `string()` quoting.
2. Domum Ornamentum `textureData` schema: the DO source was not decompiled; only "the block entity must carry `textureData`" is established (C5).
3. Miner shaft/node sizes: the code uses fixed offsets (node spacing 7, shaft at ladder + 3) but never validates blueprint size or anchor. Only the official geometry (9x4x9 anchor (4,0,4); 7x5x7 anchor (3,0,3)) is known to fit. Looked at: `MineNode`, `MinerLevel`, `BuildingMiner`, `EntityAIStructureMiner`.
4. `largequarry`: id and block exist, no registration in `ModBuildingsInitializer` (54 entries checked) - treated as not a building in this version; not confirmed at runtime.
5. `/structurize updateSchematicPack` on a dedicated server when a file's `mcversion` differs: the re-save path references the client class `Minecraft.getInstance()` (`UpdateSchematicPackCommand.java:61`). Not executed. Keeping `mcversion` 3955 avoids that branch.
6. Hand-placing a hut ("place directly", `MC/core/network/messages/server/DirectPlaceMessage.java:69-76`) reads the server JVM's static `StructurePacks.selectedPack`; nothing in the code read sets it on a dedicated server (`ST/storage/StructurePacks.java:43`, `:355-356`, `:418-432`). Outcome on a dedicated server not verified; the build tool route does not depend on it.
7. "Pastable" hut items (`SurvivalHandler.java:161-173`) build the path as `blueprintPath.substring(0, blueprintPath.length() - 1) + level` from a path that includes `.blueprint`, and `StructurePacks.getBlueprint` does not append an extension: looks broken as decompiled, independent of the pack. Not executed.
8. Banner and tall-plant required-item logic is quoted as decompiled (C5) and looks odd; real cost not verified.
9. Consequences of each missing work tag (D7) were not traced individually; only the call sites are listed.
10. Client behaviour when `icon.png` exists without `icon_disabled.png` (`OutOfJarResourceLocation` not read), and how a folder with both blueprints and sub-folders is displayed: not verified. Ship both icons and keep blueprints in leaf folders.
11. `/minecolonies colony loadBackup` as a headless way to bring a prepared colony into a world: only the call into `BackUpHelper.loadColonyBackup` was read.
12. Whether a console paste passes `canPlaceAt` for every hut type (e.g. one-per-colony limits) was not traced (`AbstractBlockHut.java:249`).
