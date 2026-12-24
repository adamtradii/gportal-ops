package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.ldtteam.structurize.blockentities.interfaces.IBlueprintDataProviderBE;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.ldtteam.structurize.blueprints.v1.BlueprintUtil;
import com.ldtteam.structurize.storage.StructurePackMeta;
import com.ldtteam.structurize.storage.StructurePacks;
import com.minecolonies.api.blocks.AbstractBlockHut;
import com.mojang.brigadier.context.CommandContext;
import java.io.ByteArrayInputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import java.util.stream.Stream;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtAccounter;
import net.minecraft.nbt.NbtIo;
import net.minecraft.world.level.block.state.BlockState;

/** lab packs, lab loadall. */
final class PackCmds {
    private PackCmds() {
    }

    static StructurePackMeta requirePack(String pack) {
        if (!StructurePacks.waitUntilFinishedLoading()) {
            throw new Util.LabFail("structure packs did not finish loading");
        }
        if (!StructurePacks.hasPack(pack)) {
            throw new Util.LabFail("unknown structure pack \"" + pack + "\" (see 'lab packs')");
        }
        return StructurePacks.getStructurePack(pack);
    }

    /** Pack-relative path with '/' separators, always ending in .blueprint (the form the build tool sends). */
    static String blueprintPath(String path) {
        String p = path.replace('\\', '/');
        while (p.startsWith("/")) {
            p = p.substring(1);
        }
        return p.endsWith(".blueprint") ? p : p + ".blueprint";
    }

    /**
     * lab reloadpacks: registers the packs under <server dir>/blueprints again, with the call the server makes at start
     * (ServerStructurePackLoader.onServerStarting -> StructurePacks.discoverPackAtPath(folder, false, mods, false, "Local")).
     * Local packs whose folder or pack.json is gone are taken out of the registry. Packs inside mod jars are not touched.
     * Blueprint FILES need no reload at all: StructurePacks.getBlueprint reads the file on every call.
     */
    static String reloadPacks(CommandContext<CommandSourceStack> c) throws Exception {
        StructurePacks.waitUntilFinishedLoading();
        java.nio.file.Path folder = java.nio.file.Paths.get("blueprints");
        List<String> modList = new ArrayList<>();
        net.neoforged.fml.ModList.get().getMods().forEach(m -> modList.add(m.getModId()));
        java.util.Map<String, String> before = new java.util.TreeMap<>();
        for (StructurePackMeta m : StructurePacks.getPackMetas()) {
            before.put(m.getName(), m.getPath() + "|" + m.getVersion());
        }
        List<String> removed = new ArrayList<>();
        for (StructurePackMeta m : new ArrayList<>(StructurePacks.getPackMetas())) {
            if (!m.isImmutable() && !Files.isRegularFile(m.getPath().resolve("pack.json"))) {
                StructurePacks.removePack(m.getName());
                removed.add(m.getName());
            }
        }
        List<String> folders = new ArrayList<>();
        if (Files.isDirectory(folder)) {
            try (Stream<java.nio.file.Path> paths = Files.list(folder)) {
                paths.sorted().forEach(element -> {
                    if (Files.isRegularFile(element.resolve("pack.json"))) {
                        folders.add(element.getFileName().toString());
                        StructurePacks.discoverPackAtPath(element, false, modList, false, "Local");
                    }
                });
            }
        }
        List<String> added = new ArrayList<>();
        List<String> local = new ArrayList<>();
        java.util.Set<String> registeredFolders = new java.util.HashSet<>();
        for (StructurePackMeta m : StructurePacks.getPackMetas()) {
            if (!m.isImmutable()) {
                local.add(m.getName());
                registeredFolders.add(m.getPath().getFileName().toString());
            }
            if (!before.containsKey(m.getName())) {
                added.add(m.getName());
            }
        }
        List<String> notRegistered = new ArrayList<>();
        for (String f : folders) {
            if (!registeredFolders.contains(f)) {
                notRegistered.add(f);
            }
        }
        local.sort(String::compareTo);
        added.sort(String::compareTo);
        return "packs=" + StructurePacks.getPackMetas().size() + " local=" + quoted(local) + " added=" + quoted(added) + " removed=" + quoted(removed)
            + " folders_with_pack_json=" + folders.size() + " not_registered=" + quoted(notRegistered)
            + (notRegistered.isEmpty() ? "" : " (see the Structurize warning above: missing mod, wrong pack-format or unreadable pack.json)")
            + " folder=" + folder.toAbsolutePath().normalize();
    }

