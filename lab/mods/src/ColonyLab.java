package lab;

import com.google.gson.*;
import com.mojang.authlib.GameProfile;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.*;
import com.mojang.brigadier.context.CommandContext;
import com.minecolonies.api.colony.*;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.colony.buildings.modules.*;
import io.netty.channel.embedded.EmbeddedChannel;
import java.io.*;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.*;
import net.minecraft.commands.arguments.coordinates.BlockPosArgument;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.*;
import net.minecraft.network.protocol.common.*;
import net.minecraft.network.protocol.game.*;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.*;
import net.minecraft.server.network.*;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import net.neoforged.neoforge.network.connection.ConnectionType;
import net.neoforged.neoforge.network.registration.NetworkRegistry;
import org.slf4j.*;

/** Lab only: logged-in test players without a client, colony and world dumps, tick times. */
@Mod("colonylab")
public class ColonyLab {
    static final Logger LOG = LoggerFactory.getLogger("LAB");
    record Fake(String name, Connection c, EmbeddedChannel ch) {}
    static final Map<String, Fake> FAKES = new LinkedHashMap<>();
    static final Map<String, Integer> PACKETS = new TreeMap<>();
    static long t0, last, n, sum, max, over50, over250, start = System.nanoTime();
    static boolean quiet = false;

    public ColonyLab(IEventBus bus) {
        NeoForge.EVENT_BUS.addListener(ColonyLab::commands);
        NeoForge.EVENT_BUS.addListener(ColonyLab::pre);
        NeoForge.EVENT_BUS.addListener(ColonyLab::post);
    }

    static void pre(ServerTickEvent.Pre e) { t0 = System.nanoTime(); }

    static void post(ServerTickEvent.Post e) {
        long now = System.nanoTime(), d = now - t0;
        n++; sum += d; if (d > max) max = d;
        if (d > 50_000_000L) over50++;
        if (d > 250_000_000L) over250++;
        if (d > 150_000_000L) LOG.info("LONGTICK {} ms (server tick {})", d / 1000000, e.getServer().getTickCount());
        for (Fake f : new ArrayList<>(FAKES.values())) {
            ServerPlayer mv = player(f.name); if (mv != null && e.getServer().getTickCount() % 5 == 0) mv.serverLevel().getChunkSource().move(mv);   // a real client sends its position after every teleport: that moves its chunk tickets
            try { drain(f); f.c.tick(); drain(f); } catch (Throwable t) { LOG.error("fake player " + f.name, t); }
        }
    }

    static void drain(Fake f) {
        Object m;
        while ((m = f.ch.readOutbound()) != null) see(f, m);
    }

    static void see(Fake f, Object m) {
        PACKETS.merge(m instanceof ClientboundCustomPayloadPacket q ? "payload " + q.payload().type().id() : m.getClass().getSimpleName(), 1, Integer::sum);
        ServerPlayer p = player(f.name);
        if (m instanceof ClientboundBundlePacket b) { for (Packet<?> q : b.subPackets()) see(f, q); return; }
        if (m instanceof ClientboundSystemChatPacket q) { LOG.info("CHAT to {}{}: {}", f.name, q.overlay() ? " (bar)" : "", q.content().getString()); return; }
        if (m instanceof ClientboundSetTitleTextPacket q) { LOG.info("TITLE to {}: {}", f.name, q.text().getString()); return; }
        if (m instanceof ClientboundSetSubtitleTextPacket q) { LOG.info("SUBTITLE to {}: {}", f.name, q.text().getString()); return; }
        if (m instanceof ClientboundSetActionBarTextPacket q) { LOG.info("BAR to {}: {}", f.name, q.text().getString()); return; }
        if (m instanceof ClientboundDisconnectPacket q) { LOG.info("KICK of {}: {}", f.name, q.reason().getString()); return; }
        if (p == null) return;
        if (m instanceof ClientboundKeepAlivePacket q) p.connection.handleKeepAlive(new ServerboundKeepAlivePacket(q.getId()));
        else if (m instanceof ClientboundPlayerPositionPacket q) p.connection.handleAcceptTeleportPacket(new ServerboundAcceptTeleportationPacket(q.getId()));
        else if (m instanceof ClientboundChunkBatchFinishedPacket) p.connection.handleChunkBatchReceived(new ServerboundChunkBatchReceivedPacket(20f));
    }

