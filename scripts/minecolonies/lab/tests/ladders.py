"""Every ladder of a pack: does a real citizen get up and down it?
  python3 ladders.py <pack dir> [--only a,b] [--jobs 5] [--repeats 1] [--slow] [--list] [--json f]

The mod (1.1.1368, MinecoloniesAdvancedPathNavigate.handleLadders) lets a climber leave a ladder only when he is seen less than 0.1 above
the last rung, but he rises 0.1176 a tick. Whether he is ever seen there depends on the height he starts from:
  from the front he lands first and climbs from the floor itself: an odd climb (top rung minus floor) hits it, an even one always misses;
  from the side he catches the ladder in mid-jump, about 0.53 up: climbs of 3, 5 and 7 hit it by a hair, 9, 11 and 13 miss.
Who misses it goes on pressing against the block that carries the ladder. The mod frees him after about 100 ticks, but not when his goal
is less than 3 blocks away: there he hangs for good, and a builder never finishes the building. So the walks here end at every place
within 3 blocks of the ladder's upper and lower end, and at three places on every floor or landing in between. A ladder whose top rung is level with the feet on the upper floor has no such last
step and is safe, but only once it is complete: the builder must be able to place that rung from below.
"""
import argparse, collections, json, math, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import bpio

D = {"north": (0, -1), "south": (0, 1), "west": (-1, 0), "east": (1, 0)}
FREE = ("air", "cave_air", "blocksubstitution", "torch", "wall_torch", "ladder", "lever", "rail", "short_grass", "light")
FREE_END = ("_carpet", "_sign", "_button", "_banner", "_torch", "_pressure_plate", "_door", "_fence_gate")
LOW = ("lantern", "campfire", "flower_pot", "candle")


def block(b, x, y, z):
    if not (0 <= x < b.sx and 0 <= y < b.sy and 0 <= z < b.sz):
        return "air", {}
    n, p = b.palette[b.flat[(y * b.sz + z) * b.sx + x]]
    return n.split(":")[1], p


def free(b, x, y, z):
    n, _ = block(b, x, y, z)
    return n in FREE or n.endswith(FREE_END)


def floor(b, x, y, z):
    """a place to stand with the feet in cell y: a full block (or upper slab) below, or a lower slab in the cell itself"""
    n, p = block(b, x, y, z)
    if n.endswith("_slab") and p.get("type") == "bottom":
        return free(b, x, y + 1, z)
    if not (free(b, x, y, z) and free(b, x, y + 1, z)):
        return False
    n, p = block(b, x, y - 1, z)
    return not (n in FREE or n in LOW or n.endswith(FREE_END) or n.endswith(("_fence", "_wall", "_pane", "_bars", "chain", "_trapdoor", "water", "lava"))
                or n.endswith("_slab") and p.get("type") == "bottom")


def ladders(b):
    """[{x, z, y0, y1, facing, low, high, behind}]"""
    out = []
    for z in range(b.sz):
        for x in range(b.sx):
            y = 0
            while y < b.sy:
                n, p = block(b, x, y, z)
                if n != "ladder":
                    y += 1
                    continue
                y0 = y
                while y < b.sy and block(b, x, y, z)[0] == "ladder":
                    y += 1
                y1 = y - 1
                spots = [(x + dx, h, z + dz) for h in range(y0, y1 + 2) for dx, dz in D.values() if floor(b, x + dx, h, z + dz)]
                # up there is where most of the floor is, not the top of a parapet beside the last rung
                area = {c: len(near(b, c)) for c in spots if c[1] >= y1}
                if area:
                    spots.append(max(area, key=lambda c: (area[c], c[1])))
                back = D[p["facing"]]
                bx, bz = x - back[0], z - back[1]
                n2, p2 = block(b, bx, y1 + 1, bz)
                ends = {spots[0][1], spots[-1][1]} if spots else set()
                # one place on every floor or landing in between, not the top of a barrel or of the post behind the last rung
                mid = sorted({c[1]: c for c in spots if c[1] not in ends and c[1] <= y1 and len(near(b, c)) > 1}.values(), key=lambda c: c[1])
                out.append({"x": x, "z": z, "y0": y0, "y1": y1, "facing": p["facing"], "low": spots[0] if spots else None, "high": spots[-1] if spots else None, "mid": mid,
                            "behind": n2 + ("[%s]" % p2["type"] if "type" in p2 else ""), "behind_cell": (bx, y1 + 1, bz)})
    return out


