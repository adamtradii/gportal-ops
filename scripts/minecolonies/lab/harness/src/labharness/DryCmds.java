package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.ldtteam.structurize.api.RotationMirror;
import com.ldtteam.structurize.blocks.ModBlocks;
import com.ldtteam.structurize.blocks.schematic.BlockFluidSubstitution;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.ldtteam.structurize.placement.AbstractBlueprintIterator;
import com.ldtteam.structurize.placement.BlockPlacementResult;
import com.ldtteam.structurize.placement.StructurePhasePlacementResult;
import com.ldtteam.structurize.placement.StructurePlacer;
import com.ldtteam.structurize.placement.StructurePlacer.Operation;
import com.ldtteam.structurize.placement.structure.AbstractStructureHandler;
import com.ldtteam.structurize.placement.structure.IStructureHandler;
import com.ldtteam.structurize.util.BlockUtils;
import com.ldtteam.structurize.util.BlueprintPositionInfo;
import com.minecolonies.api.blocks.AbstractBlockHut;
import com.minecolonies.api.blocks.decorative.AbstractBlockGate;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.entity.ai.workers.util.IBuilderUndestroyable;
import com.minecolonies.api.entity.citizen.AbstractEntityCitizen;
import com.minecolonies.api.items.ModTags;
import com.minecolonies.api.util.BlockPosUtil;
import com.minecolonies.core.entity.ai.workers.util.BuildingProgressStage;
import com.minecolonies.core.entity.pathfinding.navigation.EntityNavigationUtils;
import com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate;
import com.minecolonies.core.entity.pathfinding.pathjobs.AbstractPathJob;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveCloseToXNearY;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation;
import com.minecolonies.core.entity.pathfinding.pathresults.PathResult;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.Function;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.AirBlock;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.items.ItemStackHandler;

/**
 * lab dry: a builder without the waiting. It goes through a blueprint exactly as the mod's builder does (AbstractEntityAIStructure:
 * the same stages, the same iterator, the same placement handlers, old blocks taken away first) and asks the mod's own path search
 * for every place he would work from (EntityAIStructureBuilder.walkToConstructionSite): from where he stands, from outside (he comes
 * with new material and has no place yet) and from outside back to the place he had. Plain ways are taken for granted, but for a few
 * that are walked as a sample. Ways over an unfinished ladder, up a step nobody can jump, through a cell with too little room or
 * through a shut gate are walked for real by a citizen, with the world as it is at that moment. Blocks he cannot get near to are
 * listed: the mod lets him set them from wherever the search ends.
 */
final class DryCmds {
    private static final int SLOW = 1000;                       // ticks after which somebody who stands still close to his goal counts as stuck for ever
    private static final int LIMIT = option("LAB_DRY_LIMIT", 6000);                      // ticks until a walk counts as "does not arrive"; the mod teleports somebody who does
                                                                // not get to a goal more than 3 blocks away after 200 ticks per block, at least 2400
    private static final int MEMORY = 60;                       // blocks a builder sets in the 4000 ticks for which the mod avoids a place somebody
                                                                // went to: about 110 for a master (36 ticks a block, measured), 40 for a beginner
    private static final long SLICE = 12_000_000L;              // ns of a tick this search may take
    private static final long SLICE_WALKS = 3_000_000L;         // the same while somebody walks, for the ticks he needs
    private static final int BACKS = option("LAB_DRY_BACKS", 0);  // so many ways back that do not reach his place are walked for every level
    private static int walking;
    private static final java.lang.reflect.Field PAUSE;
    static {
        try {
            PAUSE = MinecoloniesAdvancedPathNavigate.class.getDeclaredField("pauseTicks");
            PAUSE.setAccessible(true);
        } catch (NoSuchFieldException x) {
            throw new IllegalStateException(x);
        }
    }
    private static final ExecutorService POOL = Executors.newFixedThreadPool(2, r -> {
        Thread t = new Thread(r, "lab dry search");
        t.setDaemon(true);
        return t;
    });

    private DryCmds() {
    }

    /** the builder's own handler (BuildingStructureHandler) without a builder: everything is in stock, removed blocks go nowhere */
    private static final class Handler extends AbstractStructureHandler {
        private final ItemStackHandler sink = new ItemStackHandler(54);
        BuildingProgressStage stage;

        Handler(ServerLevel w, BlockPos pos, Blueprint bp, RotationMirror rm) {
            super(w, pos, bp, rm);
        }

        @Override
        public IItemHandler getInventory() {
            for (int i = 0; i < sink.getSlots(); i++) {
                sink.setStackInSlot(i, ItemStack.EMPTY);
            }
            return sink;
        }

        @Override
        public void triggerSuccess(BlockPos pos, List<ItemStack> items, boolean placement) {
        }

        @Override
        public void triggerEntitySuccess(BlockPos pos, List<ItemStack> items, boolean placement) {
        }

        @Override
        public boolean isCreative() {
            return false;
        }

        @Override
        public int getStepsPerCall() {
            return 1;
        }

        @Override
        public int getMaxBlocksCheckedPerCall() {
            return 10000;
        }

        @Override
        public boolean isStackFree(ItemStack stack) {
            return true;
        }

