package labharness;

import com.ldtteam.structurize.api.RotationMirror;
import com.ldtteam.structurize.blockentities.interfaces.IBlueprintDataProviderBE;
import com.ldtteam.structurize.blocks.interfaces.ISpecialCreativeHandlerAnchorBlock;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.ldtteam.structurize.operations.PlaceStructureOperation;
import com.ldtteam.structurize.placement.StructurePlacer;
import com.ldtteam.structurize.placement.structure.CreativeStructureHandler;
import com.ldtteam.structurize.placement.structure.IStructureHandler;
import com.ldtteam.structurize.storage.StructurePacks;
import com.minecolonies.api.IMinecoloniesAPI;
import com.minecolonies.api.blocks.AbstractBlockHut;
import com.minecolonies.api.blocks.ModBlocks;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.configuration.ServerConfiguration;
import com.minecolonies.api.eventbus.events.colony.ColonyCreatedModEvent;
import com.minecolonies.api.tileentities.AbstractTileEntityColonyBuilding;
import com.minecolonies.api.util.Utils;
import com.mojang.brigadier.context.CommandContext;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.common.util.FakePlayer;

/** lab place, lab wait. */
final class PlaceCmds {
    static final String COLONY_NAME = "Lab";

    private PlaceCmds() {
    }

    static ServerConfiguration serverConfig() {
        return IMinecoloniesAPI.getInstance().getConfig().getServer();
    }

    static RotationMirror rotMir(String name) {
        try {
            return RotationMirror.valueOf(name.toUpperCase(Locale.ROOT));
        } catch (IllegalArgumentException e) {
            throw new Util.LabFail("unknown rotmir '" + name + "', use one of " + Arrays.toString(RotationMirror.values()));
        }
    }

    static Blueprint load(ServerLevel world, String pack, String bpPath) {
        PackCmds.requirePack(pack);
        // Loaded with the level's own registry access: Blueprint.setRotationMirror refuses any other ("World mismatch").
        Blueprint bp = StructurePacks.getBlueprint(pack, bpPath, true, world.registryAccess());
        if (bp == null) {
            throw new Util.LabFail("blueprint not found or unreadable: pack=\"" + pack + "\" path=" + bpPath);
        }
        return bp;
    }

    /** lab ticks <n>: answers n server ticks later (scheduled block ticks get their turn). */
    static String ticks(CommandContext<CommandSourceStack> c) {
        int n = LabCommands.i(c, "n");
        Pending.poll("ticks", c.getSource().getServer(), n + 1200, waited -> waited >= n ? "waited=" + waited : null);
        return null;
    }

    static String waitQueue(CommandContext<CommandSourceStack> c) {
        Pending.requestWait(c.getSource().getServer());
        return null;
    }

    /**
     * Founds the lab colony around a town hall position, with the checks of CreateColonyMessage.onExecute
     * (distance to world spawn, distance to other colonies, one colony per owner) and its calls
     * (IColonyManager.createColony; the ColonyCreatedModEvent is posted once the town hall is registered).
     */
    static IColony found(ServerLevel world, BlockPos pos, FakePlayer owner, String pack) {
        ServerConfiguration cfg = serverConfig();
        double spawnDistance = Math.sqrt(com.minecolonies.api.util.BlockPosUtil.getDistanceSquared2D(pos, world.getSharedSpawnPos()));
        if (spawnDistance < cfg.minDistanceFromWorldSpawn.get()) {
            throw new Util.LabFail("town hall is " + (int) spawnDistance + " blocks from world spawn, the server config asks for at least " + cfg.minDistanceFromWorldSpawn.get());
        }
        if (spawnDistance > cfg.maxDistanceFromWorldSpawn.get()) {
            throw new Util.LabFail("town hall is " + (int) spawnDistance + " blocks from world spawn, the server config allows at most " + cfg.maxDistanceFromWorldSpawn.get());
        }
        IColony closest = IColonyManager.getInstance().getClosestColony(world, pos);
        if (closest != null && !IColonyManager.getInstance().isFarEnoughFromColonies(world, pos)) {
            throw new Util.LabFail("too close to colony " + closest.getID() + " '" + closest.getName() + "' (center " + Util.posStr(closest.getCenter())
                + "), minColonyDistance=" + cfg.minColonyDistance.get() + " chunks");
        }
        IColony owned = IColonyManager.getInstance().getIColonyByOwner(world, owner);
        if (owned != null) {
            throw new Util.LabFail(owner.getGameProfile().getName() + " already owns colony " + owned.getID() + " (center " + Util.posStr(owned.getCenter())
                + ") and " + Util.posStr(pos) + " is outside its claim: the mod allows one colony per owner, run 'lab reset' first");
        }
        IColony colony = IColonyManager.getInstance().createColony(world, pos, owner, COLONY_NAME, pack);
        if (colony == null) {
            throw new Util.LabFail("IColonyManager.createColony returned null");
        }
        return colony;
    }

