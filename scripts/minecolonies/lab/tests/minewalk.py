#!/usr/bin/env python3
"""minewalk.py <pack folder> [--levels 3] [--hut 5] [--turns NONE,R90,R180,R270] [--repeats 2] [--walls] [--slow] [--jobs 4] [--rate 1000] [--json f]
The long climb out of a mine: a finished miner's hut, below it a shaft with so many mine levels, laid out as the miner does it
(EntityAIStructureMiner: ladder and cobblestone behind it, every 4 blocks one infrastructure/mineshafts/minermainshaft). Citizens walk
from eight places in the deepest level up to a place outside the hut and from there back down. The ladder in the mine stands free (the
cells beside it are open), and a climber who drifts off it sideways falls back to the last floor and starts again.
--walls tries a cure that is not in the pack: cobblestone beside the ladder in every shaft piece, its sign one block nearer to the room.
SLOW = more than three times the median of the walks from the same place. Exit code 0 = everybody arrives and nobody is slow."""
import argparse, collections, json, queue, statistics, sys, threading, traceback
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import live, dry

SHAFT = "infrastructure/mineshafts/minermainshaft"
STARTS = ((4, 1, 4), (7, 1, 5), (1, 1, 5), (1, 1, 7), (7, 1, 7), (4, 1, 1), (0, 1, 4), (8, 1, 4))


def cells_of(size, turn, origin):
    """file cell -> place in the world, up to 14 blocks outside the box too"""
    back = {}
    sx, _, sz = size
    tx, tz = (sz, sx) if "R90" in turn or "R270" in turn else (sx, sz)
    for x in range(-14, tx + 14):
        for z in range(-14, tz + 14):
            c = dry.unturn([x, 0, z], size, turn)
            back[(c[0], c[2])] = (origin[0] + x, origin[2] + z)
    return lambda c: (back[(c[0], c[2])][0], origin[1] + c[1], back[(c[0], c[2])][1])


