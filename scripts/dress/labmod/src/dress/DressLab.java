package dress;

import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import java.nio.file.*;
import java.util.*;
import net.minecraft.commands.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.*;
import net.minecraft.world.phys.shapes.*;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import org.slf4j.*;

/** Lab only: what the game itself says about block shapes, free space, entities and spawning. Answers go to files, one line "DRESS ..." to the log. */
@Mod("dresslab")
public class DressLab {
    static final Logger LOG = LoggerFactory.getLogger("DRESS");
    public DressLab(IEventBus bus) { NeoForge.EVENT_BUS.addListener(DressLab::commands); }

    interface Do { int run(CommandContext<CommandSourceStack> c, String[] a) throws Exception; }

    static void commands(RegisterCommandsEvent e) {
        var root = Commands.literal("dress").requires(q -> q.hasPermission(4));
        Map<String, Do> m = new LinkedHashMap<>();
        m.put("shapes", DressLab::shapes); m.put("sweep", DressLab::sweep); m.put("ents", DressLab::ents); m.put("spawn", DressLab::spawn); m.put("cells", DressLab::cells); m.put("hunger", DressLab::hunger); m.put("dig", DressLab::dig); m.put("put", DressLab::put); m.put("use", DressLab::use);
        m.forEach((k, d) -> root.then(Commands.literal(k).then(Commands.argument("a", StringArgumentType.greedyString()).executes(c -> {
            try { return d.run(c, StringArgumentType.getString(c, "a").trim().split("\\s+")); } catch (Throwable t) { LOG.error("DRESS " + k + " failed", t); return 0; } }))));
        e.getDispatcher().register(root);
    }

    static String name(BlockState st) {
        StringBuilder s = new StringBuilder(BuiltInRegistries.BLOCK.getKey(st.getBlock()).toString()); TreeMap<String, String> m = new TreeMap<>();
        st.getValues().forEach((k, v) -> m.put(k.getName(), ((net.minecraft.world.level.block.state.properties.Property) k).getName((Comparable) v)));
        if (!m.isEmpty()) { s.append('['); boolean f = true; for (var e : m.entrySet()) { if (!f) s.append(','); f = false; s.append(e.getKey()).append('=').append(e.getValue()); } s.append(']'); }
        return s.toString();
    }

    static String boxes(VoxelShape v) {
        StringBuilder s = new StringBuilder();
        for (AABB b : v.toAabbs()) { if (s.length() > 0) s.append(';'); s.append(String.format(Locale.ROOT, "%.4f,%.4f,%.4f,%.4f,%.4f,%.4f", b.minX, b.minY, b.minZ, b.maxX, b.maxY, b.maxZ)); }
        return s.toString();
    }

    /** shapes <file with block ids> <out>: every state of these blocks: name, collision boxes, light given off, top face sturdy, a zombie may spawn on it (light aside), fluid, walkers may pass */
    static int shapes(CommandContext<CommandSourceStack> c, String[] a) throws Exception {
        ServerLevel l = c.getSource().getServer().overworld(); List<String> out = new ArrayList<>(); int n = 0;
        for (String id : Files.readAllLines(Path.of(a[0]))) {
            if (id.isBlank()) continue; ResourceLocation r = ResourceLocation.tryParse(id.trim()); if (r == null || !BuiltInRegistries.BLOCK.containsKey(r)) { out.add(id + "\tUNKNOWN"); continue; }
            for (BlockState st : BuiltInRegistries.BLOCK.get(r).getStateDefinition().getPossibleStates()) {
                String b, sp, up, li, pa, sh; EmptyBlockGetter g = EmptyBlockGetter.INSTANCE; BlockPos o = BlockPos.ZERO;
                try { b = boxes(st.getCollisionShape(g, o)); } catch (Throwable t) { b = "?"; }
                try { sp = st.isValidSpawn(g, o, EntityType.ZOMBIE) ? "1" : "0"; } catch (Throwable t) { sp = "?"; }
                try { up = st.isFaceSturdy(g, o, Direction.UP) ? "1" : "0"; } catch (Throwable t) { up = "?"; }
                try { li = "" + st.getLightEmission(g, o); } catch (Throwable t) { li = "?"; }
                try { pa = st.isPathfindable(PathComputationType.LAND) ? "1" : "0"; } catch (Throwable t) { pa = "?"; }
                out.add(name(st) + "\t" + b + "\t" + li + "\t" + up + "\t" + sp + "\t" + (st.getFluidState().isEmpty() ? "0" : "1") + "\t" + pa + "\t" + (st.isSignalSource() ? "1" : "0") + "\t" + (st.isCollisionShapeFullBlock(g, o) ? "1" : "0")); n++;
            }
        }
        Files.write(Path.of(a[1]), out); LOG.info("DRESS shapes {} states -> {}", n, a[1]); return n;
    }

