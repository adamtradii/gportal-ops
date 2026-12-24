"""Military huts: guard tower, barracks with its corner towers, gatehouse, rifle range, combat academy."""
from shapes import *
from h_fund import pick
from h_craft import apron
REG = []
def mats(l):
    """pack materials, with a cobble footing on level 1"""
    m = M(l); m.base = 'cobblestone' if l == 1 else m.base; return m
def hut(path, w, d, h, levels=5, f=1):
    def deco(fn): REG.append((path, w, d, h, levels, f, lambda b, l, _: fn(b, l, mats(l)))); return fn
    return deco

# ---------- small pieces shared by the towers
GRAY, WHITE, RED = 'light_gray_concrete', 'white_concrete', 'red_concrete'
def bed(b, x, z, f, y=1):
    """bed with the pillow at x,z; f is the way the pillow end points"""
    dx, dz = STEP[OPP[f]]; b.put(x, y, z, f'green_bed[facing={f},part=head]'); b.put(x+dx, y, z+dz, f'green_bed[facing={f},part=foot]')
def climb(b, x, z, y1, f, post=None):
    """ladder up through the deck at height y1. With a post one more rung stands level with the upper floor and people walk off sideways:
    who got on from the side or in mid-jump can miss the top by a hair and then hangs there for good (rule 11 in CLAUDE.md)"""
    dx, dz = {'north': (0, 1), 'south': (0, -1), 'west': (1, 0), 'east': (-1, 0)}[f]
    if post: b.put(x+dx, y1+1, z+dz, post)
    for y in range(1, y1+(2 if post else 1)): b.put(x, y, z, f'ladder[facing={f}]')
def lamp(b, x, y, z): b.put(x, y, z, 'lantern[hanging=true]')
def rack(b, x, y, z, f): b.put(x, y, z, f'blockminecoloniesrack[facing={f}]')
def chair(b, x, y, z, m, back): b.put(x, y, z, f'{m.chair}_stairs[facing={back}]')
def posts(b, xs, zs, y0, y1, q):
    for x in xs:
        for z in zs: b.box(x, x, y0, y1, z, z, q)
def crenels(b, x0, x1, z0, z1, y, low, high):
    """firing parapet: one full course with a raised block on every third one"""
    b.shell(x0, x1, y, y, z0, z1, low)
    for x in range(x0, x1+1):
        for z in range(z0, z1+1):
            if (x in (x0, x1) or z in (z0, z1)) and (x-x0+z-z0) % 3 == 0: b.put(x, y+1, z, high)
def radar(b, x, y, z, r=2):
    """flat radar panel on a short post, all in one plane so every block holds on to the next"""
    b.box(x, x, y, y+1, z, z, 'polished_deepslate')
    for k in range(-r, r+1): b.put(x+k, y+2, z, WHITE); b.put(x+k, y+3, z, RED if abs(k) % 2 == r % 2 else WHITE)
def flatroof(b, x0, x1, z0, z1, y, m): b.box(x0, x1, y, y, z0, z1, m.roof); b.shell(x0, x1, y, y, z0, z1, m.top)

