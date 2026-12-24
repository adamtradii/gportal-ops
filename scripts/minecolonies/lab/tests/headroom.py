#!/usr/bin/env python3
"""headroom.py <pack folder> [text in a path ..]
Places in upgrades where a hired builder gets caught for ever between a low new block and something that still hangs from the level before.
No server needed, only the lab's block list (registry.json). One second for a pack of 340 files.

An upgrade sets a bed, a slab or a stair into the cell where the builder stands (the mod allows it: he keeps his place while the next block is near,
and nobody looks at the second half of a bed). The game's move control makes him jump onto it. On his way out into the next cell his head meets a
lantern, chain or bar that hangs two blocks above the floor there and is taken away only at the end of the upgrade. The low block carries him, so he
cannot drop under it; his middle is already in the next cell, so the mod's search takes him for standing on the floor there and plans on from there.
His goal is less than 3 blocks away, so the mod never frees him. Seen with a real builder: barracks tower 2 -> 3 of the US Military Base pack.
AND STAYS = the new level has the hanging thing at the same place. Exit code 1 when there is such a place."""
import collections, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import bpio

RULES = T.Rules(LAB)
KEEPS = ("blocksubstitution", "blocktagsubstitution", "blocksolidsubstitution", "blockfluidsubstitution")
SIDE = {"east": (1, 0), "west": (-1, 0), "south": (0, 1), "north": (0, -1)}
AIR = ("minecraft:air", {})


def stage(name):
    """in which stage the builder sets a block (AbstractEntityAIStructure.skipBuilding / skipDecorate, BlockUtils.checkOrInit)"""
    k = name.split(":")[1]
    b = RULES.blocks[name]
    if b["air"]:
        return "air"                                             # taken away at the end, in CLEAR_NON_SOLIDS
    if k in KEEPS:
        return "keep"
    if b["fluid"] or name in RULES.tags["minecolonies:decoblocks"]:
        return "decorate"
    if name in RULES.tags["structurize:weak_solid_blocks"]:
        return "weak"
    return "solid" if not (b["needs_support_default"] or b["replaceable"] or b["fallable"] or b["collision"] == "empty") else "decorate"


def top(state):
    """height of the block's collision box inside its cell, 0 = nothing there"""
    name, p = state
    k, b = name.split(":")[1], RULES.blocks[name]
    if b["collision"] == "empty" or k in KEEPS and k != "blocksolidsubstitution":
        return 0
    if b["collision"] == "full":
        return 1
    if k.endswith("_bed"):
        return 0.5625
    if k.endswith("slab"):
        return 0.5 if p["type"] == "bottom" else 1
    if k.endswith("stairs"):
        return 0.5 if p["half"] == "bottom" else 1
    if k.endswith("trapdoor"):
        return 0.1875 if p["half"] == "bottom" and p["open"] == "false" else 1
    if k.endswith("carpet"):
        return 0.0625
    if k.startswith("potted"):
        return 0.375
    return {"stonecutter": 0.5625, "lantern": 0.5625, "soul_lantern": 0.5625, "campfire": 0.4375, "soul_campfire": 0.4375, "cake": 0.5, "chest": 0.875, "trapped_chest": 0.875,
            "enchanting_table": 0.75, "soul_sand": 0.875, "mud": 0.875, "farmland": 0.9375, "dirt_path": 0.9375, "brewing_stand": 0.875, "flower_pot": 0.375,
            "lectern": 0.875}.get(k, 1)


def hangs(state):
    """lower side of a thin thing in the middle of its cell, None = no such thing; thick things stop him before his middle is over the border"""
    k = state[0].split(":")[1]
    if k in ("lantern", "soul_lantern"):
        return 0.0625 if state[1]["hanging"] == "true" else 0
    return 0 if k in ("chain", "end_rod", "lightning_rod", "iron_bars") or k.endswith(("_pane", "_fence", "nether_brick_fence")) else None


def places(old_bp, new_bp):
    shift = [new_bp.anchor[i] - old_bp.anchor[i] for i in range(3)]
    size = (new_bp.sx, new_bp.sy, new_bp.sz)

    def new(x, y, z):
        return bpio.at(new_bp, x, y, z)

    def old(x, y, z):
        c = (x - shift[0], y - shift[1], z - shift[2])
        return bpio.at(old_bp, *c) if all(0 <= c[i] < (old_bp.sx, old_bp.sy, old_bp.sz)[i] for i in range(3)) else AIR

    def now(x, y, z, layer):
        """the world at this moment: up to this layer the new solid blocks stand, everything else is still from the old level"""
        if not all(0 <= c < size[i] for i, c in enumerate((x, y, z))):
            return AIR if y > 0 else ("minecraft:stone", {})
        n = new(x, y, z)
        return n if y <= layer and stage(n[0]) == "solid" else old(x, y, z)

    def free(x, y, z, layer):
        return top(now(x, y, z, layer)) <= 0.1 and top(now(x, y + 1, z, layer)) <= 0.1 and top(now(x, y - 1, z, layer)) >= 0.4
    for y in range(1, size[1] - 2):
        for z in range(size[2]):
            for x in range(size[0]):
                n = new(x, y, z)
                t = top(n)
                if not 0.27 <= t < 1 or stage(n[0]) not in ("solid", "weak") or old(x, y, z) == n:
                    continue
                if top(old(x, y, z)) > 0.1 or top(now(x, y + 1, z, y)) > 0.1 or top(now(x, y - 1, z, y)) < 0.4:
                    continue                                     # nobody can have stood here
                for d in SIDE.values():
                    if n[0].endswith("stairs") and SIDE[n[1]["facing"]] == d:
                        continue                                 # the high side of a stair: there he stands on a full block, the search knows that
                    cx, cz = x + d[0], z + d[1]
                    h = now(cx, y + 2, cz, y)
                    u = hangs(h)
                    if u is not None and 2 + u < t + 1.8 and free(cx, y, cz, y):
                        yield n, (x, y, z), (cx, y, cz), h, new(cx, y + 2, cz) == h if y + 2 < size[1] else False


def main():
    root, names = T.find_pack(sys.argv[1]), sys.argv[2:]
    fams = collections.defaultdict(dict)
    for d, _, fs in os.walk(root):
        for f in fs:
            r = os.path.relpath(os.path.join(d, f), root)
            m = re.match(r"(.*?)(\d)\.blueprint$", r)
            if m and (not names or any(n in r for n in names)):
                fams[m.group(1)][int(m.group(2))] = os.path.join(d, f)
    ups = found = 0
    for f in sorted(fams):
        levels = sorted(fams[f])
        for a, b in zip(levels, levels[1:]):
            ups += 1
            for n, c, beside, h, stays in places(*[bpio.read(open(fams[f][i], "rb").read()) for i in (a, b)]):
                found += 1
                print("%s %d -> %d: new %s at %d,%d,%d beside %d,%d,%d, where the old %s hangs at %d,%d,%d%s" % (
                    f, a, b, bpio.format_state(*n).replace("minecraft:", ""), *c, *beside, h[0].split(":")[1], beside[0], beside[1] + 2, beside[2], " AND STAYS" if stays else ""))
    print("HEADROOM: %d upgrades, %d places where a builder can be caught" % (ups, found))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