    private static String quoted(List<String> names) {
        StringBuilder sb = new StringBuilder("[");
        for (int i = 0; i < names.size(); i++) {
            sb.append(i == 0 ? "" : ",").append('"').append(names.get(i)).append('"');
        }
        return sb.append(']').toString();
    }

    static String packs(CommandContext<CommandSourceStack> c) {
        if (!StructurePacks.waitUntilFinishedLoading()) {
            throw new Util.LabFail("structure packs did not finish loading");
        }
        List<String> names = new ArrayList<>();
        for (StructurePackMeta meta : StructurePacks.getPackMetas()) {
            names.add(meta.getName());
        }
        names.sort(String::compareTo);
        for (String name : names) {
            StructurePackMeta meta = StructurePacks.getStructurePack(name);
            Util.LOG.info("LAB-PACK \"{}\" version={} mods={} path={}", name, meta.getVersion(), meta.getModList(), meta.getPath());
        }
        return "count=" + names.size();
    }

    static String loadAll(CommandContext<CommandSourceStack> c) throws Exception {
        String pack = LabCommands.s(c, "pack");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        StructurePackMeta meta = requirePack(pack);
        HolderLookup.Provider provider = c.getSource().getLevel().registryAccess();
        Path root = meta.getPath();
        List<Path> files;
        try (Stream<Path> walk = Files.walk(root)) {
            files = walk.filter(p -> !Files.isDirectory(p) && p.getFileName().toString().endsWith(".blueprint")).sorted().toList();
        }
        JsonArray list = new JsonArray();
        int ok = 0;
        int failed = 0;
        int huts = 0;
        long t0 = System.currentTimeMillis();
        for (Path file : files) {
            JsonObject o = new JsonObject();
            String rel = meta.getSubPath(file).replace('\\', '/');
            o.addProperty("path", rel.endsWith(".blueprint") ? rel.substring(0, rel.length() - ".blueprint".length()) : rel);
            o.addProperty("file", rel);
            try {
                // The real loader: the same call the paste command and the build tool end up in.
                Blueprint bp = StructurePacks.getBlueprint(pack, file, true, provider);
                if (bp == null) {
                    throw new IllegalStateException("StructurePacks.getBlueprint returned null: " + diagnose(file, provider));
                }
                describe(bp, o);
                if (o.get("is_hut").getAsBoolean()) {
                    huts++;
                }
                o.addProperty("ok", true);
                o.add("error", null);
                ok++;
            } catch (Throwable t) {
                Util.LOG.error("lab loadall: " + rel + " failed", t);
                o.addProperty("ok", false);
                o.addProperty("error", t.getClass().getName() + ": " + t.getMessage());
                failed++;
            }
            list.add(o);
        }
        JsonObject rootObj = new JsonObject();
        rootObj.addProperty("pack", pack);
        rootObj.addProperty("pack_path", root.toString());
        rootObj.addProperty("count", files.size());
        rootObj.addProperty("ok", ok);
        rootObj.addProperty("failed", failed);
        rootObj.add("blueprints", list);
        long bytes = Util.writeJson(out, rootObj);
        return "pack=\"" + pack + "\" files=" + files.size() + " ok=" + ok + " fail=" + failed + " huts=" + huts
            + " ms=" + (System.currentTimeMillis() - t0) + " bytes=" + bytes + " out=" + out;
    }