@hut('military/guardtower', 8, 8, 24)
def guardtower(b, l, m):
    """bunk room below, lookout above. Levels 1 and 2 have a ladder at 3,4; from level 3 on a winding stair in the shaft, the same on every level"""
    P = pick(l, 4, 8, 10, 12, 14)                                        # deck height
    b.pad(0, 7, 0, 7, m.pad); b.pad(1, 6, 1, 6, m.floor)
    b.shell(1, 6, 1, 3, 1, 6, m.wall); b.shell(1, 6, 1, 1, 1, 6, m.base); posts(b, (1, 6), (1, 6), 1, 3, m.rib); b.box(1, 6, 4, 4, 1, 6, m.top)
    for z in (3, 4): b.put(1, 2, z, m.glass); b.put(6, 2, z, m.glass)
    fdoor(b, 3, 1, m); sign(b, 4, 2, 0); b.box(3, 3, 1, 3, 5, 5, m.rib)
    b.hut(5, 2, 'guardtower', 'west'); bed(b, 5, 5, 'south'); b.put(4, 1, 5, 'crafting_table'); b.put(2, 1, 5, 'barrel[facing=up]'); hang(b, *((4, 3, 3) if l < 3 else (5, 3, 3)))
    if l >= 3: rack(b, 2, 1, 3, 'east'); b.put(2, 1, 4, 'barrel[facing=up]')     # fills the dead corner beside the ladder
    # ---- legs or shaft
    if l == 2:
        posts(b, (1, 6), (1, 6), 5, 7, m.rib); b.box(3, 3, 5, 7, 5, 5, m.rib)
        for x, z, f in ((2, 1, 'west'), (5, 1, 'east'), (2, 6, 'west'), (5, 6, 'east'), (1, 2, 'north'), (1, 5, 'south'), (6, 2, 'north'), (6, 5, 'south')): b.put(x, 7, z, f'dark_oak_stairs[half=top,facing={f}]')
    if l >= 3:
        for y in range(5, P): b.shell(2, 5, y, y, 2, 5, GRAY if l == 3 else RED if (y-5) % 4 > 1 else WHITE)
        for y in range(6, P-1, 3): b.put(2, y, 3, m.glass); b.put(5, y, 3, m.glass)
    # ---- lookout
    b.box(0, 7, P, P, 0, 7, m.top)
    if l < 3: climb(b, 3, 4, P, 'north', m.rib); lamp(b, 4, P-1, 3)
    else:
        b.box(4, 4, 1, 3, 5, 5, m.rib); b.put(4, 1, 4, 'crafting_table'); winding(b, ((3, 4), (4, 4), (4, 3), (3, 3)), P, 'polished_deepslate')
        for y in range(8, P, 4): b.put(3, y, 4, 'wall_torch[facing=east]')
    if l == 1:
        b.shell(0, 7, 5, 5, 0, 7, 'spruce_fence'); posts(b, (0, 7), (0, 7), 5, 6, m.rib); b.put(0, 7, 0, 'lantern'); b.put(7, 7, 7, 'lantern'); b.put(6, 5, 6, 'barrel[facing=up]')
        return
    lamp(b, 4, P+3, 1 if l == 4 else 3); b.put(6, P+1, 6, 'barrel[facing=up]')      # level 4: where level 5 puts the map table (rule 15)
    b.shell(0, 7, P+1, P+1, 0, 7, pick(l, None, 'spruce_planks', GRAY, m.rib)); flatroof(b, 0, 7, 0, 7, P+4, m)
    if l >= 4: b.shell(0, 7, P+2, P+3, 0, 7, m.glass)
    posts(b, (0, 7), (0, 7), P+1, P+3, m.rib)
    if l == 2: b.box(2, 5, P+5, P+5, 2, 5, m.roof)
    if l >= 3: b.put(5, P+1, 1, m.desk); chair(b, 5, P+1, 2, m, 'south'); b.put(1, P+1, 6, 'lectern[facing=north]')
    if l >= 4:
        b.put(4, P+1, 1, 'cartography_table'); hazard(b, 0, 7, 0)
        for x in (3, 4): b.put(x, P+4, 0, 'glowstone'); b.put(x, P+4, 7, 'glowstone')
    if l >= 5:
        for z in (3, 4): b.put(0, P+4, z, 'glowstone'); b.put(7, P+4, z, 'glowstone')
        radar(b, 3, P+5, 3); mast(b, 6, 6, P+5, 3)

