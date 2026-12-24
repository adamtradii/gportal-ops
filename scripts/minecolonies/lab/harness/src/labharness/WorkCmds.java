package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.minecolonies.api.colony.ICitizenData;
import com.minecolonies.api.colony.IColony;
import com.minecolonies.api.colony.IColonyManager;
import com.minecolonies.api.colony.buildings.IBuilding;
import com.minecolonies.api.colony.buildings.modules.ICraftingBuildingModule;
import com.minecolonies.api.colony.requestsystem.manager.IRequestManager;
import com.minecolonies.api.colony.requestsystem.request.IRequest;
import com.minecolonies.api.colony.requestsystem.request.RequestState;
import com.minecolonies.api.colony.requestsystem.requestable.IDeliverable;
import com.minecolonies.api.colony.requestsystem.requestable.Stack;
import com.minecolonies.api.colony.requestsystem.token.IToken;
import com.minecolonies.api.crafting.IGenericRecipe;
import com.minecolonies.api.crafting.IRecipeStorage;
import com.minecolonies.api.crafting.ItemStorage;
import com.minecolonies.api.crafting.RecipeStorage;
import com.minecolonies.api.crafting.registry.CraftingType;
import com.minecolonies.api.entity.citizen.AbstractEntityCitizen;
import com.minecolonies.api.util.InventoryUtils;
import com.minecolonies.core.colony.buildings.modules.AbstractCraftingBuildingModule;
import com.mojang.brigadier.context.CommandContext;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.TreeMap;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;

/** Takes the couriers and the warehouse out of the test: every request is filled at once, the way a player does it in the hut window
 *  (item into the citizen or the hut, then OVERRULED), and every workshop gets orders. What still does not work then is the building. */
final class WorkCmds {
    private static boolean supplying;
    private static final Map<String, Integer> GIVEN = new TreeMap<>();
    private static final Map<String, Integer> CANNOT = new TreeMap<>();
    private static final Map<IToken<?>, Order> ORDERS = new LinkedHashMap<>();

    private static final class Order {
        String hut; String module; String item; int count; String state = "new"; long since; long asked; List<String> below = new ArrayList<>();
    }

    private WorkCmds() {
    }

    static String supply(CommandContext<CommandSourceStack> c) {
        supplying = LabCommands.s(c, "mode").equals("on");
        return "supplying=" + supplying;
    }

    static void stop() {
        supplying = false; GIVEN.clear(); CANNOT.clear(); ORDERS.clear();
    }

    static void tick(MinecraftServer server) {
        if (server.getTickCount() % 20 != 0) {
            return;
        }
        try {
            work();
        } catch (RuntimeException e) {
            Util.LOG.error("lab supply/orders", e);
            CANNOT.merge("error " + e, 1, Integer::sum);
        }
    }

