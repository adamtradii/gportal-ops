#!/usr/bin/env python3
"""Phase 1 acceptance run of the lab harness, on a FRESH world. Prints a transcript; exit code 0 = every check passed.

    MC_LAB=<lab folder> python3 lab/tests/acceptance.py [--keep-running] [--no-harnessless-boot] [--keep-world]

What it does: fresh world, boot, lab packs (23), lab loadall "Medieval Oak" (0 failures), the seven official level-1
buildings on the plot grid (anchor height taken from loadall's anchor_above_surface), lab wait, lab dump, lab blocks and
lab shapecheck over the buildings, lab registry -> lab/registry.json, the refusals, in-place upgrades 1..5 on the spare
plot, lab clear / lab flat / lab reset, clean stop, then boots WITHOUT the harness jar (the world of the run, then a fresh
world), the jar back in place and the world deleted.
"""
import json
import os
import shutil
import sys
import time

LAB = os.environ.get("MC_LAB") or os.path.join(os.path.expanduser("~"), "mc-lab")
sys.path.insert(0, LAB)
import labctl  # noqa: E402

OUT = os.path.join(LAB, "runs", "acceptance")
PACK = "Medieval Oak"
SURFACE_Y = 63           # top grass layer of the lab's flat world (srv/server.properties; checked below with lab blocks)
HUT_Y = SURFACE_Y + 2    # hut blocks of the pack used here
TOWNHALL_XZ = (8, 8)     # centre plot of the 3x3 grid of 48x48 plots inside the initial claim -64..79
# building -> plot centre (x, z)
PLOTS = [
    ("fundamentals/townhall1", 8, 8, "minecolonies:townhall"),
    ("fundamentals/builder1", -40, -40, "minecolonies:builder"),
    ("fundamentals/residence1", 8, -40, "minecolonies:residence"),
    ("craftsmanship/storage/warehouse1", 56, -40, "minecolonies:warehouse"),
    ("craftsmanship/storage/deliveryman1", -40, 8, "minecolonies:deliveryman"),
    ("military/guardtower1", 56, 8, "minecolonies:guardtower"),
    ("military/barracks1", -40, 56, "minecolonies:barracks"),
]
SPARE = (8, 56)

failures = []


def say(text=""):
    print(text, flush=True)


def check(ok, what):
    say(("  PASS  " if ok else "  FAIL  ") + what)
    if not ok:
        failures.append(what)


def cmd(text, timeout=180, show=True):
    say("> " + text)
    line = labctl.cmd(text, timeout=timeout)
    if show:
        say(line)
    return line


def refused(text, expect):
    say("> " + text)
    try:
        line = labctl.cmd(text, timeout=60)
        say(line)
        check(False, "expected LAB-FAIL containing '%s'" % expect)
    except labctl.LabError as e:
        say(str(e))
        check(expect in str(e), "refused with '%s'" % expect)


def load(name):
    with open(os.path.join(OUT, name)) as f:
        return json.load(f)


def box_of(line):
    lo, hi = labctl.kv(line)["box"].split("..")
    return [int(v) for v in lo.split(",")], [int(v) for v in hi.split(",")]


