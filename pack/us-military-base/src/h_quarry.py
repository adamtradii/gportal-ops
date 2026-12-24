"""Quarries: a yard with a field office on top, and the pit the quarrier digs below it.
The mod looks for <name>shaft1.blueprint in the same folder and hangs it two blocks under the hut block, so yard and pit share one footprint."""
from h_craft import *
REG = []
A = 'infrastructure/mineshafts/'
def hut(path, w, d, h, levels=1, f=0):
    def deco(fn): REG.append((path, w, d, h, levels, f, fn)); return fn
    return deco

def rim(b, x0, x1, z0, z1, gap, post, rail, every=4):
    """guard rail around the pit mouth, open only where the ramp starts; a lantern on every other post"""
    ring = [(x, z0-1) for x in range(x0-1, x1+2)]+[(x1+1, z) for z in range(z0, z1+2)]+[(x, z1+1) for x in range(x1, x0-2, -1)]+[(x0-1, z) for z in range(z1, z0-1, -1)]
    for x, z in ring:
        if z == z0-1 and x in gap: continue
        k = (x-x0+1) if z in (z0-1, z1+1) else (z-z0+1); p = k % every == 0 or (x in (x0-1, x1+1) and z in (z0-1, z1+1)) or (z == z0-1 and (x+1 in gap or x-1 in gap))
        b.put(x, 1, z, post if p else rail)
        if p and (k % (2*every) == 0 or (z == z0-1 and (x+1 in gap or x-1 in gap))): b.put(x, 2, z, 'lantern')

def ramp(x, z, x0, x1, z0, z1, bw):
    """step number of the ramp at x,z: it starts in the front corner on the high x side and winds down along the wall, one block per step; None off the ramp"""
    a, c, A_, C = x1-x, z-z0, x1-x0, z1-z0; n1, n2 = C-2*bw+1, A_-2*bw+1
    if a < bw: return 0 if c < bw else n1+1 if c > C-bw else c-bw+1
    if c > C-bw: return n1+n2+2 if a > A_-bw else n1+1+a-bw+1
    if a > A_-bw: return 2*n1+n2+3 if c < bw else n1+n2+2+C-bw-c+1
    if c < bw: return 2*n1+n2+3+A_-bw-a+1

def pit(name, w, d, depth, box, bw, hutpos, spots):
    """the pit. Rock under the ramp stays, walls and floor are only filled where they are not solid, so it costs torches and loose stone"""
    x0, x1, z0, z1 = box
    @hut(A+name+'shaft', w, d, depth)
    def go(b, l, m):
        b.keep = True; Y = lambda y: depth+y                              # y is measured from the ground layer of the yard: -1 is the top layer of this file
        b.shell(x0-1, x1+1, 0, depth-1, z0-1, z1+1, SOLID)
        for x in range(x0, x1+1):
            for z in range(z0, z1+1):
                i = ramp(x, z, x0, x1, z0, z1, bw)
                for y in range(-depth, 0): b.put(x, Y(y), z, SOLID if y == -depth or (i is not None and y <= -i) else AIR)
        for x, z, f in [(x1, z, 'west') for z in range(z0, z1+1)]+[(x, z1, 'north') for x in range(x0, x1)]+[(x0, z, 'east') for z in range(z0, z1)]+[(x, z0, 'south') for x in range(x0+1, x1-bw+1)]:
            i = ramp(x, z, x0, x1, z0, z1, bw)
            if 3 <= i <= depth-1 and i % 6 == 3: b.put(x, Y(2-i), z, f'wall_torch[facing={f}]')
        for x, z in spots: b.put(x, 1, z, 'torch')
        ax, az = hutpos; b.anchor = (ax, depth-1, az); b.put(ax, depth-1, az, 'structurize:blocktagsubstitution'); b.tag(ax, depth-1, az, 'invisible')

