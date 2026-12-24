#!/usr/bin/env python3
"""dry.py <pack folder> <names> [--without a,b] [--turns NONE,R90,..|all] [--modes stays,comes] [--levels 3-5] [--tries 3] [--sample 0] [--thin 1] [--jobs 6] [--rate 1000] [--json f [--resume]]
Where can the builder get stuck while he builds? Plays the builder's own order of blocks (lab dry: the mod's stages, iterator, placement
handlers and path search, level after level on the same spot) without waiting, in every orientation. For every block the mod's search is
asked where he would stand: from the place where he is, from outside (he comes with new material) and, when he has a place, from outside
back to it. Ways over an unfinished ladder, up a step nobody can jump, through a cell without room or through a shut gate are walked for
real by a citizen with the world as it is at that moment; --sample 100 walks every 100th plain way too. --thin 4 asks for the ways from outside
only at every fourth block: three times faster, good enough where nobody climbs a ladder.
modes: stays = he goes on from where he stands, comes = he comes from outside for every new place (and goes on from there).
names: a family (military/guardtower), a piece (decorations/base/water_tower), "ladders" (everything with a ladder or a gate), "all" (everything a builder
builds; the barracks towers come with the barracks); --without leaves some of them out.
The barracks are built with their towers: after every level of the barracks each tower is taken up to it.
HANG = somebody does not get to his place within 6000 ticks, or stands still for 300 ticks less than 3 blocks from it (there the mod never frees
him). LATE = he arrives after more than 1000 ticks, as a rule because the mod freed him: it lets somebody who is stuck turn round, moves him a few
places along his way and at last, after 2400 ticks at the earliest, straight to the goal ("leaps" in the JSON).
FAR = blocks that the search found no place for within reach; the mod lets him set them from wherever the search ends (listed when that
is more than 10 blocks away).
WAYS BACK that do not reach his place: he fetched material and his own wall has grown so high that nobody comes up from outside any more. The mod
needs 1000 to 3200 ticks for each of them, then it gives him another place or sets him down on the old one ("cut_off" in the JSON has the places). All cells are printed as x,y,z of the blueprint file. Exit code 0 = nobody hangs."""
import argparse, json, queue, sys, threading, time, traceback, collections
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import live

TURNS = ("NONE", "R90", "R180", "R270", "MIR_NONE", "MIR_R90", "MIR_R180", "MIR_R270")


def unturn(c, size, turn):
    """a cell of the turned blueprint as a cell of the file (size = the file's own)"""
    x, y, z = c
    sx, _, sz = size
    r = turn.replace("MIR_", "")
    x, z = {"NONE": (x, z), "R90": (z, sz - 1 - x), "R180": (sx - 1 - x, sz - 1 - z), "R270": (sx - 1 - z, x)}[r]
    return (sx - 1 - x if turn.startswith("MIR") else x, y, z)


