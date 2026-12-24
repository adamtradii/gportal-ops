package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.TreeSet;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.EntityBlock;
import net.minecraft.world.level.block.FallingBlock;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.Property;
import net.minecraft.world.phys.shapes.VoxelShape;

/** lab registry: the server's real block registry as JSON, for offline validation of generated blueprints. */
final class RegistryCmd {
    private static final Set<String> TAG_NAMESPACES = Set.of("minecolonies", "structurize", "c");

    private RegistryCmd() {
    }

    static String registry(CommandContext<CommandSourceStack> c) throws Exception {
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        JsonObject root = new JsonObject();
        JsonObject blocks = new JsonObject();
        int blockErrors = 0;
        int perStateBlocks = 0;
        int totalStates = 0;
        ServerLevel level = c.getSource().getLevel();
        BlockPos airPos = findAirPos(level);
        root.addProperty("format", 2);
        root.addProperty("per_state_key", "text between [ and ] of the state string (properties in alphabetical order), \"\" without properties");
        if (airPos == null) {
            root.addProperty("needs_support_error", "no all-air test position found");
        } else {
            root.add("needs_support_test_pos", Util.pos(airPos));
        }
        List<ResourceLocation> ids = new ArrayList<>(BuiltInRegistries.BLOCK.keySet());
        ids.sort(Comparator.comparing(ResourceLocation::toString));
        for (ResourceLocation id : ids) {
            Block block = BuiltInRegistries.BLOCK.get(id);
            JsonObject o = new JsonObject();
            try {
                describe(block, o, level, airPos);
                if (o.has("per_state")) {
                    perStateBlocks++;
                }
                totalStates += o.get("states").getAsInt();
            } catch (Throwable t) {
                blockErrors++;
                Util.LOG.error("lab registry: block " + id + " could not be described completely", t);
                o.addProperty("error", t.toString());
            }
            blocks.add(id.toString(), o);
        }
        root.add("blocks", blocks);

        JsonObject tags = new JsonObject();
        JsonObject otherTags = new JsonObject();
        Map<String, List<String>> sorted = new TreeMap<>();
        BuiltInRegistries.BLOCK.getTags().forEach(pair -> {
            List<String> members = new ArrayList<>();
            pair.getSecond().forEach(holder -> holder.unwrapKey().ifPresent(k -> members.add(k.location().toString())));
            members.sort(String::compareTo);
            sorted.put(pair.getFirst().location().toString(), members);
        });
        for (Map.Entry<String, List<String>> e : sorted.entrySet()) {
            JsonArray a = new JsonArray();
            e.getValue().forEach(a::add);
            String ns = e.getKey().substring(0, e.getKey().indexOf(':'));
            (TAG_NAMESPACES.contains(ns) ? tags : otherTags).add(e.getKey(), a);
        }
        root.add("block_tags", tags);
        root.add("block_tags_other", otherTags);
        root.add("items", idList(BuiltInRegistries.ITEM));
        root.add("entity_types", idList(BuiltInRegistries.ENTITY_TYPE));
        root.add("block_entity_types", idList(BuiltInRegistries.BLOCK_ENTITY_TYPE));
        long bytes = Util.writeJson(out, root);
        return "blocks=" + blocks.size() + " states=" + totalStates + " blocks_with_per_state=" + perStateBlocks + " block_errors=" + blockErrors + " block_tags=" + tags.size() + " block_tags_other=" + otherTags.size()
            + " items=" + root.getAsJsonArray("items").size() + " entity_types=" + root.getAsJsonArray("entity_types").size()
            + " block_entity_types=" + root.getAsJsonArray("block_entity_types").size() + " bytes=" + bytes + " out=" + out;
    }

    private static JsonArray idList(Registry<?> registry) {
        Set<String> sorted = new TreeSet<>();
        registry.keySet().forEach(k -> sorted.add(k.toString()));
        JsonArray a = new JsonArray();
        sorted.forEach(a::add);
        return a;
    }

