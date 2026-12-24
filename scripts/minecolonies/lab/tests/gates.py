#!/usr/bin/env python3
"""gates.py <pack folder> <files or families, comma> [--turns NONE,R90,..|all] [--late 140,176,0] [--repeat 1] [--goals 40] [--at 9,2,5/12,2,14] [--json f]
Does everybody get through every fence gate and door, wherever the way goes on behind it? Places the finished building, takes every gate
and door in both directions, sends a citizen from in front of it to every place near behind it, and counts who stands still for ever.

Why somebody can: the mod opens a gate only for a citizen who has run against it, and up to 118 ticks later (EntityAIInteractToggleAble 55, 228).
Who gets no further for 120 to 132 ticks has his way moved on by one node, and by one more every 36 ticks, five at most (PathingStuckHandler 34,
51, 104, 201). With ONE gate in reach it is therefore always open in time. Of all gates and doors on his way within 2.24 blocks (to the corner of
the cell) the mod takes one by chance each time, and may shut it again: with a second one in reach (a door opposite, the other leaf of a double
gate) there is no limit to the wait. If the way turns behind the gate he now walks to the side, along the outside of the fence, and there the mod
frees nobody who is less than 3 blocks from where he wants to go (98). In the game he goes to bed in the evening and carries on next morning.
Cures: more than 2.24 blocks between two gates or doors on one way (3 free cells in a straight line), or a full block left and right of the gate.
--late gives the wait in ticks (140 = one node too far, 176 = two, 212 = three), 0 leaves it to chance (then --repeat says how often every way is walked).
Cells are x,y,z of the blueprint file. Exit code 0 = nobody stands still."""
import argparse, collections, json, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import bpio, dry, live, ladders as LD


def passages(b):
    """[(cell, (dx, dz), what)] every fence gate and lower half of a door, with the direction somebody walks through it"""
    out = []
    for y in range(b.sy):
        for z in range(b.sz):
            for x in range(b.sx):
                n, p = bpio.at(b, x, y, z)[:2]
                if n.endswith("_fence_gate") or n.endswith("_door") and p.get("half") == "lower":
                    out.append(((x, y, z), LD.D[p["facing"]], "gate" if n.endswith("gate") else "door"))
    return out