    static MinecraftServer SRV;
    static ServerPlayer player(String name) { return SRV == null ? null : SRV.getPlayerList().getPlayerByName(name); }

    static int say(CommandContext<CommandSourceStack> c, String s) { LOG.info("LAB {}", s); return 1; }

    interface Do { int run(CommandContext<CommandSourceStack> c) throws Exception; }
    static com.mojang.brigadier.Command<CommandSourceStack> w(Do d) {
        return c -> { SRV = c.getSource().getServer(); try { return d.run(c); } catch (Throwable t) { LOG.error("LAB command failed: " + c.getInput(), t); return 0; } };
    }
    static String s(CommandContext<CommandSourceStack> c, String k) { return StringArgumentType.getString(c, k); }
    static BlockPos pos(CommandContext<CommandSourceStack> c, String k) throws Exception { return BlockPosArgument.getBlockPos(c, k); }

    static void commands(RegisterCommandsEvent e) {
        CommandDispatcher<CommandSourceStack> d = e.getDispatcher();
        var root = Commands.literal("lab").requires(q -> q.hasPermission(4));
        root.then(Commands.literal("join").then(Commands.argument("name", StringArgumentType.word()).then(Commands.argument("mode", StringArgumentType.word()).executes(w(c -> join(c, s(c, "name"), s(c, "mode")))))));
        root.then(Commands.literal("leave").then(Commands.argument("name", StringArgumentType.word()).executes(w(c -> leave(c, s(c, "name"))))));
        root.then(Commands.literal("as").then(Commands.argument("name", StringArgumentType.word()).then(Commands.argument("cmd", StringArgumentType.greedyString()).executes(w(c -> {
            ServerPlayer p = player(s(c, "name")); if (p == null) return say(c, "no such player");
            LOG.info("AS {} (op level {}, {}): /{}", p.getScoreboardName(), SRV.getProfilePermissions(p.getGameProfile()), p.gameMode.getGameModeForPlayer(), s(c, "cmd"));
            SRV.getCommands().performPrefixedCommand(p.createCommandSourceStack(), s(c, "cmd")); return 1; })))));
        root.then(Commands.literal("button").then(Commands.argument("name", StringArgumentType.word()).then(Commands.argument("pos", BlockPosArgument.blockPos()).then(Commands.argument("pack", StringArgumentType.string()).then(Commands.argument("path", StringArgumentType.string()).then(Commands.argument("colony", StringArgumentType.greedyString()).executes(w(c -> {
            ServerPlayer p = player(s(c, "name")); Class<?> k = Class.forName("com.minecolonies.core.network.messages.server.CreateColonyMessage");
            Object m = k.getConstructor(BlockPos.class, boolean.class, String.class, String.class, String.class).newInstance(pos(c, "pos"), false, s(c, "colony"), s(c, "pack"), s(c, "path"));
            Method x = k.getDeclaredMethod("onExecute", net.neoforged.neoforge.network.handling.IPayloadContext.class, ServerPlayer.class); x.setAccessible(true); x.invoke(m, null, p); return say(c, "button pressed"); }))))))));
        root.then(Commands.literal("upgrade").then(Commands.argument("name", StringArgumentType.word()).then(Commands.argument("pos", BlockPosArgument.blockPos()).executes(w(c -> {
            IBuilding b = IColonyManager.getInstance().getBuilding(c.getSource().getLevel(), pos(c, "pos")); if (b == null) return say(c, "no building there");
            b.requestUpgrade(player(s(c, "name")), BlockPos.ZERO); return say(c, "upgrade asked for " + b.getBuildingDisplayName() + " at level " + b.getBuildingLevel()); })))));
        root.then(Commands.literal("repair").then(Commands.argument("pos", BlockPosArgument.blockPos()).executes(w(c -> {
            IBuilding b = IColonyManager.getInstance().getBuilding(c.getSource().getLevel(), pos(c, "pos")); if (b == null) return say(c, "no building there"); b.requestRepair(BlockPos.ZERO); return say(c, "repair asked"); }))));
        root.then(Commands.literal("supply").executes(w(c -> { int n = 0; for (IColony k : IColonyManager.getInstance().getAllColonies()) for (IBuilding b : new ArrayList<>(k.getServerBuildingManager().getBuildings().values())) n += supply(c, b); return say(c, "handed over " + n); })));
        root.then(Commands.literal("list").then(Commands.argument("file", StringArgumentType.greedyString()).executes(w(c -> list(c, s(c, "file"))))));
        root.then(Commands.literal("tick").executes(w(c -> { int r = say(c, String.format(Locale.ROOT, "ticks %d in %.1f s, mean %.2f ms, max %.0f ms, over 50 ms %d, over 250 ms %d", n, (System.nanoTime() - start) / 1e9, n == 0 ? 0 : sum / 1e6 / n, max / 1e6, over50, over250)); n = sum = max = over50 = over250 = 0; start = System.nanoTime(); return r; })));
        root.then(Commands.literal("packets").executes(w(c -> { int r = say(c, PACKETS.toString()); PACKETS.clear(); return r; })));
        root.then(Commands.literal("dump").then(Commands.argument("a", BlockPosArgument.blockPos()).then(Commands.argument("b", BlockPosArgument.blockPos()).then(Commands.argument("file", StringArgumentType.greedyString()).executes(w(c -> dump(c, pos(c, "a"), pos(c, "b"), s(c, "file"))))))));
        root.then(Commands.literal("claim").then(Commands.argument("a", BlockPosArgument.blockPos()).then(Commands.argument("r", IntegerArgumentType.integer(0, 40)).executes(w(c -> claim(c, pos(c, "a"), IntegerArgumentType.getInteger(c, "r")))))));
        root.then(Commands.literal("break").then(Commands.argument("name", StringArgumentType.word()).then(Commands.argument("pos", BlockPosArgument.blockPos()).executes(w(c -> {
            ServerPlayer p = player(s(c, "name")); BlockPos q = pos(c, "pos"); String a = p.serverLevel().getBlockState(q).getBlock().toString(); boolean ok = p.gameMode.destroyBlock(q);
            return say(c, p.getScoreboardName() + " breaks " + a + " at " + q.toShortString() + ": " + ok + ", now " + p.serverLevel().getBlockState(q).getBlock()); })))));
        root.then(Commands.literal("use").then(Commands.argument("name", StringArgumentType.word()).then(Commands.argument("pos", BlockPosArgument.blockPos()).executes(w(c -> {
            ServerPlayer p = player(s(c, "name")); BlockPos q = pos(c, "pos"); p.closeContainer(); var hit = new net.minecraft.world.phys.BlockHitResult(net.minecraft.world.phys.Vec3.atCenterOf(q).add(0, .5, 0), Direction.UP, q, false);
            var r = p.gameMode.useItemOn(p, p.serverLevel(), p.getMainHandItem(), net.minecraft.world.InteractionHand.MAIN_HAND, hit);
            return say(c, p.getScoreboardName() + " uses " + p.getMainHandItem() + " on " + p.serverLevel().getBlockState(q) + " at " + q.toShortString() + ": " + r + ", window " + p.containerMenu.getClass().getSimpleName() + ", above now " + p.serverLevel().getBlockState(q.above()).getBlock()); })))));
        d.register(root);
    }