    /** cells <in> <out>: lines "x y z" -> the state in the living world, its real collision boxes (block entities included), block light, sky light, may a zombie spawn here now by the game's own placement rule */
    static int cells(CommandContext<CommandSourceStack> c, String[] a) throws Exception {
        ServerLevel l = c.getSource().getServer().overworld(); List<String> out = new ArrayList<>(); int n = 0;
        for (String q : Files.readAllLines(Path.of(a[0]))) {
            String[] w = q.trim().split("\\s+"); if (w.length < 3) continue; BlockPos p = new BlockPos(Integer.parseInt(w[0]), Integer.parseInt(w[1]), Integer.parseInt(w[2])); BlockState st = l.getBlockState(p); String b;
            try { b = boxes(st.getCollisionShape(l, p)); } catch (Throwable t) { b = "?"; }
            out.add(p.getX() + " " + p.getY() + " " + p.getZ() + "\t" + name(st) + "\t" + b + "\t" + l.getBrightness(LightLayer.BLOCK, p) + "\t" + l.getBrightness(LightLayer.SKY, p)); n++;
        }
        Files.write(Path.of(a[1]), out); LOG.info("DRESS cells {} -> {}", n, a[1]); return n;
    }

    /** sweep <in> <out>: lines "x0 y0 z0 x1 y1 z1" (doubles) -> does the game find a block in this space, and which */
    static int sweep(CommandContext<CommandSourceStack> c, String[] a) throws Exception {
        ServerLevel l = c.getSource().getServer().overworld(); List<String> out = new ArrayList<>(); int n = 0, bad = 0;
        for (String q : Files.readAllLines(Path.of(a[0]))) {
            String[] w = q.trim().split("\\s+"); if (w.length < 6) continue; double[] d = new double[6]; for (int i = 0; i < 6; i++) d[i] = Double.parseDouble(w[i]);
            AABB box = new AABB(d[0], d[1], d[2], d[3], d[4], d[5]).deflate(1e-3); List<String> hit = new ArrayList<>();
            for (BlockPos p : BlockPos.betweenClosed(Mth(box.minX), Mth(box.minY) - 1, Mth(box.minZ), Mth(box.maxX), Mth(box.maxY), Mth(box.maxZ))) {
                BlockState st = l.getBlockState(p); if (st.isAir()) continue; VoxelShape v = st.getCollisionShape(l, p, CollisionContext.empty()); if (v.isEmpty()) continue;
                if (Shapes.joinIsNotEmpty(v.move(p.getX(), p.getY(), p.getZ()), Shapes.create(box), BooleanOp.AND)) hit.add(name(st) + "@" + p.getX() + "," + p.getY() + "," + p.getZ());
            }
            n++; if (!hit.isEmpty()) bad++; out.add(q.trim() + "\t" + hit.size() + "\t" + String.join(" ", hit.subList(0, Math.min(8, hit.size()))));
        }
        Files.write(Path.of(a[1]), out); LOG.info("DRESS sweep {} spaces, {} blocked -> {}", n, bad, a[1]); return n;
    }
    static int Mth(double d) { return (int) Math.floor(d); }

