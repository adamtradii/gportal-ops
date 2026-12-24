package labharness;

import com.minecolonies.core.entity.pathfinding.RecentTargetCache;
import java.lang.reflect.Field;
import java.util.ArrayDeque;
import java.util.Map;
import java.util.Queue;
import net.minecraft.core.BlockPos;
import net.minecraft.server.MinecraftServer;

/**
 * Where a path search ended costs 50 points more for the next searches, for 200 seconds of the computer's clock (RecentTargetCache): two
 * citizens do not crowd one place. This lab runs up to 50 times as fast as the game, so a place would stay out of favour for hours of
 * game time, and a test would never send anybody to the same good (or bad) place twice. Here the places are forgotten after the 4000
 * ticks that 200 seconds last in a game that runs at its normal speed.
 */
final class RecentPlaces {
    static final int TICKS = 4000;

    private record Old(Object info, BlockPos pos, int tick) {
    }

    private static final ArrayDeque<Old> OLD = new ArrayDeque<>();
    private static final Map<BlockPos, Object> CACHE = get("cache");
    private static final Queue<Object> NEW = get("expiries");
    private static Field where;

    private RecentPlaces() {
    }

    @SuppressWarnings("unchecked")
    private static <T> T get(String name) {
        try {
            Field f = RecentTargetCache.class.getDeclaredField(name);
            f.setAccessible(true);
            return (T) f.get(null);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("RecentTargetCache has changed: " + e, e);
        }
    }

    /** every tick: takes the list of what has to be forgotten from the mod, which would go by the clock */
    static void tick(MinecraftServer server) {
        int now = server.getTickCount();
        for (Object info = NEW.poll(); info != null; info = NEW.poll()) {
            try {
                if (where == null) {
                    where = info.getClass().getDeclaredField("pos");
                    where.setAccessible(true);
                }
                OLD.add(new Old(info, (BlockPos) where.get(info), now));
            } catch (ReflectiveOperationException e) {
                throw new IllegalStateException("RecentTargetCache has changed: " + e, e);
            }
        }
        while (!OLD.isEmpty() && OLD.peek().tick + TICKS <= now) {
            Old o = OLD.poll();
            CACHE.remove(o.pos, o.info);
        }
    }

    static void forget(BlockPos pos) {
        CACHE.remove(pos);
    }

    /** forgets every place in the box that is not in keep */
    static void forget(BlockPos low, BlockPos high, java.util.Set<BlockPos> keep) {
        CACHE.keySet().removeIf(p -> p.getX() >= low.getX() && p.getX() <= high.getX() && p.getZ() >= low.getZ() && p.getZ() <= high.getZ() && !keep.contains(p));
    }

    static void clear() {
        CACHE.clear();
        NEW.clear();
        OLD.clear();
    }
}
