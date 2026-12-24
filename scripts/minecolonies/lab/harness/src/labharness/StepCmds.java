package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.entity.citizen.AbstractEntityCitizen;
import com.minecolonies.core.entity.pathfinding.SurfaceType;
import com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.CarpetBlock;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.pathfinder.Node;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * lab steps: steps up that the mod's path search takes and nobody can jump. The search refuses a step of more than 1.3 blocks, but when
 * it comes back to a place it has seen before it joins the nodes around it without looking at the heights again. What stands on a
 * carpet, a bed or a slab is one node higher than its feet, so something two blocks high beside it looks like a step of one block. Who
 * walks to such a goal jumps in front of it for ever: the mod frees nobody who is less than 3 blocks from where he wants to go.
 */
final class StepCmds {
    private static final double JUMP = 1.25;

    private StepCmds() {
    }

    private static double top(ServerLevel w, BlockPos p) {
        VoxelShape s = w.getBlockState(p).getCollisionShape(w, p);
        return s.isEmpty() ? 0 : s.max(Direction.Axis.Y);
    }

    private static boolean open(ServerLevel w, BlockPos p) {
        return top(w, p) <= 0.1 && w.getBlockState(p).getFluidState().isEmpty();
    }

    private static boolean stand(ServerLevel w, BlockPos p) {
        return SurfaceType.getSurfaceType(w, w.getBlockState(p.below()), p.below()) == SurfaceType.WALKABLE && open(w, p) && open(w, p.above());
    }

    /** where the feet really are when somebody stands at node p */
    private static double feet(ServerLevel w, BlockPos p) {
        double here = top(w, p);
        return here > 0 ? p.getY() + here : p.getY() - 1 + top(w, p.below());
    }

    private static boolean ladder(ServerLevel w, BlockPos p) {
        return w.getBlockState(p).getBlock() instanceof LadderBlock || w.getBlockState(p.below()).getBlock() instanceof LadderBlock;
    }

    private static JsonObject step(ServerLevel w, BlockPos a, BlockPos b) {
        JsonObject o = new JsonObject();
        o.add("low", Util.pos(a));
        o.add("high", Util.pos(b));
        o.addProperty("rise", Math.round((feet(w, b) - feet(w, a)) * 1000) / 1000.0);
        o.addProperty("low_block", Util.stateStr(w.getBlockState(top(w, a) > 0 ? a : a.below())));
        o.addProperty("high_block", Util.stateStr(w.getBlockState(b.below())));
        return o;
    }

    /**
     * lab way id x1 y1 z1 x2 y2 z2 outfile: one way of the mod's search with every node it went through, also the corner nodes (the cell
     * above the head of a jump, the edge of a drop) which it leaves out of the finished way
     */
    static String way(CommandContext<CommandSourceStack> c) throws Exception {
        IColony colony = BuildCmds.colony(c);
        ServerLevel w = (ServerLevel) colony.getWorld();
        BlockPos from = LabCommands.p(c, "x1", "y1", "z1");
        BlockPos to = LabCommands.p(c, "x2", "y2", "z2");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        AbstractEntityCitizen e = colony.getCitizenManager().getCitizens().stream().filter(cd -> cd.getJob() == null && !cd.isChild() && cd.getEntity().isPresent())
            .map(cd -> cd.getEntity().get()).findFirst().orElseThrow(() -> new Util.LabFail("no grown citizen without a job"));
        PathJobMoveToLocation job = new PathJobMoveToLocation(w, from, to, 100, e);
        job.setPathingOptions(((MinecoloniesAdvancedPathNavigate) e.getNavigation()).getPathingOptions());
        net.minecraft.world.level.pathfinder.Path p = job.call();
        java.lang.reflect.Field f = com.minecolonies.core.entity.pathfinding.pathjobs.AbstractPathJob.class.getDeclaredField("bestNode");
        f.setAccessible(true);
        java.util.LinkedList<JsonObject> nodes = new java.util.LinkedList<>();
        for (com.minecolonies.core.entity.pathfinding.MNode n = (com.minecolonies.core.entity.pathfinding.MNode) f.get(job); n != null; n = n.parent) {
            JsonObject o = new JsonObject();
            BlockPos q = new BlockPos(n.x, n.y, n.z);
            o.add("at", Util.pos(q));
            o.addProperty("ladder", n.isLadder());
            o.addProperty("corner", n.isCornerNode());
            o.addProperty("block", Util.stateStr(w.getBlockState(q)));
            o.addProperty("below", Util.stateStr(w.getBlockState(q.below())));
            nodes.addFirst(o);
        }
        JsonObject root = new JsonObject();
        JsonArray a = new JsonArray();
        nodes.forEach(a::add);
        root.add("nodes", a);
        root.addProperty("reaches", p != null && p.canReach());
        Util.writeJson(out, root);
        return "nodes=" + nodes.size() + " reaches=" + (p != null && p.canReach()) + " out=" + out;
    }

