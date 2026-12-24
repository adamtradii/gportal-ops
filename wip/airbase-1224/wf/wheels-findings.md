# Topic "wheels": the 96 orphaned `offroad:borehead_contraption_entity`

Read-only investigation. Nothing was started, nothing outside this folder was written.
Working files: `scripts/` (python), `javap/` (disassemblies), `jars/` (nested jars copied out), `bore_rows.json`, `scan_fresh.json`, `scanmods.json`, `scanmixins.json`.

Jars read (S = /tmp/claude-0/s/964308353904/scratchpad):
- Offroad 1.3.3: `S/labsrv/mods/create-aeronautics-bundled-1.21.1-1.3.3.jar!META-INF/jarjar/dev.ryanhcode.offroad.offroad-neoforge-1.21.1-1.3.3.jar`
- Create 6.0.10: `S/labsrv/mods/create-1.21.1-6.0.10.jar`
- Sable 2.0.6: `S/labsrv/mods/sable-neoforge-1.21.1-2.0.6.jar` (+ nested `dev.ryanhcode.sable.sable-sable_rapier-1.21.1-2.0.6.jar`)
- Simulated 1.3.3 (nested in the bundle)
- Minecraft: NeoForge-patched classes `S/labsrv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar` first, then `server-1.21.1-20240808.144430-srg.jar`.
  NOTE for other investigators: Entity, Level, ServerLevel, EntitySelector, EntitySelectorParser, PersistentEntitySectionManager, ServerChunkCache, ChunkMap, EntityType are PATCHED by NeoForge; the srg jar alone is not the code that runs. All vanilla quotes below are from the patched jar when the class exists there.

---------------------------------------------------------------------------------------------------

## 0. The data (S/fresh/entities/r.-3.9.mca)

96 entities, id `offroad:borehead_contraption_entity`, DataVersion 3955, every one with keys
`Air, Angle, Axis, Contraption, ControllerRelative, FallDistance, Fire, Initialized, Invulnerable, Motion, OnGround, PortalCooldown, Pos, Rotation, Stalled, UUID, id`.

| | WEST wall | EAST wall |
|---|---|---|
| count | 48 | 48 |
| Pos x | -1195.624 .. -1195.591 | -1159.279 .. -1159.030 |
| Pos y | 72.812 .. 98.813 | 72.949 .. 99.133 |
| Pos z | 4847.668 .. 4869.668 | 4845.461 .. 4867.729 |
| entity chunks | (-75,302) 4, (-75,303) 32, (-75,304) 12 | (-73,302) 8, (-73,303) 32, (-73,304) 8 |
| ControllerRelative | (20482191, 57, 20476179) all 48 | (20482164, 55, 20490505) x32, (20482164, 56, 20490505) x16 |
| controllerPos = floor(Pos)+ControllerRelative | x 20480995, y 129..155, z 20481026..20481048 (48 distinct) | x 20481004, y 128..154, z 20495350..20495372 (48 distinct) |
| Contraption.Anchor | controllerPos + (-1,0,0) for all 48 | controllerPos + (-1,0,0) for all 48 |
| Sable plot of the controller | chunk (1280062, 1280064..65) = plot (0,0) | chunk (1280062, 1280959) = plot (0,7) |
| Contraption.Facing / Axis | 4 (west) / X | 4 (west) / X |
| Angle | +76.79 x24, -76.79 x24 | 0.0 x48 |
| Rotation (yaw, pitch) | (0.086, 0.0003) | (0.486, 0.593) |
| blocks per contraption | 3 `minecraft:barrel` + 4 `offroad:rockcutting_wheel` | 1 barrel + 2 rockcutting_wheel |
| BoundsFront | [0,-4,-4, 1,5,5] | [0,-2,-2, 1,3,3] |
| mounted storages / items | 3 x `create:simple` size 27, all empty | 1 x `create:simple`; ONE holds 1 `minecraft:stone_bricks` (entity at -1159.177 75.052 4855.481) |
| Passengers / Seats / SubContraptions | none | none |
| Invulnerable / Motion / Stalled | 0 / (0,0,0) / 0 | 0 / (0,0,0) / 0 |

Correction to the task text: ControllerRelative is NOT one value for all 96. The east wall has a different one (other plot).

Totals inside the 96 contraptions: 288 `offroad:rockcutting_wheel`, 192 `minecraft:barrel`, 1 `minecraft:stone_bricks`.