@hut('military/barrackstower', 8, 8, 24)
def corner_tower(b, l, m):
    """8x8 corner post, drawn for the north-west plot of the barracks: north and west sides face out, the door opens south into the yard.
    The hut block stands at x=4 so a mirrored barracks (the game never mirrors a tower) only shifts it one block into the yard."""
    S = pick(l, 1, 1, 2, 2, 3); top = 4*S; wall = pick(l, 'spruce_planks', 'stone_bricks', GRAY)
    b.pad(0, 7, 0, 7, m.floor)
    for y in range(0, top, 4):                                           # storeys: three clear blocks and a floor above
        b.shell(0, 7, y+1, y+3, 0, 7, wall)
        if y == 0: b.shell(0, 7, 1, 1, 0, 7, m.base)
        posts(b, (0, 7), (0, 7), y+1, y+3, m.rib); b.box(0, 7, y+4, y+4, 0, 7, m.top); hang(b, 3, y+3, 4)
        for a in (3, 4): b.put(a, y+2, 0, m.glass); b.put(0, y+2, a, m.glass); b.put(7, y+2, a, m.glass); b.put(a, y+2, 7, m.glass)
    fdoor(b, 4, 7, m, 'north'); b.put(6, 1, 1, m.base)
    winding(b, ((6, 2), (6, 1), (5, 1), (5, 2)), top, pick(l, 'spruce', 'dark_oak', 'polished_deepslate'))
    # ---- ground floor: hut, two bunks, stores
    b.hut(4, 1, 'barrackstower', 'south'); b.put(2, 1, 1, 'crafting_table'); b.put(3, 1, 1, 'barrel[facing=up]'); bed(b, 1, 1, 'north')
    rack(b, 6, 1, 6, 'west')
    if l >= 2: bed(b, 1, 6, 'south')
    if l >= 3:                                                           # first floor: a row of bunks with lockers between
        rack(b, 6, 1, 5, 'west')
        for i in range(l-2): bed(b, 1, 1+2*i, 'west', 5); b.put(1, 5, 2+2*i, 'barrel[facing=east]')
        b.put(5, 5, 5, m.desk); chair(b, 4, 5, 5, m, 'west'); chair(b, 5, 5, 6, m, 'south'); b.put(6, 5, 6, 'bookshelf')
    if l >= 4: rack(b, 6, 2, 6, 'west'); rack(b, 6, 2, 5, 'west')
    if l >= 5:                                                           # second floor: ready room
        b.box(2, 4, 9, 9, 1, 1, m.desk); b.put(3, 9, 1, 'cartography_table'); chair(b, 2, 9, 2, m, 'south'); chair(b, 4, 9, 2, m, 'south'); b.put(1, 9, 6, 'lectern[facing=north]')
        b.box(1, 1, 9, 10, 3, 4, 'bookshelf'); rack(b, 6, 9, 6, 'west'); rack(b, 6, 9, 5, 'west')
    # ---- roof deck
    if l == 1: b.shell(0, 7, 5, 5, 0, 7, 'spruce_fence'); posts(b, (0, 7), (0, 7), 5, 6, m.rib); b.put(0, 7, 0, 'lantern'); b.put(7, 7, 7, 'lantern')
    if l in (2, 3, 5): crenels(b, 0, 7, 0, 7, top+1, wall, m.rib if l > 2 else wall)
    if l == 2:                                                           # timber shelter over the outer corner
        posts(b, (0, 4), (0, 4), 5, 7, m.rib); flatroof(b, 0, 4, 0, 4, 8, m); lamp(b, 2, 7, 3)               # not beside the bed that comes with level 3 (rule 14)
    if l == 3: b.box(0, 0, 9, 11, 0, 0, m.rib); b.put(0, 12, 0, 'lantern'); b.put(7, 10, 7, 'lantern')
    if l == 4:                                                           # roofed gun deck
        b.shell(0, 7, 9, 9, 0, 7, wall); posts(b, (0, 7), (0, 7), 9, 11, m.rib); flatroof(b, 0, 7, 0, 7, 12, m); hang(b, 3, 11, 4)
        for a in (3, 4): b.put(a, 12, 0, 'glowstone'); b.put(0, 12, a, 'glowstone')
    if l == 5:                                                           # glazed post on the outer corner, mast on top
        b.shell(0, 4, 13, 13, 0, 4, m.rib); b.shell(0, 4, 14, 15, 0, 4, m.glass); posts(b, (0, 4), (0, 4), 13, 15, m.rib); b.box(4, 4, 13, 14, 2, 2, AIR); flatroof(b, 0, 4, 0, 4, 16, m)
        lamp(b, 2, 15, 2); b.put(2, 16, 0, 'glowstone'); b.put(0, 16, 2, 'glowstone'); mast(b, 1, 1, 17, 4); b.put(7, 15, 7, 'lantern'); b.box(7, 7, 13, 14, 7, 7, m.rib)

