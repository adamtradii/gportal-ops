#!/usr/bin/env python3
"""Proof of 'lab reloadpacks': a new pack folder and a blueprint changed on disk are both used without a restart.
usage: prove_reload.py <pack folder>      (works on a copy under another name)"""
import collections, json, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import LAB, T
import bpio
from nbtio import String

ctl = T.load_labctl(LAB)
ctl.start()
root = T.find_pack(sys.argv[1]); name = "Lab Proof Pack"
dst = os.path.join(ctl.SRV, "blueprints", "proof_reload")
out = os.path.join(LAB, "runs", "reload"); os.makedirs(out, exist_ok=True)
MARK = "minecraft:diamond_block"


def cmd(t):
    print("> " + t); r = ctl.cmd(t); print(r); return r


def place_and_read(x, tag):
    box = ctl.kv(cmd('lab place "%s" "%s" %d 70 2000 NONE 0' % (name, rel, x)))["box"]
    f = os.path.join(out, tag + ".json")
    cmd("lab blocks %s %s" % (box.replace("..", ",").replace(",", " "), f))
    with open(f) as h:
        j = json.load(h)
    return collections.Counter(j["palette"][i] for i in j["blocks"])[MARK]


shutil.rmtree(dst, ignore_errors=True)
shutil.copytree(root, dst)
with open(os.path.join(dst, "pack.json"), "w") as h:
    json.dump(dict(T.pack_meta(root), name=name), h)
assert name in cmd("lab reloadpacks")
cmd('lab loadall "%s" %s/loadall.json' % (name, out))
with open(out + "/loadall.json") as h:
    small = sorted((b["size"][0] * b["size"][1] * b["size"][2], b["path"]) for b in json.load(h)["blueprints"] if not b["is_hut"])
rel = next(p for n, p in small if n >= 30)
before = place_and_read(2000, "before")
path = os.path.join(dst, rel + ".blueprint")
with open(path, "rb") as h:
    b = bpio.read(h.read())
used = collections.Counter(b.flat)
i = next(i for i, _ in used.most_common() if not b.palette[i][0].endswith("air") and not b.palette[i][0].startswith("structurize:"))
print("changing on disk, %s: %s -> %s, %d cells" % (rel, b.palette[i][0], MARK, used[i]))
b.root["palette"][i]["Name"] = String(MARK); b.root["palette"][i].pop("Properties", None)
bpio.write(path, b.root)
assert name in cmd("lab reloadpacks")
after = place_and_read(2040, "after")
shutil.rmtree(dst)
gone = name not in ctl.kv(cmd("lab reloadpacks"))["local"]
cmd("lab clear 1980 60 1980 2080 100 2040"); cmd("lab flat 1980 1980 2080 2040")
ok = before == 0 and after == used[i] and gone
print("%s: %s blocks before %d, after the change and a reload %d (file %d); pack gone after deleting its folder: %s" % ("PASS" if ok else "FAIL", MARK, before, after, used[i], gone))
sys.exit(not ok)
