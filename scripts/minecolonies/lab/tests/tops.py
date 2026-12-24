#!/usr/bin/env python3
"""tops.py <pack folder> [--only a,b] [--walks 6] [--jobs 5] [--json f] : places beside the upper end of a ladder where a builder can be sent to and
never gets off the ladder again. The mod's search takes the cell above the last rung for a place to stand, so
  a place exactly one block above the last rung (the top of the wall that carries it, a gap in a battlement) is reached or missed by chance:
  a climber rises 0.1176 a tick and must be seen less than 0.1 above the last rung;
  a place two blocks above the last rung is taken for a step one block up, which nobody can jump from a ladder.
Who misses it and wants to go to a place less than 3 blocks away hangs for good. A builder is sent to such a place when it is the nearest one to
the block he wants to set, also from another building beside the ladder. For every such place: does the mod's search really go there over the
ladder's end, and does a real citizen arrive? Exit code 0 = no such place."""
import argparse, collections, json, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import bpio, live, ladders as LD


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("--only", default=""); ap.add_argument("--walks", type=int, default=6); ap.add_argument("--jobs", type=int, default=5)
    ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--json")
    a = ap.parse_args()
    root = T.find_pack(a.pack)
    todo = {k: v for k, v in LD.scan(root).items() if not a.only or any(o in k for o in a.only.split(","))}
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv0 = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv0, root, False)
    sv0.call("loadall %s %s" % (T.q(pack), sv0.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv0.load("loadall.json")["blueprints"]}
    rules, jobs, rows, lock = T.Rules(LAB), queue.Queue(), [], threading.Lock()
    for f in sorted(todo, key=lambda f: -max(l["y1"] for l in todo[f])):
        jobs.put(f)
    live.Town.say = lambda self, *x: None

    def one(town, f):
        b = bpio.read(open(os.path.join(root, f + ".blueprint"), "rb").read())
        sv = town.sv
        if "fundamentals/townhall" in f:
            o = town.areas["townhall"][0]
        else:
            pos = town.pos(f, (44, 4))
            lvl = int(f[-1]) if info[f]["building_type"] and f[-1].isdigit() else 0
            sv.call("place %s %s %d %d %d NONE %d %s" % (T.q(pack), T.q(f), *pos, lvl, town.site.owner), 300)
            o = town.areas[T.re.sub(r"\d+$", "", f.split("/")[-1])][0]
        for l in todo[f]:
            if not l["low"]:
                continue
            hover = (l["x"], l["y1"] + 1, l["z"])
            places = [(l["x"] + dx, l["y1"] + up, l["z"] + dz, up) for up in (1, 2) for dx, dz in LD.D.values() if LD.floor(b, l["x"] + dx, l["y1"] + up, l["z"] + dz)]
            feet = [c for c in LD.near(b, l["low"]) if (c[0], c[2]) != (l["x"], l["z"])] or [l["low"]]
            for x, y, z, up in places:
                n = went = arrived = 0
                ends = collections.Counter()
                # to the place itself, and to everything behind it that is nearest over the place
                goals = [(x, y, z)] + [(x + dx, y - down, z + dz) for down in (0, 1) for dx, dz in LD.D.values()
                                       if (x + dx, z + dz) != (l["x"], l["z"]) and LD.floor(b, x + dx, y - down, z + dz)]
                for g in goals:
                    for s in (LD.spread(feet, 3) * a.walks)[:a.walks if g == goals[0] else 3]:
                        sv.call("walk %s %d %d %d %d %d %d 600 %s" % (town.id, *[s[i] + o[i] for i in range(3)], *[g[i] + o[i] for i in range(3)], sv.file("w.json")), 900)
                        r = sv.load("w.json")
                        way = [tuple(p[i] - o[i] for i in range(3)) for p in r["planned"]]
                        n += 1
                        if (x, y, z) in way and hover in way and way.index((x, y, z)) == way.index(hover) + 1:
                            went += 1
                            arrived += r["arrived"]
                            if not r["arrived"]:
                                ends["to %d,%d,%d stands at " % g + ",".join(str(r["end"][i] - o[i]) for i in range(3))] += 1
                kind = "one above" if up == 1 else "two above"
                with lock:
                    rows.append({"file": f, "ladder": [l["x"], l["y0"], l["y1"], l["z"]], "place": [x, y, z], "up": up, "walks": n, "over_the_end": went, "arrived": arrived, "ends": dict(ends)})
                    print("%s %-40s ladder %d,%d..%d,%d: %d,%d,%d is %s the last rung; %d of %d planned ways go there over the ladder's end; %d of them arrive%s" % (
                        "TRAP" if went else "    ", f, l["x"], l["y0"], l["y1"], l["z"], x, y, z, kind, went, n, arrived, ", ends " + str(dict(ends)) if ends else ""), flush=True)

    def work():
        sv = T.Server(LAB, ctl)
        while True:
            try:
                f = jobs.get_nowait()
            except queue.Empty:
                break
            town = None
            try:
                town = live.Town(sv, pack, info, rules, "tops", th=int(f[-1]) if "fundamentals/townhall" in f else 5, citizens=8)
                one(town, f)
            except Exception as e:
                traceback.print_exc()
                rows.append({"file": f, "error": str(e), "over_the_end": 1})
                print("%-40s BROKEN: %s" % (f, e), flush=True)
            finally:
                if town:
                    town.close()
        sv.close()
    ts = [threading.Thread(target=work) for _ in range(min(a.jobs, jobs.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    if a.json:
        json.dump(rows, open(a.json, "w"))
    bad = [r for r in rows if r["over_the_end"]]
    print("TOPS: %d files with ladders, %d places one or two blocks above a last rung, %d of them traps" % (len(todo), len(rows), len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