    /** ents <x0 y0 z0 x1 y1 z1> <out>: every loaded entity there */
    static int ents(CommandContext<CommandSourceStack> c, String[] a) throws Exception {
        ServerLevel l = c.getSource().getServer().overworld(); double[] d = new double[6]; for (int i = 0; i < 6; i++) d[i] = Double.parseDouble(a[i]); AABB box = new AABB(d[0], d[1], d[2], d[3], d[4], d[5]); List<String> out = new ArrayList<>();
        for (Entity e : l.getAllEntities()) if (box.contains(e.position())) out.add(String.format(Locale.ROOT, "%s\t%.2f\t%.2f\t%.2f\t%s\t%s\t%s\t%s", BuiltInRegistries.ENTITY_TYPE.getKey(e.getType()), e.getX(), e.getY(), e.getZ(), e.getUUID(), e.getType().getCategory(), e.isPassenger() ? "rides" : e.isInWall() ? "in_wall" : "-", e.getName().getString().replace('\t', ' ')));
        Collections.sort(out); Files.write(Path.of(a[6]), out); LOG.info("DRESS ents {} -> {}", out.size(), a[6]); return 1;
    }

    /** spawn <in> <out>: lines "x y z" (the feet) -> which monsters of ANY mod may appear there by themselves right now: the list of the biome (structures included), the game's placement and light rules (8 tries,
     *  they contain chance), room for the body, and the event that the mega torches answer. Ask at midnight. */
    static int spawn(CommandContext<CommandSourceStack> c, String[] a) throws Exception {
        ServerLevel l = c.getSource().getServer().overworld(); List<String> out = new ArrayList<>(); int n = 0, rule = 0, open = 0; Map<String, Integer> kinds = new TreeMap<>(), stopped = new TreeMap<>(); Set<String> asked = new TreeSet<>();
        for (String q : Files.readAllLines(Path.of(a[0]))) {
            String[] w = q.trim().split("\\s+"); if (w.length < 3) continue; BlockPos p = new BlockPos(Integer.parseInt(w[0]), Integer.parseInt(w[1]), Integer.parseInt(w[2])); n++; Set<String> could = new TreeSet<>(), real = new TreeSet<>();
            for (var d : l.getChunkSource().getGenerator().getMobsAt(l.getBiome(p), l.structureManager(), MobCategory.MONSTER, p).unwrap()) {
                EntityType<?> t = d.type; String k = BuiltInRegistries.ENTITY_TYPE.getKey(t).toString(); asked.add(k); boolean ok = false;
                try {
                    if (!SpawnPlacements.isSpawnPositionOk(t, l, p)) continue;
                    for (int i = 0; i < 8 && !ok; i++) ok = SpawnPlacements.checkSpawnRules(t, l, MobSpawnType.NATURAL, p, l.random);
                    if (!ok || !l.noCollision(t.getSpawnAABB(p.getX() + .5, p.getY(), p.getZ() + .5))) continue;
                    could.add(k); Entity e = t.create(l); if (!(e instanceof Mob mob)) continue; mob.moveTo(p.getX() + .5, p.getY(), p.getZ() + .5, 0, 0); boolean yes = false;
                    for (int i = 0; i < 8 && !yes; i++) yes = net.neoforged.neoforge.event.EventHooks.checkSpawnPosition(mob, l, MobSpawnType.NATURAL);
                    if (yes) real.add(k);
                } catch (Throwable x) { could.add(k + "?" + x.getClass().getSimpleName()); }
            }
            if (!could.isEmpty()) rule++; if (!real.isEmpty()) open++; for (String k : real) kinds.merge(k, 1, Integer::sum); for (String k : could) if (!real.contains(k)) stopped.merge(k, 1, Integer::sum);
            if (!could.isEmpty()) out.add(p.getX() + " " + p.getY() + " " + p.getZ() + "\t" + (real.isEmpty() ? "stopped" : "SPAWN " + String.join(" ", real)));
        }
        out.add("# time " + l.getDayTime() % 24000 + " difficulty " + l.getDifficulty() + " asked kinds " + asked + " really appear " + kinds + " stopped " + stopped);
        Files.write(Path.of(a[1]), out); LOG.info("DRESS spawn {} places, {} kinds asked, dark enough {}, a monster really appears at {} -> {}", n, asked.size(), rule, open, a[1]); return n;
    }

