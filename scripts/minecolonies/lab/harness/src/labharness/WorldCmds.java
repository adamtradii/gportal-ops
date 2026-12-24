package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

/** lab blocks, lab clear, lab fill. */
final class WorldCmds {
    /** Boxes above this many blocks are refused (one JSON number per block is kept in memory). */
    static final long MAX_VOLUME = 8_000_000L;
    /** No neighbour shape updates, no drops; clients (none here) would still be told. */
    static final int QUIET_FLAGS = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE | Block.UPDATE_SUPPRESS_DROPS;

    private WorldCmds() {
    }

    static long volume(BlockPos min, BlockPos max) {
        return (long) (max.getX() - min.getX() + 1) * (max.getY() - min.getY() + 1) * (max.getZ() - min.getZ() + 1);
    }

    /** The box cut to the world's height; too large a box is refused. Returns {min, max}. */
    static BlockPos[] box(CommandContext<CommandSourceStack> c, ServerLevel level) {
        BlockPos min = LabCommands.boxMin(c);
        BlockPos max = LabCommands.boxMax(c);
        int lo = level.getMinBuildHeight();
        int hi = level.getMaxBuildHeight() - 1;
        if (max.getY() < lo || min.getY() > hi) {
            throw new Util.LabFail("box y " + min.getY() + ".." + max.getY() + " is outside the world height " + lo + ".." + hi);
        }
        min = new BlockPos(min.getX(), Math.max(min.getY(), lo), min.getZ());
        max = new BlockPos(max.getX(), Math.min(max.getY(), hi), max.getZ());
        long v = volume(min, max);
        if (v > MAX_VOLUME) {
            throw new Util.LabFail("box holds " + v + " blocks, the limit is " + MAX_VOLUME + ": split it");
        }
        return new BlockPos[] {min, max};
    }