def places(b, ground, gate, d, reach):
    """(where he comes from, [where he can want to go]) for a walk through the gate in direction d; nothing if there is no floor"""
    x, y, z = gate
    inside = lambda c: 0 <= c[0] < b.sx and 0 <= c[1] < b.sy and 0 <= c[2] < b.sz
    stand = lambda c: LD.floor(b, *c) if inside(c) else c[1] == ground
    before = [(x - k * d[0], y, z - k * d[1]) for k in (1, 2, 3)]
    if not stand(before[0]):
        return None, []
    start = before[0]
    for c in before[1:]:
        if not stand(c):
            break
        start = c
    first = (x + d[0], y, z + d[1])
    seen, q, goals = {gate, first}, collections.deque([first]), []
    if not stand(first):
        return start, []
    while q:
        c = q.popleft()
        goals.append(c)
        for dx, dz in LD.D.values():
            for dy in (0, 1, -1):
                n = (c[0] + dx, c[1] + dy, c[2] + dz)
                if n not in seen and max(abs(n[0] - x), abs(n[2] - z)) <= reach and abs(n[1] - y) <= 2 and stand(n):
                    seen.add(n)
                    q.append(n)
                    break
    return start, goals


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("names"); ap.add_argument("--turns", default="NONE"); ap.add_argument("--late", default="140,176,0")
    ap.add_argument("--repeat", type=int, default=1, help="how often every way is walked with --late 0"); ap.add_argument("--goals", type=int, default=40, help="places behind every gate, 0 = all")
    ap.add_argument("--reach", type=int, default=6); ap.add_argument("--at", help="only the gates and doors in these cells, e.g. 9,2,5/12,2,14"); ap.add_argument("--doors", action="store_true", help="the doors too"); ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--parts", type=int, default=1, help="share the places of one file among so many sites")
    ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--limit", type=int, default=2000); ap.add_argument("--json")
    a = ap.parse_args()
    at = {tuple(map(int, c.split(","))) for c in a.at.split("/")} if a.at else None
    root = T.find_pack(a.pack)
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv0 = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv0, root, False)
    sv0.call("loadall %s %s" % (T.q(pack), sv0.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv0.load("loadall.json")["blueprints"]}
    files = []
    for n in a.names.split(","):
        new = [n] if n in info else [p for p in info if p[:-1] == n and p[-1].isdigit()]
        if not new:
            raise SystemExit("no file or family %r" % n)
        files += new
    turns = dry.TURNS if a.turns == "all" else tuple(a.turns.split(","))
    rules, rows, lock = T.Rules(LAB), [], threading.Lock()
    LD.FREE = tuple(set(LD.FREE) | {n.split(":")[1] for n, q in rules.blocks.items() if q["collision"] == "empty" and not q["fluid"]})      # flowers and the like: nobody bumps into them
    live.Town.say = lambda self, *x: None

    def one(town, f, turn, late, part):
        sv = town.sv
        b = bpio.read(open(os.path.join(root, f + ".blueprint"), "rb").read())
        size = (b.sx, b.sy, b.sz)
        if "fundamentals/townhall" in f:
            pos = town.th
        else:
            pos = town.pos(f, (44, 4), turn)
            sv.call("place %s %s %d %d %d %s %d %s" % (T.q(pack), T.q(f), *pos, turn, int(f[-1]) if info[f]["building_type"] and f[-1].isdigit() else 0, town.site.owner), 300)
        bp = T.blueprint(sv, pack, f, turn)
        o = [pos[i] - bp["anchor"][i] for i in range(3)]
        there = {dry.unturn((x, 0, z), size, turn)[0::2]: (x, z) for x in range(-12, bp["size"][0] + 12) for z in range(-12, bp["size"][2] + 12)}
        world = lambda c: [there[(c[0], c[2])][0] + o[0], c[1] + o[1], there[(c[0], c[2])][1] + o[2]]
        cell = lambda p: tuple(dry.unturn([p[i] - o[i] for i in range(3)], size, turn))
        log = lambda l: " ".join(l.split(" ")[:-1] + ["%d,%d,%d" % cell([int(v) for v in l.split(" ")[-1].split(",")])])
        g = town.site.surface + 1 - o[1]
        for gate, axis, what in passages(b):
            if gate not in at if at else what == "door" and not a.doors:
                continue
            for d in (axis, (-axis[0], -axis[1])):
                start, goals = places(b, g, gate, d, a.reach)
                if a.goals and len(goals) > a.goals:
                    goals = LD.spread(goals, a.goals)
                for goal in goals[part::a.parts]:
                    sv.call("way %s %d %d %d %d %d %d %s" % (town.id, *world(start), *world(goal), sv.file("way.json")), 300)
                    r = sv.load("way.json")
                    nodes = [cell(n["at"]) for n in r["nodes"] if not n["corner"]]
                    if not r["reaches"] or gate not in nodes:
                        continue
                    i = nodes.index(gate)
                    if i and (gate[0] - nodes[i - 1][0], gate[2] - nodes[i - 1][2]) != d:
                        continue
                    straight = 0                                                    # cells behind the gate before the way turns
                    while i + straight + 1 < len(nodes) and nodes[i + straight + 1] == (gate[0] + d[0] * (straight + 1), gate[1], gate[2] + d[1] * (straight + 1)):
                        straight += 1
                    turned = i + straight + 1 < len(nodes)
                    for _ in range(a.repeat if late == 0 else 1):
                        sv.call("walk %s %d %d %d %d %d %d %d %s" % (town.id, *world(start), *world(goal), a.limit, sv.file("w.json")), 900)
                        w = sv.load("w.json")
                        t = [l.split(" ") for l in w["trace"]]
                        row = {"file": f, "turn": turn, "gate": gate, "what": what, "way": d, "from": start, "to": goal, "late": late, "straight": straight, "turned": turned,
                               "arrived": w["arrived"], "stuck": w["stuck"], "ticks": w["ticks"], "end": cell(w["end"]), "gates": [log(l) for l in w["gates"]],
                               "planned": [cell(n) for n in w["planned"]], "node": int(t[-1][-1][5:]) if t else None, "trace": [] if w["arrived"] else [" ".join(l) for l in t][-40:]}
                        with lock:
                            rows.append(row)

    def work(late, jobs):
        sv = T.Server(LAB, ctl)
        while True:
            try:
                f, t, part = jobs.get_nowait()
            except queue.Empty:
                break
            town = None
            try:
                hall = "fundamentals/townhall" in f
                town = live.Town(sv, pack, info, rules, "townhall" if hall else "gates", th=int(f[-1]) if hall else 5, citizens=14, rotmir=t)
                one(town, f, t, late, part)
            except Exception as e:
                traceback.print_exc()
                with lock:
                    rows.append({"file": f, "turn": t, "error": str(e)})
                print("%s@%s BROKEN: %s" % (f, t, e), flush=True)
            finally:
                if town:
                    town.close()
        sv.close()

    t0 = time.time()
    try:
        for late in map(int, a.late.split(",")):
            sv0.call("gatelate %d" % late)
            jobs = queue.Queue()
            for f in files:
                for t in turns:
                    for part in range(a.parts):
                        jobs.put((f, t, part))
            ts = [threading.Thread(target=work, args=(late, jobs)) for _ in range(min(a.jobs, jobs.qsize()))]
            [t.start() for t in ts]; [t.join() for t in ts]
            n = collections.defaultdict(collections.Counter)
            for r in rows:
                if r.get("late") == late:
                    k = (r["file"], r["what"], r["gate"], tuple(r["way"]))
                    n[k].update(walks=1, still=not r["arrived"], turned=r["turned"] and r["straight"] < 2)
            for (f, what, gate, d), c in sorted(n.items()):
                print("wait %-4s %-44s %s %s towards %-5s: %3d ways, %3d of them turn behind the next cell, %3d stand still for ever" % (late or "free", f, what, "%d,%d,%d" % gate,
                      next(k for k, v in LD.D.items() if v == d), c["walks"], c["turned"], c["still"]), flush=True)
    finally:
        sv0.call("gatelate 0")
    if a.json:
        json.dump(rows, open(a.json, "w"))
    w = [r for r in rows if "error" not in r]
    broken = len(rows) - len(w)
    print("GATES: %d files, %d orientations, %d walks, %d stand still for ever, %d do not arrive, %d broken, %.0f s" % (len(files), len(turns), len(w), sum(r["stuck"] for r in w),
          sum(not r["arrived"] for r in w), broken, time.time() - t0))
    return 2 if broken else 1 if any(not r["arrived"] for r in w) else 0


if __name__ == "__main__":
    sys.exit(main())
