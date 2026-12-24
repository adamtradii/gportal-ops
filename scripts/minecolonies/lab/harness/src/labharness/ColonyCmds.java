package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildingextensions.IBuildingExtension;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.colony.buildings.modules.IBuildingModule;
import com.minecolonies.api.colony.buildings.modules.IModuleWithExternalBlocks;
import com.minecolonies.api.colony.claim.IChunkClaimData;
import com.minecolonies.api.colony.workorders.IServerWorkOrder;
import com.minecolonies.api.tileentities.AbstractTileEntityColonyBuilding;
import com.minecolonies.core.colony.buildingextensions.PlantationField;
import com.minecolonies.core.colony.buildings.workerbuildings.BuildingBarracks;
import com.mojang.brigadier.context.CommandContext;
import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Tuple;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;

/** lab dump, lab reset. */
final class ColonyCmds {
    private static final Comparator<BlockPos> POS_ORDER =
        Comparator.comparingInt((BlockPos p) -> p.getY()).thenComparingInt(p -> p.getZ()).thenComparingInt(p -> p.getX());
    /** Fields already reported under their own keys. */
    private static final Set<String> SKIP_FIELDS = Set.of("location", "lowerCorner", "higherCorner", "parentSchematic");

    private ColonyCmds() {
    }

    static String reset(CommandContext<CommandSourceStack> c) {
        List<IColony> all = new ArrayList<>(IColonyManager.getInstance().getAllColonies());
        int buildings = 0;
        for (IColony colony : all) {
            buildings += colony.getServerBuildingManager().getBuildings().size();
            // The mod's own delete path (/minecolonies colony delete uses the same call); canDestroy=false keeps the
            // blocks of the buildings, only the hut blocks are removed by the mod.
            IColonyManager.getInstance().deleteColonyByWorld(colony.getID(), false, (ServerLevel) colony.getWorld());
        }
        int left = IColonyManager.getInstance().getAllColonies().size();
        Pending.clear();
        int unforced = 0;
        for (ServerLevel level : c.getSource().getServer().getAllLevels()) {
            unforced += Util.unforceAll(level);
        }
        if (left != 0) {
            throw new Util.LabFail(left + " colonies are still registered after deleteColonyByWorld");
        }
        return "colonies_deleted=" + all.size() + " buildings=" + buildings + " unforced_chunks=" + unforced;
    }

    /** lab building x y z <outfile>: the same record as in lab dump, for one building and its child buildings only. */
    static String buildingAt(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        world.getChunkAt(pos);
        IBuilding b = IColonyManager.getInstance().getBuilding(world, pos);
        if (b == null) {
            throw new Util.LabFail("no building registered at " + Util.posStr(pos));
        }
        JsonObject root = building(world, b);
        root.addProperty("colony", b.getColony().getID());
        JsonArray children = new JsonArray();
        for (BlockPos p : b.getChildren()) {
            IBuilding child = b.getColony().getServerBuildingManager().getBuilding(p);
            if (child != null) {
                children.add(building(world, child));
            }
        }
        root.add("child_buildings", children);
        long bytes = Util.writeJson(out, root);
        return "type=" + b.getBuildingType().getRegistryName() + " level=" + b.getBuildingLevel() + " max_level=" + b.getMaxBuildingLevel()
            + " colony=" + b.getColony().getID() + " children=" + children.size() + " bytes=" + bytes + " out=" + out;
    }

    /** lab colonyat x z: which colony owns the chunk, where its town hall is, how much it claims. */
    static String colonyAt(CommandContext<CommandSourceStack> c) {
        ServerLevel world = c.getSource().getLevel();
        BlockPos pos = new BlockPos(LabCommands.i(c, "x"), world.getSeaLevel(), LabCommands.i(c, "z"));
        world.getChunkAt(pos);
        IColony colony = IColonyManager.getInstance().getColonyByPosFromWorld(world, pos);
        if (colony == null) {
            return "id=0";
        }
        IBuilding th = colony.getServerBuildingManager().getTownHall();
        return "id=" + colony.getID() + " name=\"" + colony.getName() + "\" owner=" + colony.getPermissions().getOwnerName() + " center=" + Util.posStr(colony.getCenter())
            + " townhall=" + (th == null ? "none" : Util.posStr(th.getPosition())) + " townhall_level=" + (th == null ? 0 : th.getBuildingLevel())
            + " buildings=" + colony.getServerBuildingManager().getBuildings().size() + " claimed_chunks=" + claimedChunks(colony).size();
    }

