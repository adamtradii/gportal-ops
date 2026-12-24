"""Copies of the residence family of a pack with one deliberate fault each, to prove that labtest.py finds it.
  python3 broken.py <built pack dir> <out dir>      (scratch copies only)"""
import copy, os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import bpio
from nbtio import String

SRC, OUT = sys.argv[1:3]
FAM = "fundamentals/residence"


def load(level):
    with open("%s/%s%d.blueprint" % (SRC, FAM, level), "rb") as f:
        return bpio.read(f.read())


def cell(b, i):
    y, r = divmod(i, b.sx * b.sz)
    z, x = divmod(r, b.sx)
    return x, y, z


def state(b, name, props):
    """palette index of a state, added when it is new"""
    for i, (n, p) in enumerate(b.palette):
        if n == name and p == props:
            return i
    b.palette.append((name, props))
    b.root["palette"].append(bpio.state_nbt(name, props))
    return len(b.palette) - 1


def save(case, level, b):
    b.root["blocks"] = bpio.pack_blocks(b.flat)
    bpio.write("%s/%s/%s%d.blueprint" % (OUT, case, FAM, level), b.root)


def first(b, test):
    for i, v in enumerate(b.flat):
        if test(*b.palette[v]):
            return i
    raise SystemExit("nothing to break")


def case(name):
    d = "%s/%s/fundamentals" % (OUT, name)
    shutil.rmtree("%s/%s" % (OUT, name), ignore_errors=True)
    os.makedirs(d)
    for l in range(1, 6):
        shutil.copy("%s/%s%d.blueprint" % (SRC, FAM, l), d)
    print("%-16s" % name, end=" ")


case("intact"); print("unchanged copy")

case("wrong_level")
b = load(2)
n = 0
for te in b.root["tile_entities"]:
    sp = te.get("blueprintDataProvider")
    if sp is not None and "schematicName" in sp:
        print("residence2: schematicName %s -> residence3" % sp["schematicName"])
        sp["schematicName"] = String("residence3"); n += 1
assert n == 1, n
save("wrong_level", 2, b)

case("fence")
b = load(3)
i = first(b, lambda n, p: n.endswith(("_fence", "_wall", "_pane")) and "north" in p)
n, p = b.palette[b.flat[i]]
q = dict(p, north={"true": "false", "false": "true", "none": "low", "low": "none", "tall": "none"}[p["north"]])
b.flat[i] = state(b, n, q)
print("residence3 at %s: %s north %s -> %s" % (cell(b, i), n, p["north"], q["north"]))
save("fence", 3, b)

case("torch")
b = load(1)
air = first(b, lambda n, p: n == "minecraft:air")
free = [i for i, v in enumerate(b.flat) if b.palette[v][0] == "minecraft:air" and cell(b, i)[1] >= 3 and i - b.sx * b.sz >= 0
        and b.palette[b.flat[i - b.sx * b.sz]][0] == "minecraft:air" and 0 < cell(b, i)[2] < b.sz - 1
        and b.palette[b.flat[i + b.sx]][0] == "minecraft:air" and b.palette[b.flat[i - b.sx]][0] == "minecraft:air"]
i = free[0]
b.flat[i] = state(b, "minecraft:wall_torch", {"facing": "north"})
print("residence1 at %s: wall torch with air behind it" % (cell(b, i),))
save("torch", 1, b)

case("missing_level")
os.unlink("%s/missing_level/%s4.blueprint" % (OUT, FAM)); print("residence4 is not there")

FAM = "fundamentals/builder"                  # the residences have no racks
case("chest")
b = load(1)
i = first(b, lambda n, p: n == "minecolonies:blockminecoloniesrack")
b.flat[i] = state(b, "minecraft:chest", {"facing": "north", "type": "single", "waterlogged": "false"})
pos = cell(b, i)
print("builder1 at %s: rack -> chest" % (pos,))
save("chest", 1, b)
FAM = "fundamentals/residence"

case("half_bed")
b = load(2)
i = first(b, lambda n, p: n.endswith("_bed") and p.get("part") == "foot")
b.flat[i] = first(b, lambda n, p: n == "minecraft:air") * 0 + b.flat[first(b, lambda n, p: n == "minecraft:air")]
print("residence2 at %s: the foot of a bed is gone" % (cell(b, i),))
save("half_bed", 2, b)