        @Override
        public boolean allowReplace() {
            return stage != BuildingProgressStage.CLEAR;
        }

        @Override
        public ItemStack getHeldItem() {
            return ItemStack.EMPTY;
        }

        @Override
        public BlockState getSolidBlockForPos(BlockPos pos, Function<BlockPos, BlockState> virtual) {
            return BlockUtils.getSubstitutionBlockAtWorld(getWorld(), pos, virtual);
        }

        @Override
        public boolean replaceWithSolidBlock(BlockState state) {
            return !BlockUtils.isGoodFloorBlock(state);
        }

        @Override
        public boolean fancyPlacement() {
            return true;
        }

        @Override
        public boolean shouldBlocksBeConsideredEqual(BlockState a, BlockState b) {
            return false;
        }

        @Override
        public boolean hasRequiredItems(List<ItemStack> items) {
            return true;
        }

        @Override
        public void consume(List<ItemStack> items) {
        }

        @Override
        public void prePlacementLogic(BlockPos pos, BlockState state, List<ItemStack> items) {
        }
    }

    // ---- which blocks a stage leaves out: AbstractEntityAIStructure, word for word

    private static boolean deco(BlockState s) {
        return s.getBlock().defaultBlockState().is(ModTags.decorationItems) || s.getBlock() instanceof BlockFluidSubstitution;
    }

    private static boolean dontTouch(BlueprintPositionInfo info, BlockPos pos, IStructureHandler h) {
        BlockState there = h.getWorld().getBlockState(pos);
        return there.getBlock() instanceof IBuilderUndestroyable
            || there.getBlock() == Blocks.BEDROCK
            || info.getBlockInfo().getState().getBlock() instanceof AbstractBlockHut && h.getCenterPos().equals(pos) && there.getBlock() instanceof AbstractBlockHut;
    }

    private static boolean skipDecorate(BlueprintPositionInfo info, BlockPos pos, IStructureHandler h) {
        BlockState s = info.getBlockInfo().getState();
        return !deco(s) && BlockUtils.isAnySolid(s) || dontTouch(info, pos, h);
    }

    private static boolean skipBuilding(BlueprintPositionInfo info, BlockPos pos, IStructureHandler h) {
        BlockState s = info.getBlockInfo().getState();
        return !BlockUtils.canBlockFloatInAir(s) || deco(s) || dontTouch(info, pos, h);
    }

    private static boolean skipWeak(BlueprintPositionInfo info, BlockPos pos, IStructureHandler h) {
        return !BlockUtils.isWeakSolidBlock(info.getBlockInfo().getState()) || dontTouch(info, pos, h);
    }

    private static boolean skipNonSolid(BlueprintPositionInfo info, BlockPos pos, IStructureHandler h) {
        return !(info.getBlockInfo().getState().getBlock() instanceof AirBlock) || h.getWorld().isEmptyBlock(pos) || dontTouch(info, pos, h);
    }

    private static boolean skipClearing(BlueprintPositionInfo info, BlockPos pos, IStructureHandler h) {
        if (info.getBlockInfo().getState().getBlock() == ModBlocks.blockFluidSubstitution.get()) {
            return true;
        }
        BlockState s = h.getWorld().getBlockState(pos);
        return s.getBlock() instanceof IBuilderUndestroyable || s.getBlock() == Blocks.BEDROCK || s.isAir() || !s.getFluidState().isEmpty();
    }

    /** a number from the environment the server was started with, for experiments */
    private static int option(String name, int otherwise) {
        String v = System.getenv(name);
        return v == null || v.isBlank() ? otherwise : Integer.parseInt(v.trim());
    }

    /** one walk of a real citizen to the place the builder would work from, by the builder's own rules */
    private final class Trial {
        final JsonObject into;
        final BlockPos start;
        final BlockPos target;
        BlockPos workFrom;
        PathResult<?> way;
        int ticks;
        boolean there;
        int freed;
        double[] low;                                           // the box he keeps to, looked at every 300 ticks
        double[] high;
        double span = 99;
        final List<String> trail = new ArrayList<>();
        final JsonArray leaps = new JsonArray();                // where the mod teleported him, because he was stuck
        final JsonArray mind = new JsonArray();                 // every change of what he wants and what his navigator does
        String thought = "";
        Vec3 before;
        BuildCmds.Held release;

        Trial(JsonObject into, BlockPos start, BlockPos target, BlockPos spot) {
            this.into = into;
            this.start = start;
            this.target = target;
            this.workFrom = spot;
        }

        void begin() {
            walking++;
            release = BuildCmds.hold(e);
            e.getNavigation().stop();
            e.stopRiding();
            e.teleportTo(start.getX() + 0.5, start.getY(), start.getZ() + 0.5);
            e.setDeltaMovement(Vec3.ZERO);
        }

