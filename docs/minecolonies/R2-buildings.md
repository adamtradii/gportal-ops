> Research notes made for this pack (static reading of the decompiled mods and statistics over the official packs; nothing here is copied design). `MC/` and `ST/` = decompiled minecolonies 1.1.1368 / structurize 1.0.832; paths under /tmp are from the session that did the reading and no longer exist.

# R2: what each MineColonies building needs from its blueprint

Scope: MineColonies 1.1.1368 and Structurize 1.0.832 for Minecraft 1.21.1 (NeoForge), read from the decompiled sources in `/tmp/claude-0/s/443615287592/scratchpad/mc/src/` and from the official blueprints. Read-only research; nothing here was tested in game.

How to read this file:

- Section 1: compact table, one row per registered building type (54).
- Section 2: mechanics shared by all types (how blocks get registered, beds, furnaces, levels, tags, walking, sitting, what the hut block entity must carry).
- Section 3: direct answers (functional block ids and properties; residence beds).
- Section 4: per-type detail with `path:line` and code quotes.
- Section 5: official statistics per type and level. Section 6: files the PACK must contain besides the huts. Section 7: tags that occur in official files but that no code reads. Section 8: UNKNOWN list.

Conventions:

- `MC/` and `ST/` path prefixes are defined at the top of section 2.
- "Official" = the 2213 blueprints of the five packs in `/tmp/claude-0/s/443615287592/scratchpad/mc/official_medievaloak_fortress_spacewars_colonial_original.pkl` (medievaloak, fortress, spacewars, colonial, original), plus spot checks of the same files inside `/tmp/claude-0/s/443615287592/scratchpad/mc/jars/minecolonies-1.1.1368-1.21.1.jar`.
- Every building also registers `minecolonies:blockminecoloniesrack` as storage (G1); the table lists only what a type registers IN ADDITION. A vanilla chest is never building storage.
- Tag positions are relative to the hut block and rotate with the blueprint (G5). R = required, o = optional.
- Hut block ids are `minecolonies:<name>`; the block entity is `minecolonies:colonybuilding` unless noted.
- Code quotes are copied from the Vineflower output with line breaks removed; `...` marks an omission. Line numbers are those of the decompiled files under `mc/src/`, not of the upstream source.

## 1. Compact table

| type id | hut block | max level | registered from the structure (besides racks) | tags read | minimum to function (L1; growth to top level) | detail |
|---|---|---|---|---|---|---|
| alchemist | `blockhutalchemist` | 5 | `minecraft:brewing_stand`, `minecraft:soul_sand`, any `#minecraft:leaves` | `work` o | hut + 1 brewing stand (none = worker blocked); soul sand with air above = nether wart plots, leaves = mistletoe source. L5: 5 stands, ~10 soul sand, leaves | 4.3 |
| archery | `blockhutarchery` | 5 | beds, `minecraft:target`, `minecraft:glowstone` (stand marker) | `work` o (replaces glowstone stands) | hut + per trainee 1 bed, 1 target, 1 stand with a clear ray from the cell beside the stand to the target. L5: 5 of each | 4.1 |
| baker | `blockhutbaker` | 5 | `minecraft:furnace` | `work` o | hut + 1 furnace with a free cell beside it. Official 1/2/3/4/5 | 4.3 |
| barracks | `blockhutbarracks` | 5 | child huts `minecolonies:blockhutbarrackstower` | none | hut + 1 tower hut inside the blueprint; `barrackstower<N>.blueprint` in the same folder. Official tower huts 1/2/3/4/4 | 4.1 |
| barrackstower | `blockhutbarrackstower` | 5 (capped by barracks level) | beds (registered, never read: guards do not sleep) | none | hut only. Official beds 1/2/3/4/5 (decoration by code) | 4.1 |
| beekeeper | `blockhutbeekeeper` | 5 | nothing (hives are linked by the player with the scepter) | none | hut; ship `minecraft:beehive` blocks for the player to link. Hive cap 1/2/4/8/16 | 4.4 |
| blacksmith | `blockhutblacksmith` | 5 | nothing | `work` o | hut only | 4.3 |
| builder | `blockhutbuilder` | 5 | nothing | none | hut only (official racks 1/4/6/8/8); files `builder1..5` must all exist | 4.6 |
| chickenherder | `blockhutchickenherder` | 5 | nothing | none | hut + closed pen with gate INSIDE the blueprint box; player brings the animals; herd target level x 2 | 4.4 |
| combatacademy | `blockhutcombatacademy` | 5 | beds, `minecraft:carved_pumpkin` standing on `minecraft:hay_block` (dummy) | none | hut + per trainee 1 bed and 1 dummy with a free cell beside the hay. L5: 5 of each | 4.1 |
| composter | `blockhutcomposter` | 5 | `minecolonies:barrel_block` | none | hut + 1 compost barrel. Official 1/2/3/4/5 | 4.4 |
| concretemixer | `blockhutconcretemixer` | 5 | blueprint cells of flowing water `minecraft:water[level=3..7]` (slots) | `work` o | hut + 1 water source feeding a 1-wide floor channel 7 long with a walkway (5 slots). Same at L5 | 4.3 |
| cook (restaurant) | `blockhutcook` | 5 | `minecraft:furnace` | `sit`, `sit_in`, `sit_out` (R: at least one `sit` or `sit_in`) | hut + 1 furnace + seats inside the box. Official furnaces 1/2/3/4/5, seats 5.5/10.5/16.5/24/26 | 4.2 |
| cowboy | `blockhutcowboy` | 5 | nothing | none | as chickenherder (cows, goats) | 4.4 |
| crusher | `blockhutcrusher` | 5 | nothing | none (`work` unread) | hut only | 4.3 |
| deliveryman (courier) | `blockhutdeliveryman` | 5 | nothing | none | hut only | 4.6 |
| dyer | `blockhutdyer` | 5 | `minecraft:furnace` | `work` o | hut + 1 furnace (official 1 at every level) | 4.3 |
| enchanter | `blockhutenchanter` (BE `minecolonies:enchanter`) | 5 | nothing | `work` o | hut only | 4.3 |
| farmer | `blockhutfarmer` | 5 | nothing (scarecrows `minecolonies:blockhutfield` register themselves) | `work` o | hut; fields are separate scarecrows and need a seed set by the player; fields per farmer = level | 4.4 |
| fisherman | `blockhutfisherman` | 5 | nothing | none (`fishing`, `fishingw` unread) | hut with a 5x5 pond of source water, 2 deep, reachable within 150 blocks | 4.4 |
| fletcher | `blockhutfletcher` | 5 | nothing | `work` o | hut only | 4.3 |
| florist | `blockhutflorist` | 5 | `minecolonies:composted_dirt` | none | hut + composted dirt with AIR above and a path beside. Official 4/8/12/16/20 | 4.4 |
| gatehouse | `blockhutgatehouse` | 3 | beds (never read) | `knight` x2 R, `archer` x2 R, `gate` o, `patrol_point` o | hut + 2 `knight` + 2 `archer` tags (+ `gate` on the roadway). 2 guards at every level | 4.1 |
| glassblower | `blockhutglassblower` | 5 | `minecraft:furnace` | `work` o | hut + 1 furnace. Official 1/2/3/4/5 | 4.3 |
| graveyard | `blockhutgraveyard` | 5 | positions of `minecolonies:blockminecoloniesnamedgrave[facing]` (slots; the block itself is not placed) | none | hut + grave slots on open ground (none free = no burial). Official 9/18/31/38/50 | 4.2 |
| guardtower | `blockhutguardtower` | 5 | beds (never read) | none | hut reachable on foot (guard post = hut block). Same at L5 | 4.1 |
| hospital | `blockhuthospital` | 5 | beds (own list; needs AIR above the head) | none | hut + 1 bed. Official 1/2/3/4/5 | 4.2 |
| kitchen | `blockhutkitchen` | 5 | `minecraft:furnace` | `work` o | hut + 1 furnace. Official 1/2/3/4/5 | 4.2 |
| library | `blockhutlibrary` | 5 | blocks in `c:bookshelves` (= `minecraft:bookshelf`) | none | hut (students fall back to the hut); bookshelves give study spots. Official 12/17/37/87/106 | 4.2 |
| lumberjack | `blockhutlumberjack` | 5 | nothing | `work` o | hut only, near trees; trees inside any building box are never cut | 4.4 |
| mechanic | `blockhutmechanic` | 5 | nothing | `work` o | hut only | 4.3 |
| mediumquarry | `mediumquarry` | 1 | nothing | `shaft=<name>` o at (0,0,0) | hut + `mediumquarryshaft1.blueprint` in the same folder; worked by a quarrier from a miner hut | 4.5 |
| miner | `blockhutminer` | 5 | nothing | `cobble` x1 R, `ladder` x1 R | hut + ladder on a cobblestone back block, both tagged, same offsets at every level + 8 mineshaft blueprints in the pack | 4.5 |
| mysticalsite | `blockhutmysticalsite` | 5 | nothing | none | hut only | 4.2 |
| netherworker | `blockhutnetherworker` | 5 | nothing | `portal` x1 R (`vault` unread), `work` o | hut + complete EMPTY obsidian frame; `portal` tag on the bottom frame block under an interior cell | 4.5 |
| plantation | `blockhutplantation` | 5 | nothing | `sugar`, `cactus`, `bamboo` (at least one position of one of them R), `work` o | hut + tagged SOIL blocks with air above and an air neighbour. Official per plant 4-6 at L1, 20 at L5 (20 = cap) | 4.4 |
| postbox | `blockpostbox` | 1 (fixed) | nothing | none | the block alone | 4.2 |
| rabbithutch | `blockhutrabbithutch` | 5 | nothing | none | as chickenherder (rabbits) | 4.4 |
| residence | `blockhutcitizen` (files `residence<N>`) | 5 | beds | none | hut + 1 bed (vanilla head + foot pair, non-solid above the head). Beds = level: 1/2/3/4/5 | 4.2, 3b |
| sawmill | `blockhutsawmill` | 5 | nothing | `work` o | hut only | 4.3 |
| school | `blockhutschool` | 5 | wool carpets (`WoolCarpetBlock`) | `sit` o (replaces the carpets) | hut + 2 carpets or `sit` tags per level (pupils 2 x level), each with a free neighbour cell | 4.2 |
| shepherd | `blockhutshepherd` | 5 | nothing | none | as chickenherder (sheep) | 4.4 |
| sifter | `blockhutsifter` | 5 | nothing | none (`work` unread) | hut only | 4.3 |
| simplequarry | `simplequarry` | 1 | nothing | `shaft=<name>` o at (0,0,0) | hut + `simplequarryshaft1.blueprint` in the same folder | 4.5 |
| smeltery | `blockhutsmeltery` | 5 | `minecraft:furnace` | none | hut + 1 furnace (none = worker blocked). Official 1/2/3/4/5 | 4.3 |
| stable | `blockhutstable` | 5 | nothing | `stall` R (1 or more), `patrol_point` o, `groundlevel` o | hut reachable to within 2 + 1 or more `stall` cells inside the box; no official blueprint exists | 4.1 |
| stash | `blockstash` (BE `minecolonies:stash`) | 0 | nothing | none | the block alone | 4.2 |
| stonemason | `blockhutstonemason` | 5 | nothing | `work` o | hut only | 4.3 |
| stonesmeltery | `blockhutstonesmeltery` | 5 | `minecraft:furnace` | `work` o | hut + 1 furnace. Official 1/2/3/4/5 | 4.3 |
| swineherder | `blockhutswineherder` | 5 | nothing | none | as chickenherder (pigs) | 4.4 |
| tavern | `blockhuttavern` | 3 | beds | `sit`, `sit_in`, `sit_out` o (visitor seats; `work` collected, never used) | hut + 4 beds (4 residents at every level) + 3 seats per level (visitors 3/6/9). Official beds 4/4/4, seats 8/16/16 | 4.2 |
| townhall | `blockhuttownhall` | 5 | nothing | none | hut only | 4.2 |
| university | `blockhutuniversity` | 5 | blocks in `c:bookshelves` | none | hut; bookshelves give study spots. Official 4.5/10.5/31.5/55/63 | 4.2 |
| warehouse | `blockhutwarehouse` (BE `minecolonies:warehouse`) | 5 | racks, flagged as warehouse racks | none | hut + racks, each within 4 blocks of a walkable cell. Official 24/32/79.5/88/92 | 4.6 |

Optional on every hut: `groundlevel` (build tool height, G5), `building_sign` (auto-labelled sign, G5), `sit` / `sit_in` / `sit_out` / `stand_in` / `stand_out` (idle crafters and leisure, G6, G9), flags at (0,0,0): `invisible`, `deactivated`, `job=<id>` (G5).

---

## 2. Generic mechanics (apply to every building)

Path prefixes used in this file:

- `MC/` = `/tmp/claude-0/s/443615287592/scratchpad/mc/src/minecolonies/minecolonies/` (MineColonies 1.1.1368, decompiled)
- `ST/` = `/tmp/claude-0/s/443615287592/scratchpad/mc/src/structurize/com/ldtteam/structurize/` (Structurize 1.0.832, decompiled)

Line numbers are those of the decompiled files (`cat -n`).

### G1. How a building learns about blocks in its structure

Every blueprint position is offered to the building, whether the builder placed the block or the world already matched the blueprint, and also on a creative paste.

- Builder placed a block: `ST/placement/StructurePlacer.java:225-230`
  ```java
  IPlacementHandler.ActionProcessingResult result = placementHandler.handle(world, worldPos, localState, tileEntityData, this.handler);
  if (result == IPlacementHandler.ActionProcessingResult.DENY) { ... FAIL ... } else {
     this.handler.triggerSuccess(localPos, requiredItems, true);
  ```
- World already matches the blueprint: `ST/placement/AbstractBlueprintIterator.java:54-60`
  ```java
  if (this.isRemoving() || !IPlacementHandler.doesWorldStateMatchBlueprintState(info.getBlockInfo(), worldPos, structureHandler) || info.getEntities().length != 0) {
     return AbstractBlueprintIterator.Result.NEW_BLOCK;
  }
  structureHandler.triggerSuccess(progressPos, Collections.emptyList(), false);
  ```
- `triggerSuccess` hands the BLUEPRINT state (already rotated with the blueprint) to the building: `MC/core/entity/ai/workers/util/BuildingStructureHandler.java:111-116`
  ```java
  BlockPos worldPos = this.getProgressPosInWorld(pos);
  BlockState state = this.getBluePrint().getBlockState(pos);
  if (this.building != null) {
     this.building.registerBlockPosition(state, worldPos, this.getWorld());
  }
  ```
  and registers waypoints with the colony, same file `:135-136`: `if (state.getBlock() == ModBlocks.blockWayPoint) { ...getColonyOrRegister().addWayPoint(worldPos, state); }`
- Creative paste (build tool, "paste"): `MC/api/util/CreativeBuildingStructureHandler.java:75-77`
  ```java
  if (this.building != null) {
     this.building.registerBlockPosition(blueprint.getBlockState(pos), worldPos, this.getWorld());
  }
  ```
- Base dispatch: `MC/core/colony/buildings/AbstractBuilding.java:1038-1040`
  ```java
  super.registerBlockPosition(blockState, pos, world);
  this.getModulesByType(IModuleWithExternalBlocks.class).forEach(module -> module.onBlockPlacedInBuilding(blockState, pos, world));
  ```
- Containers and child huts: `MC/core/colony/buildings/AbstractBuildingContainer.java:112-127`
  ```java
  if (block instanceof AbstractBlockHut) {
     if (world.getBlockEntity(pos) instanceof TileEntityColonyBuilding buildingEntity) {
        buildingEntity.setStructurePack(StructurePacks.getStructurePack(this.getStructurePack()));
        IBuilding building = this.colony.getServerBuildingManager().getBuilding(pos);
        if (building != null) { building.setStructurePack(this.getStructurePack()); building.setParent(this.getID()); }
     }
  } else if (block instanceof BlockMinecoloniesRack) {
     this.addContainerPosition(pos);
     if (world.getBlockEntity(pos) instanceof TileEntityRack rackEntity) { rackEntity.setBuildingPos(this.getID()); }
  }
  ```
  Consequence: the only storage a building gets from its blueprint is `minecolonies:blockminecoloniesrack`. A vanilla chest or barrel in a blueprint is NOT registered as building storage (no `Blocks.CHEST` branch here).

Complete list of classes that override `registerBlockPosition` / implement `IModuleWithExternalBlocks` (grep over `MC/`): `AbstractBuildingContainer` (racks, child huts), `BuildingBarracks`, `BuildingArchery`, `BuildingWareHouse`, `BuildingFlorist`, `BuildingLibrary`, `BuildingSchool`, `BuildingGraveyard`, `BuildingUniversity`, `BuildingComposter`, `BuildingAlchemist`, `BuildingConcreteMixer`, `BuildingHospital`, `BuildingCombatAcademy`; modules `BedHandlingModule` and `FurnaceUserModule` (the only two `IModuleWithExternalBlocks`). Every building type not in that list registers nothing but racks.

### G2. Beds (module `BED`: residence, tavern, archery, combat academy, guard tower, barracks tower, gate house)

`MC/core/colony/buildings/modules/BedHandlingModule.java:51-59`
```java
public void onBlockPlacedInBuilding(@NotNull BlockState blockState, @NotNull BlockPos pos, @NotNull Level world) {
   BlockPos registrationPosition = pos;
   if (blockState.getBlock() instanceof BedBlock) {
      if (blockState.getValue(BedBlock.PART) == BedPart.FOOT) {
         registrationPosition = pos.relative((Direction)blockState.getValue(BedBlock.FACING));
      }
      this.bedList.add(registrationPosition);
   }
}
```
`bedList` is a `HashSet<BlockPos>` (`:26`), so head and foot collapse into one entry: the HEAD position. The foot must sit at `head - facing` (vanilla layout) or a wrong position is stored.

Who actually sleeps in those beds: only citizens whose AI reaches the sleep state. `MC/core/entity/ai/minimal/EntityAISleep.java:43` `addTransition(new TickingTransition<>(CitizenAIState.SLEEP, () -> true, this::checkSleep, 20));` is the only user of the bed list besides the hospital (callers of `trySleep`: `EntityAISleep.java:123`, `EntityAISickTask.java:119`; grep). Guards never get that state: `MC/core/entity/ai/workers/CitizenAI.java:88-96`
```java
if (this.citizen.getCitizenJobHandler().getColonyJob() instanceof AbstractJobGuard guardJob) {
   if (this.shouldEat()) { return CitizenAIState.EATING; }
   else if (...isSick() && guardJob.canAIBeInterrupted()) { ... return CitizenAIState.SICK; }
   else { return CitizenAIState.WORK; }
}
```
So in guard tower, barracks tower and gate house the beds are registered but nothing reads them (decoration by code). What matters there is that the building HAS the `BED` module: `MC/core/colony/managers/CitizenManager.java:311-313` `if (b.hasModule(BuildingModules.BED) && b.hasModule(WorkAtHomeBuildingModule.class)) { ... newMaxCitizens += b.getAllAssignedCitizen().size();` (each hired guard raises the citizen cap by one; independent of the number of bed blocks). Archery and combat academy trainees are ordinary jobs (`MC/core/colony/jobs/JobArcherTraining.java:8`, `JobCombatTraining.java:8` `extends AbstractJob<...>`), they do sleep, at their workplace, in bed number `index` (section 3b).

### G3. Furnaces (module `FURNACE`: baker, cook, kitchen, smeltery, stonesmeltery, glassblower, dyer)

`MC/core/colony/buildings/modules/FurnaceUserModule.java:68-71`
```java
if (blockState.getBlock() instanceof FurnaceBlock && !this.furnaces.contains(pos)) {
   this.furnaces.add(pos);
}
```
The import is `net.minecraft.world.level.block.FurnaceBlock` (`:19`), i.e. only `minecraft:furnace`. `minecraft:blast_furnace` and `minecraft:smoker` are other classes and are not registered. Fuel kept in the hut: `:52` `consumer.accept(this::isAllowedFuel, 64 * this.building.getBuildingLevel(), false);`

### G4. Level, corners, "inside the building"

- Default max level: `MC/core/colony/buildings/AbstractBuilding.java:846-847` `public int getMaxBuildingLevel() { return 5; }`. Exceptions: residence 5 / tavern 3 / simplequarry 1 / mediumquarry 1 via `new DefaultBuildingInstance(colony, blockPos, "<name>", <max>)` (`MC/apiimp/initializer/ModBuildingsInitializer.java`, `MC/core/colony/buildings/DefaultBuildingInstance.java:18-19`); gate house `MC/core/colony/buildings/workerbuildings/BuildingGateHouse.java:31-32` `return 3;`; post box `PostBox.java:48-49` `return 1;` (and `:53-54` `getBuildingLevel() { return 1; }`); stash `Stash.java:38-39` `return 0;`.
- The level a finished build gets is the LAST CHARACTER of the hut block entity's `schematicName`: `MC/core/colony/buildings/AbstractSchematicProvider.java:372` `level = Integer.parseInt(blueprintDataProvider.getSchematicName().substring(blueprintDataProvider.getSchematicName().length() - 1));` and `:364-365` `if (blueprintDataProvider.getSchematicName().isEmpty()) { return; }` (an empty schematicName never levels the building).
- Upgrade path = current blueprint path with the last character replaced: `MC/core/colony/workorders/WorkOrderBuilding.java:43-44`
  ```java
  String schemPath = building.getBlueprintPath().replace(".blueprint", "");
  schemPath = schemPath.substring(0, schemPath.length() - 1) + targetSchematicLevel + ".blueprint";
  ```
  So the files must be named `<something>1.blueprint` ... `<something>5.blueprint` in one folder.
