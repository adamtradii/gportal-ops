package labharness;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.RegisterCommandsEvent;
import net.neoforged.neoforge.event.server.ServerStoppingEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;

/**
 * LAB ONLY. Console commands under "lab" (permission level 4) that drive Structurize and MineColonies on a headless
 * test server. Every command ends in exactly one log line starting with LAB-OK or LAB-FAIL.
 */
@Mod("labharness")
public final class LabHarness {
    public LabHarness(IEventBus modBus) {
        NeoForge.EVENT_BUS.addListener(RegisterCommandsEvent.class, e -> LabCommands.register(e.getDispatcher()));
        NeoForge.EVENT_BUS.addListener(ServerTickEvent.Post.class, e -> {
            RecentPlaces.tick(e.getServer());
            Pending.tick(e.getServer());
            BuildCmds.tick(e.getServer());
            TownCmds.tick(e.getServer());
            WorkCmds.tick(e.getServer());
        });
        NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.server.ServerStartedEvent.class, e -> quietWorld(e.getServer()));
        NeoForge.EVENT_BUS.addListener(ServerStoppingEvent.class, e -> {
            Pending.clear();
            RecentPlaces.clear();
            BuildCmds.clear();
            TownCmds.stop();
            WorkCmds.stop();
        });
        NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.entity.EntityLeaveLevelEvent.class, e -> {
            if (e.getEntity() instanceof com.minecolonies.api.entity.citizen.AbstractEntityCitizen c && !e.getLevel().isClientSide) {
                StringBuilder sb = new StringBuilder();
                StackTraceElement[] st = new Throwable().getStackTrace();
                for (int i = 1; i < st.length && i < 40; i++) {
                    String n = st[i].getClassName();
                    if (n.startsWith("net.neoforged.bus") || n.startsWith("labharness.LabHarness")) {
                        continue;
                    }
                    sb.append(" < ").append(n.substring(n.lastIndexOf('.') + 1)).append('.').append(st[i].getMethodName());
                }
                Util.LOG.info("lab-trace citizen " + c.getCivilianID() + " leaves the world at " + c.blockPosition().toShortString() + " health=" + c.getHealth()
                    + " reason=" + c.getRemovalReason() + (sb.length() > 900 ? sb.substring(0, 900) : sb.toString()));
            }
        });
        NeoForge.EVENT_BUS.addListener(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Post.class, e -> {
            if (e.getEntity() instanceof com.minecolonies.api.entity.citizen.AbstractEntityCitizen c) {
                BuildCmds.hurt(c, e.getSource().getMsgId(), e.getNewDamage());
            }
        });
        Util.LOG.info("labharness 1.0 loaded: LAB ONLY test harness, console commands under 'lab'");
    }

    /** Nothing in the lab world may change by itself while a test looks at it: no random ticks, no weather, always mid-morning. */
    private static void quietWorld(net.minecraft.server.MinecraftServer server) {
        net.minecraft.world.level.GameRules rules = server.getGameRules();
        rules.getRule(net.minecraft.world.level.GameRules.RULE_RANDOMTICKING).set(0, server);
        rules.getRule(net.minecraft.world.level.GameRules.RULE_WEATHER_CYCLE).set(false, server);
        rules.getRule(net.minecraft.world.level.GameRules.RULE_DAYLIGHT).set(false, server);
        rules.getRule(net.minecraft.world.level.GameRules.RULE_DOMOBSPAWNING).set(false, server);
        server.overworld().setDayTime(2000);
        Util.LOG.info("labharness: random ticks, weather, daylight cycle and mob spawning are off; time is 2000");
    }
}