    static String place(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        String bpPath = PackCmds.blueprintPath(LabCommands.s(c, "path"));
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        RotationMirror rotMir = rotMir(LabCommands.s(c, "rotmir"));
        int level = LabCommands.i(c, "level");

        Blueprint bp = load(world, pack, bpPath);
        bp.setRotationMirror(rotMir, world);
        BlockPos offset = bp.getPrimaryBlockOffset();
        BlockState anchor = bp.getBlockState(offset);
        BlockPos min = pos.subtract(offset);
        BlockPos max = min.offset(bp.getSizeX() - 1, bp.getSizeY() - 1, bp.getSizeZ() - 1);
        if (world.isOutsideBuildHeight(pos)) {
            throw new Util.LabFail("anchor position " + Util.posStr(pos) + " is outside the build height");
        }
        // Layers outside the build height are skipped by StructurePlacer itself (isOutsideBuildHeight check); in the
        // shallow default flat world that is the lower part of every deep foundation.
        final int cutBelow = Math.max(0, world.getMinBuildHeight() - min.getY());
        final int cutAbove = Math.max(0, max.getY() - (world.getMaxBuildHeight() - 1));
        String ownerName = Util.OWNER_NAME;
        try {
            ownerName = LabCommands.s(c, "owner");
        } catch (IllegalArgumentException none) {
            // the default owner
        }
        FakePlayer owner = Util.ownerAt(world, pos, ownerName);
        final boolean isHut = anchor.getBlock() instanceof AbstractBlockHut<?>;
        // Everything that can be refused without touching the world is checked first.
        if (isHut) {
            precheckHut(world, pos, (AbstractBlockHut<?>) anchor.getBlock(), level);
        }
        // Keep the footprint loaded: there is no player whose view distance would do it. Chunks forced here are
        // released again if the command fails before the paste is queued.
        List<ChunkPos> forced = Util.forceChunks(world, min, max, 0);
        try {
            return placeChecked(c, world, pack, bpPath, pos, rotMir, level, bp, anchor, min, max, cutBelow, cutAbove, owner, isHut);
        } catch (Throwable t) {
            for (ChunkPos cp : forced) {
                world.setChunkForced(cp.x, cp.z, false);
            }
            throw t;
        }
    }

    /** The refusals of lab place that need no change in the world. */
    private static void precheckHut(ServerLevel world, BlockPos pos, AbstractBlockHut<?> hut, int level) {
        String newType = hut.getBuildingEntry().getRegistryName().toString();
        IBuilding existing = IColonyManager.getInstance().getBuilding(world, pos);
        if (existing != null) {
            String oldType = existing.getBuildingType().getRegistryName().toString();
            if (existing.getBuildingType() != hut.getBuildingEntry()) {
                throw new Util.LabFail("position " + Util.posStr(pos) + " already holds a " + oldType + " building (level "
                    + existing.getBuildingLevel() + "); a " + newType + " cannot replace it in place: run 'lab clear' over it first");
            }
            BlockState worldState = world.getBlockState(pos);
            if (worldState.getBlock() != hut) {
                throw new Util.LabFail("a " + oldType + " building is registered at " + Util.posStr(pos) + " but the block there is "
                    + Util.stateStr(worldState) + ": run 'lab clear' over it first");
            }
            if (level > existing.getMaxBuildingLevel()) {
                throw new Util.LabFail("level " + level + " is above the maximum " + existing.getMaxBuildingLevel() + " of " + oldType);
            }
        } else if (IColonyManager.getInstance().getColonyByPosFromWorld(world, pos) == null && hut != ModBlocks.blockHutTownHall) {
            throw new Util.LabFail("no colony claims " + Util.posStr(pos) + ": the mod refuses a " + newType
                + " hut outside a colony (AbstractBlockHut.canPaste); place a town hall first or stay inside the claimed chunks");
        }
    }