# ---------- simple quarry: 12 x 14 pit, 32 deep, worked by hand
SB = (2, 13, 9, 22)
@hut(A+'simplequarry', 16, 24, 9)
def simple(b, l, _):
    m = M(2); x0, x1, z0, z1 = SB
    b.pad(0, 15, 7, 23, 'coarse_dirt'); b.pad(8, 15, 0, 8, m.pad); b.box(x0, x1, 0, 0, z0, z1, AIR); b.pad(x1-1, x1, z0, z0+1, m.pad)
    rim(b, x0, x1, z0, z1, (x1-1, x1), 'spruce_log[axis=y]', 'spruce_fence')
    gable(b, 1, 7, 2, 6, m, 'x', 3, step=6); fdoor(b, 4, 2, m); sign(b, 5, 2, 1); b.pad(3, 5, 0, 1, m.pad)
    Row(b, 'B', 2, 6, 3, 5, m).add('H@simplequarry R R', l); b.put(2, 1, 3, 'crafting_table'); b.put(6, 1, 3, 'barrel[facing=up]')
    # hand hoist on the rim with its bucket over the pit
    b.box(1, 1, 1, 6, 16, 16, 'spruce_log[axis=y]'); b.box(1, 6, 7, 7, 16, 16, 'spruce_log[axis=x]'); b.box(2, 2, 6, 6, 16, 16, 'spruce_planks'); b.box(5, 5, 3, 6, 16, 16, 'chain[axis=y]'); b.put(5, 2, 16, 'cauldron')
    pile(b, 8, 10, 3, 5, 'cobblestone', 2); lamp_post(b, 15, 1)
pit('simplequarry', 16, 24, 32, SB, 2, (2, 5), [(5, 12), (10, 12), (5, 18), (10, 18)])

# ---------- medium quarry: 24 x 24 pit, 64 deep, with haul road, conveyor and crane
MB = (4, 27, 12, 35)
@hut(A+'mediumquarry', 32, 40, 15)
def medium(b, l, _):
    m = M(4); x0, x1, z0, z1 = MB
    b.pad(0, 31, 0, 39, m.road); hazard(b, 0, 31, 0); b.box(x0, x1, 0, 0, z0, z1, AIR); b.pad(x1-2, x1, z0, z0+2, m.road)
    for z in range(z0-1, z1+2):
        for x in (x0-1, x1+1): b.put(x, 0, z, 'yellow_concrete' if z % 2 else 'black_concrete')
    for z in (z0-1, z1+1): hazard(b, x0-1, x1+1, z)
    rim(b, x0, x1, z0, z1, (x1-2, x1-1, x1), m.post, 'iron_bars')
    flat(b, 1, 9, 2, 7, m, 4, step=6); fdoor(b, 5, 2, m); sign(b, 6, 2, 1); b.pad(4, 6, 0, 1, m.pad); vent(b, 3, 6, 5); mast(b, 8, 6, 6, 4)
    Row(b, 'B', 2, 8, 3, 6, m).add('H@mediumquarry RR RR RR', l); b.put(2, 1, 3, 'crafting_table'); b.put(3, 1, 3, 'cartography_table'); b.put(8, 1, 3, 'barrel[facing=up]'); b.put(7, 1, 3, 'barrel[facing=up]')
    pile(b, 12, 16, 2, 6, 'gravel', 3); belt(b, 14, 5, 6, m); truck(b, 20, 2, False); jeep(b, 0, 18)
    # tower crane beside the haul road, hook over the pit
    striped(b, 1, 31, 12); b.box(0, 12, 13, 13, 31, 31, 'yellow_concrete'); b.put(0, 12, 31, 'polished_deepslate'); b.box(10, 10, 7, 12, 31, 31, 'chain[axis=y]'); b.put(10, 6, 31, 'stone_bricks'); b.put(1, 14, 31, 'glowstone')
    for x, z, f in ((2, 14, 'east'), (29, 19, 'west'), (29, 31, 'west'), (11, 37, 'north'), (21, 37, 'north')): flood(b, x, z, 9, f)
    lamp_post(b, 18, 3); lamp_post(b, 30, 9)
pit('mediumquarry', 32, 40, 64, MB, 3, (2, 6), [(x, z) for x in (9, 15, 22) for z in (17, 23, 30)])
