package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.ldtteam.structurize.blockentities.interfaces.IBlueprintDataProviderBE;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.util.EntityUtils;
import com.minecolonies.core.entity.pathfinding.PathingOptions;
import com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Tuple;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.pathfinder.Node;

/** Routes found with the mod's own path search and checked for a body that fits. A partial path is walked to its end and searched again from there, as a walker does. */
final class RouteCmds {
    private static final int MAX_LEGS = 14;
    private static final int THREADS = 2;
    private static final Set<String> USED = Set.of("minecolonies:blockminecoloniesrack", "minecraft:furnace", "minecraft:smoker", "minecraft:blast_furnace", "minecraft:crafting_table",
        "minecraft:brewing_stand", "minecraft:enchanting_table", "minecraft:barrel", "minecraft:chest", "minecraft:lectern", "minecraft:stonecutter", "minecraft:bookshelf", "minecraft:target",
        "minecolonies:barrel_block", "minecraft:beehive", "minecraft:campfire", "minecraft:composter", "minecraft:cauldron");
    private static final Set<String> SKIP_TAGS = Set.of("groundlevel", "building_sign", "invisible", "cobble", "portal", "gate", "deactivated");

    private RouteCmds() {
    }

    private static final class Trip {
        String from;
        String to;
        BlockPos start;
        BlockPos dest;
        BlockPos at;
        int up;
        int side;
        final List<BlockPos> ends = new ArrayList<>();
        String result;
        PathJobMoveToLocation job;

        boolean arrived(BlockPos e) {
            return Math.abs(e.getY() - dest.getY()) <= up && Math.abs(e.getX() - dest.getX()) + Math.abs(e.getZ() - dest.getZ()) <= side;
        }
    }

    private static Mob walker(IColony colony) {
        for (ICitizenData d : colony.getCitizenManager().getCitizens()) {
            if (d.getEntity().isPresent() && !d.isChild()) {
                return d.getEntity().get();
            }
        }
        throw new Util.LabFail("no colonist is loaded");
    }

    private static List<IBuilding> buildings(IColony colony) {
        List<IBuilding> all = new ArrayList<>(colony.getServerBuildingManager().getBuildings().values());
        all.sort(Comparator.comparing(IBuilding::getPosition));
        return all;
    }

    private static Trip trip(String from, String to, BlockPos start, BlockPos dest, int side, int up) {
        Trip t = new Trip();
        t.from = from;
        t.to = to;
        t.start = start;
        t.at = start;
        t.dest = dest;
        t.side = side;
        t.up = up;
        return t;
    }

    /** lab routes <step> <file>: from every building to every step-th building */
    static String routes(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        IColony colony = IColonyManager.getInstance().getAllColonies().get(0);
        int step = LabCommands.i(c, "step");
        List<IBuilding> all = buildings(colony);
        List<Trip> trips = new ArrayList<>();
        JsonArray none = new JsonArray();
        for (int a = 0; a < all.size(); a++) {
            BlockPos s = EntityUtils.getSpawnPoint(world, all.get(a).getPosition());
            if (s == null) {
                none.add(name(all.get(a)));
                continue;
            }
            for (int b = a % step; b < all.size(); b += step) {
                if (a != b) {
                    trips.add(trip(name(all.get(a)), name(all.get(b)), s, all.get(b).getPosition(), 3, 1));
                }
            }
        }
        return run(world, walker(colony), trips, none, Util.outPath(LabCommands.s(c, "outfile")));
    }

    /** lab spots <file>: inside every building from the hut block to every rack, bed, machine and tagged spot */
    static String spots(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        IColony colony = IColonyManager.getInstance().getAllColonies().get(0);
        List<Trip> trips = new ArrayList<>();
        JsonArray none = new JsonArray();
        for (IBuilding b : buildings(colony)) {
            BlockPos s = EntityUtils.getSpawnPoint(world, b.getPosition());
            if (s == null) {
                none.add(name(b));
                continue;
            }
            Tuple<BlockPos, BlockPos> box = b.getCorners();
            for (BlockPos p : BlockPos.betweenClosed(box.getA(), box.getB())) {
                BlockState q = world.getBlockState(p);
                String id = BuiltInRegistries.BLOCK.getKey(q.getBlock()).toString();
                if (USED.contains(id) || q.getBlock() instanceof BedBlock && q.getValue(BedBlock.PART) == BedPart.HEAD) {
                    boolean high = id.endsWith("bookshelf") || id.endsWith("barrel") || id.endsWith("target") || id.endsWith("campfire");
                    trips.add(trip(name(b), id.substring(id.indexOf(':') + 1) + " " + Util.posStr(p), s, p.immutable(), high ? 4 : 2, high ? 4 : 2));
                }
            }
            if (world.getBlockEntity(b.getPosition()) instanceof IBlueprintDataProviderBE te) {
                for (Map.Entry<BlockPos, List<String>> e : te.getWorldTagPosMap().entrySet()) {
                    for (String tag : e.getValue()) {
                        if (!SKIP_TAGS.contains(tag)) {
                            trips.add(trip(name(b), "tag " + tag + " " + Util.posStr(e.getKey()), s, e.getKey(), 2, 2));
                        }
                    }
                }
            }
        }
        return run(world, walker(colony), trips, none, Util.outPath(LabCommands.s(c, "file")));
    }

