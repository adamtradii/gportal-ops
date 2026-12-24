package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.mojang.brigadier.context.CommandContext;
import java.lang.reflect.InvocationHandler;
import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.nio.file.Path;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.BedBlock;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.ChestBlock;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.DoublePlantBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.BedPart;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.ChestType;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.ticks.BlackholeTickAccess;

/**
 * lab shapecheck: lets the game's own block code judge the states that are in the world, without changing it.
 * (a) Block.updateFromNeighbourShapes: what the state would become on a neighbour update.
 * (b) BlockState.canSurvive.
 * (c) partner checks only where (a) is silent by design: a bed half whose other half faces elsewhere, and a
 *     double-chest half whose neighbour is a chest of the same block that does not pair with it.
 */
final class ShapeCheck {
    /** Calls that would change the world or queue work; the read-only view swallows them. */
    private static final Set<String> SWALLOWED = Set.of(
        "setBlock", "setBlockAndUpdate", "removeBlock", "destroyBlock", "addFreshEntity", "addFreshEntityWithPassengers",
        "scheduleTick", "playSound", "playLocalSound", "addParticle", "addAlwaysVisibleParticle", "levelEvent", "globalLevelEvent",
        "gameEvent", "blockUpdated", "neighborShapeChanged", "updateNeighborsAt", "updateNeighborsAtExceptFromFacing",
        "neighborChanged", "sendBlockUpdated", "setBlocksDirty", "updateNeighbourForOutputSignal", "blockEvent",
        "explode", "removeBlockEntity", "setBlockEntity", "markAndNotifyBlock");

    private ShapeCheck() {
    }

    /** A LevelAccessor that reads from the real level and ignores every write, tick request, sound and event. */
    static LevelAccessor readOnly(ServerLevel level) {
        InvocationHandler h = (proxy, method, args) -> {
            String name = method.getName();
            if (name.equals("getBlockTicks") || name.equals("getFluidTicks")) {
                return BlackholeTickAccess.emptyLevelList();
            }
            if (SWALLOWED.contains(name)) {
                Class<?> r = method.getReturnType();
                if (r == boolean.class) {
                    return false;
                }
                if (r == int.class) {
                    return 0;
                }
                return null;
            }
            if (method.getDeclaringClass() == Object.class) {
                return switch (name) {
                    case "hashCode" -> System.identityHashCode(proxy);
                    case "equals" -> proxy == args[0];
                    default -> "ReadOnlyLevel(" + level + ")";
                };
            }
            try {
                return method.invoke(level, args);
            } catch (InvocationTargetException e) {
                throw e.getCause();
            }
        };
        return (LevelAccessor) Proxy.newProxyInstance(LevelAccessor.class.getClassLoader(), new Class<?>[] {LevelAccessor.class}, h);
    }

    static String shapecheck(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel level = c.getSource().getLevel();
        BlockPos[] box = WorldCmds.box(c, level);
        BlockPos min = box[0];
        BlockPos max = box[1];
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        // Neighbours one block outside the box are read too.
        Util.loadChunks(level, min.offset(-1, 0, -1), max.offset(1, 0, 1));
        LevelAccessor view = readOnly(level);

        JsonArray mismatch = new JsonArray();
        JsonArray cannotSurvive = new JsonArray();
        JsonArray errors = new JsonArray();
        Map<String, Integer> mismatchBlocks = new TreeMap<>();
        Map<String, Integer> surviveBlocks = new TreeMap<>();
        int checked = 0;
        int partnerFindings = 0;
        for (int y = min.getY(); y <= max.getY(); y++) {
            for (int z = min.getZ(); z <= max.getZ(); z++) {
                for (int x = min.getX(); x <= max.getX(); x++) {
                    BlockPos pos = new BlockPos(x, y, z);
                    BlockState state = level.getBlockState(pos);
                    if (state.isAir()) {
                        continue;
                    }
                    checked++;
                    if (state.getBlock() instanceof com.minecolonies.api.blocks.decorative.AbstractBlockGate) {
                        // MineColonies gates extend the door block but are walls of single cells: every cell is half=lower, and
                        // canSurvive forbids a gate next to another one only for a player who places it by hand (updateShape never asks).
                        continue;
                    }
                    boolean reported = false;
                    try {
                        BlockState expected = Block.updateFromNeighbourShapes(state, view, pos);
                        if (expected != state) {
                            JsonObject o = new JsonObject();
                            o.add("pos", Util.pos(pos));
                            o.addProperty("is", Util.stateStr(state));
                            o.addProperty("expected", Util.stateStr(expected));
                            o.addProperty("source", "updateFromNeighbourShapes");
                            mismatch.add(o);
                            mismatchBlocks.merge(blockId(state), 1, Integer::sum);
                            reported = true;
                        }
                    } catch (Throwable t) {
                        errors.add(error(pos, state, "updateFromNeighbourShapes", t));
                    }
                    try {
                        if (!state.canSurvive(level, pos)) {
                            JsonObject o = new JsonObject();
                            o.add("pos", Util.pos(pos));
                            o.addProperty("state", Util.stateStr(state));
                            cannotSurvive.add(o);
                            surviveBlocks.merge(blockId(state), 1, Integer::sum);
                        }
                    } catch (Throwable t) {
                        errors.add(error(pos, state, "canSurvive", t));
                    }
                    if (!reported) {
                        try {
                            String problem = partnerProblem(level, pos, state);
                            if (problem != null) {
                                JsonObject o = new JsonObject();
                                o.add("pos", Util.pos(pos));
                                o.addProperty("is", Util.stateStr(state));
                                o.addProperty("expected", problem);
                                o.addProperty("source", "partner_check");
                                mismatch.add(o);
                                mismatchBlocks.merge(blockId(state), 1, Integer::sum);
                                partnerFindings++;
                            }
                        } catch (Throwable t) {
                            errors.add(error(pos, state, "partner_check", t));
                        }
                    }
                }
            }
        }
        JsonObject root = new JsonObject();
        root.add("min", Util.pos(min));
        root.add("max", Util.pos(max));
        root.addProperty("checked", checked);
        root.add("shape_mismatch", mismatch);
        root.add("cannot_survive", cannotSurvive);
        root.add("errors", errors);
        root.add("shape_mismatch_by_block", counts(mismatchBlocks));
        root.add("cannot_survive_by_block", counts(surviveBlocks));
        long bytes = Util.writeJson(out, root);
        return "checked=" + checked + " shape_mismatch=" + mismatch.size() + " cannot_survive=" + cannotSurvive.size()
            + " partner_findings=" + partnerFindings + " errors=" + errors.size() + " mismatch_blocks=" + mismatchBlocks
            + " survive_blocks=" + surviveBlocks + " bytes=" + bytes + " out=" + out;
    }

