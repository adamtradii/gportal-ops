package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.ldtteam.structurize.placement.handlers.placement.IPlacementHandler;
import com.ldtteam.structurize.placement.handlers.placement.PlacementHandlers;
import com.ldtteam.structurize.placement.structure.CreativeStructureHandler;
import com.ldtteam.structurize.util.BlockInfo;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.state.BlockState;

/**
 * lab match: asks the mods' own test, IPlacementHandler.doesWorldStateMatchBlueprintState, for every cell of a blueprint
 * against the world. It is the question the builder and the paste ask before they touch a cell ("is this one done?"),
 * with pretty placement as both use it. A cell listed here right after a placement would be worked on again and again.
 */
final class MatchCmd {
    private MatchCmd() {
    }

    static String match(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        String bpPath = PackCmds.blueprintPath(LabCommands.s(c, "path"));
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        com.ldtteam.structurize.api.RotationMirror rotMir = PlaceCmds.rotMir(LabCommands.s(c, "rotmir"));
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        Blueprint bp = PlaceCmds.load(world, pack, bpPath);
        bp.setRotationMirror(rotMir, world);
        BlockPos min = pos.subtract(bp.getPrimaryBlockOffset());
        BlockPos max = min.offset(bp.getSizeX() - 1, bp.getSizeY() - 1, bp.getSizeZ() - 1);
        Util.loadChunks(world, min, max);
        CreativeStructureHandler handler = new CreativeStructureHandler(world, pos, bp, rotMir, true);
        JsonArray list = new JsonArray();
        int cells = 0;
        int outside = 0;
        CompoundTag[][][] te = bp.getTileEntities();
        for (int y = 0; y < bp.getSizeY(); y++) {
            for (int z = 0; z < bp.getSizeZ(); z++) {
                for (int x = 0; x < bp.getSizeX(); x++) {
                    BlockPos local = new BlockPos(x, y, z);
                    BlockPos worldPos = min.offset(x, y, z);
                    if (world.isOutsideBuildHeight(worldPos)) {
                        outside++;
                        continue;
                    }
                    cells++;
                    BlockState state = bp.getBlockState(local);
                    String error = null;
                    boolean ok;
                    try {
                        ok = IPlacementHandler.doesWorldStateMatchBlueprintState(new BlockInfo(local, state, te[y][z][x]), worldPos, handler);
                    } catch (Throwable t) {
                        ok = false;
                        error = t.toString();
                    }
                    if (!ok) {
                        JsonObject o = new JsonObject();
                        o.add("pos", Util.xyz(x, y, z));
                        o.addProperty("blueprint", Util.stateStr(state));
                        o.addProperty("world", Util.stateStr(world.getBlockState(worldPos)));
                        o.addProperty("handler", PlacementHandlers.getHandler(world, worldPos, state).getClass().getSimpleName());
                        if (error != null) {
                            o.addProperty("error", error);
                        }
                        list.add(o);
                    }
                }
            }
        }
        JsonObject root = new JsonObject();
        root.addProperty("cells", cells);
        root.addProperty("outside_build_height", outside);
        root.add("not_matching", list);
        long bytes = Util.writeJson(out, root);
        return "cells=" + cells + " not_matching=" + list.size() + " outside_build_height=" + outside + " bytes=" + bytes + " out=" + out;
    }
}