def dig(town, hut, levels, walls):
    """the shaft below the hut, as the miner digs it; returns [file cell -> world] of every shaft piece, the deepest last"""
    s, site = town.sv, town.site
    rec = town.record(hut)
    lad, cob = rec["tags"]["ladder"][0], rec["tags"]["cobble"][0]
    v = (lad[0] - cob[0], lad[2] - cob[2])
    rot = {(1, 0): "R90", (0, 1): "R180", (-1, 0): "R270", (0, -1): "NONE"}[v]
    cx, cz = lad[0] + 3 * v[0], lad[2] + 3 * v[1]
    s.call("blocks %d -64 %d %d %d %d %s" % (lad[0], lad[2], lad[0], lad[1], lad[2], s.file("col.json")))
    c = s.load("col.json")
    low = lad[1]
    while c["palette"][c["blocks"][low + 64]].startswith("minecraft:ladder"):
        state, low = c["palette"][c["blocks"][low + 64]], low - 1
    low += 1
    piece, plain = T.blueprint(s, town.pack, SHAFT, rot), T.blueprint(s, town.pack, SHAFT, "NONE")
    sign = [p for p in piece["palette"] if "wall_sign" in p][0]
    out, start = [], low - 5
    for n in range(levels):
        while low - 1 >= start:                                             # 7 x 7 dug out, cobblestone behind the ladder, ladder
            low -= 1
            s.call("fill %d %d %d %d %d %d minecraft:air" % (cx - 3, low, cz - 3, cx + 3, low, cz + 3))
            s.call("fill %d %d %d %d %d %d minecraft:cobblestone" % (cob[0], low, cob[2], cob[0], low, cob[2]))
            s.call("fill %d %d %d %d %d %d %s" % (lad[0], low, lad[2], lad[0], low, lad[2], state))
        at = [cx, low + 2, cz]
        s.call("place %s %s %d %d %d %s 0 %s" % (T.q(town.pack), T.q(SHAFT), *at, rot, site.owner), 300)
        w = cells_of(plain["size"], rot, [at[i] - piece["anchor"][i] for i in range(3)])
        if walls:
            for x in (3, 5):
                a = w((x, 1, 7))
                s.call("fill %d %d %d %d %d %d minecraft:cobblestone" % (*a, a[0], a[1] + 2, a[2]))
            a = w((3, 2, 6))
            s.call("fill %d %d %d %d %d %d %s" % (*a, *a, sign))
        out.append(w)
        start = at[1] - 6
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("--levels", type=int, default=3); ap.add_argument("--hut", type=int, default=5)
    ap.add_argument("--turns", default="NONE,R90,R180,R270"); ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--walls", action="store_true"); ap.add_argument("--slow", action="store_true"); ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--json")
    a = ap.parse_args()
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv, T.find_pack(a.pack), False)
    sv.call("loadall %s %s" % (T.q(pack), sv.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv.load("loadall.json")["blueprints"]}
    live.Town.slow = a.slow
    live.Town.say = lambda self, *x: None
    todo, res, lock = queue.Queue(), [], threading.Lock()
    for t in a.turns.split(","):
        todo.put(t)

    def work():
        while True:
            try:
                turn = todo.get_nowait()
            except queue.Empty:
                return
            s = T.Server(LAB, ctl)
            town = None
            try:
                town = live.Town(s, pack, info, T.Rules(LAB), "minewalk", th=5, citizens=8, rotmir=turn)
                f = "fundamentals/miner%d" % a.hut
                hut = town.paste(f, (24, 4), a.hut, turn)
                bp, plain = T.blueprint(s, pack, f, turn), T.blueprint(s, pack, f, "NONE")
                w = cells_of(plain["size"], turn, [hut[i] - bp["anchor"][i] for i in range(3)])
                outside = w((plain["size"][0] // 2, town.site.surface - hut[1] + bp["anchor"][1], -4))
                pieces = dig(town, hut, a.levels, a.walls)
                deep = pieces[-1]
                for i in range(a.repeats):
                    for c in STARTS:
                        for way, x, y in (("up", deep(c), outside), ("down", outside, deep(c))):
                            s.call("walk %s %d %d %d %d %d %d 6000 %s" % (town.id, *x, *y, s.file("walk.json")), 900)
                            r = s.load("walk.json")
                            ys = [float(l.split(" ")[2]) for l in r["trace"]]
                            falls = sum(max(ys[max(0, k - 12):k + 1]) - ys[k] > 1.2 and max(ys[max(0, k - 13):k]) - ys[k - 1] <= 1.2 for k in range(1, len(ys))) if way == "up" else 0
                            with lock:
                                res.append({"turn": turn, "way": way, "cell": c, "ticks": r["ticks"], "arrived": r["arrived"], "falls": falls, "planned": len(r["planned"]),
                                            "reaches": r["planned_reaches"], "trace": r["trace"], "places": r["places"], "climb": outside[1] - deep(c)[1]})
            except Exception:
                traceback.print_exc()
                with lock:
                    res.append({"turn": turn, "way": "broken", "cell": None, "ticks": 0, "arrived": False, "falls": 0})
            finally:
                if town:
                    town.close()
                s.close()

    ts = [threading.Thread(target=work) for _ in range(min(a.jobs, todo.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    bad = sum(r["way"] == "broken" for r in res)
    for way in ("up", "down"):
        rs = [r for r in res if r["way"] == way]
        if not rs:
            continue
        ok = [r["ticks"] for r in rs if r["arrived"]]
        mid = {c: statistics.median(r["ticks"] for r in rs if r["cell"] == c) for c in {r["cell"] for r in rs}}
        slow = [r for r in rs if r["ticks"] > 3 * mid[r["cell"]] or not r["arrived"]]
        bad += len(slow)
        print("MINEWALK %s%s hut %d, %d mine levels, climb %d blocks: %d walks, %d do not arrive, ticks median %.0f, 90%% %d, longest %d; %d slow; falls off the ladder %d (in %d walks)" % (
            way, " with walls beside the ladder" if a.walls else "", a.hut, a.levels, rs[0]["climb"], len(rs), len(rs) - len(ok), statistics.median(ok) if ok else 0,
            sorted(ok)[int(len(ok) * 0.9)] if ok else 0, max(ok) if ok else 0, len(slow), sum(r["falls"] for r in rs), sum(r["falls"] > 0 for r in rs)), flush=True)
        for c in STARTS:
            print("   %s %-8s %s" % ("from" if way == "up" else "to  ", "%d,%d,%d" % c, " ".join("%s:%d%s" % (r["turn"], r["ticks"], "" if r["arrived"] else "!") for r in rs if r["cell"] == c)), flush=True)
    if a.json:
        json.dump(res, open(a.json, "w"))
    sv.close()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
