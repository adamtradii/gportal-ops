#!/usr/bin/env python3
"""colonists.py <pack folder> <files> [--citizens 20] [--hours 3] [--rate 1000] [--json out.json] : ladders that only players shall use
1. the mod's own path search from the ground (all sides of the building and every place at the ladder's foot) to every place near the
   upper end must find no way;
2. all the buildings stand around one town hall, a crowd without work lives there for some hours of the game: nobody may ever be seen on
   one of the ladders or above it.
files: blueprint paths of the pack, comma separated (decorations/airfield/fuel_depot,military/combatacademy5). Exit code 0 = nobody."""
import argparse, collections, json, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import live, ladders as LD


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("files"); ap.add_argument("--citizens", type=int, default=20)
    ap.add_argument("--hours", type=float, default=3); ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--json")
    a = ap.parse_args()
    root = T.find_pack(a.pack)
    todo = LD.scan(root)
    files = a.files.split(",")
    for f in files:
        if f not in todo:
            raise SystemExit("no ladder in %r" % f)
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv, root, False)
    sv.call("loadall %s %s" % (T.q(pack), sv.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv.load("loadall.json")["blueprints"]}
    live.Town.say = lambda self, *x: None
    town = live.Town(sv, pack, info, T.Rules(LAB), "colonists", th=5, citizens=a.citizens)
    out, bad = {}, 0
    try:
        # the town hall stands at 40..71, 40..71; the buildings go into the strips around it, 5 blocks apart
        strips = [[0, 0, T.PLOT, 38], [0, 74, T.PLOT, 38], [0, 40, 38, 33], [74, 40, 38, 33]]       # x, z, length along x, depth along z
        places = {}
        for f in files:
            sx, _, sz = town.bp(f)["size"]
            for s in strips:
                if sx <= s[2] and sz <= s[3]:
                    at = (s[0], s[1])
                    s[0] += sx + 5
                    s[2] -= sx + 5
                    break
            else:
                raise SystemExit("no room left for %s" % f)
            level = int(f[-1]) if info[f]["building_type"] and f[-1].isdigit() else 0
            pos = town.paste(f, at, level)
            places[f] = [pos[i] - town.bp(f)["anchor"][i] for i in range(3)]
        for f in files:
            import bpio
            b = bpio.read(open(os.path.join(root, f + ".blueprint"), "rb").read())
            o = places[f]
            g = town.site.surface - o[1]                                          # the cell a citizen on the ground outside stands in
            around = [(b.sx // 2, g, -3), (b.sx // 2, g, b.sz + 2), (-3, g, b.sz // 2), (b.sx + 2, g, b.sz // 2)]
            n = ways = 0
            for l in todo[f]:
                foot = [(l["x"] + dx, y, l["z"] + dz) for y in range(g, l["y0"] + 2) for dx in (-1, 0, 1) for dz in (-1, 0, 1) if (dx or dz) and LD.floor(b, l["x"] + dx, y, l["z"] + dz)]
                highs = LD.spread(LD.near(b, l["high"]), 4)
                for s in around + foot:
                    for h in highs:
                        r = town.sv.call("walk %s %d %d %d %d %d %d 1 %s" % (town.id, *[s[i] + o[i] for i in range(3)], *[h[i] + o[i] for i in range(3)], sv.file("w.json")), 300)
                        r = sv.load("w.json")
                        n += 1
                        way = [tuple(p[i] - o[i] for i in range(3)) for p in r["planned"]]
                        up = [c for c in way if c[1] > l["y0"] + 1 and abs(c[0] - l["x"]) + abs(c[2] - l["z"]) <= 1]
                        if up:
                            ways += 1
                            if ways <= 3:
                                print("  WAY UP %s ladder %d,%d from %s to %s: %s" % (f, l["x"], l["z"], s, h, way[-8:]), flush=True)
            bad += ways
            out[f] = {"searches": n, "ways_up": ways}
            print("COLONISTS %-40s %d ladders, %d path searches from the ground to the upper end, %d find a way up" % (f, len(todo[f]), n, ways), flush=True)
        # 2. the crowd
        ticks, step, seen, near_foot = int(a.hours * 72000), 24000, collections.Counter(), collections.Counter()
        t0, done = time.time(), 0
        while done < ticks:
            sv.call("watch %s %d %s" % (town.id, step, sv.file("watch.json")), 1800)
            done += step
            for c in sv.load("watch.json")["citizens"]:
                for x, y, z, k in c["places"]:
                    for f, o in places.items():
                        cx, cy, cz = x - o[0], y - o[1], z - o[2]
                        for l in todo[f]:
                            if abs(cx - l["x"]) + abs(cz - l["z"]) <= 3 and cy <= l["y0"] + 1:
                                near_foot[f] += k
                            if (cx, cz) == (l["x"], l["z"]) and l["y0"] <= cy <= l["y1"] + 2 or abs(cx - l["x"]) + abs(cz - l["z"]) <= 3 and cy > l["y0"] + 1:
                                seen[(f, l["x"], l["z"], cx, cy, cz, c["id"])] += k
            print("  %d ticks (%.1f hours of the game), %.0f s: ticks within 3 blocks of a ladder's foot %s; on a ladder or above: %s" % (
                done, done / 72000, time.time() - t0, dict(near_foot), dict(seen) or "nobody"), flush=True)
        for (f, lx, lz, *cell, who), k in seen.items():
            print("  SEEN citizen %d on %s ladder %d,%d at %s for %d ticks" % (who, f, lx, lz, tuple(cell), k), flush=True)
        bad += len(seen)
        out["crowd"] = {"ticks": done, "citizens": a.citizens, "near_foot": dict(near_foot), "seen": [[*k, v] for k, v in seen.items()]}
        print("COLONISTS: %d citizens, %d ticks = %.1f hours of the game: %s on a ladder" % (a.citizens, done, done / 72000, "%d cells" % len(seen) if seen else "nobody"), flush=True)
    finally:
        if a.json:
            json.dump(out, open(a.json, "w"))
        town.close()
        sv.close()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