    private static String run(ServerLevel world, Mob walker, List<Trip> trips, JsonArray none, Path out) throws Exception {
        PathingOptions options = ((MinecoloniesAdvancedPathNavigate) walker.getNavigation()).getPathingOptions();
        int range = (int) walker.getAttribute(Attributes.FOLLOW_RANGE).getValue();
        StepFit fit = new StepFit(world);
        long t0 = System.nanoTime();
        int legs = 0;
        ExecutorService pool = Executors.newFixedThreadPool(THREADS);
        try {
            List<Trip> open = new ArrayList<>(trips);
            while (!open.isEmpty()) {
                List<Trip> next = new ArrayList<>();
                for (int i = 0; i < open.size(); i += 60) {
                    List<Trip> batch = open.subList(i, Math.min(open.size(), i + 60));
                    List<Future<net.minecraft.world.level.pathfinder.Path>> run = new ArrayList<>();
                    for (Trip t : batch) {                                     // the chunk copy must be made on the server thread
                        t.job = new PathJobMoveToLocation(world, t.at, t.dest, range, walker);
                        t.job.setPathingOptions(options);
                        PathJobMoveToLocation j = t.job;
                        run.add(pool.submit(j::call));
                    }
                    for (int k = 0; k < batch.size(); k++) {
                        Trip t = batch.get(k);
                        net.minecraft.world.level.pathfinder.Path p = run.get(k).get();
                        legs++;
                        boolean reached = t.job.getResult().isPathReachingDestination();
                        t.job = null;
                        if (p != null) {
                            fit.path(p, t.from + " -> " + t.to);
                        }
                        Node end = p == null ? null : p.getEndNode();
                        BlockPos e = end == null ? null : new BlockPos(end.x, end.y, end.z);
                        if (reached || t.arrived(e == null ? t.at : e)) {
                            t.result = "ok";
                        } else if (e == null) {
                            t.result = "no path";
                        } else if (e.distManhattan(t.at) <= 1 || t.ends.contains(e)) {
                            t.result = "not reached";
                            t.ends.add(e);
                        } else if (t.ends.size() + 1 >= MAX_LEGS) {
                            t.result = "too many legs";
                            t.ends.add(e);
                        } else {
                            t.ends.add(e);
                            t.at = e;
                            next.add(t);
                        }
                    }
                }
                open = next;
            }
        } finally {
            pool.shutdownNow();
        }
        JsonObject root = new JsonObject();
        JsonArray rows = new JsonArray();
        int ok = 0;
        int partial = 0;
        Map<String, Integer> kinds = new TreeMap<>();
        for (Trip t : trips) {
            kinds.merge(t.to.split(" ")[0] + (t.to.startsWith("tag ") ? " " + t.to.split(" ")[1] : ""), 1, Integer::sum);
            if (t.result.equals("ok")) {
                ok++;
                if (t.ends.isEmpty()) {
                    continue;
                }
                partial++;
            }
            JsonObject o = new JsonObject();
            o.addProperty("from", t.from);
            o.addProperty("to", t.to);
            o.addProperty("start", Util.posStr(t.start));
            o.addProperty("dest", Util.posStr(t.dest));
            o.addProperty("result", t.result);
            JsonArray e = new JsonArray();
            t.ends.forEach(x -> e.add(Util.posStr(x)));
            o.add("ends", e);
            rows.add(o);
        }
        root.addProperty("trips", trips.size());
        root.addProperty("reached", ok);
        root.addProperty("reached_in_several_legs", partial);
        root.addProperty("steps_checked", fit.checked());
        root.add("no_place_to_start", none);
        root.add("rows", rows);
        root.add("tight", fit.report());
        JsonObject k = new JsonObject();
        if (kinds.size() < 120) {
            kinds.forEach(k::addProperty);
        }
        root.add("kinds", k);
        Files.writeString(out, root.toString());
        return "trips=" + trips.size() + " reached=" + ok + " in_several_legs=" + partial + " failed=" + (trips.size() - ok) + " searches=" + legs + " steps=" + fit.checked() + " tight=" + fit.bad()
            + " seconds=" + (System.nanoTime() - t0) / 1_000_000_000L + " no_start=" + none.size() + " out=" + out;
    }

    private static String name(IBuilding b) {
        return b.getBuildingType().getRegistryName().getPath() + b.getBuildingLevel() + "@" + Util.posStr(b.getPosition());
    }
}
