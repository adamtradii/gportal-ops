package labharness;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.mojang.authlib.GameProfile;
import java.io.IOException;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.common.util.FakePlayer;
import net.neoforged.neoforge.common.util.FakePlayerFactory;
import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

/** Shared helpers: result lines, JSON output, the LabOwner fake player. */
final class Util {
    static final Logger LOG = LogManager.getLogger("labharness");
    static final Gson GSON = new GsonBuilder().disableHtmlEscaping().serializeNulls().create();
    static final String OWNER_NAME = "LabOwner";

    private Util() {
    }

    /** A failure with a reason for the LAB-FAIL line; no stack trace is needed for it. */
    static final class LabFail extends RuntimeException {
        LabFail(String reason) {
            super(reason);
        }
    }

    static void ok(String sub, String msg) {
        LOG.info("LAB-OK {} {}", sub, oneLine(msg));
    }

    static void fail(String sub, String reason) {
        LOG.error("LAB-FAIL {} {}", sub, oneLine(reason));
    }

    /** Stack trace first (its own log event), then the single LAB-FAIL line. */
    static void fail(String sub, Throwable t) {
        if (t instanceof LabFail) {
            fail(sub, t.getMessage());
            return;
        }
        LOG.error("lab " + sub + ": exception (stack trace follows, LAB-FAIL line after it)", t);
        fail(sub, t.getClass().getName() + ": " + t.getMessage());
    }

    static String oneLine(String s) {
        return s == null ? "null" : s.replace('\r', ' ').replace('\n', ' ');
    }

    static JsonArray pos(BlockPos p) {
        JsonArray a = new JsonArray();
        a.add(p.getX());
        a.add(p.getY());
        a.add(p.getZ());
        return a;
    }

    static JsonArray xyz(int x, int y, int z) {
        JsonArray a = new JsonArray();
        a.add(x);
        a.add(y);
        a.add(z);
        return a;
    }

    static String posStr(BlockPos p) {
        return p.getX() + "," + p.getY() + "," + p.getZ();
    }

    /** minecraft:spruce_stairs[facing=north,half=bottom,shape=straight,waterlogged=false] */
    static String stateStr(BlockState s) {
        return BlockStateParser.serialize(s);
    }

    /** Output file: surrounding quotes are dropped, relative paths are relative to the server directory. */
    static Path outPath(String raw) throws IOException {
        String s = raw.trim();
        if (s.length() >= 2 && s.startsWith("\"") && s.endsWith("\"")) {
            s = s.substring(1, s.length() - 1);
        }
        if (s.isEmpty()) {
            throw new LabFail("empty output file name");
        }
        Path p = Paths.get(s);
        if (!p.isAbsolute()) {
            p = Paths.get("").toAbsolutePath().resolve(p);
        }
        p = p.normalize();
        if (p.getParent() != null) {
            Files.createDirectories(p.getParent());
        }
        return p;
    }

    /** Written to a temp file beside the target and moved, so a reader never sees half a file. */
    static long writeJson(Path p, JsonElement e) throws IOException {
        Path tmp = p.resolveSibling(p.getFileName().toString() + ".tmp");
        try (Writer w = Files.newBufferedWriter(tmp, StandardCharsets.UTF_8)) {
            GSON.toJson(e, w);
            w.write('\n');
        }
        Files.move(tmp, p, StandardCopyOption.REPLACE_EXISTING);
        return Files.size(p);
    }

    /** The fake player the harness uses wherever mod code wants a player: creative mode, offline-mode profile of the name. */
    static FakePlayer owner(ServerLevel level, String name) {
        UUID id = UUID.nameUUIDFromBytes(("OfflinePlayer:" + name).getBytes(StandardCharsets.UTF_8));
        FakePlayer p = FakePlayerFactory.get(level, new GameProfile(id, name));
        if (!p.isCreative()) {
            p.gameMode.changeGameModeForPlayer(GameType.CREATIVE);
        }
        return p;
    }

    static FakePlayer ownerAt(ServerLevel level, BlockPos pos, String name) {
        FakePlayer p = owner(level, name);
        p.setPos(pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5);
        return p;
    }

    /** Loads (generating if needed) every chunk that the box touches; returns how many chunks. */
    static int loadChunks(ServerLevel level, BlockPos min, BlockPos max) {
        int n = 0;
        for (int cx = min.getX() >> 4; cx <= max.getX() >> 4; cx++) {
            for (int cz = min.getZ() >> 4; cz <= max.getZ() >> 4; cz++) {
                level.getChunk(cx, cz);
                n++;
            }
        }
        return n;
    }

    /**
     * Keeps the chunks of the box (plus a margin of chunks) loaded with vanilla force-load tickets.
     * @return the chunks that were not forced before
     */
    static List<ChunkPos> forceChunks(ServerLevel level, BlockPos min, BlockPos max, int marginChunks) {
        List<ChunkPos> added = new ArrayList<>();
        for (int cx = (min.getX() >> 4) - marginChunks; cx <= (max.getX() >> 4) + marginChunks; cx++) {
            for (int cz = (min.getZ() >> 4) - marginChunks; cz <= (max.getZ() >> 4) + marginChunks; cz++) {
                if (level.setChunkForced(cx, cz, true)) {
                    added.add(new ChunkPos(cx, cz));
                }
                level.getChunk(cx, cz);
            }
        }
        return added;
    }

    /** Releases the forced chunks that the rectangle touches. */
    static int unforce(ServerLevel level, BlockPos min, BlockPos max) {
        int n = 0;
        for (int cx = min.getX() >> 4; cx <= max.getX() >> 4; cx++) {
            for (int cz = min.getZ() >> 4; cz <= max.getZ() >> 4; cz++) {
                if (level.setChunkForced(cx, cz, false)) {
                    n++;
                }
            }
        }
        return n;
    }

    static int unforceAll(ServerLevel level) {
        long[] forced = level.getForcedChunks().toLongArray();
        for (long l : forced) {
            level.setChunkForced(ChunkPos.getX(l), ChunkPos.getZ(l), false);
        }
        return forced.length;
    }
}