    /**
     * lab blueprint: one blueprint through the real loader, rotated/mirrored like lab place would, in the layout of
     * lab blocks (palette + indices, y then z then x) so a pasted building can be compared block by block.
     */
    static String blueprint(CommandContext<CommandSourceStack> c) throws Exception {
        net.minecraft.server.level.ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        String bpPath = blueprintPath(LabCommands.s(c, "path"));
        com.ldtteam.structurize.api.RotationMirror rotMir = PlaceCmds.rotMir(LabCommands.s(c, "rotmir"));
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        Blueprint bp = PlaceCmds.load(world, pack, bpPath);
        bp.setRotationMirror(rotMir, world);
        JsonObject root = new JsonObject();
        root.addProperty("pack", pack);
        root.addProperty("path", bpPath.substring(0, bpPath.length() - ".blueprint".length()));
        root.addProperty("rotmir", rotMir.name());
        describe(bp, root);
        root.addProperty("order", "index = (y*size_z + z)*size_x + x; world position = place position - anchor + [x,y,z]");
        JsonArray palette = new JsonArray();
        for (BlockState s : bp.getPalette()) {
            palette.add(Util.stateStr(s));
        }
        root.add("palette", palette);
        JsonArray blocks = new JsonArray();
        short[][][] structure = bp.getStructure();
        JsonArray layers = new JsonArray();
        BlockState[] pal = bp.getPalette();
        for (int y = 0; y < bp.getSizeY(); y++) {
            Map<String, Integer> counts = new TreeMap<>();
            for (int z = 0; z < bp.getSizeZ(); z++) {
                for (int x = 0; x < bp.getSizeX(); x++) {
                    int idx = structure[y][z][x] & 0xFFFF;
                    blocks.add(idx);
                    counts.merge(String.valueOf(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(pal[idx].getBlock())), 1, Integer::sum);
                }
            }
            JsonObject layer = new JsonObject();
            counts.forEach(layer::addProperty);
            layers.add(layer);
        }
        root.add("blocks", blocks);
        root.add("layer_block_counts", layers);
        JsonArray tiles = new JsonArray();
        CompoundTag[][][] te = bp.getTileEntities();
        for (int y = 0; y < bp.getSizeY(); y++) {
            for (int z = 0; z < bp.getSizeZ(); z++) {
                for (int x = 0; x < bp.getSizeX(); x++) {
                    if (te[y][z][x] != null) {
                        JsonObject o = new JsonObject();
                        o.add("pos", Util.xyz(x, y, z));
                        o.addProperty("id", te[y][z][x].getString("id"));
                        o.addProperty("nbt", te[y][z][x].toString());
                        tiles.add(o);
                    }
                }
            }
        }
        root.add("block_entities", tiles);
        JsonArray ents = new JsonArray();
        for (CompoundTag e : bp.getEntities()) {
            if (e != null) {
                JsonObject o = new JsonObject();
                o.addProperty("id", e.getString("id"));
                o.addProperty("nbt", e.toString());
                ents.add(o);
            }
        }
        root.add("entities", ents);
        long bytes = Util.writeJson(out, root);
        return "pack=\"" + pack + "\" path=" + root.get("path").getAsString() + " rotmir=" + rotMir + " size=" + bp.getSizeX() + "," + bp.getSizeY() + ","
            + bp.getSizeZ() + " anchor=" + Util.posStr(bp.getPrimaryBlockOffset()) + " palette=" + palette.size() + " block_entities=" + tiles.size()
            + " entities=" + ents.size() + " bytes=" + bytes + " out=" + out;
    }

    /** Why the loader gave null: repeat its two steps and keep the exception text. */
    private static String diagnose(Path file, HolderLookup.Provider provider) {
        try {
            CompoundTag nbt = NbtIo.readCompressed(new ByteArrayInputStream(Files.readAllBytes(file)), NbtAccounter.unlimitedHeap());
            Blueprint bp = BlueprintUtil.readBlueprintFromNBT(nbt, provider);
            return bp == null ? "BlueprintUtil.readBlueprintFromNBT returned null (unsupported blueprint version?)" : "second read succeeded";
        } catch (Throwable t) {
            return t.getClass().getName() + ": " + t.getMessage();
        }
    }