def scan(root):
    out = collections.OrderedDict()
    for d, _, files in sorted(os.walk(root)):
        for f in sorted(files):
            if f.endswith(".blueprint"):
                p = os.path.join(d, f)
                with open(p, "rb") as h:
                    b = bpio.read(h.read())
                l = ladders(b)
                if l:
                    out[os.path.relpath(p, root)[:-10]] = l
    return out


def near(b, start, reach=3.0):
    """every place to stand on the same floor that is less than reach away from start and can be walked to from there"""
    seen, q = [start], collections.deque([start])
    while q:
        c = q.popleft()
        for dx, dz in D.values():
            n = (c[0] + dx, c[1], c[2] + dz)
            if n not in seen and math.dist(n, start) < reach and 0 <= n[0] < b.sx and 0 <= n[2] < b.sz and floor(b, *n):
                seen.append(n)
                q.append(n)
    return seen


def spread(cells, n):
    """n of the places, as far from each other as possible, the farthest from the first one first"""
    out = [max(cells, key=lambda c: math.dist(c, cells[0]))]
    while len(out) < min(n, len(cells)):
        out.append(max((c for c in cells if c not in out), key=lambda c: min(math.dist(c, o) for o in out)))
    return out


def cells(line, o):
    """a line of the walk's trace (tick x y z next=x,y,z ground= push=), the places turned into blueprint cells"""
    t = line.split(" ")
    t[1:4] = ["%.4f" % (float(v) - w) for v, w in zip(t[1:4], o)]
    if t[4] != "next=-":
        t[4] = "next=" + ",".join(str(int(v) - w) for v, w in zip(t[4][5:].split(","), o))
    return " ".join(t)


