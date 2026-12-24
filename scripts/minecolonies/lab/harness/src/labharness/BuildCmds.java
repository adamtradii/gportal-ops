package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonNull;
import com.google.gson.JsonObject;
import com.ldtteam.structurize.api.RotationMirror;
import com.ldtteam.structurize.blueprints.v1.Blueprint;
import com.minecolonies.api.blocks.AbstractBlockHut;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.IMinecoloniesAPI;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.colony.buildings.registry.BuildingEntry;
import com.minecolonies.api.colony.requestsystem.manager.IRequestManager;
import com.minecolonies.api.colony.requestsystem.request.IRequest;
import com.minecolonies.api.colony.requestsystem.request.RequestState;
import com.minecolonies.api.colony.requestsystem.requestable.IDeliverable;
import com.minecolonies.api.colony.requestsystem.token.IToken;
import com.minecolonies.api.colony.workorders.IServerWorkOrder;
import com.minecolonies.api.colony.workorders.WorkOrderType;
import com.minecolonies.api.eventbus.events.colony.ColonyCreatedModEvent;
import com.minecolonies.api.entity.citizen.AbstractEntityCitizen;
import com.minecolonies.api.entity.citizen.Skill;
import com.minecolonies.api.research.IGlobalResearchTree;
import com.minecolonies.api.util.InventoryUtils;
import com.minecolonies.core.blocks.BlockPlantationField;
import com.minecolonies.core.blocks.huts.BlockHutTownHall;
import com.minecolonies.core.colony.buildings.AbstractBuilding;
import com.minecolonies.core.colony.buildings.modules.BuildingResourcesModule;
import com.minecolonies.core.colony.buildings.modules.MinerLevelManagementModule;
import com.minecolonies.core.colony.buildings.modules.QuarryModule;
import com.minecolonies.core.colony.buildings.modules.WorkerBuildingModule;
import com.minecolonies.core.colony.buildings.utils.BuildingBuilderResource;
import com.minecolonies.core.colony.buildings.workerbuildings.BuildingMiner;
import com.minecolonies.core.colony.jobs.AbstractJob;
import com.minecolonies.core.colony.jobs.JobQuarrier;
import com.minecolonies.core.colony.requestsystem.management.IStandardRequestManager;
import com.minecolonies.core.colony.requestsystem.requesters.BuildingBasedRequester;
import com.minecolonies.core.colony.workorders.WorkOrderDecoration;
import com.minecolonies.core.colony.workorders.WorkOrderPlantationField;
import com.minecolonies.core.entity.ai.workers.AbstractAISkeleton;
import com.minecolonies.core.entity.ai.workers.AbstractEntityAIStructure;
import com.minecolonies.core.entity.ai.workers.util.MineNode;
import com.minecolonies.core.entity.ai.workers.util.MinerLevel;
import com.minecolonies.core.entity.citizen.EntityCitizen;
import com.minecolonies.core.entity.pathfinding.navigation.EntityNavigationUtils;
import com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate;
import com.minecolonies.core.entity.pathfinding.pathjobs.PathJobMoveToLocation;
import com.minecolonies.core.placementhandlers.main.SurvivalHandler;
import com.minecolonies.core.research.GlobalResearchEffect;
import com.minecolonies.core.tileentities.TileEntityColonyBuilding;
import com.mojang.authlib.GameProfile;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ClientInformation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.common.util.FakePlayer;

/**
 * A colony that lives without a client: lab activate, creative, citizens, hire, build, upgrade, repair, waitlevel, status, watch.
 *
 * MineColonies runs a colony (citizens, requests, work orders) only while a real player is near, and refuses NeoForge fake
 * players for that. LabPlayer is a plain ServerPlayer with the silent connection of a fake player: it stands at the town hall,
 * is not in the player list, loads no chunks and receives nothing.
 */
final class BuildCmds {
    static final class LabPlayer extends ServerPlayer {
        LabPlayer(MinecraftServer server, ServerLevel level, GameProfile profile, FakePlayer silent) {
            super(server, level, profile, ClientInformation.createDefault());
            this.connection = silent.connection;
        }
    }

    private static final class Asked {
        String what;
        String kind;
        int count;
        BlockPos by;
        String state;
        int given;
        int firstTick;
        int lastTick;
        List<String> stacks = new ArrayList<>();
    }

    private static final class Active {
        int id;
        ServerLevel level;
        LabPlayer player;
        int since;
        final Map<IToken<?>, Asked> asked = new LinkedHashMap<>();
        final JsonArray damage = new JsonArray();
        final Map<String, Integer> full = new TreeMap<>();
        final Map<Integer, Vec3> where = new HashMap<>();
        final JsonArray jumps = new JsonArray();
        final Map<Integer, Still> still = new HashMap<>();
        final JsonArray stuck = new JsonArray();
        /** the last TRAIL ticks of every citizen: tick, x, y, z */
        final Map<Integer, java.util.ArrayDeque<double[]>> trail = new HashMap<>();
        int cured;
    }

    private static final int TRAIL = 300;

    /** A part of the world that gets random ticks as if a player stood near it ("lab grow"). */
    private record Grow(ServerLevel level, BlockPos min, BlockPos max, int speed) {
    }

    private static final Map<String, Grow> GROW = new LinkedHashMap<>();

    /** A citizen that has a path to walk but does not get away from one place. */
    private static final class Still {
        Vec3 at;
        int since;
        JsonObject rec;
    }

    private static final int STILL_TICKS = 200;

    private static final class Watch {
        String sub;
        Active active;
        Path out;
        int start;
        int ticks;
        final Map<Integer, JsonObject> who = new TreeMap<>();
        final Map<Integer, Map<String, Integer>> states = new HashMap<>();
        final Map<Integer, Map<String, Integer>> aiStates = new HashMap<>();
        final Map<Integer, Map<BlockPos, Integer>> places = new HashMap<>();
        final Map<Integer, Map<String, Integer>> status = new HashMap<>();
        final Map<Integer, Map<String, Integer>> held = new HashMap<>();
        final Map<String, Integer> entities = new TreeMap<>();
    }

    private static final Map<Integer, Active> ACTIVE = new LinkedHashMap<>();
    private static final List<Watch> WATCHES = new ArrayList<>();

    private BuildCmds() {
    }

    // ------------------------------------------------------------------ helpers

    static IColony colony(CommandContext<CommandSourceStack> c) {
        int id = LabCommands.i(c, "id");
        IColony colony = IColonyManager.getInstance().getColonyByWorld(id, c.getSource().getLevel());
        if (colony == null) {
            throw new Util.LabFail("no colony " + id);
        }
        return colony;
    }

    private static Active active(IColony colony) {
        Active a = ACTIVE.get(colony.getID());
        if (a == null) {
            throw new Util.LabFail("colony " + colony.getID() + " is not active: run 'lab activate " + colony.getID() + " on' first");
        }
        return a;
    }

    private static IBuilding buildingAt(CommandContext<CommandSourceStack> c) {
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        ServerLevel world = c.getSource().getLevel();
        world.getChunkAt(pos);
        IBuilding b = IColonyManager.getInstance().getBuilding(world, pos);
        if (b == null) {
            throw new Util.LabFail("no building registered at " + Util.posStr(pos));
        }
        return b;
    }

    private static IServerWorkOrder orderAt(IColony colony, BlockPos pos) {
        for (IServerWorkOrder wo : colony.getWorkManager().getWorkOrders().values()) {
            if (wo.getLocation().equals(pos)) {
                return wo;
            }
        }
        return null;
    }

    private static String orderText(IServerWorkOrder wo) {
        return "work_order=" + wo.getID() + " type=" + wo.getWorkOrderType() + " path=" + wo.getStructurePath() + " target_level=" + wo.getTargetLevel()
            + " claimed_by=" + (wo.getClaimedBy() == null || wo.getClaimedBy().equals(BlockPos.ZERO) ? "nobody" : Util.posStr(wo.getClaimedBy()));
    }

