# Humvee gun: why it stays behind (checked against the mod code, Dec 23 Pacific)

Jars: Simulated 1.3.3 (inside the Aeronautics bundle), Sable 2.0.6, Create 6.0.10, Create Big Cannons (CBC) 5.11.3.
Method: Vineflower / javap, plus three world copies (23:14, 23:31, 23:52). No server was run.
"proven" = read in code or saved data. "guess" = inferred, not run.

## Answers
- Q1 (proven): flood fill from the block on the assembler's sticky face. Ordinary blocks join only if glued
  (Super or Honey Glue holding both blocks, faces and edge diagonals), if they are slime/honey, or "attached"
  (levers, connected cannon parts). The five gun blocks resting on the roof are NOT taken without glue.
  With a honey glue box holding them they are. Limit 128000 blocks; unmovable block or too large = failure.
- Q2 (proven by code chain, not run): a gun already assembled on the mount is not taken. Moving the mount removes
  the old block entity, which disassembles the cannon: the gun drops back as blocks at the OLD spot.
  Disassembling a vehicle with the gun assembled (guess): the gun can end up stranded in the vehicle's hidden
  storage area. Lever off first.
- Q3: the mount builds the gun from the block 2 ABOVE it (`vertical_direction: down`), and the gun must lie along
  the mount's facing axis (proven). Sable support exists for shells (proven registered); aiming and firing on a
  vehicle not run.
- Q4 (proven): glue is moved into the vehicle on assembly and moved back on disassembly. "No glue at 23:31" was a
  stale entity file (saved 23:26:58, while still assembled). At 23:52 the Humvee is blocks, the gun is at y 74
  (x -1181..-1177, z 4855), and one honey glue box covers x -1184..-1173, y 70..74, z 4852..4858. The mount lever
  is ON but the mount is not running.
- Q5: procedure below.
- Q6: `/sable assemble area <from> <to>` or `/sable assemble connected <pos>` (op level 2). These use Sable's own
  selection, not the Physics Assembler (`connected` needs no glue and takes every touching block: lab only). The
  assembler itself has no redstone input; a Create Deployer using it calls `assembleOrDisassemble`.

## Procedure
1. Lever on the cannon mount OFF. (proven)
2. Check the five gun blocks sit above the mount, the recoil spring 2 above it. (proven)
3. Glue: already there; no new box needed. (proven from the 23:52 copy)
4. Assemble with the Physics Assembler. (proven that glued gun blocks are taken; not run)
5. Lever ON to build the gun on the moving Humvee, then fire. (code allows it; not run)
6. Before disassembling the Humvee, lever OFF. (guess, cheap insurance)

## What was wrong in the first advice
- "No glue": wrong. The glue was inside the assembled vehicle when the entity file was saved.
- Missing glue was therefore not the cause. Likeliest cause (guess): the gun was still assembled on the mount when
  the assembler was used. At 23:14 the mount read `Running: 1` with no gun blocks in the world. The 23:26 vehicle
  read `Running: 0`, which would need the lever to have been cycled after assembly; not seen.

## Deciding code (verbatim)

Simulated, `util/assembly/SimAssemblyContraption.moveBlock`:
```java
boolean canStick = !brittle
   && SimAssemblyService.INSTANCE.canStickTo(state, blockState)
   && SimAssemblyService.INSTANCE.canStickTo(blockState, state);
...
if (!wasVisited && (canStick || blockAttachedTowardsFace || faceHasGlue)) {
   frontier.add(offsetPos);
}
...
protected boolean movementAllowed(BlockState state, Level world, BlockPos pos) {
   return state.getDestroySpeed(world, pos) != -1.0F && !state.is(SimTags.Blocks.NON_MOVABLE);
}
```
`canStickTo` = NeoForge `IBlockExtension.canStickTo`: true only if one block `isStickyBlock()` (slime or honey).
So CBC's `unmovableCannonMount` check (running mount = FAIL) is never consulted by this assembler.

`checkAndCacheGlue`: `if (firstContained && targetContained) { inHoneyGlue = true; }`
`HoneyGlueEntity.contains`: `return this.getBoundingBox().contains(Vec3.atCenterOf(pos));`
`config/server/blocks/SimAssembly`: `this.i(128000, 1, "maxBlocksMoved", ...)`

Start block, `PhysicsAssemblerBlockEntity.assembleOrDisassemble`:
`BlockPos toAssemble = this.getBlockPos().relative(PhysicsAssemblerBlock.getStickyFacing(this.getBlockState()));`
`getStickyFacing`: `case WALL -> ((Direction)state.getValue(FACING)).getOpposite();`

Only Create's "controlled" contraptions are carried, `SimAssemblyHelper.disassembleAndAddCreateContraptions`:
`for (ControlledContraptionEntity contraptionEntity : level.getEntitiesOfClass(ControlledContraptionEntity.class, ...`
CBC's `PitchOrientedContraptionEntity extends OrientedContraptionEntity`, so it is not one.

Glue follows the vehicle, `assembleFromSingleBlock` (and `disassembleSubLevel` does the reverse):
```java
for (HoneyGlueEntity glue : honeyGlues) {
   glue.remove(RemovalReason.KILLED);
   AABB newBB = glue.getBoundingBox().move(Vec3.atLowerCornerOf(offsetBlocks));
   HoneyGlueEntity entity = new HoneyGlueEntity(level, newBB);
```

The drop chain. Sable `api/SubLevelAssemblyHelper.moveBlocks` copies the block entity to the new place, then:
`chunkx.setBlockState(block, airState, true);`
`LevelChunk.setBlockState` calls `onRemove` -> `removeBlockEntity`; Create `SmartBlockEntity.setRemoved` calls
`remove()` unless the chunk unloaded (`getfield chunkUnloaded; ifne 15; invokevirtual remove`).
CBC `CannonMountBlockEntity`:
```java
public void remove() {
   this.remove = true;
   if (!this.getLevel().isClientSide) {
      this.disassemble();
   }
```
`disassemble()` -> `this.mountedContraption.disassemble();` -> Create `contraption.addBlocksToWorld(this.level(), transform)`.

Mount geometry, `CannonMountBlockEntity.assemble`:
```java
BlockPos assemblyPos = this.worldPosition.relative(vertical, -2);
...
if (facing.getAxis() == facing1.getAxis() || !facing1.getAxis().isHorizontal()) {
```
`relative(DOWN, -2)` = 2 up.

Lever side and fire side, `CannonMountBlock.hasNeighborSignal`: assembly signal from `HORIZONTAL_FACING.getOpposite()`
(east here, the lever); fire signal from `HORIZONTAL_FACING` (west here, the redstone link receiver).
It assembles only on a change: `if (assemblyPowered != prevAssemblyPowered)`.

Sable shells: `CreateBigCannonsNeoForge`: `CBCModsNeoForge.SABLE.executeIfInstalled(() -> () -> SableCompat.init());`