        /** notes a change of the place he wants, of the search he waits for or follows, of the navigator's pause and of the stuck level */
        void think() {
            net.minecraft.world.level.pathfinder.Path now = nav.getPath();
            PathResult<?> r = nav.getPathResult();
            int pause = 0;
            try {
                pause = PAUSE.getInt(nav);
            } catch (IllegalAccessException x) {
                throw new IllegalStateException(x);
            }
            String next = String.format(Locale.ROOT, "wants %s%s, search %s %s%s, path %s%s, stuck level %d", workFrom == null ? "a place" : Util.posStr(workFrom),
                workFrom == null && way != null ? " (searching)" : "", r == null ? "none" : r.getJob().getClass().getSimpleName().replace("PathJob", ""), r == null ? "" : r.getStatus(),
                r != null && r.failedToReachDestination() ? " (does not reach)" : "", now == null ? "none" : now.isDone() ? "at its end " : "to ", now == null ? "" : Util.posStr(now.getTarget()),
                nav.getStuckHandler() instanceof com.minecolonies.core.entity.pathfinding.navigation.PathingStuckHandler<?> k ? k.getStuckLevel() : 0) + (pause > 0 ? ", paused" : "");
            if (!next.equals(thought) && mind.size() < 300) {
                mind.add(String.format(Locale.ROOT, "%d at %.2f %.2f %.2f %s%s", ticks, e.getX(), e.getY(), e.getZ(), next, pause > 0 ? " for " + pause : ""));
            }
            thought = next;
        }

        /** @return true when it is over */
        boolean tick() {
            ticks++;
            if (ticks <= 3) {                                                 // let him land first
                return false;
            }
            if (trail.size() < 400) {
                net.minecraft.world.level.pathfinder.Path now = nav.getPath();
                trail.add(String.format(Locale.ROOT, "%d %.4f %.4f %.4f next=%s", ticks, e.getX(), e.getY(), e.getZ(), now == null || now.isDone() ? "-" : Util.posStr(now.getNextNodePos())));
            }
            if (before != null && before.distanceTo(e.position()) > 1.5) {
                leaps.add(String.format(Locale.ROOT, "%d %.1f %.1f %.1f -> %.1f %.1f %.1f", ticks, before.x, before.y, before.z, e.getX(), e.getY(), e.getZ()));
            }
            before = e.position();
            think();
            double[] at = {e.getX(), e.getY(), e.getZ()};
            low = low == null ? at.clone() : new double[] {Math.min(low[0], at[0]), Math.min(low[1], at[1]), Math.min(low[2], at[2])};
            high = high == null ? at.clone() : new double[] {Math.max(high[0], at[0]), Math.max(high[1], at[1]), Math.max(high[2], at[2])};
            boolean hopeless = false;
            if (ticks % 300 == 0) {
                span = Math.max(high[0] - low[0], Math.max(high[1] - low[1], high[2] - low[2]));
                low = high = null;
                hopeless = ticks >= SLOW && span < 2 && workFrom != null && e.position().distanceTo(Vec3.atLowerCornerOf(workFrom)) < 3;
            }
            if (ticks % 5 == 0) {                                             // the builder thinks every 5 ticks in BUILDING_STEP
                if (workFrom != null) {
                    if (EntityNavigationUtils.walkToPos(e, workFrom, 4, true)) {
                        there = true;
                    } else if (nav.isStuck()) {
                        workFrom = null;
                        freed++;
                    }
                } else if (way == null || way.isCancelled()) {
                    PathJobMoveCloseToXNearY job = new PathJobMoveCloseToXNearY(w, target, loc, 4, e);
                    way = nav.setPathJob(job, target, 1.0, false);
                    job.getPathingOptions().canDrop = false;
                    job.extraNodes = 0;
                } else if (way.isDone()) {
                    if (way.getPath() != null) {
                        workFrom = way.getPath().getTarget();
                    }
                    way = null;
                }
            }
            if (!there && !hopeless && ticks < LIMIT) {
                return false;
            }
            JsonObject o = new JsonObject();
            o.add("start", Util.pos(start));
            o.addProperty("arrived", there);
            o.addProperty("ticks", ticks);
            o.addProperty("end", String.format(Locale.ROOT, "%.2f %.2f %.2f", e.getX(), e.getY(), e.getZ()));
            o.add("works_from", workFrom == null ? JsonNull.INSTANCE : Util.pos(workFrom));
            o.addProperty("freed", freed);
            o.add("leaps", leaps);
            if (release.late > 0) {
                o.addProperty("own_will_came_late", release.late);
            }
            if (!there || ticks > SLOW) {
                o.addProperty("moves", Math.round(span * 100) / 100.0);
                net.minecraft.world.level.pathfinder.Path now = nav.getPath();
                o.add("next", now == null || now.isDone() ? JsonNull.INSTANCE : Util.pos(now.getNextNodePos()));
                JsonArray t = new JsonArray();
                trail.forEach(t::add);
                o.add("trail", t);
                o.add("mind", mind);
            }
            into.getAsJsonArray("trials").add(o);
            into.addProperty(there ? "arrive" : "hang", into.get(there ? "arrive" : "hang").getAsInt() + 1);
            nav.stop();
            RecentPlaces.forget(low0, high0, recent.keySet());                  // what this walk alone has asked for
            e.teleportTo(rest.getX() + 0.5, rest.getY(), rest.getZ() + 0.5);    // out of the way of the next blocks
            e.setDeltaMovement(Vec3.ZERO);
            release.run();
            walking--;
            return true;
        }
    }