    /** Keeps the whole area of the colony's buildings loaded and ticking (entities too: forced chunks are entity ticking). */
    private static int forceArea(IColony colony, ServerLevel level) {
        BlockPos c = colony.getCenter();
        int minX = c.getX(), maxX = c.getX(), minZ = c.getZ(), maxZ = c.getZ();
        for (IBuilding b : colony.getServerBuildingManager().getBuildings().values()) {
            minX = Math.min(minX, b.getCorners().getA().getX());
            minZ = Math.min(minZ, b.getCorners().getA().getZ());
            maxX = Math.max(maxX, b.getCorners().getB().getX());
            maxZ = Math.max(maxZ, b.getCorners().getB().getZ());
        }
        return Util.forceChunks(level, new BlockPos(minX, 0, minZ), new BlockPos(maxX, 0, maxZ), 2).size();
    }

    // ------------------------------------------------------------------ commands

    /** lab activate <colony id> <on|off> */
    static String activate(CommandContext<CommandSourceStack> c) {
        IColony colony = colony(c);
        ServerLevel level = (ServerLevel) colony.getWorld();
        String mode = LabCommands.s(c, "mode");
        Active a = ACTIVE.get(colony.getID());
        if (mode.equals("off")) {
            if (a != null) {
                colony.getPackageManager().removeCloseSubscriber(a.player);
                ACTIVE.remove(colony.getID());
            }
            return "id=" + colony.getID() + " active=false";
        }
        if (!mode.equals("on")) {
            throw new Util.LabFail("mode is on or off");
        }
        if (a == null) {
            a = new Active();
            a.id = colony.getID();
            a.level = level;
            a.since = level.getServer().getTickCount();
            String name = colony.getPermissions().getOwnerName();
            FakePlayer silent = Util.owner(level, name);
            a.player = new LabPlayer(level.getServer(), level, silent.getGameProfile(), silent);
            a.player.gameMode.changeGameModeForPlayer(GameType.SURVIVAL);
            ACTIVE.put(a.id, a);
        }
        IBuilding th = colony.getServerBuildingManager().getTownHall();
        BlockPos p = th == null ? colony.getCenter() : th.getPosition();
        a.player.setPos(p.getX() + 0.5, p.getY() + 1, p.getZ() + 0.5);
        int forced = forceArea(colony, level);
        colony.getPackageManager().addCloseSubscriber(a.player);
        return "id=" + a.id + " active=true owner=" + a.player.getGameProfile().getName() + " rank=" + colony.getPermissions().getRank(a.player).getName()
            + " chunks_forced_now=" + forced + " citizens=" + colony.getCitizenManager().getCitizens().size() + " state=" + colony.getState();
    }

    /** lab creative <on|off>: the mod's own switch requestSystem.creativeresolve ("player" requests are filled out of thin air). */
    static String creative(CommandContext<CommandSourceStack> c) {
        String mode = LabCommands.s(c, "mode");
        PlaceCmds.serverConfig().creativeResolve.set(mode.equals("on"));
        return "creativeresolve=" + PlaceCmds.serverConfig().creativeResolve.get();
    }