    private static String blockId(BlockState state) {
        return String.valueOf(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(state.getBlock()));
    }

    private static JsonObject counts(Map<String, Integer> m) {
        JsonObject o = new JsonObject();
        m.forEach(o::addProperty);
        return o;
    }

    private static JsonObject error(BlockPos pos, BlockState state, String step, Throwable t) {
        JsonObject o = new JsonObject();
        o.add("pos", Util.pos(pos));
        o.addProperty("state", Util.stateStr(state));
        o.addProperty("step", step);
        o.addProperty("error", t.toString());
        return o;
    }

    /**
     * Multi-block halves that updateShape does not correct. Doors and tall plants need nothing here: their
     * updateShape returns air or the partner's state when the other half is missing or different. Beds return air
     * for a missing or same-part partner but accept a partner that faces another way; chests turn single when the
     * neighbour is no chest of the same block, but say nothing when it is one that does not pair up.
     */
    static String partnerProblem(ServerLevel level, BlockPos pos, BlockState state) {
        Block block = state.getBlock();
        if (block instanceof BedBlock) {
            Direction facing = state.getValue(BedBlock.FACING);
            BedPart part = state.getValue(BedBlock.PART);
            BlockPos otherPos = pos.relative(part == BedPart.FOOT ? facing : facing.getOpposite());
            BlockState other = level.getBlockState(otherPos);
            if (!other.is(block) || other.getValue(BedBlock.PART) == part) {
                return "the other bed half at " + Util.posStr(otherPos) + " (found " + Util.stateStr(other) + ")";
            }
            if (other.getValue(BedBlock.FACING) != facing) {
                return "the other bed half at " + Util.posStr(otherPos) + " facing " + facing + " (found " + Util.stateStr(other) + ")";
            }
            return null;
        }
        if (block instanceof ChestBlock && state.hasProperty(ChestBlock.TYPE) && state.getValue(ChestBlock.TYPE) != ChestType.SINGLE) {
            ChestType type = state.getValue(ChestBlock.TYPE);
            Direction facing = state.getValue(ChestBlock.FACING);
            BlockPos otherPos = pos.relative(ChestBlock.getConnectedDirection(state));
            BlockState other = level.getBlockState(otherPos);
            if (!other.is(block) || other.getValue(ChestBlock.TYPE) != type.getOpposite() || other.getValue(ChestBlock.FACING) != facing) {
                return "a " + type.getOpposite().getSerializedName() + " chest half facing " + facing + " at " + Util.posStr(otherPos)
                    + " (found " + Util.stateStr(other) + ")";
            }
            return null;
        }
        if ((block instanceof DoorBlock || block instanceof DoublePlantBlock) && state.hasProperty(BlockStateProperties.DOUBLE_BLOCK_HALF)) {
            DoubleBlockHalf half = state.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF);
            BlockPos otherPos = half == DoubleBlockHalf.LOWER ? pos.above() : pos.below();
            BlockState other = level.getBlockState(otherPos);
            if (!other.is(block) || other.getValue(BlockStateProperties.DOUBLE_BLOCK_HALF) == half) {
                return "the " + (half == DoubleBlockHalf.LOWER ? "upper" : "lower") + " half at " + Util.posStr(otherPos) + " (found " + Util.stateStr(other) + ")";
            }
            return null;
        }
        return null;
    }
}