def main(argv):
    keep = "--keep-running" in argv
    t0 = time.time()
    labctl.fresh_world()
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    say("== boot on a fresh world")
    say("started in %.0f s" % labctl.start())
    harness_lines = [l for l in labctl.tail(400) if "labharness" in l.lower() or "Lab Harness" in l]
    for l in harness_lines[:4]:
        say(l)

    say("== packs")
    line = cmd("lab packs")
    check(labctl.kv(line)["count"] == "23", "23 structure packs registered")
    line = cmd('lab loadall "%s" %s/loadall.json' % (PACK, OUT))
    kv = labctl.kv(line)
    check(kv["fail"] == "0" and kv["ok"] == kv["files"], "every blueprint of the pack loads (%s files, %s failures)" % (kv["files"], kv["fail"]))
    info = {b["path"]: b for b in load("loadall.json")["blueprints"]}

    say("== ground level of the flat world")
    cmd("lab blocks 8 -64 8 8 %d 8 %s/column.json" % (SURFACE_Y + 3, OUT))
    col = load("column.json")
    column = [col["palette"][i] for i in col["blocks"]]
    say("  column x=8 z=8, top of y=-64..%d: " % (SURFACE_Y + 3) + ", ".join(column[-8:]))
    surface = -64 + max(i for i, s in enumerate(column) if s != "minecraft:air")
    check(surface == SURFACE_Y, "surface block is at y=%d" % SURFACE_Y)

    say("== the seven buildings, level 1")
    boxes = {}
    for path, x, z, btype in PLOTS:
        b = info[path]
        y = SURFACE_Y + b["anchor_above_surface"]
        say("  %s: anchor layer %d, surface layer %d (%s) -> anchor y = %d + %d = %d"
            % (path, b["anchor"][1], b["surface_layer"], b["surface_source"], SURFACE_Y, b["anchor_above_surface"], y))
        line = cmd('lab place "%s" "%s" %d %d %d NONE 1' % (PACK, path, x, y, z))
        kv = labctl.kv(line)
        check(kv["type"] == btype and kv["level"] == "1", "%s registered as %s level 1" % (path, btype))
        boxes[path] = box_of(line)
    cmd("lab wait")

    say("== dump")
    cmd("lab dump %s/dump.json" % OUT)
    dump = load("dump.json")
    check(len(dump["colonies"]) == 1, "one colony")
    colony = dump["colonies"][0]
    say("  colony id=%s name=%s pack=%s center=%s owner=%s state=%s claimed_chunks=%s x,z %s..%s"
        % (colony["id"], colony["name"], colony["pack"], colony["center"], colony["owner"], colony["state"],
           colony["claimed_chunks"]["count"], colony["claimed_chunks"]["min_block_xz"], colony["claimed_chunks"]["max_block_xz"]))
    by_pos = {tuple(b["pos"]): b for b in colony["buildings"]}
    for path, x, z, btype in PLOTS:
        y = SURFACE_Y + info[path]["anchor_above_surface"]
        b = by_pos.get((x, y, z))
        ok = b is not None and b["type"] == btype and b["level"] == 1 and b["path"] == path + ".blueprint" and b["pack"] == PACK
        check(ok, "dump: %s at %d,%d,%d level 1, path %s.blueprint" % (btype, x, y, z, path))
    res = by_pos[(8, SURFACE_Y + info["fundamentals/residence1"]["anchor_above_surface"], -40)]
    say("  residence beds (module_blocks): " + json.dumps(res["module_blocks"]))
    say("  residence tags: " + json.dumps(res["tags"]))
    check(any(e["block"].endswith("_bed") for e in res["module_blocks"].get("BedHandlingModule", [])), "residence lists a bed")
    wh = by_pos[(56, SURFACE_Y + info["craftsmanship/storage/warehouse1"]["anchor_above_surface"], -40)]
    racks = [e for e in wh["containers"] if e["block"] == "minecolonies:blockminecoloniesrack"]
    say("  warehouse containers: %d, of them racks: %d, first: %s" % (len(wh["containers"]), len(racks), json.dumps(wh["containers"][:3])))
    check(len(racks) >= 1, "warehouse lists its racks")
    bar = by_pos[(-40, SURFACE_Y + info["military/barracks1"]["anchor_above_surface"], 56)]
    say("  barracks towers: %s children: %s" % (json.dumps(bar.get("towers")), json.dumps(bar["children"])))
    for child in bar["children"]:
        t = by_pos[tuple(child)]
        say("  tower %s: type=%s level=%s parent=%s path=%s is_built=%s" % (child, t["type"], t["level"], t["parent"], t["path"], t["is_built"]))
    check(len(bar.get("towers") or []) == 1, "barracks lists one tower (a child building at level 0)")
    check(len(colony["buildings"]) == 8, "8 buildings in the dump (7 placed + the barracks tower child)")

    say("== blocks and shapecheck")
    lo, hi = boxes["fundamentals/residence1"]
    line = cmd("lab blocks %d %d %d %d %d %d %s/residence_blocks.json" % (*lo, *hi, OUT))
    rb = load("residence_blocks.json")
    check(len(rb["blocks"]) == rb["size"][0] * rb["size"][1] * rb["size"][2] and int(labctl.kv(line)["non_air"]) > 300,
          "residence box read: %s blocks, %s non-air, %d palette entries, %d block entities"
          % (len(rb["blocks"]), labctl.kv(line)["non_air"], len(rb["palette"]), len(rb["block_entities"])))
    for path, _, _, _ in PLOTS:
        lo, hi = boxes[path]
        name = path.split("/")[-1]
        line = cmd("lab shapecheck %d %d %d %d %d %d %s/shape_%s.json" % (*lo, *hi, OUT, name))
        kv = labctl.kv(line)
        check(kv["shape_mismatch"] == "0" and kv["cannot_survive"] == "0", "%s: checked=%s shape_mismatch=%s cannot_survive=%s"
              % (name, kv["checked"], kv["shape_mismatch"], kv["cannot_survive"]))

    say("== registry")
    line = cmd("lab registry %s" % os.path.join(LAB, "registry.json"), timeout=300)
    check(int(labctl.kv(line)["blocks"]) > 1000 and labctl.kv(line)["block_errors"] == "0", "registry written")

    say("== refusals")
    refused('lab place "%s" "fundamentals/builder1" 300 %d 300 NONE 1' % (PACK, HUT_Y), "no colony claims")
    refused('lab place "%s" "fundamentals/townhall1" 56 %d 56 NONE 1' % (PACK, HUT_Y), "the mod refused")
    refused('lab place "%s" "fundamentals/townhall1" 600 %d 600 NONE 1' % (PACK, HUT_Y), "already owns colony")
    refused('lab place "%s" "fundamentals/builder1" 8 %d -40 NONE 1' % (PACK, HUT_Y), "already holds a minecolonies:residence")
    refused('lab place "%s" "fundamentals/residence1" %d %d %d NONE 7' % (PACK, SPARE[0], HUT_Y, SPARE[1]), "above the maximum")
    refused('lab place "%s" "fundamentals/nosuch1" %d %d %d NONE 1' % (PACK, SPARE[0], HUT_Y, SPARE[1]), "blueprint not found")

    say("== in-place upgrades on the spare plot, then wipe")
    for lvl in range(1, 6):
        line = cmd('lab place "%s" "fundamentals/residence%d" %d %d %d NONE %d' % (PACK, lvl, SPARE[0], HUT_Y, SPARE[1], lvl), show=False)
        kv = labctl.kv(line)
        say("  level %d: mode=%s level=%s schematic=%s containers=%s" % (lvl, kv["mode"], kv["level"], kv["schematic"], kv["containers"]))
        check(kv["level"] == str(lvl) and (lvl == 1 or kv["mode"].startswith("upgrade")), "residence%d placed in place, level %d" % (lvl, lvl))
    cmd("lab dump %s/dump_upgraded.json" % OUT)
    up = {tuple(b["pos"]): b for b in load("dump_upgraded.json")["colonies"][0]["buildings"]}[(SPARE[0], HUT_Y, SPARE[1])]
    check(up["level"] == 5 and up["path"] == "fundamentals/residence5.blueprint", "dump: level 5, path fundamentals/residence5.blueprint")
    lo, hi = box_of(line)
    line = cmd("lab shapecheck %d %d %d %d %d %d %s/shape_residence5.json" % (*lo, *hi, OUT))
    line = cmd("lab clear %d %d %d %d %d %d" % (*lo, *hi))
    check(labctl.kv(line)["buildings_unregistered"] == "1", "lab clear unregistered the residence")
    cmd("lab flat %d %d %d %d" % (lo[0], lo[2], hi[0], hi[2]))
    line = cmd('lab place "%s" "fundamentals/builder1" %d %d %d NONE 1' % (PACK, SPARE[0], HUT_Y, SPARE[1]), show=False)
    check(labctl.kv(line)["mode"] == "new" and labctl.kv(line)["type"] == "minecolonies:builder", "another building type registers on the wiped plot")
    lo, hi = box_of(line)
    cmd("lab clear %d %d %d %d %d %d" % (*lo, *hi))
    cmd("lab flat %d %d %d %d" % (lo[0], lo[2], hi[0], hi[2]))
    cmd("lab dump %s/dump_after_wipe.json" % OUT)
    after = load("dump_after_wipe.json")["colonies"][0]
    check(len(after["buildings"]) == 8, "the colony is back to its 8 buildings")

    say("== reset")
    cmd("lab reset")
    cmd("lab dump %s/dump_after_reset.json" % OUT)
    check(len(load("dump_after_reset.json")["colonies"]) == 0, "no colony left after lab reset")

    if keep:
        say("server left running (--keep-running)")
        return 1 if failures else 0
    say("== clean stop")
    check(labctl.stop(), "server stopped")
    stop_lines = [l for l in labctl.tail(60) if "Stopping server" in l or "All dimensions are saved" in l or "Exception" in l]
    for l in stop_lines:
        say("  " + l)

    if "--no-harnessless-boot" not in argv:
        say("== boot WITHOUT the harness jar")
        jar = os.path.join(labctl.SRV, "mods", "labharness-1.0.jar")
        parked = os.path.join(LAB, "runs", "labharness-1.0.jar.parked")
        os.replace(jar, parked)
        try:
            # 1. the world the harness worked in: NeoForge notes that a mod recorded in level.dat is gone, nothing else
            say("started in %.0f s (world of this run)" % labctl.start())
            with open(labctl.OUT, errors="replace") as f:
                log = f.read()
            mentions = [l for l in log.splitlines() if "labharness" in l.lower() or "Lab Harness" in l]
            for l in mentions:
                say("  " + l)
            check("Done (" in log, "server reaches Done without the harness on the world of this run")
            check(mentions == ["labharness (version 1.0 -> MISSING)"], "only trace: NeoForge's note that level.dat lists a mod that is gone")
            labctl.stop()
            # 2. a fresh world: no trace at all
            labctl.fresh_world()
            say("started in %.0f s (fresh world)" % labctl.start())
            with open(labctl.OUT, errors="replace") as f:
                log = f.read()
            for l in log.splitlines():
                if "Done (" in l or "mod file" in l.lower() and "mods/" in l:
                    say("  " + l.strip())
            check("Done (" in log, "server reaches Done without the harness on a fresh world")
            check("labharness" not in log.lower() and "Lab Harness" not in log, "no trace of the harness in the log")
            try:
                labctl.cmd("lab packs", timeout=20)
                check(False, "the lab command is gone")
            except labctl.LabError as e:
                say("  " + str(e))
                check("rejected" in str(e), "the lab command is gone (rejected by the command parser)")
            labctl.stop()
        finally:
            if labctl.running():
                labctl.stop()
            os.replace(parked, jar)
        check(os.path.isfile(jar), "harness jar back in srv/mods")
    if "--keep-world" not in argv:
        labctl.fresh_world()
        check(not os.path.exists(os.path.join(labctl.SRV, "world")), "world deleted, server stopped")

    say("")
    say("%d failures, %.0f s" % (len(failures), time.time() - t0))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