Full NBT of one entity per wall, untruncated: `nbt_west.json` and `nbt_east.json` in this folder (also printed by `scripts/bore.py`; west UUID [840841603,-1080999910,-1578955106,1141633181] at -1195.5908574568452 72.81255274981841 4847.667961722921; east UUID [-1541756030,459818623,-1889044044,597881060] at -1159.0979376238759 73.15546891070531 4845.461081134848).

Same 96 in the older copy: `S/hv/entities/r.-3.9.mca` holds the same 96 UUIDs and the full NBT of every one is byte-for-byte equal to the fresh copy (script check: "entities whose full NBT differs: 0"). They do not move.

---------------------------------------------------------------------------------------------------

## Q1. Class, superclasses, kill / remove / discard

### Class chain
```
public class dev.ryanhcode.offroad.content.entities.BoreheadContraptionEntity extends com.simibubi.create.content.contraptions.ControlledContraptionEntity
public class com.simibubi.create.content.contraptions.ControlledContraptionEntity extends com.simibubi.create.content.contraptions.AbstractContraptionEntity
public abstract class com.simibubi.create.content.contraptions.AbstractContraptionEntity extends net.minecraft.world.entity.Entity implements net.neoforged.neoforge.entity.IEntityWithComplexSpawn
```
BoreheadContraptionEntity declares only: `<init>`, `create`, `shouldActorTrigger`, `isActorActive`, `setControllerPos`, `getControllerPos`, `setContraption`, `getAngle`, `getAngleDelta`, `readAdditional`, `makeStructureTransform`, `getContraption` (x2). No kill / remove / discard / tick / hurt override.
ControlledContraptionEntity: no kill / remove / discard override either (method list in `javap/ControlledContraptionEntity.txt`).
Mixins on the class: Offroad `mixin.borehead_collision.BoreheadContraptionEntityMixin` (implements Sable `KinematicContraption`, only `sable$shouldCollide()` -> `iconst_0; ireturn`), Sable `neoforge.mixin.compatibility.create.contraptions.AbstractContraptionEntityMixin` (below).
Entity type (Offroad `index.OffroadEntityTypes.lambda$static$2`): `clientTrackingRange(20)`, `updateInterval(40)`, `sized(1.0f, 1.0f)`, `eyeHeight(0)`, `fireImmune()`, `MobCategory.MISC`, registry name `borehead_contraption_entity`.

### kill()
Create `AbstractContraptionEntity.kill()`:
```
0: aload_0
1: invokevirtual #968   // Method ejectPassengers:()V
4: aload_0
5: invokespecial #1006  // Method net/minecraft/world/entity/Entity.kill:()V
8: return
```
NeoForge-patched `net.minecraft.world.entity.Entity.kill()`:
```
1: getstatic     #438   // Field net/minecraft/world/entity/Entity$RemovalReason.KILLED
4: invokevirtual #444   // Method remove:(Lnet/minecraft/world/entity/Entity$RemovalReason;)V
8: getstatic     #447   // Field net/minecraft/world/level/gameevent/GameEvent.ENTITY_DIE
11: invokevirtual #453  // Method gameEvent:(Lnet/minecraft/core/Holder;)V
```
`net.minecraft.server.commands.KillCommand.kill(source, targets)` (not patched by NeoForge, no mod mixes into it): for each target `27: invokevirtual #120 // Method net/minecraft/world/entity/Entity.kill:()V`; no condition around it.

### remove(RemovalReason)
Create `AbstractContraptionEntity.remove`:
```
 1: invokevirtual #30    // Method level:()Lnet/minecraft/world/level/Level;
 4: getfield      #34    // Field net/minecraft/world/level/Level.isClientSide:Z
 7: ifne          42
11: invokevirtual #1000  // Method isRemoved:()Z
14: ifne          42
18: getfield      #26    // Field contraption
21: ifnull        42
25: getfield      #642   // Field skipActorStop:Z
28: ifne          42
32: getfield      #26    // Field contraption
36: invokevirtual #30    // Method level
39: invokevirtual #724   // Method com/simibubi/create/content/contraptions/Contraption.stop:(Lnet/minecraft/world/level/Level;)V
42: aload_0
43: aload_1
44: invokespecial #1003  // Method net/minecraft/world/entity/Entity.remove:(...RemovalReason;)V
```
`Contraption.stop(Level)` = `forEachActor(level, lambda$stop$24)`; the lambda:
```
2: invokeinterface #1771  // InterfaceMethod .../MovementBehaviour.stopMoving:(...MovementContext;)V
8: aconst_null ; 9: putfield MovementContext.position
13: getstatic Vec3.ZERO ; 16: putfield MovementContext.motion ; 23: putfield MovementContext.relativeMotion
```
The only actor block here is `offroad:rockcutting_wheel` -> `RockCuttingWheelActor`. It declares `startMoving`, `tick`, `disableBlockEntityRendering`, `renderInContraption`, `createVisual`, `isActive` and no `stopMoving`; the interface default is
`public default void stopMoving(MovementContext); Code: 0: return`.
So `contraption.stop` does nothing visible for these.