    static String blocks(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel level = c.getSource().getLevel();
        BlockPos[] box = box(c, level);
        BlockPos min = box[0];
        BlockPos max = box[1];
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        Util.loadChunks(level, min, max);

        Map<BlockState, Integer> index = new HashMap<>();
        List<BlockState> palette = new ArrayList<>();
        JsonArray blocks = new JsonArray();
        JsonArray blockEntities = new JsonArray();
        int nonAir = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int y = min.getY(); y <= max.getY(); y++) {
            for (int z = min.getZ(); z <= max.getZ(); z++) {
                for (int x = min.getX(); x <= max.getX(); x++) {
                    p.set(x, y, z);
                    BlockState state = level.getBlockState(p);
                    Integer i = index.get(state);
                    if (i == null) {
                        i = palette.size();
                        index.put(state, i);
                        palette.add(state);
                    }
                    blocks.add(i);
                    if (!state.isAir()) {
                        nonAir++;
                    }
                    if (state.hasBlockEntity()) {
                        BlockEntity be = level.getBlockEntity(p);
                        if (be != null) {
                            JsonObject o = new JsonObject();
                            o.add("pos", Util.xyz(x, y, z));
                            o.addProperty("id", String.valueOf(BlockEntityType.getKey(be.getType())));
                            try {
                                o.addProperty("nbt", be.saveWithFullMetadata(level.registryAccess()).toString());
                            } catch (Throwable t) {
                                Util.LOG.error("lab blocks: block entity at " + p.toShortString() + " could not be saved", t);
                                o.addProperty("nbt_error", t.toString());
                            }
                            blockEntities.add(o);
                        }
                    }
                }
            }
        }
        JsonArray pal = new JsonArray();
        for (BlockState s : palette) {
            pal.add(Util.stateStr(s));
        }
        JsonArray entities = new JsonArray();
        for (Entity e : level.getEntities((Entity) null, box(min, max), e -> !(e instanceof Player))) {
            JsonObject o = new JsonObject();
            o.addProperty("id", String.valueOf(BuiltInRegistries.ENTITY_TYPE.getKey(e.getType())));
            JsonArray ep = new JsonArray();
            ep.add(e.getX());
            ep.add(e.getY());
            ep.add(e.getZ());
            o.add("pos", ep);
            try {
                CompoundTag tag = new CompoundTag();
                e.saveWithoutId(tag);
                o.addProperty("nbt", tag.toString());
            } catch (Throwable t) {
                o.addProperty("nbt_error", t.toString());
            }
            entities.add(o);
        }
        JsonObject root = new JsonObject();
        root.add("min", Util.pos(min));
        root.add("size", Util.xyz(max.getX() - min.getX() + 1, max.getY() - min.getY() + 1, max.getZ() - min.getZ() + 1));
        root.addProperty("order", "index = (y*size_z + z)*size_x + x, all relative to min");
        root.add("palette", pal);
        root.add("blocks", blocks);
        root.add("block_entities", blockEntities);
        root.add("entities", entities);
        long bytes = Util.writeJson(out, root);
        return "min=" + Util.posStr(min) + " size=" + (max.getX() - min.getX() + 1) + "," + (max.getY() - min.getY() + 1) + "," + (max.getZ() - min.getZ() + 1)
            + " blocks=" + blocks.size() + " non_air=" + nonAir + " palette=" + palette.size() + " block_entities=" + blockEntities.size()
            + " entities=" + entities.size() + " bytes=" + bytes + " out=" + out;
    }

    static AABB box(BlockPos min, BlockPos max) {
        return new AABB(min.getX(), min.getY(), min.getZ(), max.getX() + 1.0, max.getY() + 1.0, max.getZ() + 1.0);
    }

    static boolean inside(BlockPos p, BlockPos min, BlockPos max) {
        return p.getX() >= min.getX() && p.getX() <= max.getX() && p.getY() >= min.getY() && p.getY() <= max.getY()
            && p.getZ() >= min.getZ() && p.getZ() <= max.getZ();
    }

    /**
     * Takes every colony building whose hut block is inside the box out of its colony with the mod's own call
     * (IBuilding.destroy(), what ColonyPermissionEventHandler runs when a hut block is broken). destroy() also
     * removes the building's children (barracks towers). A town hall is only touched when its hut is in the box.
     */
    static List<String> unregisterBuildings(ServerLevel level, BlockPos min, BlockPos max) {
        List<String> removed = new ArrayList<>();
        for (IColony colony : IColonyManager.getInstance().getColonies(level)) {
            colony.getServerBuildingManager().removeBuildingExtension(e -> inside(e.getPosition(), min, max));
            List<IBuilding> inBox = new ArrayList<>();
            for (IBuilding b : colony.getServerBuildingManager().getBuildings().values()) {
                if (inside(b.getPosition(), min, max)) {
                    inBox.add(b);
                }
            }
            // Parents first: their destroy() takes the children along.
            inBox.sort(Comparator.comparing((IBuilding b) -> b.hasParent() ? 1 : 0));
            for (IBuilding b : inBox) {
                if (colony.getServerBuildingManager().getBuilding(b.getPosition()) != b) {
                    continue;
                }
                String what = b.getBuildingType().getRegistryName() + "@" + Util.posStr(b.getPosition()) + "(level " + b.getBuildingLevel() + ")";
                b.destroy();
                if (colony.getServerBuildingManager().getBuilding(b.getPosition()) != null) {
                    throw new Util.LabFail("the colony still lists " + what + " after IBuilding.destroy()");
                }
                removed.add(what);
            }
        }
        return removed;
    }

    static String clear(CommandContext<CommandSourceStack> c) {
        ServerLevel level = c.getSource().getLevel();
        BlockPos[] box = box(c, level);
        BlockPos min = box[0];
        BlockPos max = box[1];
        Util.loadChunks(level, min, max);

        List<String> removedBuildings = unregisterBuildings(level, min, max);

        int cleared = 0;
        int blockEntities = 0;
        BlockState air = Blocks.AIR.defaultBlockState();
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        // Top down, block entities first: a container without its block entity has nothing to spill in onRemove.
        for (int y = max.getY(); y >= min.getY(); y--) {
            for (int z = min.getZ(); z <= max.getZ(); z++) {
                for (int x = min.getX(); x <= max.getX(); x++) {
                    p.set(x, y, z);
                    BlockState state = level.getBlockState(p);
                    if (state.isAir()) {
                        continue;
                    }
                    if (state.hasBlockEntity()) {
                        level.removeBlockEntity(p);
                        blockEntities++;
                    }
                    level.setBlock(p, air, QUIET_FLAGS);
                    if (state.hasBlockEntity()) {
                        level.removeBlockEntity(p);
                    }
                    cleared++;
                }
            }
        }
        int entities = 0;
        for (Entity e : level.getEntities((Entity) null, box(min, max), e -> !(e instanceof Player))) {
            e.discard();
            entities++;
        }
        return "min=" + Util.posStr(min) + " max=" + Util.posStr(max) + " blocks_cleared=" + cleared + " block_entities=" + blockEntities
            + " entities_removed=" + entities + " buildings_unregistered=" + removedBuildings.size() + " " + removedBuildings;
    }

    /**
     * lab flat: gives a rectangle of a flat world back its generated state over the whole height: buildings whose hut
     * is inside are unregistered, every column gets the layers of the level's own flat generator settings, the rest
     * becomes air, entities are removed, chunks that a placement had forced to stay loaded are released.
     */
    static String flat(CommandContext<CommandSourceStack> c) {
        ServerLevel level = c.getSource().getLevel();
        if (!(level.getChunkSource().getGenerator() instanceof net.minecraft.world.level.levelgen.FlatLevelSource flatSource)) {
            throw new Util.LabFail("this level is not a flat world (generator " + level.getChunkSource().getGenerator().getClass().getSimpleName() + ")");
        }
        List<BlockState> layers = flatSource.settings().getLayers();
        int lo = level.getMinBuildHeight();
        int hi = level.getMaxBuildHeight() - 1;
        BlockPos min = new BlockPos(Math.min(LabCommands.i(c, "x1"), LabCommands.i(c, "x2")), lo, Math.min(LabCommands.i(c, "z1"), LabCommands.i(c, "z2")));
        BlockPos max = new BlockPos(Math.max(LabCommands.i(c, "x1"), LabCommands.i(c, "x2")), hi, Math.max(LabCommands.i(c, "z1"), LabCommands.i(c, "z2")));
        long v = volume(min, max);
        if (v > MAX_VOLUME * 4) {
            throw new Util.LabFail("rectangle times world height holds " + v + " blocks, the limit is " + (MAX_VOLUME * 4) + ": split it");
        }
        Util.loadChunks(level, min, max);
        List<String> removedBuildings = unregisterBuildings(level, min, max);
        BlockState air = Blocks.AIR.defaultBlockState();
        int changed = 0;
        int surface = lo - 1;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int y = hi; y >= lo; y--) {
            int i = y - lo;
            BlockState target = i < layers.size() && layers.get(i) != null ? layers.get(i) : air;
            if (!target.isAir() && surface < lo) {
                surface = y;
            }
            for (int z = min.getZ(); z <= max.getZ(); z++) {
                for (int x = min.getX(); x <= max.getX(); x++) {
                    p.set(x, y, z);
                    BlockState state = level.getBlockState(p);
                    if (state == target) {
                        continue;
                    }
                    if (state.hasBlockEntity()) {
                        level.removeBlockEntity(p);
                    }
                    level.setBlock(p, target, QUIET_FLAGS);
                    if (state.hasBlockEntity() && !target.hasBlockEntity()) {
                        level.removeBlockEntity(p);
                    }
                    changed++;
                }
            }
        }
        int entities = 0;
        for (Entity e : level.getEntities((Entity) null, box(min, max), e -> !(e instanceof Player))) {
            e.discard();
            entities++;
        }
        int unforced = Util.unforce(level, min, max);
        return "x=" + min.getX() + ".." + max.getX() + " z=" + min.getZ() + ".." + max.getZ() + " surface_y=" + surface + " blocks_changed=" + changed
            + " unforced_chunks=" + unforced + " entities_removed=" + entities + " buildings_unregistered=" + removedBuildings.size() + " " + removedBuildings;
    }

    /** Sets the whole box to one block state, quietly (no neighbour updates). Used to put flat ground back. */
    static String fill(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel level = c.getSource().getLevel();
        BlockPos[] box = box(c, level);
        BlockPos min = box[0];
        BlockPos max = box[1];
        String spec = LabCommands.s(c, "blockstate").trim();
        BlockState state;
        try {
            state = BlockStateParser.parseForBlock(level.holderLookup(Registries.BLOCK), spec, false).blockState();
        } catch (Exception e) {
            throw new Util.LabFail("bad block state '" + spec + "': " + e.getMessage());
        }
        Util.loadChunks(level, min, max);
        int changed = 0;
        BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int y = min.getY(); y <= max.getY(); y++) {
            for (int z = min.getZ(); z <= max.getZ(); z++) {
                for (int x = min.getX(); x <= max.getX(); x++) {
                    p.set(x, y, z);
                    BlockState old = level.getBlockState(p);
                    if (old == state) {
                        continue;
                    }
                    if (old.hasBlockEntity()) {
                        level.removeBlockEntity(p);
                    }
                    level.setBlock(p, state, QUIET_FLAGS);
                    changed++;
                }
            }
        }
        return "min=" + Util.posStr(min) + " max=" + Util.posStr(max) + " state=" + Util.stateStr(state) + " changed=" + changed;
    }
}