    /** lab steps id x1 y1 z1 x2 y2 z2 outfile */
    static String steps(CommandContext<CommandSourceStack> c) throws Exception {
        IColony colony = BuildCmds.colony(c);
        ServerLevel w = (ServerLevel) colony.getWorld();
        BlockPos p1 = LabCommands.p(c, "x1", "y1", "z1");
        BlockPos p2 = LabCommands.p(c, "x2", "y2", "z2");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        AbstractEntityCitizen e = null;
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            if (cd.getJob() == null && !cd.isChild() && cd.getEntity().isPresent()) {
                e = cd.getEntity().get();
                break;
            }
        }
        if (e == null) {
            throw new Util.LabFail("no grown citizen without a job");
        }
        int searches = 0;
        long t0 = System.nanoTime();
        Map<String, JsonObject> found = new LinkedHashMap<>();
        JsonArray places = new JsonArray();
        for (BlockPos q : BlockPos.betweenClosed(p1, p2)) {
            BlockPos a = q.immutable();                                // the node above a low block, or the floor itself
            if (!stand(w, a) || !open(w, a.above(2))) {
                continue;
            }
            for (Direction d : Direction.Plane.HORIZONTAL) {
                BlockPos b = a.relative(d).above();
                if (!stand(w, b) || feet(w, b) - feet(w, a) <= JUMP) {
                    continue;
                }
                places.add(step(w, a, b));
                List<BlockPos> starts = new ArrayList<>();
                List<BlockPos> goals = new ArrayList<>();
                for (BlockPos n : BlockPos.betweenClosed(a.offset(-2, -1, -2), a.offset(2, 0, 2))) {
                    // a citizen on a carpet starts one node higher (PathfindingUtils.prepareStart)
                    if (stand(w, n) && !(w.getBlockState(n).getBlock() instanceof CarpetBlock)) {
                        starts.add(n.immutable());
                    }
                }
                for (BlockPos n : BlockPos.betweenClosed(b.offset(-2, 0, -2), b.offset(2, 1, 2))) {
                    if (stand(w, n) && !starts.contains(n)) {
                        goals.add(n.immutable());
                    }
                }
                for (BlockPos n : BlockPos.betweenClosed(b.offset(-3, -2, -3), b.offset(3, -1, 3))) {      // what lies behind it
                    BlockPos m = n.relative(d);
                    if (stand(w, m) && (m.getX() - a.getX()) * d.getStepX() + (m.getZ() - a.getZ()) * d.getStepZ() >= 2) {
                        goals.add(m.immutable());
                    }
                }
                for (BlockPos s : starts) {
                    for (BlockPos g : goals) {
                        PathJobMoveToLocation plan = new PathJobMoveToLocation(w, s, g, 100, e);
                        plan.setPathingOptions(((MinecoloniesAdvancedPathNavigate) e.getNavigation()).getPathingOptions());
                        net.minecraft.world.level.pathfinder.Path way = plan.call();
                        searches++;
                        for (int i = 0; way != null && i + 1 < way.getNodeCount(); i++) {
                            Node n1 = way.getNode(i);
                            Node n2 = way.getNode(i + 1);
                            BlockPos u = n1.asBlockPos();
                            BlockPos v = n2.asBlockPos();
                            if (v.getY() <= u.getY() || ladder(w, u) || ladder(w, v) || feet(w, v) - feet(w, u) <= JUMP) {
                                continue;
                            }
                            JsonObject f = found.computeIfAbsent(Util.posStr(u) + ">" + Util.posStr(v), k -> {
                                JsonObject j = step(w, u, v);
                                j.addProperty("ways", 0);
                                j.addProperty("for_ever", 0);
                                return j;
                            });
                            boolean stays = Math.sqrt(u.distSqr(g)) < 3.0;
                            f.addProperty("ways", f.get("ways").getAsInt() + 1);
                            f.addProperty("for_ever", f.get("for_ever").getAsInt() + (stays ? 1 : 0));
                            if (!f.has("start") || stays && !f.get("stays").getAsBoolean()) {
                                f.add("start", Util.pos(s));
                                f.add("goal", Util.pos(g));
                                f.addProperty("stays", stays);
                            }
                            break;
                        }
                    }
                }
            }
        }
        JsonObject root = new JsonObject();
        root.add("places", places);
        JsonArray f = new JsonArray();
        found.values().forEach(f::add);
        root.add("false_steps", f);
        root.addProperty("searches", searches);
        Util.writeJson(out, root);
        return "places=" + places.size() + " searches=" + searches + " false_steps=" + f.size() + " ms=" + (System.nanoTime() - t0) / 1000000 + " out=" + out;
    }
}