- Corners come from the hut block entity (`corner1`/`corner2` relative to the hut block, `ST/blockentities/interfaces/IBlueprintDataProviderBE.java:42-44`). The scan tool writes them as the full blueprint box: `ST/blueprints/v1/BlueprintUtil.java:153-154` `BlockPos corner1 = BlockPos.ZERO.subtract(schem.getPrimaryBlockOffset()); BlockPos corner2 = new BlockPos(sizeX - 1, sizeY - 1, sizeZ - 1).subtract(schem.getPrimaryBlockOffset());` and the name `:148` `blueprintData.putString("schematicName", fileName);` (file base name).
- Creative paste / build tool placement sets the level the same way: `MC/api/util/CreativeBuildingStructureHandler.java:57-69` `if (teData != null && teData.contains("blueprintDataProvider")) { ... blueprintDataProviderBE.readSchematicDataFromNBT(teData);` -> `MC/api/tileentities/AbstractTileEntityColonyBuilding.java:152-156` `building.onUpgradeSchematicTo(old, this.getSchematicName(), this)`. The earlier guess in `MC/api/blocks/AbstractBlockHut.java:207-216` (`String num = adjusted.substring(path.replace(".blueprint", "").length() - 2, adjusted.length() - 1); ... catch (NumberFormatException var14) { building.setBuildingLevel(1); }`) reads the character BEFORE the last one of the path, which for `residence3` is a letter, so it yields level 1 until the hut block entity data is applied.
- `isInBuilding` = corners grown by 1 in every axis: `MC/core/colony/buildings/AbstractSchematicProvider.java:353-358` `positionVec.getX() >= cornerA.getX() - 1 && positionVec.getX() <= cornerB.getX() + 1 && ... getY() ... && ... getZ() ...`.

### G5. Tags: storage and coordinates

- Stored on the hut (anchor) block entity under `blueprintDataProvider`: `schematicName`, `corner1`, `corner2`, `posTagMap` = list of `{tagPos, tagNameList:[{tagName}]}` (`ST/blockentities/interfaces/IBlueprintDataProviderBE.java:21-30`, reader `:92-114`).
- `tagPos` is RELATIVE TO THE HUT BLOCK: `:146` `tagPosMap.put(entry.getKey().offset(this.getTilePos()), entry.getValue());` and `:161`. Structurize rotates tag positions and corners with the blueprint (`ST/blueprints/v1/Blueprint.java:402-408` `newTagPosMap.put(transformBy.applyToPos(entry.getKey()), entry.getValue()); ... writeToNBT(dataCompound, "corner1", transformBy.applyToPos(...))`).
- Building-side lookup: `MC/core/colony/buildings/AbstractBuildingContainer.java:137-140` `this.getTileEntity().getCachedWorldTagNamePosMap().getOrDefault(tagName, Collections.emptyList())`; `getFirstLocationFromTag` `:131-133` returns `locations.get(0)`. The per-name lists are built from `HashSet`s (`IBlueprintDataProviderBE.java:152-161`, `MC/api/tileentities/AbstractTileEntityColonyBuilding.java:109-119`), so the ORDER of several positions with the same tag is arbitrary; "first" is only well defined when the tag is used once.
- Tags at relative position (0,0,0) (the hut block itself) carry flags: `deactivated` (`MC/api/blocks/AbstractColonyBlock.java:121-123`), `invisible` (`MC/api/blocks/AbstractBlockHut.java:97-98`: hides the blueprint from the build tool), `job=<job id>` (`MC/core/util/BuildingUtils.java:46-53`: `.filter(t -> t.startsWith("job=")).map(t -> t.substring(4))` then `jobTags.contains(job.getKey().getPath()) || jobTags.contains(job.getKey().toString())`: restricts which jobs may be hired), `shaft=<name>` (quarry, see simplequarry).
- `groundlevel`: read only from the blueprint file by the build tool for vertical placement: `ST/blueprints/v1/BlueprintTagUtils.java:49-50` `return groundLevelPos != null ? blueprint.getPrimaryBlockOffset().getY() + groundLevelPos.getY() + 1 : defaultGroundLevels;`. Meaning: the tagged block is the TOP ground block (the highest layer that is "in the ground"); number of ground layers = anchorY + tagY + 1. Missing tag = build tool default. Official: 713 tags, on 2-8 of every 5-14 files per type (packs differ).
- `building_sign`: client side, every 20 ticks, any `SignBlockEntity` at a tagged position gets the building name (up to 3 lines) and level: `MC/core/tileentities/TileEntityColonyBuilding.java:307-322` (`for (BlockPos buildingSignPos : this.getWorldTagNamePosMap().getOrDefault("building_sign", Collections.emptySet()))` ... `signText.setMessage(i, Component.literal(buildingView.getBuildingLevel() + ""))`). The tag goes ON the sign block. Optional.

### G6. Walking to a tagged / registered position

- `walkToWorkPos(pos)` and `walkToTaggedWorkPos()` both end in `EntityNavigationUtils.walkToPosInBuilding(worker, pos, building, WOKR_IN_BUILDING_DIST)` (`MC/core/entity/ai/workers/AbstractEntityAIBasic.java:439-441, 446-447`), with `WOKR_IN_BUILDING_DIST = 7`, `BUILDING_REACH_DIST = 4` (`MC/core/entity/pathfinding/navigation/EntityNavigationUtils.java:15-16`).
- The path job never ends in the tagged column and wants a walkable block under the end node: `MC/core/entity/pathfinding/pathjobs/PathJobMoveCloseToXNearY.java:34-40`
  ```java
  return this.desiredPosition.getX() == n.x && this.desiredPosition.getZ() == n.z
     ? false
     : BlockPosUtil.distManhattan(this.desiredPosition, n.x, n.y, n.z) <= this.distToDesired
        && SurfaceType.getSurfaceType(... n.y - 1 ...) == SurfaceType.WALKABLE;
  ```
  `distToDesired` is hard coded to 1 by the caller (`EntityNavigationUtils.java:42` `nav.walkCloseToXNearY(desiredPosition, nearbyPosition, 1, speedFactor, safeDestination);`).
- "Arrived" = navigation finished AND straight-line distance to the position <= 7 (4 for the hut): `EntityNavigationUtils.java:31-36` `if (nav.isDone() || !isOnRightTask) { if (isOnRightTask) { if (BlockPosUtil.dist(entity.blockPosition(), desiredPosition) <= (double)distToDesired) { nav.stop(); return true; }`. If the worker can never get within that distance it re-paths forever (`:42`).
- Practical rule for a generator: a tagged or registered work position needs a standable cell horizontally adjacent to it at the same Y (ideal), or at least some reachable standable cell within 7 blocks (4 for the hut block). The tagged cell itself may be solid (glowstone in the floor) or air.
- `work` tag: `AbstractEntityAIBasic.java:431-433` `List<BlockPos> workTags = this.building.getLocationsFromTag("work"); if (workTags.isEmpty()) { return this.walkToBuilding(); }`: optional everywhere; missing = the worker crafts standing near the hut block. Only caller: `MC/core/entity/ai/workers/crafting/AbstractEntityAICrafting.java:334` `} else if (!this.walkToTaggedWorkPos()) {`. The step sits in the shared `craft()` state (registered at `AbstractEntityAICrafting.java:91` `new AITarget<>(AIWorkerState.CRAFT, this::craft, 10)`), so it is reached by the 17 AIs that run that state: nether worker, planter, farmer, lumberjack, enchanter, alchemist (only for recipes that are not brewed: `MC/core/entity/ai/workers/crafting/EntityAIWorkAlchemist.java:776-777` `if (this.currentRecipeStorage != null && this.currentRecipeStorage.getIntermediate() != Blocks.BREWING_STAND) { return super.craft(); }`), stonemason, blacksmith, sawmill, fletcher, mechanic, concrete mixer, and through `AbstractEntityAIRequestSmelter`: glassblower, baker, stone smeltery, chef (kitchen), dyer. Two subclasses never reach it: the crusher replaces `craft()` without calling super and walks to the hut (`MC/core/entity/ai/workers/crafting/EntityAIWorkCrusher.java:133-140` `} else if (!this.walkToBuilding()) {`), and the sifter's `decide()` always returns its own state (`MC/core/entity/ai/workers/crafting/EntityAIWorkSifter.java:51-54` `protected IAIState decide() { return AIWorkerState.SIFT; }`, `:64` `} else if (!this.walkToBuilding()) {`).
- Idle crafters use `sit`, `sit_in`, `sit_out`, `stand_in`, `stand_out` of their own hut if present (`AbstractEntityAICrafting.java:110-150`): all optional.

### G7. Sitting

`MC/core/entity/other/SittingEntity.java:130-145`
```java
BlockState state = entity.level().getBlockState(pos);
double minY = 1.0;
List<AABB> shapes = state.getCollisionShape(entity.level(), pos).toAabbs();
for (AABB box : shapes) { if (box.maxY < minY) { minY = box.maxY; } }
if (shapes.isEmpty()) { minY = 0.0; }
...
sittingEntity.setPos((double)pos.getX() + 0.5, (double)pos.getY() + minY - (double)(entity.getBbHeight() / 2.0F) - 0.25, (double)pos.getZ() + 0.5);
```
The `sit*` tag goes ON THE SEAT BLOCK (stair, slab, or the air cell just above a floor). Seat height = lowest top face of the block's collision boxes (stair 0.5, bottom slab 0.5, full block 1.0, air/carpet-less cell 0.0). On a `StairBlock` the citizen is turned to look out of the low side (`:150-153` `BlockPos lookAt = pos.relative(((Direction)state.getValue(StairBlock.FACING)).getOpposite()).above();`). One sitter per position (`:125`). Official blueprints: 2504 `sit` tags, almost all on bottom-half stairs with air above.

### G8. Workers who live where they work

`MC/core/colony/buildings/modules/WorkAtHomeBuildingModule.java:68-71` `oldHome.getFirstModuleOccurance(LivingBuildingModule.class).removeCitizen(citizen); ... citizen.setHomeBuilding(this.building);` and `GuardBuildingModule extends WorkAtHomeBuildingModule` (`MC/core/colony/buildings/modules/GuardBuildingModule.java:26-27`). So archery, combat academy, guard tower, barracks tower and gate house are the HOME of their workers. Trainees (archery, combat academy) sleep there and need one bed each, or they stand at the hut block all night (section 3b). Guards never sleep (G2), so their beds are not used by code. The stable's cavalry module is also a `GuardBuildingModule` (`MC/core/colony/buildings/modules/StableCavalryBuildingModule.java:7`) and the stable has no `BED` module (`MC/apiimp/initializer/ModBuildingsInitializer.java:241-247`): cavalry are guards, so they never reach `EntityAISleep.java:90` `hut.getModule(BuildingModules.BED).getRegisteredBlocks()` (which would be a null dereference there, `MC/core/colony/buildings/AbstractBuilding.java:154-155` returns `modulesMap.get(...)`), and a stable does not raise the citizen cap (no `BED`, no `LivingBuildingModule`, `CitizenManager.java:311-322`).

### G9. Leisure: who uses `sit`, `sit_in`, `sit_out`, `stand_in`, `stand_out` outside of work

- Leisure sites: `MC/core/colony/managers/RegisteredStructureManager.java:323-352`: town hall (`getBuildingLevel() >= 3`), `BuildingMysticalSite` (level >= 1, not raining), `BuildingLibrary`, `BuildingUniversity`, any building with `BuildingModules.TAVERN_VISITOR` (tavern), otherwise `this.leisureSites` (decoration controllers tagged `leisure`, see section 3). If there is none the citizen uses its own home: `MC/core/entity/ai/minimal/EntityAICitizenWander.java:180-182` `if (this.leisureSite == null) { if (...getHomeBuilding() != null) { this.leisureSite = ...getHomeBuilding().getPosition();`.
- At the site the citizen reads the site block entity's tags: `EntityAICitizenWander.java:117-122` `map.getOrDefault("sit", ...)`, `"sit_in"`, `"sit_out"`, `"stand_in"`, `"stand_out"`; sits with `SittingEntity.sitDown(this.walkTo, this.citizen, 600)` (`:160`); inside positions are preferred when it rains (`:124`). No tags = it wanders inside the corners (`:102-104` `walkToRandomPosWithin(this.citizen, 10, 0.6, ...getInWorldCorners(), ...)`).
- In a library or university 5% of the visits become `READ_A_BOOK` and walk to `getRandomBookShelf()` (`:107-114`, `:66-70`).
- All of these tags are optional. They are what makes a town look lived in; official counts: `sit` 2504, `sit_in` 48, `stand_in` 40, `stand_out` 13, `sit_out` 12 over 2213 blueprints.

### G10. Default blueprint path of a hut that is placed by hand

`MC/core/tileentities/TileEntityColonyBuilding.java:260-261` `if ((path == null || path.isEmpty() || path.contains("null")) && ...AbstractBlockHut<?> abstractBlockHut) { path = BlueprintMapping.getPathMapping("", abstractBlockHut.getBlueprintName()) + "1.blueprint"; }` with `getBlueprintName()` = building registry path (`MC/api/blocks/AbstractBlockHut.java:252-253`). The table is `MC/api/compatibility/newstruct/BlueprintMapping.java:69-80, 112-113`:

| folder | huts |
|---|---|
| `agriculture/horticulture` | composter, farmer, florist, plantation |
| `agriculture/husbandry` | beekeeper, chickenherder, cowboy, fisherman, rabbithutch, shepherd, swineherder |
| `craftsmanship/carpentry` | fletcher, sawmill |
| `craftsmanship/luxury` | alchemist, baker, concretemixer, dyer, glassblower |
| `craftsmanship/masonry` | crusher, sifter, stonemason, stonesmeltery |
| `craftsmanship/metallurgy` | blacksmith, mechanic, smeltery |
| `craftsmanship/storage` | deliveryman, warehouse |
| `education` | library, school, university |
| `fundamentals` | builder, residence, cook, hospital, lumberjack, miner, tavern, townhall (`:home`/`:citizen` -> `fundamentals/residence`) |
| `military` | archery, barracks, barrackstower, combatacademy, guardtower |
| `mystic` | enchanter, netherworker, mysticalsite, graveyard |
| `infrastructure/mineshafts` | simplequarry, mediumquarry |

Not in the table: kitchen, gatehouse, stable, postbox, stash (a hand-placed hut of those types gets `getPathMapping` = null). A pack that mirrors this layout and file naming (`<type><level>.blueprint`) works for hand-placed huts as well as for the build tool.

### G11. What the blueprint's hut block entity must carry (all types)

When a work order completes, the in-world hut block entity is overwritten with the `blueprintDataProvider` compound stored in the BLUEPRINT at the anchor position (and the same for every other block entity in the blueprint that has that compound: child huts, decoration controllers, plantation fields): `MC/core/colony/workorders/AbstractWorkOrder.java:547-566`
```java
CompoundTag compoundNBT = tileEntityData[y][z][x];
if (compoundNBT != null && compoundNBT.contains("blueprintDataProvider")) {
   ...
   CompoundTag tagData = compoundNBT.getCompound("blueprintDataProvider");
   tagData.putString("pack", blueprint.getPackName());
   if (blueprint.getPrimaryBlockOffset().equals(offset)) {
      tagData.putString("path", StructurePacks.getStructurePack(blueprint.getPackName()).getSubPath(Utils.resolvePath(blueprint.getFilePath(), tagData.getString("schematicName"))) + ".blueprint");
   }
   ... blueprintDataProviderBE.readSchematicDataFromNBT(compoundNBT);
```
`readSchematicDataFromNBT` sets `schematicName`, `corner1`, `corner2` and the tag map (`ST/blockentities/interfaces/IBlueprintDataProviderBE.java:84-88`) and then triggers the level-up (`MC/api/tileentities/AbstractTileEntityColonyBuilding.java:152-156` -> `building.onUpgradeSchematicTo(old, this.getSchematicName(), this)` -> `MC/core/colony/buildings/AbstractSchematicProvider.java:362-390`).

So a generated hut blueprint needs, in the anchor block entity (`id: minecolonies:colonybuilding`, or `minecolonies:warehouse` / `minecolonies:enchanter` / `minecolonies:stash` for those three huts):

- `blueprintDataProvider.schematicName` = file base name ending in the level digit, e.g. `residence1` (the `path` of the next level is derived from it, see the quote above; the level is its last character, G4);
- `blueprintDataProvider.corner1` / `corner2` relative to the anchor (official: the whole blueprint box);
- `blueprintDataProvider.posTagMap` with all tags, positions relative to the anchor.

And at file level the anchor itself: `optional_data.structurize.primary_offset` (`ST/blueprints/v1/BlueprintUtil.java:479-484` `BlockPos offsetPos = BlockPosUtil.readFromNBT(structurizeTag, "primary_offset"); schem.setCachePrimaryOffset(offsetPos);`). Without it the anchor is guessed: `ST/blueprints/v1/Blueprint.java:319-326` filters blocks that are `IAnchorBlock` or whose block entity data `contains("blueprintDataProvider")` and `return list.size() != 1 ? new BlockPos(this.getSizeX() / 2, 0, this.getSizeZ() / 2) : list.get(0).getPos();`. A blueprint with a second hut, a decoration controller or a plantation field inside it (barracks, warehouse with courier huts) therefore falls back to the bottom centre unless `primary_offset` is written. Always write it.

Top-level keys of the hut block entity are all optional on load: `MC/core/tileentities/TileEntityColonyBuilding.java:220-272` guards or defaults `colony`, `rotMir`, `style`, `pack`, `path`, `type` (`if (compound.contains("colony"))`, ..., `packName = compound.getString("pack"); path = compound.getString("path");`, empty path -> the G10 default), `posTagMap` is optional too (`ST/blockentities/interfaces/IBlueprintDataProviderBE.java:94-95`). One trap: with NO top-level `pack`, the first non-`deactivated` tag at (0,0,0) is taken as a legacy style name and becomes the pack name (`TileEntityColonyBuilding.java:245-250` `packName = BlueprintMapping.getStyleMapping(tags.get(0));`, and `MC/api/compatibility/newstruct/BlueprintMapping.java:13-14` `return styleMapping.getOrDefault(key, key);`), e.g. a `work` or `invisible` tag on the hut. The builder overwrites it right after (`MC/core/placementhandlers/HutPlacementHandler.java:81` `setPackName(placementContext.getBluePrint().getPackName())`), but writing the real pack name into a top-level `pack` string, as the official files do, avoids the detour.

If `schematicName` is empty the builder still sets the level (`MC/core/entity/ai/workers/AbstractEntityAIStructureWithWorkOrder.java:379-381` `if (te instanceof AbstractTileEntityColonyBuilding && ((IBlueprintDataProviderBE)te).getSchematicName().isEmpty()) { building.onUpgradeComplete(wo.getBlueprint(), wo.getTargetLevel()); building.setBuildingLevel(wo.getTargetLevel()); }`), but then the hut has no corners and no tags from the blueprint. The pack loader does not fill any of this in: `ST/storage/StructurePacks.java:208-214` only does `BlueprintUtil.readBlueprintFromNBT(nbt, provider)`, `blueprint.setFileName(path.getFileName().toString().replace(".blueprint", ""))` and `blueprint.setFilePath(path.getParent()).setPackName(pack)`. (`schematicName` and the corners are written by the in-game SCAN, `ST/blueprints/v1/BlueprintUtil.java:143-154`, so a generated file has to write them itself.)

Official example (jar `blueprints/minecolonies/medievaloak/fundamentals/residence1.blueprint`, anchor block entity): `{id: "minecolonies:colonybuilding", blueprintDataProvider: {corner1: {-2,-2,-5}, corner2: {11,16,9}, path: "citizen1.blueprint", schematicName: "residence1", posTagMap: [{tagPos: {-2,-2,5}, tagNameList: [{tagName: "groundlevel"}]}], pack: "Medieval Oak"}, colony: 1, inWarehouse: 0, inventory: [27 x {empty: 1}], mirror: 0, pack: "Medieval Oak", path: "citizen1.blueprint", ...}`.

---

## 3. Direct answers

### 3a. MineColonies functional blocks a blueprint places

All ids are `minecolonies:<name>`: `MC/api/blocks/AbstractColonyBlock.java:188-189` `return new ResourceLocation("minecolonies", this.getHutName());` for huts, and each block's own `getRegistryName()` for the rest.