    /** The position in a (position, something) pair, vanilla's Tuple or the mod's own class of the same name; else null. */
    private static BlockPos tuplePos(Object o) {
        Object a = o instanceof Tuple<?, ?> t ? t.getA() : o instanceof com.minecolonies.api.util.Tuple<?, ?> t ? t.getA() : null;
        return a instanceof BlockPos p ? p : null;
    }

    private static List<ChunkPos> claimedChunks(IColony colony) {
        List<ChunkPos> owned = new ArrayList<>();
        Map<ChunkPos, IChunkClaimData> claims = IColonyManager.getInstance().getClaimData(colony.getDimension());
        if (claims != null) {
            for (Map.Entry<ChunkPos, IChunkClaimData> e : claims.entrySet()) {
                if (e.getValue() != null && e.getValue().getOwningColony() == colony.getID()) {
                    owned.add(e.getKey());
                }
            }
        }
        return owned;
    }

    /**
     * lab claim x z range: claims every chunk within range (0..10) of the position for the colony that owns the position,
     * with the call of the mod's own command "/minecolonies colony claim <id> <range 0..10> true"
     * (CommandClaimChunks -> ChunkDataHelper.staticClaimInRange). Then asks the mod for the owner of all of them.
     */
    static String claim(CommandContext<CommandSourceStack> c) {
        ServerLevel world = c.getSource().getLevel();
        BlockPos pos = new BlockPos(LabCommands.i(c, "x"), world.getSeaLevel(), LabCommands.i(c, "z"));
        int range = LabCommands.i(c, "range");
        world.getChunkAt(pos);
        IColony colony = IColonyManager.getInstance().getColonyByPosFromWorld(world, pos);
        if (colony == null) {
            throw new Util.LabFail("no colony owns the chunk of " + pos.getX() + "," + pos.getZ());
        }
        int before = claimedChunks(colony).size();
        com.minecolonies.core.util.ChunkDataHelper.staticClaimInRange((com.minecolonies.core.colony.Colony) colony, true, pos, range, world, false);
        ChunkPos center = new ChunkPos(pos);
        int ours = 0;
        int other = 0;
        for (int cx = center.x - range; cx <= center.x + range; cx++) {
            for (int cz = center.z - range; cz <= center.z + range; cz++) {
                IColony owner = IColonyManager.getInstance().getColonyByPosFromWorld(world, new BlockPos(cx * 16 + 8, pos.getY(), cz * 16 + 8));
                if (owner == colony) {
                    ours++;
                } else {
                    other++;
                }
            }
        }
        if (other > 0) {
            throw new Util.LabFail(other + " of " + (ours + other) + " chunks do not belong to colony " + colony.getID() + " after the claim");
        }
        return "colony=" + colony.getID() + " range=" + range + " chunks_checked=" + ours + " claimed_before=" + before + " claimed_after=" + claimedChunks(colony).size()
            + " x=" + (center.x - range) * 16 + ".." + ((center.x + range) * 16 + 15) + " z=" + (center.z - range) * 16 + ".." + ((center.z + range) * 16 + 15);
    }

    /** lab delcolony <id>: the mod's own delete path for one colony; blocks stay, hut blocks go (as in lab reset). */
    static String deleteColony(CommandContext<CommandSourceStack> c) {
        int id = LabCommands.i(c, "id");
        ServerLevel world = c.getSource().getLevel();
        IColony colony = IColonyManager.getInstance().getColonyByWorld(id, world);
        if (colony == null) {
            throw new Util.LabFail("no colony " + id);
        }
        int buildings = colony.getServerBuildingManager().getBuildings().size();
        IColonyManager.getInstance().deleteColonyByWorld(id, false, world);
        if (IColonyManager.getInstance().getColonyByWorld(id, world) != null) {
            throw new Util.LabFail("colony " + id + " is still registered after deleteColonyByWorld");
        }
        return "id=" + id + " buildings=" + buildings;
    }