    /** The per-blueprint facts of lab loadall (also reused by lab place for its result line). */
    static void describe(Blueprint bp, JsonObject o) {
        BlockPos anchor = bp.getPrimaryBlockOffset();
        BlockState anchorState = bp.getBlockState(anchor);
        o.add("size", Util.xyz(bp.getSizeX(), bp.getSizeY(), bp.getSizeZ()));
        o.add("anchor", Util.pos(anchor));
        o.addProperty("anchor_block", Util.stateStr(anchorState));
        o.addProperty("palette_size", bp.getPalleteSize());
        int tiles = 0;
        CompoundTag[][][] te = bp.getTileEntities();
        for (CompoundTag[][] plane : te) {
            for (CompoundTag[] row : plane) {
                for (CompoundTag tag : row) {
                    if (tag != null) {
                        tiles++;
                    }
                }
            }
        }
        int entities = 0;
        for (CompoundTag e : bp.getEntities()) {
            if (e != null) {
                entities++;
            }
        }
        o.addProperty("tile_entities", tiles);
        o.addProperty("entities", entities);
        boolean isHut = anchorState.getBlock() instanceof AbstractBlockHut<?>;
        o.addProperty("is_hut", isHut);
        String type = null;
        if (isHut) {
            try {
                type = ((AbstractBlockHut<?>) anchorState.getBlock()).getBuildingEntry().getRegistryName().toString();
            } catch (Throwable t) {
                type = null;
            }
        }
        o.addProperty("building_type", type);
        // Anchor block entity data: schematic name, corners and the tag map, all relative to the anchor.
        CompoundTag anchorTe = te[anchor.getY()][anchor.getZ()][anchor.getX()];
        JsonObject tags = new JsonObject();
        String schematicName = null;
        Integer groundTagY = null;
        if (anchorTe != null && anchorTe.contains("blueprintDataProvider")) {
            CompoundTag data = anchorTe.getCompound("blueprintDataProvider");
            schematicName = data.getString("schematicName");
            o.add("corner1", Util.pos(com.ldtteam.structurize.api.BlockPosUtil.readFromNBT(data, "corner1")));
            o.add("corner2", Util.pos(com.ldtteam.structurize.api.BlockPosUtil.readFromNBT(data, "corner2")));
            Map<String, List<BlockPos>> byName = new TreeMap<>();
            for (Map.Entry<BlockPos, List<String>> e : IBlueprintDataProviderBE.readTagPosMapFrom(data).entrySet()) {
                for (String tag : e.getValue()) {
                    byName.computeIfAbsent(tag, k -> new ArrayList<>()).add(e.getKey());
                }
            }
            for (Map.Entry<String, List<BlockPos>> e : byName.entrySet()) {
                JsonArray arr = new JsonArray();
                e.getValue().stream().sorted().forEach(p -> arr.add(Util.pos(p)));
                tags.add(e.getKey(), arr);
                if (e.getKey().equals("groundlevel")) {
                    for (BlockPos p : e.getValue()) {
                        groundTagY = groundTagY == null ? p.getY() : Math.min(groundTagY, p.getY());
                    }
                }
            }
        }
        o.addProperty("schematic_name", schematicName);
        o.add("tags", tags);
        // Where the ground is. Authoritative: the "groundlevel" tag (BlueprintTagUtils: the layer carrying it is the top
        // ground layer; the build tool lines it up with the block the player clicked). Without the tag the mod only
        // assumes "anchor one above the ground", which is wrong for most official buildings, so a heuristic is given:
        // the highest layer at or below the anchor layer with (almost) no air in it (ground, paths, placeholders),
        // every layer between it and the hut having the air of the room the hut stands in.
        o.addProperty("groundlevel_tag_y", groundTagY);
        int surface;
        String source;
        if (groundTagY != null) {
            surface = anchor.getY() + groundTagY;
            source = "groundlevel_tag";
        } else {
            surface = -1;
            source = "heuristic";
            short[][][] structure = bp.getStructure();
            BlockState[] palette = bp.getPalette();
            int area = bp.getSizeX() * bp.getSizeZ();
            for (int y = Math.min(anchor.getY(), bp.getSizeY() - 1); y >= 0; y--) {
                int air = 0;
                for (int z = 0; z < bp.getSizeZ(); z++) {
                    for (int x = 0; x < bp.getSizeX(); x++) {
                        if (palette[structure[y][z][x] & 0xFFFF].isAir()) {
                            air++;
                        }
                    }
                }
                if (air * 100 <= area) {
                    surface = y;
                    break;
                }
            }
        }
        o.addProperty("surface_layer", surface);
        o.addProperty("surface_source", source);
        o.addProperty("anchor_above_surface", anchor.getY() - surface);
        JsonArray missing = new JsonArray();
        if (bp.getMissingMods() != null) {
            for (String m : bp.getMissingMods()) {
                missing.add(m);
            }
        }
        o.add("missing_mods", missing);
    }
}