PLOTS = [(0, 0, 0), (24, 0, 1), (24, 24, 2), (0, 24, 3)]                 # corner of each tower plot and its quarter turns
@hut('military/barracks', 32, 32, 24)
def barracks(b, l, m):
    b.pad(0, 31, 0, 31, pick(l, 'coarse_dirt', 'gravel', 'smooth_stone'))
    wall, hi, wire = pick(l, ('spruce_planks', 3, 'spruce_fence'), ('stone_bricks', 3, 'spruce_fence'), (GRAY, 4, 'iron_bars'))
    def run(axis, fix, a0, a1):
        """stretch of perimeter wall with a post on every fourth block and wire on top"""
        for a in range(a0, a1+1):
            x, z = (a, fix) if axis == 'x' else (fix, a); post = (a-a0) % 4 == 0 or a == a1
            b.put(x, 0, z, 'stone_bricks'); b.box(x, x, 1, hi, z, z, m.rib if post else wall); b.put(x, hi+1, z, m.edge if post else wire)
            if l < 3 and not post: b.put(x, 1, z, m.base)
    run('x', 0, 8, 11); run('x', 0, 20, 23); run('x', 31, 8, 23); run('z', 0, 8, 23); run('z', 31, 8, 23)
    # back gate: from level 4 all four towers stand and close the ring. Whoever is behind it does not find the way round to the front gate.
    if l >= 4:
        fdoor(b, 15, 31, m, 'north', 2); b.put(16, hi, 31, wall); b.put(16, hi+1, 31, wire)
        for x in (14, 17): b.box(x, x, 1, hi, 31, 31, m.rib); b.put(x, hi+1, 31, m.edge)
    # ---- gate and road
    b.pad(12, 19, 0, 10, m.road); posts(b, (12, 19), (0,), 1, 6, m.rib); b.box(12, 19, 6, 6, 0, 0, m.top); hazard(b, 13, 18, 0)
    if l < 3: hang(b, 14, 5, 0); hang(b, 17, 5, 0)
    else: hazard(b, 13, 18, 0, 5); b.box(12, 19, 7, 7, 0, 0, m.edge); text(b, 'HQ', 12, 3)
    # ---- headquarters hall
    z1 = pick(l, 18, 19, 20, 21, 22); gable(b, 10, 21, 11, z1, m, 'z', 4); fdoor(b, 15, 11, m, n=2); sign(b, 17, 2, 10); b.pad(14, 17, 10, 10, m.pad)
    for z in (13, z1-2): lamp(b, 12, 5, z); lamp(b, 19, 5, z)
    Row(b, 'W', 11, 20, 12, z1-1, m).add('C b H@barracks _ R1 R3 R5', l); Row(b, 'E', 11, 20, 12, z1-1, m).add('S G2 A3 _ _ R2 R4 KK5', l)
    for z in range(14, z1-2):                                            # briefing table, longer every level
        for x in (15, 16): b.put(x, 1, z, m.desk)
        for x, f in ((14, 'west'), (17, 'east')): chair(b, x, 1, z, m, f); b.tag(x, 1, z, 'sit_in')
    b.put(15, 1, z1-1, 'cartography_table'); b.put(16, 1, z1-1, 'lectern[facing=north]'); b.box(14, 17, 3, 3, z1, z1, m.glass)
    if l >= 2: posts(b, (13, 18), (9,), 1, 3, m.rib); b.box(13, 18, 4, 4, 9, 10, m.top)
    # ---- yard
    for x, z in ((10, 2), (21, 2), (22, 30), (6, 9), (6, 22), (25, 12), (25, 22), (17, 24), (10, 30))[:8 if l == 5 else 9]: lamp_post(b, x, z)      # none right beside a tower plot: the fence would join the tower
    if l < 3:
        b.put(4, 1, 15, 'campfire'); b.box(3, 5, 1, 1, 13, 13, 'spruce_log[axis=x]'); b.box(3, 5, 1, 1, 17, 17, 'spruce_log[axis=x]'); b.box(6, 6, 1, 1, 14, 16, 'spruce_log[axis=z]')
        crates(b, 28, 12, pick(l, 3, 6))
    if l == 2: flagpole(b, 20, 6, 8, False)
    if l >= 3:
        flagpole(b, 20, 6, 13); [b.put(x, 0, z, 'yellow_concrete') for x in (3, 5, 7) for z in range(12, 21, 2)]
        for z in (8, 16, 20): b.pad(25, 30, z, z, WHITE)                 # parking bays
        tank(b, 20, 27, 5)
    if l >= 4:
        flood(b, 8, 11, 9); flood(b, 23, 11, 9); b.frame(25, 17, 3, 3, 5); jeep(b, 0, 0); b.pop(); b.box(1, 1, 1, 1, 14, 18, 'polished_andesite'); b.put(1, 2, 16, 'lectern[facing=east]'); crates(b, 2, 21, 5, 1)
    if l >= 5:
        truck(b, 27, 9); b.pad(9, 16, 23, 30, 'gray_concrete'); b.shell(9, 16, 0, 0, 23, 30, 'yellow_concrete'); [b.put(x, 0, z, 'glowstone') for x in (9, 16) for z in (23, 30)]            # helipad behind the hall
        for x in (11, 14): b.pad(x, x, 25, 28, WHITE)
        b.pad(12, 13, 26, 27, WHITE); radar(b, 15, 9, 13, 3); mast(b, 16, 20, 9, 5)
    for x, z in ((16, 2), (5, 10), (24, 14)): b.tag(x, 0, z, 'patrol_point')      # mounted patrols come here instead of a lot corner
    # ---- tower plots. An unlocked plot is left to its tower: only the hut block is ours, the rest keeps whatever stands there.
    # A plot that is still locked stays bare ground, because nothing placed here could be cleared away later.
    for i, (ox, oz, r) in enumerate(PLOTS):
        b.frame(ox, oz, r, 8, 8)
        if i < l:
            b.pad(0, 7, 0, 7, SOLID); b.box(0, 7, 1, b.h-1, 0, 7, SUB); b.box(8, 8, 1, b.h-1, 1, 7, SUB); b.put(4, 1, 1, 'blockhutbarrackstower[facing=south]')
        else:
            b.pad(0, 7, 0, 7, 'gravel'); [b.put(x, 0, z, 'yellow_concrete') for x in (0, 7) for z in (0, 7)]
        b.pop()

