package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.minecolonies.api.IMinecoloniesAPI;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.colony.buildingextensions.IBuildingExtension;
import com.minecolonies.api.colony.requestsystem.request.IRequest;
import com.minecolonies.api.eventbus.events.colony.ColonyCreatedModEvent;
import com.minecolonies.api.research.IGlobalResearch;
import com.minecolonies.api.research.IGlobalResearchTree;
import com.minecolonies.api.research.ILocalResearch;
import com.minecolonies.api.research.ILocalResearchTree;
import com.minecolonies.api.entity.citizen.AbstractEntityCitizen;
import com.minecolonies.core.colony.buildingextensions.FarmField;
import com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate;
import com.minecolonies.core.tileentities.TileEntityColonyBuilding;
import com.minecolonies.core.tileentities.TileEntityRack;
import com.mojang.authlib.GameProfile;
import com.mojang.brigadier.context.CommandContext;
import io.netty.channel.embedded.EmbeddedChannel;
import java.lang.reflect.Field;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.Connection;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.PacketFlow;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.network.CommonListenerCookie;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.neoforged.neoforge.items.IItemHandler;
import net.neoforged.neoforge.network.registration.NetworkRegistry;

/** The living town: a stand-in online player, founding, research, goods, colonist report and a path watcher. */
final class TownCmds {
    private static ServerPlayer player;
    private static EmbeddedChannel channel;
    private static Field chatField;

    private TownCmds() {
    }

    // ------------------------------------------------------------------ player

    /** lab player <name> x y z: a real (not NeoForge-fake) creative operator who is online, floats and never leaves. */
    static String player(CommandContext<CommandSourceStack> c) {
        MinecraftServer server = c.getSource().getServer();
        ServerLevel level = c.getSource().getLevel();
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        String name = LabCommands.s(c, "name");
        String how = "moved";
        level.getChunkAt(pos);
        if (player == null || player.hasDisconnected() || !player.getGameProfile().getName().equals(name)) {
            UUID id = UUID.nameUUIDFromBytes(("OfflinePlayer:" + name).getBytes(StandardCharsets.UTF_8));
            GameProfile profile = new GameProfile(id, name);
            CommonListenerCookie cookie = CommonListenerCookie.createInitial(profile, false);
            ServerPlayer p = new ServerPlayer(server, level, profile, cookie.clientInformation());
            Connection connection = new Connection(PacketFlow.SERVERBOUND);
            channel = new EmbeddedChannel(connection);
            NetworkRegistry.configureMockConnection(connection);
            server.getPlayerList().op(profile);
            server.getPlayerList().placeNewPlayer(connection, p, cookie);
            player = p;
            how = "joined";
        }
        player.setGameMode(GameType.CREATIVE);
        player.getAbilities().flying = true;
        player.setNoGravity(true);
        player.teleportTo(level, pos.getX() + 0.5, pos.getY(), pos.getZ() + 0.5, 0F, 0F);
        return how + " name=" + name + " uuid=" + player.getUUID() + " pos=" + Util.posStr(player.blockPosition()) + " online=" + server.getPlayerList().getPlayerCount();
    }

    static void tick(MinecraftServer server) {
        if (player != null) {
            if (player.hasDisconnected() || player.isRemoved()) {
                Util.LOG.error("lab player is gone: removed={} disconnected={}", player.isRemoved(), player.hasDisconnected());
                player = null;
                channel = null;
            } else {
                player.doTick();
                channel.releaseOutbound();
            }
        }
        Watch.tick(server);
    }

    static void stop() {
        player = null;
        channel = null;
        Watch.running = false;
    }

    private static ServerPlayer needPlayer() {
        if (player == null) {
            throw new Util.LabFail("no lab player online: run 'lab player <name> x y z' first");
        }
        return player;
    }

    private static IColony colony(CommandContext<CommandSourceStack> c) {
        List<IColony> all = IColonyManager.getInstance().getAllColonies();
        if (all.size() != 1) {
            throw new Util.LabFail(all.size() + " colonies, this command wants exactly one");
        }
        return all.get(0);
    }

    // ------------------------------------------------------------------ founding, research, goods