    /** hunger <points>: every colonist has this much food in the body now (60 = full; they go and eat at 2.5 or less) */
    static int hunger(CommandContext<CommandSourceStack> c, String[] a) throws Exception {
        double v = Double.parseDouble(a[0]); int n = 0;
        for (var col : com.minecolonies.api.IMinecoloniesAPI.getInstance().getColonyManager().getAllColonies()) for (var q : col.getCitizenManager().getCitizens()) { q.setSaturation(v); n++; }
        LOG.info("DRESS hunger {} people have {} points of food now", n, v); return n;
    }

    static BlockPos at(String[] a) { return new BlockPos(Integer.parseInt(a[1]), Integer.parseInt(a[2]), Integer.parseInt(a[3])); }
    static ServerPlayer who(CommandContext<CommandSourceStack> c, String n) { ServerPlayer p = c.getSource().getServer().getPlayerList().getPlayerByName(n); if (p == null) throw new IllegalArgumentException("no player " + n); return p; }

    /** dig <player> <x> <y> <z>: he breaks this block, at once; the game's own rules (the rights in a colony) say yes or no */
    static int dig(CommandContext<CommandSourceStack> c, String[] a) {
        ServerPlayer p = who(c, a[0]); BlockPos q = at(a); ServerLevel l = p.serverLevel(); String was = name(l.getBlockState(q)); boolean ok = p.gameMode.destroyBlock(q);
        LOG.info("DRESS dig {} {}: was {}, {}, now {}", a[0], q.toShortString(), was, ok ? "BROKEN" : "REFUSED", name(l.getBlockState(q))); return ok ? 1 : 0;
    }

    /** put <player> <x> <y> <z> <item>: he places this block on top of the block at x y z */
    static int put(CommandContext<CommandSourceStack> c, String[] a) {
        ServerPlayer p = who(c, a[0]); BlockPos q = at(a); ServerLevel l = p.serverLevel(); var h = net.minecraft.world.InteractionHand.MAIN_HAND; var s = new net.minecraft.world.item.ItemStack(BuiltInRegistries.ITEM.get(ResourceLocation.parse(a[4])), 1); p.setItemInHand(h, s); String was = name(l.getBlockState(q.above()));
        var r = p.gameMode.useItemOn(p, l, s, h, new BlockHitResult(Vec3.atCenterOf(q).add(0, .5, 0), Direction.UP, q, false)); String now = name(l.getBlockState(q.above()));
        LOG.info("DRESS put {} {} {}: was {}, {}, now {} ({})", a[0], q.above().toShortString(), a[4], was, now.equals(was) ? "REFUSED" : "PLACED", now, r); p.setItemInHand(h, net.minecraft.world.item.ItemStack.EMPTY); return now.equals(was) ? 0 : 1;
    }

    /** use <player> <x> <y> <z>: he right-clicks this block with an empty hand; which window opens */
    static int use(CommandContext<CommandSourceStack> c, String[] a) {
        ServerPlayer p = who(c, a[0]); BlockPos q = at(a); ServerLevel l = p.serverLevel(); var h = net.minecraft.world.InteractionHand.MAIN_HAND; p.setItemInHand(h, net.minecraft.world.item.ItemStack.EMPTY); p.closeContainer();
        var r = p.gameMode.useItemOn(p, l, net.minecraft.world.item.ItemStack.EMPTY, h, new BlockHitResult(Vec3.atCenterOf(q).add(0, .5, 0), Direction.UP, q, false)); boolean open = p.containerMenu != p.inventoryMenu;
        LOG.info("DRESS use {} {} {}: {} ({}, {})", a[0], q.toShortString(), name(l.getBlockState(q)), open ? "WINDOW OPEN" : "NO WINDOW", r, p.containerMenu.getClass().getSimpleName()); p.closeContainer(); return open ? 1 : 0;
    }
}
