#!/usr/bin/env python3
"""newversion.py <old pack folder> <new pack folder> <file[@turn],..> [--jobs 6] [--rate 1000] [--json f]
The server gets a new version of the pack while buildings of the old one stand. Each file (e.g. agriculture/husbandry/beekeeper3@R90) is placed
from the old pack, then the folder is exchanged under the same name, as an upload does. A hired builder gets the button Repair, and after that
Upgrade when there is a next level; the building is compared with the NEW pack after each job. A piece without a hut has no such buttons: the
builder is asked for it once more at the same place, as a player does with the build tool.
Without file names: every file that differs between the two packs. Exit code 0 = no finding and nobody stood still."""
import argparse, json, os, re, shutil, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import live

NAME, FOLDER = "Lab Version Test", "version_test"


def files(root):
    return {os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/")[:-10]: os.path.join(d, f) for d, _, fs in os.walk(root) for f in fs if f.endswith(".blueprint")}


def differ(old, new):
    a, b = files(old), files(new)
    return sorted(k for k in a if k in b and open(a[k], "rb").read() != open(b[k], "rb").read())


def stage(ctl, sv, root):
    dst = os.path.join(ctl.SRV, "blueprints", FOLDER)
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(root, dst)
    with open(os.path.join(dst, "pack.json"), "w") as h:
        json.dump(dict(T.pack_meta(root), name=NAME), h)
    if NAME not in sv.call("reloadpacks", 60):
        raise SystemExit("the server did not take the pack " + root)


class Job:
    def __init__(self, label, info):
        self.label = label
        self.file, _, turn = label.partition("@")
        self.turn, self.hut = turn or "NONE", bool(info[self.file]["building_type"])
        self.family = re.sub(r"\d+$", "", self.file)
        self.level = int(self.file[len(self.family):] or 0) if self.hut else 0
        self.top = max(int(p[len(self.family):]) for p in info if re.fullmatch(re.escape(self.family) + r"\d", p)) if self.hut else 1
        self.town = None

    def old(self, sv, info, rules):
        """the building of the old version, a finished town hall and a hired builder"""
        self.town = t = live.Town(sv, NAME, info, rules, self.label, rotmir=self.turn)
        self.builder = live.builder_hut(t)
        bp = t.bp(self.file, self.turn)
        self.pos = t.pos(self.file, (40, 0) if self.hut else (44, 4) if bp["size"][2] <= 35 else (T.PLOT - bp["size"][0], 0), self.turn)
        sv.call("place %s %s %d %d %d %s %d %s" % (T.q(NAME), T.q(self.file), *self.pos, self.turn, self.level, t.site.owner), 300)

    def new(self, sv):
        t, bp = self.town, self.town.bp(self.file, self.turn)
        was = t.before(self.pos, bp)
        n = sum(was["palette"][x] != bp["palette"][y] for x, y in zip(was["blocks"], bp["blocks"]) if not bp["palette"][y].startswith("structurize:"))
        t.say("%s: %d blocks are not as in the new version" % (self.label, n))
        if self.hut:
            t.say(sv.call("repair %d %d %d" % tuple(self.pos), 300))
        else:
            t.say(sv.call("build %s %s %d %d %d %s" % (T.q(NAME), T.q(self.file), *self.pos, self.turn), 300))
        t.times.append([self.label + " repair", t.wait(self.pos, self.level, 200000, self.label + " repair", self.builder)])
        live.compare(t, self.file, self.turn, self.pos, self.level, self.top, bp, was)
        t.say("%s repaired: %d findings" % (self.label, len(t.out.items)))
        if self.hut and self.level < self.top:
            t.level(self.family + str(self.level + 1), self.pos, self.level + 1, self.top, self.turn, builder=self.builder)
        return n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("old"); ap.add_argument("new"); ap.add_argument("files", nargs="?", default="")
    ap.add_argument("--jobs", type=int, default=6, help="at the same time; the lab has 6 bare sites"); ap.add_argument("--rate", type=int, default=1000); ap.add_argument("--json")
    a = ap.parse_args()
    a.jobs = min(a.jobs, 6)                                       # all of a batch must stand before the pack is exchanged
    old, new = T.find_pack(a.old), T.find_pack(a.new)
    names = a.files.split(",") if a.files else differ(old, new)
    print("%d files: %s" % (len(names), ", ".join(names)), flush=True)
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv0 = T.Server(LAB, ctl)
    stage(ctl, sv0, new)
    sv0.call("loadall %s %s" % (T.q(NAME), sv0.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv0.load("loadall.json")["blueprints"]}
    sv0.call("creative on")
    sv0.call("needs %s %s" % (T.q(NAME), sv0.file("needs.json")), 300)
    live.NEEDS.update(sv0.load("needs.json")["files"])
    rules, result, bad = T.Rules(LAB), {}, 0

    def each(jobs, what):
        def run(j):
            sv = T.Server(LAB, ctl)
            try:
                if j.town:
                    j.town.sv = j.town.site.sv = j.town.ctx.sv = sv
                j.out = what(j, sv)
            except Exception as e:
                traceback.print_exc()
                j.error = str(e)
        ts = [threading.Thread(target=run, args=(j,)) for j in jobs]
        [t.start() for t in ts]; [t.join() for t in ts]

    for i in range(0, len(names), a.jobs):
        jobs = [Job(n, info) for n in names[i:i + a.jobs]]
        stage(ctl, sv0, old)
        each(jobs, lambda j, sv: j.old(sv, info, rules))
        stage(ctl, sv0, new)                                      # the upload
        each([j for j in jobs if not hasattr(j, "error")], lambda j, sv: j.new(sv))
        for j in jobs:
            items, slow = j.town.out.items if j.town else [], [w for w, t in (j.town.times if j.town else []) if t is None]
            ok = not hasattr(j, "error") and not items and not slow
            bad += not ok
            print("NEWVERSION %-55s %s, %s blocks changed, ticks %s%s" % (j.label, "ok" if ok else "%d FINDINGS" % len(items), getattr(j, "out", "?"),
                  [t for _, t in (j.town.times if j.town else [])], "" if not hasattr(j, "error") else ", BROKEN: " + j.error), flush=True)
            for line in (j.town.out.lines() if j.town else []):
                print("   ", line)
            result[j.label] = {"items": items, "times": j.town.times if j.town else [], "blocks": getattr(j, "out", None)}
            if j.town:
                j.town.close()
        if a.json:
            json.dump(result, open(a.json, "w"))
    print("%d files, %d with a finding" % (len(names), bad))
    shutil.rmtree(os.path.join(ctl.SRV, "blueprints", FOLDER), ignore_errors=True)
    sv0.call("reloadpacks", 60)
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