    private static String collisionKind(BlockState state) {
        VoxelShape shape = state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO);
        if (shape.isEmpty()) {
            return "empty";
        }
        return Block.isShapeFullBlock(shape) ? "full" : "partial";
    }

    private static boolean differs(Object[] values) {
        for (int i = 1; i < values.length; i++) {
            if (!values[i].equals(values[0])) {
                return true;
            }
        }
        return false;
    }

    /** The text between [ and ] of the state string that lab blocks / lab blueprint print ("" for a block without properties). */
    static String stateKey(BlockState state) {
        String full = Util.stateStr(state);
        int open = full.indexOf('[');
        return open < 0 ? "" : full.substring(open + 1, full.length() - 1);
    }

    /** A loaded position whose six neighbours and itself are air, as high as possible; null if none is found. */
    private static BlockPos findAirPos(ServerLevel level) {
        level.getChunk(0, 0);
        for (int y = level.getMaxBuildHeight() - 3; y > level.getMinBuildHeight() + 3; y -= 4) {
            BlockPos p = new BlockPos(8, y, 8);
            boolean ok = level.getBlockState(p).isAir();
            for (Direction d : Direction.values()) {
                ok &= level.getBlockState(p.relative(d)).isAir();
            }
            if (ok) {
                return p;
            }
        }
        return null;
    }

    @SuppressWarnings({"rawtypes", "unchecked"})
    private static void describe(Block block, JsonObject o, ServerLevel level, BlockPos airPos) {
        BlockState def = block.defaultBlockState();
        // Earlier fields.
        JsonObject props = new JsonObject();
        JsonObject defaults = new JsonObject();
        for (Property<?> p : block.getStateDefinition().getProperties()) {
            JsonArray values = new JsonArray();
            for (Comparable v : p.getPossibleValues()) {
                values.add(((Property) p).getName(v));
            }
            props.add(p.getName(), values);
            defaults.addProperty(p.getName(), ((Property) p).getName(def.getValue(p)));
        }
        o.add("properties", props);
        o.add("default", defaults);
        boolean hasBe = def.hasBlockEntity();
        o.addProperty("has_block_entity", hasBe);
        // The type of the block entity the block itself creates; several types can list one block as valid (Domum
        // Ornamentum's retexturable type lists the MineColonies rack), so the valid-blocks search is only the fallback.
        String beType = null;
        if (hasBe && block instanceof EntityBlock eb) {
            try {
                BlockEntity be = eb.newBlockEntity(BlockPos.ZERO, def);
                if (be != null) {
                    beType = String.valueOf(BlockEntityType.getKey(be.getType()));
                }
            } catch (Throwable t) {
                o.addProperty("block_entity_type_error", t.toString());
            }
        }
        if (beType == null && hasBe) {
            for (BlockEntityType<?> type : BuiltInRegistries.BLOCK_ENTITY_TYPE) {
                if (type.isValid(def)) {
                    beType = String.valueOf(BlockEntityType.getKey(type));
                    break;
                }
            }
        }
        if (beType == null) {
            o.add("block_entity_type", JsonNull.INSTANCE);
        } else {
            o.addProperty("block_entity_type", beType);
        }
        String cls = block.getClass().getSimpleName();
        if (cls.isEmpty()) {
            String full = block.getClass().getName();
            cls = full.substring(full.lastIndexOf('.') + 1);
        }
        o.addProperty("class", cls);
        o.addProperty("solid_default", def.isSolidRender(EmptyBlockGetter.INSTANCE, BlockPos.ZERO));

        // Per-state facts: every state of the block, empty world, position 0,0,0. One odd block must not stop the dump.
        List<BlockState> states = block.getStateDefinition().getPossibleStates();
        int n = states.size();
        o.addProperty("states", n);
        int defIndex = Math.max(0, states.indexOf(def));
        List<String> varying = new ArrayList<>();

        String[] coll = null;
        try {
            coll = new String[n];
            for (int i = 0; i < n; i++) {
                coll[i] = collisionKind(states.get(i));
            }
            boolean varies = differs(coll);
            o.addProperty("collision", varies ? "varies" : coll[defIndex]);
            o.addProperty("collision_default", coll[defIndex]);
            if (varies) {
                varying.add("collision");
            }
        } catch (Throwable t) {
            coll = null;
            o.addProperty("collision", "error");
            o.addProperty("collision_error", t.toString());
        }

        Integer[] light = null;
        try {
            light = new Integer[n];
            int lightMax = 0;
            for (int i = 0; i < n; i++) {
                light[i] = states.get(i).getLightEmission(EmptyBlockGetter.INSTANCE, BlockPos.ZERO);
                lightMax = Math.max(lightMax, light[i]);
            }
            boolean varies = differs(light);
            if (varies) {
                o.addProperty("light", "varies");
                varying.add("light");
            } else {
                o.addProperty("light", light[defIndex]);
            }
            o.addProperty("light_default", light[defIndex]);
            o.addProperty("light_max", lightMax);
        } catch (Throwable t) {
            light = null;
            o.addProperty("light", "error");
            o.addProperty("light_error", t.toString());
        }

        Boolean[] opaque = null;
        try {
            opaque = new Boolean[n];
            for (int i = 0; i < n; i++) {
                BlockState s = states.get(i);
                opaque[i] = s.getLightBlock(EmptyBlockGetter.INSTANCE, BlockPos.ZERO) >= 15
                    || (s.canOcclude() && s.isSolidRender(EmptyBlockGetter.INSTANCE, BlockPos.ZERO));
            }
            o.addProperty("opaque", opaque[defIndex]);
            o.addProperty("light_block_default", def.getLightBlock(EmptyBlockGetter.INSTANCE, BlockPos.ZERO));
            if (differs(opaque)) {
                varying.add("opaque");
            }
        } catch (Throwable t) {
            opaque = null;
            o.addProperty("opaque_error", t.toString());
        }

        Boolean[] sturdy = null;
        try {
            sturdy = new Boolean[n];
            for (int i = 0; i < n; i++) {
                sturdy[i] = states.get(i).isFaceSturdy(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, Direction.UP);
            }
            o.addProperty("sturdy_top_default", sturdy[defIndex]);
            if (differs(sturdy)) {
                varying.add("sturdy_top");
            }
        } catch (Throwable t) {
            sturdy = null;
            o.addProperty("sturdy_top_error", t.toString());
        }

        // needs_support: the state says it cannot survive at a position whose six neighbours are air.
        Boolean[] support = null;
        if (airPos != null) {
            try {
                support = new Boolean[n];
                for (int i = 0; i < n; i++) {
                    support[i] = !states.get(i).canSurvive(level, airPos);
                }
                o.addProperty("needs_support_default", support[defIndex]);
                if (differs(support)) {
                    varying.add("needs_support");
                }
            } catch (Throwable t) {
                support = null;
                o.addProperty("needs_support_error", t.toString());
            }
        }

        try {
            o.addProperty("replaceable", def.isAir() || def.canBeReplaced());
            o.addProperty("air", def.isAir());
            o.addProperty("fluid", !def.getFluidState().isEmpty());
        } catch (Throwable t) {
            o.addProperty("replaceable_error", t.toString());
        }

        JsonArray var = new JsonArray();
        varying.forEach(var::add);
        o.add("varies", var);
        if (!varying.isEmpty()) {
            // Only blocks whose states differ carry the table; for every other block the block-level values hold for all states.
            JsonObject perState = new JsonObject();
            for (int i = 0; i < n; i++) {
                JsonObject st = new JsonObject();
                if (coll != null) {
                    st.addProperty("collision", coll[i]);
                }
                if (light != null) {
                    st.addProperty("light", light[i]);
                }
                if (opaque != null) {
                    st.addProperty("opaque", opaque[i]);
                }
                if (sturdy != null) {
                    st.addProperty("sturdy_top", sturdy[i]);
                }
                if (support != null) {
                    st.addProperty("needs_support", support[i]);
                }
                perState.add(stateKey(states.get(i)), st);
            }
            o.add("per_state", perState);
        }
        o.addProperty("fallable", block instanceof net.minecraft.world.level.block.Fallable);
        o.addProperty("gravity", block instanceof FallingBlock);
    }
}