    static int join(CommandContext<CommandSourceStack> c, String name, String mode) {
        SRV = c.getSource().getServer();
        GameProfile gp = new GameProfile(UUIDUtil.createOfflinePlayerUUID(name), name);
        ClientInformation ci = ClientInformation.createDefault();
        CommonListenerCookie cookie = new CommonListenerCookie(gp, 0, ci, false, ConnectionType.NEOFORGE);
        ServerPlayer p = SRV.getPlayerList().getPlayerForLogin(gp, ci);
        Connection con = new Connection(PacketFlow.SERVERBOUND);
        EmbeddedChannel ch = new EmbeddedChannel(con);
        NetworkRegistry.configureMockConnection(con);
        FAKES.put(name, new Fake(name, con, ch));
        SRV.getPlayerList().placeNewPlayer(con, p, cookie);
        p.setGameMode(GameType.byName(mode, GameType.SURVIVAL));
        return say(c, "joined " + name + " at " + p.blockPosition().toShortString() + " " + p.gameMode.getGameModeForPlayer());
    }

    static int leave(CommandContext<CommandSourceStack> c, String name) {
        Fake f = FAKES.remove(name); ServerPlayer p = player(name);
        if (p != null) p.connection.onDisconnect(new net.minecraft.network.DisconnectionDetails(Component.literal("left")));
        if (f != null) f.ch.close();
        return say(c, "left " + name);
    }

    static String pos(BlockPos p) { return p == null ? null : p.getX() + " " + p.getY() + " " + p.getZ(); }