| block | registry id | blockstate properties | block entity | evidence |
|---|---|---|---|---|
| rack | `minecolonies:blockminecoloniesrack` | `facing` (horizontal), `variant` = `blockrackemptysingle` / `blockrackfullsingle` / `blockrackempty` / `blockrackfull` / `blockrackair` | `minecolonies:rack`, NBT optional | `MC/core/blocks/BlockMinecoloniesRack.java:67` `new ResourceLocation("minecolonies", "blockminecoloniesrack")`, `:174` `builder.add(new Property[]{FACING, VARIANT})`; `MC/api/blocks/types/RackType.java:7-11` |
| compost barrel | `minecolonies:barrel_block` | `facing`, `variant` = `0perc`, `20perc`, `40perc`, `60perc`, `80perc`, `100perc`, `working`, `done` | `minecolonies:barrel` | `MC/core/blocks/BlockBarrel.java:60`, `:64`; `MC/api/blocks/types/BarrelType.java:7-14` |
| scarecrow (farm field) | `minecolonies:blockhutfield` | `half` (lower/upper), `facing`, `lantern` | `minecolonies:scarecrow` | `MC/core/blocks/BlockScarecrow.java:68`, `:190` `builder.add(new Property[]{HALF, FACING, LANTERN})` |
| plantation field | `minecolonies:blockhutplantationfield` | `facing`, `mirror` | `minecolonies:plantationfield` (carries its own `blueprintDataProvider` tags) | `MC/core/blocks/BlockPlantationField.java:76`, `:180` |
| waypoint | `minecolonies:blockwaypoint` | none (class defines no properties, no collision) | none | `MC/core/blocks/schematic/BlockWaypoint.java:20`; registered with the colony by the builder (G1) |
| decoration controller | `minecolonies:decorationcontroller` | `facing`, `mirror`, `waterlogged` | `minecolonies:decorationcontroller` (`blueprintDataProvider`) | `MC/core/blocks/BlockDecorationController.java:89`, `:163` |
| construction tape | `minecolonies:blockconstructiontape` | `north`, `east`, `south`, `west`, `facing`, `corner`, `waterlogged` | none | `MC/core/blocks/decorative/BlockConstructionTape.java:71`, `:181`. Placed by the mod around a work order (`MC/core/colony/workorders/WorkOrderBuilding.java:191` `ConstructionTapeHelper.placeConstructionTape(building.getCorners(), colony);`); a blueprint should not contain it (present in a few official files only as leftovers) |
| named grave | `minecolonies:blockminecoloniesnamedgrave` | `facing` | `minecolonies:namedgrave` | `MC/core/blocks/BlockMinecoloniesNamedGrave.java:44`, `:57` |
| grave | `minecolonies:blockminecoloniesgrave` | (not read) | `minecolonies:grave` | `MC/core/blocks/BlockMinecoloniesGrave.java:52` |
| composted dirt | `minecolonies:composted_dirt` | (not read) | `minecolonies:composteddirt` | `MC/core/blocks/BlockCompostedDirt.java:34` |
| colony sign / banners / gates | `minecolonies:colonysign`, `colony_banner`, `colony_wall_banner`, `gate_iron`, `gate_wood` | (not read) | sign and banner have block entities | `MC/core/blocks/BlockColonySign.java:51`, `MC/core/blocks/decorative/BlockColonyFlagBanner.java:84`, `BlockColonyFlagWallBanner.java:116` |

Block entity ids: `MC/apiimp/initializer/TileEntityInitializer.java:29-64` (scarecrow, plantationfield, barrel, colonybuilding, decorationcontroller, rack, grave, namedgrave, warehouse, composteddirt, enchanter, stash, colony_flag, colonysign).

**Rack details**

- Default state `facing=north, variant=blockrackemptysingle`: `BlockMinecoloniesRack.java:62` `.setValue(FACING, Direction.NORTH)).setValue(VARIANT, RackType.EMPTY)`.
- The block entity needs NO NBT. It is created with 27 slots (`MC/api/tileentities/AbstractTileEntityRack.java:29` `this.inventory = this.createInventory(27);`) and every key is optional on load (`MC/core/tileentities/TileEntityRack.java:315-340`: `if (compound.contains("tagSIze"))`, `compound.getList("inventory", 10)`, `compound.getBoolean("inWarehouse")`, `if (compound.contains("pos"))`).
- The builder places the state as is: `MC/core/placementhandlers/RackPlacementHandler.java:37-39` `world.setBlock(pos, blockState, 3); if (tileEntityData != null) { PlacementHandlers.handleTileEntityPlacement(...); }`.
- Two single racks side by side at the same Y merge into a double rack on the first neighbour update (`BlockMinecoloniesRack.java:118-130`: the updated one becomes `EMPTY_DOUBLE`/`FULL_DOUBLE` facing its partner, the partner becomes `NO_RENDER`). A generator can always emit `variant=blockrackemptysingle`; this is what the official files do (spot check medievaloak `craftsmanship/storage/warehouse1`: `minecolonies:blockminecoloniesrack[facing=west|east, variant=blockrackemptysingle]`, block entity `{id: minecolonies:rack, inventory: 27 x {empty:1}, inWarehouse:0, main:0, pos:{0,0,0}, tagSIze:0, version:0}`). Pickle totals: 6429 rack blocks, 6427 rack block entities.
- Size upgrade (warehouse only): `TileEntityRack.java:196-198` `this.size++; ... new AbstractTileEntityRack.RackInventory(27 + this.size * 9);`.
- `AbstractBlockMinecoloniesRack.shouldBlockBeReplacedWithRack` (`MC/api/blocks/AbstractBlockMinecoloniesRack.java:20-21`, `block == Blocks.CHEST || block instanceof AbstractBlockMinecoloniesRack`) has no caller in this version (grep): chests in a blueprint stay chests and are not building storage.

**Hut blocks ("blockhut" list)**: 54 registered buildings (`MC/apiimp/initializer/ModBuildingsInitializer.java`; `MC/api/blocks/ModBlocks.java:103-159` `getHuts()`); ids in the compact table. Hut blockstate = `facing` only (`MC/api/blocks/AbstractColonyBlock.java:57` `FACING = HorizontalDirectionalBlock.FACING`, `:184` `builder.add(new Property[]{FACING});`). Block entity `minecolonies:colonybuilding`, except `blockhutwarehouse` -> `minecolonies:warehouse` (`MC/core/blocks/huts/BlockHutWareHouse.java:24-27`), `blockhutenchanter` -> `minecolonies:enchanter` (`BlockHutEnchanter.java:27-30`), `blockstash` -> `minecolonies:stash` (`BlockStash.java:45-48`). `largequarry` has a block class but no registered building.

**Structurize helper blocks seen in official files**: `structurize:blocksubstitution`, `blocksolidsubstitution`, `blockfluidsubstitution`, `blocktagsubstitution` (placement handlers `ST/placement/handlers/placement/PlacementHandlers.java:213-218`).

**Blocks the builder does not really place** (so they act as markers in a blueprint):

- Named grave under builder ("fancy") placement: `MC/core/placementhandlers/NamedGravePlacementHandler.java:34-39` `if (!placementContext.fancyPlacement()) { world.setBlockAndUpdate(pos, blockState); return ActionProcessingResult.SUCCESS; } else { return ActionProcessingResult.SUCCESS; }`. The position is still registered with the graveyard (G1).
- Scarecrow upper half: `MC/core/placementhandlers/FieldPlacementHandler.java:38-40` places only `HALF == LOWER` (`PlacementHandlers.simplePlacement`), the block's `setPlacedBy` adds the upper half (`MC/core/blocks/BlockScarecrow.java:168`).
- Bed head: `ST/placement/handlers/placement/PlacementHandlers.java:335-337` `return blockState.getValue(BedBlock.PART) == BedPart.FOOT ? PlacementHandlers.simplePlacement(world, pos, blockState, placementContext.getRotationMirror(), tileEntityData) : IPlacementHandler.ActionProcessingResult.PASS;`: only the foot is placed. The head is created by the vanilla block when the foot goes down: `:154` `blockState.getBlock().setPlacedBy(world, pos, blockState, null, BlockUtils.getItemStackFromBlockState(blockState));`, and vanilla `BedBlock.setPlacedBy` sets `pos.relative(state.getValue(FACING))` to the same state with `PART = HEAD` (bytecode, `javap -c` of `net.minecraft.world.level.block.BedBlock` in `/tmp/claude-0/s/443615287592/scratchpad/lab/srv/libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar`). So a blueprint head that is not at foot + facing is never built, and the real head lands at foot + facing whatever the blueprint has there. Both parts must still be in the blueprint: each is offered to `registerBlockPosition` (G1, G2), and only the foot is charged as an item (`:344-349`).
- Beehive / bee nest: `MC/core/placementhandlers/BeehivePlacementHandler.java:36-38` places `defaultBlockState()` plus `FACING` only (stored bees and honey level are dropped).
- Barracks tower child hut: no item required (`MC/core/placementhandlers/BarracksTowerHandler.java:37` `return Collections.emptyList();`).

### 3b. Residence beds

**Capacity is the building level, not the number of beds.** `MC/core/colony/buildings/modules/LivingBuildingModule.java:89-90`
```java
public int getModuleMax() { return this.building.getBuildingLevel(); }
```
and the colony's citizen cap sums that value: `MC/core/colony/managers/CitizenManager.java:315-320` `LivingBuildingModule module = b.getFirstModuleOccurance(LivingBuildingModule.class); ... newMaxCitizens += module.getModuleMax();`. Tavern: `MC/core/colony/buildings/modules/TavernLivingBuildingModule.java:11` `return this.building.getBuildingLevel() > 0 ? 4 : 0;`.

**More beds than the level allows:** all beds are registered (G2), nothing trims the list, but only residents `0 .. level-1` exist, and resident number `i` uses `bedList.get(i)`: `MC/core/entity/ai/minimal/EntityAISleep.java:90-93`
```java
List<BlockPos> bedList = hut.getModule(BuildingModules.BED).getRegisteredBlocks();
int index = hut.getFirstModuleOccurance(AbstractAssignedCitizenModule.class).getAssignedCitizen().indexOf(this.citizen.getCitizenData());
if (index >= 0 && index < bedList.size()) {
   BlockPos pos = bedList.get(index);
```
`getRegisteredBlocks()` is `new ArrayList<>(this.bedList)` over a `HashSet` (`BedHandlingModule.java:26, 63-64`), so WHICH beds are used is hash order, not blueprint order. Extra beds stay empty. They do no harm.

**Fewer usable beds than residents:** the resident sleeps at the hut block: `EntityAISleep.java:111` `this.usedBed = homePos;`. Then `trySleep` fails on a non-bed (`MC/core/entity/citizen/citizenhandlers/CitizenSleepHandler.java:53-56` `boolean isBed = state != null && state.getBlock().isBed(...); if (!isBed) { return false; }`) and `EntityAISleep.java:123-125` clears the bed position. The citizen still counts toward the building; it just has no bed to lie in.

**What a bed must be:**

- Registration: `blockState.getBlock() instanceof BedBlock` with a correct `part` and `facing` (G2). The foot registers `pos.relative(facing)`, so head = foot + facing, exactly the vanilla pair. A lone head registers itself; a lone foot registers the empty cell in front of it.
- Use, `EntityAISleep.java:98-106`:
  ```java
  if (!state.is(BlockTags.BEDS)) { hut.getModule(BuildingModules.BED).removeBed(pos); return; }
  if (((BedPart)state.getValue(BedBlock.PART)).equals(BedPart.HEAD)
     && (above.is(BlockTags.BEDS) || above.getBlock() instanceof PanelBlock || above.getBlock() instanceof TrapDoorBlock || !above.isSolid())) {
     this.usedBed = pos; return;
  }
  ```
  So the registered position must hold a `#minecraft:beds` block whose `part=head`, and the block ABOVE THE HEAD must be another bed, a Domum Ornamentum panel, a trapdoor, or non-solid. **Bunk beds are explicitly allowed** (`above.is(BlockTags.BEDS)`) for residences and every other `BED` module building. The hospital is stricter (air above, see hospital).
- "Double beds" are not a concept in the code: two beds side by side are two entries. `occupied` is only read (`EntityAISleep.java:117-118`) and reset on wake-up (`BedHandlingModule.java:74-77`); official blueprints store `occupied=false`.
- The sleeper is put at the head block (`CitizenSleepHandler.java:62` `this.citizen.setPos((double)bedLocation.getX() + xOffset, (double)bedLocation.getY() + 0.6875, (double)bedLocation.getZ() + zOffset);`), so the head needs to be walkable-to: the citizen first walks to within 12 of it (`EntityAISleep.java:114` `walkToPosInBuilding(this.citizen, this.usedBed, ...getHomeBuilding(), 12)`).
- Official example (medievaloak `fundamentals/residence1`): `minecraft:red_bed[facing=east,occupied=false,part=foot]` at (6,6,8) and `minecraft:red_bed[facing=east,occupied=false,part=head]` at (7,6,8), block entity `{id: "minecraft:bed"}` on both.

**Official bed counts, residence (14 files per level, 5 packs):** median L1..L5 = 1 / 2 / 3 / 4 / 5; min-max 1-1, 2-2, 3-3, 4-5, 5-7. So "beds = level" is the norm and a minimum for everyone to have a bed.

---

## 4. Per-type detail

Each type has the same five points: 1 = blocks registered from the structure, 2 = tags read, 3 = positional assumptions of the worker AI, 4 = official medians per level, 5 = minimum viable blueprint at level 1 and what grows by the top level. "G<n>" refers to section 2, hiring limits are quoted from `MC/core/colony/buildings/modules/BuildingModules.java` (line given per type), module lists from `MC/apiimp/initializer/ModBuildingsInitializer.java`.


### 4.1 Military

#### archery (`minecolonies:blockhutarchery`, `BuildingArchery`, max level 5)