    /** lab colony <id> <outfile>: the record of lab dump for one colony. */
    static String colonyById(CommandContext<CommandSourceStack> c) throws Exception {
        int id = LabCommands.i(c, "id");
        IColony colony = IColonyManager.getInstance().getColonyByWorld(id, c.getSource().getLevel());
        if (colony == null) {
            throw new Util.LabFail("no colony " + id);
        }
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        JsonObject co = colony(colony);
        long bytes = Util.writeJson(out, co);
        return "id=" + id + " buildings=" + co.getAsJsonArray("buildings").size() + " extensions=" + co.getAsJsonArray("extensions").size()
            + " citizens=" + co.getAsJsonArray("citizens").size() + " bytes=" + bytes + " out=" + out;
    }

    /** Fields the colony knows (farm fields, plantation fields): position, type, valid, modules, working positions. */
    private static JsonArray extensions(IColony colony, ServerLevel world) {
        List<IBuildingExtension> all = new ArrayList<>();
        colony.getServerBuildingManager().getMatchingBuildingExtension(e -> {
            all.add(e);
            return false;
        });
        all.sort((a, b) -> POS_ORDER.compare(a.getPosition(), b.getPosition()));
        JsonArray out = new JsonArray();
        for (IBuildingExtension e : all) {
            JsonObject o = new JsonObject();
            world.getChunkAt(e.getPosition());
            o.addProperty("type", e.getBuildingExtensionType().getRegistryName().toString());
            o.add("pos", Util.pos(e.getPosition()));
            o.addProperty("valid", e.isValidPlacement(colony));
            o.add("building", e.getBuildingId() == null ? JsonNull.INSTANCE : Util.pos(e.getBuildingId()));
            JsonArray mods = new JsonArray();
            e.getModules().forEach(m -> mods.add(m.getClass().getSimpleName()));
            o.add("modules", mods);
            if (e instanceof PlantationField pf) {
                o.addProperty("work_tag", pf.getModule().getWorkTag());
                o.add("working_positions", posList(pf.getWorkingPositions()));
            }
            out.add(o);
        }
        return out;
    }

    static String dump(CommandContext<CommandSourceStack> c) throws Exception {
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        JsonArray colonies = new JsonArray();
        int buildingCount = 0;
        int citizenCount = 0;
        for (IColony colony : IColonyManager.getInstance().getAllColonies()) {
            JsonObject co = colony(colony);
            buildingCount += co.getAsJsonArray("buildings").size();
            citizenCount += co.getAsJsonArray("citizens").size();
            colonies.add(co);
        }
        JsonObject root = new JsonObject();
        root.addProperty("game_time", c.getSource().getLevel().getGameTime());
        root.add("colonies", colonies);
        long bytes = Util.writeJson(out, root);
        return "colonies=" + colonies.size() + " buildings=" + buildingCount + " citizens=" + citizenCount + " bytes=" + bytes + " out=" + out;
    }