Then patched `Entity.remove`: `2: invokevirtual #460 // Method setRemoved:(...)V`.

Sable adds an override of `setRemoved` into AbstractContraptionEntity (Sable AT: `public-f net.minecraft.world.entity.Entity setRemoved(...)V`):
```
 1: invokevirtual #101   // Method level
 6: instanceof    #102   // class net/minecraft/server/level/ServerLevel
 9: ifeq          26
18: invokevirtual #330   // Method sable$removeFromPlot:()V
23: invokevirtual #333   // Method sable$removeFromPipeline:(Lnet/minecraft/server/level/ServerLevel;)V
28: invokespecial #336   // Method net/minecraft/world/entity/Entity.setRemoved:(...)V
```
- `sable$removeFromPlot`: `Sable.HELPER.getContaining(this)`; `9: ifnull 25` -> nothing for a world-space entity (getContaining(Entity) looks up the plot of `entity.chunkPosition()`; chunk (-75,303) is not in the plot grid).
- `sable$removeFromPipeline`: `SubLevelPhysicsSystem.require(level).getPipeline().remove(this)`. Rapier implementation `RapierPhysicsPipeline.remove(KinematicContraption)`:
```
 1: getfield      #19   // Field activeContraptions
 5: invokeinterface #499 // Object2ObjectMap.remove:(Ljava/lang/Object;)Ljava/lang/Object;
14: aload_2
15: ifnonnull     19
18: return
23: invokevirtual #86   // RapierPhysicsScene.handle:()J
27: invokevirtual #502  // TrackedKinematicContraption.id:()I
30: invokestatic  #505  // Method .../Rapier3D.removeKinematicContraption:(JI)V
```
  i.e. safe when the contraption was never added; otherwise the same native removal every normal contraption gets when it disassembles.

Patched `Entity.setRemoved`:
```
 1: getfield #1935 removalReason ; 4: ifnonnull 12 ; 9: putfield removalReason
16: invokevirtual #3338  // RemovalReason.shouldDestroy:()Z
19: ifeq 26 ; 23: invokevirtual #417 // Method stopRiding:()V
27: invokevirtual #1536  // Method getPassengers ; 35: List.forEach (Entity::stopRiding)
41: getfield #98 levelCallback ; 45: invokeinterface #3343 // EntityInLevelCallback.onRemove:(...RemovalReason;)V
```
`RemovalReason` constants: `KILLED(destroy=true, save=false)`, `DISCARDED(destroy=true, save=false)`.
`PersistentEntitySectionManager$Callback.onRemove`: `EntitySection.remove(entity)`; `stopTicking` if ticking; `stopTracking` if accessible; `LevelCallback.onDestroyed` if shouldDestroy; `knownUuids.remove(uuid)`.
`ServerLevel$EntityCallbacks.onTrackingEnd`: `ServerChunkCache.removeEntity(entity)` (-> ChunkMap -> `TrackedEntity.broadcastRemoved` -> `ServerEntity.removePairing(player)` -> `new ClientboundRemoveEntitiesPacket(new int[]{entity.getId()})`), then `Entity.onRemovedFromLevel()` and NeoForge `EntityLeaveLevelEvent`.

Other mods that hook this path (scan of all 334 jars incl. nested, `scanmixins.json`):
- `sophisticatedcore` `MixinAbstractContraptionEntity`: `@Inject(method="remove", at=HEAD)`; only acts on storages that are `instanceof net/p3pp3rf1y/sophisticatedcore/compat/create/MountedStorageBase`. The barrels here are `create:simple` -> no-op.
- `ars_nouveau` `EntityMixin.onRemoval`: `@Inject(method="setRemoved", at=HEAD)`, posts `EntityPreRemovalEvent`, not cancellable.
- `ars_nouveau` `LightEntityMixin.onRemove`: `@Inject(method="remove", at=TAIL)` (dynamic light bookkeeping).
- No jar references `net/minecraft/server/commands/KillCommand` (`scanmods.json`).

### discard()
Patched `Entity.discard()` (final): `1: getstatic #457 // RemovalReason.DISCARDED ; 4: invokevirtual #444 // Method remove`.
Same path as kill minus `ejectPassengers()` and minus the `ENTITY_DIE` game event.