    private ServerLevel w;
    private AbstractEntityCitizen e;
    private MinecoloniesAdvancedPathNavigate nav;
    private BlockPos loc;
    private BlockPos rest;
    private final List<BlockPos> outside = new ArrayList<>();
    private Handler h;
    private StructurePlacer placer;
    private final List<BuildingProgressStage> stages = new ArrayList<>();
    private int stage;
    private BlockPos progress = AbstractBlueprintIterator.NULL_POS;
    private BlockPos gotoPos;
    private BlockPos toMine;
    private boolean limit;
    private BlockPos stand;
    private BlockPos workFrom;
    private boolean walked;
    private int tries;
    private boolean comes;                                      // he comes from outside for every new place, else he goes on from where he stands
    private int every;                                          // the way from outside and the way back only for every so many blocks
    private final java.util.LinkedHashMap<BlockPos, Integer> recent = new java.util.LinkedHashMap<>();      // his own last places and when he chose them
    private BlockPos low0;
    private BlockPos high0;
    private int asked;
    private int sides;
    private int sample;                                         // every so many ways from outside one is walked although it looks plain
    private int plain;
    private final JsonArray far = new JsonArray();
    private final JsonArray cutOff = new JsonArray();           // places he works from that nobody reaches from outside any more, with the first and the last block
    private int backs;
    private int lost;
    private int unreachable;
    private int nowhere;
    private int placed;
    private int removed;
    private int searches;
    private int walks;
    private final Map<String, JsonObject> cases = new LinkedHashMap<>();
    private final JsonArray rungs = new JsonArray();
    private final Deque<Trial> todo = new ArrayDeque<>();
    private Trial trial;

    private boolean ladder(BlockPos p) {
        return w.getBlockState(p).getBlock() instanceof LadderBlock;
    }

    /** how high the block reaches under somebody in the middle of its cell; the leaf of a door or an open hatch stands beside him */
    private double top(BlockPos p) {
        double y = 0;
        for (AABB a : w.getBlockState(p).getCollisionShape(w, p).toAabbs()) {
            if (a.minX < 0.8 && a.maxX > 0.2 && a.minZ < 0.8 && a.maxZ > 0.2) {
                y = Math.max(y, a.maxY);
            }
        }
        return y;
    }

    /** where the feet are when somebody stands at node p; on top of a ladder he only hovers */
    private double feet(BlockPos p) {
        double here = ladder(p) ? 0 : top(p);
        return here > 0 ? p.getY() + here : ladder(p.below()) ? p.getY() : p.getY() - 1 + top(p.below());
    }

    private boolean shutGate(BlockPos p) {
        for (BlockPos q : new BlockPos[] {p, p.above()}) {
            BlockState s = w.getBlockState(q);
            if (s.getBlock() instanceof AbstractBlockGate && !s.getValue(DoorBlock.OPEN)) {
                return true;
            }
        }
        return false;
    }

    /** the search for a place to set the block at target from, for somebody who stands at from; call() finds the way */
    private AbstractPathJob search(BlockPos from, BlockPos target) {
        e.setPos(from.getX() + 0.5, feet(from), from.getZ() + 0.5);
        e.setOnGround(true);
        PathJobMoveCloseToXNearY job = new PathJobMoveCloseToXNearY(w, target, loc, 4, e);
        job.setPathingOptions(nav.getPathingOptions());
        job.getPathingOptions().canDrop = false;
        job.extraNodes = 0;
        searches++;
        e.setPos(rest.getX() + 0.5, rest.getY(), rest.getZ() + 0.5);
        return job;
    }