    /** lab found x y z: what the "found colony" button of the town hall window sends (CreateColonyMessage.onExecute). */
    static String found(CommandContext<CommandSourceStack> c) {
        ServerPlayer p = needPlayer();
        ServerLevel world = c.getSource().getLevel();
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        if (!(world.getBlockEntity(pos) instanceof TileEntityColonyBuilding hut)) {
            throw new Util.LabFail("no hut block entity at " + Util.posStr(pos) + ", block is " + Util.stateStr(world.getBlockState(pos)));
        }
        if (IColonyManager.getInstance().getIColonyByOwner(world, p) != null) {
            throw new Util.LabFail("player already owns a colony");
        }
        String pack = hut.getStructurePack() == null ? "none" : hut.getStructurePack().getName();
        String path = hut.getBlueprintPath();
        IColony colony = IColonyManager.getInstance().createColony(world, pos, p, "Test Base", pack);
        IBuilding b = colony.getServerBuildingManager().addNewBuilding(hut, world);
        IMinecoloniesAPI.getInstance().getEventBus().post(new ColonyCreatedModEvent(colony));
        return "colony=" + colony.getID() + " pack=\"" + pack + "\" path=" + path + " building=" + (b == null ? "none" : b.getBuildingType().getRegistryName() + " level=" + b.getBuildingLevel());
    }

    /** lab research: finishes every research of every branch, so all jobs and the 250 colonist cap are open. */
    static String research(CommandContext<CommandSourceStack> c) {
        IColony colony = colony(c);
        IGlobalResearchTree global = IGlobalResearchTree.getInstance();
        ILocalResearchTree tree = colony.getResearchManager().getResearchTree();
        int done = 0;
        for (ResourceLocation branch : global.getBranches()) {
            List<ResourceLocation> todo = new ArrayList<>(global.getPrimaryResearch(branch));
            for (int i = 0; i < todo.size(); i++) {
                IGlobalResearch r = global.getResearch(branch, todo.get(i));
                if (r == null) {
                    continue;
                }
                for (ResourceLocation child : r.getChildren()) {
                    if (!todo.contains(child)) {
                        todo.add(child);
                    }
                }
                if (tree.getResearch(branch, r.getId()) == null) {
                    r.startResearch(tree);
                }
                ILocalResearch l = tree.getResearch(branch, r.getId());
                if (l != null && !tree.hasCompletedResearch(r.getId())) {
                    l.setProgress(global.getBranchData(branch).getBaseTime(r.getDepth()));
                    if (l.research(colony.getResearchManager().getResearchEffects(), tree)) {
                        done++;
                    }
                }
            }
        }
        colony.getResearchManager().markDirty();
        colony.getCitizenManager().calculateMaxCitizens();
        return "finished=" + done + " max_citizens=" + colony.getCitizenManager().getMaxCitizens();
    }

    /** lab stock x y z <file>: puts goods ("item count" per line) into the racks of the building at the position. */
    static String stock(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        IBuilding b = IColonyManager.getInstance().getBuilding(world, pos);
        if (b == null) {
            throw new Util.LabFail("no building at " + Util.posStr(pos));
        }
        List<IItemHandler> racks = new ArrayList<>();
        for (BlockPos p : b.getContainers()) {
            if (world.getBlockEntity(p) instanceof TileEntityRack r) {
                racks.add(r.getInventory());
            }
        }
        int put = 0;
        int left = 0;
        int unknown = 0;
        int at = 0;
        for (String line : Files.readAllLines(Path.of(LabCommands.s(c, "file")))) {
            String[] f = line.trim().split("\\s+");
            if (f.length < 2) {
                continue;
            }
            ResourceLocation id = ResourceLocation.parse(f[0]);
            if (!BuiltInRegistries.ITEM.containsKey(id)) {
                unknown++;
                Util.LOG.warn("lab stock: no such item {}", id);
                continue;
            }
            Item item = BuiltInRegistries.ITEM.get(id);
            int count = Integer.parseInt(f[1]);
            while (count > 0) {
                ItemStack s = new ItemStack(item, Math.min(count, item.getDefaultMaxStackSize()));
                count -= s.getCount();
                int size = s.getCount();
                for (int i = 0; i < racks.size() && !s.isEmpty(); i++) {
                    IItemHandler h = racks.get((at + i) % racks.size());
                    for (int slot = 0; slot < h.getSlots() && !s.isEmpty(); slot++) {
                        s = h.insertItem(slot, s, false);
                    }
                }
                at++;
                put += size - s.getCount();
                left += s.getCount();
            }
        }
        return "building=" + b.getBuildingType().getRegistryName() + " racks=" + racks.size() + " put=" + put + " no_room=" + left + " unknown_items=" + unknown;
    }

