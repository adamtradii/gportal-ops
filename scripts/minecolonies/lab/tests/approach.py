"""Does somebody outside a building find the way to its hut block? Level 1 and the top level of every hut, eight start points around it.
usage: approach.py <pack dir | name of an official pack> [--only text,..] [--jobs 4] [--repeats 3] [--dist 6] [--levels all] [--json f]"""
import argparse, collections, json, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
ap = argparse.ArgumentParser()
ap.add_argument("pack"); ap.add_argument("--only"); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--repeats", type=int, default=3)
ap.add_argument("--dist", type=int, default=6); ap.add_argument("--levels", default="ends"); ap.add_argument("--json"); ap.add_argument("--above", type=int, help="height of the hut block above the ground (official files often carry no ground tag; the harness then guesses)")
a = ap.parse_args()
ctl = T.load_labctl(LAB)
if not ctl.running():
    ctl.start()
ctl.send("tick rate 100")
sv0 = T.Server(LAB, ctl)
if os.path.isdir(a.pack):
    pack, lease = T.stage_pack(sv0, T.find_pack(a.pack), False)
else:
    pack = a.pack
sv0.call("loadall %s %s" % (T.q(pack), sv0.file("loadall.json")), 300)
fams = collections.OrderedDict()
for b in sv0.load("loadall.json")["blueprints"]:
    p = b["path"]
    if b["building_type"] and p[-1].isdigit() and "barrackstower" not in p:
        fams.setdefault(p[:-1], []).append(int(p[-1]))
if a.only:
    fams = {f: v for f, v in fams.items() if any(o in f for o in a.only.split(","))}
todo = queue.Queue()
for f, v in sorted(fams.items()):
    todo.put((f, sorted(v)))
rows, lock = [], threading.Lock()


def summary(r):
    """worst start per kind of search: (searches or 99, start, arrived, of, where he ended)"""
    out = {}
    for kind in ("to_block", "to_building"):
        w = None
        for row in r["rows"]:
            n = [q["searches"] if q["arrived"] else 99 for q in row[kind]]
            k = (sum(n) / len(n), row["start"], sum(q["arrived"] for q in row[kind]), len(n), row[kind][0]["ends"][-1])
            if w is None or k[0] > w[0]:
                w = k
        out[kind] = w
    out["lost_starts"] = {kind: ["%s %d/%d" % (row["start"], sum(q["arrived"] for q in row[kind]), len(row[kind])) for row in r["rows"] if not all(q["arrived"] for q in row[kind])] for kind in ("to_block", "to_building")}
    return out


def one(sv, site, f, levels):
    use = levels if a.levels == "all" else sorted({levels[0], levels[-1]})
    bp = T.blueprint(sv, pack, "%s%d" % (f, levels[0]), "NONE")
    anc, size = bp["anchor"], bp["size"]
    pos = [site.x0 + (T.PLOT - size[0]) // 2 + anc[0], site.surface + (bp["anchor_above_surface"] if a.above is None else a.above), site.z0 + (T.PLOT - size[2]) // 2 + anc[2]]
    for lv in use:
        sv.call("place %s %s %d %d %d NONE %d %s" % (T.q(pack), T.q("%s%d" % (f, lv)), *pos, lv, site.owner), 300)
        sv.call("building %d %d %d %s" % (*pos, sv.file("b.json")))
        rec = sv.load("b.json")
        rec = rec.get("building", rec)
        (x0, _, z0), (x1, _, z1) = rec["corners"]
        goals = [("", pos)]
        for c in rec.get("child_buildings") or []:
            base = T.re.sub(r"\d*(\.blueprint)?$", "", c["path"])
            sv.call("place %s %s %d %d %d %s %d %s" % (T.q(pack), T.q(base + str(lv)), *c["pos"], c["rotmir"], lv, site.owner), 300)
            goals.append((" tower %s" % c["rotmir"], c["pos"]))
        for label, g in goals:
            line = sv.call("approach %d %d %d %d %d %d %d %d %d %s" % (*g, x0, z0, x1, z1, a.dist, a.repeats, sv.file("ap.json")), 600)
            r = sv.load("ap.json")
            s = summary(r)
            with lock:
                rows.append({"hut": f + str(lv) + label, "sum": s, "full": r, "size": size})
                t = lambda k: "%s %s" % (k[1], "%.1f searches" % k[0] if k[0] < 22 else "%d of %d arrive, others end at %s" % (k[2], k[3], [v - o for v, o in zip(map(int, k[4].split(",")), (x0, site.surface - 1, z0))]))
                print("%-58s block: %-44s | building: %s" % (f + str(lv) + label, t(s["to_block"]), t(s["to_building"])), flush=True)


def work():
    sv = T.Server(LAB, ctl)
    site = bare = None
    while True:
        try:
            f, levels = todo.get_nowait()
        except queue.Empty:
            break
        th = "townhall" in f
        try:
            if th:
                bare = bare or T.Site.lease(sv, bare=True)
                s = bare
            else:
                site = site or T.Site.lease(sv)
                s = site
            s.mark()
            s.clean()
            # the path finder only sees chunks in which entities may walk
            ctl.send("forceload add %d %d %d %d" % (s.x0 - 32, s.z0 - 32, s.x0 + T.PLOT + 31, s.z0 + T.PLOT + 31))
            for _ in range(20):
                sv.call("ticks 5")
                if "ready=true" in sv.call("walkable %d %d %d %d" % (s.x0 - 32, s.z0 - 32, s.x0 + T.PLOT + 31, s.z0 + T.PLOT + 31)):
                    break
            else:
                raise RuntimeError("the chunks of the site do not come to life")
            one(sv, s, f, levels)
        except Exception as e:
            print("%-58s BROKEN: %s" % (f, e), flush=True)
            traceback.print_exc()
        finally:
            s.clean()
            if os.path.exists(s.dirty_file):
                os.unlink(s.dirty_file)
    for s in (site, bare):
        if s:
            s.release()
    sv.close()


t0 = time.time()
ts = [threading.Thread(target=work) for _ in range(a.jobs)]
[t.start() for t in ts]; [t.join() for t in ts]
print("%d huts/levels in %.0f s" % (len(rows), time.time() - t0))
if a.json:
    json.dump(rows, open(a.json, "w"))
