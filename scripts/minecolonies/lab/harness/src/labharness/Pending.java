package labharness;

import com.ldtteam.structurize.management.Manager;
import com.ldtteam.structurize.util.ChangeStorage;
import com.ldtteam.structurize.util.ITickedWorldOperation;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Iterator;
import java.util.List;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;

/**
 * Work that ends some ticks after the command returned: placements queued in Structurize's Manager, "lab wait"
 * requests and polled conditions ("lab waitlevel"). Everything runs on the server thread (ServerTickEvent.Post).
 */
final class Pending {
    /** Ticks after which a queued placement that has not finished is reported as failed. */
    static final int PLACE_TIMEOUT_TICKS = 20 * 60 * 10;

    interface Finish {
        /** @return the text for the LAB-OK line */
        String run() throws Exception;
    }

    interface Poll {
        /** @return the text for the LAB-OK line once the condition holds, else null */
        String check(int waitedTicks) throws Exception;
    }

    /** Wraps a Structurize operation so the harness knows when the Manager has finished exactly this one. */
    static final class TrackedOp implements ITickedWorldOperation {
        private final ITickedWorldOperation inner;
        volatile boolean done;
        volatile Throwable error;
        int applies;

        TrackedOp(ITickedWorldOperation inner) {
            this.inner = inner;
        }

        @Override
        public boolean apply(ServerLevel world) {
            try {
                applies++;
                if (inner.apply(world)) {
                    done = true;
                    return true;
                }
                return false;
            } catch (Throwable t) {
                // Never let a broken blueprint take the server tick down: drop the operation and report it.
                error = t;
                done = true;
                return true;
            }
        }

        @Override
        public ChangeStorage getChangeStorage() {
            return inner.getChangeStorage();
        }
    }

    private static final class Entry {
        final String sub;
        final TrackedOp op;
        final Finish finish;
        final Poll poll;
        final int startTick;
        final int timeoutTicks;

        Entry(String sub, TrackedOp op, Finish finish, Poll poll, int startTick, int timeoutTicks) {
            this.sub = sub;
            this.op = op;
            this.finish = finish;
            this.poll = poll;
            this.startTick = startTick;
            this.timeoutTicks = timeoutTicks;
        }
    }

    private static final List<Entry> PLACEMENTS = new ArrayList<>();
    private static final List<Entry> POLLS = new ArrayList<>();
    private record Wait(String sub, int start) {
    }

    private static final List<Wait> WAITS = new ArrayList<>();
    private static Field poolField;
    private static boolean poolFieldFailed;

    private Pending() {
    }

    static TrackedOp queue(String sub, MinecraftServer server, ITickedWorldOperation operation, Finish finish) {
        TrackedOp op = new TrackedOp(operation);
        PLACEMENTS.add(new Entry(LabCommands.sub(sub), op, finish, null, server.getTickCount(), PLACE_TIMEOUT_TICKS));
        Manager.addToQueue(op);
        return op;
    }

    static void poll(String sub, MinecraftServer server, int timeoutTicks, Poll poll) {
        POLLS.add(new Entry(LabCommands.sub(sub), null, null, poll, server.getTickCount(), timeoutTicks));
    }

    static void requestWait(MinecraftServer server) {
        WAITS.add(new Wait(LabCommands.sub("wait"), server.getTickCount()));
    }

    static int placementsInFlight() {
        return PLACEMENTS.size();
    }

    /** Size of Structurize's private operation queue, or -1 if it cannot be read. */
    static int managerQueueSize() {
        if (poolFieldFailed) {
            return -1;
        }
        try {
            if (poolField == null) {
                Field f = Manager.class.getDeclaredField("scanToolOperationPool");
                f.setAccessible(true);
                poolField = f;
            }
            return ((Collection<?>) poolField.get(null)).size();
        } catch (Throwable t) {
            poolFieldFailed = true;
            Util.LOG.warn("labharness: cannot read Structurize Manager queue by reflection, 'lab wait' only tracks its own placements", t);
            return -1;
        }
    }

    static void clear() {
        PLACEMENTS.clear();
        POLLS.clear();
        WAITS.clear();
    }

    static void tick(MinecraftServer server) {
        int now = server.getTickCount();
        if (!PLACEMENTS.isEmpty()) {
            for (Iterator<Entry> it = PLACEMENTS.iterator(); it.hasNext(); ) {
                Entry e = it.next();
                if (e.op.done) {
                    it.remove();
                    try {
                        if (e.op.error != null) {
                            throw e.op.error;
                        }
                        Util.ok(e.sub, e.finish.run() + " ticks=" + (now - e.startTick));
                    } catch (Throwable t) {
                        Util.fail(e.sub, t);
                    }
                } else if (now - e.startTick > e.timeoutTicks) {
                    it.remove();
                    Util.fail(e.sub, "placement still queued after " + (now - e.startTick) + " ticks (Manager queue=" + managerQueueSize() + ")");
                }
            }
        }
        if (!POLLS.isEmpty()) {
            for (Iterator<Entry> it = POLLS.iterator(); it.hasNext(); ) {
                Entry e = it.next();
                int waited = now - e.startTick;
                try {
                    String msg = e.poll.check(waited);
                    if (msg != null) {
                        it.remove();
                        Util.ok(e.sub, msg + " ticks=" + waited);
                    } else if (waited > e.timeoutTicks) {
                        it.remove();
                        Util.fail(e.sub, "timeout after " + waited + " ticks");
                    }
                } catch (Throwable t) {
                    it.remove();
                    Util.fail(e.sub, t);
                }
            }
        }
        if (!WAITS.isEmpty() && PLACEMENTS.isEmpty()) {
            int q = managerQueueSize();
            if (q <= 0) {
                for (Wait w : WAITS) {
                    Util.ok(w.sub(), "queue=" + (q < 0 ? "unknown" : "0") + " placements=0 ticks=" + (now - w.start()));
                }
                WAITS.clear();
            }
        }
    }
}