    private static void work() {
        for (IColony colony : IColonyManager.getInstance().getAllColonies()) {
            IRequestManager m = colony.getRequestManager();
            if (supplying) {
                for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
                    IBuilding b = cd.getWorkBuilding();
                    if (b != null) {
                        for (IRequest<?> r : List.copyOf(b.getOpenRequests(cd.getId()))) {
                            fill(colony, m, r, b, cd);
                        }
                    }
                }
                for (IBuilding b : List.copyOf(colony.getServerBuildingManager().getBuildings().values())) {
                    for (IRequest<?> r : List.copyOf(b.getOpenRequests(-1))) {
                        if (!ORDERS.containsKey(r.getId())) {
                            fill(colony, m, r, b, null);
                        }
                    }
                }
            }
            long now = colony.getWorld().getGameTime();
            for (Map.Entry<IToken<?>, Order> e : ORDERS.entrySet()) {
                Order o = e.getValue();
                IRequest<?> r = get(m, e.getKey());
                String s = r == null ? "gone" : r.getState().name();
                if (!s.equals(o.state)) {
                    o.state = s.equals("gone") && Set.of("COMPLETED", "RECEIVED", "FINALIZING", "RESOLVED", "FOLLOWUP_IN_PROGRESS").contains(o.state) ? "done after " + o.state : s;
                    if (!o.state.equals("gone") || o.since == 0) {
                        o.since = now;
                    }
                }
                if (r != null) {
                    o.below.clear();
                    below(colony, m, r, o.below, 0);
                }
            }
        }
    }

    private static IRequest<?> get(IRequestManager m, IToken<?> t) {
        try {
            return m.getRequestForToken(t);
        } catch (RuntimeException e) {
            return null;
        }
    }

    /** the order's tree: crafting task, its ingredients (filled when supplying is on), deliveries */
    private static void below(IColony colony, IRequestManager m, IRequest<?> r, List<String> out, int depth) {
        for (IToken<?> t : List.copyOf(r.getChildren())) {
            IRequest<?> k = get(m, t);
            if (k == null) {
                continue;
            }
            out.add("  ".repeat(depth) + k.getRequest().getClass().getSimpleName() + " " + k.getState() + " " + k.getShortDisplayString().getString());
            if (k.hasChildren()) {
                below(colony, m, k, out, depth + 1);
            } else if (supplying && k.getRequest() instanceof Stack) {
                BlockPos at = k.getRequester().getLocation().getInDimensionLocation();
                IBuilding b = colony.getServerBuildingManager().getBuilding(at);
                if (b != null) {
                    fill(colony, m, k, b, null);
                }
            }
        }
    }

    private static void fill(IColony colony, IRequestManager m, IRequest<?> r, IBuilding b, ICitizenData cd) {
        RequestState s = r.getState();
        if (!(r.getRequest() instanceof IDeliverable d) || s != RequestState.IN_PROGRESS && s != RequestState.FOLLOWUP_IN_PROGRESS && s != RequestState.ASSIGNED) {
            return;
        }
        String key = b.getBuildingType().getRegistryName().getPath() + ": " + r.getShortDisplayString().getString();
        ItemStack st = ItemStack.EMPTY;
        for (ItemStack q : r.getDisplayStacks()) {
            if (!q.isEmpty() && d.matches(q)) {
                st = q.copy();
                break;
            }
        }
        if (st.isEmpty()) {
            CANNOT.merge(key, 1, Integer::sum);
            return;
        }
        Level world = colony.getWorld();
        Optional<AbstractEntityCitizen> body = cd == null ? Optional.empty() : cd.getEntity();
        int left = Math.max(1, d.getCount());
        while (left > 0) {
            ItemStack part = st.copyWithCount(Math.min(left, st.getMaxStackSize()));
            left -= part.getCount();
            ItemStack rest = part;
            if (body.isPresent()) {
                rest = InventoryUtils.addItemStackToItemHandlerWithResult(body.get().getInventoryCitizen(), part);
            }
            if (rest != null && !rest.isEmpty()) {
                b.forceTransferStack(rest, world);
            }
        }
        GIVEN.merge(key, 1, Integer::sum);
        if (get(m, r.getId()) != null) {                     // the hut closes a request by itself when the item is already in its racks
            m.overruleRequest(r.getId(), st.copyWithCount(Math.max(1, d.getCount())));
        }
    }

    /** lab orders n: every workshop with a worker learns up to n recipes and gets an order (from the town hall) for each product */
    static String orders(CommandContext<CommandSourceStack> c) {
        int n = LabCommands.i(c, "n");
        List<IColony> all = IColonyManager.getInstance().getAllColonies();
        if (all.size() != 1) {
            throw new Util.LabFail(all.size() + " colonies, this command wants exactly one");
        }
        IColony colony = all.get(0);
        Level world = colony.getWorld();
        IBuilding from = colony.getServerBuildingManager().getTownHall();
        if (from == null) {
            throw new Util.LabFail("no town hall");
        }
        int modules = 0, taught = 0, made = 0;
        Set<String> products = new HashSet<>();
        for (IBuilding b : List.copyOf(colony.getServerBuildingManager().getBuildings().values())) {
            if (b.getAllAssignedCitizen().isEmpty()) {
                continue;
            }
            for (ICraftingBuildingModule mod : b.getModules(ICraftingBuildingModule.class)) {
                modules++;
                List<IRecipeStorage> use = new ArrayList<>();
                for (IToken<?> t : mod.getRecipes()) {
                    IRecipeStorage s = (IRecipeStorage) IColonyManager.getInstance().getRecipeManager().getRecipes().get(t);
                    if (s != null && !s.getPrimaryOutput().isEmpty() && products.add(name(s.getPrimaryOutput()))) {
                        use.add(s);
                    }
                }
                if (use.size() > n) {
                    use = spread(use, n);
                }
                if (use.size() < n && mod instanceof AbstractCraftingBuildingModule am) {
                    List<IGenericRecipe> can = new ArrayList<>();
                    for (CraftingType type : mod.getSupportedCraftingTypes()) {
                        if (type == null) {
                            continue;
                        }
                        for (IGenericRecipe g : type.findRecipes(world.getRecipeManager(), world)) {
                            if (g.getRecipeId() != null && !g.getPrimaryOutput().isEmpty() && !g.getInputs().isEmpty() && g.getInputs().stream().noneMatch(List::isEmpty)
                                && mod.isRecipeCompatible(g)) {
                                can.add(g);
                            }
                        }
                    }
                    can.sort(Comparator.comparing(g -> g.getRecipeId().toString()));
                    for (IGenericRecipe g : spread(can, n * 3)) {
                        if (use.size() >= n || products.contains(name(g.getPrimaryOutput()))) {
                            continue;
                        }
                        List<ItemStorage> in = new ArrayList<>();
                        for (List<ItemStack> alt : g.getInputs()) {
                            in.add(new ItemStorage(alt.get(0).copy()));
                        }
                        RecipeStorage s = RecipeStorage.builder().withInputs(in).withPrimaryOutput(g.getPrimaryOutput().copy()).withSecondaryOutputs(g.getAdditionalOutputs())
                            .withGridSize(g.getGridSize()).withIntermediate(g.getIntermediate()).build();
                        if (am.addRecipe(IColonyManager.getInstance().getRecipeManager().checkOrAddRecipe(s))) {
                            taught++;
                            products.add(name(s.getPrimaryOutput()));
                            use.add(s);
                        }
                    }
                }
                for (IRecipeStorage s : use) {
                    ItemStack p = s.getPrimaryOutput().copy();
                    int count = Math.min(p.getMaxStackSize(), Math.max(p.getCount(), 4));
                    Order o = new Order();
                    o.hut = b.getBuildingType().getRegistryName().getPath();
                    o.module = mod.getId();
                    o.item = name(p);
                    o.count = count;
                    o.asked = world.getGameTime();
                    ORDERS.put(from.createRequest(new Stack(p, count, count), false), o);
                    made++;
                }
                if (use.isEmpty()) {
                    CANNOT.merge("no recipe for " + b.getBuildingType().getRegistryName().getPath() + "/" + mod.getId(), 1, Integer::sum);
                }
            }
        }
        return "modules=" + modules + " taught=" + taught + " orders=" + made;
    }

    /** lab prep <saturation>: what a player sets by hand in the windows: hives, sifter mesh, the enchanter's workers, what to compost; and everyone's food level */
    static String prep(CommandContext<CommandSourceStack> c) {
        int food = LabCommands.i(c, "saturation"), hives = 0, enchant = 0, compost = 0, mesh = 0, dishes = 0, flowers = 0;
        IColony colony = IColonyManager.getInstance().getAllColonies().get(0);
        Level world = colony.getWorld();
        List<IBuilding> all = List.copyOf(colony.getServerBuildingManager().getBuildings().values());
        for (IBuilding b : all) {
            if (b instanceof com.minecolonies.core.colony.buildings.workerbuildings.BuildingBeekeeper bee) {
                for (BlockPos p : BlockPos.betweenClosed(b.getCorners().getA(), b.getCorners().getB())) {
                    if (world.getBlockState(p).getBlock() instanceof net.minecraft.world.level.block.BeehiveBlock && bee.getHives().size() < bee.getMaximumHives()) {
                        bee.addHive(p.immutable());
                        hives++;
                    }
                }
            }
            for (com.minecolonies.core.colony.buildings.modules.EnchanterStationsModule m : b.getModules(com.minecolonies.core.colony.buildings.modules.EnchanterStationsModule.class)) {
                for (IBuilding o : all) {
                    if (o != b && !o.getAllAssignedCitizen().isEmpty() && o.hasModule(ICraftingBuildingModule.class) && enchant < 6) {
                        m.addWorker(o.getPosition());
                        enchant++;
                    }
                }
            }
            for (com.minecolonies.core.colony.buildings.modules.ItemListModule m : b.getModules(com.minecolonies.core.colony.buildings.modules.ItemListModule.class)) {
                if (m.getId().equals("compostables")) {
                    for (net.minecraft.world.item.Item i : List.of(net.minecraft.world.item.Items.OAK_LEAVES, net.minecraft.world.item.Items.WHEAT_SEEDS, net.minecraft.world.item.Items.ROTTEN_FLESH, net.minecraft.world.item.Items.BEETROOT)) {
                        m.addItem(new ItemStorage(new ItemStack(i)));
                        compost++;
                    }
                }
            }
            for (com.minecolonies.core.colony.buildings.modules.RestaurantMenuModule m : b.getModules(com.minecolonies.core.colony.buildings.modules.RestaurantMenuModule.class)) {
                for (String n : List.of("minecraft:cooked_beef", "minecraft:cooked_chicken", "minecraft:cooked_porkchop", "minecolonies:stew_trencher", "minecolonies:ramen", "minecolonies:cheese_pizza",
                    "minecolonies:fish_n_chips", "minecolonies:borscht", "minecolonies:apple_pie", "minecolonies:pasta_plain", "minecolonies:veggie_soup", "minecolonies:tacos", "minecolonies:sushi_roll",
                    "minecolonies:hand_pie", "minecolonies:muffin", "minecolonies:lamb_stew", "minecolonies:steak_dinner", "minecolonies:kebab")) {
                    ItemStack s = new ItemStack(BuiltInRegistries.ITEM.get(net.minecraft.resources.ResourceLocation.parse(n)));
                    if (!s.isEmpty()) {
                        m.addMenuItem(s);
                    }
                }
                dishes += m.getMenu().size();
            }
            if (b instanceof com.minecolonies.core.colony.buildings.workerbuildings.BuildingBeekeeper) {
                for (com.minecolonies.core.colony.buildings.modules.ItemListModule m : b.getModules(com.minecolonies.core.colony.buildings.modules.ItemListModule.class)) {
                    if (m.getId().equals("flowers")) {
                        m.addItem(new ItemStorage(new ItemStack(net.minecraft.world.item.Items.POPPY)));
                        m.addItem(new ItemStorage(new ItemStack(net.minecraft.world.item.Items.DANDELION)));
                        flowers += 2;
                    }
                }
            }
            if (b.getBuildingType().getRegistryName().getPath().equals("sifter")) {
                for (String n : List.of("string", "flint", "iron", "diamond")) {
                    ItemStack s = new ItemStack(BuiltInRegistries.ITEM.get(net.minecraft.resources.ResourceLocation.parse("minecolonies:sifter_mesh_" + n)), 4);
                    if (!s.isEmpty()) {
                        b.forceTransferStack(s, world);
                        mesh++;
                    }
                }
                for (net.minecraft.world.item.Item i : List.of(net.minecraft.world.item.Items.GRAVEL, net.minecraft.world.item.Items.DIRT, net.minecraft.world.item.Items.SAND)) {
                    b.forceTransferStack(new ItemStack(i, 64), world);          // a player does this with the Minimum Stock page: a mesh AND something to sift
                }
            }
        }
        for (ICitizenData cd : colony.getCitizenManager().getCitizens()) {
            cd.setSaturation(food + (cd.getId() * 7) % Math.max(1, 60 - food));   // not everybody hungry in the same minute
        }
        return "hives=" + hives + " enchanter=" + enchant + " compost=" + compost + " meshes=" + mesh + " dishes=" + dishes + " flowers=" + flowers + " saturation=" + food;
    }

    private static String name(ItemStack s) {
        return BuiltInRegistries.ITEM.getKey(s.getItem()).toString();
    }

    private static <T> List<T> spread(List<T> l, int n) {
        if (l.size() <= n) {
            return new ArrayList<>(l);
        }
        List<T> out = new ArrayList<>();
        for (int i = 0; i < n; i++) {
            out.add(l.get(i * l.size() / n));
        }
        return out;
    }

    static String state(CommandContext<CommandSourceStack> c) throws Exception {
        java.nio.file.Path out = java.nio.file.Path.of(LabCommands.s(c, "outfile"));
        JsonObject root = new JsonObject();
        JsonArray a = new JsonArray();
        int done = 0;
        for (Order o : ORDERS.values()) {
            JsonObject j = new JsonObject();
            j.addProperty("hut", o.hut);
            j.addProperty("module", o.module);
            j.addProperty("item", o.item);
            j.addProperty("count", o.count);
            j.addProperty("state", o.state);
            j.addProperty("ticks", o.since - o.asked);
            JsonArray k = new JsonArray();
            o.below.forEach(k::add);
            j.add("below", k);
            a.add(j);
            if (o.state.startsWith("done") || o.state.equals("COMPLETED")) {
                done++;
            }
        }
        root.add("orders", a);
        JsonObject g = new JsonObject();
        GIVEN.forEach(g::addProperty);
        root.add("given", g);
        JsonObject n = new JsonObject();
        CANNOT.forEach(n::addProperty);
        root.add("cannot", n);
        Util.writeJson(out, root);
        return "orders=" + ORDERS.size() + " done=" + done + " given=" + GIVEN.values().stream().mapToInt(i -> i).sum() + " cannot=" + CANNOT.size() + " out=" + out;
    }
}