### Blocks placed? Items dropped? Passengers? Controller notified?
- Blocks: NO. The only caller of `Contraption.addBlocksToWorld` in the entity is `AbstractContraptionEntity.disassemble()`
  (`62: invokevirtual #941 // Method .../Contraption.addBlocksToWorld:(Level;StructureTransform;)V`), and neither kill, remove, setRemoved nor discard calls `disassemble()`.
- Items: NO drop anywhere on that path. The contraption's block list and its mounted storages are simply discarded with the entity.
  Lost for good by the two kill commands: 288 rock-cutting wheels, 192 barrels, 1 stone_bricks.
  (Offroad default recipe `data/offroad/recipe/rockcutting_wheel.json`: `create:crushing_wheel` + `create:industrial_iron_block` + `#c:plates/iron` -> 1 wheel.)
- Passengers: `ejectPassengers()` (kill) and `getPassengers().forEach(stopRiding)` (setRemoved). None exist here (`Passengers: []`, `Seats: []`).
- Controller: not notified by the entity. (No controller exists anyway, see Q2.)

---------------------------------------------------------------------------------------------------

## Q2. Link to the controller, per-tick behaviour, why they still exist, is anything alive

### The link
Field `protected net.minecraft.core.BlockPos controllerPos` in ControlledContraptionEntity.
`writeAdditional`: `8: ldc "ControllerRelative"; 11: getfield controllerPos; 15: invokevirtual blockPosition; 18: invokevirtual BlockPos.subtract; 21: NbtUtils.writeBlockPos; 24: CompoundTag.put`.
`readAdditional`: `7: ldc "ControllerRelative"; 9: CompoundTag.contains; 12: ifeq 32; 19: invokestatic NBTHelper.readBlockPos; 23: invokevirtual blockPosition; 26: invokevirtual BlockPos.offset; 29: putfield controllerPos`.
So controllerPos = entity block position + ControllerRelative. Also saved: `Axis`, `Angle`.

### Every tick (`AbstractContraptionEntity.tick` -> `ControlledContraptionEntity.tickContraption`)
```
22: invokevirtual #222  // Method tickActors:()V
26: getfield      #30   // Field controllerPos
29: ifnonnull     33
32: return
34: invokevirtual #42   // Method level
38: getfield      #30   // Field controllerPos
41: invokevirtual #225  // Method net/minecraft/world/level/Level.isLoaded:(Lnet/minecraft/core/BlockPos;)Z
44: ifne          48
47: return                      <-- controller chunk not loaded: do nothing, stay
49: invokevirtual #229  // Method getController:()Lcom/simibubi/create/content/contraptions/IControlContraption;
53: aload_1
54: ifnonnull     62
58: invokevirtual #233  // Method discard:()V        <-- chunk loaded but no controller block entity: remove itself
61: return
63: invokeinterface #236 // IControlContraption.isAttachedTo
69: ifne 105
74: invokeinterface #240 // IControlContraption.attach:(ControlledContraptionEntity)V
```
`getController()`: null if controllerPos null, if `!level.isLoaded(controllerPos)`, or if `level.getBlockEntity(controllerPos)` is not `instanceof IControlContraption`.
Nothing throws. (`AbstractContraptionEntity.tick` discards only when `contraption == null`.)

Actors while orphaned: `RockCuttingWheelActor.tick` reads `level.getBlockEntity(controllerPos)` and `48: instanceof BoreheadBearingBlockEntity; 51: ifeq 421` (421 = `return`): without the bearing the wheels do nothing (no mining, no error).

### Why `isLoaded` is false here
Patched `Level.isLoaded(BlockPos)`: `isOutsideBuildHeight(pos) ? false : getChunkSource().hasChunk(x>>4, z>>4)`.
Sable `mixin.plot.ServerChunkCacheMixin.hasChunk` (`@ModifyReturnValue(method="hasChunk", at=RETURN)`):
```
 1: invokevirtual #69  // Method sable$getPlotContainer
10: invokevirtual #73  // SubLevelContainer.inBounds:(II)Z
13: ifeq          39
27: invokevirtual #77  // SubLevelContainer.getChunk:(Lnet/minecraft/world/level/ChunkPos;)Lnet/minecraft/world/level/chunk/LevelChunk;
30: ifnull        37
33: iconst_1 ... 37: iconst_0 ; 38: ireturn
39: iload_1 ; 40: ireturn
```
`SubLevelContainer.getChunk`: `inBounds` -> `getPlot(pos)` (null when no sub-level sits in that plot) -> `plot.getChunk(local)`.
Plot grid constants: `DEFAULT_ORIGIN = 10000`, `DEFAULT_LOG_SIZE_LENGTH = 7`, `DEFAULT_LOG_PLOT_SIZE = 7`; plot index = (chunk >> 7) - 10000.
West controllers: chunk x 20480995>>4 = 1280062, z 1280064..1280065 -> plot (0,0). East: chunk z 20495350>>4 = 1280959 -> 1280959>>7 = 10007 -> plot (0,7).
With no sub-level owning those plot chunks, `hasChunk` is false -> `isLoaded` false -> line 47 `return` on every tick. Create's own orphan clean-up (line 58 `discard`) is never reached. That is why they stay forever.