    /** lab citizens <colony id> <n>: spawns citizens at the town hall until there are n. */
    static String citizens(CommandContext<CommandSourceStack> c) {
        IColony colony = colony(c);
        int n = LabCommands.i(c, "n");
        IBuilding th = colony.getServerBuildingManager().getTownHall();
        BlockPos p = th == null ? colony.getCenter() : th.getPosition();
        int before = colony.getCitizenManager().getCitizens().size();
        for (int i = before; i < n; i++) {
            colony.getCitizenManager().spawnOrCreateCivilian(null, colony.getWorld(), List.of(p), true);
        }
        int loaded = 0;
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            if (cd.getEntity().isPresent()) {
                loaded++;
            }
        }
        return "id=" + colony.getID() + " before=" + before + " now=" + colony.getCitizenManager().getCitizens().size() + " with_entity=" + loaded;
    }

    /** lab skills <colony id> <level>: sets every skill of every citizen (a new citizen has 1 to 10; the level only makes them faster). */
    static String skills(CommandContext<CommandSourceStack> c) {
        IColony colony = colony(c);
        int level = LabCommands.i(c, "skill");
        int n = 0;
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            for (Skill s : Skill.values()) {
                cd.getCitizenSkillHandler().incrementLevel(s, level - cd.getCitizenSkillHandler().getLevel(s));
            }
            n++;
        }
        return "id=" + colony.getID() + " citizens=" + n + " level=" + level;
    }

    /** lab research <colony id>: the colony has done the research that unlocks each hut (barracks, plantation, archery ...). */
    static String research(CommandContext<CommandSourceStack> c) {
        IColony colony = colony(c);
        IGlobalResearchTree tree = IGlobalResearchTree.getInstance();
        List<String> done = new ArrayList<>();
        for (BuildingEntry e : IMinecoloniesAPI.getInstance().getBuildingRegistry()) {
            ResourceLocation id = colony.getResearchManager().getResearchEffectIdFrom(e.getBuildingBlock());
            if (tree.hasResearchEffect(id) && colony.getResearchManager().getResearchEffects().getEffectStrength(id) < 10) {
                colony.getResearchManager().getResearchEffects().applyEffect(new GlobalResearchEffect(id, "lab", "lab", 10, 10));
                done.add(e.getRegistryName().getPath());
            }
        }
        return "id=" + colony.getID() + " unlocked=" + done;
    }

    /** lab hire x y z: gives every free post of the building to a citizen without a job; a quarry gets a quarrier of a miner's hut. */
    static String hire(CommandContext<CommandSourceStack> c) {
        return hire(buildingAt(c), null);
    }

    /** lab hirejob x y z <job>: only this post. A miner's hut has two posts (miner, quarrier) but room for one worker. */
    static String hireJob(CommandContext<CommandSourceStack> c) {
        return hire(buildingAt(c), LabCommands.s(c, "job"));
    }

    private static String hire(IBuilding b, String job) {
        IColony colony = b.getColony();
        StringBuilder sb = new StringBuilder();
        int posts = 0;
        for (WorkerBuildingModule m : b.getModulesByType(WorkerBuildingModule.class)) {
            posts++;
            if (job != null && !m.getJobEntry().getKey().getPath().equals(job)) {
                continue;
            }
            while (!m.isFull()) {
                ICitizenData cd = colony.getCitizenManager().getJoblessCitizen();
                if (cd == null) {
                    sb.append(" ").append(m.getJobEntry().getKey().getPath()).append("=no_jobless_citizen");
                    break;
                }
                if (!m.assignCitizen(cd)) {
                    sb.append(" ").append(m.getJobEntry().getKey().getPath()).append("=refused");
                    break;
                }
            }
        }
        for (QuarryModule m : b.getModulesByType(QuarryModule.class)) {
            posts++;
            for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
                if (!m.isFull() && cd.getJob() instanceof JobQuarrier q && q.findQuarry() == null) {
                    m.assignCitizen(cd);
                }
            }
            for (ICitizenData cd : m.getAssignedCitizen()) {
                sb.append(" digs_here=").append(cd.getId());
            }
        }
        for (ICitizenData cd : b.getAllAssignedCitizen()) {
            sb.append(" ").append(cd.getId()).append(":").append(cd.getJob() == null ? "none" : cd.getJob().getJobRegistryEntry().getKey().getPath());
        }
        return "type=" + b.getBuildingType().getRegistryName() + " worker_modules=" + posts + " assigned=" + b.getAllAssignedCitizen().size() + sb;
    }

    /**
     * lab build "<pack>" "<path>" x y z <rotmir>: what a survival player does with the build tool.
     * A hut: SurvivalHandler.handle with the hut block in the player's inventory (hut placed at level 0, construction tape),
     * then the "Build" button (requestUpgrade). Anything else: the decoration / plantation field work order of the build window.
     */
    static String build(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        String bpPath = PackCmds.blueprintPath(LabCommands.s(c, "path"));
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        RotationMirror rotMir = PlaceCmds.rotMir(LabCommands.s(c, "rotmir"));
        IColony colony = IColonyManager.getInstance().getColonyByPosFromWorld(world, pos);
        if (colony == null) {
            throw new Util.LabFail("no colony claims " + Util.posStr(pos));
        }
        Active a = active(colony);
        Blueprint bp = PlaceCmds.load(world, pack, bpPath);
        bp.setRotationMirror(rotMir, world);
        BlockState anchor = bp.getBlockState(bp.getPrimaryBlockOffset());
        if (anchor.getBlock() instanceof AbstractBlockHut<?> hut) {
            a.player.getInventory().clearContent();
            a.player.getInventory().add(new ItemStack(hut));
            new SurvivalHandler().handle(PlaceCmds.load(world, pack, bpPath), pack, bpPath, false, world, a.player, pos, rotMir);
            IBuilding b = IColonyManager.getInstance().getBuilding(world, pos);
            if (b == null) {
                throw new Util.LabFail("the mod's survival placement registered no building at " + Util.posStr(pos)
                    + " (hut item used up: " + a.player.getInventory().isEmpty() + "): not all of the box inside the claim, or no permission");
            }
            forceArea(colony, world);
            b.requestUpgrade(a.player, BlockPos.ZERO);
            IServerWorkOrder wo = orderAt(colony, pos);
            if (wo == null) {
                throw new Util.LabFail("hut placed (level " + b.getBuildingLevel() + ") but the mod made no work order: no builder in range, or the builder's level is too low");
            }
            return "type=" + b.getBuildingType().getRegistryName() + " level=" + b.getBuildingLevel() + " " + orderText(wo);
        }
        String[] split = bpPath.split("/");
        String name = split[split.length - 1].replace(".blueprint", "");
        if (anchor.getBlock() instanceof BlockPlantationField) {
            WorkOrderPlantationField order = WorkOrderPlantationField.create(WorkOrderType.BUILD, pack, bpPath, name, pos, rotMir, 0);
            order.setBlueprint(bp, world);
            colony.getWorkManager().addWorkOrder(order, false);
        } else {
            WorkOrderDecoration order = WorkOrderDecoration.create(WorkOrderType.BUILD, pack, bpPath, name, pos, rotMir, 0);
            order.setBlueprint(bp, world);
            colony.getWorkManager().addWorkOrder(order, false);
        }
        IServerWorkOrder wo = orderAt(colony, pos);
        if (wo == null) {
            throw new Util.LabFail("the work order was not accepted");
        }
        return "decoration " + orderText(wo);
    }

    /**
     * lab foundhall "<pack>" "<path>" x y z <rotmir> <owner>: how every game begins. The player sets the town hall with the build tool in
     * survival (SurvivalHandler.handle: only the hut block appears, no colony yet) and presses the button that founds the colony (the calls
     * of CreateColonyMessage.onExecute). The hall stands at level 0; nothing of the blueprint is built.
     */
    static String foundHall(CommandContext<CommandSourceStack> c) throws Exception {
        ServerLevel world = c.getSource().getLevel();
        String pack = LabCommands.s(c, "pack");
        String bpPath = PackCmds.blueprintPath(LabCommands.s(c, "path"));
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        RotationMirror rotMir = PlaceCmds.rotMir(LabCommands.s(c, "rotmir"));
        Blueprint bp = PlaceCmds.load(world, pack, bpPath);
        bp.setRotationMirror(rotMir, world);
        if (!(bp.getBlockState(bp.getPrimaryBlockOffset()).getBlock() instanceof BlockHutTownHall hut)) {
            throw new Util.LabFail(bpPath + " is not a town hall");
        }
        if (IColonyManager.getInstance().getColonyByPosFromWorld(world, pos) != null) {
            throw new Util.LabFail("a colony claims " + Util.posStr(pos) + " already");
        }
        BlockPos min = pos.subtract(bp.getPrimaryBlockOffset());
        Util.forceChunks(world, min, min.offset(bp.getSizeX() - 1, bp.getSizeY() - 1, bp.getSizeZ() - 1), 0);
        FakePlayer owner = Util.ownerAt(world, pos, LabCommands.s(c, "owner"));
        owner.getInventory().clearContent();
        owner.getInventory().add(new ItemStack(hut));
        new SurvivalHandler().handle(PlaceCmds.load(world, pack, bpPath), pack, bpPath, false, world, owner, pos, rotMir);
        if (!(world.getBlockEntity(pos) instanceof TileEntityColonyBuilding te)) {
            throw new Util.LabFail("the mod's survival placement set no town hall at " + Util.posStr(pos) + ", there is " + Util.stateStr(world.getBlockState(pos)));
        }
        boolean used = owner.getInventory().isEmpty();
        IColony colony = PlaceCmds.found(world, pos, owner, pack);
        IBuilding b = colony.getServerBuildingManager().addNewBuilding(te, world);
        IMinecoloniesAPI.getInstance().getEventBus().post(new ColonyCreatedModEvent(colony));
        if (b == null) {
            throw new Util.LabFail("the colony took no building at " + Util.posStr(pos));
        }
        return "colony=" + colony.getID() + " type=" + b.getBuildingType().getRegistryName() + " level=" + b.getBuildingLevel() + " max_level=" + b.getMaxBuildingLevel()
            + " path=" + b.getBlueprintPath() + " rotmir=" + b.getRotationMirror() + " hut_item_used=" + used;
    }

    /** lab mine x y z <outfile>: a miner's hut (its levels and tunnels) or a quarry (finished or not), as the mod has them. */
    static String mine(CommandContext<CommandSourceStack> c) throws Exception {
        IBuilding b = buildingAt(c);
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        JsonObject root = new JsonObject();
        root.addProperty("type", String.valueOf(b.getBuildingType().getRegistryName()));
        StringBuilder sb = new StringBuilder();
        for (QuarryModule m : b.getModulesByType(QuarryModule.class)) {
            root.addProperty("finished", m.isFinished());
            sb.append(" finished=").append(m.isFinished());
        }
        for (MinerLevelManagementModule m : b.getModulesByType(MinerLevelManagementModule.class)) {
            int now = m.getCurrentLevel() == null ? -1 : m.getLevelId(m.getCurrentLevel());
            root.addProperty("current", now);
            if (b instanceof BuildingMiner bm) {
                root.add("ladder", bm.getLadderLocation() == null ? JsonNull.INSTANCE : Util.pos(bm.getLadderLocation()));
                root.add("cobble", bm.getCobbleLocation() == null ? JsonNull.INSTANCE : Util.pos(bm.getCobbleLocation()));
            }
            JsonArray levels = new JsonArray();
            sb.append(" current=").append(now).append(" levels=[");
            for (MinerLevel l : m.getLevels()) {
                JsonObject lo = new JsonObject();
                lo.addProperty("depth", l.getDepth());
                lo.addProperty("built", l.getNumberOfBuiltNodes());
                JsonArray nodes = new JsonArray();
                for (MineNode n : l.getNodes().values()) {
                    JsonObject no = new JsonObject();
                    no.addProperty("x", n.getX());
                    no.addProperty("z", n.getZ());
                    no.addProperty("style", n.getStyle().name());
                    no.addProperty("piece", n.getStyle().getSchematicName());
                    no.addProperty("status", n.getStatus().name());
                    no.addProperty("rotmir", n.getRotationMirror().map(r -> r.name()).orElse(null));
                    nodes.add(no);
                }
                lo.add("nodes", nodes);
                levels.add(lo);
                sb.append(l.getDepth()).append(":").append(l.getNumberOfBuiltNodes()).append(" ");
            }
            root.add("levels", levels);
            sb.append("]");
        }
        long bytes = Util.writeJson(out, root);
        return "type=" + b.getBuildingType().getRegistryName() + sb + " bytes=" + bytes + " out=" + out;
    }

    /**
     * lab minelevel x y z <index>: the choice of the mine level in the miner's window (MinerSetLevelMessage), made between two
     * tunnels: in the middle of one the mod would book the finished tunnel on the wrong level.
     */
    static String mineLevel(CommandContext<CommandSourceStack> c) {
        IBuilding b = buildingAt(c);
        int n = LabCommands.i(c, "level");
        List<MinerLevelManagementModule> ms = b.getModulesByType(MinerLevelManagementModule.class);
        if (ms.isEmpty() || !(b instanceof BuildingMiner bm)) {
            throw new Util.LabFail("not a miner's hut");
        }
        if (n >= ms.get(0).getNumberOfLevels()) {
            throw new Util.LabFail("the mine has " + ms.get(0).getNumberOfLevels() + " levels");
        }
        Pending.poll("minelevel", c.getSource().getServer(), 72000, waited -> {
            if (bm.hasWorkOrder()) {
                return null;
            }
            ms.get(0).setCurrentLevel(n);
            return "current=" + n + " depth=" + ms.get(0).getLevels().get(n).getDepth() + " waited=" + waited;
        });
        return null;
    }

    /**
     * lab walk <colony id> x1 y1 z1 x2 y2 z2 <ticks> <outfile>: puts a citizen without a job at the first place and sends him to the
     * second with the mod's own walking code, tick by tick, until he is there or the time is up. Who stands on the first place already
     * (from the walk before) goes on just as he stands. The file holds the way the mod's path finder planned from the start and where he
     * really was.
     */
    /**
     * Switches off what a citizen without a job does of his own will (strolling, sitting down, eating): it would take the way out of the
     * hands of the test that drives him. What he does with his legs stays the mod's. A citizen gets his will 40 ticks after he has appeared
     * (EntityCitizen.initialize): if he is already held by then, it is kept for later too. @return gives him his will back
     */
    static Held hold(AbstractEntityCitizen e) {
        return new Held(e);
    }

    static final class Held implements Runnable {
        private static final java.lang.reflect.Field WILL;
        static {
            try {
                WILL = com.minecolonies.core.entity.citizen.EntityCitizen.class.getDeclaredField("citizenAI");
                WILL.setAccessible(true);
            } catch (NoSuchFieldException x) {
                throw new IllegalStateException(x);
            }
        }
        private final AbstractEntityCitizen e;
        private final com.minecolonies.api.entity.ai.statemachine.tickratestatemachine.ITickRateStateMachine<com.minecolonies.api.entity.ai.statemachine.states.IState> own;
        int late;                                                          // parts of his will he got while he was held

        @SuppressWarnings("unchecked")
        private Held(AbstractEntityCitizen e) {
            this.e = e;
            try {
                own = (com.minecolonies.api.entity.ai.statemachine.tickratestatemachine.ITickRateStateMachine<com.minecolonies.api.entity.ai.statemachine.states.IState>) WILL.get(e);
                WILL.set(e, new com.minecolonies.api.entity.ai.statemachine.tickratestatemachine.TickRateStateMachine<com.minecolonies.api.entity.ai.statemachine.states.IState>(
                    com.minecolonies.api.entity.ai.statemachine.states.CitizenAIState.IDLE, x -> { }, 5) {
                    @Override
                    public void addTransition(com.minecolonies.api.entity.ai.statemachine.tickratestatemachine.ITickingTransition<com.minecolonies.api.entity.ai.statemachine.states.IState> t) {
                        late++;
                        own.addTransition(t);
                    }
                });
            } catch (IllegalAccessException x) {
                throw new IllegalStateException(x);
            }
        }

        @Override
        public void run() {
            try {
                WILL.set(e, own);
            } catch (IllegalAccessException x) {
                throw new IllegalStateException(x);
            }
        }
    }

    /**
     * lab gatelate <ticks>: from now on a gate or a door opens for a citizen of `lab walk` only this many ticks after he ran against it,
     * and then once; 0 = as the mod does it (after 0 to 118 ticks, and it may shut again before he is through). In the game such a wait is
     * chance: this makes every one of them long enough for the mod's stuck handler, which moves his way on by one node after 120 ticks
     * and by one more every 36 ticks, so that he turns to where the way goes on BEHIND the gate.
     */
    static int gateLate;

    static String gateLate(CommandContext<CommandSourceStack> c) {
        gateLate = LabCommands.i(c, "ticks");
        return "ticks=" + gateLate;
    }

    /** lab honey x y z: a day's work for a beekeeper: his hives are registered (a player does that with the tool) and every one is full again; emptied = harvests since the last call */
    static String honey(CommandContext<CommandSourceStack> c) {
        IBuilding b = buildingAt(c);
        if (!(b instanceof com.minecolonies.core.colony.buildings.workerbuildings.BuildingBeekeeper bee)) {
            throw new IllegalArgumentException("no beekeeper's hut");
        }
        net.minecraft.world.level.Level world = b.getColony().getWorld();
        for (BlockPos p : BlockPos.betweenClosed(b.getCorners().getA(), b.getCorners().getB())) {
            if (world.getBlockState(p).getBlock() instanceof net.minecraft.world.level.block.BeehiveBlock && !bee.getHives().contains(p) && bee.getHives().size() < bee.getMaximumHives()) {
                bee.addHive(p.immutable());
            }
        }
        for (com.minecolonies.core.colony.buildings.modules.ItemListModule m : b.getModules(com.minecolonies.core.colony.buildings.modules.ItemListModule.class)) {
            if (m.getId().equals("flowers") && m.getList().isEmpty()) {
                m.addItem(new com.minecolonies.api.crafting.ItemStorage(new ItemStack(net.minecraft.world.item.Items.POPPY)));
            }
        }
        int emptied = 0;
        for (BlockPos p : bee.getHives()) {
            net.minecraft.world.level.block.state.BlockState s = world.getBlockState(p);
            if (s.getBlock() instanceof net.minecraft.world.level.block.BeehiveBlock && s.getValue(net.minecraft.world.level.block.BeehiveBlock.HONEY_LEVEL) < 5) {
                world.setBlockAndUpdate(p, s.setValue(net.minecraft.world.level.block.BeehiveBlock.HONEY_LEVEL, 5));
                emptied++;
            }
        }
        return "hives=" + bee.getHives().size() + " of=" + bee.getMaximumHives() + " emptied=" + emptied;
    }

    /** the gates and doors a walking citizen runs against: when he came, when they opened and shut, and with gateLate their timing */
    static final class Latch {
        private static final java.lang.reflect.Field TIMER;
        static {
            try {
                TIMER = com.minecolonies.core.entity.ai.minimal.EntityAIInteractToggleAble.class.getDeclaredField("updateTimer");
                TIMER.setAccessible(true);
            } catch (NoSuchFieldException x) {
                throw new IllegalStateException(x);
            }
        }
        private final AbstractEntityCitizen e;
        private net.minecraft.world.entity.ai.goal.Goal hand;              // he gets it 40 ticks after he has appeared
        final JsonArray log = new JsonArray();
        private final Map<BlockPos, Integer> came = new LinkedHashMap<>();  // the shut ones he has run against, and when
        private final Map<BlockPos, Boolean> seen = new LinkedHashMap<>();

        Latch(AbstractEntityCitizen e) {
            this.e = e;
        }

        /** @return true = open, false = shut, null = neither gate nor door */
        private Boolean state(BlockPos q) {
            net.minecraft.world.level.block.state.BlockState s = e.level().getBlockState(q);
            return s.getBlock() instanceof net.minecraft.world.level.block.FenceGateBlock || s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock
                ? s.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.OPEN) : null;
        }

        private double off(BlockPos q) {
            return Math.max(Math.abs(e.getX() - q.getX() - 0.5), Math.abs(e.getZ() - q.getZ() - 0.5));
        }

        void tick(int now) {
            if (hand == null) {
                hand = e.goalSelector.getAvailableGoals().stream().map(g -> g.getGoal())
                    .filter(g -> g instanceof com.minecolonies.core.entity.ai.minimal.EntityAIInteractToggleAble).findFirst().orElse(null);
            }
            net.minecraft.world.level.pathfinder.Path p = e.getNavigation().getPath();
            BlockPos before = null;                                        // the shut one he stands against
            if (p != null && !p.isDone()) {
                for (int i = Math.max(0, p.getNextNodeIndex() - 2); i < Math.min(p.getNextNodeIndex() + 2, p.getNodeCount()); i++) {
                    BlockPos q = p.getNodePos(i);
                    if (Boolean.FALSE.equals(state(q)) && Math.abs(e.getY() - q.getY()) < 1.5 && off(q) < 0.95 && (before == null || off(q) < off(before))) {
                        before = q;
                    }
                }
            }
            if (before != null && !came.containsKey(before)) {
                came.put(before, now);
                log.add(now + " before " + Util.posStr(before));
            }
            for (BlockPos q : List.copyOf(came.keySet())) {
                boolean o = Boolean.TRUE.equals(state(q));
                if (seen.getOrDefault(q, false) != o) {
                    seen.put(q, o);
                    log.add(now + (o ? " opens " : " shuts ") + Util.posStr(q));
                }
                if (off(q) > 2.5) {
                    log.add(now + " away from " + Util.posStr(q));
                    came.remove(q);
                    seen.remove(q);
                }
            }
            if (gateLate > 0 && hand != null) {
                try {
                    TIMER.setInt(hand, before != null && now - came.get(before) >= gateLate ? 0 : 1000);
                } catch (IllegalAccessException x) {
                    throw new IllegalStateException(x);
                }
            }
        }
    }

    static String walk(CommandContext<CommandSourceStack> c) throws Exception {
        IColony colony = colony(c);
        ServerLevel level = (ServerLevel) colony.getWorld();
        BlockPos from = LabCommands.p(c, "x1", "y1", "z1");
        BlockPos to = LabCommands.p(c, "x2", "y2", "z2");
        int ticks = LabCommands.i(c, "ticks");
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        AbstractEntityCitizen who = null;
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            if (cd.getJob() == null && !cd.isChild() && cd.getEntity().isPresent()) {
                who = cd.getEntity().get();
                break;
            }
        }
        if (who == null) {
            throw new Util.LabFail("no grown citizen without a job");
        }
        final AbstractEntityCitizen e = who;
        final Runnable release = hold(e);
        e.getNavigation().stop();
        e.stopRiding();                                                    // off his bench, which would take him back at the next tick
        if (!e.blockPosition().equals(from)) {
            e.teleportTo(from.getX() + 0.5, from.getY(), from.getZ() + 0.5);
            e.setDeltaMovement(Vec3.ZERO);                                 // not with the swing of the walk before
        }
        PathJobMoveToLocation plan = new PathJobMoveToLocation(level, from, to, 100, e);
        // the citizen's own options (he opens doors, a drop costs more ...), as his navigator hands them to every search
        plan.setPathingOptions(((com.minecolonies.core.entity.pathfinding.navigation.MinecoloniesAdvancedPathNavigate) e.getNavigation()).getPathingOptions());
        net.minecraft.world.level.pathfinder.Path way = plan.call();
        JsonObject root = new JsonObject();
        JsonArray nodes = new JsonArray();
        if (way != null) {
            for (int i = 0; i < way.getNodeCount(); i++) {
                nodes.add(Util.pos(way.getNodePos(i)));
            }
        }
        root.addProperty("citizen", e.getCivilianID());
        root.addProperty("height", e.getBbHeight());
        root.add("planned", nodes);
        root.addProperty("planned_reaches", way != null && way.canReach());
        Map<String, Integer> places = new LinkedHashMap<>();
        JsonArray trace = new JsonArray();                                 // the first 400 ticks, exactly
        Latch latch = new Latch(e);
        double[] was = {e.getX(), e.getZ()};
        int[] still = {0};                                                 // ticks he has not moved for
        Pending.poll("walk", c.getSource().getServer(), ticks + 10, waited -> {
            if (!e.isAlive()) {
                return "citizen=" + e.getCivilianID() + " died after=" + waited;
            }
            latch.tick(waited);
            places.merge(String.format(java.util.Locale.ROOT, "%d %.1f %d", e.blockPosition().getX(), e.getY(), e.blockPosition().getZ()), 1, Integer::sum);
            // his navigator is content with a place that only touches the goal's corner: that is an arrival too, not a citizen who hangs
            boolean stopped = waited > 5 && e.getNavigation().isDone() && e.blockPosition().distSqr(to) <= 3;
            boolean there = EntityNavigationUtils.walkToPos(e, to, 1, true) && e.blockPosition().distManhattan(to) <= 1 || stopped;
            if (trace.size() < 400) {
                net.minecraft.world.level.pathfinder.Path now = e.getNavigation().getPath();
                trace.add(String.format(java.util.Locale.ROOT, "%d %.4f %.4f %.4f next=%s ground=%b push=%b node=%d", waited, e.getX(), e.getY(), e.getZ(),
                    now == null || now.isDone() ? "-" : Util.posStr(now.getNextNodePos()), e.onGround(), e.horizontalCollision, now == null ? -1 : now.getNextNodeIndex()));
            }
            still[0] = Math.abs(e.getX() - was[0]) + Math.abs(e.getZ() - was[1]) < 0.02 ? still[0] + 1 : 0;
            was[0] = e.getX();
            was[1] = e.getZ();
            // the mod frees nobody who is less than 3 blocks from where he wants to go (PathingStuckHandler.checkStuck): he stays for ever
            boolean stuck = still[0] > 600 && !e.getNavigation().isDone() && e.position().distanceTo(Vec3.atLowerCornerOf(to)) < 3.0;
            if (!there && !stuck && waited < ticks) {
                return null;
            }
            root.addProperty("arrived", there);
            root.addProperty("stuck", stuck);
            root.addProperty("ticks", waited);
            root.add("end", Util.pos(e.blockPosition()));
            root.add("places", counts(places));
            root.add("trace", trace);
            root.add("gates", latch.log);
            Path2 p = Path2.of(e);
            root.add("path_at_end", p == null ? JsonNull.INSTANCE : p.json());
            e.getNavigation().stop();
            release.run();
            try {
                Util.writeJson(out, root);
            } catch (Exception x) {
                throw new Util.LabFail("cannot write " + out + ": " + x);
            }
            return "citizen=" + e.getCivilianID() + " planned_nodes=" + nodes.size() + " arrived=" + there + " after=" + waited + " end=" + Util.posStr(e.blockPosition()) + " out=" + out;
        });
        return null;
    }

    /** lab upgrade x y z / lab repair x y z: the buttons of the hut's window. */
    static String upgrade(CommandContext<CommandSourceStack> c) {
        return order(c, true);
    }

    static String repair(CommandContext<CommandSourceStack> c) {
        return order(c, false);
    }

    private static String order(CommandContext<CommandSourceStack> c, boolean upgrade) {
        IBuilding b = buildingAt(c);
        Active a = active(b.getColony());
        if (upgrade) {
            b.requestUpgrade(a.player, BlockPos.ZERO);
        } else {
            b.requestRepair(BlockPos.ZERO);
        }
        IServerWorkOrder wo = orderAt(b.getColony(), b.getPosition());
        if (wo == null) {
            throw new Util.LabFail("the mod made no work order (level " + b.getBuildingLevel() + " of " + b.getMaxBuildingLevel() + "; no builder in range or its level is too low?)");
        }
        return "level=" + b.getBuildingLevel() + " " + orderText(wo);
    }

    /** lab waitlevel x y z <level> <max ticks>: answers when the building has the level and no work order is left for it. */
    static String waitLevel(CommandContext<CommandSourceStack> c) {
        BlockPos pos = LabCommands.p(c, "x", "y", "z");
        ServerLevel world = c.getSource().getLevel();
        int level = LabCommands.i(c, "level");
        int max = LabCommands.i(c, "max_ticks");
        Pending.poll("waitlevel", c.getSource().getServer(), max, waited -> {
            IBuilding b = IColonyManager.getInstance().getBuilding(world, pos);
            IColony colony = IColonyManager.getInstance().getColonyByPosFromWorld(world, pos);
            if (colony == null) {
                throw new Util.LabFail("no colony at " + Util.posStr(pos));
            }
            if (orderAt(colony, pos) != null || level > 0 && (b == null || b.getBuildingLevel() < level)) {
                return null;
            }
            return "pos=" + Util.posStr(pos) + " level=" + (b == null ? "none" : b.getBuildingLevel()) + " work_order=none";
        });
        return null;
    }

    /** lab status <colony id> <outfile>: citizens with their AI states, work orders, open and past requests, the builders' needs. */
    static String status(CommandContext<CommandSourceStack> c) throws Exception {
        IColony colony = colony(c);
        Path out = Util.outPath(LabCommands.s(c, "outfile"));
        Active a = ACTIVE.get(colony.getID());
        JsonObject root = new JsonObject();
        root.addProperty("id", colony.getID());
        root.addProperty("state", String.valueOf(colony.getState()));
        root.addProperty("tick", c.getSource().getServer().getTickCount());
        JsonArray citizens = new JsonArray();
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            citizens.add(citizen(cd));
        }
        root.add("citizens", citizens);
        JsonArray orders = new JsonArray();
        for (IServerWorkOrder wo : colony.getWorkManager().getWorkOrders().values()) {
            JsonObject o = new JsonObject();
            o.addProperty("id", wo.getID());
            o.addProperty("path", wo.getStructurePath());
            o.add("location", Util.pos(wo.getLocation()));
            o.addProperty("stage", String.valueOf(wo.getStage()));
            o.addProperty("resources", (wo instanceof com.minecolonies.api.colony.workorders.IBuilderWorkOrder bwo ? bwo.getAmountOfResources() : -1));
            o.add("claimed_by", wo.getClaimedBy() == null ? JsonNull.INSTANCE : Util.pos(wo.getClaimedBy()));
            orders.add(o);
        }
        root.add("work_orders", orders);
        JsonArray needs = new JsonArray();
        for (IBuilding b : colony.getServerBuildingManager().getBuildings().values()) {
            for (BuildingResourcesModule m : b.getModulesByType(BuildingResourcesModule.class)) {
                for (BuildingBuilderResource r : m.getNeededResources().values()) {
                    JsonObject o = new JsonObject();
                    o.add("builder", Util.pos(b.getPosition()));
                    o.addProperty("item", BuiltInRegistries.ITEM.getKey(r.getItem()).toString());
                    o.addProperty("amount", r.getAmount());
                    o.addProperty("available", r.getAvailable());
                    needs.add(o);
                }
            }
        }
        root.add("needed", needs);
        JsonArray asked = new JsonArray();
        if (a != null) {
            for (Asked q : a.asked.values()) {
                asked.add(asked(q, a.since));
            }
        }
        root.add("asked", asked);
        root.add("damage", a == null ? new JsonArray() : a.damage);
        root.addProperty("cured", a == null ? 0 : a.cured);
        root.add("jumps", a == null ? new JsonArray() : a.jumps);
        root.add("stuck", a == null ? new JsonArray() : a.stuck);
        root.addProperty("age", a == null ? 0 : c.getSource().getServer().getTickCount() - a.since);
        root.add("no_room", counts(a == null ? null : a.full));
        long bytes = Util.writeJson(out, root);
        return "id=" + colony.getID() + " state=" + colony.getState() + " citizens=" + citizens.size() + " work_orders=" + orders.size() + " asked=" + asked.size()
            + " bytes=" + bytes + " out=" + out;
    }

    private static JsonObject asked(Asked q, int since) {
        JsonObject o = new JsonObject();
        o.addProperty("what", q.what);
        o.addProperty("kind", q.kind);
        o.addProperty("count", q.count);
        o.add("by", q.by == null ? JsonNull.INSTANCE : Util.pos(q.by));
        o.addProperty("state", q.state);
        o.addProperty("given", q.given);
        o.addProperty("first_tick", q.firstTick - since);
        o.addProperty("last_tick", q.lastTick - since);
        JsonArray s = new JsonArray();
        q.stacks.forEach(s::add);
        o.add("stacks", s);
        return o;
    }

    private static String jobName(ICitizenData cd) {
        return cd.getJob() == null ? null : cd.getJob().getJobRegistryEntry().getKey().getPath();
    }

    private static String jobState(ICitizenData cd) {
        if (cd.getJob() instanceof AbstractJob<?, ?> job && job.getWorkerAI() instanceof AbstractAISkeleton<?> ai) {
            return String.valueOf(ai.getState());
        }
        return null;
    }

    private static JsonObject citizen(ICitizenData cd) {
        JsonObject o = new JsonObject();
        o.addProperty("id", cd.getId());
        o.addProperty("job", jobName(cd));
        o.add("work", cd.getWorkBuilding() == null ? JsonNull.INSTANCE : Util.pos(cd.getWorkBuilding().getPosition()));
        o.add("home", cd.getHomeBuilding() == null ? JsonNull.INSTANCE : Util.pos(cd.getHomeBuilding().getPosition()));
        o.addProperty("job_state", jobState(cd));
        o.addProperty("job_status", String.valueOf(cd.getJobStatus()));
        o.addProperty("saturation", cd.getSaturation());
        JsonObject skills = new JsonObject();
        cd.getCitizenSkillHandler().getSkills().forEach((s, d) -> skills.addProperty(s.name(), Math.round((d.getLevel() + d.getExperience() / 100.0) * 100) / 100.0));
        o.add("skills", skills);
        if (cd.getEntity().isPresent()) {
            AbstractEntityCitizen e = cd.getEntity().get();
            o.add("pos", Util.pos(e.blockPosition()));
            if (e instanceof EntityCitizen ec) {
                o.addProperty("ai_state", String.valueOf(ec.getCitizenAI().getState()));
            }
            o.addProperty("holds", BuiltInRegistries.ITEM.getKey(e.getMainHandItem().getItem()).toString());
            Path2 path = Path2.of(e);
            o.add("path", path == null ? JsonNull.INSTANCE : path.json());
            o.add("builder", builder(cd));
        } else {
            o.add("pos", JsonNull.INSTANCE);
        }
        JsonObject inv = new JsonObject();
        Map<String, Integer> count = new TreeMap<>();
        for (int i = 0; i < cd.getInventory().getSlots(); i++) {
            ItemStack st = cd.getInventory().getStackInSlot(i);
            if (!st.isEmpty()) {
                count.merge(BuiltInRegistries.ITEM.getKey(st.getItem()).toString(), st.getCount(), Integer::sum);
            }
        }
        count.forEach(inv::addProperty);
        o.add("inventory", inv);
        return o;
    }

    /** lab watch <colony id> <ticks> <outfile>: samples every citizen every 5 ticks: AI states, places, status, held items. */
    static String watch(CommandContext<CommandSourceStack> c) throws Exception {
        IColony colony = colony(c);
        Watch w = new Watch();
        w.active = active(colony);
        w.sub = LabCommands.sub("watch");
        w.ticks = LabCommands.i(c, "ticks");
        w.out = Util.outPath(LabCommands.s(c, "outfile"));
        w.start = c.getSource().getServer().getTickCount();
        WATCHES.add(w);
        return null;
    }

    private static void sample(Watch w, IColony colony) {
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            int id = cd.getId();
            w.who.put(id, citizen(cd));
            String js = jobState(cd);
            w.states.computeIfAbsent(id, k -> new TreeMap<>()).merge(js == null ? "-" : js, 1, Integer::sum);
            w.status.computeIfAbsent(id, k -> new TreeMap<>()).merge(String.valueOf(cd.getJobStatus()), 1, Integer::sum);
            if (cd.getEntity().isPresent()) {
                AbstractEntityCitizen e = cd.getEntity().get();
                if (e instanceof EntityCitizen ec) {
                    w.aiStates.computeIfAbsent(id, k -> new TreeMap<>()).merge(String.valueOf(ec.getCitizenAI().getState()), 1, Integer::sum);
                }
                w.places.computeIfAbsent(id, k -> new LinkedHashMap<>()).merge(e.blockPosition().immutable(), 1, Integer::sum);
                w.held.computeIfAbsent(id, k -> new TreeMap<>()).merge(BuiltInRegistries.ITEM.getKey(e.getMainHandItem().getItem()).toString(), 1, Integer::sum);
            }
        }
        for (net.minecraft.world.entity.Entity e : w.active.level.getAllEntities()) {
            if (!(e instanceof AbstractEntityCitizen) && IColonyManager.getInstance().getColonyByPosFromWorld(w.active.level, e.blockPosition()) == colony) {
                w.entities.merge(BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()).toString(), 1, Integer::max);
            }
        }
    }

    private static JsonObject counts(Map<String, Integer> m) {
        JsonObject o = new JsonObject();
        if (m != null) {
            m.forEach(o::addProperty);
        }
        return o;
    }

    private static String finish(Watch w) throws Exception {
        JsonObject root = new JsonObject();
        root.addProperty("ticks", w.ticks);
        JsonArray all = new JsonArray();
        for (Map.Entry<Integer, JsonObject> e : w.who.entrySet()) {
            int id = e.getKey();
            JsonObject o = e.getValue();
            o.add("job_states", counts(w.states.get(id)));
            o.add("ai_states", counts(w.aiStates.get(id)));
            o.add("job_statuses", counts(w.status.get(id)));
            o.add("held", counts(w.held.get(id)));
            JsonArray places = new JsonArray();
            if (w.places.get(id) != null) {
                w.places.get(id).forEach((p, n) -> {
                    JsonArray a = Util.pos(p);
                    a.add(n);
                    places.add(a);
                });
            }
            o.add("places", places);
            all.add(o);
        }
        root.add("citizens", all);
        root.add("other_entities", counts(w.entities));
        JsonArray asked = new JsonArray();
        w.active.asked.values().forEach(q -> asked.add(asked(q, w.active.since)));
        root.add("asked", asked);
        root.add("damage", w.active.damage);
        root.add("jumps", w.active.jumps);
        root.add("stuck", w.active.stuck);
        long bytes = Util.writeJson(w.out, root);
        return "citizens=" + all.size() + " asked=" + asked.size() + " ticks=" + w.ticks + " bytes=" + bytes + " out=" + w.out;
    }

    // ------------------------------------------------------------------ every tick

    /**
     * creativeresolve fills only what a worker asks for in person. What a builder's hut asks for (the materials) is handed over
     * the way a creative player does it with the "Add" button of the hut's resource list (TransferItemsRequestMessage):
     * the items go into the hut and its racks, then the request is overruled.
     */
    private static void handOver(Active a, IStandardRequestManager rm, IRequest<?> r) {
        if (!open(rm, r) || !(r.getRequest() instanceof IDeliverable d) || r.getDisplayStacks().isEmpty()
            || !(r.getRequester() instanceof BuildingBasedRequester req) || !(req.getBuilding(rm, r.getId()).orElse(null) instanceof AbstractBuilding b)
            || b.getCitizenForRequest(r.getId()).isPresent() || b.getTileEntity() == null) {
            return;
        }
        ItemStack one = r.getDisplayStacks().get(0).copyWithCount(1);
        int left = d.getCount();
        while (left > 0) {
            int n = Math.min(left, one.getMaxStackSize());
            ItemStack rest = InventoryUtils.addItemStackToProviderWithResult(b.getTileEntity(), one.copyWithCount(n));
            left -= n - rest.getCount();
            if (!rest.isEmpty()) {
                a.full.merge(Util.posStr(b.getPosition()) + " " + BuiltInRegistries.ITEM.getKey(one.getItem()), left, Math::max);
                break;
            }
        }
        b.getTileEntity().setChanged();
        Asked q = a.asked.get(r.getId());
        if (q != null) {
            q.given += d.getCount() - left;
        }
        // The racks tell the building about every stack that comes in, which may have closed the request already.
        if (left < d.getCount() && open(rm, r)) {
            rm.overruleRequest(r.getId(), one.copyWithCount(Math.min(one.getMaxStackSize(), d.getCount() - left)));
        }
    }

    private static boolean open(IStandardRequestManager rm, IRequest<?> r) {
        return rm.getRequestIdentitiesDataStore().getIdentities().get(r.getId()) == r && r.getState() == RequestState.IN_PROGRESS;
    }

    /** A citizen that moves more than 3 blocks in one tick was teleported: the mod does that with a stuck one (PathingStuckHandler). */
    private static void jumps(Active a, IColony colony, int now) {
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            if (cd.getEntity().isEmpty()) {
                a.where.remove(cd.getId());
                continue;
            }
            AbstractEntityCitizen e = cd.getEntity().get();
            java.util.ArrayDeque<double[]> trail = a.trail.computeIfAbsent(cd.getId(), k -> new java.util.ArrayDeque<>());
            trail.addLast(new double[]{now - a.since, e.getX(), e.getY(), e.getZ()});
            if (trail.size() > TRAIL) {
                trail.removeFirst();
            }
            Vec3 before = a.where.put(cd.getId(), e.position());
            if (before != null && before.distanceTo(e.position()) > 3 && a.jumps.size() < 2000) {
                JsonObject o = new JsonObject();
                o.addProperty("tick", now - a.since);
                o.addProperty("id", cd.getId());
                o.addProperty("job", jobName(cd));
                o.addProperty("job_state", jobState(cd));
                o.add("from", Util.pos(BlockPos.containing(before)));
                o.add("to", Util.pos(e.blockPosition()));
                a.jumps.add(o);
            }
            still(a, cd, e, now);
        }
    }

    /** Notes who stands at one place for STILL_TICKS or longer with the way not finished: where, on the way where, for how long. */
    private static void still(Active a, ICitizenData cd, AbstractEntityCitizen e, int now) {
        Path2 path = Path2.of(e);
        Still q = a.still.computeIfAbsent(cd.getId(), k -> new Still());
        if (path == null || q.at == null || q.at.distanceTo(e.position()) > 1.3) {
            q.at = e.position();
            q.since = now;
            q.rec = null;
            return;
        }
        int ticks = now - q.since;
        if (ticks < STILL_TICKS) {
            return;
        }
        if (q.rec == null) {
            if (a.stuck.size() >= 2000) {
                return;
            }
            q.rec = new JsonObject();
            q.rec.addProperty("tick", q.since - a.since);
            q.rec.addProperty("id", cd.getId());
            q.rec.addProperty("job", jobName(cd));
            q.rec.addProperty("job_state", jobState(cd));
            q.rec.add("pos", Util.pos(e.blockPosition()));
            q.rec.addProperty("exact", String.format(java.util.Locale.ROOT, "%.2f %.2f %.2f", e.getX(), e.getY(), e.getZ()));
            q.rec.add("path", path.json());
            q.rec.add("around", around(a.level, e.blockPosition()));
            q.rec.addProperty("others_within_2", a.level.getEntitiesOfClass(AbstractEntityCitizen.class, e.getBoundingBox().inflate(1.5)).size() - 1);
            q.rec.add("builder", builder(cd));
            if (a.stuck.size() < 300) {
                JsonArray way = new JsonArray();
                for (double[] t : a.trail.getOrDefault(cd.getId(), new java.util.ArrayDeque<>())) {
                    if (t[0] <= q.since - a.since + 40) {
                        way.add(String.format(java.util.Locale.ROOT, "%d %.4f %.4f %.4f", (int) t[0], t[1], t[2], t[3]));
                    }
                }
                q.rec.add("way_there", way);
            }
            a.stuck.add(q.rec);
        }
        q.rec.addProperty("ticks", ticks);
        q.rec.addProperty("stuck_level", path.nav.getStuckHandler().getStuckLevel());
    }

    /** What a builder or quarrier is at: the block he wants to place or to break, and the place he chose to do it from. */
    private static com.google.gson.JsonElement builder(ICitizenData cd) {
        if (cd.getJob() == null || !(cd.getJob().getWorkerAI() instanceof AbstractEntityAIStructure<?, ?> ai)) {
            return JsonNull.INSTANCE;
        }
        JsonObject o = new JsonObject();
        for (String name : new String[]{"getPosToWorkAt", "blockToMine", "workFrom"}) {
            Object v = null;
            for (Class<?> k = ai.getClass(); k != null && v == null; k = k.getSuperclass()) {
                try {
                    if (name.startsWith("get")) {
                        java.lang.reflect.Method m = k.getDeclaredMethod(name);
                        m.setAccessible(true);
                        v = m.invoke(ai);
                    } else {
                        java.lang.reflect.Field f = k.getDeclaredField(name);
                        f.setAccessible(true);
                        v = f.get(ai);
                    }
                } catch (NoSuchMethodException | NoSuchFieldException x) {
                    // declared further up
                } catch (Exception x) {
                    break;           // no structure loaded at the moment
                }
            }
            o.add(name.equals("getPosToWorkAt") ? "next_block" : name.equals("workFrom") ? "works_from" : "breaks", v instanceof BlockPos p ? Util.pos(p) : JsonNull.INSTANCE);
        }
        return o;
    }

    /** The blocks around a place (one to each side, two down and two up), without air: "dx,dy,dz" -> block state. */
    private static JsonObject around(ServerLevel level, BlockPos p) {
        JsonObject o = new JsonObject();
        for (int y = -2; y <= 2; y++) {
            for (int z = -1; z <= 1; z++) {
                for (int x = -1; x <= 1; x++) {
                    net.minecraft.world.level.block.state.BlockState st = level.getBlockState(p.offset(x, y, z));
                    if (!st.isAir()) {
                        o.addProperty(x + "," + y + "," + z, net.minecraft.commands.arguments.blocks.BlockStateParser.serialize(st).replace("minecraft:", ""));
                    }
                }
            }
        }
        return o;
    }

    /** The way a citizen is walking right now, as the mod's navigator holds it. */
    private static final class Path2 {
        MinecoloniesAdvancedPathNavigate nav;
        net.minecraft.world.level.pathfinder.Path path;

        static Path2 of(AbstractEntityCitizen e) {
            if (!(e.getNavigation() instanceof MinecoloniesAdvancedPathNavigate n) || n.getPath() == null || n.getPath().isDone()) {
                return null;
            }
            Path2 p = new Path2();
            p.nav = n;
            p.path = n.getPath();
            return p;
        }

        JsonObject json() {
            JsonObject o = new JsonObject();
            o.add("destination", nav.getSafeDestination() == null ? JsonNull.INSTANCE : Util.pos(nav.getSafeDestination()));
            o.add("target", Util.pos(path.getTarget()));
            o.addProperty("next_index", path.getNextNodeIndex());
            o.addProperty("nodes", path.getNodeCount());
            JsonArray n = new JsonArray();
            for (int i = Math.max(0, path.getNextNodeIndex() - 2); i < Math.min(path.getNodeCount(), path.getNextNodeIndex() + 6); i++) {
                n.add(Util.pos(path.getNodePos(i)));
            }
            o.add("nodes_from_2_before_next", n);
            o.addProperty("job", nav.getPathResult() == null || nav.getPathResult().getJob() == null ? null : nav.getPathResult().getJob().getClass().getSimpleName());
            return o;
        }
    }

    /** Every damage a citizen of an active colony takes: who, where, what, how much ("lab status" and "lab watch" list it). */
    static void hurt(AbstractEntityCitizen c, String source, float amount) {
        Active a = c.getCitizenColonyHandler().getColonyId() == 0 ? null : ACTIVE.get(c.getCitizenColonyHandler().getColonyId());
        if (a == null || a.damage.size() > 2000) {
            return;
        }
        JsonObject o = new JsonObject();
        o.addProperty("tick", a.level.getServer().getTickCount() - a.since);
        o.addProperty("id", c.getCivilianID());
        o.addProperty("job", c.getCitizenData() == null ? null : jobName(c.getCitizenData()));
        o.add("pos", Util.pos(c.blockPosition()));
        o.addProperty("source", source);
        o.addProperty("amount", Math.round(amount * 100) / 100.0);
        o.addProperty("health", c.getHealth());
        o.addProperty("job_state", c.getCitizenData() == null ? null : jobState(c.getCitizenData()));
        JsonArray way = new JsonArray();
        double[] last = null;
        for (double[] t : a.trail.getOrDefault(c.getCivilianID(), new java.util.ArrayDeque<>())) {
            if (last == null || Math.abs(t[1] - last[1]) + Math.abs(t[2] - last[2]) + Math.abs(t[3] - last[3]) > 0.45) {
                way.add(String.format(java.util.Locale.ROOT, "%d: %.1f %.1f %.1f", (int) t[0], t[1], t[2], t[3]));
                last = t;
            }
        }
        o.add("trail", way);
        Path2 p = Path2.of(c);
        o.add("path", p == null ? JsonNull.INSTANCE : p.json());
        a.damage.add(o);
    }

    static void clear() {
        ACTIVE.clear();
        WATCHES.clear();
        GROW.clear();
    }

    /**
     * lab grow x1 y1 z1 x2 y2 z2 <speed>: random ticks in this box as the game gives them to chunks near a player (speed 3 is the
     * game's own), so crops grow; 0 ends it. The lab world itself has no random ticks (no player, and the rule is 0).
     */
    static String grow(CommandContext<CommandSourceStack> c) {
        BlockPos a = LabCommands.p(c, "x1", "y1", "z1");
        BlockPos b = LabCommands.p(c, "x2", "y2", "z2");
        BlockPos min = BlockPos.min(a, b);
        BlockPos max = BlockPos.max(a, b);
        int speed = LabCommands.i(c, "speed");
        String key = Util.posStr(min) + ".." + Util.posStr(max);
        if (speed == 0) {
            return "stopped=" + (GROW.remove(key) != null) + " box=" + key;
        }
        GROW.put(key, new Grow(c.getSource().getLevel(), min, max, speed));
        return "box=" + key + " speed=" + speed + " boxes=" + GROW.size();
    }

    private static void growTick(Grow g) {
        net.minecraft.util.RandomSource r = g.level.random;
        for (int sx = g.min.getX() >> 4; sx <= g.max.getX() >> 4; sx++) {
            for (int sz = g.min.getZ() >> 4; sz <= g.max.getZ() >> 4; sz++) {
                if (!g.level.hasChunk(sx, sz)) {
                    continue;
                }
                for (int sy = g.min.getY() >> 4; sy <= g.max.getY() >> 4; sy++) {
                    for (int i = 0; i < g.speed; i++) {
                        BlockPos p = new BlockPos((sx << 4) + r.nextInt(16), (sy << 4) + r.nextInt(16), (sz << 4) + r.nextInt(16));
                        if (p.getX() < g.min.getX() || p.getX() > g.max.getX() || p.getY() < g.min.getY() || p.getY() > g.max.getY()
                            || p.getZ() < g.min.getZ() || p.getZ() > g.max.getZ()) {
                            continue;
                        }
                        net.minecraft.world.level.block.state.BlockState st = g.level.getBlockState(p);
                        if (st.isRandomlyTicking()) {
                            st.randomTick(g.level, p, r);
                        }
                    }
                }
            }
        }
    }

    static void tick(MinecraftServer server) {
        for (Grow g : GROW.values()) {
            growTick(g);
        }
        if (ACTIVE.isEmpty()) {
            return;
        }
        int now = server.getTickCount();
        for (Active a : new ArrayList<>(ACTIVE.values())) {
            IColony colony = IColonyManager.getInstance().getColonyByWorld(a.id, a.level);
            if (colony == null) {
                ACTIVE.remove(a.id);
                continue;
            }
            try {
                if (!colony.getPackageManager().getCloseSubscribers().contains(a.player)) {
                    colony.getPackageManager().addCloseSubscriber(a.player);
                }
                if (now % 100 == 0) {
                    // Nobody goes looking for a restaurant or a hospital during a test.
                    for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
                        cd.setSaturation(20);
                        if (cd.getCitizenDiseaseHandler().isSick()) {
                            cd.getCitizenDiseaseHandler().cure();
                            a.cured++;
                        }
                    }
                }
                jumps(a, colony, now);
                IRequestManager rm = colony.getRequestManager();
                if (rm instanceof IStandardRequestManager srm) {
                    for (IRequest<?> r : new ArrayList<>(srm.getRequestIdentitiesDataStore().getIdentities().values())) {
                        note(a, r, now);
                    }
                    if (now % 20 == 0 && PlaceCmds.serverConfig().creativeResolve.get()) {
                        // Without this every request waits 3 x 1200 ticks for a warehouse or crafter before it goes to "the player".
                        rm.getRetryingRequestResolver().onColonyUpdate(rm, r -> true);
                        for (IRequest<?> r : new ArrayList<>(srm.getRequestIdentitiesDataStore().getIdentities().values())) {
                            try {
                                handOver(a, srm, r);
                            } catch (Throwable t) {
                                Util.LOG.error("lab: hand over " + r.getShortDisplayString().getString(), t);
                            }
                        }
                    }
                }
            } catch (Throwable t) {
                Util.LOG.error("lab: colony " + a.id + " tick", t);
            }
        }
        for (Watch w : new ArrayList<>(WATCHES)) {
            int waited = now - w.start;
            try {
                IColony colony = IColonyManager.getInstance().getColonyByWorld(w.active.id, w.active.level);
                if (colony == null) {
                    throw new Util.LabFail("the colony is gone");
                }
                if (waited % 5 == 0) {
                    sample(w, colony);
                }
                if (waited >= w.ticks) {
                    WATCHES.remove(w);
                    Util.ok(w.sub, finish(w));
                }
            } catch (Throwable t) {
                WATCHES.remove(w);
                Util.fail(w.sub, t);
            }
        }
    }

    private static void note(Active a, IRequest<?> r, int now) {
        Asked q = a.asked.get(r.getId());
        if (q == null) {
            q = new Asked();
            q.firstTick = now;
            q.kind = r.getRequest().getClass().getSimpleName();
            q.what = r.getShortDisplayString().getString();
            q.count = r.getRequest() instanceof IDeliverable d ? d.getCount() : 0;
            q.by = r.getRequester().getLocation() == null ? null : r.getRequester().getLocation().getInDimensionLocation();
            for (ItemStack st : r.getDisplayStacks()) {
                if (q.stacks.size() < 3) {
                    q.stacks.add(BuiltInRegistries.ITEM.getKey(st.getItem()) + " x" + st.getCount());
                }
            }
            a.asked.put(r.getId(), q);
        }
        q.state = String.valueOf(r.getState());
        q.lastTick = now;
    }
}