    private static JsonObject colony(IColony colony) {
        ServerLevel world = (ServerLevel) colony.getWorld();
        JsonObject co = new JsonObject();
        co.addProperty("id", colony.getID());
        co.addProperty("name", colony.getName());
        co.addProperty("dimension", colony.getDimension().location().toString());
        co.add("center", Util.pos(colony.getCenter()));
        co.addProperty("pack", colony.getStructurePack());
        co.addProperty("state", String.valueOf(colony.getState()));
        co.addProperty("owner", colony.getPermissions().getOwnerName());
        co.addProperty("loaded_chunks", colony.getLoadedChunkCount());
        co.addProperty("close_subscribers", colony.getPackageManager().getCloseSubscribers().size());
        co.addProperty("important_players", colony.getPackageManager().getImportantColonyPlayers().size());

        // Chunks this colony owns (static claim around the town hall plus building claims).
        JsonObject claim = new JsonObject();
        JsonArray chunks = new JsonArray();
        int minX = Integer.MAX_VALUE, minZ = Integer.MAX_VALUE, maxX = Integer.MIN_VALUE, maxZ = Integer.MIN_VALUE;
        Map<ChunkPos, IChunkClaimData> claims = IColonyManager.getInstance().getClaimData(colony.getDimension());
        if (claims != null) {
            List<ChunkPos> owned = new ArrayList<>();
            for (Map.Entry<ChunkPos, IChunkClaimData> e : claims.entrySet()) {
                if (e.getValue() != null && e.getValue().getOwningColony() == colony.getID()) {
                    owned.add(e.getKey());
                }
            }
            owned.sort(Comparator.comparingInt((ChunkPos p) -> p.z).thenComparingInt(p -> p.x));
            for (ChunkPos p : owned) {
                JsonArray a = new JsonArray();
                a.add(p.x);
                a.add(p.z);
                chunks.add(a);
                minX = Math.min(minX, p.x);
                maxX = Math.max(maxX, p.x);
                minZ = Math.min(minZ, p.z);
                maxZ = Math.max(maxZ, p.z);
            }
        }
        claim.addProperty("count", chunks.size());
        if (chunks.size() > 0) {
            JsonArray mn = new JsonArray();
            mn.add(minX * 16);
            mn.add(minZ * 16);
            JsonArray mx = new JsonArray();
            mx.add(maxX * 16 + 15);
            mx.add(maxZ * 16 + 15);
            claim.add("min_block_xz", mn);
            claim.add("max_block_xz", mx);
        }
        claim.add("chunks", chunks);
        co.add("claimed_chunks", claim);

        JsonArray buildings = new JsonArray();
        List<IBuilding> list = new ArrayList<>(colony.getServerBuildingManager().getBuildings().values());
        list.sort((a, b) -> POS_ORDER.compare(a.getPosition(), b.getPosition()));
        for (IBuilding b : list) {
            buildings.add(building(world, b));
        }
        co.add("buildings", buildings);
        co.add("extensions", extensions(colony, world));

        JsonArray citizens = new JsonArray();
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            JsonObject ci = new JsonObject();
            ci.addProperty("id", cd.getId());
            ci.addProperty("name", cd.getName());
            ci.addProperty("female", cd.isFemale());
            ci.addProperty("child", cd.isChild());
            String job = null;
            try {
                if (cd.getJob() != null) {
                    job = cd.getJob().getJobRegistryEntry().getKey().toString();
                }
            } catch (Throwable t) {
                job = "?" + t.getClass().getSimpleName();
            }
            ci.addProperty("job", job);
            ci.add("home", cd.getHomeBuilding() == null ? JsonNull.INSTANCE : Util.pos(cd.getHomeBuilding().getPosition()));
            ci.add("work", cd.getWorkBuilding() == null ? JsonNull.INSTANCE : Util.pos(cd.getWorkBuilding().getPosition()));
            ci.addProperty("entity_loaded", cd.getEntity().isPresent());
            cd.getEntity().ifPresent(e -> ci.add("entity_pos", Util.pos(e.blockPosition())));
            ci.add("last_position", cd.getLastPosition() == null ? JsonNull.INSTANCE : Util.pos(cd.getLastPosition()));
            citizens.add(ci);
        }
        co.addProperty("citizen_count", citizens.size());
        co.addProperty("max_citizens", colony.getCitizenManager().getMaxCitizens());
        co.add("citizens", citizens);

