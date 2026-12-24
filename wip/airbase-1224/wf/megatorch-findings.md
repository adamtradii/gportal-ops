# Mega Torch (Torchmaster 21.1.13) placed by command: findings

Investigator: megatorch topic, read-only. Written 2026-12-24 (UTC). Nothing was run on a server; all facts are bytecode
(javap) or world-file reads. `$S` = /tmp/claude-0/s/964308353904/scratchpad.

Sources
- TM  = $S/labsrv/mods/torchmaster-neoforge-1.21.1-21.1.13.jar
- NF  = $S/labsrv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-server.jar (the NeoForge-patched game classes, 1,613 classes)
- SRG = $S/labsrv/libraries/net/minecraft/server/1.21.1-20240808.144430/server-1.21.1-20240808.144430-srg.jar (vanilla classes; used for classes NF does not contain)
- UNI = $S/labsrv/libraries/net/neoforged/neoforge/21.1.268/neoforge-21.1.268-universal.jar (NeoForge's own classes)
- worlds: $S/run1/world (lab run 1), $S/hv/region (copy the lab started from, real world 23:31 PT), $S/fresh/region (real world 23:52 PT)
- full javap dumps: $S/wf/megatorch/javap/ (Torchmaster), $S/wf/megatorch/mc/ (game); scripts: $S/wf/megatorch/tools/; raw outputs: $S/wf/megatorch/*.out.txt

## 0. Verdict on the earlier helper's five statements ($S/pictures/torchmaster.md)

| # | statement | verdict |
|---|---|---|
| 1 | default state is waterlogged=true; write `torchmaster:megatorch[waterlogged=false]` | CONFIRMED (code + 13 of 13 run-1 torches read `waterlogged=true`) |
| 2 | setblock registers the torch; registry saved in world/data/torchmaster_lights_minecraft_overworld.dat | CONFIRMED (code + run-1 file lists exactly the 13 command-placed torches) |
| 3 | coverage is a cube, radius megaTorchRadius = 64 | CONFIRMED, with exact edges: block columns x-64..x+64 (129 wide), feet-y from y-64 to y+65 (130 levels) |
| 4 | blocks natural, chunk-generation and patrol monster spawns, phantoms, village sieges; not spawners | PARTLY WRONG: PATROL spawns are NOT blocked (the game never posts the spawn check for patrols). The rest is confirmed |
| 5 | `/torchmaster torchdump` prints nothing useful | CONFIRMED (`getEntries()` returns an empty array) |

New facts the earlier notes did not have: a waterlogged torch turns into a real, flowing water source block when it is broken
(section Q1d); the grass block under a waterlogged torch turns to dirt (Q1e); the registry is never cleaned or rebuilt, so blocks and
registry can drift apart after a partial restore (Q3d); the owner moved his torches between the two world copies (Q2); the current
generator ($S/terra/gen2.py, 08:38 UTC) still writes the torch without `[waterlogged=false]` and its self-check accepts either state (R1).

## Q1. A waterlogged=true mega torch on dry land

### Q1a. Why the default state is waterlogged=true

TM `net.xalcon.torchmaster.blocks.EntityBlockingLightBlock` (extends Block, `interfaces: 0`, 14 methods). The constructor only calls `Block.<init>` and stores the light type; nothing calls `registerDefaultState`:

```
  public net.xalcon.torchmaster.blocks.EntityBlockingLightBlock(net.minecraft.world.level.block.state.BlockBehaviour$Properties, net.xalcon.torchmaster.blocks.LightType);
    Code:
       0: aload_0
       1: aload_1
       2: invokespecial #1                  // Method net/minecraft/world/level/block/Block."<init>":(Lnet/minecraft/world/level/block/state/BlockBehaviour$Properties;)V
       5: aload_0
       6: aload_2
       7: putfield      #7                  // Field lightType:Lnet/xalcon/torchmaster/blocks/LightType;
      10: return

  protected void createBlockStateDefinition(net.minecraft.world.level.block.state.StateDefinition$Builder<net.minecraft.world.level.block.Block, net.minecraft.world.level.block.state.BlockState>);
    Code:
       0: aload_1
       1: iconst_1
       2: anewarray     #13                 // class net/minecraft/world/level/block/state/properties/Property
       5: dup
       6: iconst_0
       7: getstatic     #15                 // Field net/minecraft/world/level/block/state/properties/BlockStateProperties.WATERLOGGED:Lnet/minecraft/world/level/block/state/properties/BooleanProperty;
      10: aastore
      11: invokevirtual #21                 // Method net/minecraft/world/level/block/state/StateDefinition$Builder.add:([Lnet/minecraft/world/level/block/state/properties/Property;)Lnet/minecraft/world/level/block/state/StateDefinition$Builder;
      14: pop
      15: return
```

NF `net.minecraft.world.level.block.Block.<init>` registers `stateDefinition.any()` as the default:

```
  public net.minecraft.world.level.block.Block(net.minecraft.world.level.block.state.BlockBehaviour$Properties);
    Code:
      29: invokevirtual #204                // Method createBlockStateDefinition:(Lnet/minecraft/world/level/block/state/StateDefinition$Builder;)V
      47: putfield      #219                // Field stateDefinition:Lnet/minecraft/world/level/block/state/StateDefinition;
      55: invokevirtual #223                // Method net/minecraft/world/level/block/state/StateDefinition.any:()Lnet/minecraft/world/level/block/state/StateHolder;
      61: invokevirtual #229                // Method registerDefaultState:(Lnet/minecraft/world/level/block/state/BlockState;)V
```

SRG `StateDefinition.any()` = first state; states are generated from `Property.getPossibleValues()` in order; SRG `BooleanProperty.<init>` lists **true first**:

```
  public S any();
    Code:
       0: aload_0
       1: getfield      #218                // Field states:Lcom/google/common/collect/ImmutableList;
       4: iconst_0
       5: invokevirtual #327                // Method com/google/common/collect/ImmutableList.get:(I)Ljava/lang/Object;
       8: checkcast     #207                // class net/minecraft/world/level/block/state/StateHolder
      11: areturn

  private static java.util.stream.Stream lambda$new$2(net.minecraft.world.level.block.state.properties.Property, java.util.List);
    Code:
       0: aload_0
       1: invokevirtual #448                // Method net/minecraft/world/level/block/state/properties/Property.getPossibleValues:()Ljava/util/Collection;
       4: invokeinterface #451,  1          // InterfaceMethod java/util/Collection.stream:()Ljava/util/stream/Stream;
       9: aload_1
      10: aload_0
      11: invokedynamic #461,  0            // InvokeDynamic #8:apply:(Ljava/util/List;Lnet/minecraft/world/level/block/state/properties/Property;)Ljava/util/function/Function;
      16: invokeinterface #362,  2          // InterfaceMethod java/util/stream/Stream.map:(Ljava/util/function/Function;)Ljava/util/stream/Stream;
      21: areturn

  protected net.minecraft.world.level.block.state.properties.BooleanProperty(java.lang.String);
    Code:
       0: aload_0
       1: aload_1
       2: ldc           #13                 // class java/lang/Boolean
       4: invokespecial #16                 // Method net/minecraft/world/level/block/state/properties/Property."<init>":(Ljava/lang/String;Ljava/lang/Class;)V
       7: aload_0
       8: iconst_1
       9: invokestatic  #20                 // Method java/lang/Boolean.valueOf:(Z)Ljava/lang/Boolean;
      12: iconst_0
      13: invokestatic  #20                 // Method java/lang/Boolean.valueOf:(Z)Ljava/lang/Boolean;
      16: invokestatic  #26                 // Method com/google/common/collect/ImmutableSet.of:(Ljava/lang/Object;Ljava/lang/Object;)Lcom/google/common/collect/ImmutableSet;
      19: putfield      #28                 // Field values:Lcom/google/common/collect/ImmutableSet;
      22: return
```

SRG `BlockStateParser.readBlock()` (the `setblock` block argument) starts from the default state, so `setblock x y z torchmaster:megatorch` = `[waterlogged=true]`:

```
  private void readBlock() throws com.mojang.brigadier.exceptions.CommandSyntaxException;
    Code:
      60: invokevirtual #400                // Method net/minecraft/world/level/block/Block.getStateDefinition:()Lnet/minecraft/world/level/block/state/StateDefinition;
      63: putfield      #465                // Field definition:Lnet/minecraft/world/level/block/state/StateDefinition;
      68: invokevirtual #415                // Method net/minecraft/world/level/block/Block.defaultBlockState:()Lnet/minecraft/world/level/block/state/BlockState;
      71: putfield      #163                // Field state:Lnet/minecraft/world/level/block/state/BlockState;
```

A player placement is different (TM `getStateForPlacement`: waterlogged = "the clicked cell holds water"):

```
  public net.minecraft.world.level.block.state.BlockState getStateForPlacement(net.minecraft.world.item.context.BlockPlaceContext);
    Code:
       0: aload_1
       1: invokevirtual #56                 // Method net/minecraft/world/item/context/BlockPlaceContext.getLevel:()Lnet/minecraft/world/level/Level;
       4: aload_1
       5: invokevirtual #62                 // Method net/minecraft/world/item/context/BlockPlaceContext.getClickedPos:()Lnet/minecraft/core/BlockPos;
       8: invokevirtual #66                 // Method net/minecraft/world/level/Level.getFluidState:(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/material/FluidState;
      11: astore_2
      12: aload_2
      13: invokevirtual #71                 // Method net/minecraft/world/level/material/FluidState.getType:()Lnet/minecraft/world/level/material/Fluid;
      16: getstatic     #40                 // Field net/minecraft/world/level/material/Fluids.WATER:Lnet/minecraft/world/level/material/FlowingFluid;
      19: if_acmpne     26
      22: iconst_1
      23: goto          27
      26: iconst_0
      27: istore_3
      28: aload_0
      29: aload_1
      30: invokespecial #77                 // Method net/minecraft/world/level/block/Block.getStateForPlacement:(Lnet/minecraft/world/item/context/BlockPlaceContext;)Lnet/minecraft/world/level/block/state/BlockState;
      33: getstatic     #27                 // Field WATERLOGGED:Lnet/minecraft/world/level/block/state/properties/BooleanProperty;
      36: iload_3
      37: invokestatic  #81                 // Method java/lang/Boolean.valueOf:(Z)Ljava/lang/Boolean;
      40: invokevirtual #85                 // Method net/minecraft/world/level/block/state/BlockState.setValue:(Lnet/minecraft/world/level/block/state/properties/Property;Ljava/lang/Comparable;)Ljava/lang/Object;
      43: checkcast     #29                 // class net/minecraft/world/level/block/state/BlockState
      46: areturn
```

### Q1b. It reports a water source fluid state

```
  protected net.minecraft.world.level.material.FluidState getFluidState(net.minecraft.world.level.block.state.BlockState);
    Code:
       0: aload_1
       1: getstatic     #27                 // Field WATERLOGGED:Lnet/minecraft/world/level/block/state/properties/BooleanProperty;
       4: invokevirtual #28                 // Method net/minecraft/world/level/block/state/BlockState.getValue:(Lnet/minecraft/world/level/block/state/properties/Property;)Ljava/lang/Comparable;
       7: checkcast     #34                 // class java/lang/Boolean
      10: invokevirtual #36                 // Method java/lang/Boolean.booleanValue:()Z
      13: ifeq          26
      16: getstatic     #40                 // Field net/minecraft/world/level/material/Fluids.WATER:Lnet/minecraft/world/level/material/FlowingFluid;
      19: iconst_0
      20: invokevirtual #46                 // Method net/minecraft/world/level/material/FlowingFluid.getSource:(Z)Lnet/minecraft/world/level/material/FluidState;
      23: goto          31
      26: aload_0
      27: aload_1
      28: invokespecial #52                 // Method net/minecraft/world/level/block/Block.getFluidState:(Lnet/minecraft/world/level/block/state/BlockState;)Lnet/minecraft/world/level/material/FluidState;
      31: areturn
```

SRG `WaterFluid$Source`: `getAmount` = 8, `isSource` = true:

```
  public int getAmount(net.minecraft.world.level.material.FluidState);
    Code:
       0: bipush        8
       2: ireturn
  public boolean isSource(net.minecraft.world.level.material.FluidState);
    Code:
       0: iconst_1
       1: ireturn
}
```

### Q1c. Does water flow out of it? Not while the torch stands

- The block class has no `updateShape`, no `tick`, no `randomTick`, no `scheduleTick` reference and implements no interface
  (`javap -v`: `interfaces: 0, fields: 2, methods: 14`; a grep of the verbose dump for `scheduleTick|updateShape|registerDefaultState|canSurvive|randomTick|SimpleWaterloggedBlock` finds nothing).
- NF `BlockBehaviour.updateShape` (the inherited default) returns the state unchanged; NF `BlockBehaviour.neighborChanged` only sends a debug packet:

```
  protected net.minecraft.world.level.block.state.BlockState updateShape(net.minecraft.world.level.block.state.BlockState, net.minecraft.core.Direction, net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.LevelAccessor, net.minecraft.co
    Code:
       0: aload_1
       1: areturn

  protected void neighborChanged(net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.Level, net.minecraft.core.BlockPos, net.minecraft.world.level.block.Block, net.minecraft.core.BlockPos, boolean);
    Code:
       0: aload_2
       1: aload_3
       2: invokestatic  #148                // Method net/minecraft/network/protocol/game/DebugPackets.sendNeighborsUpdatePacket:(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;)V
       5: return
```

- Water only spreads from `FluidState.tick`, and the only callers are NF `ServerLevel.tickFluid` (a scheduled fluid tick) and
  `LevelChunk.postProcessGeneration` (world generation):

```
  private void tickFluid(net.minecraft.core.BlockPos, net.minecraft.world.level.material.Fluid);
    Code:
       0: aload_0
       1: aload_1
       2: invokevirtual #1205               // Method getFluidState:(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/material/FluidState;
       5: astore_3
       6: aload_3
       7: aload_2
       8: invokevirtual #1208               // Method net/minecraft/world/level/material/FluidState.is:(Lnet/minecraft/world/level/material/Fluid;)Z
      11: ifeq          20
      14: aload_3
      15: aload_0
      16: aload_1
      17: invokevirtual #1211               // Method net/minecraft/world/level/material/FluidState.tick:(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;)V
      20: return
```

- Classes in SRG that reference `scheduleTick(BlockPos, Fluid, int)` (tools/scan_desc.py, 54 hits): the declaring interface LevelAccessor, LiquidBlock, FlowingFluid,
  SimpleWaterloggedBlock (placeLiquid), 46 individual vanilla block classes (their own waterlogging code), and 4 worldgen/structure classes (GeodeFeature, SpringFeature,
  StructurePiece, NetherFortressPieces$CastleEntrance). Not Level, LevelChunk, ServerLevel, SetBlockCommand, FillCommand, BlockInput or StructureTemplate.
  None is on the `setblock` path: SRG `SetBlockCommand.setBlock` -> `BlockInput.place(level, pos, 2)` -> `Block.updateFromNeighbourShapes` ->
  `ServerLevel.setBlock` -> NF `LevelChunk.setBlockState`, then `ServerLevel.blockUpdated`.
- Water has no random tick: NF `Fluid.isRandomlyTicking()` is `iconst_0; ireturn` and SRG `WaterFluid` does not override it.
- Mods: a scan of all 334 mod jars (nested jars included) for mixin classes that schedule a fluid tick finds three, all specific to
  their own case: amendments `SkullBlockMixin`, tfmg `FluidPipeBlockMixin`, and C2ME `fluid_postprocessing.MixinWorldChunk`
  (`redirectFluidScheduledTick`: turns the worldgen post-processing fluid tick into `scheduleTick(pos, fluid, 1)`; only positions in a
  chunk's worldgen `PostProcessing` list). ($S/wf/megatorch/scan_mixin_fluidtick.out.txt)

Run-1 world ($S/run1/world/region), all 13 torches, read with tools/q1_run1.py ($S/wf/megatorch/q1_run1.out.txt):

| torch | block state | y68 / y69 below | water, ice, lava or other waterlogged block within +-6 (x,z), y 64..74 | pending `fluid_ticks` in its chunk |
|---|---|---|---|---|

| -1028 70 4636 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 4691 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 4746 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 4801 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 4855 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 4910 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 4965 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1028 70 5020 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1127 70 4751 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1127 70 4789 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1127 70 4827 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1127 70 4865 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |

| -1127 70 4903 | torchmaster:megatorch {waterlogged: true} | grass_block / air | none | 0 |


Also 0 pending fluid ticks in the 3x3 chunk neighbourhood of every torch ($S/wf/megatorch/q1_fluidticks.out.txt), while 150 other
chunks of that world do hold pending `fluid_ticks` (so the key is read correctly). So no fluid tick was scheduled by the placement.
Limits of this observation: the torches were set by function p111, the chain ended 9 ticks later (p111 -> p112 -> p113 -> p114, each `schedule ... 3t`; p114 removes the forceloads) and the
server was stopped about a second after that (console $S/labsrv/out.txt: `Running function terra:start` 07:41:12, `No force loaded chunks`
07:41:44, `Stopping the server` 07:41:45; level Time 558980, torch chunks LastUpdate 558968 or 558980). No player was online, so no
random ticks ran. A water tick has a 5-tick delay, so a scheduled one would have fired or be stored as pending; neither is the case.
The torches float: grass at y 68, AIR at y 69, torch at y 70 (the template was not placed).

### Q1d. Breaking a waterlogged torch leaves a real water source block, and that one flows

UNI `IBlockExtension.onDestroyedByPlayer` (the torch does not override it) and NF `Level.removeBlock` / `Level.destroyBlock`:

```
  private boolean removeBlock(net.minecraft.core.BlockPos, net.minecraft.world.level.block.state.BlockState, boolean);
    Code:
      16: invokevirtual #382                // Method net/minecraft/server/level/ServerLevel.getFluidState:(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/material/FluidState;
      19: invokevirtual #386                // Method net/minecraft/world/level/block/state/BlockState.onDestroyedByPlayer:(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/entity/player/Player;ZLnet/minecraft/world/level/mate

  public default boolean onDestroyedByPlayer(net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.Level, net.minecraft.core.BlockPos, net.minecraft.world.entity.player.Player, boolean, net.minecraft.world.level.material.FluidState);
    Code:
       0: aload_2
       1: invokevirtual #64                 // Method net/minecraft/world/level/Level.isClientSide:()Z
       4: ifeq          20
       7: aload_2
       8: aload_3
       9: aload         6
      11: invokevirtual #69                 // Method net/minecraft/world/level/material/FluidState.createLegacyBlock:()Lnet/minecraft/world/level/block/state/BlockState;
      14: bipush        11
      16: invokevirtual #75                 // Method net/minecraft/world/level/Level.setBlock:(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z
      19: ireturn
      20: aload_2
      21: aload_3
      22: iconst_0
      23: invokevirtual #79                 // Method net/minecraft/world/level/Level.removeBlock:(Lnet/minecraft/core/BlockPos;Z)Z
      26: ireturn

  public boolean removeBlock(net.minecraft.core.BlockPos, boolean);
    Code:
       0: aload_0
       1: aload_1
       2: invokevirtual #323                // Method getFluidState:(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/material/FluidState;
       5: astore_3
       6: aload_0
       7: aload_1
       8: aload_3
       9: invokevirtual #327                // Method net/minecraft/world/level/material/FluidState.createLegacyBlock:()Lnet/minecraft/world/level/block/state/BlockState;
      12: iconst_3
      13: iload_2
      14: ifeq          22
      17: bipush        64
      19: goto          23
      22: iconst_0
      23: ior
      24: invokevirtual #333                // Method setBlock:(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;I)Z
      27: ireturn

  public boolean destroyBlock(net.minecraft.core.BlockPos, boolean, net.minecraft.world.entity.Entity, int);
    Code:
      19: invokevirtual #323                // Method getFluidState:(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/material/FluidState;
      88: invokevirtual #327                // Method net/minecraft/world/level/material/FluidState.createLegacyBlock:()Lnet/minecraft/world/level/block/state/BlockState;
      94: invokevirtual #226                // Method setBlock:(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;II)Z
```

SRG `WaterFluid.createLegacyBlock` = `Blocks.WATER` with the level of the fluid (source = 0); NF `LiquidBlock.onPlace` then schedules the fluid tick:

```
  public net.minecraft.world.level.block.state.BlockState createLegacyBlock(net.minecraft.world.level.material.FluidState);
    Code:
       0: getstatic     #190                // Field net/minecraft/world/level/block/Blocks.WATER:Lnet/minecraft/world/level/block/Block;
       3: invokevirtual #194                // Method net/minecraft/world/level/block/Block.defaultBlockState:()Lnet/minecraft/world/level/block/state/BlockState;
       6: getstatic     #200                // Field net/minecraft/world/level/block/LiquidBlock.LEVEL:Lnet/minecraft/world/level/block/state/properties/IntegerProperty;
       9: aload_1
      10: invokestatic  #204                // Method getLegacyLevel:(Lnet/minecraft/world/level/material/FluidState;)I
      13: invokestatic  #210                // Method java/lang/Integer.valueOf:(I)Ljava/lang/Integer;
      16: invokevirtual #214                // Method net/minecraft/world/level/block/state/BlockState.setValue:(Lnet/minecraft/world/level/block/state/properties/Property;Ljava/lang/Comparable;)Ljava/lang/Object;
      19: checkcast     #155                // class net/minecraft/world/level/block/state/BlockState
      22: areturn

  protected void onPlace(net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.Level, net.minecraft.core.BlockPos, net.minecraft.world.level.block.state.BlockState, boolean);
    Code:
       0: aload_2
       1: aload_3
       2: invokestatic  #168                // Method net/neoforged/neoforge/fluids/FluidInteractionRegistry.canInteract:(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;)Z
       5: ifne          28
       8: aload_2
       9: aload_3
      10: aload_1
      11: invokevirtual #103                // Method net/minecraft/world/level/block/state/BlockState.getFluidState:()Lnet/minecraft/world/level/material/FluidState;
      14: invokevirtual #146                // Method net/minecraft/world/level/material/FluidState.getType:()Lnet/minecraft/world/level/material/Fluid;
      17: aload_0
      18: getfield      #13                 // Field fluid:Lnet/minecraft/world/level/material/FlowingFluid;
      21: aload_2
      22: invokevirtual #174                // Method net/minecraft/world/level/material/FlowingFluid.getTickDelay:(Lnet/minecraft/world/level/LevelReader;)I
      25: invokevirtual #178                // Method net/minecraft/world/level/Level.scheduleTick:(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/material/Fluid;I)V
      28: return
```

So: the owner (or anything that calls `destroyBlock`, e.g. `setblock ... destroy`) breaks a pack-placed waterlogged torch -> a water
source block stands in its place and spreads over the airbase floor. Putting the torch back into that water gives waterlogged=true again
(`getStateForPlacement`, Q1a). A command replacement (`setblock`/`fill` with another block or state) does not leave water: it swaps the state directly.

### Q1e. The grass block directly under a waterlogged torch turns to dirt

NF `SpreadingSnowyDirtBlock.canBeGrass` / `randomTick`:

```
  private static boolean canBeGrass(net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.LevelReader, net.minecraft.core.BlockPos);
    Code:
       0: aload_2
       1: invokevirtual #7                  // Method net/minecraft/core/BlockPos.above:()Lnet/minecraft/core/BlockPos;
       4: astore_3
       5: aload_1
       6: aload_3
       7: invokeinterface #13,  2           // InterfaceMethod net/minecraft/world/level/LevelReader.getBlockState:(Lnet/minecraft/core/BlockPos;)Lnet/minecraft/world/level/block/state/BlockState;
      12: astore        4
      14: aload         4
      16: getstatic     #19                 // Field net/minecraft/world/level/block/Blocks.SNOW:Lnet/minecraft/world/level/block/Block;
      19: invokevirtual #25                 // Method net/minecraft/world/level/block/state/BlockState.is:(Lnet/minecraft/world/level/block/Block;)Z
      22: ifeq          45
      25: aload         4
      27: getstatic     #31                 // Field net/minecraft/world/level/block/SnowLayerBlock.LAYERS:Lnet/minecraft/world/level/block/state/properties/IntegerProperty;
      30: invokevirtual #37                 // Method net/minecraft/world/level/block/state/BlockState.getValue:(Lnet/minecraft/world/level/block/state/properties/Property;)Ljava/lang/Comparable;
      33: checkcast     #41                 // class java/lang/Integer
      36: invokevirtual #43                 // Method java/lang/Integer.intValue:()I
      39: iconst_1
      40: if_icmpne     45
      43: iconst_1
      44: ireturn
      45: aload         4
      47: invokevirtual #47                 // Method net/minecraft/world/level/block/state/BlockState.getFluidState:()Lnet/minecraft/world/level/material/FluidState;
      50: invokevirtual #51                 // Method net/minecraft/world/level/material/FluidState.getAmount:()I
      53: bipush        8
      55: if_icmpne     60
      58: iconst_0
      59: ireturn
      60: aload_1
      61: aload_0
      62: aload_2
      63: aload         4
      65: aload_3
      66: getstatic     #56                 // Field net/minecraft/core/Direction.UP:Lnet/minecraft/core/Direction;
      69: aload         4
      71: aload_1
      72: aload_3
      73: invokevirtual #62                 // Method net/minecraft/world/level/block/state/BlockState.getLightBlock:(Lnet/minecraft/world/level/BlockGetter;Lnet/minecraft/core/BlockPos;)I
      76: invokestatic  #66                 // Method net/minecraft/world/level/lighting/LightEngine.getLightBlockInto:(Lnet/minecraft/world/level/BlockGetter;Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/l
      79: istore        5
      81: iload         5
      83: aload_1
      84: invokeinterface #72,  1           // InterfaceMethod net/minecraft/world/level/LevelReader.getMaxLightLevel:()I
      89: if_icmpge     96
      92: iconst_1
      93: goto          97
      96: iconst_0
      97: ireturn

  protected void randomTick(net.minecraft.world.level.block.state.BlockState, net.minecraft.server.level.ServerLevel, net.minecraft.core.BlockPos, net.minecraft.util.RandomSource);
    Code:
       0: aload_1
       1: aload_2
       2: aload_3
       3: invokestatic  #75                 // Method canBeGrass:(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/LevelReader;Lnet/minecraft/core/BlockPos;)Z
       6: ifne          34
       9: aload_2
      10: aload_3
      11: iconst_1
      12: invokevirtual #93                 // Method net/minecraft/server/level/ServerLevel.isAreaLoaded:(Lnet/minecraft/core/BlockPos;I)Z
      15: ifne          19
      18: return
      19: aload_2
      20: aload_3
      21: getstatic     #99                 // Field net/minecraft/world/level/block/Blocks.DIRT:Lnet/minecraft/world/level/block/Block;
      24: invokevirtual #102                // Method net/minecraft/world/level/block/Block.defaultBlockState:()Lnet/minecraft/world/level/block/state/BlockState;
    ...
```

Block above has fluid amount 8 -> `canBeGrass` false -> the grass block becomes `minecraft:dirt` at its next random tick (needs a player in
range). With waterlogged=false the fluid amount is 0 and the light test passes (torch `getLightBlock` = 0: TM `propagatesSkylightDown`
returns `iconst_1`; NF `BlockBehaviour.getLightBlock` = `isSolidRender ? max : propagatesSkylightDown ? 0 : 1`), so the grass stays.
Not observable in run 1 (torches floated over air; no player, so no random ticks).

### Q1f. Other effects of the water fluid state

- Entities overlapping the torch cell are "in water": NF `Entity.updateFluidHeightAndDoFluidPushing` reads `Level.getFluidState(pos)` per cell.
- The client draws the fluid of any block whose fluid state is not empty (NF patch set, client class `SectionCompiler.compile`):

```
     164: invokevirtual #120                // Method net/minecraft/world/level/block/state/BlockState.getFluidState:()Lnet/minecraft/world/level/material/FluidState;
     171: invokevirtual #124                // Method net/minecraft/world/level/material/FluidState.isEmpty:()Z
     174: ifne          212
     179: invokestatic  #129                // Method net/minecraft/client/renderer/ItemBlockRenderTypes.getRenderLayer:(Lnet/minecraft/world/level/material/FluidState;)Lnet/minecraft/client/renderer/RenderType;
     209: invokevirtual #139                // Method net/minecraft/client/renderer/block/BlockRenderDispatcher.renderLiquid:(Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/BlockAndTintGetter;Lcom/mojang/blaze3d/vertex/Ve
```

  So each waterlogged torch is drawn inside a cube of still water. (Client code read from the lab's NeoForge jar; not seen on a screen.)
- The torch is not a `LiquidBlockContainer`/`BucketPickup` (no interfaces): a bucket cannot take the water out, and outside water cannot
  enter a dry torch (the block `blocksMotion()`: collision box 4 x 16 x 4 px has Y size 1.0, NF `BlockStateBase.calculateSolid`).

## Q2. The owner's existing mega torches (what a player-placed torch gets)

Whole-file scans for any `torchmaster:` block (tools/scan_torch.py; outputs q2_fresh_scan.out.txt, q2_hv_scan.out.txt) and point reads (q2_points.out.txt):

| position | $S/hv/region (23:31 PT copy, 4 region files) | $S/fresh/region (23:52 PT copy, 6 region files) |
|---|---|---|
| -1167 72 4830 | megatorch {waterlogged: false}, on grass_block | **air** (grass_block below) |
| -1189 77 4829 | megatorch {waterlogged: false}, on grass_block | **air** (grass_block below) |
| -1229 101 4858 | megatorch {waterlogged: false}, on grass_block | **air** (grass_block below) |
| -1234 69 4857 | megatorch {waterlogged: false}, on stone | megatorch {waterlogged: false}, on stone |
| -1236 69 4738 | air (stone below) | megatorch {waterlogged: false}, on stone |
| -1237 85 4946 (not in the question's list) | air (grass_block below) | megatorch {waterlogged: false}, on grass_block |

- hv holds exactly 4 Torchmaster blocks, fresh exactly 3; every one is `torchmaster:megatorch {waterlogged: false}`. No dread lamp, no feral flare lantern.
- So the five positions in the question are the union of two copies. In the newest copy only (-1234,69,4857) and (-1236,69,4738) exist,
  plus one the list does not have: (-1237,85,4946). The owner removed three torches and set two new ones between 23:31 and 23:52 PT.
- No water within one block of any of them. All six player-placed positions read waterlogged=false: that is the state the pack must write.
- None of the three current torches is inside the run-1 pack's forceloaded box (x -1219..-938); they are west of it. The pack's replace tags do not contain the torch (Q5).

## Q3. Registration and removal

### Q3a. Code

TM `EntityBlockingLightBlock.onPlace` / `onRemove` and their lambdas:

```
  public void onPlace(net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.Level, net.minecraft.core.BlockPos, net.minecraft.world.level.block.state.BlockState, boolean);
    Code:
       0: aload_0
       1: aload_1
       2: aload_2
       3: aload_3
       4: aload         4
       6: iload         5
       8: invokespecial #158                // Method net/minecraft/world/level/block/Block.onPlace:(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockSta
      11: aload_2
      12: invokestatic  #162                // Method net/xalcon/torchmaster/Torchmaster.getRegistryForLevel:(Lnet/minecraft/world/level/Level;)Ljava/util/Optional;
      15: aload_0
      16: aload_3
      17: invokedynamic #168,  0            // InvokeDynamic #0:accept:(Lnet/xalcon/torchmaster/blocks/EntityBlockingLightBlock;Lnet/minecraft/core/BlockPos;)Ljava/util/function/Consumer;
      22: invokevirtual #172                // Method java/util/Optional.ifPresent:(Ljava/util/function/Consumer;)V
      25: return

  private void lambda$onPlace$0(net.minecraft.core.BlockPos, net.xalcon.torchmaster.logic.entityblocking.IBlockingLightManager);
    Code:
       0: aload_2
       1: aload_0
       2: getfield      #7                  // Field lightType:Lnet/xalcon/torchmaster/blocks/LightType;
       5: getfield      #182                // Field net/xalcon/torchmaster/blocks/LightType.KeyFactory:Ljava/util/function/Function;
       8: aload_1
       9: invokeinterface #186,  2          // InterfaceMethod java/util/function/Function.apply:(Ljava/lang/Object;)Ljava/lang/Object;
      14: checkcast     #192                // class java/lang/String
      17: aload_0
      18: getfield      #7                  // Field lightType:Lnet/xalcon/torchmaster/blocks/LightType;
      21: getfield      #200                // Field net/xalcon/torchmaster/blocks/LightType.LightFactory:Ljava/util/function/Function;
      24: aload_1
      25: invokeinterface #186,  2          // InterfaceMethod java/util/function/Function.apply:(Ljava/lang/Object;)Ljava/lang/Object;
      30: checkcast     #203                // class net/xalcon/torchmaster/logic/entityblocking/IEntityBlockingLight
      33: invokeinterface #205,  3          // InterfaceMethod net/xalcon/torchmaster/logic/entityblocking/IBlockingLightManager.registerLight:(Ljava/lang/String;Lnet/xalcon/torchmaster/logic/entityblocking/IEntityBlockingLight;)V
      38: return

  public void onRemove(net.minecraft.world.level.block.state.BlockState, net.minecraft.world.level.Level, net.minecraft.core.BlockPos, net.minecraft.world.level.block.state.BlockState, boolean);
    Code:
       0: aload_2
       1: invokestatic  #162                // Method net/xalcon/torchmaster/Torchmaster.getRegistryForLevel:(Lnet/minecraft/world/level/Level;)Ljava/util/Optional;
       4: aload_0
       5: aload_3
       6: invokedynamic #178,  0            // InvokeDynamic #1:accept:(Lnet/xalcon/torchmaster/blocks/EntityBlockingLightBlock;Lnet/minecraft/core/BlockPos;)Ljava/util/function/Consumer;
      11: invokevirtual #172                // Method java/util/Optional.ifPresent:(Ljava/util/function/Consumer;)V
      14: aload_0
      15: aload_1
      16: aload_2
      17: aload_3
      18: aload         4
      20: iload         5
      22: invokespecial #179                // Method net/minecraft/world/level/block/Block.onRemove:(Lnet/minecraft/world/level/block/state/BlockState;Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockSt
      25: return

  private void lambda$onRemove$1(net.minecraft.core.BlockPos, net.xalcon.torchmaster.logic.entityblocking.IBlockingLightManager);
    Code:
       0: aload_2
       1: aload_0
       2: getfield      #7                  // Field lightType:Lnet/xalcon/torchmaster/blocks/LightType;
       5: getfield      #182                // Field net/xalcon/torchmaster/blocks/LightType.KeyFactory:Ljava/util/function/Function;
       8: aload_1
       9: invokeinterface #186,  2          // InterfaceMethod java/util/function/Function.apply:(Ljava/lang/Object;)Ljava/lang/Object;
      14: checkcast     #192                // class java/lang/String
      17: invokeinterface #194,  2          // InterfaceMethod net/xalcon/torchmaster/logic/entityblocking/IBlockingLightManager.unregisterLight:(Ljava/lang/String;)V
      22: return
```

Neither method looks at the old/new state: every `onPlace` registers, every `onRemove` unregisters.
Key and light (TM `LightType`, javap -v bootstrap arguments): key = `MT_\u0001_\u0001_\u0001` filled with x, y, z -> `MT_x_y_z`; light = `MegatorchEntityBlockingLight::new(BlockPos)`.

TM `Torchmaster.getRegistryForLevel` (per dimension, name `torchmaster_lights_` + `dimension().location().toDebugFileName()` -> file `data/torchmaster_lights_minecraft_overworld.dat`):

```
  public static java.util.Optional<net.xalcon.torchmaster.logic.entityblocking.IBlockingLightManager> getRegistryForLevel(net.minecraft.world.level.Level);
    Code:
       0: aload_0
       1: instanceof    #97                 // class net/minecraft/server/level/ServerLevel
       4: ifeq          46
       7: aload_0
       8: checkcast     #97                 // class net/minecraft/server/level/ServerLevel
      11: astore_1
      12: aload_0
      13: invokevirtual #99                 // Method net/minecraft/world/level/Level.dimension:()Lnet/minecraft/resources/ResourceKey;
      16: invokevirtual #105                // Method net/minecraft/resources/ResourceKey.location:()Lnet/minecraft/resources/ResourceLocation;
      19: invokevirtual #111                // Method net/minecraft/resources/ResourceLocation.toDebugFileName:()Ljava/lang/String;
      22: astore_2
      23: aload_1
      24: invokevirtual #116                // Method net/minecraft/server/level/ServerLevel.getDataStorage:()Lnet/minecraft/world/level/storage/DimensionDataStorage;
      27: getstatic     #120                // Field net/xalcon/torchmaster/logic/entityblocking/FilteredLightManager.Factory:Lnet/minecraft/world/level/saveddata/SavedData$Factory;
      30: aload_2
      31: invokedynamic #126,  0            // InvokeDynamic #0:makeConcatWithConstants:(Ljava/lang/String;)Ljava/lang/String;
      36: invokevirtual #130                // Method net/minecraft/world/level/storage/DimensionDataStorage.computeIfAbsent:(Lnet/minecraft/world/level/saveddata/SavedData$Factory;Ljava/lang/String;)Lnet/minecraft/world/level/saveddata/SavedData;
      39: checkcast     #136                // class net/xalcon/torchmaster/logic/entityblocking/IBlockingLightManager
      42: invokestatic  #138                // Method java/util/Optional.of:(Ljava/lang/Object;)Ljava/util/Optional;
      45: areturn
      46: invokestatic  #144                // Method java/util/Optional.empty:()Ljava/util/Optional;
      49: areturn
```

TM `FilteredLightManager` (a `SavedData`): a HashMap; register = put + setDirty, unregister = remove + setDirty:

```
  public void registerLight(java.lang.String, net.xalcon.torchmaster.logic.entityblocking.IEntityBlockingLight);
    Code:
       0: aload_0
       1: getfield      #10                 // Field lights:Ljava/util/Map;
       4: aload_1
       5: aload_2
       6: invokeinterface #48,  3           // InterfaceMethod java/util/Map.put:(Ljava/lang/Object;Ljava/lang/Object;)Ljava/lang/Object;
      11: pop
      12: aload_0
      13: invokevirtual #52                 // Method setDirty:()V
      16: return

  public void unregisterLight(java.lang.String);
    Code:
       0: aload_0
       1: getfield      #10                 // Field lights:Ljava/util/Map;
       4: aload_1
       5: invokeinterface #55,  2           // InterfaceMethod java/util/Map.remove:(Ljava/lang/Object;)Ljava/lang/Object;
      10: pop
      11: aload_0
      12: invokevirtual #52                 // Method setDirty:()V
      15: return
```

The game calls both hooks on every server-side block change, NF `LevelChunk.setBlockState` (same in the vanilla class except for the `captureBlockSnapshots` test):

```
  public net.minecraft.world.level.block.state.BlockState setBlockState(net.minecraft.core.BlockPos, net.minecraft.world.level.block.state.BlockState, boolean);
    Code:
      81: if_acmpne     86
      84: aconst_null
      85: areturn
     313: getfield      #472                // Field net/minecraft/world/level/Level.isClientSide:Z
     316: ifne          334
     328: invokevirtual #475                // Method net/minecraft/world/level/block/state/BlockState.onRemove:(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;Z)V
     370: ifne          375
     373: aconst_null
     374: areturn
     379: getfield      #472                // Field net/minecraft/world/level/Level.isClientSide:Z
     382: ifne          407
     389: getfield      #486                // Field net/minecraft/world/level/Level.captureBlockSnapshots:Z
     392: ifne          407
     404: invokevirtual #489                // Method net/minecraft/world/level/block/state/BlockState.onPlace:(Lnet/minecraft/world/level/Level;Lnet/minecraft/core/BlockPos;Lnet/minecraft/world/level/block/state/BlockState;Z)V
```

Reading: `if (old == new) return null;` ... `if (!level.isClientSide) old.onRemove(level, pos, new, moving);` ... `if (!section.getBlockState().is(newBlock)) return null;`
`if (!level.isClientSide && !level.captureBlockSnapshots) new.onPlace(level, pos, old, moving);`

Callers of the registry methods inside TM (tools/scan_desc.py): `registerLight` and `unregisterLight` are referenced only by
`EntityBlockingLightBlock` (plus the interface and the manager itself). Loading a chunk registers nothing.

### Q3b. Answers

- Placed by `setblock` inside a function: REGISTERED. Path: SetBlockCommand -> BlockInput.place -> ServerLevel.setBlock -> LevelChunk.setBlockState -> `onPlace` -> `registerLight`.
  In NeoForge's own code `captureBlockSnapshots` is set to true in one place only, UNI `CommonHooks.onPlaceItemIntoWorld` (around `Item.useOn`, i.e. a player or machine using an item; it then calls `BlockState.onPlace` itself for each captured block), so it is false while a function runs.
  Proof in data: run 1 placed 13 by `setblock` in the scheduled function p111 and the registry file holds those 13.
- Replaced by `fill` / `setblock` / a structure template, broken by a player (UNI `IBlockExtension.onDestroyedByPlayer` -> `Level.removeBlock` -> `setBlock`), blown up
  (UNI `IBlockExtension.onBlockExploded` -> `Level.setBlock(pos, AIR, 3)`): UNREGISTERED, because all of these end in `LevelChunk.setBlockState` -> `old.onRemove` -> `unregisterLight`.
  (Code only; run 1 removed no torch, so there is no world data for this path.)
- megatorch -> megatorch with another state (e.g. `setblock ... torchmaster:megatorch[waterlogged=false]` onto a waterlogged one): `onRemove` then `onPlace`, so it ends registered. Same state again: no change, `setblock` reports "Could not set the block", registry untouched.

### Q3c. The run-1 registry file

$S/run1/world/data/torchmaster_lights_minecraft_overworld.dat (241 bytes gzip, 915 bytes NBT, DataVersion 3955), read with tools/q3_registry.py:

```
== /tmp/claude-0/s/964308353904/scratchpad/run1/world/data/torchmaster_lights_minecraft_overworld.dat bytes 241 head b'1f8b0800'
   uncompressed bytes 915
   top keys ['data', 'DataVersion'] DataVersion 3955
   data keys ['lights']
   lights count 13
      {'pos': (-1127, 70, 4903), '_type': 'megatorch', '_key': 'MT_-1127_70_4903'}
      {'pos': (-1127, 70, 4827), '_type': 'megatorch', '_key': 'MT_-1127_70_4827'}
      {'pos': (-1127, 70, 4751), '_type': 'megatorch', '_key': 'MT_-1127_70_4751'}
      {'pos': (-1028, 70, 4855), '_type': 'megatorch', '_key': 'MT_-1028_70_4855'}
      {'pos': (-1028, 70, 4910), '_type': 'megatorch', '_key': 'MT_-1028_70_4910'}
      {'pos': (-1028, 70, 4965), '_type': 'megatorch', '_key': 'MT_-1028_70_4965'}
      {'pos': (-1127, 70, 4789), '_type': 'megatorch', '_key': 'MT_-1127_70_4789'}
      {'pos': (-1127, 70, 4865), '_type': 'megatorch', '_key': 'MT_-1127_70_4865'}
      {'pos': (-1028, 70, 4636), '_type': 'megatorch', '_key': 'MT_-1028_70_4636'}
      {'pos': (-1028, 70, 4746), '_type': 'megatorch', '_key': 'MT_-1028_70_4746'}
      {'pos': (-1028, 70, 4801), '_type': 'megatorch', '_key': 'MT_-1028_70_4801'}
      {'pos': (-1028, 70, 4691), '_type': 'megatorch', '_key': 'MT_-1028_70_4691'}
      {'pos': (-1028, 70, 5020), '_type': 'megatorch', '_key': 'MT_-1028_70_5020'}
```

- Exactly the 13 run-1 torches (8 at x -1028, 5 at x -1127), keys `MT_x_y_z`, `_type: megatorch`.
- It does NOT list the owner's four older torches, although their blocks are in that world (tools/scan_torch.py on run1: 17 megatorch blocks = 4 `waterlogged=false` + 13 `waterlogged=true`)
  and three of them stood in chunks the pack force-loaded (forceload box = chunks x -77..-59, z 285..319; (-1229,101,4858) = chunk -77,303; (-1189,77,4829) = -75,301; (-1167,72,4830) = -73,301; (-1234,69,4857) = chunk -78, one outside).
  Reason: the lab world was started from region files without the real world's `data/` folder, and only `onPlace` registers. In the lab those four blocks are inert.
- The real server's own registry file (world4/data/torchmaster_lights_minecraft_overworld.dat) is not in this container: NOT READ.

### Q3d. No cleanup, no rebuild

TM `FilteredLightManager.onGlobalTick` calls `cleanupCheck` on every light and throws the result away (`pop`); and it is never called at all:
the only caller chain is `MinecraftServerMixin.torchmaster_tickServer_tail` -> `TorchmasterEventHandler.onServerLevelTickEnd`, and both mixin
config files in the jar list no mixins:

```
  public void onGlobalTick(net.minecraft.world.level.Level);
    Code:
       0: aload_0
       1: getfield      #10                 // Field lights:Ljava/util/Map;
       4: invokeinterface #16,  1           // InterfaceMethod java/util/Map.values:()Ljava/util/Collection;
       9: invokeinterface #22,  1           // InterfaceMethod java/util/Collection.iterator:()Ljava/util/Iterator;
      14: astore_2
      15: aload_2
      16: invokeinterface #28,  1           // InterfaceMethod java/util/Iterator.hasNext:()Z
      21: ifeq          45
      24: aload_2
      25: invokeinterface #34,  1           // InterfaceMethod java/util/Iterator.next:()Ljava/lang/Object;
      30: checkcast     #38                 // class net/xalcon/torchmaster/logic/entityblocking/IEntityBlockingLight
      33: astore_3
      34: aload_3
      35: aload_1
      36: invokeinterface #72,  2           // InterfaceMethod net/xalcon/torchmaster/logic/entityblocking/IEntityBlockingLight.cleanupCheck:(Lnet/minecraft/world/level/Level;)Z
      41: pop
      42: goto          15
      45: return
```
```
torchmaster.mixins.json:          "mixins": [], "client": [ ], "server": []
torchmaster.neoforge.mixins.json: "mixins": [], "client": [ ], "server": []
```

`FilteredLightManager.load` rebuilds the map from the file only (`lights` list -> `_key`, `_type`, `pos`); it never looks at the world. Consequences:
- a registry entry whose block has gone without `onRemove` (region files restored or edited while `data/` stays) keeps blocking spawns in its cube with no torch to break;
- a torch block that is not in the file (`data/` restored or lost while the region files stay) does nothing; fix = break it and place it again.
The registry is written with the normal world save (SavedData `setDirty`); NF `DimensionDataStorage.readTagFromDisk` skips the data fixer when the type is null (`aload_2; ifnull`), so the file loads again after a restart.

## Q4. Coverage

TM `MegatorchEntityBlockingLight.shouldBlockEntityType` and `IDistanceLogic.Cubic` (= `lambda$static$0`, javap -v bootstrap method 0):

```
  public boolean shouldBlockEntityType(net.minecraft.world.entity.EntityType<?>, net.minecraft.world.level.Level, net.minecraft.world.phys.Vec3, net.minecraft.world.entity.MobSpawnType);
    Code:
       0: getstatic     #13                 // Field net/xalcon/torchmaster/Torchmaster.MegaTorchFilterRegistry:Lnet/xalcon/torchmaster/EntityFilterList;
       3: aload_1
       4: invokestatic  #19                 // Method net/minecraft/world/entity/EntityType.getKey:(Lnet/minecraft/world/entity/EntityType;)Lnet/minecraft/resources/ResourceLocation;
       7: invokevirtual #25                 // Method net/xalcon/torchmaster/EntityFilterList.containsEntity:(Lnet/minecraft/resources/ResourceLocation;)Z
      10: ifeq          57
      13: getstatic     #31                 // Field net/xalcon/torchmaster/logic/IDistanceLogic.Cubic:Lnet/xalcon/torchmaster/logic/IDistanceLogic;
      16: aload_3
      17: getfield      #37                 // Field net/minecraft/world/phys/Vec3.x:D
      20: aload_3
      21: getfield      #43                 // Field net/minecraft/world/phys/Vec3.y:D
      24: aload_3
      25: getfield      #46                 // Field net/minecraft/world/phys/Vec3.z:D
      28: aload_0
      29: getfield      #7                  // Field pos:Lnet/minecraft/core/BlockPos;
      32: getstatic     #49                 // Field net/xalcon/torchmaster/platform/Services.PLATFORM:Lnet/xalcon/torchmaster/platform/services/IPlatformHelper;
      35: invokeinterface #55,  1           // InterfaceMethod net/xalcon/torchmaster/platform/services/IPlatformHelper.getConfig:()Lnet/xalcon/torchmaster/config/ITorchmasterConfig;
      40: invokeinterface #61,  1           // InterfaceMethod net/xalcon/torchmaster/config/ITorchmasterConfig.getMegaTorchRadius:()I
      45: invokeinterface #67,  9           // InterfaceMethod net/xalcon/torchmaster/logic/IDistanceLogic.isPositionInRange:(DDDLnet/minecraft/core/BlockPos;I)Z
      50: ifeq          57
      53: iconst_1
      54: goto          58
      57: iconst_0
      58: ireturn

  private static boolean lambda$static$0(double, double, double, net.minecraft.core.BlockPos, int);
    Code:
       0: aload         6
       2: invokevirtual #1                  // Method net/minecraft/core/BlockPos.getX:()I
       5: iload         7
       7: isub
       8: i2d
       9: dstore        8
      11: aload         6
      13: invokevirtual #9                  // Method net/minecraft/core/BlockPos.getY:()I
      16: iload         7
      18: isub
      19: i2d
      20: dstore        10
      22: aload         6
      24: invokevirtual #18                 // Method net/minecraft/core/BlockPos.getZ:()I
      27: iload         7
      29: isub
      30: i2d
      31: dstore        12
      33: aload         6
      35: invokevirtual #1                  // Method net/minecraft/core/BlockPos.getX:()I
      38: iload         7
      40: iadd
      41: iconst_1
      42: iadd
      43: i2d
      44: dstore        14
      46: aload         6
      48: invokevirtual #9                  // Method net/minecraft/core/BlockPos.getY:()I
      51: iload         7
      53: iadd
      54: iconst_1
      55: iadd
      56: i2d
      57: dstore        16
      59: aload         6
      61: invokevirtual #18                 // Method net/minecraft/core/BlockPos.getZ:()I
      64: iload         7
      66: iadd
      67: iconst_1
      68: iadd
      69: i2d
      70: dstore        18
      72: dload         8
      74: dload_0
      75: dcmpg
      76: ifgt          120
      79: dload         14
      81: dload_0
      82: dcmpl
      83: iflt          120
      86: dload         10
      88: dload_2
      89: dcmpg
      90: ifgt          120
      93: dload         16
      95: dload_2
      96: dcmpl
      97: iflt          120
     100: dload         12
     102: dload         4
     104: dcmpg
     105: ifgt          120
     108: dload         18
     110: dload         4
     112: dcmpl
     113: iflt          120
     116: iconst_1
     117: goto          121
     120: iconst_0
     121: ireturn
```

Arguments: (posX slot 0, posY slot 2, posZ slot 4, torch BlockPos slot 6, range slot 7). Locals: 8 = torchX - range, 10 = torchY - range,
12 = torchZ - range, 14 = torchX + range + 1, 16 = torchY + range + 1, 18 = torchZ + range + 1. The six tests: `min > pos -> false` (`dcmpg; ifgt`) and
`max < pos -> false` (`dcmpl; iflt`), so the position passes when `torch - R <= pos <= torch + R + 1` on every axis, both ends included.

The position is the mob's own position at the check (UNI `MobSpawnEvent$PositionCheck.<init>`: `Mob.getX()/getY()/getZ()`); NF `NaturalSpawner.spawnCategoryForPosition`
puts the mob at block x + 0.5, block y, block z + 0.5 (`i2d; ldc2_w 0.5d; dadd` twice, then `Mob.moveTo`) before `isValidPositionForMob` -> `EventHooks.checkSpawnPosition(mob, level, NATURAL)`.

With R = 64 and a torch at (tx, ty, tz):
- x and z: `tx-64 <= bx+0.5 <= tx+65` -> block columns tx-64 .. tx+64 = **129 columns, inclusive**. Yes.
- y (feet, a whole number): ty-64 .. ty+65 = 130 levels. A torch at y 70 covers feet-y 6 .. 135 (the earlier note said 134).
- Checked numerically with the same formula (tools/q4_coverage.py): one torch at x -1028 covers columns -1092 .. -964 (129), feet-y 6 .. 135 (130).

Radius: TM `TorchmasterNeoforgeConfig$General`: `defineInRange("megaTorchRadius", 64, 0, 2147483647)`; read live at every check (`megaTorchRadius.get()`).
Config type COMMON, file `config/torchmaster.toml` on the server. The lab file ($S/labsrv/config/torchmaster.toml, 2,789 bytes, identical to the
modpack's own override file) says `megaTorchRadius = 64`, `blockOnlyNaturalSpawns = true`, `blockVillageSieges = true`, `aggressiveSpawnChecks = false`,
`megaTorchEntityBlockListOverrides = []`. **The real server's config/torchmaster.toml was not read.** All 11 copies in the scratchpad are pack-derived.

The planned 12 torches against the airbase structure (run-1 template $S/run1/airbase_terrain.zip: 457 x 35 x 164, 69,762 blocks, no air entries,
51,625 occupied columns; placed at -969 69 4600 clockwise_90 = world x -1132..-969, z 4600..5056): **0 occupied columns are outside the 12 cubes**
(exact formula, spawn cell = top block + 1). All 12 torch cells hold only `minecraft:grass_block` at template layer 0 (y 69) and nothing above. ($S/wf/megatorch/q4_coverage.out.txt)
The two bare west corners of the bounding box (x -1132..-1093 with z < 4680 or z > 4976) are outside every cube; the template has no blocks there.
The layout depends on the radius (tools/q4_minradius.py, $S/wf/megatorch/q4_minradius.out.txt): template columns outside all 12 cubes = 0 for radius 64, 60 and 59;
457 at 58 (the east runway edge, x -969, is 59 blocks from row A); 4,570 at 49; 5,379 at 48 (from 48 down the two rows, 99 blocks apart, no longer meet). So the layout needs megaTorchRadius >= 59.

### What is and is not blocked (statement 4)

TM `TorchmasterEventHandler.onCheckSpawn` + switch map (`TorchmasterEventHandler$1`: 1 SPAWN_EGG, 2 BREEDING, 3 DISPENSER, 4 BUCKET, 5 CONVERSION, 6 TRIGGERED, 7 COMMAND,
8 EVENT, 9 TRIAL_SPAWNER, 10 NATURAL, 11 CHUNK_GENERATION, 12 PATROL, 13 SPAWNER, 14 STRUCTURE, 15 MOB_SUMMONED, 16 REINFORCEMENT, 17 JOCKEY):

```
  private static boolean isNaturalSpawn(net.minecraft.world.entity.MobSpawnType);
    Code:
       0: getstatic     #7                  // Field net/xalcon/torchmaster/events/TorchmasterEventHandler$1.$SwitchMap$net$minecraft$world$entity$MobSpawnType:[I
       3: aload_0
       4: invokevirtual #13                 // Method net/minecraft/world/entity/MobSpawnType.ordinal:()I
       7: iaload
       8: tableswitch   { // 1 to 17
                     1: 94
                     2: 94
                     3: 94
                     4: 94
                     5: 94
                     6: 94
                     7: 94
                     8: 94
                     9: 94
                    10: 92
                    11: 92
                    12: 92
                    13: 94
                    14: 94
                    15: 94
                    16: 94
                    17: 94
               default: 92
          }
      92: iconst_1
      93: ireturn
      94: iconst_0
      95: ireturn

  public static void onCheckSpawn(net.minecraft.world.entity.MobSpawnType, net.minecraft.world.entity.Entity, net.minecraft.world.phys.Vec3, net.xalcon.torchmaster.events.EventResultContainer);
    Code:
      69: invokestatic  #75                 // Method isIntentionalSpawn:(Lnet/minecraft/world/entity/MobSpawnType;)Z
      72: ifeq          76
      75: return
      78: invokeinterface #81,  1           // InterfaceMethod net/xalcon/torchmaster/config/ITorchmasterConfig.getAggressiveSpawnChecks:()Z
      83: ifne          97
      90: getstatic     #93                 // Field net/xalcon/torchmaster/events/EventResult.ALLOW:Lnet/xalcon/torchmaster/events/EventResult;
      93: if_acmpne     97
      96: return
      99: invokeinterface #99,  1           // InterfaceMethod net/xalcon/torchmaster/config/ITorchmasterConfig.getBlockOnlyNaturalSpawns:()Z
     104: ifeq          115
     108: invokestatic  #102                // Method isNaturalSpawn:(Lnet/minecraft/world/entity/MobSpawnType;)Z
     111: ifne          115
     114: return
     129: invokestatic  #109                // Method net/xalcon/torchmaster/Torchmaster.getRegistryForLevel:(Lnet/minecraft/world/level/Level;)Ljava/util/Optional;
     146: return
```

- intentional (1..9): never blocked. Natural = 10, 11, 12 and any unknown type (`default: 92` -> true). With `blockOnlyNaturalSpawns = true`, 13..17 are not blocked.
- The handler is `@EventBusSubscriber(modid="torchmaster")` with `@SubscribeEvent(priority = HIGH)` on `MobSpawnEvent.PositionCheck` (twice), `PlayerSpawnPhantomsEvent`; `VillageSiegeEvent` at NORMAL.
- Who posts `PositionCheck` (tools/scan_desc.py on NF/UNI): `EventHooks.checkSpawnPosition` called from NF `NaturalSpawner` (NATURAL in `isValidPositionForMob`, CHUNK_GENERATION in
  `spawnMobsForChunkGeneration`), NF `SpawnUtil`, and `checkSpawnPositionSpawner` from NF `BaseSpawner` (SPAWNER).
- **Patrols: not blocked.** `PatrolSpawner` exists only in SRG (NeoForge does not patch it) and its only uses of `MobSpawnType.PATROL` are
  `PatrollingMonster.checkPatrollingMonsterSpawnRules(...)` and `finalizeSpawn(...)`, then `addFreshEntityWithPassengers`; it never calls `EventHooks`. The only classes that mention PATROL are
  `MobSpawnType`, `PatrollingMonster`, `PatrolSpawner` (all SRG). Torchmaster's `isNaturalSpawn(PATROL) = true` is never reached.
- Which mobs: TM `VanillaCompat.registerTorchEntities` = every entity type whose `getCategory().isFriendly()` is false; NF `MobCategory`: only MONSTER has `isFriendly = false`. Overrides list is empty in the lab config.
- Phantoms: NF `PhantomSpawner` -> `EventHooks.firePlayerSpawnPhantoms`; TM denies when the PLAYER's position is inside a cube. Village sieges: NF `VillageSiege` posts `VillageSiegeEvent`, TM cancels when the attempted spawn position is inside a cube.
- `aggressiveSpawnChecks = false`: TM does nothing when the event already says SUCCEED. Other mods that touch `PositionCheck` in this pack (scan of 334 jars): carryon (posts its own check, reads FAIL),
  collective and minecolonies (both only ever `setResult(FAIL)`). None forces SUCCEED.
- Not blocked by design: mobs that already exist, mobs that walk in from outside the cube, spawners, raids/events, reinforcements, any mod that adds mobs without the NeoForge spawn check.

## Q5. What could make the 12 planned torches fail or look wrong

Planned cells (generator $S/terra/gen2.py as of 08:38:51 UTC, lines 153-156: row A schematic z 59, q in 32..424 step 56; row B schematic z 158, q in 144..312 step 56; `TORCH = (XE - w, PY + 1, ZN + q)`):
x -1028, z 4632 4688 4744 4800 4856 4912 4968 5024 (8) and x -1127, z 4744 4800 4856 4912 (4), all y 70.

| point | result | evidence |
|---|---|---|
| support | none needed; the torch does not pop when the block below goes | TM has no `canSurvive`/`updateShape`; NF `BlockBehaviour.canSurvive` = `iconst_1`; run 1: all 13 float over air at y 69 and are still there after save |
| sky | irrelevant; nothing tests the sky | no sky test in TM; `propagatesSkylightDown` = true, so it does not shade the ground |
| light level | emits 15; spawn blocking does not depend on light | TM `ModRegistry.lambda$initialize$1`: `Properties.of().mapColor(COLOR_YELLOW).sound(WOOD).strength(1.0F, 1.0F).lightLevel(s -> 15)` |
| block height / shape | one block tall post, 4 x 4 px, with collision; flame particle on top | TM `LightType.MegaTorch`: `Block.box(6,0,6,10,16,10)`, FlameOffset (0.5, 1.0, 0.5); no `noCollission()`; model `assets/torchmaster/models/block/megatorch.json` from [6,0,6] to [10,16,10] |
| state | **default = waterlogged=true** -> water cube drawn, grass below turns to dirt, water source when broken | Q1 |
| registration | works from a function; verify by reading the .dat after a save | Q3 |
| self-check | the generator's check `execute if block X Y Z torchmaster:megatorch` passes for either state | gen2.py line 728 |
| ground | in BOTH real-world copies every one of the 12 cells is `grass_block` at y 70 with dirt/stone at y 69 (the slab top is y 70 today) | $S/wf/megatorch/q5_cells.out.txt; so "torch at y 70 on grass at y 69" only holds after the pack has lowered the slab and the template has put its grass at y 69. If the template is missing the torch floats (run 1); if the slab is not lowered `setblock` replaces the y 70 grass block itself |
| blast | hardness 1.0, blast resistance 1.0: an explosion can remove it; it is then unregistered (and a waterlogged one leaves no water in that case: the cell is set to air) | `strength(1.0F, 1.0F)`; UNI `IBlockExtension.onBlockExploded` -> `Level.setBlock(pos, Blocks.AIR, 3)` |
| what else is nearby | nothing else in the pack references `torchmaster:megatorch`; pack tags `#terra:old` / `#terra:junk` (run-1 zip) do not contain it | scan of 334 jars; tag files read |

`/torchmaster torchdump` cannot be used to verify (TM `FilteredLightManager.getEntries` = `iconst_0; anewarray TorchInfo; areturn`; the command only logs the
header `Torches in dimension {}:` and a reply whose translation key `torchmaster.command.torch_dump.completed` is not in en_us.json).
`/torchmaster entitydump` does log the blocked entity ids ("Mega Torch Registry Content:").

## Recommended changes

R1. $S/terra/gen2.py line 633: write `setblock %d %d %d torchmaster:megatorch[waterlogged=false]`. Line 728: check `execute if block %d %d %d torchmaster:megatorch[waterlogged=false]`
    so the self-check fails on a waterlogged torch. (As of 08:38:51 UTC both lines still have the bare id.) The property exists on the real server: the owner's own torches carry `waterlogged` in the 23:52 copy.
R2. Add to the self-check, per torch cell: `execute if block X 69 Z minecraft:grass_block` and `execute if block X 71 Z minecraft:air` (catches a floating or buried torch).
R3. After the run on the real server: `save-all` from the console, then fetch world4/data/torchmaster_lights_minecraft_overworld.dat (read-only) and confirm the 12 keys
    `MT_-1028_70_{4632,4688,4744,4800,4856,4912,4968,5024}` and `MT_-1127_70_{4744,4800,4856,4912}`. Fetch the same file BEFORE the run as a baseline (expected: the owner's torches).
R4. Read the real server's config/torchmaster.toml (megaTorchRadius, blockOnlyNaturalSpawns) before the layout is called final: the 12-torch layout covers the whole structure only when megaTorchRadius >= 59 (pack default 64).
R5. Tell the owner the limits in one line: mega torches stop monsters from spawning naturally (and phantoms, zombie sieges); they do not stop pillager patrols, spawners, or mobs walking in.
R6. Any rollback must restore `region/` and `data/` together (Q3d).
R7. Lab runs that should show torches working need the real world's `data/torchmaster_lights_minecraft_overworld.dat` copied in as well; without it the owner's torches are inert in the lab.

## Open questions

- Real server: config/torchmaster.toml values and the current registry file were not read.
- Whether the real server's Torchmaster jar is the same 21.1.13 build as the lab's (the `waterlogged` property is there, seen in the world copy; version not read).
- The water cube on screen and the dirt under a waterlogged torch are read from code, not seen in a running game (lab run 1 had no player, so no random ticks and no client).
- Modded hostile mobs registered in a friendly category, or spawned by their mod without the NeoForge spawn check, are not covered; `/torchmaster entitydump` on the server would list what is covered.
- Long-term behaviour of a waterlogged torch next to mods that pump or react to water was not examined; R1 makes it moot.