    /** lab seeds <item>...: gives every farm field without a seed one of the listed seeds in turn. */
    static String seeds(CommandContext<CommandSourceStack> c) {
        String[] ids = LabCommands.s(c, "items").trim().split("\\s+");
        int n = 0;
        int all = 0;
        IColony colony = colony(c);
        for (IBuildingExtension e : colony.getServerBuildingManager().getBuildingExtensions(x -> true)) {
            all++;
            if (e instanceof FarmField f) {
                f.setSeed(new ItemStack(BuiltInRegistries.ITEM.get(ResourceLocation.parse(ids[n % ids.length]))));
                n++;
            }
        }
        colony.getServerBuildingManager().markBuildingExtensionsDirty();
        return "fields=" + all + " farm_fields_seeded=" + n;
    }

    /** lab paths: /structurize paste stores hut paths without ".blueprint"; the build tool and the builder store them with it. */
    static String paths(CommandContext<CommandSourceStack> c) {
        int n = 0;
        for (IBuilding b : colony(c).getServerBuildingManager().getBuildings().values()) {
            String p = b.getBlueprintPath();
            if (p != null && !p.isEmpty() && !p.endsWith(".blueprint")) {
                b.setBlueprintPath(p + ".blueprint");
                n++;
            }
        }
        return "paths_corrected=" + n;
    }

    /** lab children <n>: turns n colonists without a job into children, for the school. */
    static String children(CommandContext<CommandSourceStack> c) {
        int want = LabCommands.i(c, "n");
        int n = 0;
        for (ICitizenData cd : colony(c).getCitizenManager().getCitizens()) {
            if (n < want && cd.getJob() == null && !cd.isChild()) {
                cd.setIsChild(true);
                cd.getEntity().ifPresent(e -> e.setIsChild(true));
                n++;
            }
        }
        return "children=" + n;
    }

    // ------------------------------------------------------------------ colonist report