    static JsonObject building(IBuilding b) {
        JsonObject o = new JsonObject();
        o.addProperty("type", b.getBuildingType().getRegistryName().toString()); o.addProperty("name", b.getBuildingDisplayName()); o.addProperty("pos", pos(b.getPosition()));
        o.addProperty("level", b.getBuildingLevel()); o.addProperty("max", b.getMaxBuildingLevel()); o.addProperty("built", b.isBuilt());
        o.addProperty("pack", b.getStructurePack()); o.addProperty("path", b.getBlueprintPath()); o.addProperty("rot", String.valueOf(b.getRotationMirror()));
        o.addProperty("corner_a", pos(b.getCorners().getA())); o.addProperty("corner_b", pos(b.getCorners().getB()));
        o.addProperty("racks", b.getContainers().size()); o.addProperty("claim", b.getClaimRadius(b.getBuildingLevel()));
        if (b.getTileEntity() != null) { var t = b.getTileEntity(); o.addProperty("te_name", t.getSchematicName()); o.addProperty("te_path", t.getBlueprintPath()); o.addProperty("te_tags", t.getPositionedTags().size()); o.addProperty("te_colony", t.getColonyId()); }
        o.addProperty("parent", pos(b.getParent())); JsonArray ch = new JsonArray(); for (BlockPos q : b.getChildren()) ch.add(pos(q)); o.add("children", ch);
        JsonArray rq = new JsonArray(); for (var q : open(b)) { String t; try { t = q.getShortDisplayString().getString() + " | " + q.getState() + " | " + q.getRequest().getClass().getSimpleName(); } catch (Throwable x) { t = String.valueOf(q); } rq.add(t); } o.add("requests", rq);
        JsonArray as = new JsonArray(); for (ICitizenData q : b.getAllAssignedCitizen()) as.add(q.getId()); o.add("citizens", as);
        JsonObject mo = new JsonObject();
        for (IBuildingModule m : b.getModules(IBuildingModule.class)) {
            String k = m.getClass().getSimpleName(); if (k.isEmpty()) k = m.getClass().getName(); while (mo.has(k)) k += "'";
            JsonObject j = new JsonObject();
            for (String g : new String[]{"getRegisteredBlocks", "getMenu", "getModuleMax", "getAssignedCitizen", "getHiringMode", "getMaxExtensionCount", "getFurnaces", "getUser", "getMinimumStock"}) {
                try { Method x = null; for (Class<?> q = m.getClass(); q != null && x == null; q = q.getSuperclass()) try { x = q.getDeclaredMethod(g); } catch (NoSuchMethodException z) { }
                    if (x == null) continue; x.setAccessible(true); Object v = x.invoke(m);
                    if (v instanceof Collection<?> l) { JsonObject q = new JsonObject(); q.addProperty("n", l.size()); if (l.size() <= 12) q.addProperty("v", brief(l)); j.add(g, q); } else j.addProperty(g, String.valueOf(v));
                } catch (Throwable t) { j.addProperty(g, "error " + t); } }
            mo.add(k, j);
        }
        o.add("modules", mo); return o;
    }

    static List<com.minecolonies.api.colony.requestsystem.request.IRequest<?>> open(IBuilding b) {
        List<com.minecolonies.api.colony.requestsystem.request.IRequest<?>> out = new ArrayList<>(); Set<Object> seen = new HashSet<>();
        var m = b.getColony().getRequestManager();
        for (var l : b.getOpenRequestsByRequestableType().values()) for (var t : l) { if (!seen.add(t)) continue; var q = m.getRequestForToken(t); if (q != null) out.add(q); }
        return out;
    }

    /** what a player in creative mode does by hand: hands over everything the building's people ask for */
    static int supply(CommandContext<CommandSourceStack> c, IBuilding b) {
        int n = 0; var m = b.getColony().getRequestManager();
        for (var q : open(b)) {
            if (!(q.getRequest() instanceof com.minecolonies.api.colony.requestsystem.requestable.IDeliverable d)) continue;
            var l = q.getDisplayStacks(); if (l.isEmpty()) continue; var st = l.get(l.size() - 1).copy(); int left = d.getCount(); var who = b.getCitizenForRequest(q.getId());
            while (left > 0) { var t = st.copy(); t.setCount(Math.min(left, st.getMaxStackSize())); left -= t.getCount();
                var h = who.isPresent() && !who.get().getInventory().hasSpace() ? null : who.map(z -> (net.neoforged.neoforge.items.IItemHandler) z.getInventory()).orElse(b.getItemHandlerCap());
                if (h == null) h = b.getItemHandlerCap(); com.minecolonies.api.util.InventoryUtils.addItemStackToItemHandler(h, t); }
            st.setCount(d.getCount()); try { m.overruleRequest(q.getId(), st); n++; } catch (Throwable t) { LOG.info("supply: " + t); }
        }
        return n;
    }

