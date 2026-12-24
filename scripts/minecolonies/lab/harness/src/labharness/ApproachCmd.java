package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.minecolonies.api.entity.ModEntities;
import com.minecolonies.api.entity.citizen.AbstractEntityCitizen;
import com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate;
import com.minecolonies.core.entity.pathfinding.pathjobs.AbstractPathJob;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveCloseToXNearY;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.Map;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.level.pathfinder.Node;

/**
 * lab approach: does somebody who stands outside a building find the way to its hut block? The mod's own path searches from eight
 * points around the box, followed leg by leg: a search that does not reach the goal gives the way to the nearest point it saw; the
 * walker goes there, pauses (10 ticks more after every failed search) and searches again. After about 2400 ticks with one goal, which
 * is 21 failed searches, the mod teleports him, so more than 21 searches = he does not get there by himself.
 */
final class ApproachCmd {
    private static final int MAX = 21;

    private ApproachCmd() {
    }

    /** lab walkable x1 z1 x2 z2: are all chunks here in the state in which entities move (the path finder sees no others)? */
    static String walkable(CommandContext<CommandSourceStack> c) {
        ServerLevel world = c.getSource().getLevel();
        int n = 0;
        int bad = 0;
        for (int x = Math.min(LabCommands.i(c, "x1"), LabCommands.i(c, "x2")) >> 4; x <= Math.max(LabCommands.i(c, "x1"), LabCommands.i(c, "x2")) >> 4; x++) {
            for (int z = Math.min(LabCommands.i(c, "z1"), LabCommands.i(c, "z2")) >> 4; z <= Math.max(LabCommands.i(c, "z1"), LabCommands.i(c, "z2")) >> 4; z++) {
                n++;
                if (!com.minecolonies.api.util.WorldUtil.isEntityChunkLoaded(world, x, z)) {
                    bad++;
                }
            }
        }
        return "ready=" + (bad == 0) + " chunks=" + n + " not_ready=" + bad;
    }

    /** lab approach x y z bx1 bz1 bx2 bz2 dist repeats outfile: x y z = hut block, bx1..bz2 = the box to stand outside of */
    static String approach(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        BlockPos hut = LabCommands.p(c, "x", "y", "z");
        int ax = Math.min(LabCommands.i(c, "x1"), LabCommands.i(c, "x2"));
        int bx = Math.max(LabCommands.i(c, "x1"), LabCommands.i(c, "x2"));
        int az = Math.min(LabCommands.i(c, "z1"), LabCommands.i(c, "z2"));
        int bz = Math.max(LabCommands.i(c, "z1"), LabCommands.i(c, "z2"));
        int d = LabCommands.i(c, "dist");
        int repeats = LabCommands.i(c, "repeats");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        int mx = (ax + bx) / 2;
        int mz = (az + bz) / 2;
        Map<String, int[]> starts = new LinkedHashMap<>();
        starts.put("north", new int[]{mx, az - d});
        starts.put("south", new int[]{mx, bz + d});
        starts.put("west", new int[]{ax - d, mz});
        starts.put("east", new int[]{bx + d, mz});
        starts.put("north-west", new int[]{ax - d, az - d});
        starts.put("north-east", new int[]{bx + d, az - d});
        starts.put("south-west", new int[]{ax - d, bz + d});
        starts.put("south-east", new int[]{bx + d, bz + d});
        AbstractEntityCitizen walker = ModEntities.CITIZEN.create(world);       // never enters the world: only its size and walking options count
        if (walker == null) {
            throw new Util.LabFail("cannot make a citizen");
        }
        MinecoloniesAdvancedPathNavigate nav = (MinecoloniesAdvancedPathNavigate) walker.getNavigation();
        int range = (int) walker.getAttribute(Attributes.FOLLOW_RANGE).getValue();
        BlockPos centre = new BlockPos(mx, hut.getY(), mz);
        JsonObject root = new JsonObject();
        root.add("hut", Util.pos(hut));
        root.addProperty("range", range);
        JsonArray rows = new JsonArray();
        int worst = 0;
        String worstAt = "";
        int lost = 0;
        for (Map.Entry<String, int[]> s : starts.entrySet()) {
            int x = s.getValue()[0];
            int z = s.getValue()[1];
            BlockPos start = new BlockPos(x, world.getHeight(Heightmap.Types.MOTION_BLOCKING_NO_LEAVES, x, z), z);
            JsonObject row = new JsonObject();
            row.addProperty("start", s.getKey());
            row.add("pos", Util.pos(start));
            for (String kind : new String[]{"to_block", "to_building"}) {
                JsonArray runs = new JsonArray();
                for (int r = 0; r < repeats; r++) {
                    BlockPos at = start;
                    JsonObject run = new JsonObject();
                    JsonArray ends = new JsonArray();
                    int n = 0;
                    int steps = 0;
                    long nodes = 0;
                    boolean there = false;
                    while (n < MAX && !there) {
                        walker.setPos(at.getX() + 0.5, at.getY(), at.getZ() + 0.5);
                        walker.setOnGround(true);
                        AbstractPathJob job = kind.equals("to_block") ? new PathJobMoveToLocation(world, at, hut, range, walker)
                            : new PathJobMoveCloseToXNearY(world, hut, centre, 1, walker);
                        job.setPathingOptions(nav.getPathingOptions());
                        // through the mod's own executor and result object: only there the "reaches its goal" flag can be read
                        job.getResult().startJob(com.minecolonies.core.entity.pathfinding.Pathfinding.getExecutor());
                        long until = System.nanoTime() + 5_000_000_000L;
                        while (!job.getResult().isDone() && System.nanoTime() < until) {
                            Thread.onSpinWait();
                        }
                        net.minecraft.world.level.pathfinder.Path p = job.getResult().getPath();
                        n++;
                        nodes += job.getResult().searchedNodes;
                        there = job.getResult().isPathReachingDestination();
                        Node e = p == null ? null : p.getEndNode();
                        if (e != null) {
                            steps += p.getNodeCount();
                            at = new BlockPos(e.x, e.y, e.z);
                        }
                        if (ends.size() < 6) {
                            ends.add(Util.posStr(at));
                        }
                    }
                    run.addProperty("searches", n);
                    run.addProperty("arrived", there);
                    run.addProperty("steps", steps);
                    run.addProperty("nodes", nodes);
                    run.add("ends", ends);
                    runs.add(run);
                    if (!there) {
                        lost++;
                    }
                    int score = there ? n : MAX + 1;
                    if (score > worst) {
                        worst = score;
                        worstAt = s.getKey() + "/" + kind;
                    }
                }
                row.add(kind, runs);
            }
            rows.add(row);
        }
        root.add("rows", rows);
        walker.discard();
        long bytes = Util.writeJson(out, root);
        return "worst=" + (worst > MAX ? "not_there" : worst) + " from=" + worstAt + " walks_not_there=" + lost + " of=" + starts.size() * repeats * 2 + " bytes=" + bytes + " out=" + out;
    }
}