### How they got into the world (why the entity sits at world coordinates while its controller is at plot coordinates)
Sable `ServerSubLevelContainer.removeSubLevel(int,int,SubLevelRemovalReason)`:
```
31: aload_3
32: getstatic     #73  // Field .../SubLevelRemovalReason.REMOVED
35: if_acmpne     43
40: invokevirtual #79  // Method dev/ryanhcode/sable/sublevel/ServerSubLevel.deleteAllEntities:()V
47: invokespecial #82  // Method .../SubLevelContainer.removeSubLevel
```
`ServerSubLevel.deleteAllEntities()` = `getPlot().kickAllEntities()`. `ServerLevelPlot.kickAllEntities()` for every entity in the plot's chunks:
```
141: invokevirtual #392 // Entity.getType
144: getstatic     #396 // Field dev/ryanhcode/sable/index/SableTags.DESTROY_WITH_SUB_LEVEL
147: invokevirtual #402 // EntityType.is:(Lnet/minecraft/tags/TagKey;)Z
150: ifeq          164
155: getstatic     #408 // Entity$RemovalReason.KILLED
158: invokevirtual #414 // Entity.remove
161: goto          196
167: invokestatic  #417 // Method dev/ryanhcode/sable/api/entity/EntitySubLevelUtil.kickEntity:(SubLevel;Entity;)V
181: getstatic     #427 // Entity$RemovalReason.CHANGED_DIMENSION
184: invokeinterface #430 // EntityInLevelCallback.onRemove
193: invokevirtual #435 // ServerLevel.addDuringTeleport:(Entity)V
```
`EntitySubLevelUtil.kickEntity`: `moveTo(subLevel.logicalPose().transformPosition(pos))` and `lookAt(FEET, pose.transformNormal(lookAngle) + position)`: the entity is moved from plot coordinates to the sub-level's place in the world and given the sub-level's yaw/pitch.
Tags (`SableTags`: `retain_in_sub_level`, `destroy_with_sub_level`, `destroy_when_leaving_plot`, namespace sable):
- `data/sable/tags/entity_type/destroy_with_sub_level.json` in Sable: `"#sable:super_glue", {"id":"create:seat"}, "#sable:create_contraption"` (create_contraption = create:contraption, stationary_contraption, oriented_contraption, gantry_contraption, carriage_contraption). Simulated adds `simulated:honey_glue`, `simulated:launched_plunger`. create_submarine adds its two seats. Nobody else (scan of all 334 jars; kubejs/config/datapacks grep: no hit).
- `data/sable/tags/entity_type/retain_in_sub_level.json` in Offroad: `"offroad:borehead_contraption_entity"`.
So `offroad:borehead_contraption_entity` is kept inside a sub-level while it lives, but is NOT destroyed with it: when its sub-level is REMOVED it is kicked into the world. (Same gap for `aeronautics:propeller_bearing_contraption`.)
The data fits exactly: Rotation (0.086 deg yaw) equals the skew of the west lattice (x drifts 0.033 over 22 blocks of z); the east wall has yaw 0.486 / pitch 0.593 and the matching x and y drift. Anchor = controllerPos + west normal for all 96.
Which event removed the two sub-levels is NOT known. REMOVED paths read in Sable: `ServerSubLevel.onPlotBoundsChanged` (plot bounds empty -> `markRemoved`), `ServerSubLevel.tick` ("Sub-level {} has an extreme Y coordinate range, removing"), `SubLevelContainer.processSubLevelRemovals` (invalid mass -> `destroyAllBlocks` + `markRemoved`, then `removeSubLevel(..., REMOVED)`). Referenced but not read: `SableSubLevelCommands` (`/sable sub_level remove`), `SubLevelHeatMapManager` (splitting), `SubLevelPhysicsSystem`.
Inference, not proof: Simulated's own disassembly handles these entities (`SimAssemblyHelper.disassembleAndAddCreateContraptions`: for every `ControlledContraptionEntity` in the plot bounds whose controllerPos is among the sub-level's blocks -> `entity.disassemble()`, which ends in `discard()`), so a normal disassembly with the Physics Assembler would probably not have left them behind.