    static String people(CommandContext<CommandSourceStack> c) throws Exception {
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        IColony colony = colony(c);
        ServerLevel world = (ServerLevel) colony.getWorld();
        JsonObject root = new JsonObject();
        root.addProperty("day_time", world.getDayTime());
        root.addProperty("colony_day", colony.getDay());
        root.addProperty("state", String.valueOf(colony.getState()));
        root.addProperty("close_subscribers", colony.getPackageManager().getCloseSubscribers().size());
        root.addProperty("important_players", colony.getPackageManager().getImportantColonyPlayers().size());
        root.addProperty("happiness", colony.getOverallHappiness());
        root.addProperty("max_citizens", colony.getCitizenManager().getMaxCitizens());
        JsonArray a = new JsonArray();
        int asleep = 0;
        int homeless = 0;
        int jobless = 0;
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            JsonObject o = new JsonObject();
            o.addProperty("id", cd.getId());
            o.addProperty("name", cd.getName());
            o.addProperty("child", cd.isChild());
            o.addProperty("job", cd.getJob() == null ? null : cd.getJob().getJobRegistryEntry().getKey().getPath());
            o.add("home", place(cd.getHomeBuilding()));
            o.add("work", place(cd.getWorkBuilding()));
            o.addProperty("status", cd.getStatus() == null ? null : cd.getStatus().getTranslationKey());
            o.addProperty("job_status", String.valueOf(cd.getJobStatus()));
            o.addProperty("saturation", cd.getSaturation());
            o.addProperty("happiness", cd.getCitizenHappinessHandler().getHappiness(colony, cd));
            o.addProperty("asleep", cd.isAsleep());
            o.addProperty("sick", cd.getCitizenDiseaseHandler().isSick());
            if (cd.isAsleep()) {
                asleep++;
            }
            if (cd.getHomeBuilding() == null) {
                homeless++;
            }
            if (cd.getJob() == null && !cd.isChild()) {
                jobless++;
            }
            try {
                if (cd.getJob() != null && cd.getJob().getWorkerAI() instanceof com.minecolonies.core.entity.ai.workers.AbstractAISkeleton<?> ai) {
                    o.addProperty("ai", String.valueOf(ai.getState()));
                }
            } catch (Throwable t) {
                o.addProperty("ai", "?" + t);
            }
            cd.getEntity().ifPresent(e -> entity(o, e));
            JsonArray talk = new JsonArray();
            for (Object id : chat(cd).keySet()) {
                talk.add(((Component) id).getString());
            }
            o.add("says", talk);
            JsonArray wants = new JsonArray();
            if (cd.getWorkBuilding() != null) {
                for (IRequest<?> r : cd.getWorkBuilding().getOpenRequests(cd.getId())) {
                    wants.add(r.getState() + " " + r.getShortDisplayString().getString());
                }
            }
            o.add("wants", wants);
            a.add(o);
        }
        root.add("citizens", a);
        JsonArray buildings = new JsonArray();
        for (IBuilding b : colony.getServerBuildingManager().getBuildings().values()) {
            JsonObject o = new JsonObject();
            o.add("at", place(b));
            o.addProperty("assigned", b.getAllAssignedCitizen().size());
            JsonObject done = new JsonObject();
            for (com.minecolonies.core.colony.buildings.modules.BuildingStatisticsModule m : b.getModules(com.minecolonies.core.colony.buildings.modules.BuildingStatisticsModule.class)) {
                for (String t : m.getBuildingStatisticsManager().getStatTypes()) {
                    done.addProperty(t, m.getBuildingStatisticsManager().getStatTotal(t));
                }
            }
            o.add("done", done);
            JsonArray wants = new JsonArray();
            for (IRequest<?> r : b.getOpenRequests(-1)) {
                wants.add(r.getState() + " " + r.getShortDisplayString().getString());
            }
            o.add("wants", wants);
            buildings.add(o);
        }
        root.add("buildings", buildings);
        JsonObject stats = new JsonObject();
        for (String t : colony.getStatisticsManager().getStatTypes()) {
            stats.addProperty(t, colony.getStatisticsManager().getStatTotal(t));
        }
        root.add("stats", stats);
        Util.writeJson(out, root);
        return "citizens=" + a.size() + " asleep=" + asleep + " homeless=" + homeless + " jobless=" + jobless + " buildings=" + buildings.size() + " state=" + colony.getState()
            + " watching=" + colony.getPackageManager().getCloseSubscribers().size() + " out=" + out;
    }

    private static void entity(JsonObject o, AbstractEntityCitizen e) {
        o.add("pos", Util.pos(e.blockPosition()));
        o.addProperty("health", e.getHealth());
        o.addProperty("sitting", e.isPassenger());
        if (e.getNavigation() instanceof MinecoloniesAdvancedPathNavigate n) {
            o.addProperty("stuck", n.getStuckHandler().getStuckLevel());
            o.add("going_to", n.getSafeDestination() == null || n.getSafeDestination().equals(BlockPos.ZERO) ? JsonNull.INSTANCE : Util.pos(n.getSafeDestination()));
        }
    }

    private static com.google.gson.JsonElement place(IBuilding b) {
        if (b == null) {
            return JsonNull.INSTANCE;
        }
        JsonArray a = Util.pos(b.getPosition());
        a.add(b.getBuildingType().getRegistryName().getPath());
        a.add(b.getBuildingLevel());
        return a;
    }

    private static Map<?, ?> chat(ICitizenData cd) {
        try {
            if (chatField == null) {
                for (Class<?> k = cd.getClass(); k != null; k = k.getSuperclass()) {
                    try {
                        chatField = k.getDeclaredField("citizenChatOptions");
                        chatField.setAccessible(true);
                        break;
                    } catch (NoSuchFieldException next) {
                        // in the parent class
                    }
                }
            }
            return (Map<?, ?>) chatField.get(cd);
        } catch (Throwable t) {
            return Map.of();
        }
    }

    // ------------------------------------------------------------------ watcher

    /** Every 10 ticks: where colonists get stuck, sit and sleep, who falls or dies, which buildings are visited. */
    static final class Watch {
        static boolean running;
        static int samples;
        static final Map<String, JsonObject> STUCK = new TreeMap<>();
        static final Map<Integer, Integer> LAST_LEVEL = new HashMap<>();
        static final Map<String, Set<Integer>> SEATS = new TreeMap<>();
        static final Map<String, Set<Integer>> BEDS = new TreeMap<>();
        static final Map<BlockPos, Set<Integer>> VISITS = new HashMap<>();
        static final Map<Integer, Float> HEALTH = new HashMap<>();
        static final Map<Integer, BlockPos> POS = new HashMap<>();
        static final JsonArray HURT = new JsonArray();
        static final Map<Integer, Map<String, Integer>> STATUS = new TreeMap<>();
        static final Map<String, Integer> FREE = new TreeMap<>();
        static final Set<Integer> FREE_PEOPLE = new HashSet<>();
        static final Map<Integer, Integer> MOVED = new HashMap<>();
        static int jumps;
        static final JsonArray TELEPORTS = new JsonArray();

        static String command(CommandContext<CommandSourceStack> c) throws Exception {
            String mode = LabCommands.s(c, "mode");
            if (mode.equals("start")) {
                STUCK.clear();
                LAST_LEVEL.clear();
                SEATS.clear();
                BEDS.clear();
                VISITS.clear();
                HEALTH.clear();
                POS.clear();
                STATUS.clear();
                FREE.clear();
                FREE_PEOPLE.clear();
                MOVED.clear();
                while (HURT.size() > 0) {
                    HURT.remove(0);
                }
                while (TELEPORTS.size() > 0) {
                    TELEPORTS.remove(0);
                }
                samples = 0;
                running = true;
                return "watching";
            }
            if (mode.equals("stop")) {
                running = false;
                return "stopped samples=" + samples;
            }
            throw new Util.LabFail("mode is start or stop");
        }

        static String report(CommandContext<CommandSourceStack> c) throws Exception {
            Path out = Util.outPath(LabCommands.s(c, "outfile"));
            JsonObject root = new JsonObject();
            root.addProperty("samples", samples);
            JsonArray stuck = new JsonArray();
            STUCK.values().forEach(stuck::add);
            root.add("stuck", stuck);
            root.add("seats", sets(SEATS));
            root.add("beds", sets(BEDS));
            JsonObject v = new JsonObject();
            IColony colony = colony(c);
            VISITS.forEach((p, s) -> {
                IBuilding b = colony.getServerBuildingManager().getBuilding(p);
                v.addProperty(Util.posStr(p) + " " + (b == null ? "?" : b.getBuildingType().getRegistryName().getPath()), s.size());
            });
            root.add("visitors", v);
            root.add("hurt", HURT);
            root.add("teleports", TELEPORTS);
            JsonObject st = new JsonObject();
            STATUS.forEach((id, m) -> {
                JsonObject o = new JsonObject();
                m.forEach(o::addProperty);
                o.addProperty("blocks_walked", MOVED.getOrDefault(id, 0));
                st.add(String.valueOf(id), o);
            });
            root.add("states", st);
            JsonObject free = new JsonObject();
            FREE.forEach(free::addProperty);
            free.addProperty("different people", FREE_PEOPLE.size());
            root.add("free_time", free);
            Util.writeJson(out, root);
            return "samples=" + samples + " stuck_places=" + STUCK.size() + " seats_used=" + SEATS.size() + " beds_used=" + BEDS.size() + " hurt=" + HURT.size() + " teleports=" + TELEPORTS.size() + " out=" + out;
        }

        private static JsonObject sets(Map<String, Set<Integer>> m) {
            JsonObject o = new JsonObject();
            m.forEach((k, s) -> o.addProperty(k, s.size()));
            return o;
        }

        static void tick(MinecraftServer server) {
            if (!running || server.getTickCount() % 10 != 0) {
                return;
            }
            samples++;
            for (IColony colony : IColonyManager.getInstance().getAllColonies()) {
                for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
                    AbstractEntityCitizen e = cd.getEntity().orElse(null);
                    if (e == null) {
                        continue;
                    }
                    int id = cd.getId();
                    String job = cd.getJob() == null ? "none" : cd.getJob().getJobRegistryEntry().getKey().getPath();
                    BlockPos p = e.blockPosition();
                    BlockPos old = POS.put(id, p);
                    if (old != null && !old.equals(p)) {
                        double d = Math.sqrt(old.distSqr(p));
                        MOVED.merge(id, (int) Math.round(d), Integer::sum);
                        if (d > 8) {
                            JsonObject t = new JsonObject();
                            t.addProperty("id", id);
                            t.addProperty("job", job);
                            t.add("from", Util.pos(old));
                            t.add("to", Util.pos(p));
                            t.addProperty("day_time", colony.getWorld().getDayTime());
                            t.addProperty("stuck_before", LAST_LEVEL.getOrDefault(id, -5));
                            TELEPORTS.add(t);
                        }
                    }
                    Float h = HEALTH.put(id, e.getHealth());
                    if (h != null && e.getHealth() < h - 0.4F) {
                        JsonObject o = new JsonObject();
                        o.addProperty("id", id);
                        o.addProperty("job", job);
                        o.add("pos", Util.pos(p));
                        o.addProperty("lost", h - e.getHealth());
                        o.addProperty("source", e.getLastDamageSource() == null ? "none (hunger or old)" : e.getLastDamageSource().getMsgId());
                        HURT.add(o);
                    }
                    if (e.isPassenger()) {
                        SEATS.computeIfAbsent(Util.posStr(p), k -> new HashSet<>()).add(id);
                    }
                    if (cd.isAsleep()) {
                        BEDS.computeIfAbsent(Util.posStr(p), k -> new HashSet<>()).add(id);
                    }
                    String ai = "none";
                    try {
                        ai = cd.isAsleep() ? "asleep" : e.isPassenger() ? "sitting" : cd.getJob() != null && cd.getJob().getWorkerAI() instanceof com.minecolonies.core.entity.ai.workers.AbstractAISkeleton<?> w ? String.valueOf(w.getState()) : "no job";
                    } catch (Throwable t) {
                        ai = "?";
                    }
                    STATUS.computeIfAbsent(id, k -> new TreeMap<>()).merge(ai, 1, Integer::sum);
                    // free time: what the citizen's own AI does in it (GO_TO_LEISURE_SITE, WANDER_AT_LEISURE_SITE, READ_A_BOOK), and in how many samples he had any
                    FREE.merge(cd.getLeisureTime() > 0 ? "has free time" : "has none", 1, Integer::sum);
                    if (e instanceof com.minecolonies.core.entity.citizen.EntityCitizen own) {
                        String does = String.valueOf(own.getCitizenAI().getState());
                        if (does.contains("LEISURE") || does.contains("READ")) {
                            FREE.merge(does + (e.isPassenger() ? ", sitting" : ""), 1, Integer::sum);
                            FREE_PEOPLE.add(id);
                        }
                    }
                    if (samples % 4 == 0) {
                        for (IBuilding b : colony.getServerBuildingManager().getBuildings().values()) {
                            if (b.isInBuilding(p)) {
                                VISITS.computeIfAbsent(b.getPosition(), k -> new HashSet<>()).add(id);
                            }
                        }
                    }
                    if (e.getNavigation() instanceof MinecoloniesAdvancedPathNavigate n) {
                        int level = n.getStuckHandler().getStuckLevel();
                        int before = LAST_LEVEL.getOrDefault(id, -5);
                        LAST_LEVEL.put(id, level);
                        if (level >= 1 && level > before) {
                            BlockPos to = n.getSafeDestination();
                            String key = Util.posStr(p) + ">" + (to == null ? "?" : Util.posStr(to));
                            JsonObject o = STUCK.computeIfAbsent(key, k -> {
                                JsonObject q = new JsonObject();
                                q.add("pos", Util.pos(p));
                                q.add("to", to == null ? JsonNull.INSTANCE : Util.pos(to));
                                q.addProperty("times", 0);
                                q.addProperty("max_level", 0);
                                q.addProperty("jobs", "");
                                return q;
                            });
                            o.addProperty("times", o.get("times").getAsInt() + 1);
                            o.addProperty("max_level", Math.max(o.get("max_level").getAsInt(), level));
                            String jobs = o.get("jobs").getAsString();
                            if (!(" " + jobs + " ").contains(" " + job + " ")) {
                                o.addProperty("jobs", (jobs + " " + job).trim());
                            }
                            o.addProperty("last_day_time", colony.getWorld().getDayTime());
                        }
                    }
                }
            }
        }
    }
}