def portcullis(b, x0, z):
    """iron gate three wide and four high. It goes into the blueprint raised, or the builder shuts himself out: he sets it row by row, two rows
    alone do not open yet, and the mod takes every gate for a way through (rule 12 in CLAUDE.md). A raised gate drops as soon as something
    next to it changes. Who faces north and who south does not show; this pattern leaves it shut at the end in nearly every rotation"""
    for y, row in enumerate(('nns', 'snn', 'sss', 'sss'), 1):
        for i, f in enumerate(row): b.put(x0+i, y, z, f'gate_iron[facing={"north" if f == "n" else "south"},hinge=left,open={"true" if y < 3 or (y, i) in ((3, 0), (3, 1)) else "false"}]')
@hut('military/gatehouse', 24, 16, 14, levels=3)
def gatehouse(b, l, _):
    """eight-wide road through the middle, a guard room on each side and a walkway over the top"""
    m = mats(pick(l, 1, 2, 4)); wall = pick(l, 'spruce_planks', 'stone_bricks', GRAY)
    b.pad(1, 22, 1, 14, m.pad); b.pad(8, 15, 0, 15, pick(l, 'gravel', 'gray_concrete'))
    for x in (8, 15): b.pad(x, x, 0, 15, pick(l, 'coarse_dirt', GRAY))
    if l >= 2: b.pad(11, 12, 2, 4, 'yellow_concrete'); b.pad(11, 12, 11, 13, 'yellow_concrete')
    # ---- guard rooms: stores and hut on the left, bunks on the right, a winding stair to the roof in each
    for x0, x1, out, inn, f in ((1, 6, 1, 6, 'west'), (17, 22, 22, 17, 'east')):
        flat(b, x0, x1, 4, 11, m, 4, floor=m.floor, lights=False, win=False)
        for z in (4, 11): b.box(x0+2, x0+3, 2, 3, z, z, m.glass)
        b.box(out, out, 2, 3, 5, 6, m.glass); b.box(inn, inn, 2, 3, 5, 6, m.glass)
        door(b, inn, 9, f); hang(b, x0+2, 4, 7); i, o = (3, 2) if x0 == 1 else (20, 21); winding(b, ((i, 9), (o, 9), (o, 10), (i, 10)), 5, pick(l, 'spruce', 'dark_oak', 'polished_deepslate'))
        wing = 0 if x0 == 1 else 23; b.box(wing, wing, 0, 0, 7, 8, 'stone_bricks'); b.box(wing, wing, 1, 4, 7, 8, wall); b.box(wing, wing, 5, 5, 7, 8, m.edge)      # stub for the perimeter wall to meet
    b.hut(2, 5, 'gatehouse', 'east'); sign(b, 2, 2, 3); b.put(2, 1, 6, 'crafting_table'); rack(b, 2, 1, 7, 'east'); b.put(5, 1, 5, m.desk); chair(b, 5, 1, 6, m, 'south')
    bed(b, 21, 5, 'north'); bed(b, 19, 5, 'north'); b.put(20, 1, 5, 'barrel[facing=up]')
    if l >= 2: rack(b, 2, 1, 8, 'east'); b.put(21, 1, 8, 'barrel[facing=up]')
    if l >= 3: rack(b, 2, 2, 7, 'east'); rack(b, 2, 2, 8, 'east'); b.put(18, 1, 5, 'bookshelf')
    # ---- pillars, lane divider and walkway
    b.pad(11, 12, 5, 10, 'stone_bricks'); b.box(11, 12, 1, 1, 5, 10, pick(l, 'cobblestone', 'stone_bricks', GRAY))
    for x in (7, 11, 12, 16):
        for y in range(1, 5): b.box(x, x, y, y, 7, 8, m.rib if l < 3 or y > 2 else 'yellow_concrete' if y == 1 else 'black_concrete')
    b.box(7, 16, 5, 5, 5, 10, m.top); hang(b, 9, 4, 9); hang(b, 14, 4, 9)
    for x in (6, 17): b.box(x, x, 6, 6, 5, 10, AIR)
    for z in (5, 10): b.box(6, 17, 6, 6, z, z, pick(l, 'spruce_fence', wall))
    if l == 1:                                                           # raised barrier poles, no gates yet
        for x in (7, 16):
            b.put(x, 1, 3, 'cobblestone_wall'); [b.put(x, y, 3, 'red_wool' if y % 2 else 'white_wool') for y in range(2, 6)]
            for z in (5, 10): b.put(x, 7, z, 'lantern')
    if l >= 2:                                                           # sliding gates close both lanes; one kind for both levels, rows of two kinds stay shut while the builder swaps them
        for x in (8, 13): portcullis(b, x, 7)
        for x in (1, 3, 5, 18, 20, 22): b.put(x, 1, 1, 'stone_brick_wall')
    if l == 2:                                                           # pitched roof over the walkway
        posts(b, (6, 17), (5, 10), 6, 8, m.rib); lamp(b, 9, 9, 7); lamp(b, 14, 9, 7)
        for z in range(4, 12):
            y = 9+min(z-4, 11-z)//2; b.box(6, 17, y, y, z, z, m.roof)
            for x in (5, 18): b.box(x, x, 9, y, z, z, m.top)
    if l >= 3:                                                           # a glazed lookout on each roof, lights over the lanes
        for x0, x1, inn in ((1, 6, 6), (17, 22, 17)):
            b.shell(x0, x1, 6, 6, 4, 11, wall); b.shell(x0, x1, 7, 8, 4, 11, m.glass); posts(b, (x0, x1), (4, 11), 6, 8, m.rib); posts(b, (inn,), (6, 9), 6, 8, m.rib)
            b.box(inn, inn, 6, 7, 7, 8, AIR); flatroof(b, x0, x1, 4, 11, 9, m); lamp(b, x0+2, 8, 7); mast(b, x0+2 if x0 == 1 else x0+3, 9, 10, 2)
        for x in (7, 11, 12, 16): b.put(x, 7, 5, m.rib); b.put(x, 7, 10, m.rib)
        b.box(7, 16, 9, 9, 7, 8, m.top); [b.put(x, 9, z, 'glowstone') for x in (9, 14) for z in (7, 8)]
        for x in (7, 16): b.box(x, x, 1, 1, 2, 3, RED); b.box(x, x, 1, 1, 12, 13, RED)
        for z in (1, 14): hazard(b, 9, 10, z); hazard(b, 13, 14, z)
    # ---- guard spots: knights beside the lanes in front of the gates, archers on the walkway behind the parapet
    for x in (8, 15): b.tag(x, 0, 5, 'knight')
    for x in (9, 14): b.tag(x, 5, 6, 'archer'); b.tag(x, 0, 2, 'gate'); b.tag(x, 0, 13, 'patrol_point')
    if l >= 2: b.tag(11, 0, 2, 'gate')                                  # visitors and colony teleports: three spots from level 2
    for x, z in ((7, 1), (16, 1), (7, 14), (16, 14)): lamp_post(b, x, z)

