package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.ldtteam.structurize.api.RotationMirror;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.ldtteam.structurize.placement.handlers.placement.PlacementHandlers;
import com.ldtteam.structurize.placement.structure.CreativeStructureHandler;
import com.ldtteam.structurize.storage.StructurePacks;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.stream.Stream;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.crafting.RecipeHolder;
import net.minecraft.world.level.block.state.BlockState;

/**
 * lab needs "&lt;pack&gt;" &lt;outfile&gt;: the items a builder must be given for every blueprint of a pack, from the placement
 * handlers' own getRequiredItems (on empty ground, first build), and which of those items no recipe makes.
 */
final class NeedsCmd {
    private NeedsCmd() {
    }

    static String needs(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        PackCmds.requirePack(pack);
        Path root = StructurePacks.getStructurePack(pack).getPath();
        List<Path> files;
        try (Stream<Path> walk = Files.walk(root)) {
            files = walk.filter(p -> p.toString().endsWith(".blueprint")).sorted().toList();
        }
        Set<String> made = new HashSet<>();
        for (RecipeHolder<?> r : world.getRecipeManager().getRecipes()) {
            try {
                ItemStack st = r.value().getResultItem(world.registryAccess());
                if (st != null && !st.isEmpty()) {
                    made.add(BuiltInRegistries.ITEM.getKey(st.getItem()).toString());
                }
            } catch (Throwable ignored) {
                // a special recipe without a fixed result
            }
        }
        Map<String, Integer> total = new TreeMap<>();
        Map<String, Integer> inFiles = new TreeMap<>();
        JsonObject perFile = new JsonObject();
        JsonArray errors = new JsonArray();
        // High up in the air of an empty chunk: nothing of the world counts as "already there".
        BlockPos base = new BlockPos(0, 200, 0);
        world.getChunkAt(base);
        for (Path f : files) {
            String rel = root.relativize(f).toString().replace('\\', '/');
            Blueprint bp = PlaceCmds.load(world, pack, rel);
            CreativeStructureHandler handler = new CreativeStructureHandler(world, base, bp, RotationMirror.NONE, true);
            Map<String, Integer> items = new TreeMap<>();
            CompoundTag[][][] te = bp.getTileEntities();
            for (int y = 0; y < bp.getSizeY(); y++) {
                for (int z = 0; z < bp.getSizeZ(); z++) {
                    for (int x = 0; x < bp.getSizeX(); x++) {
                        BlockPos local = new BlockPos(x, y, z);
                        BlockState state = bp.getBlockState(local);
                        if (state.isAir()) {
                            continue;
                        }
                        try {
                            for (ItemStack st : PlacementHandlers.getHandler(world, base, state).getRequiredItems(world, base, state, te[y][z][x], handler)) {
                                if (!st.isEmpty()) {
                                    items.merge(BuiltInRegistries.ITEM.getKey(st.getItem()).toString(), st.getCount(), Integer::sum);
                                }
                            }
                        } catch (Throwable t) {
                            errors.add(rel + " " + x + "," + y + "," + z + " " + Util.stateStr(state) + ": " + t);
                        }
                    }
                }
            }
            JsonObject o = new JsonObject();
            items.forEach((k, n) -> {
                o.addProperty(k, n);
                total.merge(k, n, Integer::sum);
                inFiles.merge(k, 1, Integer::sum);
            });
            perFile.add(rel.replace(".blueprint", ""), o);
        }
        JsonObject out = new JsonObject();
        JsonObject all = new JsonObject();
        int noRecipe = 0;
        for (Map.Entry<String, Integer> e : total.entrySet()) {
            JsonObject o = new JsonObject();
            o.addProperty("count", e.getValue());
            o.addProperty("files", inFiles.get(e.getKey()));
            o.addProperty("recipe", made.contains(e.getKey()));
            if (!made.contains(e.getKey())) {
                noRecipe++;
            }
            all.add(e.getKey(), o);
        }
        out.add("items", all);
        out.add("files", perFile);
        out.add("errors", errors);
        Path path = Util.outPath(LabCommands.s(c, "outfile"));
        long bytes = Util.writeJson(path, out);
        return "pack=\"" + pack + "\" files=" + files.size() + " items=" + total.size() + " without_recipe=" + noRecipe + " errors=" + errors.size() + " bytes=" + bytes + " out=" + path;
    }
}