        JsonArray orders = new JsonArray();
        for (IServerWorkOrder wo : colony.getWorkManager().getWorkOrders().values()) {
            JsonObject o = new JsonObject();
            o.addProperty("id", wo.getID());
            o.addProperty("type", String.valueOf(wo.getWorkOrderType()));
            o.addProperty("class", wo.getClass().getSimpleName());
            o.add("location", Util.pos(wo.getLocation()));
            o.addProperty("pack", wo.getStructurePack());
            o.addProperty("path", wo.getStructurePath());
            o.addProperty("current_level", wo.getCurrentLevel());
            o.addProperty("target_level", wo.getTargetLevel());
            o.addProperty("claimed", wo.isClaimed());
            o.add("claimed_by", wo.getClaimedBy() == null ? JsonNull.INSTANCE : Util.pos(wo.getClaimedBy()));
            o.addProperty("stage", String.valueOf(wo.getStage()));
            orders.add(o);
        }
        co.add("work_orders", orders);
        return co;
    }

    private static JsonObject building(ServerLevel world, IBuilding b) {
        BlockPos pos = b.getPosition();
        world.getChunkAt(pos);
        BlockState hutState = world.getBlockState(pos);
        JsonObject bo = new JsonObject();
        bo.addProperty("type", b.getBuildingType().getRegistryName().toString());
        bo.addProperty("class", b.getClass().getSimpleName());
        bo.addProperty("hut_block", BuiltInRegistries.BLOCK.getKey(hutState.getBlock()).toString());
        bo.addProperty("hut_state", Util.stateStr(hutState));
        bo.add("pos", Util.pos(pos));
        bo.addProperty("level", b.getBuildingLevel());
        bo.addProperty("max_level", b.getMaxBuildingLevel());
        bo.addProperty("rotmir", String.valueOf(b.getRotationMirror()));
        if (b.getRotationMirror() != null) {
            bo.addProperty("rotation", String.valueOf(b.getRotationMirror().rotation()));
            bo.addProperty("mirrored", b.getRotationMirror().isMirrored());
        }
        bo.addProperty("pack", b.getStructurePack());
        bo.addProperty("path", b.getBlueprintPath());
        bo.addProperty("building_schematic", b.getSchematicName());
        bo.addProperty("is_built", b.isBuilt());
        bo.addProperty("deconstructed", b.isDeconstructed());
        Tuple<BlockPos, BlockPos> corners = b.getCorners();
        JsonArray ca = new JsonArray();
        ca.add(Util.pos(corners.getA()));
        ca.add(Util.pos(corners.getB()));
        bo.add("corners", ca);
        BlockPos parent = b.getParent();
        bo.add("parent", parent == null || parent.equals(BlockPos.ZERO) ? JsonNull.INSTANCE : Util.pos(parent));
        bo.add("children", posList(b.getChildren()));

        // The hut block entity: schematic name and every tag of its tag map as world positions.
        JsonObject tags = new JsonObject();
        BlockEntity be = world.getBlockEntity(pos);
        if (be instanceof AbstractTileEntityColonyBuilding te) {
            bo.addProperty("te_schematic_name", te.getSchematicName());
            bo.addProperty("te_pack", te.getPackName());
            bo.addProperty("te_path", te.getBlueprintPath());
            Tuple<BlockPos, BlockPos> tc = te.getInWorldCorners();
            JsonArray tca = new JsonArray();
            tca.add(Util.pos(tc.getA()));
            tca.add(Util.pos(tc.getB()));
            bo.add("te_corners", tca);
            Map<String, Set<BlockPos>> byName = new TreeMap<>(te.getWorldTagNamePosMap());
            for (Map.Entry<String, Set<BlockPos>> e : byName.entrySet()) {
                tags.add(e.getKey(), posList(e.getValue()));
            }
        } else {
            bo.addProperty("te_missing", true);
        }
        bo.add("tags", tags);

        // What the building registered from its structure, through the API.
        bo.add("containers", posBlockList(world, b.getContainers()));
        JsonObject moduleBlocks = new JsonObject();
        JsonArray moduleNames = new JsonArray();
        try {
            for (IBuildingModule m : b.getModules()) {
                moduleNames.add(m.getClass().getSimpleName());
            }
            for (IModuleWithExternalBlocks m : b.getModulesByType(IModuleWithExternalBlocks.class)) {
                moduleBlocks.add(m.getClass().getSimpleName(), posBlockList(world, m.getRegisteredBlocks()));
            }
        } catch (Throwable t) {
            bo.addProperty("modules_error", t.toString());
        }
        bo.add("modules", moduleNames);
        bo.add("module_blocks", moduleBlocks);
        if (b instanceof BuildingBarracks barracks) {
            bo.add("towers", posBlockList(world, barracks.getTowers()));
        }
        // Everything else that holds positions, read from the private fields of the building and its modules.
        JsonObject fields = new JsonObject();
        collectPositionFields(world, b, fields);
        try {
            for (IBuildingModule m : b.getModules()) {
                collectPositionFields(world, m, fields);
            }
        } catch (Throwable t) {
            fields.addProperty("_error", t.toString());
        }
        bo.add("position_fields", fields);

        JsonArray assigned = new JsonArray();
        for (ICitizenData cd : b.getAllAssignedCitizen()) {
            assigned.add(cd.getId());
        }
        bo.add("assigned_citizens", assigned);
        try {
            bo.addProperty("nbt", b.serializeNBT(world.registryAccess()).toString());
        } catch (Throwable t) {
            Util.LOG.error("lab dump: serializeNBT failed for building at " + pos, t);
            bo.addProperty("nbt_error", t.toString());
        }
        return bo;
    }

    private static JsonArray posList(Collection<BlockPos> positions) {
        JsonArray a = new JsonArray();
        if (positions != null) {
            positions.stream().sorted(POS_ORDER).forEach(p -> a.add(Util.pos(p)));
        }
        return a;
    }

    /** [{pos:[x,y,z], block:"id"}] with the block that is in the world at that position now. */
    private static JsonArray posBlockList(ServerLevel world, Collection<BlockPos> positions) {
        JsonArray a = new JsonArray();
        if (positions != null) {
            positions.stream().sorted(POS_ORDER).forEach(p -> {
                JsonObject o = new JsonObject();
                o.add("pos", Util.pos(p));
                world.getChunkAt(p);
                o.addProperty("block", BuiltInRegistries.BLOCK.getKey(world.getBlockState(p).getBlock()).toString());
                a.add(o);
            });
        }
        return a;
    }

    /** Non-static fields holding a BlockPos, a collection of BlockPos, or a map keyed (or valued) by BlockPos. */
    private static void collectPositionFields(ServerLevel world, Object target, JsonObject out) {
        for (Class<?> k = target.getClass(); k != null && k != Object.class; k = k.getSuperclass()) {
            for (Field f : k.getDeclaredFields()) {
                if (Modifier.isStatic(f.getModifiers()) || SKIP_FIELDS.contains(f.getName())) {
                    continue;
                }
                try {
                    f.setAccessible(true);
                    Object v = f.get(target);
                    List<BlockPos> found = new ArrayList<>();
                    if (v instanceof BlockPos p) {
                        if (!p.equals(BlockPos.ZERO)) {
                            found.add(p);
                        }
                    } else if (v instanceof Collection<?> col) {
                        if (!col.isEmpty() && col.stream().allMatch(e -> e instanceof BlockPos)) {
                            col.forEach(e -> found.add((BlockPos) e));
                        } else if (!col.isEmpty() && col.stream().allMatch(e -> tuplePos(e) != null)) {
                            // graveyard: position + facing
                            col.forEach(e -> found.add(tuplePos(e)));
                        }
                    } else if (v instanceof Map<?, ?> map && !map.isEmpty()) {
                        if (map.keySet().stream().allMatch(e -> e instanceof BlockPos)) {
                            map.keySet().forEach(e -> found.add((BlockPos) e));
                        } else if (map.values().stream().allMatch(e -> e instanceof BlockPos)) {
                            map.values().forEach(e -> found.add((BlockPos) e));
                        } else if (map.values().stream().allMatch(e -> e instanceof Collection<?> l && l.stream().allMatch(q -> q instanceof BlockPos))) {
                            // concrete mixer: water height -> positions
                            map.values().forEach(e -> ((Collection<?>) e).forEach(q -> found.add((BlockPos) q)));
                        }
                    }
                    if (!found.isEmpty()) {
                        out.add(k.getSimpleName() + "." + f.getName(), posBlockList(world, found));
                    }
                } catch (Throwable t) {
                    out.addProperty("_unreadable_" + k.getSimpleName() + "." + f.getName(), t.getClass().getSimpleName());
                }
            }
        }
    }
}