@hut('military/archery', 24, 32, 12)
def archery(b, l, m):
    """rifle range: bunk house on the left, covered firing line on the right with one more lane every level.
    Shooters stand at z=10 and aim at z=26. An upright timber face right behind the targets counts near misses as hits for the trainees.
    No glowstone anywhere: the mod takes it for a firing spot."""
    X1 = 12+2*l; lanes = [12+2*i for i in range(l)]                      # right-hand end of the firing line
    b.pad(1, X1, 0, 11, m.pad)
    # ---- bunk house
    z1 = pick(l, 9, 10, 11, 12, 13); gable(b, 1, 9, 3, z1, m, 'z'); fdoor(b, 5, 3, m); sign(b, 6, 2, 2); door(b, 9, 7, 'west')
    b.hut(2, 5, 'archery', 'east'); b.put(2, 1, 4, 'crafting_table'); rack(b, 2, 1, 6, 'east'); b.put(8, 1, 4, 'barrel[facing=up]')
    for x, z, f in ((2, 7, 'west'), (8, 9, 'east'), (2, 9, 'west'), (8, 11, 'east'), (2, 11, 'west'))[:l]: bed(b, x, z, f)
    if l >= 2: b.put(7, 1, 4, 'fletching_table')
    for n, x, z, f in ((3, 2, 8, 'east'), (4, 8, 10, 'west'), (5, 2, 10, 'east')):
        if l >= n: rack(b, x, 1, z, f)
    # ---- firing line: every post stands clear of the lines between shooters and targets
    for z in range(3, 12):
        y = 4+min(z-3, 11-z)//2; b.box(10, X1, y, y, z, z, m.roof); b.put(X1, y, z, m.top)
    b.box(10, X1, 4, 4, 11, 11, m.top); b.box(10, X1, 4, 4, 3, 3, m.top); posts(b, (10, X1), (11,), 1, 3, m.post); posts(b, range(14, X1+1, 4), (3,), 1, 3, m.post); posts(b, (X1,), (3,), 1, 3, m.post)
    fence_line(b, [(X1, 4), (X1, 10)]); b.box(11, X1-1, 1, 1, 11, 11, m.desk)
    for x in range(12, X1, 4): lamp(b, x, 5, 7)
    # ---- range floor, targets and earth bank
    b.pad(11, X1-1, 12, 26, 'coarse_dirt' if l < 3 else 'grass_block'); fence_line(b, [(10, 12), (10, 26)]); fence_line(b, [(X1, 12), (X1, 26)]); gate(b, 10, 16, 'east')
    for x in lanes: b.put(x, 0, 10, 'yellow_concrete'); b.tag(x, 0, 10, 'work'); b.put(x, 1, 26, 'hay_block'); b.put(x, 2, 26, 'target')
    if l >= 3: b.pad(11, X1-1, 16, 16, WHITE); b.pad(11, X1-1, 21, 21, WHITE)
    b.box(10, X1, 1, 3, 27, 27, 'spruce_log[axis=x]')
    for x in range(9, X1+2):
        for z in (28, 29, 30):
            h = (5 if z < 30 else 3)-(2 if x in (9, X1+1) else 0); b.box(x, x, 1, h-1, z, z, 'dirt'); b.put(x, h, z, 'grass_block')
    # ---- field beside the range
    crates(b, 2, 16, pick(l, 3, 4, 5)); b.box(12, 12, 6, 8, 29, 29, 'spruce_fence'); b.box(13, 14, 8, 8, 29, 29, 'red_wool'); b.put(13, 7, 29, 'red_wool')         # red flag: range in use
    if l >= 2: b.box(5, 6, 1, 2, 17, 17, 'hay_block[axis=x]')
    lamp_post(b, 8, 18); lamp_post(b, 9, 1)
    for x, z in ((10, 14), (10, 22), (X1, 14), (X1, 22)): b.put(x, 2, z, 'lantern')      # on the range fence posts, clear of the lanes
    for x in (9, X1+1): b.put(x, 4, 29, 'lantern')                        # on the ends of the earth bank
    if l >= 4:                                                           # range officer's tower
        posts(b, (3, 7), (20, 24), 0, 3, m.rib); b.box(3, 7, 4, 4, 20, 24, m.top); b.shell(3, 7, 5, 5, 20, 24, m.wall); posts(b, (3, 7), (20, 24), 5, 7, m.rib); flatroof(b, 3, 7, 20, 24, 8, m)
        b.box(5, 5, 0, 3, 23, 23, m.rib); jumpladder(b, 5, 22, 4, 'north'); lamp(b, 4, 7, 21); lamp(b, 4, 3, 21); b.put(6, 5, 21, 'lectern[facing=west]')
    if l >= 5:                                                           # lights over the targets, made with lanterns
        for x, dx in ((9, 1), (23, -1)):
            b.put(x, 0, 24, 'stone_bricks'); b.put(x, 1, 24, 'polished_deepslate'); b.box(x, x, 2, 7, 24, 24, 'polished_deepslate_wall'); b.box(x, x, 8, 8, 23, 25, 'polished_deepslate')
            for z in (23, 24, 25): b.put(x+dx, 8, z, 'polished_deepslate'); lamp(b, x+dx, 7, z)