    static String brief(Collection<?> l) {
        StringBuilder s = new StringBuilder(); for (Object q : l) { if (s.length() > 0) s.append("; "); s.append(q instanceof ICitizenData c ? c.getId() + " " + c.getName() : q instanceof BlockPos p ? pos(p) : String.valueOf(q)); } return s.toString();
    }

    static JsonObject citizen(ICitizenData c) {
        JsonObject o = new JsonObject();
        o.addProperty("id", c.getId()); o.addProperty("name", c.getName()); o.addProperty("child", c.isChild()); o.addProperty("female", c.isFemale());
        o.addProperty("job", c.getJob() == null ? null : c.getJob().getJobRegistryEntry().getKey().toString()); o.addProperty("job_status", String.valueOf(c.getJobStatus()));
        o.addProperty("work", c.getWorkBuilding() == null ? null : c.getWorkBuilding().getBuildingType().getRegistryName().getPath() + " " + pos(c.getWorkBuilding().getPosition()));
        o.addProperty("home", c.getHomeBuilding() == null ? null : c.getHomeBuilding().getBuildingType().getRegistryName().getPath() + " " + pos(c.getHomeBuilding().getPosition()));
        o.addProperty("saturation", Math.round(c.getSaturation() * 10) / 10.0); o.addProperty("asleep", c.isAsleep()); o.addProperty("status", c.getStatus() == null ? null : c.getStatus().getTranslationKey());
        try { o.addProperty("happiness", Math.round(c.getCitizenHappinessHandler().getHappiness(c.getColony(), c) * 100) / 100.0); } catch (Throwable t) { }
        c.getEntity().ifPresent(e -> { o.addProperty("at", pos(e.blockPosition())); o.addProperty("health", Math.round(e.getHealth() * 10) / 10.0); try { o.addProperty("ai", String.valueOf(((com.minecolonies.core.entity.citizen.EntityCitizen) e).getCitizenAI().getState())); } catch (Throwable t) { } 
            try { if (c.getJob() != null && c.getJob().getWorkerAI() != null) { Object a = c.getJob().getWorkerAI(); for (Class<?> q = a.getClass(); q != null; q = q.getSuperclass()) try { Method x = q.getDeclaredMethod("getState"); x.setAccessible(true); o.addProperty("work_ai", String.valueOf(x.invoke(a))); break; } catch (NoSuchMethodException z) { } } } catch (Throwable t) { } });
        JsonArray inv = new JsonArray(); try { var h = c.getInventory(); for (int i = 0; i < h.getSlots(); i++) { var st = h.getStackInSlot(i); if (!st.isEmpty()) inv.add(st.getCount() + " " + BuiltInRegistries.ITEM.getKey(st.getItem())); } } catch (Throwable t) { } o.add("inv", inv);
        return o;
    }