def main():
    import live
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("--only", default=""); ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--repeats", type=int, default=1); ap.add_argument("--list", action="store_true"); ap.add_argument("--json")
    ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--limit", type=int, default=600)
    ap.add_argument("--slow", action="store_true", help="citizens of a young colony, without the walking research")
    a = ap.parse_args()
    live.Town.slow = a.slow
    root = T.find_pack(a.pack)
    todo = scan(root)
    if a.only:
        todo = {k: v for k, v in todo.items() if any(o in k for o in a.only.split(","))}
    if a.list:
        for f, ls in todo.items():
            for l in ls:
                print("%-46s x %2d z %2d y %2d..%2d facing %-5s low %-12s high %-12s behind the top %s %s" % (f, l["x"], l["z"], l["y0"], l["y1"], l["facing"], l["low"], l["high"], l["behind_cell"], l["behind"]))
        print(len(todo), "files,", sum(map(len, todo.values())), "ladders")
        return 0
    ctl = T.load_labctl(LAB)
    ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv0 = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv0, root, False)
    sv0.call("loadall %s %s" % (T.q(pack), sv0.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv0.load("loadall.json")["blueprints"]}
    rules = T.Rules(LAB)
    jobs = queue.Queue()
    for f in sorted(todo, key=lambda f: -max(l["y1"] for l in todo[f])):
        jobs.put(f)
    rows, bad, t0 = [], 0, time.time()

    def one(town, f):
        with open(os.path.join(root, f + ".blueprint"), "rb") as h:
            b = bpio.read(h.read())
        sv, site = town.sv, town.site
        if "fundamentals/townhall" in f:                             # a colony takes one town hall: walk in the colony's own
            o = town.areas["townhall"][0]
        else:
            pos = town.pos(f, (44, 4))
            lvl = int(f[-1]) if info[f]["building_type"] and f[-1].isdigit() else 0
            sv.call("place %s %s %d %d %d NONE %d %s" % (T.q(pack), T.q(f), *pos, lvl, site.owner), 300)
            o = town.areas[T.re.sub(r"\d+$", "", f.split("/")[-1])][0]
        w = lambda c: (o[0] + c[0], o[1] + c[1], o[2] + c[2])
        for l in todo[f]:
            if not l["low"] or l["low"][1] == l["high"][1]:
                print("%-40s ladder %d,%d..%d,%d: one end only, not walked" % (f, l["x"], l["y0"], l["y1"], l["z"]), flush=True)
                continue
            feet, tops = near(b, l["low"]), near(b, l["high"])
            col = (l["x"], l["z"])
            inside = [c for c in feet if (c[0], c[2]) == col][:1]
            feet, tops = [[c for c in cells if (c[0], c[2]) != col] or cells for cells in (feet, tops)]
            plan = [("up", s, g) for g in tops for s in spread(feet, 2)] + [("down", s, g) for g in feet for s in spread(tops, 2)]
            for i, g in enumerate(tops if inside else []):                     # down to the ladder's lowest cell, and at once up again
                plan += [("down", tops[i - 1], inside[0]), ("turn", inside[0], g)]
            for m in l["mid"]:                                                 # every landing from below, from above and back
                for g in spread([c for c in near(b, m) if (c[0], c[2]) != col] or [m], 3):
                    plan += [("landing", s, g) for s in spread(feet, 2) + spread(tops, 2)] + [("landing", g, e) for e in spread(feet, 2) + spread(tops, 2)]
            walks = []
            for way, p, q_ in plan * a.repeats:
                sv.call("walk %s %d %d %d %d %d %d %d %s" % (town.id, *w(p), *w(q_), a.limit, sv.file("walk.json")), 900)
                r = sv.load("walk.json")
                if any([n[i] - o[i] for i in (0, 2)] == list(col) for n in r["planned"]):
                    walks.append({"way": way, "from": p, "to": q_, "arrived": r["arrived"], "ticks": r["ticks"], "end": [r["end"][i] - o[i] for i in range(3)]})
                    if not r["arrived"]:                         # tick by tick, in blueprint cells
                        walks[-1]["planned"] = [[n[i] - o[i] for i in range(3)] for n in r["planned"]]
                        walks[-1]["trace"] = [cells(t, o) for t in r["trace"]]
            climb = l["y1"] - l["low"][1]
            rows.append({"file": f, "ladder": l, "climb": climb, "walks": walks})
            t = {way: sorted(x["ticks"] for x in walks if x["way"] == way and x["arrived"]) for way in ("up", "down")}
            for way in ("turn", "landing"):
                t[way] = sorted(x["ticks"] for x in walks if x["way"] == way and x["arrived"])
            lost = {way: [x for x in walks if x["way"] == way and not x["arrived"]] for way in ("up", "turn", "down", "landing")}
            for x in lost["up"] + lost["turn"]:             # on the last rung or on the block that carries it: the fault described above
                x["at_top"] = x["end"][1] > l["y1"] and (x["end"][0], x["end"][2]) in (col, (l["behind_cell"][0], l["behind_cell"][2]))
            count = lambda way: "%s %d walks, half within %s ticks, %d never arrive%s" % (
                way, sum(x["way"] == way for x in walks), t[way][len(t[way]) // 2] if t[way] else "-", len(lost[way]),
                " (%s)" % ", ".join("%d at %s%s" % (n, c, " = the top" if t else "") for (c, t), n in collections.Counter(
                    (",".join(map(str, x["end"])), x.get("at_top")) for x in lost[way]).most_common()) if lost[way] else "")
            print("%-40s ladder %d,%d..%d,%d climb %d (%s), deck %d: %s; %s; %s%s" % (
                f, l["x"], l["y0"], l["y1"], l["z"], climb, "even" if climb % 2 == 0 else "odd", l["high"][1], count("up"), count("turn"), count("down"),
                "; landings at %s: %s" % (",".join(str(m[1]) for m in l["mid"]), count("landing")) if l["mid"] else ""), flush=True)

    def work():
        sv = T.Server(LAB, ctl)
        while True:
            try:
                f = jobs.get_nowait()
            except queue.Empty:
                break
            town = None
            try:
                town = live.Town(sv, pack, info, rules, "ladders", th=int(f[-1]) if "fundamentals/townhall" in f else 5, citizens=14)
                one(town, f)
            except Exception as e:
                print("%-40s BROKEN: %s" % (f, e), flush=True)
                traceback.print_exc()
                rows.append({"file": f, "error": str(e)})
            finally:
                if town:
                    town.close()
        sv.close()

    live.Town.say = lambda self, *x: None
    ts = [threading.Thread(target=work) for _ in range(min(a.jobs, jobs.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    if a.json:
        with open(a.json, "w") as h:
            json.dump(rows, h)
    bad = sum(1 for r in rows if r.get("error") or any(not x["arrived"] for x in r["walks"]))
    top = [r for r in rows if any(x.get("at_top") for x in r.get("walks", []))]
    ups = sum(x["way"] != "down" for r in rows for x in r.get("walks", []))
    print("%d ladders walked, %d with walks that do not arrive, %d of them hang at the top (%d of %d climbs), %.0f s" % (
        len(rows), bad, len(top), sum(bool(x.get("at_top")) for r in rows for x in r.get("walks", [])), ups, time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
