#!/usr/bin/env python3
"""again.py <pack folder> <family:level[@turn],..> [--count 16] [--nights] [--jobs 6] [--limit 60000] [--json f]
again.py <pack folder> <beekeeper file[@turn],..> --harvests 40 [--count 16] ..
How often does somebody stand still for ever? One job again and again, each time in a new colony with new people.
  family:level        a hired builder upgrades the finished level below, e.g. agriculture/husbandry/beekeeper:4@MIR_R180
  file + --harvests   a hired beekeeper at his daily work, his hives always full (lab honey), until he has emptied so many
A hang = he has stood in one place for 5000 ticks with work to do. It is always day on the lab server; --nights lets the sun move and gives
everybody a home: then a hang is what still holds him after 40000 ticks, and STOOD lists where he stood for 5000 ticks or longer (his bed too).
Prints one line per job and the count. Exit code 0 = nobody stood still for ever."""
import argparse, json, os, queue, sys, threading, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import live


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pack"); ap.add_argument("names"); ap.add_argument("--count", type=int, default=16, help="jobs of each name"); ap.add_argument("--harvests", type=int, default=0)
    ap.add_argument("--nights", action="store_true"); ap.add_argument("--jobs", type=int, default=6); ap.add_argument("--limit", type=int, default=60000); ap.add_argument("--rate", type=int, default=1000)
    ap.add_argument("--json")
    a = ap.parse_args()
    root = T.find_pack(a.pack)
    ctl = T.load_labctl(LAB)
    if not ctl.running():
        ctl.start()
    ctl.send("tick rate %d" % a.rate)
    sv0 = T.Server(LAB, ctl)
    pack, lease = T.stage_pack(sv0, root, False)
    sv0.call("loadall %s %s" % (T.q(pack), sv0.file("loadall.json")), 300)
    info = {b["path"]: b for b in sv0.load("loadall.json")["blueprints"]}
    sv0.call("creative on")
    sv0.call("needs %s %s" % (T.q(pack), sv0.file("needs.json")), 300)
    live.NEEDS.update(sv0.load("needs.json")["files"])
    rules, rows, lock, jobs = T.Rules(LAB), [], threading.Lock(), queue.Queue()
    live.Town.say = lambda self, *x: None
    live.Town.nights = a.nights
    if a.nights:
        ctl.send("gamerule doDaylightCycle true")
    for _ in range(a.count):
        for n in a.names.split(","):
            jobs.put(n)

    def stood(r, st, who, mark, step):
        """counts how long he has not moved; True = nobody frees him any more"""
        if mark == r["mark"]:
            r["still"] += step
        else:
            if r["still"] >= 5000:
                r["stood"][-1]["ticks"] = r["still"]
            r["mark"], r["still"] = mark, 0
        if r["still"] == 5000:
            r["stood"].append({"at": who["pos"], "job_state": who.get("job_state"), "ai_state": who.get("ai_state")})
        return r["still"] >= (40000 if a.nights else 5000)

    def one(sv, name):
        n, _, turn = name.partition("@")
        turn = turn or "NONE"
        r = {"name": name, "done": False, "ticks": 0, "mark": None, "still": 0, "stood": []}
        town = live.Town(sv, pack, info, rules, "again", rotmir=turn, citizens=4 if a.harvests else 8)
        try:
            if a.harvests:
                file, job, got = n, "beekeeper", 0
                pos = town.pos(file, (40, 0), turn)
                sv.call("place %s %s %d %d %d %s %d %s" % (T.q(pack), T.q(file), *pos, turn, int(file[-1]), town.site.owner), 300)
                sv.call("hirejob %d %d %d beekeeper" % tuple(pos))
                sv.call("honey %d %d %d" % tuple(pos))
            else:
                family, _, level = n.partition(":")
                level, job = int(level), "builder"
                live.builder_hut(town)
                file = "%s%d" % (family, level - 1)
                pos = town.pos(file, (40, 0), turn)
                sv.call("place %s %s %d %d %d %s %d %s" % (T.q(pack), T.q(file), *pos, turn, level - 1, town.site.owner), 300)
                sv.call("upgrade %d %d %d" % tuple(pos))
            r["origin"] = [pos[i] - town.bp(file, turn)["anchor"][i] for i in range(3)]
            while r["ticks"] < a.limit * (2 if a.nights else 1):
                if a.harvests:
                    sv.call("ticks 200")
                    r["ticks"] += 200
                    got += int(T.kv(sv.call("honey %d %d %d" % tuple(pos)))["emptied"])
                    r["harvests"] = got
                    if got >= a.harvests:
                        r["done"] = True
                        break
                else:
                    try:
                        r["ticks"] += int(T.kv(sv.call("waitlevel %d %d %d %d 1000" % (*pos, level), 900)).get("ticks", 0))
                        r["done"] = True
                        break
                    except RuntimeError as e:
                        if "ticks" not in str(e):
                            raise
                        r["ticks"] += 1000
                st = town.status()
                who = [c for c in st["citizens"] if c.get("job") == job][0]
                if stood(r, st, who, json.dumps([[[o["stage"], o["resources"]] for o in st["work_orders"]], who["pos"], r.get("harvests")]), 200 if a.harvests else 1000):
                    r.update(pos=who["pos"], cell=town.cell(who["pos"]), path=who.get("path"), builder=who.get("builder"), left=[[o["stage"], o["resources"]] for o in st["work_orders"]])
                    break
            r.pop("mark")
            return r
        finally:
            town.close()

    def work():
        sv = T.Server(LAB, ctl)
        while True:
            try:
                name = jobs.get_nowait()
            except queue.Empty:
                break
            try:
                r = one(sv, name)
                text = "%s after %d ticks%s" % ("done" if r["done"] else "HANG", r["ticks"], ", %d harvests" % r["harvests"] if a.harvests else "")
                text += " STOOD %s" % json.dumps(r["stood"]) if r["stood"] else ""
                text += " at %s, wants to go on to %s" % (r["cell"], (r["path"] or {}).get("destination")) if "cell" in r else ""
            except Exception as e:
                traceback.print_exc()
                r, text = {"name": name, "error": str(e)}, "BROKEN: %s" % e
            with lock:
                rows.append(r)
                print(time.strftime("%H:%M:%S"), name, text[:900], flush=True)
        sv.close()

    try:
        ts = [threading.Thread(target=work) for _ in range(min(a.jobs, jobs.qsize()))]
        [t.start() for t in ts]
        [t.join() for t in ts]
    finally:
        if a.nights:
            ctl.send("gamerule doDaylightCycle false")
            ctl.send("time set 2000")
    if a.json:
        json.dump(rows, open(a.json, "w"))
    broken, hang = sum("error" in r for r in rows), [r for r in rows if r.get("done") is False]
    for n in a.names.split(","):
        print("AGAIN %s: %d of %d stood still for ever" % (n, sum(r["name"] == n for r in hang), sum(r["name"] == n and "error" not in r for r in rows)))
    print("AGAIN: %d jobs, %d hang, %d broken" % (len(rows), len(hang), broken))
    return 2 if broken else 1 if hang else 0


if __name__ == "__main__":
    sys.exit(main())
