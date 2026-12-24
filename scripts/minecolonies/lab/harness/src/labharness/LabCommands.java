package labharness;

import com.mojang.brigadier.Command;
import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.ArgumentBuilder;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import java.util.List;
import net.minecraft.commands.CommandSourceStack;
import net.minecraft.commands.Commands;
import net.minecraft.core.BlockPos;

/** The "lab" command tree. Permission level 4, usable from the console with no player online. */
final class LabCommands {
    interface Body {
        /** @return text for the LAB-OK line, or null when the result line is logged later (queued work) */
        String run(CommandContext<CommandSourceStack> c) throws Throwable;
    }

    private LabCommands() {
    }

    static void register(CommandDispatcher<CommandSourceStack> d) {
        LiteralArgumentBuilder<CommandSourceStack> lab = Commands.literal("lab").requires(s -> s.hasPermission(4));
        addAll(lab);
        // lab tag <tag> <sub> ...: the same commands, answered with "LAB-OK #<tag> <sub> ..." / "LAB-FAIL #<tag> <sub> ...".
        // Several callers can send commands at the same time and pick out their own answers without any lock.
        ArgumentBuilder<CommandSourceStack, ?> tag = Commands.argument("tag", StringArgumentType.word());
        addAll(tag);
        lab.then(Commands.literal("tag").then(tag));
        d.register(lab);
    }

