"""A real builder citizen of a colony builds pieces of the pack from the plan and upgrades them, checked after every level.

  python3 live.py <pack dir> <scenario>[,<scenario>..] [--json out.json]

A scenario is one of SCENARIOS, a hut family ("military/archery"), a piece without a hut ("decorations/base/water_tower"), "all" (every
family that no scenario covers) or "pieces" (every piece without a hut that a builder can be asked for).
Any of these with @R90, @R180, @R270, @MIR_NONE, @MIR_R90 .. behind it is built turned or mirrored (not the scenarios with several huts).
One thread and one bare site per scenario. Materials: the mod's own creative switch (requestSystem.creativeresolve).
It is always day on the lab server, so a builder who hangs does so for ever. --nights lets the sun move and gives the people beds: a real
builder goes home every evening and starts again the next morning.
"""
import argparse, collections, json, os, queue, re, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

STEP = 2000                      # ticks between two looks at a builder at work


NEEDS = {}                       # file -> items the placement handlers ask a builder for


def parse_item(i):
    return i.split("[")[0]


def compare(town, *what):
    """labtest's comparison with the blueprint, without the traces of people: a gate that somebody has walked through (the hinge of its top
    row says whether it is open, AbstractBlockGate.toggleGate, so it stays changed for good), a door or a rack of a tower that the
    barracks leave alone (placeholder cells) while its guards go in and out, and a furnace that burns"""
    n0 = len(town.out.items)
    T.check_placed(town.ctx, town.out, town.site, *what)
    bare = lambda state: re.sub(r"(hinge|open)=\w+", "", str(state))
    used = [i for i in town.out.items[n0:] if i["kind"] == "STATE" and str(i["expected"]).startswith("minecolonies:gate_") and bare(i["expected"]) == bare(i["found"])]
    if used:
        town.out.notes["gate blocks used by a citizen"] += len(used)
    same = lambda state: re.sub(r"(open|variant)=\w+", "", str(state))
    lived = [i for i in town.out.items[n0:] if i["kind"] == "KEEP" and re.search(r"(_door|rack)\[", str(i["found"]))
             and same(i["found"]) == same(str(i["note"]).partition("stood there before: ")[2])]
    if lived:
        town.out.notes["doors and racks of a tower in use"] += len(lived)
    cold = lambda state: re.sub(r"lit=\w+", "", str(state))
    burns = [i for i in town.out.items[n0:] if i["kind"] == "STATE" and re.search(r"(furnace|smoker)\[", str(i["expected"])) and cold(i["expected"]) == cold(i["found"])]
    if burns:
        town.out.notes["furnaces a worker has lit"] += len(burns)
    town.out.items[n0:] = [i for i in town.out.items[n0:] if i not in used and i not in lived and i not in burns]