DUMMIES = [(13, 5), (19, 5), (16, 8), (13, 11), (19, 11)]                 # one more every level, each with a free ring to fight in
@hut('military/combatacademy', 24, 24, 11)
def combatacademy(b, l, m):
    z1 = pick(l, 12, 13, 15, 17, 19); quonset(b, 1, 9, 3, z1, m); fdoor(b, 5, 3, m); sign(b, 6, 2, 2); apron(b, l, m, 1, 9, 2, 4, 6); door(b, 9, 8, 'west')
    Row(b, 'W', 2, 8, 4, z1-1, m).add('H@combatacademy C r _ X _ X3 _ X5 _ RR4 _ S5', l); Row(b, 'E', 2, 8, 4, z1-1, m).add('b G3 _ _ _ _ X2 _ X4 _ R5 _ KK5', l)
    if l == 1: b.put(2, 1, 8, 'barrel[facing=up]'); bed(b, 3, 8, 'west')     # a locker at the wall: from a bed the builder tries to get up on the half-built wall (rule 14)
    if l >= 3:                                                           # mess table at the back
        for z in range(14, l+12): b.put(5, 1, z, m.desk); chair(b, 4, 1, z, m, 'west'); chair(b, 6, 1, z, m, 'east')
    # ---- training yard
    b.pad(10, 22, 2, 21, 'coarse_dirt' if l < 3 else 'sand'); b.pad(10, 11, 7, 9, m.pad); fence_line(b, [(10, 2), (22, 2), (22, 21), (10, 21), (10, 2)]); b.box(10, 10, 1, 1, 7, 9, AIR); gate(b, 16, 2)
    for i, (x, z) in enumerate(DUMMIES[:l]):
        b.pad(x-1, x+1, z-1, z+1, pick(l, 'spruce_planks', 'spruce_planks', 'green_concrete')); b.put(x, 1, z, 'hay_block[axis=y]'); b.put(x, 2, z, f'carved_pumpkin[facing={"north" if i % 2 else "south"}]')
    b.box(21, 21, 1, 1, 19, 20, 'hay_block[axis=y]'); b.put(21, 2, 20, 'hay_block[axis=x]')
    for x, z in ((10, 2), (22, 2), (22, 21), (10, 21), (10, 14), (22, 12), (16, 21)): b.put(x, 2, z, 'lantern')   # yard lamps on the fence posts
    if l >= 2: b.box(13, 19, 1, 1, 14, 14, 'spruce_log[axis=x]')         # balance beam
    if l >= 3:                                                           # climbing wall, ladders on both sides
        b.box(13, 19, 1, 3, 17, 17, 'spruce_planks'); [jumpladder(b, x, z, 3, f) for x in (15, 16, 17) for z, f in ((16, 'north'), (18, 'south'))]
    if l >= 4:                                                           # rope frame
        posts(b, (12, 20), (20,), 1, 4, m.post); b.box(12, 20, 4, 4, 20, 20, 'spruce_log[axis=x]'); [b.put(x, 3, 20, 'chain[axis=y]') for x in (14, 16, 18)]
        flood(b, 23, 12, 8, 'west')
    if l >= 5: flood(b, 23, 5, 8, 'west'); flagpole(b, 21, 1, 10); crates(b, 2, 21, 5); crates(b, 6, 21, 4, 1)
