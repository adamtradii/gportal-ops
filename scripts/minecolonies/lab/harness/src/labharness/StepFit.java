package labharness;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.pathfinder.Node;
import net.minecraft.world.phys.AABB;

/** Does a colonist's body (0.6 wide, 1.8 high, jumps 1.25) get through every step of a path the mod found? Real block shapes; doors and gates count as open. */
final class StepFit {
    private static final double R = 0.299;
    private static final double H = 1.8;
    private static final double JUMP = 1.25;
    private static final double EPS = 1.0E-4;

    private final ServerLevel world;
    private final Map<String, String> seen = new HashMap<>();
    private final Map<String, Integer> uses = new HashMap<>();
    private final Map<String, String> example = new TreeMap<>();
    private final Map<BlockPos, List<AABB>> boxes = new HashMap<>();

    StepFit(ServerLevel world) {
        this.world = world;
    }

    int checked() {
        return seen.size();
    }

    int bad() {
        return example.size();
    }

    private List<AABB> boxesAt(BlockPos p) {
        List<AABB> l = boxes.get(p);
        if (l == null) {
            BlockState s = world.getBlockState(p);
            l = new ArrayList<>();
            if (!(s.getBlock() instanceof DoorBlock) && !(s.getBlock() instanceof FenceGateBlock)) {
                for (AABB b : s.getCollisionShape(world, p).toAabbs()) {
                    l.add(b.move(p));
                }
            }
            boxes.put(p.immutable(), l);
        }
        return l;
    }

    private List<AABB> around(double x, double y0, double y1, double z) {
        AABB q = new AABB(x - R, y0, z - R, x + R, y1, z + R);
        List<AABB> out = new ArrayList<>();
        for (int bx = (int) Math.floor(x - R); bx <= (int) Math.floor(x + R); bx++) {
            for (int bz = (int) Math.floor(z - R); bz <= (int) Math.floor(z + R); bz++) {
                for (int by = (int) Math.floor(y0) - 1; by <= (int) Math.floor(y1); by++) {
                    for (AABB b : boxesAt(new BlockPos(bx, by, bz))) {
                        if (b.intersects(q)) {
                            out.add(b);
                        }
                    }
                }
            }
        }
        return out;
    }

    private boolean free(double x, double y, double z) {
        return around(x, y + EPS, y + H - EPS, z).isEmpty();
    }

    /** tops of what lies under the body between two heights */
    private List<Double> tops(double x, double z, double from, double to) {
        List<Double> l = new ArrayList<>();
        for (AABB b : around(x, from - 0.01, to + 0.01, z)) {
            if (b.maxY >= from - EPS && b.maxY <= to + EPS && !l.contains(b.maxY)) {
                l.add(b.maxY);
            }
        }
        l.sort((p, q) -> Double.compare(q, p));
        return l;
    }

    /** standing height at a node: NaN = nothing to stand on (corner of a jump, ladder), -inf = no room */
    private double stand(Node n) {
        double x = n.x + 0.5;
        double z = n.z + 0.5;
        List<Double> l = tops(x, z, n.y - 1.0, n.y + 0.6);
        for (double h : l) {
            if (free(x, h, z)) {
                return h;
            }
        }
        return l.isEmpty() ? Double.NaN : Double.NEGATIVE_INFINITY;
    }

    private boolean ladder(Node n) {
        return world.getBlockState(new BlockPos(n.x, n.y, n.z)).getBlock() instanceof LadderBlock || world.getBlockState(new BlockPos(n.x, n.y - 1, n.z)).getBlock() instanceof LadderBlock;
    }

    void path(net.minecraft.world.level.pathfinder.Path p, String route) {
        Node prev = null;
        double hp = 0;
        for (int i = 0; i < p.getNodeCount(); i++) {
            Node n = p.getNode(i);
            if (ladder(n)) {
                prev = null;
                continue;
            }
            String key = n.x + "," + n.y + "," + n.z;
            double h = stand(n);
            if (Double.isNaN(h)) {
                continue;
            }
            if (h == Double.NEGATIVE_INFINITY) {
                note(key, "no room to stand", n, null, route);
                prev = null;
                continue;
            }
            if (prev != null) {
                String k2 = prev.x + "," + prev.y + "," + prev.z + ">" + key;
                String r = seen.get(k2);
                if (r == null) {
                    r = move(prev.x + 0.5, hp, prev.z + 0.5, n.x + 0.5, h, n.z + 0.5);
                    seen.put(k2, r);
                }
                if (!r.isEmpty()) {
                    note(k2, r, n, prev, route);
                }
            }
            prev = n;
            hp = h;
        }
    }

    private String move(double ax, double ha, double az, double bx, double hb, double bz) {
        double len = Math.max(Math.abs(bx - ax), Math.abs(bz - az));
        if (len < 0.01) {
            return "";
        }
        double px = -(bz - az) / len;
        double pz = (bx - ax) / len;
        String why = "";
        for (double side : new double[] {0, 0.19, -0.19}) {
            double takeoff = ha;
            why = "";
            int steps = (int) Math.round(len * 10);
            for (int i = 1; i < steps && why.isEmpty(); i++) {
                double f = (double) i / steps;
                double s = side * Math.min(1, 4 * Math.min(f, 1 - f));
                double x = ax + (bx - ax) * f + px * s;
                double z = az + (bz - az) * f + pz * s;
                boolean ok = free(x, ha, z) || hb <= takeoff + JUMP && free(x, hb, z);
                for (double t : tops(x, z, Math.min(ha, hb) - 0.01, takeoff + JUMP)) {
                    if (free(x, t, z)) {
                        ok = true;
                        takeoff = Math.max(takeoff, t);
                        break;
                    }
                }
                if (!ok) {
                    why = "blocked on the way";
                }
            }
            if (why.isEmpty() && hb > takeoff + JUMP) {
                why = "step too high: " + (hb - takeoff);
            }
            if (why.isEmpty()) {
                return "";
            }
        }
        return why;
    }

    private String at(int x, int y, int z) {
        return Util.stateStr(world.getBlockState(new BlockPos(x, y, z))).replace("minecraft:", "");
    }

    private void note(String key, String why, Node n, Node prev, String route) {
        uses.merge(key, 1, Integer::sum);
        example.computeIfAbsent(key, k -> why + " | floor " + at(n.x, n.y - 1, n.z) + " | feet " + at(n.x, n.y, n.z) + " | head " + at(n.x, n.y + 1, n.z)
            + (prev == null ? "" : " | from floor " + at(prev.x, prev.y - 1, prev.z) + " feet " + at(prev.x, prev.y, prev.z) + " head " + at(prev.x, prev.y + 1, prev.z)) + " | " + route);
    }

    JsonArray report() {
        JsonArray a = new JsonArray();
        example.forEach((k, v) -> {
            JsonObject o = new JsonObject();
            o.addProperty("step", k);
            o.addProperty("why", v);
            o.addProperty("uses", uses.get(k));
            a.add(o);
        });
        return a;
    }
}