    /** Takes back what AbstractBlockHut.setup did for a NEW hut, so that a LAB-FAIL leaves no half-registered building. */
    private static void rollbackNewHut(ServerLevel world, BlockPos pos, IColony foundedColony) {
        try {
            if (foundedColony != null) {
                IColonyManager.getInstance().deleteColonyByWorld(foundedColony.getID(), false, world);
            } else {
                IBuilding b = IColonyManager.getInstance().getBuilding(world, pos);
                if (b != null) {
                    b.destroy();
                }
            }
            if (world.getBlockState(pos).getBlock() instanceof AbstractBlockHut<?>) {
                world.removeBlockEntity(pos);
                world.setBlock(pos, Blocks.AIR.defaultBlockState(), WorldCmds.QUIET_FLAGS);
                world.removeBlockEntity(pos);
            }
        } catch (Throwable t) {
            Util.LOG.error("lab place: could not take back the hut at " + Util.posStr(pos), t);
        }
    }

    private static String placeChecked(CommandContext<CommandSourceStack> c, ServerLevel world, String pack, String bpPath, BlockPos pos,
        RotationMirror rotMir, int level, Blueprint bp, BlockState anchor, BlockPos min, BlockPos max, int cutBelow, int cutAbove,
        FakePlayer owner, boolean isHut) {
        IStructureHandler handler;
        String mode;
        String preInfo = "";
        IColony foundedColony = null;
        if (isHut) {
            AbstractBlockHut<?> hut = (AbstractBlockHut<?>) anchor.getBlock();
            String newType = hut.getBuildingEntry().getRegistryName().toString();
            IBuilding existing = IColonyManager.getInstance().getBuilding(world, pos);
            if (existing != null) {
                BlockState worldState = world.getBlockState(pos);
                // Upgrade / re-placement of the same building: the hut block, its block entity and the registered
                // building stay, as in a builder's upgrade (setup() would break the hut block and could not register
                // it again). What AbstractBlockHut.onBlockPlacedByBuildTool and setup() set is set here.
                mode = "upgrade(from=" + existing.getBuildingLevel() + ")";
                if (!worldState.equals(anchor)) {
                    world.setBlock(pos, anchor, 3);
                }
                if (world.getBlockEntity(pos) instanceof AbstractTileEntityColonyBuilding te) {
                    te.setRotationMirror(rotMir);
                    te.setPackName(pack);
                    te.setBlueprintPath(bpPath);
                }
                existing.setStructurePack(pack);
                existing.setBlueprintPath(bpPath);
                existing.setRotationMirror(rotMir);
            } else {
                IColony colony = IColonyManager.getInstance().getColonyByPosFromWorld(world, pos);
                if (colony == null) {
                    colony = found(world, pos, owner, pack);
                    foundedColony = colony;
                }
                mode = foundedColony != null ? "founded-colony-" + colony.getID() : "new";
                // The creative build tool's own hut step: places the hut block, registers the building with the colony
                // (setPlacedBy -> addNewBuilding), sets pack/path/rotation, a level and calls onUpgradeComplete.
                if (!hut.setup(owner, world, pos, bp, rotMir, true, pack, bpPath)) {
                    if (foundedColony != null) {
                        rollbackNewHut(world, pos, foundedColony);
                    }
                    throw new Util.LabFail("the mod refused the " + newType + " hut at " + Util.posStr(pos)
                        + " (AbstractBlockHut.setup returned false: no permission, or the block's canPlaceAt said no, e.g. a second town hall)");
                }
                IBuilding created = IColonyManager.getInstance().getBuilding(world, pos);
                if (created == null) {
                    rollbackNewHut(world, pos, foundedColony);
                    throw new Util.LabFail("hut block placed at " + Util.posStr(pos) + " but the colony registered no building (hut block removed again)");
                }
                if (level > created.getMaxBuildingLevel()) {
                    int maxLevel = created.getMaxBuildingLevel();
                    rollbackNewHut(world, pos, foundedColony);
                    throw new Util.LabFail("level " + level + " is above the maximum " + maxLevel + " of " + newType + " (nothing was placed)");
                }
                if (foundedColony != null) {
                    IMinecoloniesAPI.getInstance().getEventBus().post(new ColonyCreatedModEvent(foundedColony));
                }
                preInfo = " setup_level=" + created.getBuildingLevel();
            }
            handler = hut.getStructureHandler(world, pos, bp, rotMir, true);
        } else if (anchor.getBlock() instanceof ISpecialCreativeHandlerAnchorBlock special) {
            mode = "special-anchor";
            if (!special.setup(owner, world, pos, bp, rotMir, true, pack, bpPath)) {
                throw new Util.LabFail("anchor block " + Util.stateStr(anchor) + " refused the placement (setup returned false)");
            }
            handler = special.getStructureHandler(world, pos, bp, rotMir, true);
        } else {
            mode = "decoration";
            handler = new CreativeStructureHandler(world, pos, bp, rotMir, true);
        }

        final String fMode = mode;
        final String fPre = preInfo;
        Pending.queue("place", c.getSource().getServer(), new PlaceStructureOperation(new StructurePlacer(handler), owner), () -> {
            String tail = "";
            if (isHut) {
                tail = finishHut(world, pos, bp, level, fPre);
            }
            return "pack=\"" + pack + "\" path=" + bpPath.substring(0, bpPath.length() - ".blueprint".length()) + " pos=" + Util.posStr(pos)
                + " rotmir=" + rotMir + " mode=" + fMode + " hut=" + isHut + " anchor=" + Util.stateStr(anchor)
                + " box=" + Util.posStr(min) + ".." + Util.posStr(max) + " layers_cut_below_world=" + cutBelow
                + (cutAbove > 0 ? " layers_cut_above_world=" + cutAbove : "") + tail;
        });
        return null;
    }