    private static void addAll(ArgumentBuilder<CommandSourceStack, ?> lab) {
        lab.then(chain(List.of(Commands.literal("packs")), c -> run("packs", c, PackCmds::packs)));
        lab.then(chain(List.of(Commands.literal("reloadpacks")), c -> run("reloadpacks", c, PackCmds::reloadPacks)));
        lab.then(chain(List.of(Commands.literal("loadall"), str("pack"), greedy("outfile")), c -> run("loadall", c, PackCmds::loadAll)));

        lab.then(chain(List.of(Commands.literal("blueprint"), str("pack"), str("path"), word("rotmir"), greedy("outfile")),
            c -> run("blueprint", c, PackCmds::blueprint)));

        // lab place "<pack>" "<path>" x y z <rotmir> <level> [<owner>]
        ArgumentBuilder<CommandSourceStack, ?> level = Commands.argument("level", IntegerArgumentType.integer(0, 9))
            .executes(c -> run("place", c, PlaceCmds::place))
            .then(word("owner").executes(c -> run("place", c, PlaceCmds::place)));
        lab.then(link(List.of(Commands.literal("place"), str("pack"), str("path"), num("x"), num("y"), num("z"), word("rotmir")), level));
        lab.then(chain(List.of(Commands.literal("match"), str("pack"), str("path"), num("x"), num("y"), num("z"), word("rotmir"), greedy("outfile")),
            c -> run("match", c, MatchCmd::match)));
        lab.then(chain(List.of(Commands.literal("build"), str("pack"), str("path"), num("x"), num("y"), num("z"), word("rotmir")),
            c -> run("build", c, BuildCmds::build)));
        lab.then(chain(List.of(Commands.literal("wait")), c -> run("wait", c, PlaceCmds::waitQueue)));
        lab.then(chain(List.of(Commands.literal("ticks"), Commands.argument("n", IntegerArgumentType.integer(1, 72000))), c -> run("ticks", c, PlaceCmds::ticks)));
        lab.then(chain(List.of(Commands.literal("waitlevel"), num("x"), num("y"), num("z"),
            Commands.argument("level", IntegerArgumentType.integer(0, 9)), Commands.argument("max_ticks", IntegerArgumentType.integer(1, 2000000))),
            c -> run("waitlevel", c, BuildCmds::waitLevel)));
        lab.then(chain(List.of(Commands.literal("activate"), num("id"), word("mode")), c -> run("activate", c, BuildCmds::activate)));
        lab.then(chain(List.of(Commands.literal("creative"), word("mode")), c -> run("creative", c, BuildCmds::creative)));
        lab.then(chain(List.of(Commands.literal("citizens"), num("id"), num("n")), c -> run("citizens", c, BuildCmds::citizens)));
        lab.then(chain(List.of(Commands.literal("hire"), num("x"), num("y"), num("z")), c -> run("hire", c, BuildCmds::hire)));
        lab.then(chain(List.of(Commands.literal("hirejob"), num("x"), num("y"), num("z"), word("job")), c -> run("hirejob", c, BuildCmds::hireJob)));
        lab.then(chain(List.of(Commands.literal("research"), num("id")), c -> run("research", c, BuildCmds::research)));
        lab.then(chain(List.of(Commands.literal("upgrade"), num("x"), num("y"), num("z")), c -> run("upgrade", c, BuildCmds::upgrade)));
        lab.then(chain(List.of(Commands.literal("repair"), num("x"), num("y"), num("z")), c -> run("repair", c, BuildCmds::repair)));
        lab.then(chain(List.of(Commands.literal("status"), num("id"), greedy("outfile")), c -> run("status", c, BuildCmds::status)));
        lab.then(chain(List.of(Commands.literal("watch"), num("id"), Commands.argument("ticks", IntegerArgumentType.integer(1, 2000000)), greedy("outfile")),
            c -> run("watch", c, BuildCmds::watch)));
        lab.then(chain(List.of(Commands.literal("supplies"), str("pack"), str("path"), num("x"), num("y"), num("z"), word("rotmir"), word("owner")),
            c -> run("supplies", c, SupplyCmds::supplies)));
        lab.then(chain(List.of(Commands.literal("needs"), str("pack"), greedy("outfile")), c -> run("needs", c, NeedsCmd::needs)));
        lab.then(chain(List.of(Commands.literal("skills"), num("id"), Commands.argument("skill", IntegerArgumentType.integer(1, 99))),
            c -> run("skills", c, BuildCmds::skills)));
        lab.then(chain(List.of(Commands.literal("mine"), num("x"), num("y"), num("z"), greedy("outfile")), c -> run("mine", c, BuildCmds::mine)));
        lab.then(chain(List.of(Commands.literal("walk"), num("id"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"),
            Commands.argument("ticks", IntegerArgumentType.integer(1, 72000)), greedy("outfile")), c -> run("walk", c, BuildCmds::walk)));
        lab.then(chain(List.of(Commands.literal("honey"), num("x"), num("y"), num("z")), c -> run("honey", c, BuildCmds::honey)));
        lab.then(chain(List.of(Commands.literal("gatelate"), Commands.argument("ticks", IntegerArgumentType.integer(0, 10000))), c -> run("gatelate", c, BuildCmds::gateLate)));
        lab.then(chain(List.of(Commands.literal("dry"), num("id"), str("pack"), str("path"), num("x"), num("y"), num("z"), word("rotmir"), num("clear"), num("tries"),
            num("comes"), num("sample"), num("every"), greedy("outfile")), c -> run("dry", c, DryCmds::dry)));
        lab.then(chain(List.of(Commands.literal("foundhall"), str("pack"), str("path"), num("x"), num("y"), num("z"), word("rotmir"), word("owner")),
            c -> run("foundhall", c, BuildCmds::foundHall)));
        lab.then(chain(List.of(Commands.literal("way"), num("id"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"), greedy("outfile")),
            c -> run("way", c, StepCmds::way)));
        lab.then(chain(List.of(Commands.literal("steps"), num("id"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"), greedy("outfile")),
            c -> run("steps", c, StepCmds::steps)));
        lab.then(chain(List.of(Commands.literal("grow"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"),
            Commands.argument("speed", IntegerArgumentType.integer(0, 4096))), c -> run("grow", c, BuildCmds::grow)));
        lab.then(chain(List.of(Commands.literal("walkable"), num("x1"), num("z1"), num("x2"), num("z2")), c -> run("walkable", c, ApproachCmd::walkable)));
        lab.then(chain(List.of(Commands.literal("approach"), num("x"), num("y"), num("z"), num("x1"), num("z1"), num("x2"), num("z2"),
            Commands.argument("dist", IntegerArgumentType.integer(1, 64)), Commands.argument("repeats", IntegerArgumentType.integer(1, 50)), greedy("outfile")),
            c -> run("approach", c, ApproachCmd::approach)));
        lab.then(chain(List.of(Commands.literal("minelevel"), num("x"), num("y"), num("z"), Commands.argument("level", IntegerArgumentType.integer(0, 99))),
            c -> run("minelevel", c, BuildCmds::mineLevel)));
        lab.then(chain(List.of(Commands.literal("colony"), num("id"), greedy("outfile")), c -> run("colony", c, ColonyCmds::colonyById)));

        lab.then(chain(List.of(Commands.literal("dump"), greedy("outfile")), c -> run("dump", c, ColonyCmds::dump)));
        lab.then(chain(List.of(Commands.literal("building"), num("x"), num("y"), num("z"), greedy("outfile")), c -> run("building", c, ColonyCmds::buildingAt)));
        lab.then(chain(List.of(Commands.literal("colonyat"), num("x"), num("z")), c -> run("colonyat", c, ColonyCmds::colonyAt)));
        lab.then(chain(List.of(Commands.literal("claim"), num("x"), num("z"), Commands.argument("range", IntegerArgumentType.integer(0, 10))),
            c -> run("claim", c, ColonyCmds::claim)));
        lab.then(chain(List.of(Commands.literal("delcolony"), num("id")), c -> run("delcolony", c, ColonyCmds::deleteColony)));
        lab.then(chain(List.of(Commands.literal("reset")), c -> run("reset", c, ColonyCmds::reset)));

        lab.then(chain(List.of(Commands.literal("blocks"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"), greedy("outfile")),
            c -> run("blocks", c, WorldCmds::blocks)));
        lab.then(chain(List.of(Commands.literal("clear"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2")),
            c -> run("clear", c, WorldCmds::clear)));
        lab.then(chain(List.of(Commands.literal("flat"), num("x1"), num("z1"), num("x2"), num("z2")), c -> run("flat", c, WorldCmds::flat)));
        lab.then(chain(List.of(Commands.literal("fill"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"), greedy("blockstate")),
            c -> run("fill", c, WorldCmds::fill)));
        lab.then(chain(List.of(Commands.literal("shapecheck"), num("x1"), num("y1"), num("z1"), num("x2"), num("y2"), num("z2"), greedy("outfile")),
            c -> run("shapecheck", c, ShapeCheck::shapecheck)));
        lab.then(chain(List.of(Commands.literal("registry"), greedy("outfile")), c -> run("registry", c, RegistryCmd::registry)));

        // a living town (tests/town)
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("player"), word("name"), num("x"), num("y"), num("z")), c -> run("town player", c, TownCmds::player)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("found"), num("x"), num("y"), num("z")), c -> run("town found", c, TownCmds::found)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("research")), c -> run("town research", c, TownCmds::research)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("stock"), num("x"), num("y"), num("z"), greedy("file")), c -> run("town stock", c, TownCmds::stock)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("seeds"), greedy("items")), c -> run("town seeds", c, TownCmds::seeds)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("paths")), c -> run("town paths", c, TownCmds::paths)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("children"), Commands.argument("n", IntegerArgumentType.integer(1, 200))), c -> run("town children", c, TownCmds::children)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("people"), greedy("outfile")), c -> run("town people", c, TownCmds::people)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("watch"), word("mode")), c -> run("town watch", c, TownCmds.Watch::command)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("watched"), greedy("outfile")), c -> run("town watched", c, TownCmds.Watch::report)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("prep"), Commands.argument("saturation", IntegerArgumentType.integer(0, 20))), c -> run("town prep", c, WorkCmds::prep)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("supply"), word("mode")), c -> run("town supply", c, WorkCmds::supply)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("orders"), Commands.argument("n", IntegerArgumentType.integer(1, 50))), c -> run("town orders", c, WorkCmds::orders)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("orderstate"), greedy("outfile")), c -> run("town orderstate", c, WorkCmds::state)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("routes"), Commands.argument("step", IntegerArgumentType.integer(1, 200)), greedy("outfile")), c -> run("town routes", c, RouteCmds::routes)));
        lab.then(chain(List.of(Commands.literal("town"), Commands.literal("spots"), greedy("file")), c -> run("town spots", c, RouteCmds::spots)));
    }

    /** Runs a command body; every outcome ends in one LAB-OK or LAB-FAIL line (now, or later for queued work). */
    static int run(String name, CommandContext<CommandSourceStack> c, Body body) {
        String sub = name;
        try {
            sub = "#" + StringArgumentType.getString(c, "tag") + " " + name;
        } catch (IllegalArgumentException untagged) {
            // plain "lab <sub> ..."
        }
        SUB.set(sub);
        try {
            String msg = body.run(c);
            if (msg != null) {
                Util.ok(sub, msg);
            }
            return 1;
        } catch (Throwable t) {
            Util.fail(sub, t);
            return 0;
        } finally {
            SUB.remove();
        }
    }

    /** What the running command's result line starts with: "place", or "#tag place" for a tagged command. */
    private static final ThreadLocal<String> SUB = new ThreadLocal<>();

    /** For work that ends later (Pending): the name its result line must carry. */
    static String sub(String name) {
        String s = SUB.get();
        return s == null ? name : s;
    }

    private static ArgumentBuilder<CommandSourceStack, ?> chain(List<ArgumentBuilder<CommandSourceStack, ?>> nodes, Command<CommandSourceStack> exec) {
        ArgumentBuilder<CommandSourceStack, ?> last = nodes.get(nodes.size() - 1).executes(exec);
        return link(nodes.subList(0, nodes.size() - 1), last);
    }

    private static ArgumentBuilder<CommandSourceStack, ?> link(List<ArgumentBuilder<CommandSourceStack, ?>> nodes, ArgumentBuilder<CommandSourceStack, ?> last) {
        for (int i = nodes.size() - 1; i >= 0; i--) {
            last = nodes.get(i).then(last);
        }
        return last;
    }

    private static ArgumentBuilder<CommandSourceStack, ?> str(String name) {
        return Commands.argument(name, StringArgumentType.string());
    }

    private static ArgumentBuilder<CommandSourceStack, ?> word(String name) {
        return Commands.argument(name, StringArgumentType.word());
    }

    private static ArgumentBuilder<CommandSourceStack, ?> greedy(String name) {
        return Commands.argument(name, StringArgumentType.greedyString());
    }

    private static ArgumentBuilder<CommandSourceStack, ?> num(String name) {
        return Commands.argument(name, IntegerArgumentType.integer());
    }

    static String s(CommandContext<CommandSourceStack> c, String name) {
        return StringArgumentType.getString(c, name);
    }

    static int i(CommandContext<CommandSourceStack> c, String name) {
        return IntegerArgumentType.getInteger(c, name);
    }

    static BlockPos p(CommandContext<CommandSourceStack> c, String x, String y, String z) {
        return new BlockPos(i(c, x), i(c, y), i(c, z));
    }

    static BlockPos boxMin(CommandContext<CommandSourceStack> c) {
        return new BlockPos(Math.min(i(c, "x1"), i(c, "x2")), Math.min(i(c, "y1"), i(c, "y2")), Math.min(i(c, "z1"), i(c, "z2")));
    }

    static BlockPos boxMax(CommandContext<CommandSourceStack> c) {
        return new BlockPos(Math.max(i(c, "x1"), i(c, "x2")), Math.max(i(c, "y1"), i(c, "y2")), Math.max(i(c, "z1"), i(c, "z2")));
    }
}