def turned_right(sv, pack, file, turn):
    """the mapping above against the mod's own turning: every cell must hold the same kind of block"""
    a, b = T.blueprint(sv, pack, file, "NONE"), T.blueprint(sv, pack, file, turn)
    (sx, sy, sz), (tx, ty, tz) = a["size"], b["size"]
    name = lambda s: s.split("[")[0]
    for i, v in enumerate(b["blocks"]):
        x, y, z = unturn((i % tx, i // tx // tz, i // tx % tz), a["size"], turn)
        if name(a["palette"][a["blocks"][(y * sz + z) * sx + x]]) != name(b["palette"][v]):
            return False
    return True


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pack"); ap.add_argument("names"); ap.add_argument("--turns", default="all"); ap.add_argument("--tries", type=int, default=3)
    ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--json")
    ap.add_argument("--modes", default="stays,comes"); ap.add_argument("--sample", type=int, default=0); ap.add_argument("--far", type=int, default=10)
    ap.add_argument("--thin", type=int, default=1, help="the ways from outside and the way back only for every so many blocks (faster)")
    ap.add_argument("--every-way", action="store_true", help="print the ways that were walked and arrived, too")
    ap.add_argument("--without", default="", help="families and pieces to leave out, comma separated")
    ap.add_argument("--resume", action="store_true", help="go on with the --json file: leave out what it has already")
    ap.add_argument("--levels", help="only these levels, for example 3-5 (the level below is placed first)")
    args = ap.parse_args()
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % args.rate)
    sv = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv, T.find_pack(args.pack), False)
    sv.call("loadall %s %s" % (T.q(pack), sv.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv.load("loadall.json")["blueprints"]}
    fams = collections.OrderedDict()
    for p in info:
        base = p[:-1] if info[p]["building_type"] and p[-1].isdigit() else p
        fams.setdefault(base, []).append(p)

    def special(p):
        return any("minecraft:ladder" in s or ":gate_" in s for s in T.blueprint(sv, pack, p, "NONE")["palette"])
    names = []
    for n in args.names.split(","):
        if n in ("all", "ladders"):
            names += [f for f, ps in fams.items() if "/mineshafts/" not in f and "/supplies/" not in f and f != "military/barrackstower"
                      and (n == "all" or any(special(p) for p in ps))]
        elif n in fams:
            names.append(n)
        else:
            raise SystemExit("no family or piece %r" % n)
    out = [n for n in args.without.split(",") if n]
    for n in out:
        if n not in fams:
            raise SystemExit("no family or piece %r" % n)
    names = [n for n in dict.fromkeys(names) if n not in out]
    turns = TURNS if args.turns == "all" else tuple(args.turns.split(","))
    for t in turns:
        if not turned_right(sv, pack, fams[names[0]][0], t):
            raise SystemExit("cells of %s are not turned back rightly" % t)
    print("pack", pack, "%d families and pieces, turns %s" % (len(names), " ".join(turns)), flush=True)
    rules = T.Rules(LAB)
    result, total, lock = {}, collections.Counter(), threading.Lock()
    if args.resume and args.json and os.path.isfile(args.json):
        result = json.load(open(args.json))
    live.Town.say = lambda self, *a: None

    def towers_of(s, f, turn):
        """the tower huts in a barracks blueprint, as the mod itself registers them: [(cell of the turned blueprint, path, rotmir)]"""
        town = live.Town(s, pack, info, rules, "towers", th=5, citizens=2, rotmir=turn)
        try:
            pos = town.pos(f, (40, 0), turn)
            level = int(f[-1])
            s.call("place %s %s %d %d %d %s %d %s" % (T.q(pack), T.q(f), *pos, turn, level, town.site.owner), 300)
            return [([c["pos"][i] - pos[i] for i in range(3)], T.re.sub(r"\d*(\.blueprint)?$", "", c["path"]), c["rotmir"]) for c in town.record(pos)["child_buildings"]]
        finally:
            town.close()

    def one(s, town, f, pos, turn, new, mode, tag=""):
        """one blueprint by the dry builder; prints what it found"""
        line = s.call("dry %s %s %s %d %d %d %s %d %d %d %d %d %s" % (town.id, T.q(pack), T.q(f), *pos, turn, new, args.tries, mode == "comes", args.sample, args.thin, s.file("dry.json")), 6000)
        r = s.load("dry.json")
        bp, plain = T.blueprint(s, pack, f, turn), T.blueprint(s, pack, f, "NONE")
        o = [pos[i] - bp["anchor"][i] for i in range(3)]
        cell = lambda p: p and unturn([p[i] - o[i] for i in range(3)], plain["size"], turn)
        txt = lambda p: "-" if p is None else "%d,%d,%d" % tuple(cell(p))
        short = lambda b: b.replace("minecraft:", "")
        label = f + "@" + turn + ("" if mode == "stays" else "/comes") + tag
        walked = [c for c in r["cases"] if c["trials"]]
        hang = [c for c in walked if c["hang"]]
        far = [b for b in r["far"] if b["flat"] > args.far]
        ways = [c for c in r["cases"] if not c["kind"].startswith("sample")]
        lines = ["DRY %-40s %5d placed %4d removed %5d searches %3d suspicious ways, %3d walked, %d hang, %d blocks without a place in reach, %d of them more than %d away, %d of %d ways back do not reach his place | %s" % (
            label, r["placed"], r["removed"], r["searches"], len(ways), r["walks"], len(hang), r["unreachable"] + r["nowhere"], len(far), args.far, r["no_way_back"], r["ways_back"],
            line.split(" ms=")[1].split(" ")[0] + " ms")]
        for b in r["far"]:
            b["file_block"], b["file_from"] = cell(b["block"]), cell(b["from"])
        for c in r["cases"]:
            c["file_at"], c["file_to"], c["file_target"] = cell(c["at"]), cell(c["to"]), cell(c["target"])
            c["file_way"] = [cell(p) for p in c["way"]]
            late = [t["ticks"] for t in c["trials"] if t["arrived"] and t["ticks"] > 1000]
            if c["hang"] or late or args.every_way:
                total["late"] += bool(late and not c["hang"])
                lines.append("    %s %-24s %s -> %s (climb %d) %s, blocks %d..%d, working on %s %s; asked for %d times on the spot, %d from outside, %d on the way back; walked: %d arrive%s, %d HANG" % (
                    "HANG" if c["hang"] else "LATE" if late else "    ", c["kind"], txt(c["at"]), txt(c["to"]), c["climb"], c["stage"], c["first"], c["last"], short(c["target_block"]),
                    txt(c["target"]), c["here"], c["outside"], c["back"], c["arrive"], " (after %s ticks)" % ", ".join(map(str, late)) if late else "", c["hang"]))
            for t in c["trials"]:
                t["file_start"], t["file_works_from"] = cell(t["start"]), cell(t["works_from"])
                x, y, z = [float(v) for v in t["end"].split()]
                f3 = cell([int(x // 1), int(y // 1), int(z // 1)])
                t["file_end"] = [f3[0], round(y - o[1], 2), f3[2]]
                if not t["arrived"]:
                    lines.append("             from %s: after %d ticks at %d,%.2f,%d, moved %.2f in the last 300, freed by the mod %d times, next node %s, wants to work from %s" % (
                        txt(t["start"]), t["ticks"], *t["file_end"], t["moves"], t["freed"], txt(t.get("next")), txt(t["works_from"])))
        groups = collections.OrderedDict()
        for b in far:
            groups.setdefault((tuple(b["file_from"]), b["stage"]), []).append(b)
        for (c, stage), bs in groups.items():
            lines.append("    FAR  %d blocks in %s set from %d,%d,%d: %s" % (len(bs), stage, *c, "; ".join("%s %d,%d,%d (%d away, %d up)" % (
                short(b["state"]).split("[")[0], *b["file_block"], b["flat"], b["high"]) for b in bs[:4]) + (" ..." if len(bs) > 4 else "")))
        for g in r["rungs"]:
            g["file_cell"], g["file_works_from"] = cell(g["cell"]), cell(g["works_from"])
        with lock:
            print("\n".join(lines), flush=True)
            total["levels"] += 1; total["placed"] += r["placed"]; total["searches"] += r["searches"]; total["walks"] += r["walks"]
            total["backs"] += r["ways_back"]; total["lost"] += r["no_way_back"]
            total["ways"] += len(ways); total["hang"] += len(hang); total["far"] += len(far)
            result[label] = r
            if args.json:
                json.dump(result, open(args.json + ".tmp", "w"))
                os.replace(args.json + ".tmp", args.json)

    def run(fam, turn, mode):
        s = T.Server(LAB, ctl)
        town = None
        try:
            files = fams[fam]
            towers = towers_of(s, files[-1], turn) if fam == "military/barracks" else []
            town = live.Town(s, pack, info, rules, fam, th=5, citizens=2, rotmir=turn)
            want = range(1, len(files) + 1)
            if args.levels:
                a, _, b = args.levels.partition("-")
                want = range(1 if fam.endswith("townhall") else int(a), int(b or a) + 1)     # a colony takes no second town hall: he builds it from the start
            pos = None
            at = (74, 0) if fam.endswith(("warehouse", "mediumquarry")) else (44, 4) if len(files) == 1 and T.blueprint(s, pack, files[0], turn)["size"][2] <= 35 else (40, 0)
            done = {}
            for level, f in enumerate(files, 1):
                if pos is None:
                    pos = town.pos(f, at, turn)
                if level == want[0] - 1:
                    s.call("place %s %s %d %d %d %s %d %s" % (T.q(pack), T.q(f), *pos, turn, level, town.site.owner), 300)
                if level not in want:
                    continue
                one(s, town, f, pos, turn, 1 if level == 1 else 0, mode)
                bp = T.blueprint(s, pack, f, turn) if towers else None
                for n, (d, base, rm) in enumerate(towers, 1):
                    x, y, z = [d[i] + bp["anchor"][i] for i in range(3)]
                    sx, _, sz = bp["size"]
                    if "blockhutbarrackstower" not in bp["palette"][bp["blocks"][(y * sz + z) * sx + x]]:
                        continue                                                  # this tower comes with a later level
                    for tl in range(done.get(tuple(d), 0) + 1, level + 1):
                        one(s, town, base + str(tl), [pos[i] + d[i] for i in range(3)], rm, 2 if tl == 1 else 0, mode, " tower %d of %s@%s" % (n, f.split("/")[-1], turn))
                        done[tuple(d)] = tl
        except Exception as e:
            traceback.print_exc()
            with lock:
                total["broken"] += 1
                print("DRY %s@%s BROKEN: %s" % (fam, turn, e), flush=True)
        if town:
            try:
                town.close()
            except Exception:
                traceback.print_exc()
        s.close()

    todo = queue.Queue()
    for m in args.modes.split(","):
        for t in turns:
            for n in names:
                if fams[n][-1] + "@" + t + ("" if m == "stays" else "/comes") not in result:
                    todo.put((n, t, m))

    def work():
        while True:
            try:
                n, t, m = todo.get_nowait()
            except queue.Empty:
                return
            run(n, t, m)
    ts = [threading.Thread(target=work) for _ in range(min(args.jobs, todo.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    print("DRY RUN: %d levels, %d blocks placed, %d path searches, %d suspicious ways, %d walks, %d ways where a citizen hangs, %d where the mod has to free him, %d blocks set from more than %d away, %d of %d ways back with material do not reach his place, %d broken" % (
        total["levels"], total["placed"], total["searches"], total["ways"], total["walks"], total["hang"], total["late"], total["far"], args.far, total["lost"], total["backs"], total["broken"]), flush=True)
    return 2 if total["broken"] else 1 if total["hang"] else 0


if __name__ == "__main__":
    sys.exit(main())