    /**
     * Completion calls after the paste has left the Structurize queue.
     *
     * What the paste has ALREADY done by then (the mod's own creative path, nothing of the harness):
     * AbstractBlueprintIterator.iterateWithCondition calls handler.triggerSuccess for every position whose world
     * state already equals the blueprint state (the anchor hut that setup() put there), and
     * StructurePlacer.handleBlockPlacement calls it after each block it places. For a hut handler that is
     * CreativeBuildingStructureHandler.triggerSuccess: a hut's building is marked setDeconstructed(), the block
     * entity reads its "blueprintDataProvider" data (schematic name, corners, tag map), which through
     * building.onUpgradeSchematicTo -> upgradeBuildingLevelToSchematicData sets the level to the LAST DIGIT of the
     * schematic name and calls onUpgradeComplete(null, level); every placed block goes through
     * building.registerBlockPosition (beds, racks, barracks towers...).
     *
     * What the harness adds for level > 0:
     * 1. the builder's completion, AbstractWorkOrder.onCompleted (reached from
     *    AbstractEntityAIStructureWithWorkOrder.executeSpecificCompleteActions -> building.complete): every block
     *    entity of the blueprint with "blueprintDataProvider" data gets pack (and the anchor its path) and reads the
     *    data again, then blockChanged + setChanged. After a creative paste this repeats what is already there; it is
     *    kept so the end state is the builder's end state whatever the paste did to the anchor.
     * 2. building.setBuildingLevel(level) and building.onUpgradeComplete(blueprint, level): the two calls both
     *    AbstractBlockHut.setup (creative) and executeSpecificCompleteActions (builder) end with. They make the
     *    requested level win over the digit in the file name, and the blueprint argument makes the building
     *    calculate its prestige (the paste's own call passes null).
     * level 0 = none of this: the state is exactly what the creative paste left.
     */
    static String finishHut(ServerLevel world, BlockPos pos, Blueprint bp, int level, String preInfo) {
        IBuilding building = IColonyManager.getInstance().getBuilding(world, pos);
        if (building == null) {
            throw new Util.LabFail("no building registered at " + Util.posStr(pos) + " after the placement");
        }
        BlockEntity anchorBe = world.getBlockEntity(pos);
        String pasteState = "";
        if (anchorBe instanceof AbstractTileEntityColonyBuilding te) {
            pasteState = " paste_level=" + building.getBuildingLevel() + " paste_schematic='" + te.getSchematicName() + "' paste_tags=" + te.getPositionedTags().size();
        }
        String schematicLevel = "";
        int huts = 0;
        if (level > 0) {
            if (level > building.getMaxBuildingLevel()) {
                throw new Util.LabFail("level " + level + " is above the maximum " + building.getMaxBuildingLevel() + " of " + building.getBuildingType().getRegistryName());
            }
            BlockPos primary = bp.getPrimaryBlockOffset();
            CompoundTag[][][] tiles = bp.getTileEntities();
            for (short x = 0; x < bp.getSizeX(); x++) {
                for (short y = 0; y < bp.getSizeY(); y++) {
                    for (short z = 0; z < bp.getSizeZ(); z++) {
                        CompoundTag original = tiles[y][z][x];
                        if (original == null || !original.contains("blueprintDataProvider")) {
                            continue;
                        }
                        BlockPos off = new BlockPos(x, y, z);
                        BlockPos tePos = pos.subtract(primary).offset(off);
                        BlockEntity te = world.getBlockEntity(tePos);
                        if (!(te instanceof IBlueprintDataProviderBE provider)) {
                            continue;
                        }
                        CompoundTag copy = original.copy();
                        CompoundTag tagData = copy.getCompound("blueprintDataProvider");
                        tagData.putString("pack", bp.getPackName());
                        if (primary.equals(off)) {
                            tagData.putString("path", StructurePacks.getStructurePack(bp.getPackName())
                                .getSubPath(Utils.resolvePath(bp.getFilePath(), tagData.getString("schematicName"))) + ".blueprint");
                        }
                        if (te instanceof AbstractTileEntityColonyBuilding hutTe) {
                            huts++;
                            IBuilding b = IColonyManager.getInstance().getBuilding(world, tePos);
                            int target = lastDigit(tagData.getString("schematicName"));
                            if (b != null && target > 0 && target < b.getBuildingLevel()) {
                                b.setDeconstructed();
                            }
                            if (hutTe.getColony() == null && b != null) {
                                hutTe.setColony(b.getColony());
                            }
                        }
                        try {
                            provider.readSchematicDataFromNBT(copy);
                        } catch (Exception e) {
                            Util.LOG.warn("lab place: block entity at " + tePos + " could not read its blueprint data", e);
                        }
                        world.getChunkSource().blockChanged(tePos);
                        te.setChanged();
                    }
                }
            }
            schematicLevel = " schematic_level=" + building.getBuildingLevel();
            building.setBuildingLevel(level);
            building.onUpgradeComplete(bp, level);
            if (building.getBuildingLevel() != level) {
                throw new Util.LabFail("building level is " + building.getBuildingLevel() + " after setBuildingLevel(" + level + ")");
            }
        }
        String schematic = anchorBe instanceof AbstractTileEntityColonyBuilding te2 ? te2.getSchematicName() : "?";
        int tags = anchorBe instanceof AbstractTileEntityColonyBuilding te3 ? te3.getPositionedTags().size() : -1;
        return " type=" + building.getBuildingType().getRegistryName() + " colony=" + building.getColony().getID() + preInfo + pasteState
            + schematicLevel + " level=" + building.getBuildingLevel() + " max_level=" + building.getMaxBuildingLevel() + " schematic='" + schematic
            + "' tag_positions=" + tags + " hut_entities=" + huts + " children=" + building.getChildren().size()
            + " containers=" + building.getContainers().size();
    }

    static int lastDigit(String name) {
        if (name == null || name.isEmpty()) {
            return -1;
        }
        char ch = name.charAt(name.length() - 1);
        return ch >= '0' && ch <= '9' ? ch - '0' : -1;
    }
}