Modules: ARCHERY_WORK_HOME (WorkAtHome, limit = level), BED, MIN_STOCK, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingArchery.java:30-37`
   ```java
   if (block == Blocks.TARGET) { this.shootingTargets.add(pos); }
   else if (block == Blocks.GLOWSTONE) { this.shootingStands.add(pos); }
   super.registerBlockPosition(block, pos, world);
   ```
   plus beds (G2) and racks (G1). `minecraft:target` = shooting targets; `minecraft:glowstone` = default shooting stands.
2. Tags: `work` (optional) replaces the glowstone stands: `BuildingArchery.java:70-75` `List<BlockPos> tagged = this.getLocationsFromTag("work"); if (!tagged.isEmpty()) { return tagged.get(random.nextInt(tagged.size())); } else { return !this.shootingStands.isEmpty() ? this.shootingStands.get(...) : null; }`. The position is walked to with `walkToWorkPos` (`MC/core/entity/ai/workers/guard/training/AbstractEntityAITraining.java:52`), so the trainee ends on a cell NEXT to the tagged/glowstone block (G6), not on it.
3. Positional: after arriving, a target is accepted only if a straight ray from the trainee's eyes to the target block centre hits the target first: `MC/core/entity/ai/workers/guard/training/EntityAIArcherTraining.java:65-78` `this.world.clip(new ClipContext(new Vec3(this.worker.getX(), this.worker.getEyeY(), this.worker.getZ()), new Vec3((double)targetPos.getX() + 0.5, (double)targetPos.getY() + 0.5, (double)targetPos.getZ() + 0.5), Block.COLLIDER, Fluid.NONE, this.worker)).getBlockPos().equals(targetPos)`. No line of sight = `DECIDE` again (trainee never shoots). No stand at all = `:92-93` `if (shootingPos == null) { return AIWorkerState.DECIDE; }` (trainee only wanders inside the corners, `AbstractEntityAITraining.java:46`). Shots per round: `EntityAIArcherTraining.java:60` `if (this.targetCounter >= archeryBuilding.getBuildingLevel() * 5) {`.
4. Official medians L1..L5 (7 files/level): beds 1/2/3/4/5, target 1/2/3/4/5, glowstone 1/2/3/4/5, racks 0 (max 14). `work` tag in 2 of 7 files. Spot check medievaloak `military/archery1`: glowstone embedded in the floor one below hut level at rel (2,-1,0) with air/carpet above, target on a fence post at rel (12,1,0), i.e. a 10 block lane at eye height.
5. Minimum L1: hut + 1 bed + 1 glowstone in the floor (or a `work` tag) + 1 `minecraft:target` with a clear line from the cell beside the stand at eye height (about 1.6 above the floor). L5: 5 beds, 5 stands, 5 targets (5 trainees).

#### barracks (`minecolonies:blockhutbarracks`, `BuildingBarracks`, max level 5)

Modules: MIN_STOCK, BARRACKS_STATS (no workers of its own).

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingBarracks.java:76-83`
   ```java
   if (block.getBlock() == ModBlocks.blockHutBarracksTower) {
      IBuilding building = this.getColony().getServerBuildingManager().getBuilding(pos);
      if (building instanceof BuildingBarracksTower) {
         building.setStructurePack(this.getStructurePack());
         ((BuildingBarracksTower)building).addBarracks(this.getPosition());
         if (!this.towers.contains(pos)) { this.towers.add(pos); }
   ```
   The barracks blueprint must CONTAIN `minecolonies:blockhutbarrackstower` blocks; each becomes a child building (the builder places the hut and calls `setPlacedBy`, which creates the building: `MC/core/placementhandlers/HutPlacementHandler.java:82-83`, `MC/api/blocks/AbstractColonyBlock.java:175-177` `colony.getServerBuildingManager().addNewBuilding(hut, worldIn);`). No item is needed for them (`HutPlacementHandler.java:100-101` `if (blockState.getBlock() != ModBlocks.blockHutBarracksTower) { itemList.add(...); }`).
2. Tags: none read.
3. Positional: the child tower's blueprint path is derived from the barracks blueprint's FOLDER plus the last path element stored in the child block entity (default `barrackstower1`): `HutPlacementHandler.java:62-65` `if (((IBlueprintDataProviderBE)be).getSchematicName().isEmpty()) { String[] elements = Utils.splitPath(((IBlueprintDataProviderBE)be).getBlueprintPath()); partialPath = StructurePacks.getStructurePack(placementContext.getBluePrint().getPackName()).getSubPath(placementContext.getBluePrint().getFilePath().resolve(elements[elements.length - 1].replace(".blueprint", "")));` then `:77` `setBlueprintPath(partialPath + ".blueprint")`. So `barrackstower1..5.blueprint` must sit in the same folder as `barracks1..5.blueprint`. The other branch (`:66-68`): a child hut whose `schematicName` is NOT empty gets `<folder>/<schematicName>.blueprint` (`Utils.resolvePath(placementContext.getBluePrint().getFilePath(), ((IBlueprintDataProviderBE)be).getSchematicName())`). All of this only runs when the child hut has block entity data in the blueprint (`:51` `if (tileEntityData != null)`) and no `invisible` tag at (0,0,0) (`:60`); the same handler serves every hut placed inside another blueprint (e.g. the courier huts in colonial `warehouse1..5`). Official child hut block entities carry an empty `blueprintDataProvider` (medievaloak `military/barracks2`: `{corner1 {0,0,0}, corner2 {0,0,0}, schematicName "", posTagMap []}`, `type: "minecolonies:barrackstower"`; fortress adds `path: "military/barrackstower1.blueprint"`). Tower claim radius detail: `BuildingBarracks.java:109-116` (radius 3, or 2 while any tower is below level 4).
4. Official medians (7 files/level): `blockhutbarrackstower` inside the barracks 1/2/3/4/4 (min = max at every level), beds 0, racks 0.
5. Minimum L1: hut + 1 `minecolonies:blockhutbarrackstower[facing=...]` with a `minecolonies:colonybuilding` block entity, placed so that the tower blueprint (anchored on that hut) fits. L5: 4 tower huts (official packs add the 2nd/3rd/4th at L2/L3/L4).

#### barrackstower (`minecolonies:blockhutbarrackstower`, `BuildingBarracksTower`, max level 5)

Modules: KNIGHT/RANGER/DRUID/HUSCARL/MARKSMAN_BARRACKS_WORK (each limit = level, combined: `MC/core/colony/buildings/modules/GuardBuildingModule.java:63-64` `return this.building.getAllAssignedCitizen().size() >= this.getModuleMax();`), GUARD_TOOL, GUARD_ENTITY_LIST, GUARD_SETTINGS, MIN_STOCK, BED, STATS.

1. Registered: beds (G2), racks.
2. Tags: none read.
3. Positional: level is capped by the barracks: `MC/core/colony/buildings/workerbuildings/BuildingBarracksTower.java:44-45` `if (building == null || buildingLevel >= this.getMaxBuildingLevel() || buildingLevel >= building.getBuildingLevel()) { MessageUtils.format("com.minecolonies.coremod.worker.needbarracks").sendTo(player); }`. Guards live here (G8). The tower blueprint is built at the child hut position inside the barracks structure, so its footprint must match the space the barracks blueprint leaves around that hut (official medievaloak tower: 7x9x7 with the hut at (3,5,3)). Guard position = hut block (see guardtower).
4. Official medians (7 files/level): beds 1/2/3/4/5, racks 0.
5. Minimum L1: hut only by code: the occupants are guards, who never sleep (G2), so the beds are registered but unread. Official files still put 1 bed per guard (1/2/3/4/5); keep that for looks. L5: same (5 guards).

#### combatacademy (`minecolonies:blockhutcombatacademy`, `BuildingCombatAcademy`, max level 5)

Modules: KNIGHT_TRAINING (WorkAtHome, limit = level), MIN_STOCK, BED, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingCombatAcademy.java:39-41`
   ```java
   if (block instanceof CarvedPumpkinBlock && world.getBlockState(pos.below()).getBlock() instanceof HayBlock) {
      this.fightingPos.add(pos.below());
   }
   ```
   A training dummy = `minecraft:carved_pumpkin` (any `CarvedPumpkinBlock`) directly on top of `minecraft:hay_block`. The check reads the WORLD block below at registration time, and the stored position is the HAY block. Plus beds and racks.
2. Tags: none read.
3. Positional: the trainee walks to the hay block with `walkToWorkPos` (`MC/core/entity/ai/workers/guard/training/EntityAICombatTraining.java:156-160`, `AbstractEntityAITraining.java:52`), so the hay needs a free standable cell next to it at its own Y (G6). No dummy = `EntityAICombatTraining.java:152-154` `if (targetPos == null) { this.worker.stopUsingItem(); return AIWorkerState.DECIDE; }` (only partner sparring, `:148`, or wandering). Hits per round `:144` `academy.getBuildingLevel() * 5`.
4. Official medians (6 files/level): beds 1/2/3/4/5, hay 1/2/3/4/5.5, carved pumpkin 1/2/3/4/5. Spot check: `minecraft:hay_block[axis=y]` standing on the floor with `minecraft:carved_pumpkin[facing=...]` on top.
5. Minimum L1: hut + 1 bed + 1 hay block on the floor with a carved pumpkin on it and one free cell beside the hay. L5: 5 beds, 5 dummies.

#### guardtower (`minecolonies:blockhutguardtower`, `BuildingGuardTower`, max level 5)

Modules: KNIGHT/RANGER/MARKSMAN/HUSCARL_TOWER_WORK (`b -> 1`, combined = 1 guard), GUARD_TOOL, GUARD_ENTITY_LIST, GUARD_SETTINGS, MIN_STOCK, BED, STATS.

1. Registered: beds, racks.
2. Tags: none read by the tower itself.
3. Positional: the guard position defaults to the hut block: `MC/core/colony/buildings/AbstractBuildingGuards.java:84` `private BlockPos guardPos = this.getID();`, `:381-382` `return this.guardPos;`, and guarding = `MC/core/entity/ai/workers/guard/AbstractEntityAIGuard.java:253` `this.walkToUnSafePos(this.buildingGuards.getGuardPos(this.worker), 5);` (get within 5 of it). Patrol targets are other buildings or player-set points (`AbstractBuildingGuards.java:293-295, 338-339`), nothing from the blueprint. Patrol distance `:344` `return 50 + this.getBuildingLevel() * 30;`. So the hut block is where the guard stands by default; it must be reachable on foot. Official towers keep the hut near the ground (anchor Y 1-7 in blueprints 15-29 high: spacewars (5,1,5) of 11x21x11, original (5,1,4) of 9x19x9, fortress (12,1,3) of 16x19x8, colonial (5,3,3) of 11x15x10, medievaloak (3,7,3) of 7x27x7), so the default post is the foot of the tower, not the top.
4. Official medians (11 files/level): beds 1 at every level (max 2), racks 0.
5. Minimum L1: hut reachable on foot. The single bed of the official towers is registered but never read (guards do not sleep, G2); the tower still counts as the guard's home through its `BED` module (`MC/core/colony/managers/CitizenManager.java:311-313`). L5: same functional content (only stats grow).

#### gatehouse (`minecolonies:blockhutgatehouse`, `BuildingGateHouse`, max level 3)

Modules: KNIGHT_GATE_WORK (`b -> 2`), RANGER_GATE_WORK (`b -> 2`), combined limit 2 guards in total (`GuardBuildingModule.isFull`, quoted above), GUARD_ENTITY_LIST, GATE_GUARD_SETTINGS, MIN_STOCK, BED, STATS, CONNECTION_MODULE. `MC/core/colony/buildings/workerbuildings/BuildingGateHouse.java:31-32` `return 3;`; level equivalents `:65-69` `case 1 -> 1; case 2 -> 3; case 3 -> 5;`.

1. Registered: beds, racks.
2. Tags, `BuildingGateHouse.java:80-106`
   ```java
   if (this.getLocationsFromTag("knight").size() >= 2 && this.getLocationsFromTag("archer").size() >= 2) {
      if (worker...getJobRegistryEntry() == ModJobs.archer.get()) { ... return this.getLocationsFromTag("archer").get(index); }
      else { ... return this.getLocationsFromTag("knight").get(index); }
      return this.getID();
   } else {
      Log.getLogger().error("GateHouse at " + ... + " missing 'knight' or 'archer' tag for guards of: " + ...);
      return this.getID();
   }
   ```
   - `knight` x2 and `archer` x2 (ALL FOUR needed, or every guard falls back to the hut block and an error is logged each call). Meaning: the guard post; the guard only has to come within 5 blocks of it (`AbstractEntityAIGuard.java:253`). Official placement: tag ON the floor block the guard stands on (knight: ground cobblestone under the gate with air above; archer: slab on the wall top with air above).
   - `gate` (1 or more, optional): spawn point for tavern visitors (`MC/core/colony/buildings/modules/TavernBuildingModule.java:144-148` `List<BlockPos> gatePositions = gateHouseBuilding.getLocationsFromTag("gate"); if (gatePositions.isEmpty()) { spawnPositions.add(gatePos); } else { spawnPositions.add(gatePositions.get(...)); }`) and landing point of the colony teleport (`MC/core/network/messages/server/colony/TeleportToColonyMessage.java:91-95`), which searches for two air blocks within 5 of it (`MC/core/util/TeleportHelper.java:98-99`). Official: on the ground block in the gateway.
   - `patrol_point` (optional, any number): targets for cavalry patrols that visit gate houses and stables (`MC/core/colony/buildings/workerbuildings/BuildingStable.java:132-135, 167`). Without it the patrol uses a corner of the building at the Y of the building's `groundlevel` tag, or of the block below the hut (`:139-140` `int groundY = groundLevel != null && !groundLevel.isEmpty() ? groundLevel.get(0).getY() : targetBuilding.getPosition().below().getY();`). No official file has `patrol_point`.
3. Positional: guards live in the gate house (G8).
4. Official medians (5 files/level): beds 2/2/2, `knight` 2/2/2, `archer` 2/2/2, `gate` 1/3/3, racks 0. All 5 files have all three tags.
5. Minimum L1: hut + 2 `knight` + 2 `archer` tags (+ 1 `gate` tag on the roadway). The 2 beds of the official files are not read (guards do not sleep, G2). L3: same counts.

#### stable (`minecolonies:blockhutstable`, `BuildingStable extends AbstractBuildingGuards`, max level 5)

Modules: CAVALRY_STABLE_WORK (limit = level), STABLEMASTER_WORK (1), STABLEMASTER_HERDING (`a instanceof Horse`, breeding item `new ItemStorage(Items.GOLDEN_APPLE, 2)`, `BuildingStable.java:172`), GUARD_ENTITY_LIST, STABLE_SETTINGS, MIN_STOCK, STATS. No BED module.

1. Registered: racks only.
2. Tags:
   - `stall` (1 or more): `BuildingStable.java:45-52` `List<BlockPos> stallPositions = this.getLocationsFromTag("stall"); if (stallPositions.isEmpty()) { Log.getLogger().warn("Colony {} has a stable with no stall positions (blueprint {}) at {}. Use the 'stall' tag to add some.", ...); }`. Handed out round-robin (`:64-69`). Meaning: the cell a horse stands in: the horse walks to within 2 of it (`MC/core/entity/ai/cavalry/ReturnToStableGoal.java:170` `walkToPos(this.horse, this.targetStall, 2, false, this.speed)`) and strolls around `stall + 0.5` (`MC/core/entity/ai/cavalry/CavalryStrollGoal.java:44`). The stablemaster leads a retrieved horse to it: `MC/core/entity/ai/workers/production/herders/EntityAIWorkStablemaster.java:357` `this.walkToSafePos(this.building.getNextStallPosition())`. With no `stall` tag that argument is null (`BuildingStable.java:61-62` `if (stallPositions.isEmpty()) { return null; }`). The horse goals cope (`ReturnToStableGoal.java:166-168` `if (this.targetStall == null) { this.reachedTarget = true; return true; }`), the stablemaster does not: `walkToSafePos(null)` -> `MC/core/entity/pathfinding/navigation/EntityNavigationUtils.java:83` `BlockPosUtil.dist(entity.blockPosition(), desiredPosition)` -> `MC/api/util/BlockPosUtil.java:311` `pos.getX() - pos2.getX()` = NullPointerException, caught by the AI state machine (`MC/api/entity/ai/statemachine/basestatemachine/BasicStateMachine.java:131-133`) and turned into the blocking interaction `"com.minecolonies.coremod.worker.ai.exception"` with a growing pause (`MC/core/entity/ai/workers/AbstractEntityAIBasic.java:179-190`). So at least one `stall` tag is required in practice.
   - `patrol_point`, `groundlevel`: as for the gate house (`BuildingStable.java:132-140`); patrol distance x1.5 (`:105-107`).
3. Positional: horses count as the herder's animals only inside the building corners (see herders, section 4.4); herd target `level * 2` (`MC/core/entity/ai/workers/production/herders/AbstractEntityAIHerder.java:368-369, 407`). Cavalry fetch their mount at the stable: `MC/core/entity/ai/workers/guard/EntityAICavalry.java:88-92` `this.stablePos = ...getBestBuilding(this.worker.blockPosition(), BuildingStable.class); ... walkToPos(this.worker, this.stablePos, 2, true)` (the hut block must be reachable to within 2). Cavalry are guards: no beds needed (G2, G8).
4. Official: NO stable blueprint in the five packs (no `blockhutstable`, no `stall` tag anywhere in the pickle). Nothing to measure.
5. Minimum L1 (from code only): hut + at least 1 `stall` tag on a horse-sized free cell inside the corners. L5: the code needs no more than 1 (stalls are handed out round-robin, `BuildingStable.java:64-69`); 5 cavalry and up to 10 horses use them, so the sensible count (one per horse) is a design choice, not a code rule.

### 4.2 Housing, food, health, education, civic

#### residence (`minecolonies:blockhutcitizen`, `DefaultBuildingInstance(..., "residence", 5)`, max level 5)

Modules: HOME, LIVING, BED. Blueprint files are named `residence<N>` (official packs; the hut block is called `blockhutcitizen`: `MC/core/blocks/huts/BlockHutCitizen.java:12`).

1. Registered: beds (G2), racks.
2. Tags: none required. Optional `sit`, `sit_in`, `sit_out`, `stand_in`, `stand_out` are used when the home is the citizen's leisure site (G9).
3. Positional: capacity = level; bed rules in section 3b.
4. Official medians L1..L5 (14 files/level): beds 1/2/3/4/5 (min-max 1-1, 2-2, 3-3, 4-5, 5-7), racks 0 (max 13), furnace 1 (decorative, the residence has no furnace module).
5. Minimum L1: hut + 1 bed (foot + head, non-solid block above the head). L5: 5 beds.

#### tavern (`minecolonies:blockhuttavern`, `DefaultBuildingInstance(..., "tavern", 3)`, max level 3)

Modules: TAVERN_LIVING (4 residents once built: `MC/core/colony/buildings/modules/TavernLivingBuildingModule.java:11`), TAVERN_VISITOR, BED, STATS.

1. Registered: beds, racks.
2. Tags, `MC/core/colony/buildings/modules/TavernBuildingModule.java:240-255`: every position tagged `sit`, `sit_in` or `sit_out` becomes a visitor seat (`this.sitPositions.add(entry.getKey())`); `work` positions are collected (`:253-254`) but `getWorkPos()` (`:220-221`) has no caller (grep) = unused. Seats are used by visitors: `MC/core/entity/ai/visitor/EntityAIVisitor.java:106-109` `BlockPos pos = ...getModule(BuildingModules.TAVERN_VISITOR).getFreeSitPosition(); if (pos != null) { ...setSittingPosition(pos); EntityNavigationUtils.walkToPosInBuilding(this.citizen, pos, this.tavern, 3);`. No seats = `getFreeSitPosition()` returns null (`TavernBuildingModule.java:195-196` `if (positions.isEmpty()) { return null;`) and visitors only stand or wander. The tavern is also a leisure site (G9).
3. Positional: visitors `MC/core/colony/buildings/modules/TavernBuildingModule.java:99` `this.externalCitizens.size() < 3 * this.building.getBuildingLevel()` (3 / 6 / 9), one seat each (`:198-202` removes taken seats). Visitors spawn at a gate house `gate` tag if one exists, else at the tavern hut (`:140-153`).
4. Official medians L1..L3 (5 files/level): beds 4/4/4 (max 6), `sit` tags 8/16/16 (all files), racks 0.
5. Minimum L1: hut + 4 beds + at least 3 `sit` tags on seat blocks. L3: 4 beds, at least 9 seats.

#### cook = restaurant (`minecolonies:blockhutcook`, `BuildingCook`, max level 5)

Modules: COOK_WORK (1 cook), FURNACE, ITEMLIST_FUEL, RESTAURANT_MENU, STATS.

1. Registered: `minecraft:furnace` (G3), racks.
2. Tags `sit` / `sit_in` / `sit_out`, `MC/core/colony/buildings/workerbuildings/BuildingCook.java:47-58`
   ```java
   if (this.getLocationsFromTag("sit").isEmpty() && this.getLocationsFromTag("sit_in").isEmpty() && this.getLocationsFromTag("sit_out").isEmpty()) {
      Log.getLogger().error("Restaurant without sitting position. Style: {} Schematic: {}", ...);
      return null;
   } else {
      ...
      int totalSize = sittingSize + sitInSize + (this.colony.getWorld().isRaining() ? 0 : sitOutSize);
      for (int i = 0; i < 3; i++) { int rng = MathUtils.RANDOM.nextInt(totalSize);
   ```
   Meaning: the seat block a diner sits on (`MC/core/entity/ai/minimal/EntityAIEatTask.java:172-173` `if (this.eatPos != null && EntityNavigationUtils.walkToPos(this.citizen, this.eatPos, 2, true)) { SittingEntity.sitDown(this.eatPos, this.citizen, 1200);`). Missing = error log every time and diners stand around until they fetch food themselves. A restaurant whose ONLY seats are `sit_out` gets `totalSize == 0` while it rains, and `nextInt(0)` throws: always include at least one `sit` or `sit_in`.
3. Positional: the cook serves only people inside the corners (+1): `MC/core/entity/ai/workers/service/EntityAIWorkCook.java:125-127` `if (!this.building.isInBuilding(this.citizenToServe.peek().blockPosition())) { ... this.citizenToServe.poll();`, and `EntityAIEatTask.java:210` `if (!this.restaurant.isInBuilding(this.citizen.blockPosition())) { return EntityAIEatTask.EatingState.GO_TO_RESTAURANT;`. Seats must therefore lie inside the blueprint box. No furnace = blocking "no furnace" interaction (see furnace users, 4.3).
4. Official medians L1..L5 (6 files/level): furnace 1/2/3/4/5, `sit` 5.5/10.5/16.5/24/26 (all files), racks 0/1.5/3/3/5.5.
5. Minimum L1: hut + 1 furnace + 1 or more `sit` tags on seats inside the box. L5: 5 furnaces, about 25 seats.

#### kitchen (`minecolonies:blockhutkitchen`, `BuildingKitchen`, max level 5)

Modules: MIN_STOCK, CRAFT_TASK_VIEW, CHEF_WORK, CHEF_CRAFT, CHEF_SMELT, FURNACE, ITEMLIST_FUEL, STATS. No `registerBlockPosition` override, no tag reads in the building class (grep).

1. Registered: `minecraft:furnace` (G3), racks. 2. Tags: `work` optional (G6, chef is an `AbstractEntityAIRequestSmelter`). 3. Furnace rules in 4.3.
4. Official medians (5 files/level): furnace 1/2/3/4/5, racks 1/2/3/4/4.
5. Minimum L1: hut + 1 furnace. L5: 5 furnaces.

#### hospital (`minecolonies:blockhuthospital`, `BuildingHospital`, max level 5)

Modules: HEALER_WORK (1 healer), MIN_STOCK, STATS. No BED module: the hospital keeps its own bed map.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingHospital.java:114-121`
   ```java
   if (blockState.getBlock() instanceof BedBlock) {
      if (blockState.getValue(BedBlock.PART) == BedPart.FOOT) { registrationPosition = pos.relative((Direction)blockState.getValue(BedBlock.FACING)); }
      if (!this.bedMap.containsKey(registrationPosition)) { this.bedMap.put(registrationPosition, 0); }
   }
   ```
   plus racks.
2. Tags: none read.
3. Positional: a patient takes the first bed that passes `MC/core/entity/ai/minimal/EntityAISickTask.java:101-104`
   ```java
   if (state.is(BlockTags.BEDS) && !(Boolean)state.getValue(BedBlock.OCCUPIED) && ((BedPart)state.getValue(BedBlock.PART)).equals(BedPart.HEAD) && world.isEmptyBlock(pos.above())) {
   ```
   The block above the bed HEAD must be AIR (`isEmptyBlock`): no bunk beds, no canopy or trapdoor over the head. No usable bed = `:112-113` `return EntityAISickTask.DiseaseState.WAIT_FOR_CURE;` (patient waits without a bed). Patient walks to within 3 of the head (`:117`).
4. Official medians (6 files/level): beds 1/2/3/4/5 (max 28), racks 1/2/2/2.5/2.5.
5. Minimum L1: hut + 1 bed with air above its head. L5: 5 beds.

#### library (`minecolonies:blockhutlibrary`, `BuildingLibrary`, max level 5)

Modules: STUDENT_WORK (limit `2 * level`, `MC/core/colony/buildings/modules/BuildingModules.java:551`), MIN_STOCK, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingLibrary.java:67-68` `if (block.defaultBlockState().is(Blocks.BOOKSHELVES)) { this.bookCases.add(pos); }` where `Blocks` is `net.neoforged.neoforge.common.Tags.Blocks` (`:17`), i.e. the block tag `c:bookshelves` (`javap -c` of `net.neoforged.neoforge.common.Tags$Blocks` in `/tmp/claude-0/s/443615287592/scratchpad/lab/srv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar`: `tag(String)` builds `ResourceLocation("c", name)`, `BOOKSHELVES = tag("bookshelves")`). Its content in NeoForge 21.1.268 (same jar, `data/c/tags/block/bookshelves.json`): `{"values": ["minecraft:bookshelf", {"id": "#forge:bookshelves", "required": false}]}`. So only `minecraft:bookshelf` counts; `minecraft:chiseled_bookshelf` does not; none of the five mod jars in `mc/jars/` adds to the tag (no `tags/block/*bookshel*` entry in them). Other mods of the final pack could add blocks to it. Plus racks.
2. Tags: none read by the worker AI. Optional leisure tags (G9); official libraries carry `sit` (4 of 7 files, median 2/4/4/4/4).
3. Positional: students study at a random bookshelf: `MC/core/entity/ai/workers/education/EntityAIStudy.java:73-77` `this.studyPos = this.building.getRandomBookShelf(); ... if (!this.walkToSafePos(this.studyPos) && this.walkDelay < 1200)` (get within 4 of it, `AbstractEntityAIBasic.java:454-455`). No bookshelf = `BuildingLibrary.java:73-74` `if (this.bookCases.isEmpty()) { return this.getPosition(); }` (they study at the hut block; nothing breaks).
4. Official medians (7 files/level): `minecraft:bookshelf` 12/17/37/87/106 (min 5 at L1), chiseled bookshelf 0, racks 0.
5. Minimum L1: hut (+ a few bookshelves to give the 2 students somewhere to go). L5: room for 10 students; official ~100 bookshelves.

#### university (`minecolonies:blockhutuniversity`, `BuildingUniversity`, max level 5)

Modules: UNIVERSITY_WORK (researchers, limit = level, `BuildingModules.java:561`), UNIVERSITY_RESEARCH, STATS.

1. Registered blocks: same bookshelf rule, `MC/core/colony/buildings/workerbuildings/BuildingUniversity.java:69-70`. Plus racks.
2. Tags: none read by the worker AI; leisure tags optional (official: `sit` in 3 of 6 files, `leisure` in 1-2 of 6, which nothing reads on a hut).
3. Positional: `MC/core/entity/ai/workers/education/EntityAIWorkResearcher.java:42-45` `this.studyPos = this.building.getRandomBookShelf(); ... if (!this.walkToWorkPos(this.studyPos) && this.walkDelay < 1200)`. Fallback to the hut block as in the library (`BuildingUniversity.java:75-76`).
4. Official medians (6 files/level): bookshelf 4.5/10.5/31.5/55/63, racks 0/0/1/1/1.
5. Minimum L1: hut (+ bookshelves). L5: 5 researchers.

#### school (`minecolonies:blockhutschool`, `BuildingSchool`, max level 5)

Modules: TEACHER_WORK (1), PUPIL_WORK (children, limit `2 * level`, `BuildingModules.java:546`), MIN_STOCK, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingSchool.java:44-45` `if (this.isCarpet(blockState)) { this.carpet.add(pos); }` with `:99-100` `return blockState.getBlock() instanceof WoolCarpetBlock;` (the 16 vanilla wool carpets; moss carpet is another class). Plus racks.
2. Tags: `sit` (optional) overrides the carpets: `BuildingSchool.java:83-86` `List<BlockPos> validSitLocations = this.getLocationsFromTag("sit"); if (!validSitLocations.isEmpty()) { return validSitLocations.get(...); } else if (this.carpet.isEmpty()) { return null; }`.
3. Positional: pupils walk to the seat and sit ON that position: `MC/core/entity/ai/workers/education/EntityAIWorkPupil.java:83, 103` `walkToWorkPos(this.studyPos)` then `SittingEntity.sitDown(this.studyPos, this.worker, this.maxSittingTicks * 20);`. One pupil per seat (`:85-99` rejects a seat that already holds a citizen). Neither `sit` tags nor carpets = `:57-63` blocking interaction `"com.minecolonies.coremod.school.nocarpet"` and the pupils never study.
4. Official medians (6 files/level): wool carpets 4/6/9/11.5/14.5 (min 2/4/6/8/12), `sit` tag in 2 of 6 files, bookshelf 3/4.5/9.5/11.5/13.5 (decorative), racks 0.
5. Minimum L1: hut + 2 wool carpets on the floor (2 pupils), each with a free neighbouring cell. L5: 10 seats.

#### townhall (`minecolonies:blockhuttownhall`, `BuildingTownHall`, max level 5)

Modules: TOWNHALL_SETTINGS. No `registerBlockPosition` override, no tag reads.

1. Registered: racks. 2. Tags: optional leisure tags; the town hall is a leisure site from level 3 (G9). Official town halls carry a tag `medieval` (13 files) or `spacewars` (5 files) at the hut position (0,0,0). A non-`deactivated` tag at (0,0,0) is read as a legacy style / pack key: `MC/core/tileentities/TileEntityColonyBuilding.java:245-252` (only `if (packName == null || packName.isEmpty())`: `packName = BlueprintMapping.getStyleMapping(tags.get(0));`) and `reactivate()` `:451-468` (huts of abandoned colonies tagged `deactivated`). A style pack built by a player's builder does not need it.
3. Positional: claim radius by level `MC/core/colony/buildings/workerbuildings/BuildingTownHall.java:133-144` (1, 1, 2, 3, 5 chunks).
4. Official medians (6 files/level): beds 0/1/2/3.5/4 (decorative: no bed module), `sit` 0/0/4/11.5/20, racks 0/0/0/0/3.5.
5. Minimum L1: hut only. L5: hut (+ seats so that leisure visits look alive).

#### mysticalsite (`minecolonies:blockhutmysticalsite`, `BuildingMysticalSite`, max level 5)

Modules: none. `MC/core/colony/buildings/BuildingMysticalSite.java:22-28` has only `getSchematicName` (`return "mysticalsite";`) and `getMaxBuildingLevel` (`return 5;`).

1. Registered: racks. 2. Tags: optional leisure tags (leisure site when level >= 1 and not raining, `MC/core/colony/managers/RegisteredStructureManager.java:330-331`). 3. Nothing positional.
4. Official (6 files/level): `sit` in 1-2 of 6 files.
5. Minimum L1..L5: hut only (pure decoration / happiness building).

#### graveyard (`minecolonies:blockhutgraveyard`, `BuildingGraveyard`, max level 5)

Modules: GRAVEYARD_WORK (1 undertaker), GRAVEYARD, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingGraveyard.java:130-131`
   ```java
   if (state.getBlock() == ModBlocks.blockNamedGrave) {
      this.visualGravePositions.add(new Tuple<>(pos, (Direction)state.getValue(AbstractBlockMinecoloniesNamedGrave.FACING)));
   }
   ```
   `minecolonies:blockminecoloniesnamedgrave[facing=...]` in the blueprint = one burial slot (position + facing). The builder does not place the block (section 3a), so the slot starts empty. Plus racks.
2. Tags: none read.
3. Positional: a slot is free while the world block there is replaceable: `BuildingGraveyard.java:142` `if (this.getColony().getWorld().getBlockState(tuple.getA()).canBeReplaced()) { availablePos.add(tuple); }`. Burial: `MC/core/entity/ai/workers/service/EntityAIWorkUndertaker.java:336-341` picks a slot, `walkWithProxy(this.burialPos.getA(), 4)`, then `MC/core/colony/buildings/modules/GraveyardManagementModule.java:128-132` `colony.getWorld().destroyBlock(positionAndDirection.getA(), true, worker); colony.getWorld().setBlockAndUpdate(positionAndDirection.getA(), (BlockState)ModBlocks.blockNamedGrave.defaultBlockState().setValue(AbstractBlockMinecoloniesNamedGrave.FACING, facing));`. No free slot (`BuildingGraveyard.java:147-148` `if (availablePos.isEmpty()) { return null; }`) = `EntityAIWorkUndertaker.java:360-365` the colony gets the chat message `"com.minecolonies.coremod.nospaceforgrave"` and the undertaker returns to `IDLE`; the dead citizen is not buried. The cell must be air/replaceable in the finished build and reachable to within 4 blocks.
4. Official medians (5 files/level): named graves 9/18/31/38/50 (min 4 at L1), racks 0/1/2/2/4.
5. Minimum L1: hut + several named-grave slots on open ground. L5: about 50 slots.

#### postbox (`minecolonies:blockpostbox`, `PostBox`, max level 1) and stash (`minecolonies:blockstash`, `Stash`, max level 0)

Modules: postbox MIN_STOCK_POSTBOX; stash none. Both report the hut position as their corners and no rotation: `MC/core/colony/buildings/workerbuildings/PostBox.java:72-78` and `Stash.java:27-28, 43-44` `return new Tuple(this.getPosition(), this.getPosition());`, `return RotationMirror.NONE;`. `PostBox.java:53-54` `getBuildingLevel() { return 1; }`, `Stash.java:38-39` max level 0.

1-3. Nothing is read from a structure. They are single functional blocks; a blueprint may simply contain the block (official packs do, as decoration inside other builds). 4. No level series in the official packs. 5. Minimum: the block itself, no blueprint needed.

### 4.3 Crafting and smelting

Common to every building in this section: one worker (`b -> 1` in `MC/core/colony/buildings/modules/BuildingModules.java`, lines given per type), racks are the only storage (G1), the `work` tag is optional (G6; not read at all by the smeltery), max level 5.

#### Furnace users: baker, smeltery, stonesmeltery, glassblower, dyer (cook and kitchen: 4.2)

| type | hut block | class | worker module line | modules |
|---|---|---|---|---|
| baker | `minecolonies:blockhutbaker` | `BuildingBaker` | BAKER_WORK `:382` | BAKER_WORK, BAKER_CRAFT, CRAFT_TASK_VIEW, BAKER_SMELT, SETTINGS_CRAFTER_RECIPE, FURNACE, MIN_STOCK, ITEMLIST_FUEL, STATS |
| smeltery | `minecolonies:blockhutsmeltery` | `BuildingSmeltery` | SMELTER_WORK `:495` | SMELTER_WORK, SMELTER_SMELTING, SMELTER_OREBREAK, FURNACE, ITEMLIST_FUEL, ITEMLIST_ORE, MIN_STOCK, SMELTER_SETTINGS, STATS |
| stonesmeltery | `minecolonies:blockhutstonesmeltery` | `BuildingStoneSmeltery` | STONESMELTER_WORK `:523` | STONESMELTER_WORK, STONESMELTER_SMELTING, SETTINGS_CRAFTER_RECIPE, FURNACE, ITEMLIST_FUEL, CRAFT_TASK_VIEW, STATS |
| glassblower | `minecolonies:blockhutglassblower` | `BuildingGlassblower` | GLASSBLOWER_WORK `:445` | GLASSBLOWER_WORK, GLASSBLOWER_CRAFT, GLASSBLOWER_DO_CRAFT, GLASSBLOWER_SMELTING, SETTINGS_CRAFTER_RECIPE, FURNACE, ITEMLIST_FUEL, CRAFT_TASK_VIEW, STATS |
| dyer | `minecolonies:blockhutdyer` | `BuildingDyer` | DYER_WORK `:419` | DYER_WORK, DYER_CRAFT, DYER_SMELT, SETTINGS_CRAFTER_RECIPE, FURNACE, ITEMLIST_FUEL, CRAFT_TASK_VIEW, STATS |

1. Registered: `minecraft:furnace` only (G3: `blockState.getBlock() instanceof FurnaceBlock`; blast furnace and smoker are not counted), racks. None of these building classes overrides `registerBlockPosition` or reads a tag (grep).
2. Tags: none required. `work` is optional for baker, stonesmeltery, glassblower and dyer (their AIs extend `AbstractEntityAIRequestSmelter` -> `AbstractEntityAICrafting`, G6). The smeltery's `EntityAIWorkSmelter extends AbstractEntityAIUsesFurnace` (`MC/core/entity/ai/workers/crafting/EntityAIWorkSmelter.java:40`), which `extends AbstractEntityAISkill` (`MC/core/entity/ai/workers/AbstractEntityAIUsesFurnace.java:38`) and has no `work` step: the smeltery reads no tag (same for the cook).
3. Positional: the worker walks next to each furnace with `walkToWorkPos` (`MC/core/entity/ai/workers/AbstractEntityAIUsesFurnace.java:250, 269, 298`; `MC/core/entity/ai/workers/crafting/AbstractEntityAIRequestSmelter.java:142, 167, 214, 257`), so every furnace needs a free standable cell beside it (G6). Number of furnaces is not capped by level: all registered furnaces are used; fuel requested is `64 * furnaces` (`AbstractEntityAIUsesFurnace.java:157`).
   Missing furnace:
   - smeltery and cook (`extends AbstractEntityAIUsesFurnace`): `AbstractEntityAIUsesFurnace.java:113-120` `if (furnaceModule.getFurnaces().isEmpty()) { ... .triggerInteraction(new StandardInteraction(Component.translatable("com.minecolonies.coremod.bakery.nofurnace"), ChatPriority.BLOCKING)); ... return this.getState();`: the worker does nothing at all.
   - baker, stonesmeltery, glassblower, dyer, chef (`extends AbstractEntityAIRequestSmelter`): same message, but only when a recipe needs a furnace: `AbstractEntityAIRequestSmelter.java:307-319` `} else if (this.currentRecipeStorage.getIntermediate() != Blocks.FURNACE) { return super.executeCraftingAction(toolSlot); } else if (...getFurnaces().isEmpty()) { ... "com.minecolonies.coremod.bakery.nofurnace" ... }`. Crafting-table recipes still work.
4. Official medians L1..L5: furnace baker 1/2/3/4/5 (8 files/level), smeltery 1/2/3/4/5 (5), stonesmeltery 1/2/3/4/5 (5), glassblower 1/2/3/4/5 (5), dyer 1/1/1/1/1 (5). Racks: baker 0/2/2.5/3.5/4, smeltery 0/1/1/4/3, stonesmeltery 0/1/2/4/4, glassblower 0/0/2/2/2, dyer 1/2/2/4/4.
5. Minimum L1: hut + 1 `minecraft:furnace` with a free cell in front. L5: 5 furnaces (dyer: 1 is enough at every level).

#### Pure crafters: blacksmith, stonemason, sawmill, fletcher, mechanic, crusher, sifter

| type | hut block | class | worker module line | modules |
|---|---|---|---|---|
| blacksmith | `minecolonies:blockhutblacksmith` | `BuildingBlacksmith` | `:387` | BLACKSMITH_WORK, BLACKSMITH_CRAFT, SETTINGS_CRAFTER_RECIPE, CRAFT_TASK_VIEW, STATS |
| stonemason | `minecolonies:blockhutstonemason` | `BuildingStonemason` | `:509` | STONEMASON_WORK, STONEMASON_CRAFT, STONEMASON_DO_CRAFT, SETTINGS_CRAFTER_RECIPE, CRAFT_TASK_VIEW, STATS |
| sawmill | `minecolonies:blockhutsawmill` | `BuildingSawmill` | `:474` | SAWMILL_WORK, SAWMILL_CRAFT, SAWMILL_DO_CRAFT, SETTINGS_CRAFTER_RECIPE, CRAFT_TASK_VIEW, STATS |
| fletcher | `minecolonies:blockhutfletcher` | `BuildingFletcher` | `:431` | FLETCHER_WORK, FLETCHER_CRAFT, FLETCHER_DO_CRAFT, SETTINGS_CRAFTER_RECIPE, CRAFT_TASK_VIEW, STATS |
| mechanic | `minecolonies:blockhutmechanic` | `BuildingMechanic` | `:461` | MECHANIC_WORK, MECHANIC_CRAFT, MECHANIC_DO_CRAFT, SETTINGS_CRAFTER_RECIPE, CRAFT_TASK_VIEW, STATS |
| crusher | `minecolonies:blockhutcrusher` | `BuildingCrusher` | `:403` | CRUSHER_WORK, CRUSHER_CRAFT, CRUSHER_SETTINGS, CRAFT_TASK_VIEW, STATS |
| sifter | `minecolonies:blockhutsifter` | `BuildingSifter` | `:487` | SIFTER_WORK, SIFTER_CRAFT, MIN_STOCK, STATS |

1. Registered: racks only. None of these classes overrides `registerBlockPosition` or reads a tag (grep over `MC/core/colony/buildings/workerbuildings/Building{Blacksmith,Stonemason,Sawmill,Fletcher,Mechanic,Crusher,Sifter}.java`).
2. Tags: `work` optional (G6): the cell the crafter walks next to while crafting; without it the crafter works beside the hut block. Exceptions: crusher and sifter never read `work`. The crusher replaces `craft()` without calling super and walks to the hut (`MC/core/entity/ai/workers/crafting/EntityAIWorkCrusher.java:133-140`, also `:51, 65`); the sifter's `decide()` always returns `SIFT` and `sift()` walks to the hut (`MC/core/entity/ai/workers/crafting/EntityAIWorkSifter.java:51-54, 64`). Both work within 4 blocks of the hut block (G6).
3. Positional: none. Anvils, stonecutters, crafting tables, grindstones, looms etc. in official blueprints are decoration: no code looks for them.
4. Official racks medians L1..L5: blacksmith 0/1/2.5/3/3, stonemason 1/2/2/4/4, sawmill 0/0.5/1.5/2/4, fletcher 0.5/1/4/4/4, mechanic 1/2/3/4/4, crusher 0/1/2/3/6, sifter 2/2/4/4/5. `work` tags appear in a minority of official files (193 `work` tags in all 2213 blueprints).
5. Minimum L1: hut only (the hut block itself is the inventory). L5: hut + a few racks for storage.

#### concretemixer (`minecolonies:blockhutconcretemixer`, `BuildingConcreteMixer`, max level 5)

Modules: CONCRETEMIXER_WORK (`:395`, 1 worker), CONCRETEMIXER_CRAFT, SETTINGS_CRAFTER_RECIPE, CRAFT_TASK_VIEW, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingConcreteMixer.java:48-57`
   ```java
   if (!blockState.getFluidState().isEmpty()
      && (blockState.isAir() || blockState.getBlock() == Blocks.WATER)
      && blockState.getFluidState().getType() == Fluids.FLOWING_WATER
      && blockState.getFluidState().getAmount() <= 5) {
      List<BlockPos> fluidPos = this.waterPos.getOrDefault(blockState.getFluidState().getAmount(), new ArrayList<>());
      ... this.waterPos.put(blockState.getFluidState().getAmount(), fluidPos);
   ```
   A slot = a BLUEPRINT cell holding FLOWING (not source, not falling) water of amount 1..5, i.e. `minecraft:water[level=3..7]` (amount = 8 - level; `level=0` is the source, `level=8` is falling water with amount 8). Slots are stored by amount. Plus racks.
2. Tags: `work` optional.
3. Positional:
   - The builder places only water SOURCES and skips flowing cells: `MC/core/placementhandlers/DimensionFluidHandler.java:62-63` `if (!blockState.getFluidState().isSource() && placementContext.fancyPlacement()) { return ActionProcessingResult.PASS; }` (water costs nothing: `:44-45`). The skipped cells are still registered because registration uses the blueprint state (G1). So the flowing levels written in the blueprint must be what the real water does once the sources exist: a 1-wide channel on a flat floor gives `level=1..7` in order, away from the source (or from the foot of a falling column).
   - Work loop: powder goes into the first registered cell that currently holds water, lowest amount first (`BuildingConcreteMixer.java:145-149` `for (int i = 1; i <= 5; i++) { for (BlockPos pos : this.waterPos.getOrDefault(i, ...)) { ... if (state.is(Blocks.WATER)) { return pos; }`), i.e. from the far end of the stream back toward the source; hardened blocks are then mined (`:131-135` `if (!state.isAir() && !state.is(Blocks.WATER)) { return pos; }`). Both use `walkToWorkPos` (`MC/core/entity/ai/workers/crafting/EntityAIConcreteMixer.java:56, 76`), so each slot needs a standable cell beside it. Batch size = number of slots (`:129` `this.building.getMaxConcretePlaced()`).
   - No slot registered = `getBlockToPlace()` returns null and `placePowder` returns `START_WORKING` (`EntityAIConcreteMixer.java:44-46`): concrete is never produced, no message.
4. Official (5 packs, slots = water cells with `level` 3..7): colonial 5/5/5/5/5, fortress 2/2/2/2/2, medievaloak 5/5/4/4/4, original 6/6/5/5/5, spacewars 3/6/9/12/12; median 5 at every level. Typical shape (medievaloak L1): 1 source on top, 4 falling cells (`level=8`), then a floor channel `level=1..7` (5 slots). Racks 2/2/2/4/6.
5. Minimum L1: hut + 1 water source feeding a 1-wide floor channel at least 7 long with a walkway beside cells 3..7 (5 slots). L5: same (more channels only raise the batch size).

#### alchemist (`minecolonies:blockhutalchemist`, `BuildingAlchemist`, max level 5)

Modules: ALCHEMIST_WORK (`:365`, 1 worker), ALCHEMIST_CRAFT, ALCHEMIST_BREW, CRAFT_TASK_VIEW, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingAlchemist.java:65-71`
   ```java
   if (block.getBlock() == Blocks.SOUL_SAND) { this.soulsand.add(pos); }
   else if (block.is(BlockTags.LEAVES)) { this.leaves.add(pos); }
   else if (block.getBlock() == Blocks.BREWING_STAND) { this.brewingStands.add(pos); }
   ```
   plus racks.
2. Tags: `work` optional.
3. Positional:
   - `minecraft:soul_sand` = nether wart plots: the alchemist plants and harvests `minecraft:nether_wart` on the block ABOVE (`MC/core/entity/ai/workers/crafting/EntityAIWorkAlchemist.java:86-92, 121` `this.world.setBlockAndUpdate(this.walkTo.above(), Blocks.NETHER_WART.defaultBlockState());`), so the cell above each soul sand must be air. No soul sand = `:81-82` `return AIWorkerState.IDLE;` (no wart farming, no message).
   - Leaves (any block in `minecraft:leaves`) = mistletoe source: the alchemist shears a registered leaf block, 1-in-40 chance of a mistletoe per swing (`:163-166, 196-200`); the world block must still be a `LeavesBlock` (`:165`), else the position is dropped (`:168`). Reached with `walkToWorkPos` (`:177`), so leaves must be within 7 of a standable cell. No leaves = `:160-161` IDLE. (Leaf decay is vanilla behaviour, nothing in the alchemist code prevents it. Official files are mixed: fortress alchemist1..5 all `persistent=true`, spacewars all `persistent=false`, original both; counted over those 15 files 1583 true / 772 false. `persistent=true` is the safe choice for generated leaves.)
   - `minecraft:brewing_stand`: none = blocking interaction `"com.minecolonies.coremod.bakery.nofurnace"` (`:629-634`, `:778-783`). Usable stands = `Math.min(skill / 10 + 1, stands)` (`:449-450`).
4. Official medians (4 files/level: colonial `alchemisttower<N>`, fortress, original, spacewars): brewing stand 1/2/3/4/5, soul sand 0/4/7/9/11, leaves 61/74/92/99/111, racks 1/2/3/3.5/3.5.
5. Minimum L1: hut + 1 brewing stand (+ a tree's worth of leaves for mistletoe). L5: 5 brewing stands, about 10 soul sand with air above, leaves.

#### enchanter (`minecolonies:blockhutenchanter`, `BuildingEnchanter`, max level 5)

Modules: ENCHANTER_WORK (`:786`, 1 worker), ENCHANTER_CRAFT, ENCHANTER_STATIONS, MIN_STOCK, STATS. The hut block entity is `minecolonies:enchanter` (`MC/core/blocks/huts/BlockHutEnchanter.java:27-30`), not `minecolonies:colonybuilding`.

1. Registered: racks only (no override). 2. Tags: `work` optional.
3. Positional: none. The "stations" are other worker buildings picked in the GUI (`MC/core/colony/buildings/modules/EnchanterStationsModule.java:27` `Map<BlockPos, Boolean> buildingToGatherFrom`), the enchanter walks to those buildings (`MC/core/entity/ai/workers/service/EntityAIWorkEnchanter.java:222` `walkToBuilding(buildingWorker)`). Bookshelves and enchanting tables in official files are decoration.
4. Official medians (5 files/level): bookshelf 8/16/39/54/60 (decor), racks 0/0/2/2/3.
5. Minimum L1..L5: hut only.

### 4.4 Agriculture and animals

Common: one worker each (`MC/core/colony/buildings/modules/BuildingModules.java`, line given per type), max level 5, racks are the only registered storage unless said otherwise.

#### farmer (`minecolonies:blockhutfarmer`, `BuildingFarmer`)

Modules: FARMER_WORK (crafting), FARMER_CRAFT (`:201`, `b -> 1`), FARMER_FIELDS, FARMER_SETTINGS, CRAFT_TASK_VIEW, MIN_STOCK, STATS.

1. Registered by the hut: racks only. The hut building does not register scarecrows; a scarecrow registers ITSELF with the colony when placed, also when the builder places it (null placer): `MC/core/blocks/BlockScarecrow.java:166-174` `worldIn.setBlock(pos.above(), (BlockState)state.setValue(HALF, DoubleBlockHalf.UPPER), 3); ... colony.getServerBuildingManager().addBuildingExtension(FarmField.create(pos, worldIn));`, called from `ST/placement/handlers/placement/PlacementHandlers.java:154` `blockState.getBlock().setPlacedBy(world, pos, blockState, null, ...)` via `MC/core/placementhandlers/FieldPlacementHandler.java:38-40` (only the `half=lower` state is placed).
2. Tags: `work` optional (G6). None for fields.
3. Positional:
   - Fields per farmer = hut level: `MC/core/colony/buildings/workerbuildings/BuildingFarmer.java:317-318` `return this.building.getBuildingLevel();`. Free fields anywhere in the colony are claimed automatically (`MC/core/colony/buildings/modules/BuildingExtensionsModule.java:119-122`), no distance rule, but only fields that already have a seed: `BuildingFarmer.java:337-338` `if (extension instanceof FarmField farmField && !farmField.getSeed().isEmpty()) { return true; }`. The seed is set by the player in the scarecrow GUI, so a blueprint cannot deliver a working field on its own. No field = blocking `"entity.farmer.nofreefields"` (`MC/core/entity/ai/workers/production/agriculture/EntityAIWorkFarmer.java:159-163`).
   - Field geometry: the scarecrow's lower half stands ON the field layer; cells are `scarecrow.below()` plus offsets (`EntityAIWorkFarmer.java:222`) within the radii N/E/S/W (`:329-332`), default 5 each = 11x11, max 20 (`MC/core/colony/buildingextensions/FarmField.java:33` `private int[] radii = new int[]{5, 5, 5, 5};`, `:122` `Math.min(radius, 20)`). Radii come from the scarecrow block entity at creation (`FarmField.java:43-44`, NBT key `radius`, `MC/core/tileentities/TileEntityScarecrow.java:52-53`); the tile data is loaded before `setPlacedBy` (`PlacementHandlers.java:150-154`). Index order: `MC/core/tileentities/TileEntityScarecrow.java:58` `this.fieldSize[direction.get2DDataValue()] = Math.min(radius, 20);` (2D data values south 0, west 1, north 2, east 3: `javap -c` of `net.minecraft.core.Direction` in `/tmp/claude-0/s/443615287592/scratchpad/lab/srv/libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar`, 4th int constructor argument), so `radius` = [south, west, north, east]. The array is NOT rotated with the blueprint: blueprint rotation only rewrites `x/y/z`, tag substitution data and the `blueprintDataProvider` compound (`ST/blueprints/v1/Blueprint.java:386-409`), placement rotates only `IRotatableBlockEntity` (`ST/placement/handlers/placement/PlacementHandlers.java:164-166`), and `TileEntityScarecrow extends AbstractTileEntityScarecrow` (`:16`), which `extends BlockEntity` (`MC/api/tileentities/AbstractTileEntityScarecrow.java:9`) without that interface (implementers: `AbstractTileEntityPlantationField`, `TileEntityDecorationController`; grep). So a shipped scarecrow should have four equal radii (or no `radius` key = 5,5,5,5).
   - A cell is tilled only if it is dirt-like, `EntityAIWorkFarmer.java:258` `(blockState.is(BlockTags.DIRT) || blockState.getBlock() instanceof MinecoloniesFarmland || blockState.getBlock() instanceof FarmBlock)`, the surface is found within 5 blocks up or down (`:296`), and a cell is excluded when it is air or has a fence, fence gate or wall directly above (`FarmField.java:125-130`).
4. Official (6 files/level): racks 0/2/4/4.5/4.5; scarecrows in the hut blueprint: median 0 (colonial `farm1..5` ships 1 scarecrow (both halves, standing on a waterlogged panel), medievaloak `farmer1` ships 1 lower half; the other packs none). Official scarecrow block entities still carry the old keys `plot_north/east/south/west = 5`, not `radius`.
5. Minimum L1: hut only; fields are separate (player places scarecrows, or ship a field decoration blueprint containing `minecolonies:blockhutfield[half=lower]` on dirt). L5: hut + racks; the colony needs 5 seeded fields.

#### plantation (`minecolonies:blockhutplantation`, `BuildingPlantation`)

Modules: PLANTATION_WORK (`:219`), PLANTATION_CRAFT, PLANTATION_FIELDS, PLANTATION_SETTINGS, CRAFT_TASK_VIEW, STATS.

1. Registered: racks only.
2. Tags on the hut: `sugar`, `cactus`, `bamboo`. `MC/core/colony/buildings/workerbuildings/BuildingPlantation.java:71-73` creates one internal field per type and `:77-81`
   ```java
   PlantationField plantationField = PlantationField.create(type, this.getPosition());
   List<BlockPos> workingPositions = plantationField.getModule().getValidWorkingPositions(this.colony.getWorld(), this.getLocationsFromTag(plantationField.getModule().getWorkTag()));
   if (workingPositions.isEmpty()) { this.colony.getServerBuildingManager().removeBuildingExtension(field -> field.equals(plantationField)); }
   ```
   Work tags are declared in `MC/apiimp/initializer/ModBuildingExtensionsInitializer.java:49, 54, 59` (`new SugarCanePlantModule(field, "sugar_field", "sugar", Items.SUGAR_CANE)`, `"cactus_field", "cactus"`, `"bamboo_field", "bamboo"`). Re-read on placement and on every upgrade (`BuildingPlantation.java:65-67, 105-107`). At most 20 positions per plant are used (`MC/core/colony/buildings/workerbuildings/plantation/AbstractPlantationModule.java:63, 70-71`).
   Meaning of a tagged position (all three are `UpwardsGrowingPlantModule`): the SOIL block. `MC/core/colony/buildings/workerbuildings/plantation/modules/generic/UpwardsGrowingPlantModule.java:30-32` `HARVEST -> ...harvest(workingPosition.above(2))`, `PLANT -> ...plant(workingPosition.above())`, `CLEAR -> ...clear(workingPosition.above())`; planting needs air above the soil (`:38-39, 50-51`). The planter stands in an AIR cell N/S/W/E of the plant cell (`:115-118`), so each plant needs at least one air neighbour over a walkable block.
3. Positional: plants worked at once = `ceil(level / 2)` (`BuildingPlantation.java:218-219, 224`), +1 field with research (`:225-227`). Bamboo needs research (`.../modules/specific/BambooPlantModule.java:39-40` `ResearchConstants.PLANTATION_JUNGLE`), harvest height 3 for cane/cactus (`UpwardsGrowingPlantModule.java:83-84`), 6..16 for bamboo (`BambooPlantModule.java:28-35`). No tagged positions for any plant = no fields = blocking `"entity.farmer.nofreefields"` (`MC/core/entity/ai/workers/production/agriculture/EntityAIWorkPlanter.java:67-71`). Vanilla growth rules still apply (sugar cane soil next to water, cactus on sand with free sides); not MineColonies code.
4. Official medians (5 files/level): `sugar` 6/10/12/16/20, `bamboo` 4/8/12/16/20, `cactus` 4/8/12/16/20. Spot check: `cactus` / `bamboo` tags sit on `minecraft:sand` with `structurize:blocksubstitution` (= leave the world block) above.
5. Minimum L1: hut + a few `sugar` tags on dirt or sand beside water with air above (official: 6 sugar, 4 cactus, 4 bamboo). L5: 20 tags per plant.

Other plants are NOT part of the hut: each is a separate "plantation field" blueprint anchored by `minecolonies:blockhutplantationfield` whose block entity carries `<plant>_field` (type) at (0,0,0) plus work tags (`MC/core/tileentities/TileEntityPlantationField.java:53-59, 70-77`; `MC/core/blocks/BlockPlantationField.java:143-158`, warns "does not have ANY tagged working positions" when empty). Types and work tags (`ModBuildingExtensionsInitializer.java:64-109`): `cocoa_field`/`cocoa` (tag = jungle log, pods go in adjacent air cells, `.../generic/TreeSidePlantModule.java:83-87`), `vine_field`/`vine` (tag = the vine cell), `kelp_field`/`kelp`, `seagrass_field`/`seagrass`, `seapickle_field`/`seapickle`, `glowb_field`/`glowb_vine` and `weepv_field`/`weepv_vine` (tag = ceiling block, plant below: `.../generic/DownwardsGrowingPlantModule.java:30-32`), `twistv_field`/`twistv_vine`, `crimsonp_field`/`crimsonp_ground`, `warpedp_field`/`warpedp_ground` (tag = ground, bonemealed, harvest above: `.../generic/BoneMealedPlantModule.java:32-33`). Official packs keep 36 such files under `agriculture/fields/`. A style pack without them still has sugar cane, cactus and bamboo through the hut.

#### composter (`minecolonies:blockhutcomposter`, `BuildingComposter`)

Modules: COMPOSTER_WORK (`:191`), COMPOSTER_SETTINGS, ITEMLIST_COMPOSTABLE, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingComposter.java:62-63` `if (block == ModBlocks.blockBarrel && !this.barrels.contains(pos)) { this.barrels.add(pos); }` = `minecolonies:barrel_block`. Plus racks.
2. Tags: none read.
3. Positional: the composter fills and empties each barrel after `walkToWorkPos(this.currentTarget)` (`MC/core/entity/ai/workers/production/agriculture/EntityAIWorkComposter.java:191, 215`): a free cell beside every barrel. Request size `64 * barrels` (`:128`). No barrel: the loops at `:151, 163` find nothing and the worker idles (`:173-174`), no message.
4. Official medians (5 files/level): barrels 1/2/3/4/5 (min = max at every level), racks 0/1/2/2/2.
5. Minimum L1: hut + 1 `minecolonies:barrel_block`. L5: 5 barrels.

#### florist (`minecolonies:blockhutflorist`, `BuildingFlorist`)

Modules: FLORIST_WORK (`:235`), FLORIST_ITEMS, MIN_STOCK, STATS.

1. Registered blocks, `MC/core/colony/buildings/workerbuildings/BuildingFlorist.java:66-67` `if (block == ModBlocks.blockCompostedDirt && !this.plantGround.contains(pos)) { this.plantGround.add(pos); }` = `minecolonies:composted_dirt` (block entity `minecolonies:composteddirt`). Plus racks.
2. Tags: none read.
3. Positional: flowers grow in the cell ABOVE each composted dirt, and ANY non-air block there is treated as a flower to mine: `MC/core/entity/ai/workers/production/agriculture/EntityAIWorkFlorist.java:233-235` `if (!this.world.isEmptyBlock(pos.above())) { return pos.above(); }` then `:179` `this.mineBlock(this.harvestPosition)`. So the cell above every composted dirt must be AIR in the blueprint (no slab, lantern or glass over the beds). Reached with `walkToWorkPos` (`:142, 175`). None registered = blocking `"com.minecolonies.coremod.florist.noplantground"` (`:87-93`). No code limit on the number of beds.
4. Official medians (5 files/level): composted dirt 4/8/12/16/20 (min = max for L1..L4), racks 0/2/4/4/4.
5. Minimum L1: hut + 4 `minecolonies:composted_dirt` with air above and a path beside them. L5: 20.

#### Herders: shepherd, cowboy, swineherder, chickenherder, rabbithutch

| type | hut block | class | worker module (`BuildingModules.java` line) | animal predicate + breeding item (path:line) |
|---|---|---|---|---|
| shepherd | `minecolonies:blockhutshepherd` | `BuildingShepherd` | `:338` | `a -> a instanceof Sheep, new ItemStorage(Items.WHEAT, 2)` (`MC/core/colony/buildings/workerbuildings/BuildingShepherd.java:58`) |
| cowboy | `minecolonies:blockhutcowboy` | `BuildingCowboy` | `:277` | `a -> a instanceof Cow \|\| a instanceof Goat, new ItemStorage(Items.WHEAT, 2)` (`MC/core/colony/buildings/workerbuildings/BuildingCowboy.java:82`) |
| swineherder | `minecolonies:blockhutswineherder` | `BuildingSwineHerder` | `:354` | `a -> a instanceof Pig, new ItemStorage(Items.CARROT, 2)` (`MC/core/colony/buildings/modules/BuildingModules.java:361`) |
| chickenherder | `minecolonies:blockhutchickenherder` | `BuildingChickenHerder` | `:266` | `a -> a instanceof Chicken, new ItemStorage(Items.WHEAT_SEEDS, 2)` (`MC/core/colony/buildings/workerbuildings/BuildingChickenHerder.java:36`) |
| rabbithutch | `minecolonies:blockhutrabbithutch` | `BuildingRabbitHutch` | `:325` | `a -> a instanceof Rabbit, new ItemStorage(Items.CARROT, 2)` (`BuildingModules.java:333`) |

Modules: `<X>_WORK`, `<X>_HERDING`, `<X>_SETTINGS` (chicken: `SETTINGS_BREEDING`), MIN_STOCK, STATS.

1. Registered: racks only (no overrides). 2. Tags: none read.
3. Positional: the herder only sees animals whose position is inside the blueprint box: `MC/core/entity/ai/workers/production/herders/AbstractEntityAIHerder.java:364-365` `return WorldUtil.getEntitiesWithinBuilding(this.world, Animal.class, this.building, predicate);` and `MC/api/util/WorldUtil.java:140-150` builds the `AABB` from `building.getCorners()` (corner to corner, all Y of the box). The pen therefore has to lie INSIDE the schematic bounds and be closed (fences/walls + gate) so animals stay in. Nothing in the herder code spawns animals (grep `spawn|addFreshEntity` in `MC/core/entity/ai/workers/production/herders/` = no hit) and official blueprints contain no animal entities (only item frames): the player brings the first pair. Target herd size `level * 2` (`AbstractEntityAIHerder.java:368-369, 407`), above which the herder butchers. Citizens path through fence gates and doors (`MC/core/entity/pathfinding/pathjobs/AbstractPathJob.java:901-902`, `MC/core/entity/pathfinding/PathingOptions.java:22` `private boolean enterGates = true;`). The herder walks to each animal (`AbstractEntityAIHerder.java:376-377` `walkToPos(this.worker, animal.blockPosition(), 2, true)`), so the pen interior must be walkable.
4. Official racks medians L1..L5: shepherd 0/1/1.5/2.5/2.5, cowboy 0/1/1/2/2, swineherder 0/0.5/2/2/3, chickenherder 0/0.5/1.5/2/2.5, rabbithutch 0/1/1/2/3 (6, 6, 6, 6, 5 files/level).
5. Minimum L1: hut + a fenced pen with a gate, entirely inside the blueprint box, roomy enough for 2+ animals. L5: same pen sized for 10+ animals.

#### beekeeper (`minecolonies:blockhutbeekeeper`, `BuildingBeekeeper`)

Modules: BEEKEEPER_WORK (`:243`), BEEKEEPER_TOOL, BEEKEEPER_HERDING, BEEKEEPER_SETTINGS, ITEMLIST_FLOWER, MIN_STOCK, STATS.

1. Registered from the structure: racks only. Hives are NOT taken from the blueprint: the only caller of `addHive` is the scepter item (`MC/core/items/ItemScepterBeekeeper.java:41-52`: the player right-clicks a `BeehiveBlock`, `if (positions.size() < building.getMaximumHives()) { ... building.addHive(pos);`).
2. Tags: none read.
3. Positional: hive cap `MC/core/colony/buildings/workerbuildings/BuildingBeekeeper.java:122-123` `return (int)Math.pow(2.0, (double)(this.getBuildingLevel() - 1));` = 1/2/4/8/16. No hive assigned = blocking `"entity.beekeeper.messagenohives"` (`MC/core/entity/ai/workers/production/agriculture/EntityAIWorkBeekeeper.java:127-130`). A hive must be in the vanilla `minecraft:beehives` tag (`:202`).
4. Official medians (5 files/level): beehives in the blueprint 1/2/3/4/5 (max 16 at L5), racks 0/2/2/2/4.
5. Minimum L1: hut + 1 `minecraft:beehive` (the player still has to link it with the beekeeper scepter). L5: up to 16 hives.

#### fisherman (`minecolonies:blockhutfisherman`, `BuildingFisherman`)

Modules: FISHER_WORK (`:320`), MIN_STOCK, STATS.

1. Registered: racks only. 2. Tags: none read. Official files carry `fishing` (163 tags) and `fishingw` (15): no reader found (grep for the literals): dead.
3. Positional: the fisherman path-searches for water himself, range 150 for a new pond and 50 as fallback (`MC/core/entity/ai/workers/production/agriculture/EntityAIWorkFisherman.java:251, 242`), and complains `"entity.fisherman.messagewatertoofar"` when none is found (`:237`). A pond = water with empty collision in the 5x5 around the tested block, checked up to 2 deep (`MC/api/util/Pond.java:16-17, 22-26, 53`); a non-source cell makes it `SUBOPTIMAL` (`:54-57`) and triggers `"entity.fisherman.messagesuboptimalpond"` (`EntityAIWorkFisherman.java:150-156`); any non-water cell makes it `INVALID`. Water does not have to be inside the blueprint.
4. Official (8 files/level): racks 0/0.5/1/2/2.
5. Minimum L1: hut near (or containing) at least 5x5x2 of source water reachable on foot. L5: same.

#### lumberjack (`minecolonies:blockhutlumberjack`, `BuildingLumberjack`)

Modules: FORESTER_WORK (`:612`), FORESTER_CRAFT, FORESTER_SETTINGS, FORESTER_TOOL, ITEMLIST_SAPLING, CRAFT_TASK_VIEW, MIN_STOCK, STATS.

1. Registered: racks only. 2. Tags: `work` optional (G6).
3. Positional: trees are searched around the worker, 50 blocks, widened by 5 up to 150 (`MC/core/entity/ai/workers/production/EntityAIWorkLumberjack.java:64-66, 231, 247-251`), or inside a player-set restriction box (`:214-215`). A tree standing inside ANY building's box is never cut: `MC/core/entity/ai/workers/util/Tree.java:573-576` `for (IBuilding building : colony.getServerBuildingManager().getBuildings().values()) { if (building.isInBuilding(pos)) { return false; } }`. So decorative trees inside a blueprint are safe, and a lumberjack blueprint cannot contain its own tree farm.
4. Official (6 files/level): racks 0/1.5/2/2/2.
5. Minimum L1..L5: hut only, placed near trees.

### 4.5 Mining, quarries, nether

#### miner (`minecolonies:blockhutminer`, `BuildingMiner`, max level 5)

Modules: MINER_WORK (`MC/core/colony/buildings/modules/BuildingModules.java:642`, 1 miner), QUARRIER_WORK (`:665`, 1 quarrier who works at a quarry building), MINER_CRAFT, MINER_LEVELS, MINER_SETTINGS, MINER_GUARD_ASSIGN, BUILDING_RESOURCES, MIN_STOCK, STATS.

1. Registered: racks only (no override).
2. Tags `cobble` and `ladder`, exactly one each: `MC/core/colony/buildings/workerbuildings/BuildingMiner.java:153-158`
   ```java
   Map<String, Set<BlockPos>> map = this.getTileEntity().getWorldTagNamePosMap();
   Set<BlockPos> cobblePos = map.getOrDefault("cobble", new HashSet<>());
   Set<BlockPos> ladderPos = map.getOrDefault("ladder", new HashSet<>());
   if (!cobblePos.isEmpty() && !ladderPos.isEmpty()) { this.cobbleLocation = cobblePos.iterator().next(); this.ladderLocation = ladderPos.iterator().next(); }
   ```
   Either missing = `MC/core/entity/ai/workers/production/EntityAIStructureMiner.java:126, 137-141` blocking interaction `"entity.miner.invalidmineshaft"`; the miner never digs. With more than one of a tag the pick is `iterator().next()` of a `HashSet` (arbitrary): use exactly one.
   - `ladder` = a cell that really holds a ladder block. The lowest ladder is found by walking down while the block is a ladder: `MC/core/util/WorkerUtil.java:201-202` `return world.getBlockState(pos).getBlock().isLadder(...) ? getLastLadder(pos.below(), world) : pos.getY() + 1;`. New ladders copy the state of the lowest existing ladder (`EntityAIStructureMiner.java:397-399` `BlockState metadata = this.getBlockState(safeStand); ... this.setBlockFromInventory(nextLadder, Blocks.LADDER, metadata);`), so its `facing` must be correct.
   - `cobble` = the block the ladder hangs on, horizontally adjacent to the ladder at the same Y. The miner continues this column downward with cobblestone (`:398` `this.setBlockFromInventory(nextCobble, this.getLadderBackFillBlock());`, `:296-297` cobblestone, netherrack in the nether).
3. Positional: the direction `ladder - cobble` must be a horizontal unit vector; it fixes where the shaft opens and how shaft blueprints are rotated.
   - `BuildingMiner.java:189-197` `BlockPos vector = buildingMiner.getLadderLocation().subtract(buildingMiner.getCobbleLocation()); if (vector.getX() == 1) { return RotationMirror.R90; } else if (vector.getZ() == 1) { return RotationMirror.R180; } else if (vector.getX() == -1) { return RotationMirror.R270; } else { return vector.getZ() == -1 ? RotationMirror.NONE : RotationMirror.NONE; }` (vector = ladder minus cobble). Any other vector also gives `NONE` (wrong shaft, no error).
   - The shaft is dug in a 7x7 column centred 3 blocks from the ladder in that direction: `EntityAIStructureMiner.java:435-436, 451-454` `int xOffset = 3 * vector.getX(); int zOffset = 3 * vector.getZ(); ... for (int x = 3 + xOffset; x >= -3 + xOffset; x--) { for (int zx = -3 + zOffset; zx <= 3 + zOffset; zx++) { ... new BlockPos(ladderPos.getX() + x, lastLadder, ladderPos.getZ() + zx)` (`SHAFT_RADIUS = 3`, `:81`). An 11x11 layer below is secured first (`:369-371`). The ladder is on the edge of the 7x7, the cobble column just outside it.
   - Mine levels are separate blueprints built by the miner under the hut: `:500-501` `BuildingMiner.initStructure(null, new BlockPos(ladderPos.getX() + xOffset, lastLadder + 1, ladderPos.getZ() + zOffset), ...)` with `BuildingMiner.java:168, 175` `style = MineNode.NodeType.SHAFT.getSchematicName(); ... new WorkOrderMiner(structurePack, style + ".blueprint", style, rotMir, structurePos, ...)`. The pack must contain (`MC/core/entity/ai/workers/util/MineNode.java:203-212`) `infrastructure/mineshafts/minermainshaft`, `minerx2top`, `minerx4`, `minerx2right`, `minerx2left`, `minerx3leftright`, `minerx3topleft`, `minerx3topright` (`.blueprint`), in the SAME pack as the hut. Their geometry is fixed by the node grid (`MineNode.java:23` `DISTANCE_TO_NEXT_NODE = 7`, `EntityAIStructureMiner.java:79, 81` `NODE_DISTANCE = 7`, `SHAFT_RADIUS = 3`) and is identical in all five official packs: `minermainshaft` 9x4x9 with the anchor at (4,0,4), the seven node files 7x5x7 with the anchor at (3,0,3), i.e. the centre of the bottom layer. The anchor block is arbitrary there (air, cobblestone, a panel, or `structurize:blocktagsubstitution` tagged `invisible`); these files need no hut block.
   - Depth: `BuildingMiner.java:38, 112-120` `private static final List<Integer> MINING_LEVELS = ImmutableList.copyOf(new Integer[]{48, 16, -16, -100});` ... `int buildingY = this.getLadderLocation().getY() - 5; ... for (Integer miningLevel : MINING_LEVELS) { if (miningLevel < buildingY) { yLevel = miningLevel; buildingLevels--; }`; each hut level unlocks the next of those Y values below `ladder.getY() - 5`.
   - The ladder and cobble positions are cached on first read (`BuildingMiner.java:136-141`), so keep both tags at the same relative position in all five levels. Official packs do: e.g. medievaloak `fundamentals/miner1..5` cobble (0,-4,-8), ladder (0,-4,-7) at every level.
4. Official (7 files/level): `cobble` 1 and `ladder` 1 in 7/7 files at every level; racks 1/1/3/4/6. Spot check medievaloak `fundamentals/miner1` (17x20x18, hut at blueprint y=6): ladder column `minecraft:ladder[facing=south]` at blueprint y=2..0 (the tag is on the TOP ladder, the column runs to the bottom layer of the blueprint), `minecraft:cobblestone` column beside it at z-1 for y=4..0, air at y=3..4 above the top ladder and `structurize:blocksolidsubstitution` at y=5.
5. Minimum L1: hut + a pit with at least 1 ladder block on a cobblestone back block, both tagged, with the 7x7 column in front of the ladder (0..6 blocks along `ladder - cobble`, 3 to each side) left free of anything the blueprint needs, + the eight mineshaft blueprints in the pack. L5: same tags at the same offsets (more racks).

#### simplequarry / mediumquarry (`minecolonies:simplequarry`, `minecolonies:mediumquarry`, `DefaultBuildingInstance`, max level 1)

Modules: SIMPLE_QUARRY = `new QuarryModule(32)` (`BuildingModules.java:669`), MEDIUM_QUARRY = `new QuarryModule(64)` (`:672`); 1 quarrier per quarry (`MC/core/colony/buildings/modules/QuarryModule.java:120-121`), who must belong to a miner hut (`MC/core/colony/jobs/JobQuarrier.java:41-42`: any building whose type path contains `quarry` and has him assigned). `largequarry` has a block class but is not registered as a building.

1. Registered: racks. 2. Tags: optional `shaft=<name>` on the hut position (0,0,0) to name the shaft blueprint (`MC/core/entity/ai/workers/production/EntityAIQuarrier.java:137-145`).
3. Positional: the quarrier "builds" a second blueprint under the quarry: `EntityAIQuarrier.java:111-118` `new WorkOrderMiner(quarry.getStructurePack(), shaft.getA(), shaft.getB(), quarry.getRotationMirror(), quarry.getPosition().below(2), false, this.building.getPosition())`, path `:132-134` `path = quarry.getBlueprintPath().replace('\\', '/').replace("1.blueprint", "shaft1.blueprint"); if (!path.endsWith("shaft1.blueprint")) { path = path.replace(".blueprint", "shaft.blueprint"); }`. So `<folder>/simplequarry1.blueprint` needs `<folder>/simplequarryshaft1.blueprint` beside it, whose ANCHOR ends up 2 below the quarry hut block, same rotation. Missing file = `:175-181` warning "Couldn't find structure with name: ..." and the job is cancelled. `QuarryModule.getAdditionalCorners()` returns `new Tuple(new BlockPos(0, this.height, 0), new BlockPos(0, 0, 0))` (`QuarryModule.java:156-157`), added to the corners in `MC/core/colony/buildings/AbstractSchematicProvider.java:347-350`; this is its only use (grep). `getCorners()` returns `(lowerCorner, higherCorner)` (`AbstractSchematicProvider.java:164-166, 178`), so the literal effect is that the LOWER Y bound of `isInBuilding` moves up by 32 / 64 (`:355` `positionVec.getY() >= cornerA.getY() - 1`). A quarry blueprint lower than that (all official ones are 7 to 21 high) then has no position that passes the test: `isInBuilding` is false everywhere for a quarry. Whether that is the intent (the interface name `IAltersBuildingFootprint` suggests the box was meant to cover the pit) is UNKNOWN; a blueprint cannot influence it.
4. Official (4 packs, level 1 only): quarry in `infrastructure/mineshafts/`, hut at blueprint y=1; shaft file has the same X/Z size and the same X/Z anchor, anchor on its TOP layer, anchor block `structurize:blocktagsubstitution` tagged `invisible` (fortress: `simplequarry1` 18x12x25 anchor (9,1,18), `simplequarryshaft1` 18x25x25 anchor (9,24,18); `mediumquarry1` 34x16x42, shaft 34x56x42). Shaft content: `blocksubstitution` (keep), `air` (dig), `blocksolidsubstitution`. Racks: simple 1.5, medium 6.
5. Minimum: quarry blueprint (hut + a rack or two) + a shaft blueprint of mostly air with the anchor on the top layer at the same X/Z as the hut.

#### netherworker (`minecolonies:blockhutnetherworker`, `BuildingNetherWorker`, max level 5)

Modules: NETHERWORKER_WORK (`BuildingModules.java:805`, 1 worker), NETHERWORKER_CRAFT, NETHERWORKER_EXPEDITION, NETHERWORKER_SETTINGS, NETHERMINER_MENU, CRAFT_TASK_VIEW, MIN_STOCK, STATS.

1. Registered: racks only.
2. Tag `portal` (exactly 1 used): `MC/core/colony/buildings/workerbuildings/BuildingNetherWorker.java:186-187` `BlockPos portalLocation = this.getFirstLocationFromTag("portal"); return portalLocation != null ? portalLocation.above() : null;`. The tagged block is the bottom frame block; the cell ABOVE it is the portal interior the worker ignites. Missing = `MC/core/entity/ai/workers/production/EntityAIWorkNether.java:202-205` `Log.getLogger().warn("--- Missing Portal Tag In Nether Worker Building! Aborting Operation! ---"); ... return AIWorkerState.IDLE;` (no trips, no chat message).
   Tag `vault`: present in 5/5 official files, but no code reads it (grep for the literal `"vault"` in `MC/`: no hit). `work` optional.
3. Positional: `EntityAIWorkNether.java:495-507` `walkToWorkPos(portal)`, then `Optional<PortalShape> ps = PortalShape.findPortalShape(this.world, portal, p -> p.isValid(), Axis.X); if (!ps.isPresent()) { return AIWorkerState.IDLE; } if (!block.is(Blocks.NETHER_PORTAL)) { this.useFlintAndSteel(); ps.get().createPortalBlocks(); return AIWorkerState.NETHER_LEAVE; }`. The cell above the tag must be inside a complete, valid portal frame with an empty interior, and reachable (a standable cell next to it). No valid frame = silent IDLE. Vanilla side, read with `javap -c` (bytecode, not decompiled source): `PortalShape.findPortalShape` builds the shape for the given axis and, when the predicate fails, for the other axis (`/tmp/claude-0/s/443615287592/scratchpad/lab/srv/libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar`, `net.minecraft.world.level.portal.PortalShape`), so the frame may face either way; `isValid()` = `bottomLeft != null && width >= 2 && width <= 21 && height >= 3 && height <= 21` (interior size); interior cells must be air, `#minecraft:fire` or portal (`isEmpty`); the frame test is `IBlockStateExtension::isPortalFrame` in the NeoForge-patched class (`/tmp/claude-0/s/443615287592/scratchpad/lab/srv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar`), whose default is `state.is(Blocks.OBSIDIAN)` (`IBlockExtension.isPortalFrame` in `/tmp/claude-0/s/443615287592/scratchpad/lab/srv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar`): plain `minecraft:obsidian` only. Frame corners: the official colonial and original frames have none (10 obsidian); the vanilla corner rule itself was not read. The portal is closed again by setting that cell to air (`:524`).
4. Official (5 files/level, folder `mystic/`): `portal` 1 and `vault` 1 in 5/5; obsidian in L1 = 10, 10, 12, 16, 24 (10 = the minimal 4x5 frame without corners); no `minecraft:nether_portal` block in any blueprint; racks 0/2/4/4/5.
5. Minimum L1: hut + an obsidian frame (2x3 interior, 10 obsidian) with the `portal` tag on a bottom frame block under an interior cell, floor in front of it. L5: same.

### 4.6 Storage, logistics, construction

#### warehouse (`minecolonies:blockhutwarehouse`, `BuildingWareHouse`, max level 5)

Modules: WAREHOUSE_COURIERS, WAREHOUSE_OPTIONS, MIN_STOCK, WAREHOUSE_REQUEST_QUEUE. Hut block entity is `minecolonies:warehouse` (`TileEntityWareHouse`), not `minecolonies:colonybuilding`: `MC/core/blocks/huts/BlockHutWareHouse.java:24-25`, `MC/apiimp/initializer/TileEntityInitializer.java:50`; the building needs it (`MC/core/colony/buildings/workerbuildings/BuildingWareHouse.java:70-72` `return !(entity instanceof TileEntityWareHouse) ? null : ...`).

1. Registered blocks, `BuildingWareHouse.java:86-98`
   ```java
   if (block instanceof BlockMinecoloniesRack) {
      BlockEntity entity = world.getBlockEntity(pos);
      if (entity instanceof TileEntityRack) {
         ((AbstractTileEntityRack)entity).setInWarehouse(true);
         while (((TileEntityRack)entity).getUpgradeSize() < this.getFirstModuleOccurance(WarehouseModule.class).getStorageUpgrade()) { ((TileEntityRack)entity).upgradeRackSize(); }
      }
   }
   super.registerBlockPosition(block, pos, world);
   ```
   Only `minecolonies:blockminecoloniesrack` is warehouse storage (G1); vanilla chests and barrels are ignored. Capacity = number of racks x rack size.
2. Tags: none read.
3. Positional:
   - Couriers must be able to get within 4 blocks (straight line) of EVERY rack: a delivery starts at the rack that holds the item (`MC/core/tileentities/TileEntityWareHouse.java:89-96` `for (BlockPos pos : this.getBuilding().getContainers()) { ... found.add(new Tuple<>(stack, pos));`, `MC/core/colony/requestsystem/resolvers/core/AbstractWarehouseRequestResolver.java:211-214` `ILocation itemStackLocation = ...getNewInstance(TypeConstants.ILOCATION, tuple.getB(), ...); Delivery delivery = new Delivery(itemStackLocation, ...`) and the courier does `MC/core/entity/ai/workers/service/EntityAIWorkDeliveryman.java:335` `} else if (!this.walkToSafePos(location.getInDimensionLocation())) { return AIWorkerState.PREPARE_DELIVERY; }` with `MC/core/entity/ai/workers/AbstractEntityAIBasic.java:454-455` `return EntityNavigationUtils.walkToPos(this.worker, pos, 4, true);` and arrival test `MC/core/entity/pathfinding/navigation/EntityNavigationUtils.java:79` `BlockPosUtil.dist(entity.blockPosition(), desiredPosition) <= (double)distToDesired`. A rack more than 4 blocks from any standable cell stalls deliveries from it. Dropping off is done at the hut block (`EntityAIWorkDeliveryman.java:170-174` `walkToBuilding(warehouse)` then `dumpInventoryIntoWareHouse`).
   - Couriers per warehouse `MC/core/colony/buildings/modules/CourierAssignmentModule.java:76-77` `return this.building.getBuildingLevel() * 2;`.
   - Storage upgrade (rack size) is bought in the GUI, max 3 (`BuildingWareHouse.java:38, 131-139`), independent of the blueprint. Sorting from level 3 (`:151-152`).
   - Rack blockstate, NBT and double racks: section 3a.
4. Official medians (8 files/level): racks 24/32/79.5/88/92 (min-max 4-41, 16-82, 30-120, 54-158, 82-226). Colonial `warehouse1..5` also embeds 2/4/6/8/10 `minecolonies:blockhutdeliveryman` child huts (= the courier limit), original `warehousealt` 1/3/5.
5. Minimum L1: hut (with the `minecolonies:warehouse` block entity) + racks, each within 4 blocks of a walkable cell (official minimum 4, median 24). L5: about 90 racks.

#### deliveryman = courier (`minecolonies:blockhutdeliveryman`, `BuildingDeliveryman`, max level 5)

Modules: COURIER_WORK (`MC/core/colony/buildings/modules/BuildingModules.java:532`, `b -> 1`), COURIER_TASK_VIEW, STATS.

1. Registered: racks only. 2. Tags: none read. 3. Positional: none; the courier only walks to other buildings' hut blocks and to warehouse racks (`EntityAIWorkDeliveryman.java:99, 170, 205, 335, 396`).
4. Official (7 files/level): racks 0 at every level; vanilla chests 0/1/2/3/3 (decoration). Smallest official file: colonial `craftsmanship/storage/courier1`, 4x7x2 blocks.
5. Minimum L1..L5: hut only.

#### builder (`minecolonies:blockhutbuilder`, `BuildingBuilder`, max level 5)

Modules: BUILDER_WORK (`:569`, 1 builder), BUILDER_CRAFT, BUILDING_RESOURCES, BUILDER_SETTINGS, WORKORDER_VIEW, MIN_STOCK, STATS.

1. Registered: racks only (`MC/core/colony/buildings/workerbuildings/BuildingBuilder.java` has no `registerBlockPosition` and no tag read; grep). 2. Tags: none. 3. Positional: none.
   Level rule that matters to a pack author: a builder can build a work order when `MC/core/colony/workorders/WorkOrderBuilding.java:126` `return builderLevel >= this.getTargetLevel() || builderLevel == 5 || builderLocation.equals(this.getLocation());`, and upgrades its own hut one level at a time (`BuildingBuilder.java:133` `return this.getBuildingLevel() + 1 == newLevel;`). So `builder1..5` must all exist for the pack to reach level 5 buildings.
4. Official (7 files/level): racks 1/4/6/8/8.
5. Minimum L1: hut (+ 1 rack). L5: hut + about 8 racks (materials for large builds).

---

## 5. Official statistics per type and level

Source: every blueprint of the five official packs whose anchor block is a hut (`anchor_block` in the pickle); level = trailing digit of the file name; all files of one type and level are pooled across packs and variants (`alt...`, `...alt`). Values are MEDIANS for L1/L2/L3/L4/L5 (tavern and gatehouse: L1/L2/L3; quarries: one level).

Legend:

- `-` = the block does not occur in any official file of that type at any level.
- beds = bed blocks / 2 (head + foot). racks = `minecolonies:blockminecoloniesrack`. furnace = `minecraft:furnace`.
- chests = `minecraft:chest` + `trapped_chest` + `barrel` (decoration: never building storage). blast/smoker = `minecraft:blast_furnace` + `smoker` (no building registers them). bookshelf = `minecraft:bookshelf`. hay = `minecraft:hay_block`. carved_pumpkin includes jack o'lantern. beehive includes bee nests. leaves = any `*_leaves`. carpet = `minecraft:*_carpet` without moss carpet. water = `minecraft:water` cells of any level (waterlogged blocks not counted). obsidian includes crying obsidian. compost_barrel = `minecolonies:barrel_block`. named_grave = `minecolonies:blockminecoloniesnamedgrave`. barrackstower_huts = `minecolonies:blockhutbarrackstower`. ench_table = `minecraft:enchanting_table`. ladder, target, glowstone, soul_sand, brewing_stand, crafting_table = the vanilla block of that name. `tag x` = number of tags named x.
- No row: stable (no official blueprint in these packs), postbox and stash (single blocks without a blueprint).
- The same counts with min-max per level were written to the working file `/tmp/claude-0/s/443615287592/scratchpad/r2work/stats.txt` (scratch, not part of the deliverable).

| type | files per level | racks | beds | furnace | every other counted block or tag with a non-zero median (L1/../Ln) | median size L1 (x,y,z) |
|---|---|---|---|---|---|---|
| alchemist | 4 | 1/2/3/3.5/3.5 | - | - | brewing_stand 1/2/3/4/5; soul_sand 0/4/7/9/11; leaves 61/74/92/99/111; ladder 0/4/5/8/8; tag `groundlevel` 1/1/1/1/1 | 19.5x23x16.5 |
| archery | 7 | 0/0/0/0/0 | 1/2/3/4/5 | 0/0/0/0/0 | chests 0/1/1/3/6; hay 0/0/4/5/9; target 1/2/3/4/5; glowstone 1/2/3/4/5; leaves 0/0/0/11/25; carpet 0/2/3/4/4; ladder 0/0/0/6/7 | 23x17x17 |
| baker | 8 | 0/2/2.5/3.5/4 | 0/0/0/0/0 | 1/2/3/4/5 | hay 0/1.5/2/2/2 | 14x17x13 |
| barracks | 7 | 0/0/0/0/0 | 0/0/0/0/0 | 0/0/0/0/0 | bookshelf 0/0/0/0/3; hay 0/0/2/0/0; carved_pumpkin 0/0/1/1/1; carpet 0/0/0/0/2; barrackstower_huts 1/2/3/4/4; ladder 0/8/12/20/20; crafting_table 0/0/0/0/1 | 26x21x25 |
| barrackstower | 7 | 0/0/0/0/0 | 1/2/3/4/5 | - | barrackstower_huts 1/1/1/1/1; ladder 3/5/7/6/6 | 6x5x6 |
| beekeeper | 5 | 0/2/2/2/4 | - | - | beehive 1/2/3/4/5; crafting_table 0/0/0/1/1 | 16x14x14 |
| blacksmith | 6 | 0/1/2.5/3/3 | 0/0/0/0/0 | 0/0/0/0/0 | chests 0/0.5/0/0/1; hay 0/0/0/0/0.5; water 0/0/0.5/0/0; ladder 0/0/0/0/2; crafting_table 1/1.5/1/1/2.5 | 21x17.5x17 |
| builder | 7 | 1/4/6/8/8 | - | 0/0/0/0/0 | soul_sand 0/0/0/1/2; crafting_table 1/1/1/1/1 | 16x20x14 |
| chickenherder | 6 | 0/0.5/1.5/2/2.5 | - | 0/0/0/0/0 | chests 0/0/0/1/1.5; hay 0/0.5/2.5/2.5/7; crafting_table 0/0.5/1/1/1 | 17x15.5x13 |
| combatacademy | 6 | 0/0/0.5/0.5/1 | 1/2/3/4/5 | 0.5/0/0/0/0 | chests 0/0/1.5/3/4.5; hay 1/2/3/4/5.5; carved_pumpkin 1/2/3/4/5; ladder 0/0/1.5/3/3; crafting_table 0/0/1/1/2 | 22x17x20 |
| composter | 5 | 0/1/2/2/2 | - | - | compost_barrel 1/2/3/4/5; composted_dirt 0/0/4/4/5 | 16x14x16 |
| concretemixer | 5 | 2/2/2/4/6 | - | 0/0/0/0/0 | water 18/18/13/12/12; ladder 0/0/3/0/0; crafting_table 0/0/0/1/1 | 15x15x13 |
| cook | 6 | 0/1.5/3/3/5.5 | 0/0/0/0/0 | 1/2/3/4/5 | chests 0/0/0/3/3.5; hay 0/0/0.5/0.5/0.5; leaves 0/0/0/0/0.5; carpet 0/0/0/0/28.5; crafting_table 0.5/0.5/0.5/0.5/0.5; tag `sit` 5.5/10.5/16.5/24/26; tag `groundlevel` 0.5/0.5/0.5/0.5/0.5 | 17x16.5x17.5 |
| cowboy | 6 | 0/1/1/2/2 | - | 0/0/0/0/0 | chests 0/1/1.5/1.5/2; hay 1/1/5/8.5/10; water 0/1/2.5/0/0; ladder 0/0/0/3.5/1.5 | 17.5x15x16.5 |
| crusher | 5 | 0/1/2/3/6 | - | - | ladder 0/0/0/7/7; crafting_table 0/1/1/1/1 | 16x15x14 |
| deliveryman | 7 | 0/0/0/0/0 | 0/0/0/0/0 | 0/0/0/0/0 | chests 0/1/2/3/3; bookshelf 0/0/0/0/2; carpet 0/0/0/0/2; crafting_table 0/0/1/1/1 | 12x14x9 |
| dyer | 5 | 1/2/2/4/4 | - | 1/1/1/1/1 | carpet 0/0/0/3/6; water 4/4/4/4/8; crafting_table 1/1/1/1/1 | 14x15x19 |
| enchanter | 5 | 0/0/2/2/3 | 0/0/0/0/0 | 0/0/0/0/0 | chests 0/2/0/0/0; bookshelf 8/16/39/54/60; hay 0/0/0/1/1; glowstone 0/0/0/4/0; soul_sand 0/0/0/3/3; leaves 0/0/0/74/116; ench_table 0/0/0/0/1; carpet 0/0/33/33/33 | 16x37x25 |
| farmer | 6 | 0/2/4/4.5/4.5 | 0/0/0/0/0 | 0/0/0/0/0 | chests 0/0/0/1.5/2; hay 3.5/9.5/13/26.5/32.5; carved_pumpkin 0/0/0.5/0.5/1.5; leaves 0/0/0/0/1; ladder 0/0/2.5/2.5/5; crafting_table 0/1/1/1/1 | 17.5x16x19 |
| fisherman | 8 | 0/0.5/1/2/2 | - | - | chests 0/0.5/1/1.5/1.5; water 71.5/74/74/73.5/73.5; ladder 0/0/0.5/2/2.5; crafting_table 0/0.5/0.5/0/0; tag `fishing` 1/1/1/0.5/0.5; tag `groundlevel` 0/0/0/0.5/0.5 | 16x15.5x16 |
| fletcher | 6 | 0.5/1/4/4/4 | - | - | chests 1.5/3/4/6/11.5; target 0/0/0/0.5/1; ladder 0/0/2/2/4.5; crafting_table 0/1/1/1/1; tag `groundlevel` 0.5/0.5/0.5/0.5/0.5 | 12.5x14.5x15.5 |
| florist | 5 | 0/2/4/4/4 | - | - | leaves 0/0/2/8/23; carpet 0/0/0/0/4; composted_dirt 4/8/12/16/20 | 16x16x18 |
| gatehouse | 5 | 0/0/0 | 2/2/2 | - | chests 3/3/3; ladder 9/8/10; tag `gate` 1/3/3; tag `knight` 2/2/2; tag `archer` 2/2/2; tag `groundlevel` 1/1/1 | 19x19x8 |
| glassblower | 5 | 0/0/2/2/2 | - | 1/2/3/4/5 | hay 0/1/1/1/1; crafting_table 0/0/1/1/1 | 16x15x15 |
| graveyard | 5 | 0/1/2/2/4 | - | - | named_grave 9/18/31/38/50 | 21x17x21 |
| guardtower | 11 | 0/0/0/0/0 | 1/1/1/1/1 | - | chests 0/0/0/1/1; ladder 0/6/7/8/8 | 9x19x9 |
| hospital | 6 | 1/2/2/2.5/2.5 | 1/2/3/4/5 | 0/0/0/0/0 | chests 0/0/0/1.5/1.5; bookshelf 0/0/0.5/2.5/3; carpet 0/0/0/9/16 | 16.5x18.5x16 |
| kitchen | 5 | 1/2/3/4/4 | 0/0/0/0/0 | 1/2/3/4/5 | chests 2/4/4/4/4; blast/smoker 0/0/0/0/1; crafting_table 1/1/1/1/1; tag `groundlevel` 1/1/1/1/1 | 16x16x13 |
| library | 7 | - | 0/0/0/0/0 | 0/0/0/0/0 | bookshelf 12/17/37/87/106; glowstone 0/0/0/2/0; leaves 0/0/0/0/6; carpet 0/0/3/10/14; tag `sit` 2/4/4/4/4 | 20x21x21 |
| lumberjack | 6 | 0/1.5/2/2/2 | - | 0/0/0/0/0 | chests 0/0/0/1/1.5; leaves 0/0/0/0/1; ladder 0/0/2/4/4; crafting_table 0.5/1/1/1/1 | 13x13.5x14.5 |
| mechanic | 5 | 1/2/3/4/4 | - | - | chests 1/1/0/0/0; ladder 0/2/6/6/6; crafting_table 1/1/1/1/1 | 16x16x16 |
| mediumquarry | 4 | 6 | - | 0 | blast/smoker 0.5; ladder 1 | 34x19x41.5 |
| miner | 7 | 1/1/3/4/6 | 0/0/0/0/0 | 0/0/0/0/0 | chests 0/0/0/0/1; ladder 6/6/9/9/9; crafting_table 0/1/1/1/1; tag `ladder` 1/1/1/1/1; tag `cobble` 1/1/1/1/1; tag `groundlevel` 1/1/1/1/1 | 16x20x18 |
| mysticalsite | 6 | - | 0/0/0/0/0 | - | tag `groundlevel` 0/0.5/0.5/0.5/0.5 | 16.5x19x16.5 |
| netherworker | 5 | 0/2/4/4/5 | - | 0/0/0/0/0 | blast/smoker 0/1/1/1/1; glowstone 0/0/1/1/2; soul_sand 0/0/0/2/2; obsidian 12/18/18/21/24; tag `vault` 1/1/1/1/1; tag `portal` 1/1/1/1/1; tag `groundlevel` 1/1/1/1/1 | 17x20x17 |
| plantation | 5 | 1/2/2/2/2 | - | - | chests 0/1/2/4/7; leaves 0/0/0/0/16; water 0/0/0/0/1; ladder 0/0/5/5/5; crafting_table 1/1/1/2/2; tag `sugar` 6/10/12/16/20; tag `bamboo` 4/8/12/16/20; tag `cactus` 4/8/12/16/20 | 22x16x21 |
| rabbithutch | 5 | 0/1/1/2/3 | - | - | chests 0/0/0/2/5; hay 0/0/0/6/6; ladder 0/0/3/3/3; crafting_table 0/0/1/1/1 | 16x14x13 |
| residence | 14 | 0/0/0/0/0 | 1/2/3/4/5 | 1/1/1/1/1 | chests 2/4/5.5/7/7.5; bookshelf 0/0/0/1.5/2.5; carpet 0/0/2/9.5/12; crafting_table 0/1/1/1/1; tag `groundlevel` 1/1/1/1/1 | 14x17x15 |
| sawmill | 6 | 0/0.5/1.5/2/4 | - | 0/0/0/0/0 | ladder 0/0/1/4.5/4.5; crafting_table 1/2/2.5/3/3 | 16.5x15x16.5 |
| school | 6 | 0/0/0/0/0 | - | 0/0.5/0/0/0 | chests 0/0.5/2/2/2; bookshelf 3/4.5/9.5/11.5/13.5; carpet 4/6/9/11.5/14.5; crafting_table 0/0.5/0.5/0.5/0.5 | 14x15.5x18.5 |
| shepherd | 6 | 0/1/1.5/2.5/2.5 | - | 0/0/0/0/0 | chests 0/0.5/1/3/3; hay 0/0/0/0.5/0.5; water 0/0.5/0/0.5/1; crafting_table 0/0.5/0.5/0.5/0.5 | 16.5x14x17.5 |
| sifter | 5 | 2/2/4/4/5 | - | - | chests 0/0/1/1/1; soul_sand 0/0/2/5/7; ladder 0/0/0/4/4; crafting_table 0/0/0/1/1 | 16x16x18 |
| simplequarry | 4 | 1.5 | - | - | chests 2.5 | 18x10.5x24 |
| smeltery | 5 | 0/1/1/4/3 | - | 1/2/3/4/5 | crafting_table 1/1/1/1/1 | 16x16x15 |
| stonemason | 5 | 1/2/2/4/4 | - | 0/0/0/0/0 | ladder 0/0/5/3/4; crafting_table 1/1/3/3/3 | 16x16x16 |
| stonesmeltery | 5 | 0/1/2/4/4 | - | 1/2/3/4/5 | ladder 0/0/1/4/4; crafting_table 1/1/1/1/1 | 21x18x16 |
| swineherder | 6 | 0/0.5/2/2/3 | - | 0/0/0/0/0 | chests 0/0.5/1/1.5/2.5; hay 0.5/2.5/3/4/4; crafting_table 0/1/1/1.5/1.5 | 18x14.5x15.5 |
| tavern | 5 | 0/0/0 | 4/4/4 | 0/0/0 | chests 1/10/10; carpet 0/5/16; ladder 0/0/4; tag `sit` 8/16/16 | 15x15x16 |
| townhall | 6 | 0/0/0/0/3.5 | 0/1/2/3.5/4 | 0/0.5/0.5/1/1 | chests 1/5.5/8/8/14.5; blast/smoker 0/0/0/0/0.5; bookshelf 0/0/2.5/8/25.5; hay 0/0/0/0/0.5; glowstone 0/0/0/2/2; ench_table 0/0/0/0/1; carpet 0/0/9/34/45; ladder 0/0/0/2/2; crafting_table 0/0/0.5/1.5/1.5; tag `sit` 0/0/4/11.5/20; tag `medieval` 0/0/0.5/0.5/0.5 | 33.5x27x32.5 |
| university | 6 | 0/0/1/1/1 | 0/0/0/0/0 | 0.5/0/0.5/1/1 | chests 0/0/3/6/8; blast/smoker 0/0/0/0.5/0.5; bookshelf 4.5/10.5/31.5/55/63; hay 0/0.5/0.5/0.5/0.5; glowstone 0/0/0/0/1.5; brewing_stand 0/0/0/0.5/2; leaves 0/0/0/0/9; carpet 0/8/35/44.5/42.5; water 0/0.5/2/2/7; ladder 0/0/2.5/0/0; crafting_table 1/0/1/1.5/3.5; tag `sit` 2/3.5/2/4/4.5 | 32x32x34 |
| warehouse | 8 | 24/32/79.5/88/92 | - | 0/0/0/0/0 | carpet 0/0/0/4.5/7.5; crafting_table 1/1/1.5/1.5/1.5 | 18x19x23 |

---

## 6. What the PACK must contain besides the hut blueprints

| need | rule | evidence |
|---|---|---|
| level files | `<name>1.blueprint` ... `<name>N.blueprint` in one folder; the upgrade path replaces the last character of the current path; the hut block entity's `schematicName` must end in the level digit | G4 (`MC/core/colony/workorders/WorkOrderBuilding.java:43-44`, `MC/core/colony/buildings/AbstractSchematicProvider.java:372`) |
| builder | `builder1..5`: a builder builds level L of other buildings only when its own level is >= L (or 5), and upgrades its own hut one level at a time | 4.6 (`WorkOrderBuilding.java:126`, `BuildingBuilder.java:133`) |
| miner | `infrastructure/mineshafts/minermainshaft`, `minerx2top`, `minerx4`, `minerx2right`, `minerx2left`, `minerx3leftright`, `minerx3topleft`, `minerx3topright` (`.blueprint`) in the same pack; official geometry 9x4x9 anchor (4,0,4) for the main shaft, 7x5x7 anchor (3,0,3) for the others | 4.5 (`MC/core/entity/ai/workers/util/MineNode.java:203-212`, `:23`) |
| quarries | next to `<quarry>1.blueprint` a `<quarry>shaft1.blueprint` (or the file named by a `shaft=<name>` tag at (0,0,0)); its anchor is placed 2 below the quarry hut | 4.5 (`MC/core/entity/ai/workers/production/EntityAIQuarrier.java:111-145`) |
| barracks | `barrackstower1..5.blueprint` in the folder of the barracks blueprints; tower huts inside the barracks blueprint carry block entity data | 4.1 (`MC/core/placementhandlers/HutPlacementHandler.java:51-77`) |
| hand-placed huts | default path `<folder>/<type>1.blueprint` per the table in G10 (none for kitchen, gatehouse, stable, postbox, stash) | G10 (`MC/api/compatibility/newstruct/BlueprintMapping.java:69-80, 112-113`) |
| farm fields (optional) | any blueprint containing `minecolonies:blockhutfield[half=lower]`; the field still needs a seed chosen by the player | 4.4 farmer |
| plantation fields (optional) | blueprints anchored by `minecolonies:blockhutplantationfield` with a `<plant>_field` tag at (0,0,0) and work tags; without them the plantation still grows sugar cane, cactus and bamboo from the hut's own tags | 4.4 plantation |
| anchor | every blueprint: `optional_data.structurize.primary_offset`; hut block entity with `blueprintDataProvider` (`schematicName`, `corner1`, `corner2`, `posTagMap`) and a top-level `pack` string | G11 |

## 7. Tags found in official files that no code reads ("dead" tags)

The mod's own list of tag names is `MC/api/util/constant/SchematicTagConstants.java:4-47` (sit, work, sit_in, sit_out, stand_in, stand_out, building_sign, groundlevel, knight, archer, gate, patrol_point, normal/archer/boss for raiders, cobble, ladder, leisure, and the plantation `<plant>_field` / crop tags); the build tool offers them through `MC/core/MineColonies.java:271-287`. Read as plain string literals in addition: `portal` (`BuildingNetherWorker.java:186`), `stall` (`BuildingStable.java:45`), `invisible`, `deactivated`, `job=`, `shaft=`. The official files hold 51 distinct tag names; the ones without a reader:

| tag | official occurrences | what was checked |
|---|---|---|
| `vault` | 25 tags, one in each of the 25 nether worker files | literal `"vault"`: 0 hits in `MC/` and `ST/` |
| `fishing`, `fishingw` | 163 tags in 20 fisherman files; 15 tags in 5 files | literal `"fishing`: only JEI recipe type and model part names; the fisherman AI finds water by path search (4.4) |
| `vines` | 54 tags in 4 plantation hut files | 0 hits; the vine field's work tag is `vine` and belongs to a plantation field, not the hut |
| `glowb` | 20 tags in 1 plantation field file | 0 hits; the read tag is `glowb_vine` |
| `leisure` on a hut | 57 tags on university huts | only read at (0,0,0) of a decoration controller (`MC/core/blocks/BlockDecorationController.java:153`) |
| `work` on cook, tavern, university, fisherman, beekeeper, school | 28, 27, 21, 20, 15, 5 tags | `work` is read only through `AbstractEntityAIBasic.java:431` (single caller `AbstractEntityAICrafting.java:334`, 17 AIs, G6) and by `BuildingArchery.java:70`; the tavern collects it but `getWorkPos()` has no caller. The other 77 official `work` tags are read: archery 30, dyer 20, glassblower 15, mechanic 5, concrete mixer 5, blacksmith 2 |
| `medieval`, `spacewars` at (0,0,0) of town halls | 13 and 5 files | not dead, but legacy: read as a style / pack key only when the hut has no pack name (4.2 townhall, G11) |
| `normal`, `boss` (and `archer` in raid ships) | 21, 6 | raider spawn markers of raid ship blueprints (`MC/core/util/CreativeRaiderStructureHandler.java:85-91`); not building tags |

A generated pack can leave all of these out, except `archer` on gate houses.

The reverse case, tags the code reads that occur in NO official file: `stall` (stable), `patrol_point` (gatehouse, stable), `shaft=<name>` (quarries), `deactivated` and `job=<id>` (hut position). For these the code is the only reference.

## 8. UNKNOWN and not verified

Nothing in this file was tested in game: every statement is static reading of decompiled code, bytecode (`javap -c`, where said) and official blueprint data.

1. **Stable**: no official stable blueprint exists in the five packs (no `blockhutstable` anchor and no `stall` tag in 2213 files), so stall layout, stall count and typical contents cannot be measured. Code facts only: at least one `stall` tag or the stablemaster throws (4.1); herd target `level * 2`; cavalry limit = level.
2. **Quarry footprint**: `QuarryModule.getAdditionalCorners()` literally makes `isInBuilding` false everywhere for a quarry (4.5). Whether that is intended is UNKNOWN (looked at `QuarryModule.java:156-157`, `AbstractSchematicProvider.java:164-166, 178, 347-350`, all callers by grep).
3. **Vanilla rules not read**: leaf decay and the `persistent` flag (alchemist leaves); growth rules of sugar cane, cactus, bamboo and nether wart (plantation, alchemist); how flowing water levels settle in the concrete mixer channel (the builder places sources only, the blueprint's `level` values are what gets registered); whether a nether portal frame needs corners (official colonial and original frames have none). Vanilla facts that WERE read from bytecode: portal interior limits and frame block, `Direction` 2D values.
4. **Block tags can be extended by other mods or data packs**: `c:bookshelves` (library, university), `minecraft:leaves` (alchemist), `minecraft:beds` (the sleep and hospital checks, `EntityAISleep.java:98`, `BuildingHospital.java:170`; registration itself needs the `BedBlock` class, G2), `minecraft:beehives` (beekeeper), `minecraft:dirt` (farmer). Checked: NeoForge 21.1.268 for `c:bookshelves` (= `minecraft:bookshelf`), and that none of the five mod jars in `mc/jars/` adds to it. The other mods of the target server were not looked at.
5. **Runtime consequences derived, not observed**: guards never using their beds (from `CitizenAI.java:88-96` and the callers of `trySleep`); the restaurant `nextInt(0)` exception when only `sit_out` seats exist and it rains; the stablemaster exception without a `stall` tag; the level-1 guess of `AbstractBlockHut.setup` on paste.
6. **Arbitrary order**: positions of one tag name and registered beds are kept in hash sets (G2, G5). Which of several `portal` / `cobble` / `ladder` positions is "first", and which bed a given resident gets, cannot be predicted from the blueprint. Use those three tags exactly once.
7. **Not examined** (outside "what a building needs from its structure"): raid ship, supply camp and supply ship blueprints, decorations other than leisure controllers and field blueprints, colony claim radius, research effects on worker counts, client-only rendering of huts.
