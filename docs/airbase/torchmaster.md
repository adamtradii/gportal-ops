# Torchmaster Mega Torch: facts read from the jar

Source: torchmaster-neoforge-1.21.1-21.1.13.jar (decompiled with Vineflower 1.10.1, spot-checked with javap),
the pack's config/torchmaster.toml, and the Minecraft 1.21.1 / NeoForge 21.1.268 server jars.

## Important: place it with `[waterlogged=false]`

A plain `/setblock x y z torchmaster:megatorch` places a WATERLOGGED torch.

- `EntityBlockingLightBlock` adds the property (`pBuilder.add(new Property[]{BlockStateProperties.WATERLOGGED});`)
  and never calls `registerDefaultState`.
- `Block`'s constructor therefore uses `stateDefinition.any()`, and `BooleanProperty` lists its values as
  `ImmutableSet.of(true, false)` (javap: `iconst_1 ... iconst_0 ... ImmutableSet.of`), so the default is true.
- `getFluidState`: `return pState.getValue(WATERLOGGED) ? Fluids.WATER.getSource(false) : super.getFluidState(pState);`
- Seen in the first lab run: the torches read `{'waterlogged': 'true'}` in the region files.

A torch placed by a player on dry land is fine (`getStateForPlacement` sets it from the fluid at the spot).

Use: `setblock x y z torchmaster:megatorch[waterlogged=false]`

## (a) Listing registered torches

- Command: `/torchmaster torchdump`, permission level 2
  (`Commands.literal("torchmaster")` ... `DUMP_TORCHES("torchdump")` ... `cmdSrc.hasPermission(2)`).
- It is BROKEN in this version: the list it reads is always empty, so no torch is ever printed.
  `FilteredLightManager.getEntries()`: `return new TorchInfo[0];` (javap: `iconst_0; anewarray TorchInfo; areturn`).
- The reply key (`torchmaster.command.torch_dump.completed`) is not in the lang file either
  (the file has `command.torchmaster.torch_list.completed`), so the reply shows as a raw key.
- Check instead: after a world save, `world/data/torchmaster_lights_minecraft_overworld.dat`
  lists every registered torch (`lights`: `_type: megatorch`, `pos`).

## (b) How a torch is registered

No block entity. The block itself writes into a per-world saved-data list when it is placed:

    public void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState, boolean moving) {
       ... Torchmaster.getRegistryForLevel(level).ifPresent(reg -> reg.registerLight(...));

and `onRemove` calls `unregisterLight`. `LevelChunk.setBlockState` calls `onPlace` for any server-side block
change (`if (!level.isClientSide && !level.captureBlockSnapshots) state.onPlace(...)`, read with javap), so
`/setblock` registers it with no player. Lab run 1 confirms it: 13 torches set by command, 13 entries in the file.
A block that arrives without that call (world files edited directly) would not be registered.

## (c) What it covers

A cube, not a sphere, 64 blocks every way, up and down included (`megaTorchRadius = 64`).
`MegatorchEntityBlockingLight` uses `IDistanceLogic.Cubic`:

    minX = torch.getX() - range;  maxX = torch.getX() + range + 1;   // same for Y and Z
    return minX <= posX && maxX >= posX && minY <= posY && maxY >= posY && minZ <= posZ && maxZ >= posZ;

A torch at y 70 covers y 6 to 134.

Which mobs: every entity type whose category is not friendly, i.e. monsters, including modded ones
(`VanillaCompat.registerTorchEntities`: `.filter(e -> !e.getEntityType().getCategory().isFriendly())`);
the config's override list is empty.

Which spawns: with `blockOnlyNaturalSpawns = true`, `isNaturalSpawn` is true for NATURAL, CHUNK_GENERATION
and PATROL only. Spawners, structure spawns, reinforcements, jockeys, mob-summoned, spawn eggs, commands and
events still happen. Also phantoms, and zombie village sieges (`blockVillageSieges = true`).
With `aggressiveSpawnChecks = false`, a spawn another mod has already forced to ALLOW is not overridden.
It does not remove mobs that already exist or stop them walking in.

## (d) Anything that would stop it on grass

Nothing found. No support rule (`canSurvive` is not overridden, so it needs no block below), no light level
check, no dimension rule (the list is per dimension). Grass is fine. It gives light level 15.