def gates(town, file, rotmir, pos, bp):
    """the state of every gate (minecolonies:gate_*) of a building as it stands in the world: [(name, box, rows, verdict)]; rows from
    the top down, o = open, x = shut, . = no gate block; the top row of a column shows it with its hinge (AbstractBlockGate.toggleGate)"""
    sx, sy, sz = bp["size"]
    cells = {(i % sx, i // sx // sz, i // sx % sz) for i, c in enumerate(bp["blocks"]) if bp["palette"][c].startswith("minecolonies:gate_")}
    if not cells:
        return []
    now = town.before(pos, bp)
    o = [pos[i] - bp["anchor"][i] for i in range(3)]
    out, todo = [], set(cells)
    while todo:
        seed = min(todo)
        group, edge = {seed}, [seed]
        while edge:
            x, y, z = edge.pop()
            for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                n = (x + d[0], y + d[1], z + d[2])
                if n in todo and n not in group:
                    group.add(n)
                    edge.append(n)
        todo -= group
        cols, ys = sorted({(x, z) for x, _, z in group}), sorted({y for _, y, _ in group}, reverse=True)
        rows, marks = [], collections.Counter()
        for y in ys:
            row = ""
            for x, z in cols:
                state = now["palette"][now["blocks"][(y * sz + z) * sx + x]]
                if not state.startswith("minecolonies:gate_"):
                    row += "."
                elif y == ys[0]:
                    row += "O" if "hinge=right" in state else "X"
                else:
                    row += "o" if "open=true" in state else "x"
                marks[row[-1].lower()] += 1
            rows.append(row)
        verdict = "SHUT" if marks["x"] == len(group) else "OPEN" if marks["o"] == len(group) else "GONE" if marks["."] == len(group) else "MIXED"
        box = [[o[i] + f(c[i] for c in group) for i in range(3)] for f in (min, max)]
        out.append(("gate at %s" % (min(group),), box, rows, verdict))
        town.say("%s %s %s: %s, rows from the top %s" % (file, rotmir, out[-1][0], verdict, " ".join(rows)))
    town.facts.setdefault("gates", []).append([file, rotmir, [[g[0], g[2], g[3]] for g in out]])
    return out


def mend_gates(town, file, rotmir, pos, level, files, builder):
    """raiders take one gate away, the owner presses Repair: for each gate of the building"""
    bp = town.bp(file, rotmir)
    for name, box, rows, verdict in gates(town, file, rotmir, pos, bp):
        town.say(town.sv.call("fill %d %d %d %d %d %d minecraft:air" % (*box[0], *box[1])))
        gates(town, file + " after the raid", rotmir, pos, bp)
        before = town.before(pos, bp)
        town.say(town.sv.call("repair %d %d %d" % tuple(pos), 300))
        t = town.wait(pos, level, 200000, file + " repair of the " + name, builder)
        town.times.append([file + " repair", t])
        n0 = len(town.out.items)
        compare(town, file, rotmir, pos, level, files, bp, before)
        town.say("%s repaired: %d findings" % (file, len(town.out.items) - n0))
        gates(town, file + " repaired", rotmir, pos, bp)


class Town:
    nights = False
    slow = False                 # no research: citizens walk as in a young colony (and a builder works slower)

    def __init__(self, sv, pack, info, rules, name, th=5, citizens=8, skill=0, rotmir="NONE"):
        self.sv, self.name, self.rotmir = sv, name, rotmir
        self.site = T.Site.lease(sv, bare=True)
        self.site.mark()
        self.out = T.Findings(name)
        self.ctx = T.Ctx(sv, pack, info, rules, self.site, None)
        self.ctx.upgrade_items_ok = self.ctx.people = True
        self.log = []
        self.areas = {}
        self.seen = set()
        self.pack = pack
        self.asked, self.times, self.hurt, self.printed, self.jumped, self.trouble, self.facts = [], [], 0, 0, 0, [], {}
        s = self.site
        s.clean()
        turn = rotmir if name.startswith(("townhall", "newcolony")) else "NONE"
        if th:
            self.th = self.paste("fundamentals/townhall%d" % th, (40, 40), th, turn)
        else:                                    # only the hut block, set by hand, and the colony founded on it
            self.th = self.pos("fundamentals/townhall1", (40, 40), turn)
            self.say(sv.call("foundhall %s %s %d %d %d %s %s" % (T.q(pack), T.q("fundamentals/townhall1"), *self.th, turn, s.owner), 300))
        self.id = T.kv(sv.call("colonyat %d %d" % (self.th[0], self.th[2])))["id"]
        self.say(sv.call("activate %s on" % self.id))
        # citizens walk everywhere on the site, not only near the huts ('lab flat' releases the chunks again)
        sv.ctl.send("forceload add %d %d %d %d" % (s.x0 - 48, s.z0 - 48, s.x0 + T.PLOT + 47, s.z0 + T.PLOT + 47))
        if not self.slow:
            self.say(sv.call("research %s" % self.id))
        for _ in range(20):                      # the chunks around the town hall need some ticks until entities may appear
            sv.call("ticks 40")
            line = sv.call("citizens %s %d" % (self.id, citizens))
            if int(T.kv(line)["now"]) >= citizens:
                break
        self.say(line)
        if skill:
            self.say(sv.call("skills %s %d" % (self.id, skill)))
        if self.nights:
            self.paste("fundamentals/residence5", (0, 74), 5)
            sv.call("ticks 1200")
            st = self.status()
            self.say("%d of %d citizens have a home" % (sum(bool(c["home"]) for c in st["citizens"]), len(st["citizens"])))

    def say(self, *a):
        line = " ".join(str(x) for x in a)
        self.log.append(line)
        print("%s %-12s %s" % (time.strftime("%H:%M:%S"), self.name, line[:1500]), flush=True)

    def bp(self, file, rotmir="NONE"):
        return T.blueprint(self.sv, self.pack, file, rotmir)

    def pos(self, file, at, rotmir="NONE"):
        b = self.bp(file, rotmir)
        a = b["anchor"]
        p = [self.site.x0 + at[0] + a[0], self.site.surface + b["anchor_above_surface"], self.site.z0 + at[1] + a[2]]
        self.areas[T.re.sub(r"\d+$", "", file.split("/")[-1])] = ([p[i] - a[i] for i in range(3)], b["size"])
        return p

    def cell(self, w):
        """a place in the world as a cell of the building it belongs to (up to 3 blocks beside it)"""
        best = None
        for name, (o, size) in self.areas.items():
            c = [w[i] - o[i] for i in range(3)]
            off = max(max(-c[i], c[i] - size[i] + 1, 0) for i in (0, 2))
            if off <= 3 and (best is None or off < best[0]):
                best = (off, "%s %d,%d,%d" % (name, *[int(v // 1) for v in c]))
        return best[1] if best else "%d %d %d (open ground)" % tuple(int(v // 1) for v in w)

    def paste(self, file, at, level, rotmir="NONE"):
        pos = self.pos(file, at, rotmir)
        self.sv.call("place %s %s %d %d %d %s %d %s" % (T.q(self.pack), T.q(file), *pos, rotmir, level, self.site.owner), 300)
        return pos

    def hire(self, pos):
        line = self.sv.call("hire %d %d %d" % tuple(pos))
        self.say(line)
        return line

    def status(self):
        self.sv.call("status %s %s" % (self.id, self.sv.file("status.json")))
        return self.sv.load("status.json")

    def look(self, st, builder=None):
        who = [c for c in st["citizens"] if c["job"] and (builder is None or c["work"] == list(builder))]
        orders = ["%s %s left=%s" % (o["path"], o["stage"], o["resources"]) for o in st["work_orders"]]
        want = [a for a in st["asked"] if a["last_tick"] >= st["age"] - 5]          # still on the colony's list
        return "%s | orders %s | open requests %s" % (
            ["%s#%d %s/%s at %s holds %s" % (c["job"], c["id"], c["job_state"], c.get("ai_state"), c["pos"], c.get("holds")) for c in who], orders,
            [(a["what"], a["state"]) for a in want][:6])

    def wait(self, pos, level, max_ticks, what, builder=None):
        """until the building at pos has the level and no work order is left; a look at the colony every STEP ticks"""
        spent, last, same = 0, None, 0
        t0 = time.time()
        while spent < max_ticks:
            try:
                line = self.sv.call("waitlevel %d %d %d %d %d" % (*pos, level, STEP), 900)
                w = int(T.kv(line).get("ticks", 0))
                self.say("%s done after %d ticks, %.0f s" % (what, spent + w, time.time() - t0))
                return spent + w
            except RuntimeError as e:
                if "ticks" not in str(e):
                    raise
            spent += STEP
            st = self.status()
            mark = json.dumps([[o["stage"], o["resources"]] for o in st["work_orders"]] + [c["pos"] for c in st["citizens"] if c["job"] == "builder"])
            same = same + 1 if mark == last else 0
            last = mark
            if same in (3, 10) or spent % (STEP * 10) == 0:
                self.say("%s: %s%d ticks: %s" % (what, "THE BUILDER HAS NOT MOVED FOR %d TICKS, " % (same * STEP) if same >= 3 else "", spent, self.look(st, builder)))
            if same >= 14:
                break
        self.say("%s NOT DONE after %d ticks: %s" % (what, spent, self.look(self.status(), builder)))
        self.out.add("BUILD", what, "NONE", None, "the builder finishes it", self.look(self.status(), builder)[:600])
        return None

    def before(self, pos, bp):
        a, s = bp["anchor"], bp["size"]
        m = [pos[i] - a[i] for i in range(3)]
        self.sv.call("blocks %d %d %d %d %d %d %s" % (*m, m[0] + s[0] - 1, m[1] + s[1] - 1, m[2] + s[2] - 1, self.sv.file("live_before.json")))
        return self.sv.load("live_before.json")

    def note_asked(self, file, bp):
        """what was asked for since the last call, against the items the blueprint needs"""
        st = self.status()
        new = [a for i, a in enumerate(st["asked"]) if (a["what"], a["first_tick"], tuple(a["stacks"]), str(a["by"])) not in self.seen]
        self.seen |= {(a["what"], a["first_tick"], tuple(a["stacks"]), str(a["by"])) for a in new}
        n, opened = collections.Counter(), []
        for a in new:
            item = a["stacks"][0].split(" x")[0] if a["stacks"] else "?"
            n[(item, a["what"] if a["kind"] != "Stack" else "")] += max(1, a["count"])
            if a["last_tick"] >= st["age"] - 5:
                opened.append(a["what"])
        self.asked.append({"file": file, "asked": [[*k, v] for k, v in sorted(n.items())]})
        need = {parse_item(i): c for i, c in NEEDS.get(file, {}).items()}
        odd = sorted(k[0] + (" (" + k[1] + ")" if k[1] else "") for k in n if k[0] not in need and not k[1])
        tools = sorted(k[1] for k in n if k[1])
        hurt = st["damage"][self.hurt:]
        self.hurt = len(st["damage"])
        return len(n), odd, tools, opened, hurt, st["no_room"]

    def level(self, file, pos, level, files, rotmir="NONE", max_ticks=200000, builder=None, check=True, stands=False):
        """stands: the hut block is there already (level 0), as with the towers of a barracks"""
        bp = self.bp(file, rotmir)
        before = self.before(pos, bp)
        if level <= 1 and not stands:
            try:
                for again in range(10):          # the claim reaches the chunks one by one as they load
                    try:
                        self.say(self.sv.call("build %s %s %d %d %d %s" % (T.q(self.pack), T.q(file), *pos, rotmir), 300))
                        break
                    except RuntimeError as e:
                        if "inside the claim" not in str(e) or again == 9:
                            raise
                        self.sv.call("ticks 200", 300)
            except RuntimeError as e:
                if builder != "self" or "hut placed (level 0)" not in str(e):
                    raise
                self.say("the first builder's hut stands at level 0, now somebody is hired and the Build button is pressed")
                self.hire(pos)
                builder = pos
                self.say(self.sv.call("upgrade %d %d %d" % tuple(pos), 300))
        else:
            self.say(self.sv.call("upgrade %d %d %d" % tuple(pos), 300))
        t = self.wait(pos, level, max_ticks, file, builder)
        n0 = len(self.out.items)
        if check:
            compare(self, file, rotmir, pos, level, files, bp, before)
            if "/miner" in file and level > 1:       # hired at level 1, he digs meanwhile: shaft and first mine level go through the hut's lowest layer
                dug = [i for i in self.out.items[n0:] if i["cell"] and i["cell"][1] == 0]
                self.out.items[n0:] = [i for i in self.out.items[n0:] if i not in dug]
                self.say("%s: %d cells of the lowest layer (y 0) are mine now" % (file, len(dug)))
            self.say("%s checked: %d findings" % (file, len(self.out.items) - n0))
            gates(self, file, rotmir, pos, bp)
        for line in self.out.lines()[self.printed:]:
            print(line, flush=True)
        self.printed = len(self.out.lines())
        kinds, odd, tools, opened, hurt, no_room = self.note_asked(file, bp)
        self.say("%s asked for %d kinds of items; not in the blueprint: %s; tools: %s; still open: %s; no room: %s; hurt: %s" % (
            file, kinds, odd, tools, opened, no_room, [(h["job"], h["source"], h["amount"], h["pos"]) for h in hurt][:8]))
        self.times.append([file, t])
        return t

    def ticks(self, n):
        self.sv.call("ticks %d" % n, 900)

    def record(self, pos):
        self.sv.call("building %d %d %d %s" % (*pos, self.sv.file("rec.json")))
        return self.sv.load("rec.json")

    def courier(self, pos):
        """empties every rack of a building, as a courier would: the test colony has none"""
        for c in self.record(pos)["containers"]:
            self.sv.ctl.send("data merge block %d %d %d {inventory:[%s]}" % (*c["pos"], ",".join(["{}"] * 27)))

    def mine(self, pos):
        self.sv.call("mine %d %d %d %s" % (*pos, self.sv.file("mine.json")))
        return self.sv.load("mine.json")

    def report_trouble(self, what, since=0):
        """damage and teleports of the colony's people since the last call"""
        st = self.status()
        hurt, jumps = st["damage"][self.hurt:], st["jumps"][self.jumped:]
        self.hurt, self.jumped = len(st["damage"]), len(st["jumps"])
        self.say("%s: damage %s" % (what, [(h["job"], h["source"], h["amount"], h["pos"], h["tick"]) for h in hurt][:12] or "none"))
        self.say("%s: teleports of stuck citizens %s" % (what, [(j["job"], j["job_state"], j["from"], j["to"], j["tick"]) for j in jumps][:12] or "none"))
        for h in hurt:
            if h.get("trail"):
                steps = [t.split(": ") for t in h["trail"]]
                cells = [(int(t), [float(v) for v in xyz.split()]) for t, xyz in steps]
                self.say("  HURT %s %s %.1f at %s (%s); his way: %s" % (h["job"], h["source"], h["amount"], self.cell(h["pos"]), h["job_state"],
                         " > ".join("%s @%d" % (self.cell(c), t - h["tick"]) for t, c in cells[-14:])))
                self.say("       planned: %s to %s" % (h["path"] and [self.cell(n) for n in h["path"]["nodes_from_2_before_next"]], h["path"] and h["path"]["destination"] and self.cell(h["path"]["destination"])))
        for j in jumps:
            self.say("  MOVED %s (%s) from %s to %s at %d" % (j["job"], j["job_state"], self.cell(j["from"]), self.cell(j["to"]), j["tick"]))
        self.trouble.append({"what": what, "damage": hurt, "jumps": jumps, "age": st["age"], "stuck": st.get("stuck")})
        by = collections.defaultdict(lambda: [0, 0, set(), None])
        for q in st.get("stuck", [])[since:]:
            g = by[tuple(q["pos"])]
            g[0] += 1; g[1] += q["ticks"]; g[2].add(q["job"]); g[3] = g[3] or q
        for pos, (n, ticks, jobs, q) in sorted(by.items(), key=lambda x: -x[1][1])[:15]:
            self.say("  STUCK at %s = %s: %d times, %d ticks in all, %s; exact %s, on the way to %s, nodes %s" % (list(pos), self.cell(pos), n, ticks, sorted(map(str, jobs)), q["exact"],
                     q["path"]["destination"] and self.cell(q["path"]["destination"]), [self.cell(v) for v in q["path"]["nodes_from_2_before_next"]]))
            if q.get("around"):
                self.say("       blocks around him: %s; other citizens within 2 blocks: %s" % (q["around"], q.get("others_within_2")))
        return st, hurt, jumps

    def close(self, keep=False):
        if not keep:
            self.sv.call("activate %s off" % self.id)
            self.site.clean()
            try:
                os.unlink(self.site.dirty_file)
            except FileNotFoundError:
                pass
        self.site.release()


def builder_hut(town, at=(0, 0)):
    pos = town.paste("fundamentals/builder5", at, 5)
    town.hire(pos)
    return pos


def sc_builder(town):
    """a new colony: the first builder builds the own hut, then takes it to level 5"""
    f = "fundamentals/builder"
    pos = town.pos(f + "1", (0, 0))
    for level in range(1, 6):
        town.level(f + str(level), pos, level, 5, builder="self" if level == 1 else pos)


def family(name, at, levels=range(1, 6), files=5):
    def go(town):
        b = builder_hut(town)
        pos = town.pos(name + "1", at, town.rotmir)
        if levels[0] > 1:                                                     # the level before stands already
            town.paste(name + str(levels[0] - 1), at, levels[0] - 1, town.rotmir)
        for level in levels:
            town.level(name + str(level), pos, level, files, town.rotmir, builder=b)
        mend_gates(town, name + str(levels[-1]), town.rotmir, pos, levels[-1], files, b)
    return go


def piece(file):
    """a piece without a hut: the builder is asked for it with the build tool, as a player does"""
    def go(town):
        b = builder_hut(town)
        bp = town.bp(file, town.rotmir)
        at = (44, 4) if bp["size"][2] <= 35 else (T.PLOT - bp["size"][0], 0)       # the town hall stands at 40..71, 40..71
        pos = town.pos(file, at, town.rotmir)
        before = town.before(pos, bp)
        town.say(town.sv.call("build %s %s %d %d %d %s" % (T.q(town.pack), T.q(file), *pos, town.rotmir), 300))
        t = town.wait(pos, 0, 600000, file, b)             # a hangar is 5000 blocks; who hangs is noticed much earlier
        n0 = len(town.out.items)
        compare(town, file, town.rotmir, pos, 0, 1, bp, before)
        town.say("%s checked: %d findings" % (file, len(town.out.items) - n0))
        kinds, odd, tools, opened, hurt, no_room = town.note_asked(file, bp)
        town.say("%s asked for %d kinds of items; not in the blueprint: %s; tools: %s; still open: %s; no room: %s; hurt: %s" % (
            file, kinds, odd, tools, opened, no_room, [(h["job"], h["source"], h["amount"], h["pos"]) for h in hurt][:8]))
        town.times.append([file, t])
    return go


def sc_barracks(town):
    """the builder builds the barracks level by level and after each level takes every tower up to it"""
    b = builder_hut(town)
    f = "military/barracks"
    pos = town.pos(f + "1", (40, 0), town.rotmir)
    towers = {}
    for level in range(1, 6):
        town.level(f + str(level), pos, level, 5, town.rotmir, builder=b)
        kids = town.record(pos)["child_buildings"]
        if len(kids) != min(level, 4):
            town.out.add("REG", f + str(level), town.rotmir, None, "%d towers" % min(level, 4), "%d registered" % len(kids))
        for c in sorted(kids, key=lambda c: c["pos"]):
            p = tuple(c["pos"])
            base = T.re.sub(r"\d*(\.blueprint)?$", "", c["path"])
            for tl in range(towers.get(p, 0) + 1, level + 1):
                town.level(base + str(tl), list(p), tl, c["max_level"], c["rotmir"], builder=b, stands=True)
                towers[p] = tl
        T.still_there(town.ctx, town.out, "barracks", f + str(level), town.rotmir, pos, "a tower changed the barracks")
        T.joined_fences(town.out, f + str(level))
    town.facts["towers"] = {str(k): v for k, v in towers.items()}
    # guards of the barracks and its towers
    for p in towers:
        town.hire(list(p))
    town.ticks(4000)
    st, _, _ = town.report_trouble("guards")
    town.say(town.look(st))


def sc_ring(level, tl, ticks=100000):
    def go(town):
        """a finished barracks with its towers and all their guards on duty"""
        pos = town.paste("military/barracks%d" % level, (40, 0), level)
        for c in town.record(pos)["child_buildings"]:
            base = T.re.sub(r"\d*(\.blueprint)?$", "", c["path"])
            town.sv.call("place %s %s %d %d %d %s %d %s" % (T.q(town.pack), T.q(base + str(tl)), *c["pos"], c["rotmir"], tl, town.site.owner), 300)
            town.hire(c["pos"])
        done = 0
        while done < ticks:
            town.ticks(20000)
            done += 20000
            n = len(town.trouble[-1]["stuck"] or []) if town.trouble else 0
            st, _, _ = town.report_trouble("guards after %d ticks" % done, n)
        town.say(town.look(st))
    return go


def sc_guardsteps(town):
    """barracks and towers in every state an owner passes through (towers one level behind, then level), all guards on duty"""
    pos = town.pos("military/barracks1", (40, 0))
    for level, tl in ((1, 1), (2, 1), (2, 2), (3, 2), (3, 3), (4, 3), (4, 4), (5, 4), (5, 5)):
        town.sv.call("place %s %s %d %d %d NONE %d %s" % (T.q(town.pack), T.q("military/barracks%d" % level), *pos, level, town.site.owner), 300)
        kids = town.record(pos)["child_buildings"]
        for c in kids:
            base = T.re.sub(r"\d*(\.blueprint)?$", "", c["path"])
            if c["level"] < tl:
                town.sv.call("place %s %s %d %d %d %s %d %s" % (T.q(town.pack), T.q(base + str(tl)), *c["pos"], c["rotmir"], tl, town.site.owner), 300)
            town.hire(c["pos"])
        n = len(town.status()["stuck"])
        town.ticks(12000)
        st, _, _ = town.report_trouble("barracks %d with towers %d" % (level, tl), n)
        for c in kids:
            here = [q["pos"] for q in st["citizens"] if q["work"] == c["pos"]]
            town.say("  tower %s: %d guards, now at %s" % (c["pos"], len(here), here))


def sc_forklift(town):
    """a finished warehouse 4 (with the forklift), taken to level 5 by a builder"""
    b = builder_hut(town)
    f = "craftsmanship/storage/warehouse"
    pos = town.paste(f + "4", (74, 0), 4)
    town.sv.call("upgrade %d %d %d" % tuple(pos))
    for i in range(16):
        town.ticks(10000)
        st = town.status()
        if town.record(pos)["level"] == 5:
            break
    town.say("warehouse level %d after %d ticks" % (town.record(pos)["level"], st["age"]))
    for c in st["citizens"]:
        if c["job"] == "builder":
            town.say("builder at %s, path %s" % (c["pos"], c["path"]))
    town.report_trouble("builder")


def sc_plantation(town):
    """plantation 1 to 5 and one field, built by the builder; then the planter works on the field"""
    b = builder_hut(town)
    f = "agriculture/horticulture/plantation"
    pos = town.pos(f + "1", (40, 0))
    for level in range(1, 6):
        town.level(f + str(level), pos, level, 5, builder=b)


def sc_plantfield(town, days=10):
    """two plantation fields built by the builder beside a finished plantation; then the planter works on them for ten days of the
    game, with the sun moving (he looks at each field once a day) and with random ticks as near a player (plants grow)"""
    b = builder_hut(town)
    pos = town.paste("agriculture/horticulture/plantation5", (40, 0), 5)
    sv = town.sv
    fields = (("agriculture/fields/sugar_cane", (70, 0)), ("agriculture/fields/cactus", (70, 20)))
    for field, at in fields:
        fpos = town.pos(field, at)
        bp = town.bp(field)
        before = town.before(fpos, bp)
        town.say(sv.call("build %s %s %d %d %d NONE" % (T.q(town.pack), T.q(field), *fpos), 300))
        town.wait(fpos, 0, 200000, field, b)
        n0 = len(town.out.items)
        compare(town, field, "NONE", fpos, 0, 1, bp, before)
        town.say("%s checked: %d findings" % (field, len(town.out.items) - n0))
        kinds, odd, tools, opened, hurt, no_room = town.note_asked(field, bp)
        town.say("%s asked for %d kinds of items; not in the blueprint: %s; tools: %s; still open: %s; no room: %s" % (field, kinds, odd, tools, opened, no_room))
    town.hire(pos)
    s = town.site
    box = "%d %d %d %d %d %d" % (s.x0, s.surface - 2, s.z0, s.x0 + T.PLOT - 1, s.surface + 12, s.z0 + T.PLOT - 1)
    town.say(sv.call("grow %s 3" % box))
    sv.ctl.send("gamerule doDaylightCycle true")
    try:
        for day in range(1, days + 1):
            sv.call("watch %s 24000 %s" % (town.id, sv.file("watch.json")), 900)
            w = sv.load("watch.json")
            c = [c for c in w["citizens"] if c["job"] == "planter"][0]
            where = collections.Counter()
            for x, y, z, n in c["places"]:
                where[town.cell([x, y, z]).split(" ")[0] if town.cell([x, y, z])[0].isalpha() else "elsewhere"] += n
            states = [(k.replace("PLANTATION_", ""), n) for k, n in sorted(c["job_states"].items(), key=lambda x: -x[1])[:6]]
            sv.call("building %d %d %d %s" % (*pos, sv.file("b.json")))
            nbt = json.dumps(sv.load("b.json")).replace('\\"', '"')
            got = {k.split(".")[-1]: int(n) for k, n in T.re.findall(r'id:"(item_obtained[^"]*)",stat:\[\{quantity:(\d+)', nbt)}
            town.say("day %d: states %s; at %s; harvest so far %s" % (day, states, dict(where.most_common(5)), got))
            town.facts.setdefault("days", []).append({"states": c["job_states"], "places": c["places"], "where": where, "got": got, "jumps": w["jumps"][-5:]})
    finally:
        sv.ctl.send("gamerule doDaylightCycle false")
        sv.ctl.send("time set 2000")
        sv.call("grow %s 0" % box)
    sv.call("colony %s %s" % (town.id, sv.file("colony.json")))
    for e in sv.load("colony.json")["extensions"]:
        town.say("field %s at %s = %s: worked by %s, %d planting places" % (e["type"], e["pos"], town.cell(e["pos"]), e.get("building"), len(e.get("working_positions") or [])))
    for field, at in fields:
        fpos = town.pos(field, at)
        n0 = len(town.out.items)
        T.still_there(town.ctx, town.out, "field", field, "NONE", fpos, "changed while the planter worked on it")
        crops = [i for i in town.out.items[n0:] if any(k in str(i) for k in ("found minecraft:sugar_cane", "found minecraft:cactus", "'minecraft:sugar_cane", "'minecraft:cactus"))]
        town.say("%s: %d cells hold crops now" % (field, len(crops)), str(town.out.items[n0:n0 + 1])[:300])
        town.out.items[n0:] = [i for i in town.out.items[n0:] if i not in crops]
    st, _, _ = town.report_trouble("planter")
    town.say(town.look(st))


def sc_quarry(kind, at, miner_at):
    def go(town):
        """the builder builds the yard, the quarrier of a miner's hut digs the pit down to its last layer"""
        b = builder_hut(town)
        f = "infrastructure/mineshafts/" + kind
        pos = town.pos(f + "1", at)
        town.level(f + "1", pos, 1, 1, builder=b)
        shaft = f + "shaft1"
        sbp = town.bp(shaft)
        down = [pos[0], pos[1] - 2, pos[2]]
        before = town.before(down, sbp)
        hut = town.paste("fundamentals/miner5", miner_at, 5)
        town.say(town.sv.call("hirejob %d %d %d quarrier" % tuple(hut)))      # one worker per miner's hut: a miner or a quarrier
        town.hire(pos)
        spent = 0
        while spent < 1600000:
            town.ticks(STEP * 2)
            spent += STEP * 2
            q = town.mine(pos)
            if q["finished"]:
                break
            if spent % (STEP * 100) == 0:
                town.courier(pos)
            if spent % (STEP * 10) == 0:
                st = town.status()
                town.say("%d ticks: %s" % (spent, town.look(st)))
        town.facts["dug_ticks"] = spent
        town.facts["finished"] = q["finished"]
        town.say("pit finished=%s after about %d ticks" % (q["finished"], spent))
        if not q["finished"]:
            town.out.add("BUILD", shaft, "NONE", None, "the quarrier finishes the pit", town.look(town.status())[:600])
        compare(town, shaft, "NONE", down, 0, 1, sbp, before)
        T.still_there(town.ctx, town.out, "yard", f + "1", "NONE", pos, "the pit changed the yard above it")
        kinds, odd, tools, opened, hurt, no_room = town.note_asked(shaft, sbp)
        town.say("asked for %d kinds; not in the blueprint %s; tools %s; still open %s; no room %s" % (kinds, odd, tools, opened, no_room))
        town.report_trouble("quarrier")
    return go


def dig(town, hut, level, want, max_ticks=400000):
    """until 'want' tunnels of the mine level are done"""
    spent, last, same = 0, None, 0
    while spent < max_ticks:
        town.ticks(STEP)
        spent += STEP
        m = town.mine(hut)
        n = m["levels"][level]["built"] if len(m["levels"]) > level else 0
        if n >= want:
            break
        st = town.status()
        who = [c for c in st["citizens"] if c["job"] == "miner"]
        mark = json.dumps([n, [c["pos"] for c in who], len(m["levels"])])
        same = same + 1 if mark == last else 0
        last = mark
        if spent % (STEP * 10) == 0 or same == 5:
            town.say("mine level %d: %d tunnels, levels %s; %s" % (level, n, [l["depth"] for l in m["levels"]], town.look(st)))
        if same >= 15:
            town.out.add("BUILD", MINER_WAY, "NONE", None, "the miner keeps digging", town.look(st)[:600])
            break
    return spent


MINER_WAY = "infrastructure/mineshafts"


def sc_miner(level, each=8, levels=None):
    def go(town):
        """a real miner digs the shaft and tunnels on every mine level, the deepest first"""
        f = "fundamentals/miner%d" % level
        hut = town.paste(f, (20, 8), level)
        town.hire(hut)
        # the shaft: every mine level the hut level allows
        spent, m = 0, None
        limit = {1: 48, 2: 16, 3: -16, 4: -100, 5: -100}[level]
        t0 = time.time()
        while spent < 600000:
            town.ticks(STEP)
            spent += STEP
            m = town.mine(hut)
            if spent % (STEP * 10) == 0:
                town.say("%d ticks: levels %s; %s" % (spent, [l["depth"] for l in m["levels"]], town.look(town.status())))
            if any(l["built"] > 0 for l in m["levels"]):
                break
            if levels and len(m["levels"]) >= levels:
                break
        town.say("shaft with levels %s after %d ticks, %.0f s" % ([l["depth"] for l in m["levels"]], spent, time.time() - t0))
        town.report_trouble("shaft")
        town.facts["levels"] = [l["depth"] for l in m["levels"]]
        if not m["levels"]:
            town.out.add("BUILD", f, "NONE", None, "the miner digs a mine level", town.look(town.status())[:600])
            return
        deep = len(m["levels"]) - 1
        for i in range(deep, max(-1, deep - 3), -1):
            if i != deep:
                town.say(town.sv.call("minelevel %d %d %d %d" % (*hut, i), 900))
            t = dig(town, hut, i, each)
            town.say("mine level %d (y %d): %d tunnels after %d ticks" % (i, m["levels"][i]["depth"], town.mine(hut)["levels"][i]["built"], t))
            town.report_trouble("tunnels of mine level %d" % i)
            check_mine(town, hut, "after mine level %d" % i)
        st = town.status()
        town.say(town.look(st))
        n0 = len(town.out.items)
        T.still_there(town.ctx, town.out, "hut", f, "NONE", hut, "the miner's work changed the hut")
        low = [i for i in town.out.items[n0:] if i["cell"][1] == 0]                  # the first mine level reaches into the hut's lowest layer
        town.out.items[n0:] = [i for i in town.out.items[n0:] if i["cell"][1] != 0]
        town.say("hut after the digging: %d cells of its lowest layer (y 0) are mine now, %d other cells changed" % (len(low), len(town.out.items) - n0))
        for line in town.out.lines()[town.printed:]:
            print(line, flush=True)
        town.printed = len(town.out.lines())
    return go


def check_mine(town, hut, when):
    """every finished tunnel and shaft piece against its blueprint, cell by cell; lanterns counted by themselves"""
    m = town.mine(hut)
    lad, cob = m["ladder"], m["cobble"]
    v = (lad[0] - cob[0], lad[2] - cob[2])
    rot = {(1, 0): "R90", (0, 1): "R180", (-1, 0): "R270", (0, -1): "NONE"}[v]
    cx, cz = lad[0] + 3 * v[0], lad[2] + 3 * v[1]
    n0, pieces, lamps, dark = len(town.out.items), collections.Counter(), 0, []
    done = []
    for l in m["levels"]:
        done.append(("infrastructure/mineshafts/minermainshaft", rot, [cx, l["depth"], cz]))
        for n in l["nodes"]:
            if n["status"] == "COMPLETED" and n["style"] not in ("SHAFT", "LADDER_BACK"):
                done.append((n["piece"], n["rotmir"], [n["x"], l["depth"], n["z"]]))
    for piece, r, at in done:
        pieces[piece.split("/")[-1]] += 1
        T.still_there(town.ctx, town.out, "tunnel", piece, r, at, "dug by the miner, looked at " + when, True)
        bp = town.bp(piece, r)
        lit = [i for i, c in enumerate(bp["blocks"]) if "lantern" in bp["palette"][c]]
        now = town.before(at, bp)
        for i in lit:
            lamps += 1
            if "lantern" not in now["palette"][now["blocks"][i]]:
                dark.append((piece.split("/")[-1], r, at))
    town.say("%s: %d pieces %s, %d findings, lanterns %d of %d burn%s" % (
        when, len(done), dict(pieces), len(town.out.items) - n0, lamps - len(dark), lamps, "; dark: %s" % dark[:8] if dark else ""))
    town.facts.setdefault("mine", []).append({"when": when, "pieces": dict(pieces), "lanterns": lamps, "dark": dark})


def sc_guards(name, job_key, levels=range(1, 6)):
    def go(town):
        """every level of a training building with all its trainees at work"""
        f = "military/" + name
        pos = town.pos(f + "1", (20, 0))
        for level in levels:
            town.paste(f + str(level), (20, 0), level)
            town.hire(pos)
            sv = town.sv
            sv.call("watch %s 8000 %s" % (town.id, sv.file("watch.json")), 900)
            w = sv.load("watch.json")
            rec = town.record(pos)
            stats = sorted(set(T.re.findall(r'(arrows_[a-z]+|levels_gained[^",}]*)', rec["nbt"])))
            for c in w["citizens"]:
                if c["job"] and job_key in c["job"]:
                    top = sorted(c["job_states"].items(), key=lambda x: -x[1])[:7]
                    town.say("%s%d: %s#%d %s; %d places; holds %s" % (name, level, c["job"], c["id"], top, len(c["places"]), sorted(c["held"].items(), key=lambda x: -x[1])[:3]))
            st, _, _ = town.report_trouble("%s%d" % (name, level))
            i = rec["nbt"].find("arrows_fired")
            town.say("%s%d stats: %s" % (name, level, rec["nbt"][max(0, i - 200):i + 300] if i >= 0 else stats))
            town.facts[f + str(level)] = {"watch": w["citizens"], "asked": w["asked"], "nbt": rec["nbt"]}
            T.still_there(town.ctx, town.out, "training", f + str(level), "NONE", pos, "changed while guards trained in it")
    return go


def sc_control(town):
    """an official pack's hut built and upgraded the same way: which blueprint path does the mod keep?"""
    b = builder_hut(town)
    pack, f = "Medieval Oak", "fundamentals/residence"
    bp = T.blueprint(town.sv, pack, f + "1", "NONE")
    a = bp["anchor"]
    pos = [town.site.x0 + 40 + a[0], town.site.surface + bp["anchor_above_surface"], town.site.z0 + 5 + a[2]]
    town.say(town.sv.call("build %s %s %d %d %d NONE" % (T.q(pack), T.q(f + "1"), *pos), 300))
    for level in (1, 2, 3):
        if level > 1:
            town.say(town.sv.call("upgrade %d %d %d" % tuple(pos), 300))
        town.wait(pos, level, 200000, "%s %s%d" % (pack, f, level), b)
        rec = town.record(pos)
        town.say("CONTROL %s level %s: the mod keeps the path %r (record path %r)" % (pack, rec["level"], rec.get("te_path"), rec.get("path")))
        town.facts["path at level %d" % level] = [rec["level"], rec.get("te_path"), rec.get("path")]


def sc_townhall(start=1):
    """a colony founded with a town hall of level <start>; the builder upgrades it to the top"""
    def go(town):
        b = builder_hut(town)
        for level in range(start + 1, 6):
            town.level("fundamentals/townhall%d" % level, town.th, level, 5, town.rotmir, builder=b)
    return go


def sc_newcolony(town):
    """the first orders of every game: the town hall's block is set by hand (level 0) and the colony founded, beside it the first builder's
    hut; the builder builds his own hut, then town hall 1, takes his hut to level 2 and then the town hall"""
    f, h = "fundamentals/builder", "fundamentals/townhall"
    pos = town.pos(f + "1", (0, 0))
    town.level(f + "1", pos, 1, 5, builder="self")
    town.level(h + "1", town.th, 1, 5, town.rotmir, builder=pos, stands=True)
    town.level(f + "2", pos, 2, 5, builder=pos)
    town.level(h + "2", town.th, 2, 5, town.rotmir, builder=pos)


SCENARIOS = {
    "newcolony": sc_newcolony,
    "control": sc_control, "townhall": sc_townhall(), "townhall3": sc_townhall(3),
    "barracks": sc_barracks, "guards5": sc_ring(5, 5), "guards4": sc_ring(4, 4), "guards3": sc_ring(3, 3), "guardsteps": sc_guardsteps, "forklift": sc_forklift,
    "plantation": sc_plantation, "plantfield": sc_plantfield,
    "simplequarry": sc_quarry("simplequarry", (40, 0), (72, 0)),
    "mediumquarry": sc_quarry("mediumquarry", (72, 0), (20, 40)),
    "miner1": sc_miner(1), "miner3": sc_miner(3, 6, 6), "miner5": sc_miner(5, 6, 8),
    "archery": sc_guards("archery", "archer"), "archery_alone": sc_guards("archery", "archer", (5,)),
    "combatacademy": sc_guards("combatacademy", "combat"),
    "builder": sc_builder,
    "residence": family("fundamentals/residence", (40, 0)),
    "warehouse": family("craftsmanship/storage/warehouse", (74, 0)),
}


def expand(name, info):
    """a family of huts ("military/archery", or "military/archery:4-5" = level 3 is placed, 4 and 5 are built), "all" (every family with levels
    that no scenario of its own covers), a piece or "pieces" """
    name, _, some = name.partition(":")
    if name == "pieces" or name in info and not info[name]["building_type"]:
        # not by a builder: the pits and tunnels (quarrier, miner), the camp and the ship (placed with an item)
        out = [p for p, b in info.items() if not b["building_type"] and (p == name or name == "pieces" and "/mineshafts/" not in p and "/supplies/" not in p)]
        SCENARIOS.update((p, piece(p)) for p in out)
        return out
    fams = collections.OrderedDict()
    for p, b in info.items():
        if b["building_type"] and p[-1].isdigit():
            fams.setdefault(p[:-1], []).append(p)
    skip = {"fundamentals/builder", "fundamentals/townhall", "military/barracks", "military/barrackstower"}
    out = []
    for f, ps in fams.items():
        if (name == "all" and f not in skip) or f == name:
            a, _, z = some.partition("-")
            levels = range(int(a), int(z or a) + 1) if some else range(1, len(ps) + 1)
            key = f + (":" + some if some else "")
            SCENARIOS[key] = family(f, (74, 0) if f.endswith(("warehouse", "mediumquarry")) else (40, 0), levels=levels, files=len(ps))
            out.append(key)
    if not out:
        raise SystemExit("no scenario or family %r" % name)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack"); ap.add_argument("scenarios"); ap.add_argument("--json"); ap.add_argument("--keep", action="store_true")
    ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--skill", type=int, default=0); ap.add_argument("--rate", type=int, default=100)
    ap.add_argument("--nights", action="store_true", help="days and nights, and a residence with beds (for the whole server)")
    ap.add_argument("--slow", action="store_true", help="a young colony: nothing researched, everybody walks at the plain speed")
    args = ap.parse_args()
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % args.rate)
    Town.slow = args.slow
    if args.nights:
        Town.nights = True
        ctl.send("gamerule doDaylightCycle true")
    sv = T.Server(LAB, ctl)
    root = T.find_pack(args.pack)
    # the barracks names the pack its towers come from; everything else runs from a renamed copy beside another version of the pack
    pack, lease = T.stage_pack(sv, root, any(n.partition("@")[0] in ("all", "barracks", "guardsteps", "guards3", "guards4", "guards5") for n in args.scenarios.split(",")))
    sv.call("loadall %s %s" % (T.q(pack), sv.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv.load("loadall.json")["blueprints"]}
    print("pack", pack, sv.call("creative on"), flush=True)
    sv.call("needs %s %s" % (T.q(pack), sv.file("needs.json")), 300)
    NEEDS.update(sv.load("needs.json")["files"])
    rules = T.Rules(LAB)
    result = {}

    def run(name, rotmir):
        t0 = time.time()
        label = name + ("" if rotmir == "NONE" else "@" + rotmir)
        town = None
        s = T.Server(LAB, ctl)
        try:
            town = Town(s, pack, info, rules, name, th={"newcolony": 0, "townhall": 1, "townhall3": 3}.get(name, 5), skill=args.skill, citizens={"archery_alone": 1, "guardsteps": 24, "guards5": 24, "guards4": 20, "guards3": 14}.get(name, 8), rotmir=rotmir)
            town.name = label
            SCENARIOS[name](town)
        except Exception as e:
            traceback.print_exc()
            print("LIVE %s: BROKEN: %s" % (label, e), flush=True)
            result[label] = {"error": str(e)}
        if town:
            for line in town.out.lines()[town.printed:]:
                print(line)
            print("LIVE %s: %s findings, notes %s, %.0f s" % (label, len(town.out.items), dict(town.out.notes), time.time() - t0), flush=True)
            result.setdefault(label, {}).update(items=town.out.items, notes=dict(town.out.notes), log=town.log, asked=town.asked, times=town.times, trouble=town.trouble, facts=town.facts, records=town.ctx.records)
            try:
                town.close(args.keep)
            except Exception:
                traceback.print_exc()
        s.close()

    todo = queue.Queue()
    for n in args.scenarios.split(","):
        n, _, turn = n.partition("@")
        for m in (expand(n, info) if n not in SCENARIOS else [n]):
            todo.put((m, turn or "NONE"))

    def work():
        while True:
            try:
                n, turn = todo.get_nowait()
            except queue.Empty:
                return
            run(n, turn)
            if args.json:
                with lock:
                    json.dump(result, open(args.json, "w"))

    lock = threading.Lock()
    ts = [threading.Thread(target=work) for _ in range(min(args.jobs, todo.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    if args.nights:
        ctl.send("gamerule doDaylightCycle false")
        ctl.send("time set 2000")
    if args.json:
        json.dump(result, open(args.json, "w"))


if __name__ == "__main__":
    main()