### Is anything alive that they could belong to?  No.
1. Blocks: scan of all 4,484 chunks in the 6 region files of `S/fresh/region` (`scripts/scanblocks.py`, palette names starting `offroad:`, `simulated:`, `aeronautics:`, `sable:` or containing `bearing`, and block entities):
   no `offroad:borehead_bearing`, no `offroad:rockcutting_wheel`, no Create mechanical bearing anywhere.
   Found only: `offroad:wheel_mount` x4 at (-1182,70,4854) (-1175,70,4854) (-1182,70,4856) (-1175,70,4856); `simulated:physics_assembler` (-1179,71,4855); 4 portable engines, 3 gearshifts, 3 handles, typewriter, analog transmission around it (the vehicle parked as blocks inside the factory); `createdieselgenerators:pumpjack_bearing` at (-1189,71,4866) (the owner's pumpjack, with its own `create:stationary_contraption` entity at -1188 71 4866, ControllerRelative [-1,0,0]).
2. Sub-levels: all 163 files in `S/fresh/sable/sublevels` (162 `.slvlr`, 1 `.slvls`) are 4096 bytes of zeros: no stored sub-level at all.
   Sable writes LOADED sub-levels too on every level save: `mixin.plot.ServerLevelMixin.sable$saveSubLevels` (`@Inject(method="save", at=INVOKE saveLevelData, shift=BEFORE)`) -> `SubLevelHoldingChunkMap.saveAll()` -> for `container.getAllSubLevels()` -> `moveAndSaveSubLevel` -> `SubLevelStorage.attemptSaveSubLevel`.
3. Older copy `S/hv`: its one stored sub-level (`r.-3.9.0.slvls`, plot_x 0, plot_z 0, log_size 7, position -1201.96 71.63 4856.83) has plot chunks local (64,64) and (65,64) only, 4 wheel mounts, a cannon mount, a physics assembler, and no bearing of any kind. The west wall's controllers are in local chunk (62,64..65) of that same plot: not part of it. The 96 entities were already there, identical.
4. Plot entity file `S/fresh/entities/r.40002.40002.mca`: header has no chunk entries (stale sectors only: a `simulated:contraption_diagram` and `simulated:honey_glue` from the time the vehicle lived in plot (0,0)).

Residual risk if they are NOT removed: plot (0,0) is reused by the next assembled sub-level. If such a sub-level ever owns plot chunk (62,64..65), `isLoaded` turns true for the west wall: they then either discard themselves (no controller block entity at the exact spot) or, if a bearing sits exactly at one of the 48 old positions, that bearing gets `attach(orphan)`.

---------------------------------------------------------------------------------------------------

## Q3. Does the selector find them, will kill remove them, how many per command

### Selector mechanics (NeoForge-patched classes)
- `EntitySelectorParser.parseSelector`, case 'e': `maxResults = Integer.MAX_VALUE; includesEntities = true; order = ORDER_ARBITRARY; predicates.add(Entity::isAlive)` (bootstrap method `REF_invokeVirtual net/minecraft/world/entity/Entity.isAlive:()Z`). `isAlive()` = `!isRemoved()`; not overridden in the contraption classes.
- Options `x y z dx dy dz` (`EntitySelectorOptions.lambda$bootStrap$12..22`): `setWorldLimited(); setX(reader.readDouble())` etc. Plain doubles, no +0.5.
- `createAabb(dx,dy,dz)` for non-negative values: `new AABB(0, 0, 0, dx + 1.0, dy + 1.0, dz + 1.0)`; `EntitySelector.getAbsoluteAabb(pos)` = `aabb.move(pos)`.
  => command 1 box: x -1197..-1194, y 70..103, z 4843..4873. Command 2 box: x -1161..-1158, same y and z.
- Predicate `lambda$getPredicate$2`: `aabb.intersects(entity.getBoundingBox())`.
- Lookup: `EntitySelector.addEntities` -> `ServerLevel.getEntities(EntityTypeTest, AABB, Predicate, List, int)` (Level) -> `getEntities().get(type, aabb, consumer)`.
  Sable wraps the getter (`entity_aabb_lookup.ServerLevelMixin`, `SubLevelInclusiveLevelEntityGetter`): it first calls `delegate.get(type, aabb, consumer)` unchanged (line 39), then also looks into live sub-levels that touch the box. The plain world lookup is intact.
  `EntitySectionStorage.forEachAccessibleNonEmptySection`: sections from `posToSectionCoord(minX - 2.0)` to `(maxX + 2.0)`, y `minY - 4.0 .. maxY + 0.0`, z +-2.0, and only sections with `getStatus().isAccessible()` (entity chunk at FULL status or better = loaded near a player or force-loaded).
  `EntitySection.getEntities(type, aabb, consumer)`: `type.tryCast(entity) != null && entity.getBoundingBox().intersects(aabb)`.
  `type=` sets `EntitySelectorParser.type` (`limitToType`); patched `EntityType.tryCast(entity)`: `1: invokevirtual Entity.getType; 4: aload_0; 5: if_acmpne 12; 12: aconst_null` -> exact type match only.
- Bounding box of these entities: type box is 1 x 1 (`sized(1,1)`), but `AbstractContraptionEntity.setPos` replaces it:
  `20: getfield Contraption.bounds ... 32: invokevirtual getAnchorVec ... 42: AABB.move ... 45: invokevirtual setBoundingBox` (getAnchorVec = position()). `bounds` is read from NBT `BoundsFront`.
  West: x pos..pos+1, y pos-4..pos+5, z pos-4..pos+5. East: y/z pos-2..pos+3.
- `isPickable()` returns false (cannot be hit with the crosshair), which does not matter for `@e`.

### Counts (script `scripts/selcount.py` on S/fresh)
| command | matches by 1x1x1 box | by contraption-bounds box | by position inside | entity sections of the matches | other entity types with position inside the box |
|---|---|---|---|---|---|
| `x=-1197,y=70,z=4843,dx=2,dy=32,dz=29` | 48 | 48 | 48 | x -75, y 4..6, z 302..304 (all inside the searched range x -75, y 4..6, z 302..304) | none |
| `x=-1161,y=70,z=4843,dx=2,dy=32,dz=29` | 48 | 48 | 48 | x -73, y 4..6, z 302..304 (all inside the searched range) | none |
Union 96 of 96, 0 left over. Position margins to the box faces: at least 1.03 blocks in x, 2.46 in z, 2.81 in y.
Other entities within 6 blocks of box 1: `create:super_glue` (-1192.5, 80.0, 4859.5), `create:super_glue` (-1188.5, 68.0, 4866.5), `create:stationary_contraption` (-1188.0, 71.0, 4866.0): all excluded by `type=`. Within 6 blocks of box 2: nothing.
All 96 borehead entities of the fetched area are in `r.-3.9.mca`; the other 5 entity region files of the copy hold none.

### Will kill remove them
Yes by code: `KillCommand` calls `Entity.kill()` on every selected entity without any check; `kill()` is `remove(KILLED)`, not damage. `Invulnerable` is 0 in all 96 and is not consulted on this path anyway. `hurt(...)` returns false for contraption entities (`0: iconst_0; 1: ireturn`) but kill does not go through hurt. No mod cancels remove/setRemoved (see Q1).
Preconditions: command source in the overworld (`x`... make the selector world-limited to the source's level); the six entity chunks loaded: (-75,302) (-75,303) (-75,304) and (-73,302) (-73,303) (-73,304) = blocks x -1200..-1185 and -1168..-1153, z 4832..4879; permission level 2 (`KillCommand` requires `hasPermission(2)`; selectors need `CommonHooks.canUseEntitySelectors`).
Expected chat answer: `commands.kill.success.multiple` with 48 ("Killed 48 entities"), once per command.

---------------------------------------------------------------------------------------------------

## Q4. Side effects

Server:
- No block change, no item entity, no explosion. The contraptions' content is deleted: 288 rock-cutting wheels, 192 barrels, 1 stone brick.
- 96 x `GameEvent.ENTITY_DIE` at the entity positions (only matters to sculk sensors in range).
- Sable: each entity is taken out of the Rapier pipeline (`activeContraptions.remove` + `Rapier3D.removeKinematicContraption`), the path every contraption takes when it ends. `sable$removeFromPlot` is a no-op (not inside a plot). `SubLevelPhysicsSystem.require(level)` throws only when the level has no sub-level container; the overworld has one (the same call ran in `sable$addToPipeline` when each orphan first ticked).
- Create: `ContraptionHandler.tick` drops dead entries (`isAliveOrStale()` false on the server).
- Offroad: no manager holds these entities (`MultiMiningServerManager` is fed by bearing block entities; none exist).
- Persistence: KILLED is `save=false`; the entity leaves its `EntitySection` at once; the chunk is rewritten without it at the next autosave / chunk unload / stop (`PersistentEntitySectionManager.storeChunkSections`, empty list -> `storeEntities(new ChunkEntities(pos, ImmutableList.of()))` for a LOADED chunk). A crash before the next save would bring them back (then repeat the commands).
Client:
- The server sends `ClientboundRemoveEntitiesPacket` to every player tracking each entity (`ServerEntity.removePairing`).
- Create keeps drawing a removed contraption for `staleTicks` (constructor: `iconst_3; putfield staleTicks`) client ticks (`ContraptionHandler.tick`: `staleTicks - 1` while `!isAlive()`; `ContraptionEntityRenderer` checks `isAliveOrStale()`), i.e. 3 ticks, then stops.
- The vanilla client handler and the Flywheel visual removal could not be read here (no client jar in this container): "disappears without relog" is LIKELY, not proven. If a ghost stays, a relog clears it (the server no longer has the entity).
Owner afterwards: nothing required.

---------------------------------------------------------------------------------------------------

## Q5. A cleaner built-in way?  No.

- Create `/create` (`/c`): command classes are passenger, coupling, config, clone, fixLighting, overlay, dumpRailways, highlight, train (`tp`, `remove`), glue, debuginfo, killTPS, debugValue, camera, test. Nothing removes or disassembles a contraption entity (`train remove` is trains only).
- Sable `/sable`: `info`, `forceload`, `paused`, `debug`, `sub_level` (`remove`, `teleport`, `name`, `assemble`, `shatter`), `storage` (`find`, `find_all_sub_levels`, `prune_holding_chunks`), `physics`, `spawn`, `joint`, `config`. `sub_level remove` targets sub-levels; there is none.
- Simulated `/simulated`: `lock`, `glue`, `debugthing`, `stop_sublevels`. Offroad and Aeronautics: no command class.
- Create's own clean-up (`tickContraption` -> `discard()`) is blocked by the `isLoaded` test (Q2).
- `disassemble()` (the only way to get the wheels and barrels back as blocks) is called only by a controller block entity or by Simulated's sub-level disassembly; there is no command for it.
`kill` with `type=` and a box is the right tool. `discard()` would be identical in effect.

---------------------------------------------------------------------------------------------------

## Recommendations

1. Keep the plan: two commands, typed by the owner standing at the factory in the overworld.
   `kill @e[type=offroad:borehead_contraption_entity,x=-1197,y=70,z=4843,dx=2,dy=32,dz=29]`
   `kill @e[type=offroad:borehead_contraption_entity,x=-1161,y=70,z=4843,dx=2,dy=32,dz=29]`
   Each must answer "Killed 48 entities". Any other number, or "No entity was found": stop and report (chunks not loaded, or the world changed since the copy).
2. Tell the owner before he types: this deletes 288 rock-cutting wheels, 192 barrels and 1 stone brick without drops; nothing in the world's blocks changes.
3. Nothing to do afterwards. The removal is on disk at the next autosave.
4. Lab helper checklist (console, no player): `forceload add -1200 4832 -1153 4879` (chunks -75..-73, 302..304) and wait until
   `execute if entity @e[type=offroad:borehead_contraption_entity]` reports 96; run both commands (48 + 48); the same `execute if entity` then fails;
   no exception from sable / rapier / offroad / create in the log; no `minecraft:item` entity appears near the walls; `save-all flush`, then re-read
   `entities/r.-3.9.mca`: 0 borehead, and the 5 `create:super_glue`, 1 `create:stationary_contraption`, 1 `simulated:contraption_diagram`, 1 `simulated:honey_glue` still there; blocks of chunks (-75..-73, 302..304) identical before/after.
5. Optional, separate decision (prevents new orphans, needs its own lab test and the owner's OK): a datapack tag file
   `data/sable/tags/entity_type/destroy_with_sub_level.json` = `{"replace": false, "values": ["offroad:borehead_contraption_entity"]}`
   makes Sable delete these entities together with a removed sub-level (as it already does for Create's own contraptions) instead of kicking them into the world.
   Not tested here; `aeronautics:propeller_bearing_contraption` has the same gap.

---------------------------------------------------------------------------------------------------

## What could not be verified
- Client-side removal (vanilla client packet handler, Flywheel visual clean-up): no client classes here.
- Native side of `Rapier3D.removeKinematicContraption` (JNI).
- Which Sable event removed the two sub-levels, and when.
- The live world after Dec 23 23:52 PT (the copy is the newest available; the 96 were unchanged across the two copies).
- Regions outside the 6 fetched files (borehead entities or bearings elsewhere in the world are unknown).
