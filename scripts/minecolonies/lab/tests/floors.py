#!/usr/bin/env python3
"""floors.py <pack folder> <files or families, comma> [--turns NONE,R90,..|all] [--slow] [--jobs 6] [--goals 3] [--json f]
Does everybody get to every floor of a finished building and out again? Places the building in every orientation, takes three places on
every floor that the mod's search finds a way to from outside, and lets a citizen walk there from two sides, down again to two other
sides, and from every floor to the next one. Prints for each floor how many arrive and how long the way up takes per 4 blocks of height,
measured from the last moment on the ground to the first one on the floor. A floor without a way is only named (players' ladders, roofs).
Cells are x,y,z of the blueprint file. Exit code 0 = everybody arrives."""
import argparse, collections, json, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import bpio, dry, live, ladders as LD


def areas(b, ground):
    """[(y, [cells])] every connected piece of floor above the ground, the biggest first; at least 3 cells, stairs do not count"""
    out, seen = [], set()
    for y in range(ground, b.sy):
        for z in range(b.sz):
            for x in range(b.sx):
                if (x, y, z) in seen or not LD.floor(b, x, y, z) or LD.block(b, x, y - 1, z)[0].endswith("_stairs"):
                    continue
                q, part = collections.deque([(x, y, z)]), []
                seen.add((x, y, z))
                while q:
                    c = q.popleft()
                    part.append(c)
                    for dx, dz in LD.D.values():
                        n = (c[0] + dx, y, c[2] + dz)
                        if n not in seen and 0 <= n[0] < b.sx and 0 <= n[2] < b.sz and LD.floor(b, *n) and not LD.block(b, n[0], y - 1, n[2])[0].endswith("_stairs"):
                            seen.add(n)
                            q.append(n)
                if len(part) >= 3:
                    out.append((y, part))
    return sorted(out, key=lambda a: (a[0], -len(a[1])))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("names"); ap.add_argument("--turns", default="all"); ap.add_argument("--slow", action="store_true", help="citizens of a young colony, without the walking research")
    ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--goals", type=int, default=3); ap.add_argument("--rate", type=int, default=1000)
    ap.add_argument("--limit", type=int, default=1500); ap.add_argument("--json"); ap.add_argument("--above", type=int, default=0, help="only floors this high above the ground")
    a = ap.parse_args()
    live.Town.slow = a.slow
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
        files += [n] if n in info else [p for p in info if p[:-1] == n and p[-1].isdigit()]
        if not files:
            raise SystemExit("no file or family %r" % n)
    turns = dry.TURNS if a.turns == "all" else tuple(a.turns.split(","))
    rules, jobs, rows, lock = T.Rules(LAB), queue.Queue(), [], threading.Lock()
    for f in files:
        for t in turns:
            jobs.put((f, t))
    live.Town.say = lambda self, *x: None

    def one(town, f, turn):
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
        there = {dry.unturn((x, 0, z), size, turn)[0::2]: (x, z) for x in range(-8, bp["size"][0] + 8) for z in range(-8, bp["size"][2] + 8)}
        world = lambda c: [there[(c[0], c[2])][0] + o[0], c[1] + o[1], there[(c[0], c[2])][1] + o[2]]
        cell = lambda p: tuple(dry.unturn([p[i] - o[i] for i in range(3)], size, turn))
        g = town.site.surface + 1 - o[1]                                     # the feet on the ground around it
        outside = [(b.sx // 2, g, -4), (b.sx + 3, g, b.sz // 2), (b.sx // 2, g, b.sz + 3), (-4, g, b.sz // 2)]

        def walk(s, e):
            sv.call("walk %s %d %d %d %d %d %d %d %s" % (town.id, *world(s), *world(e), a.limit, sv.file("w.json")), 900)
            r = sv.load("w.json")
            low, high = min(s[1], e[1]), max(s[1], e[1])
            ys = [(int(l.split(" ")[0]), float(l.split(" ")[2]) - o[1]) for l in r["trace"]]
            climb = None
            if r["arrived"] and high - low >= 3 and len(ys) < 400:
                if e[1] > s[1]:                                                         # from the last moment down there to the first one up here
                    t1 = next((t for t, y in ys if y >= high - 0.05), None)
                    t0 = max((t for t, y in ys if t1 and t < t1 and y <= low + 0.05), default=None)
                else:
                    t1 = next((t for t, y in ys if y <= low + 0.05), None)
                    t0 = max((t for t, y in ys if t1 and t < t1 and y >= high - 0.05), default=None)
                climb = None if t0 is None or t1 is None else (t1 - t0) / ((high - low) / 4)
            return {"from": s, "to": e, "arrived": r["arrived"], "ticks": r["ticks"], "end": cell(r["end"]), "per_4_blocks": climb,
                    "planned": [cell(n) for n in r["planned"]], "trace": [] if r["arrived"] else r["trace"][-60:]}

        floors, closed = [], []
        for y, part in areas(b, g):
            if y < g + max(a.above, 1):
                continue
            goals = LD.spread(part, a.goals)
            good = []
            for c in goals:
                sv.call("way %s %d %d %d %d %d %d %s" % (town.id, *world(outside[0]), *world(c), sv.file("way.json")), 300)
                if sv.load("way.json")["reaches"]:
                    good.append(c)
            (floors if good else closed).append((y, len(part), good))
        label = f + "@" + turn
        for n, (y, cells_, goals) in enumerate(floors):
            walks = []
            for i, c in enumerate(goals):
                walks += [("up", walk(outside[(i + k) % 4], c)) for k in (0, 2)] + [("down", walk(c, outside[(i + k) % 4])) for k in (1, 3)]
            if n + 1 < len(floors) and floors[n + 1][0] > y:
                for s, e in zip(goals, floors[n + 1][2]):
                    walks += [("between", walk(s, e)), ("between", walk(e, s))]
            lost = [(w, r) for w, r in walks if not r["arrived"]]
            half = lambda way: (lambda t: "%.0f" % t[len(t) // 2] if t else "-")(sorted(r["per_4_blocks"] for w, r in walks if w == way and r["per_4_blocks"] is not None))
            with lock:
                rows.append({"file": f, "turn": turn, "floor": y, "cells": cells_, "walks": [dict(r, way=w) for w, r in walks]})
                print("%-38s floor %2d (%3d cells): %2d walks, %d do not arrive; ticks per 4 blocks up %s, down %s%s" % (label, y, cells_, len(walks), len(lost), half("up"), half("down"),
                      "".join("\n    LOST %s %s -> %s: after %d ticks at %s" % (w, r["from"], r["to"], r["ticks"], r["end"]) for w, r in lost)), flush=True)
        if closed:
            print("%-38s no way for a citizen to: %s" % (label, ", ".join("floor %d (%d cells)" % (y, n) for y, n, _ in closed)), flush=True)

    def work():
        sv = T.Server(LAB, ctl)
        while True:
            try:
                f, t = jobs.get_nowait()
            except queue.Empty:
                break
            town = None
            try:
                hall = "fundamentals/townhall" in f
                town = live.Town(sv, pack, info, rules, "townhall" if hall else "floors", th=int(f[-1]) if hall else 5, citizens=14, rotmir=t)      # the huts take some of them
                one(town, f, t)
            except Exception as e:
                traceback.print_exc()
                rows.append({"file": f, "turn": t, "error": str(e), "walks": []})
                print("%s@%s BROKEN: %s" % (f, t, e), flush=True)
            finally:
                if town:
                    town.close()
        sv.close()
    t0 = time.time()
    ts = [threading.Thread(target=work) for _ in range(min(a.jobs, jobs.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    if a.json:
        json.dump(rows, open(a.json, "w"))
    walks = [w for r in rows for w in r["walks"]]
    lost = sum(not w["arrived"] for w in walks)
    for way in ("up", "down"):
        t = sorted(w["per_4_blocks"] for w in walks if w["way"] == way and w["per_4_blocks"] is not None)
        if t:
            print("%s: %d walks measured, mean %.1f ticks per 4 blocks of height, half within %.1f, slowest %.1f" % (way, len(t), sum(t) / len(t), t[len(t) // 2], t[-1]))
    broken = sum("error" in r for r in rows)
    print("FLOORS: %d files in %d orientations, %d floors, %d walks, %d do not arrive, %d broken, %.0f s" % (len(files), len(turns), len(rows) - broken, len(walks), lost, broken, time.time() - t0))
    return 2 if broken else 1 if lost else 0


if __name__ == "__main__":
    sys.exit(main())