    /** the way back to the place he had (EntityNavigationUtils.walkToPos) */
    private AbstractPathJob back(BlockPos from, BlockPos to) {
        e.setPos(from.getX() + 0.5, feet(from), from.getZ() + 0.5);
        e.setOnGround(true);
        PathJobMoveToLocation job = new PathJobMoveToLocation(w, from, to, (int) e.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.FOLLOW_RANGE).getValue(), e);
        job.setPathingOptions(nav.getPathingOptions());
        searches++;
        e.setPos(rest.getX() + 0.5, rest.getY(), rest.getZ() + 0.5);
        return job;
    }

    /** all the searches for one block side by side, in the threads the mod's own searches would run in; the world stands still meanwhile */
    private static List<net.minecraft.world.level.pathfinder.Path> run(List<AbstractPathJob> jobs) {
        List<Future<net.minecraft.world.level.pathfinder.Path>> others = new ArrayList<>();
        for (AbstractPathJob j : jobs.subList(1, jobs.size())) {
            others.add(POOL.submit(j::call));
        }
        List<net.minecraft.world.level.pathfinder.Path> out = new ArrayList<>();
        out.add(jobs.get(0).call());
        for (Future<net.minecraft.world.level.pathfinder.Path> f : others) {
            try {
                out.add(f.get());
            } catch (InterruptedException | java.util.concurrent.ExecutionException x) {
                throw new Util.LabFail("a search failed: " + x);
            }
        }
        return out;
    }

    /** the first block that is in the way of somebody who stands at node p; doors, gates and ladders are not */
    private BlockState blocked(BlockPos p) {
        if (!w.getFluidState(p).isEmpty() || !w.getFluidState(p.below()).isEmpty()) {
            return null;
        }
        double r = e.getBbWidth() / 2 - 0.001;
        double y = feet(p) + 0.001;
        AABB box = new AABB(p.getX() + 0.5 - r, y, p.getZ() + 0.5 - r, p.getX() + 0.5 + r, y + e.getBbHeight() - 0.002, p.getZ() + 0.5 + r);
        for (BlockPos q : BlockPos.betweenClosed(BlockPos.containing(box.minX, box.minY - 1, box.minZ), BlockPos.containing(box.maxX, box.maxY, box.maxZ))) {
            BlockState s = w.getBlockState(q);
            if (s.isAir() || s.getBlock() instanceof DoorBlock || s.getBlock() instanceof FenceGateBlock || s.getBlock() instanceof LadderBlock) {
                continue;
            }
            VoxelShape v = s.getCollisionShape(w, q);
            if (!v.isEmpty()) {
                for (AABB a : v.toAabbs()) {
                    if (a.move(q).intersects(box)) {
                        return s;
                    }
                }
            }
        }
        return null;
    }

    /** the ground (or the roof) somebody stands on in this column */
    private BlockPos ground(int x, int z) {
        BlockPos.MutableBlockPos q = new BlockPos.MutableBlockPos(x, loc.getY() + 8, z);
        while (q.getY() > w.getMinBuildHeight() + 1 && top(q.below()) <= 0) {
            q.move(Direction.DOWN);
        }
        return q.immutable();
    }

    /**
     * One place outside on every side from which the mod's search gets nearer to the hut, so that no building is played from a place without a
     * way out (a roof next door, or land that is not ready for a search yet right after the start of the server).
     */
    private void starts(BlockPos min, Blueprint bp, boolean fewer) {
        List<BlockPos> found = new ArrayList<>();
        for (int side = 0; side < 4; side++) {
            for (int off : new int[] {5, 9, 14}) {
                BlockPos from = ground(min.getX() + (side == 1 ? bp.getSizeX() - 1 + off : side == 3 ? -off : bp.getSizeX() / 2),
                    min.getZ() + (side == 0 ? -off : side == 2 ? bp.getSizeZ() - 1 + off : bp.getSizeZ() / 2));
                net.minecraft.world.level.pathfinder.Path p = search(from, loc).call();
                BlockPos end = p == null || p.getEndNode() == null ? null : p.getEndNode().asBlockPos();
                if (end != null) {
                    RecentPlaces.forget(end);
                    if (end.distManhattan(loc) <= 5 || end.distManhattan(loc) < from.distManhattan(loc) - 3) {
                        found.add(from);
                        break;
                    }
                }
            }
        }
        if (found.size() == 4 || fewer && !found.isEmpty()) {
            outside.clear();
            outside.addAll(found);
            rest = stand = found.get(0);
        }
    }

    /** everything in a way that is not plain walking */
    private void look(net.minecraft.world.level.pathfinder.Path p, BlockPos from, BlockPos target, String origin) {
        BlockPos climbedFrom = null;
        for (int i = 0; i < p.getNodeCount(); i++) {
            BlockPos u = p.getNodePos(i);
            boolean last = i + 1 == p.getNodeCount();
            if (i > 0) {
                BlockState wall = blocked(u);
                if (wall != null) {
                    note("no room beside " + BuiltInRegistries.BLOCK.getKey(wall.getBlock()).getPath(), u, last ? null : p.getNodePos(i + 1), p, from, target, origin, 0);
                }
            }
            if (shutGate(u)) {
                note(last ? "ends in a shut gate" : "through a shut gate", u, last ? null : p.getNodePos(i + 1), p, from, target, origin, 0);
            }
            if (last) {
                if (ladder(u) || ladder(u.below())) {
                    note("ends on the ladder", u, null, p, from, target, origin, 0);
                }
                break;
            }
            BlockPos v = p.getNodePos(i + 1);
            boolean column = u.getX() == v.getX() && u.getZ() == v.getZ();
            if (column && v.getY() > u.getY()) {
                climbedFrom = climbedFrom == null ? u : climbedFrom;
                continue;
            }
            if (!column) {
                boolean hovers = !ladder(u) && ladder(u.below());
                double rise = feet(v) - feet(u);
                if (hovers && v.getY() > u.getY()) {
                    note("two above the last rung", u, v, p, from, target, origin, climbedFrom == null ? 0 : u.getY() - climbedFrom.getY());
                } else if (hovers && climbedFrom != null) {
                    note("one above the last rung", u, v, p, from, target, origin, u.getY() - climbedFrom.getY());
                } else if (!hovers && !ladder(u) && v.getY() > u.getY() && rise > 1.25) {
                    note("a step of " + Math.round(rise * 100) / 100.0, u, v, p, from, target, origin, 0);
                }
            }
            climbedFrom = null;
        }
    }

    private void note(String kind, BlockPos u, BlockPos v, net.minecraft.world.level.pathfinder.Path p, BlockPos from, BlockPos target, String origin, int climb) {
        String key = kind + " " + Util.posStr(u) + " " + (v == null ? "" : Util.posStr(v)) + " " + stages.get(stage);
        JsonObject o = cases.get(key);
        if (o == null) {
            o = new JsonObject();
            o.addProperty("kind", kind);
            o.add("at", Util.pos(u));
            o.add("to", v == null ? JsonNull.INSTANCE : Util.pos(v));
            o.addProperty("stage", stages.get(stage).name());
            o.addProperty("climb", climb);
            o.addProperty("first", placed);
            o.addProperty("here", 0);
            o.addProperty("outside", 0);
            o.addProperty("back", 0);
            o.addProperty("arrive", 0);
            o.addProperty("hang", 0);
            o.add("target", Util.pos(target));
            o.addProperty("target_block", Util.stateStr(w.getBlockState(target)));
            JsonArray way = new JsonArray();
            for (int i = 0; i < p.getNodeCount(); i++) {
                way.add(Util.pos(p.getNodePos(i)));
            }
            o.add("way", way);
            o.add("trials", new JsonArray());
            o.add("starts", new JsonArray());
            cases.put(key, o);
        }
        o.addProperty(origin, o.get(origin).getAsInt() + 1);
        o.addProperty("last", placed);
        JsonArray starts = o.getAsJsonArray("starts");
        if (starts.size() < tries && !starts.contains(Util.pos(from))) {
            starts.add(Util.pos(from));
            todo.add(new Trial(o, from, target, origin.equals("back") ? workFrom : null));
        }
    }

    /**
     * He keeps his place while he fetches material. Often he has come up with the walls that grew under him, and there is no way back up: then he
     * stands below it until the mod teleports him to it (2400 ticks on one errand, about 2900 in all) or lets him choose a new place.
     */
    private void wayBack(net.minecraft.world.level.pathfinder.Path p, BlockPos side, BlockPos target) {
        backs++;
        BlockPos end = p == null || p.getEndNode() == null ? null : p.getEndNode().asBlockPos();
        if (end != null && BlockPosUtil.dist(end, workFrom) <= 4) {
            return;
        }
        lost++;
        if (end != null && lost <= BACKS) {
            note("no way back to his place", end, workFrom, p, side, target, "back", 0);
        }
        JsonObject before = cutOff.isEmpty() ? null : cutOff.get(cutOff.size() - 1).getAsJsonObject();
        if (before != null && before.get("place").equals(Util.pos(workFrom)) && before.get("stage").getAsString().equals(stages.get(stage).name())) {
            before.addProperty("last", placed);
            before.addProperty("times", before.get("times").getAsInt() + 1);
            return;
        }
        JsonObject o = new JsonObject();
        o.add("place", Util.pos(workFrom));
        o.add("ends", end == null ? JsonNull.INSTANCE : Util.pos(end));
        o.addProperty("stage", stages.get(stage).name());
        o.addProperty("first", placed);
        o.addProperty("last", placed);
        o.addProperty("times", 1);
        cutOff.add(o);
    }

    /** the search ended here for this block; is it anywhere near? */
    private void near(BlockPos target, net.minecraft.world.level.pathfinder.Path p) {
        if (p == null || p.getEndNode() == null) {
            nowhere++;
            return;
        }
        BlockPos end = p.getEndNode().asBlockPos();
        if (end.distManhattan(target) <= 4) {
            return;
        }
        unreachable++;
        JsonObject o = new JsonObject();
        o.add("block", Util.pos(target));
        o.addProperty("state", Util.stateStr(w.getBlockState(target)));
        o.addProperty("stage", stages.get(stage).name());
        o.add("from", Util.pos(end));
        o.addProperty("flat", Math.max(Math.abs(end.getX() - target.getX()), Math.abs(end.getZ() - target.getZ())));
        o.addProperty("high", target.getY() - end.getY());
        far.add(o);
    }

    /** EntityAIStructureBuilder.walkToConstructionSite, with plain walks taken for granted; once more for a builder who comes with new material */
    private void site(BlockPos target) {
        if (workFrom != null && workFrom.getX() == target.getX() && workFrom.getZ() == target.getZ() && workFrom.getY() >= target.getY()) {
            workFrom = null;
        }
        boolean has = workFrom != null;
        boolean extra = every <= 1 || asked++ % every == 0;                    // the searches that decide nothing about his next place
        if (has && !extra) {
            if (BlockPosUtil.getDistance2D(stand, target) > 5L) {
                workFrom = null;
            }
            return;
        }
        BlockPos side = outside.get(sides++ % outside.size());
        BlockPos from = comes ? side : stand;
        List<AbstractPathJob> jobs = new ArrayList<>();
        jobs.add(has ? back(side, workFrom) : search(from, target));
        if (!comes && extra) {
            jobs.add(search(side, target));
        }
        List<net.minecraft.world.level.pathfinder.Path> ways = run(jobs);
        net.minecraft.world.level.pathfinder.Path p = ways.get(0);
        remember(ways, has);
        if (has) {
            wayBack(p, side, target);
            if (p != null) {
                look(p, side, target, "back");
            }
            if (BlockPosUtil.getDistance2D(stand, target) > 5L) {
                workFrom = null;                                               // one more block from here, then a new place
            }
        } else {
            near(target, p);
            if (p != null) {
                look(p, from, target, comes ? "outside" : "here");
                sample(from, target, p, comes ? "outside" : "here");
                workFrom = p.getTarget();
                stand = p.getEndNode() == null ? stand : p.getEndNode().asBlockPos();
            }
        }
        if (!comes && extra && ways.get(1) != null) {
            look(ways.get(1), side, target, "outside");
        }
    }

    /**
     * The mod avoids a place for 200 seconds after a search has ended there (RecentPlaces). Here a building is done in a second, and most
     * searches are questions the real builder does not ask: only the places he really takes count, and only for as many blocks as he
     * sets in that time.
     */
    private void remember(List<net.minecraft.world.level.pathfinder.Path> ways, boolean has) {
        int now = placed + removed;
        for (int i = 0; i < ways.size(); i++) {
            net.minecraft.world.level.pathfinder.Path p = ways.get(i);
            BlockPos end = p == null || p.getEndNode() == null ? null : p.getEndNode().asBlockPos();
            if (end == null) {
                continue;
            }
            if (i == 0 && !has) {
                recent.remove(end);
                recent.put(end, now);
            } else if (!recent.containsKey(end)) {
                RecentPlaces.forget(end);
            }
        }
        java.util.Iterator<Map.Entry<BlockPos, Integer>> it = recent.entrySet().iterator();
        while (it.hasNext()) {
            Map.Entry<BlockPos, Integer> x = it.next();
            if (x.getValue() + MEMORY > now) {
                break;
            }
            RecentPlaces.forget(x.getKey());
            it.remove();
        }
    }

    /** now and then a way that looks plain is walked too */
    private void sample(BlockPos from, BlockPos target, net.minecraft.world.level.pathfinder.Path p, String origin) {
        if (sample > 0 && plain++ % sample == sample / 2) {
            note("sample " + plain, p.getNodePos(0), null, p, from, target, origin, 0);
        }
    }

    /** AbstractEntityAIStructure.structureStep; false when everything is done */
    private boolean place() {
        if (toMine != null) {
            w.removeBlock(toMine, false);
            removed++;
        }
        BuildingProgressStage s = stages.get(stage);
        h.stage = s;
        StructurePhasePlacementResult r = switch (s) {
            case CLEAR -> placer.executeStructureStep(w, null, progress, Operation.BLOCK_REMOVAL, () -> placer.getIterator().decrement(DryCmds::skipClearing), false);
            case BUILD_SOLID -> placer.executeStructureStep(w, null, progress, Operation.BLOCK_PLACEMENT, () -> placer.getIterator().increment(DryCmds::skipBuilding), false);
            case WEAK_SOLID -> placer.executeStructureStep(w, null, progress, Operation.BLOCK_PLACEMENT, () -> placer.getIterator().increment(DryCmds::skipWeak), false);
            case CLEAR_WATER -> placer.clearWaterStep(w, progress);
            case CLEAR_NON_SOLIDS -> placer.executeStructureStep(w, null, progress, Operation.BLOCK_PLACEMENT, () -> placer.getIterator().decrement(DryCmds::skipNonSolid), false);
            case DECORATE -> placer.executeStructureStep(w, null, progress, Operation.BLOCK_PLACEMENT, () -> placer.getIterator().increment(DryCmds::skipDecorate), false);
            default -> throw new IllegalStateException("stage " + s);
        };
        limit = false;
        BlockPlacementResult.Result what = r.getBlockResult().getResult();
        if (what == BlockPlacementResult.Result.FAIL) {
            Util.LOG.warn("lab dry: failed placement at " + r.getBlockResult().getWorldPos());
        }
        if (what == BlockPlacementResult.Result.FINISHED) {
            stage++;
            if (stage >= stages.size()) {
                return false;
            }
            progress = AbstractBlueprintIterator.NULL_POS;
        } else if (what == BlockPlacementResult.Result.LIMIT_REACHED) {
            limit = true;
            progress = r.getIteratorPos();
        } else {
            gotoPos = s != BuildingProgressStage.CLEAR_WATER && !r.getIteratorPos().equals(AbstractBlueprintIterator.NULL_POS) ? r.getIteratorPos() : null;
            progress = r.getIteratorPos();
            if (what == BlockPlacementResult.Result.SUCCESS && s != BuildingProgressStage.CLEAR_WATER && s != BuildingProgressStage.CLEAR) {
                placed++;
                BlockPos at = r.getBlockResult().getWorldPos();
                if (ladder(at) || w.getBlockState(at).getBlock() instanceof AbstractBlockGate) {
                    JsonObject o = new JsonObject();
                    o.add("cell", Util.pos(at));
                    o.add("works_from", Util.pos(stand));
                    o.addProperty("stage", s.name());
                    rungs.add(o);
                }
            }
        }
        toMine = what == BlockPlacementResult.Result.BREAK_BLOCK ? r.getBlockResult().getWorldPos() : null;
        return true;
    }

    /**
     * lab dry id "pack" "path" x y z rotmir clear tries comes sample every outfile: clear 1 = a new building (the builder clears the place first),
     * 0 or 2 = he does not (an upgrade of what stands there, a new hut that belongs to another one); tries = walks per kind of suspicious way; comes 1 = he comes from outside for every new
     * place to work from, 0 = he goes on from where he stands; sample = walk every so many plain ways too, 0 = none
     */
    static String dry(CommandContext<CommandSourceStack> c) throws Exception {
        IColony colony = BuildCmds.colony(c);
        DryCmds d = new DryCmds();
        d.w = (ServerLevel) colony.getWorld();
        String pack = LabCommands.s(c, "pack");
        String path = PackCmds.blueprintPath(LabCommands.s(c, "path"));
        d.loc = LabCommands.p(c, "x", "y", "z");
        RotationMirror rm = PlaceCmds.rotMir(LabCommands.s(c, "rotmir"));
        boolean fresh = LabCommands.i(c, "clear") == 1;
        d.tries = LabCommands.i(c, "tries");
        d.comes = LabCommands.i(c, "comes") != 0;
        d.sample = LabCommands.i(c, "sample");
        d.every = LabCommands.i(c, "every");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            if (cd.getJob() == null && !cd.isChild() && cd.getEntity().isPresent()) {
                d.e = cd.getEntity().get();
                break;
            }
        }
        if (d.e == null) {
            throw new Util.LabFail("no grown citizen without a job");
        }
        d.nav = (MinecoloniesAdvancedPathNavigate) d.e.getNavigation();
        Blueprint bp = PlaceCmds.load(d.w, pack, path);
        bp.setRotationMirror(rm, d.w);
        BlockState anchor = bp.getBlockState(bp.getPrimaryBlockOffset());
        if (anchor.getBlock() instanceof AbstractBlockHut && !(d.w.getBlockState(d.loc).getBlock() instanceof AbstractBlockHut)) {
            d.w.setBlockAndUpdate(d.loc, anchor);                              // the player sets the hut block, the builder never does
        }
        d.h = new Handler(d.w, d.loc, bp, rm);
        d.placer = new StructurePlacer(d.h);
        if (fresh) {
            d.stages.add(BuildingProgressStage.CLEAR);
        }
        d.stages.addAll(List.of(BuildingProgressStage.BUILD_SOLID, BuildingProgressStage.WEAK_SOLID, BuildingProgressStage.CLEAR_WATER,
            BuildingProgressStage.CLEAR_NON_SOLIDS, BuildingProgressStage.DECORATE));
        BlockPos min = d.loc.subtract(bp.getPrimaryBlockOffset());
        d.low0 = min.offset(-12, 0, -12);
        d.high0 = min.offset(bp.getSizeX() + 12, 0, bp.getSizeZ() + 12);
        RecentPlaces.forget(d.low0, d.high0, java.util.Set.of());              // a new order: he was busy elsewhere
        d.rest = d.ground(min.getX() + bp.getSizeX() / 2, min.getZ() - 5);
        long[] ms = {0};
        Pending.poll("dry", c.getSource().getServer(), 2_000_000, waited -> {
            if (!d.e.isAlive()) {
                throw new Util.LabFail("the citizen died at " + Util.posStr(d.e.blockPosition()));
            }
            long t0 = System.nanoTime();
            try {
                if (d.stand == null) {
                    d.starts(min, bp, waited >= 400);
                    if (d.outside.isEmpty() && waited > 2000) {
                        throw new Util.LabFail("nobody outside finds a way to " + Util.posStr(d.loc));
                    }
                    return null;
                }
                while (System.nanoTime() - t0 < (walking > 0 ? SLICE_WALKS : SLICE)) {
                    if (d.trial != null) {
                        if (!d.trial.tick()) {
                            return null;
                        }
                        d.walks++;
                        d.trial = null;
                        return null;
                    }
                    if (!d.todo.isEmpty()) {
                        d.trial = d.todo.poll();
                        d.trial.begin();
                        return null;
                    }
                    if (!d.walked) {
                        d.walked = true;
                        if (!d.limit) {
                            d.site(d.toMine != null ? d.toMine : d.gotoPos != null ? d.h.getProgressPosInWorld(d.gotoPos) : d.loc);
                        }
                        continue;
                    }
                    d.walked = false;
                    if (!d.place()) {
                        JsonObject root = new JsonObject();
                        JsonArray cases = new JsonArray();
                        d.cases.values().forEach(cases::add);
                        root.add("cases", cases);
                        root.add("rungs", d.rungs);
                        JsonArray sidesOut = new JsonArray();
                        d.outside.forEach(q -> sidesOut.add(Util.pos(q)));
                        root.add("outside", sidesOut);
                        root.add("far", d.far);
                        root.add("cut_off", d.cutOff);
                        root.addProperty("ways_back", d.backs);
                        root.addProperty("no_way_back", d.lost);
                        root.addProperty("unreachable", d.unreachable);
                        root.addProperty("nowhere", d.nowhere);
                        root.addProperty("placed", d.placed);
                        root.addProperty("removed", d.removed);
                        root.addProperty("searches", d.searches);
                        root.addProperty("walks", d.walks);
                        Util.writeJson(out, root);
                        int hang = 0;
                        for (JsonObject o : d.cases.values()) {
                            hang += o.get("hang").getAsInt() > 0 ? 1 : 0;
                        }
                        return "placed=" + d.placed + " removed=" + d.removed + " searches=" + d.searches + " walks=" + d.walks + " cases=" + d.cases.size()
                            + " cases_with_a_hang=" + hang + " ticks=" + waited + " ms=" + (ms[0] + System.nanoTime() - t0) / 1_000_000 + " out=" + out;
                    }
                }
                return null;
            } finally {
                ms[0] += System.nanoTime() - t0;
            }
        });
        return null;
    }
}