    static int list(CommandContext<CommandSourceStack> c, String file) throws IOException {
        JsonArray all = new JsonArray();
        for (IColony k : IColonyManager.getInstance().getAllColonies()) {
            JsonObject o = new JsonObject();
            o.addProperty("id", k.getID()); o.addProperty("name", k.getName()); o.addProperty("center", pos(k.getCenter())); o.addProperty("pack", k.getStructurePack()); o.addProperty("state", String.valueOf(k.getState())); o.addProperty("active", k.isActive());
            o.addProperty("day", k.getDay()); o.addProperty("owner", k.getPermissions().getOwnerName()); o.addProperty("people", k.getCitizenManager().getCurrentCitizenCount()); o.addProperty("max", k.getCitizenManager().getMaxCitizens()); o.addProperty("potential", k.getCitizenManager().getPotentialMaxCitizens());
            o.addProperty("loaded_chunks", k.getLoadedChunkCount()); o.addProperty("happiness", k.getOverallHappiness()); o.addProperty("time", c.getSource().getLevel().getDayTime());
            JsonArray bs = new JsonArray(); for (IBuilding b : k.getServerBuildingManager().getBuildings().values()) bs.add(building(b)); o.add("buildings", bs);
            JsonArray cs = new JsonArray(); for (ICitizenData d : k.getCitizenManager().getCitizens()) cs.add(citizen(d)); o.add("citizens", cs);
            JsonArray wo = new JsonArray(); for (var q : k.getWorkManager().getWorkOrders().values()) { JsonObject j = new JsonObject(); j.addProperty("id", q.getID()); j.addProperty("type", String.valueOf(q.getWorkOrderType())); j.addProperty("path", q.getStructurePath()); j.addProperty("pack", q.getStructurePack()); j.addProperty("at", pos(q.getLocation())); j.addProperty("claimed", pos(q.getClaimedBy())); j.addProperty("target", q.getTargetLevel()); wo.add(j); } o.add("orders", wo);
            all.add(o);
        }
        Files.writeString(Path.of(file), new GsonBuilder().setPrettyPrinting().create().toJson(all));
        return say(c, "list " + all.size() + " colonies -> " + file);
    }

    static int dump(CommandContext<CommandSourceStack> c, BlockPos a, BlockPos b, String file) throws IOException {
        ServerLevel l = c.getSource().getLevel(); int x0 = Math.min(a.getX(), b.getX()), y0 = Math.min(a.getY(), b.getY()), z0 = Math.min(a.getZ(), b.getZ()), x1 = Math.max(a.getX(), b.getX()), y1 = Math.max(a.getY(), b.getY()), z1 = Math.max(a.getZ(), b.getZ());
        Map<BlockState, Integer> pal = new LinkedHashMap<>(); JsonArray bl = new JsonArray(), te = new JsonArray(); BlockPos.MutableBlockPos p = new BlockPos.MutableBlockPos();
        for (int y = y0; y <= y1; y++) for (int z = z0; z <= z1; z++) for (int x = x0; x <= x1; x++) {
            BlockState st = l.getBlockState(p.set(x, y, z)); bl.add(pal.computeIfAbsent(st, q -> pal.size()));
            BlockEntity t = l.getBlockEntity(p); if (t != null) { JsonObject j = new JsonObject(); j.addProperty("at", pos(p)); j.addProperty("nbt", t.saveWithFullMetadata(l.registryAccess()).toString()); te.add(j); } }
        JsonArray pa = new JsonArray(); for (BlockState st : pal.keySet()) pa.add(name(st));
        JsonObject o = new JsonObject(); o.addProperty("box", x0 + " " + y0 + " " + z0 + " " + x1 + " " + y1 + " " + z1); o.add("palette", pa); o.add("blocks", bl); o.add("te", te);
        Files.writeString(Path.of(file), new Gson().toJson(o)); return say(c, "dump " + bl.size() + " cells -> " + file);
    }

    static String name(BlockState st) {
        StringBuilder s = new StringBuilder(BuiltInRegistries.BLOCK.getKey(st.getBlock()).toString()); TreeMap<String, String> m = new TreeMap<>();
        st.getValues().forEach((k, v) -> m.put(k.getName(), ((net.minecraft.world.level.block.state.properties.Property) k).getName((Comparable) v)));
        if (!m.isEmpty()) { s.append('['); boolean f = true; for (var e : m.entrySet()) { if (!f) s.append(','); f = false; s.append(e.getKey()).append('=').append(e.getValue()); } s.append(']'); } return s.toString();
    }

    /** map of chunk owners round a place, one letter per chunk */
    static int claim(CommandContext<CommandSourceStack> c, BlockPos a, int r) {
        ServerLevel l = c.getSource().getLevel(); int cx = a.getX() >> 4, cz = a.getZ() >> 4, own = 0; StringBuilder s = new StringBuilder();
        for (int z = cz - r; z <= cz + r; z++) { s.append("\n"); for (int x = cx - r; x <= cx + r; x++) { var d = IColonyManager.getInstance().getClaimData(l.dimension(), new net.minecraft.world.level.ChunkPos(x, z)); int o = d == null ? 0 : d.getOwningColony(); if (o != 0) own++; s.append(x == cx && z == cz ? (o == 0 ? 'o' : 'X') : o == 0 ? '.' : '#'); } }
        return say(c, "claimed chunks in range " + own + s);
    }
}
