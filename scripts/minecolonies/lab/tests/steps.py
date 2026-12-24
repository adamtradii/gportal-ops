"""Steps up that the mod's path search takes although nobody can jump them.
  python3 steps.py <pack dir> [--only a,b] [--jobs 4] [--json f]

The search refuses a step of more than 1.3 blocks. But when it comes back to a place it has seen before, it joins the nodes around it
without looking at the heights again, and whoever stands on a carpet, a bed or a lower slab counts one block higher than his feet are.
So a carpet beside something two blocks high whose top can be reached another way (over a barrel, say) looks like a step of one block.
A citizen sent there jumps against it, and when his goal is less than 3 blocks away the mod never frees him.
Every file is placed as it is, 'lab steps' finds the places and asks the mod's own search from every side.
  "for ever": the goal of that search was less than 3 blocks from the step.
"""
import argparse, collections, json, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *


def main():
    import live
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("--only", default=""); ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--json")
    a = ap.parse_args()
    root = T.find_pack(a.pack)
    ctl = T.load_labctl(LAB)
    ctl.start()
    sv0 = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv0, root, False)
    sv0.call("loadall %s %s" % (T.q(pack), sv0.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv0.load("loadall.json")["blueprints"]}
    rules = T.Rules(LAB)
    jobs = queue.Queue()
    for f in sorted(info):
        if not a.only or any(o in f for o in a.only.split(",")):
            jobs.put(f)
    rows, t0 = [], time.time()
    live.Town.say = lambda self, *x: None

    def one(town, f):
        sv = town.sv
        lvl = int(f[-1]) if info[f]["building_type"] and f[-1].isdigit() else 0
        own = "fundamentals/townhall" in f                      # a colony takes one town hall: look at the colony's own
        if own:
            o = town.areas["townhall"][0]
        else:
            pos = town.pos(f, (4, 4))
            sv.call("place %s %s %d %d %d NONE %d %s" % (T.q(pack), T.q(f), *pos, lvl, town.site.owner), 300)
            o = town.areas[T.re.sub(r"\d+$", "", f.split("/")[-1])][0]
        size = info[f]["size"]
        line = sv.call("steps %s %d %d %d %d %d %d %s" % (town.id, o[0], o[1], o[2], o[0] + size[0] - 1, o[1] + size[1] - 1, o[2] + size[2] - 1, sv.file("steps.json")), 900)
        r = sv.load("steps.json")
        for k in r["places"] + r["false_steps"]:
            for p in ("low", "high", "start", "goal"):
                if p in k:
                    k[p] = [k[p][i] - o[i] for i in range(3)]
        rows.append({"file": f, **r})
        for k in sorted(r["false_steps"], key=lambda k: -k["for_ever"]):
            print("%-40s %s on %s -> %s on %s, %.2f high: %d searches take it, %d of them for ever (e.g. from %s to %s)" % (
                f, k["low"], k["low_block"], k["high"], k["high_block"], k["rise"], k["ways"], k["for_ever"], k["start"], k["goal"]), flush=True)
        kv = T.kv(line)
        if not r["false_steps"]:
            print("%-40s clean: %s places, %s searches" % (f, kv["places"], kv["searches"]), flush=True)

    def work():
        sv = T.Server(LAB, ctl)
        while True:
            try:
                f = jobs.get_nowait()
            except queue.Empty:
                break
            town = None
            try:
                own = "fundamentals/townhall" in f
                town = live.Town(sv, pack, info, rules, "steps", th=int(f[-1]) if own else 5, citizens=2)
                one(town, f)
            except Exception as e:
                print("%-40s BROKEN: %s" % (f, e), flush=True)
                traceback.print_exc()
                rows.append({"file": f, "error": str(e)})
            finally:
                if town:
                    town.close()
        sv.close()

    ts = [threading.Thread(target=work) for _ in range(min(a.jobs, jobs.qsize()))]
    [t.start() for t in ts]; [t.join() for t in ts]
    if a.json:
        with open(a.json, "w") as h:
            json.dump(rows, h)
    bad = [r for r in rows if r.get("error") or r["false_steps"]]
    print("%d files, %d with steps nobody can climb, %.0f s" % (len(rows), len(bad), time.time() - t0))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
