"""Roads, bridges, fences, blast walls, airfield, base props, defences, fields, mine tunnels and starter supplies."""
import sys, io, contextlib
from shapes import *
REG = []
def deco(path, w, d, h, levels=None, f=0, keep=True):
    def wrap(fn):
        def go(b, *a): b.keep = keep; fn(b, *a)
        REG.append((path, w, d, h, levels, f, go)); return fn
    return wrap
m5 = M(5)
def plaque(b, x, z, q='smooth_stone'): b.put(x, 0, z, q); b.deco(x, 1, z, 'down')

# ================= ROADS: 8 wide on an 8 grid, two grades (1 gravel, 2 asphalt) =================
GRADE = {1: ('gravel', 'coarse_dirt'), 2: ('gray_concrete', 'light_gray_concrete')}
SIDES = lambda x, z: x in (0, 7)
DASH = [(x, z) for x in (3, 4) for z in (2, 3, 4, 5)]                    # four on, four off, so it carries on over the joins
def surface(b, l, w, d, edge, clear=4):
    road, curb = GRADE[l]
    for x in range(w):
        for z in range(d): b.put(x, 0, z, curb if edge(x, z) else road); b.box(x, x, 1, clear, z, z, AIR)
def paint(b, l, cells, col='yellow_concrete'):
    if l == 2:
        for x, z in cells: b.put(x, 0, z, col)
def street_lamp(b, x, z, l):
    b.box(x, x, 1, 3, z, z, 'spruce_fence' if l == 1 else 'polished_deepslate_wall'); b.put(x, 4, z, 'lantern')
R = 'infrastructure/roads/'
@deco(R+'straight', 8, 8, 5, 2, 1)
def road(b, l, m): surface(b, l, 8, 8, SIDES); paint(b, l, DASH); b.deco(0, 1, 0, 'down')
@deco(R+'straight_long', 8, 24, 6, 2, 1)
def road_long(b, l, m):
    surface(b, l, 8, 24, SIDES); paint(b, l, [(x, z+k) for k in (0, 8, 16) for x, z in DASH])
    for x, z in ((0, 3), (7, 9), (0, 15), (7, 21)): street_lamp(b, x, z, l)            # keeps alternating from tile to tile
    b.deco(0, 1, 0, 'down')
@deco(R+'corner', 8, 8, 5, 2, 1)
def road_corner(b, l, m):
    surface(b, l, 8, 8, lambda x, z: x == 0 or z == 0 or (x, z) == (7, 7)); paint(b, l, [(3, 5), (4, 5), (4, 4), (5, 4), (5, 3)]); b.deco(0, 1, 0, 'down')
@deco(R+'tjunction', 8, 8, 5, 2, 1)
def road_t(b, l, m):                                                     # stop line on the side road
    surface(b, l, 8, 8, lambda x, z: z == 0 or (x, z) in ((0, 7), (7, 7))); paint(b, l, [(x, 7) for x in (4, 5, 6)], 'white_concrete'); b.deco(0, 1, 0, 'down')
@deco(R+'intersection', 8, 8, 5, 2, 1)
def road_x(b, l, m):                                                     # stop lines for all four approaches, driving on the right
    surface(b, l, 8, 8, lambda x, z: x in (0, 7) and z in (0, 7))
    paint(b, l, [(x, 7) for x in (4, 5, 6)]+[(x, 0) for x in (1, 2, 3)]+[(0, z) for z in (4, 5, 6)]+[(7, z) for z in (1, 2, 3)], 'white_concrete'); b.deco(0, 1, 0, 'down')
@deco(R+'dead_end', 8, 8, 5, 2, 1)
def road_end(b, l, m):
    surface(b, l, 8, 8, lambda x, z: x in (0, 7) or z == 0); paint(b, l, DASH); b.deco(0, 1, 0, 'down')
    for x in range(1, 7): b.put(x, 1, 0, 'stone_brick_wall' if l == 1 else 'red_concrete' if x % 2 else 'white_concrete')
@deco(R+'crosswalk', 8, 8, 5, None, 1)
def road_cw(b): surface(b, 2, 8, 8, SIDES); paint(b, 2, [(x, z) for x in (1, 3, 4, 6) for z in (2, 3, 4, 5)], 'white_concrete'); b.deco(0, 1, 0, 'down')
@deco(R+'ramp', 8, 8, 9, None, 1)
def road_ramp(b):                                                        # climbs four blocks over one tile, half a step at a time
    for z in range(8):
        t = z//2
        for x in range(8):
            full, half = ('light_gray_concrete', 'smooth_stone_slab') if SIDES(x, z) else ('gray_concrete', 'polished_deepslate_slab')
            b.box(x, x, 0, t, z, z, 'stone_bricks'); b.put(x, t, z, full); b.put(x, t+1, z, full if z % 2 else half); b.box(x, x, t+2, 8, z, z, AIR)
    b.put(0, 1, 0, None); b.deco(0, 1, 0, 'down')
@deco(R+'parking_lot', 24, 16, 5, None, 1)
def parking(b):                                                          # north half is a piece of road, bays are three wide
    surface(b, 2, 24, 16, lambda x, z: z in (0, 15) or z == 7 and x in (0, 23)); paint(b, 2, [(z+k, x) for k in (0, 8, 16) for x, z in DASH])
    for x in range(0, 24, 4): b.box(x, x, 0, 0, 8, 14, 'white_concrete')
    jeep(b, 1, 9); truck(b, 17, 8); [street_lamp(b, x, z, 2) for x, z in ((12, 15), (4, 15), (20, 15), (4, 0), (20, 0))]; b.deco(0, 1, 15, 'down')
# ================= MAIN ROAD: 11 wide (9 of polished deepslate, smooth stone kerbs, yellow centre marks 3 on / 3 off) =================
DASH3 = lambda s: s % 6 in (1, 2, 3)                                      # s = distance along the road; six-long rhythm carries over the joins
def mainway(b, w, d, kerb, clear=4):
    for x in range(w):
        for z in range(d): b.put(x, 0, z, 'smooth_stone' if kerb(x, z) else 'polished_deepslate'); b.box(x, x, 1, clear, z, z, AIR)
MSIDES = lambda x, z: x in (0, 10)
@deco(R+'main_straight', 11, 12, 5, None, 1)
def main_straight(b):
    mainway(b, 11, 12, MSIDES); paint(b, 2, [(5, z) for z in range(12) if DASH3(z)]); street_lamp(b, 0, 3, 2); street_lamp(b, 10, 9, 2); b.deco(0, 1, 0, 'down')
@deco(R+'main_step', 11, 6, 6, None, 1)
def main_step(b):                                                         # one block up towards the back: flat with a whole mark, a row of half slabs, full
    mainway(b, 11, 6, MSIDES, 5)
    for x in range(11):
        full, half = ('smooth_stone', 'smooth_stone_slab') if MSIDES(x, 0) else ('polished_deepslate', 'polished_deepslate_slab')
        b.box(x, x, 0, 0, 4, 5, 'stone_bricks'); b.put(x, 1, 4, half); b.put(x, 1, 5, full)
    paint(b, 2, [(5, z) for z in range(6) if DASH3(z)]); b.deco(0, 1, 0, 'down')
@deco(R+'main_corner', 11, 11, 5, None, 1)
def main_corner(b):                                                       # joins the back and the high x side, like the small corner
    mainway(b, 11, 11, lambda x, z: x == 0 or z == 0 or (x, z) == (10, 10))
    line = [(5, z) for z in range(10, 4, -1)]+[(x, 5) for x in range(6, 11)]
    paint(b, 2, [c for s, c in enumerate(line) if DASH3(s)]); b.deco(0, 1, 0, 'down')
@deco(R+'main_junction', 11, 8, 5, None, 1)
def main_junction(b):                                                     # the 8-wide asphalt road runs through, the main road ends on it from the front
    surface(b, 2, 11, 8, lambda x, z: z == 7 or z == 0 and x in (0, 10)); paint(b, 2, [(x, 0) for x in (1, 2, 3, 4)], 'white_concrete'); b.deco(0, 1, 7, 'down')
R = 'infrastructure/bridge/'
def span(b, d, y=4):
    """deck level with the top of the ramp; panel sides with a post every four blocks, girders below"""
    b.box(1, 6, y, y, 0, d-1, 'spruce_planks')
    for x in (0, 7):
        b.box(x, x, y, y, 0, d-1, 'polished_deepslate')
        for z in range(d): b.put(x, y+1, z, 'iron_bars' if z % 4 else 'polished_deepslate'); b.put(x, y+2, z, 'polished_deepslate_slab' if z % 4 else 'polished_deepslate')
    for x in (1, 6): b.box(x, x, y-1, y-1, 0, d-1, 'polished_deepslate_slab[type=top]')
    b.deco(1, y+1, 0, 'down')
@deco(R+'bridge_span', 8, 16, 8)
def bspan(b): span(b, 16); [b.put(x, 7, z, 'lantern') for x, z in ((0, 4), (7, 12))]
@deco(R+'bridge_pier', 8, 8, 8, None, 4)
def bpier(b):                                                            # legs run four blocks below ground so the pier also stands in water
    span(b, 8); b.put(0, 7, 4, 'lantern'); b.box(1, 6, 3, 3, 3, 4, 'stone_bricks')
    for x in (1, 6): b.box(x, x, -4, 2, 3, 4, 'stone_bricks')

# ================= FENCES AND BLAST WALLS =================
# Every run starts with a post and ends with open wire, read clockwise around the base, so pieces chain without gaps or double posts.
def chain(b, cells, posts):
    for x, z in cells:
        p = (x, z) in posts; b.box(x, x, 0, 1, z, z, 'stone_bricks'); b.box(x, x, 2, 4, z, z, 'polished_deepslate' if p else 'iron_bars')
        if p: b.put(x, 5, z, 'polished_deepslate_slab')
row = lambda n, x0=0: [(x, 0) for x in range(x0, n)]
CORNER = row(8)+[(0, z) for z in range(1, 8)]
R = 'walls/chain_link/'
@deco(R+'fence_straight', 8, 2, 7)
def f1(b): chain(b, row(8), {(0, 0)}); b.deco(0, 1, 1, 'north')
@deco(R+'fence_long', 24, 2, 7)
def f2(b): chain(b, row(24), {(0, 0), (8, 0), (16, 0)}); b.deco(0, 1, 1, 'north')
@deco(R+'fence_corner', 8, 8, 7)
def f3(b): chain(b, CORNER, {(0, 0), (0, 7)}); b.deco(1, 1, 1, 'north')
@deco(R+'fence_tee', 8, 8, 7)
def f4(b): chain(b, row(8)+[(4, z) for z in range(1, 8)], {(0, 0), (4, 0)}); b.deco(5, 1, 1, 'north')
@deco(R+'fence_gate', 8, 2, 7)
def f5(b):
    chain(b, [(x, 0) for x in (0, 1, 2, 5, 6, 7)], {(0, 0), (2, 0), (5, 0)}); b.box(3, 4, 0, 0, 0, 0, 'smooth_stone'); b.box(3, 4, 2, 3, 0, 0, AIR); b.box(3, 4, 4, 4, 0, 0, 'polished_deepslate')
    for x in (3, 4): gate(b, x, 0)
    b.deco(2, 1, 1, 'north')
@deco(R+'fence_light', 8, 4, 12)
def f6(b): chain(b, row(8), {(0, 0)}); flood(b, 4, 2, 9, 'south'); b.deco(0, 1, 1, 'north')
@deco(R+'fence_post', 1, 2, 7)
def f7(b): chain(b, [(0, 0)], {(0, 0)}); b.deco(0, 1, 1, 'north')
def blast(b, cells, posts):
    for x, z in cells:
        p = (x, z) in posts; b.put(x, 0, z, 'stone_bricks'); b.box(x, x, 1, 4, z, z, 'polished_deepslate' if p else 'light_gray_concrete'); b.put(x, 5, z, 'polished_deepslate_slab' if p else 'iron_bars')
R = 'walls/blast_wall/'
@deco(R+'wall_straight', 8, 2, 7)
def w1(b): blast(b, row(8), {(0, 0), (4, 0)}); b.deco(0, 1, 1, 'north')
@deco(R+'wall_long', 24, 2, 7)
def w2(b): blast(b, row(24), {(x, 0) for x in range(0, 24, 4)}); b.deco(0, 1, 1, 'north')
@deco(R+'wall_corner', 8, 8, 7)
def w3(b): blast(b, CORNER, {(0, 0), (4, 0), (0, 3), (0, 7)}); b.deco(1, 1, 1, 'north')
@deco(R+'wall_doorway', 8, 2, 7)
def w4(b): blast(b, row(8), {(0, 0), (2, 0), (5, 0)}); b.box(3, 4, 0, 0, 0, 0, 'smooth_stone'); door2(b, 3, 0, 'south'); b.deco(0, 1, 1, 'north')
@deco(R+'wall_post', 1, 2, 7)
def w5(b): blast(b, [(0, 0)], {(0, 0)}); b.deco(0, 1, 1, 'north')

# ================= AIRFIELD: the big buildings are cut straight from the airbase =================
def airbase():
    if not hasattr(airbase, 'B'):
        with contextlib.redirect_stdout(io.StringIO()): import airport
        airbase.B = airport.B; airbase.o = (airport.BX, airport.BZ)
    return airbase.B, airbase.o
SWAP = {'ochre_froglight': 'glowstone', 'pearlescent_froglight': 'glowstone', 'verdant_froglight': 'glowstone', 'sea_lantern': 'glowstone', 'iron_block': 'light_gray_concrete', 'stone_button': None}
def lift(b, x0, x1, z0, z1, skip=lambda x, y, z: False):
    """copy a patch of the airbase; bits that do not reach the ground inside the patch belong to a neighbour and stay behind"""
    B, (bx, bz) = airbase(); P = {}
    for (x, y, z), q in B.items():
        x, z = x-bx-x0, z-bz-z0
        if 0 <= x <= x1-x0 and 0 <= z <= z1-z0 and not skip(x, y, z): P[(x, y, z)] = q
    seen = {c for c in P if c[1] == 0}; todo = list(seen)
    while todo:
        x, y, z = todo.pop()
        for c in ((x+1, y, z), (x-1, y, z), (x, y+1, z), (x, y-1, z), (x, y, z+1), (x, y, z-1)):
            if c in P and c not in seen: seen.add(c); todo.append(c)
    for x, y, z in seen:
        n, p = parse(P[(x, y, z)]); k = n.split(':')[1]; q = SWAP.get(k, P[(x, y, z)])
        if k == 'iron_door': q = mk('minecraft:spruce_door', p)
        if k == 'grass_block' and y == 0: q = SOLID
        if q: b.put(x, y, z, q)
def radar(b, x, y, z, r=4):
    """radar panel on a short mast, both ends bent forward; every block shares a face with the next one"""
    b.box(x, x, y, y+1, z, z, 'polished_deepslate')
    for k in range(-r, r+1):
        for q in range(3):
            if abs(k) == r and q != 1: continue
            for dz in (0,) if abs(k) < r-1 else (0, -1) if abs(k) == r-1 else (-1,): b.put(x+k, y+2+q, z+dz, 'red_concrete' if q == 1 and k % 2 == 0 and abs(k) < r else 'white_concrete')
A = 'decorations/airfield/'
@deco(A+'hangar', 40, 48, 18, None, 1, False)
def hangar(b):
    lift(b, 9, 48, 76, 123); plaque(b, 0, 0)
    for x in (7, 19, 31):                                                # flush floor lights: the roof lamps are too high to keep the floor lit
        for z in (5, 17, 29, 41): b.put(x, 0, z, 'glowstone')
@deco(A+'control_tower', 16, 16, 36, None, 1, False)
def ctower(b):
    lift(b, 91, 106, 76, 91, lambda x, y, z: y >= 28 and z in (6, 7)); b.put(8, 1, 9, AIR); b.box(8, 8, 1, 2, 4, 4, AIR)        # no rung at the foot (rule 11), no second door behind the first (rule 18)
    radar(b, 8, 28, 7, 4); plaque(b, 1, 0)
@deco(A+'fuel_depot', 24, 24, 11, None, 1, False)
def fuel(b):
    """four tanks inside a spill wall, joined by a pipe with red valves"""
    b.pad(0, 23, 0, 23, 'smooth_stone'); b.shell(0, 23, 1, 1, 0, 23, 'polished_deepslate'); b.box(10, 13, 1, 1, 0, 0, AIR); hazard(b, 10, 13, 0)
    b.box(11, 12, 1, 1, 5, 20, 'polished_andesite')
    for x in (6, 17):
        for z in (12, 17): b.put(x, 0, z, 'glowstone')                     # floor lights between the tanks
    for cz in (7, 17):
        b.box(9, 14, 1, 1, cz, cz, 'polished_andesite'); b.box(11, 12, 2, 2, cz, cz, 'red_wool')
        for cx in (6, 17):
            tank(b, cx, cz, 7, 3); s, f = (-4, 'west') if cx < 12 else (4, 'east')
            jumpladder(b, cx+s, cz, 7, f)
    for x, z in ((0, 0), (23, 0), (0, 23), (23, 23), (9, 0), (14, 0)): b.put(x, 2, z, 'lantern')
    b.deco(8, 1, 1, 'north')
@deco(A+'vehicle_garage', 24, 24, 12, None, 1, False)
def garage(b):
    """two bays open to the road, workshop along the back wall"""
    b.pad(0, 23, 0, 23, 'smooth_stone'); b.shell(1, 22, 1, 8, 6, 22, 'green_terracotta'); b.shell(1, 22, 1, 1, 6, 22, 'cyan_terracotta'); b.box(11, 12, 1, 8, 6, 21, 'green_terracotta')
    b.box(0, 23, 9, 9, 5, 23, 'polished_deepslate'); b.shell(0, 23, 10, 10, 5, 23, 'polished_deepslate_slab')
    for x in (1, 11, 12, 22): b.box(x, x, 1, 8, 6, 6, 'polished_deepslate')
    for x0 in (2, 13):
        b.box(x0, x0+8, 1, 7, 6, 6, AIR); b.box(x0, x0+8, 8, 8, 6, 6, 'light_gray_concrete'); hazard(b, x0, x0+8, 6)
        for z in (8, 14, 20): b.put(x0+4, 8, z, 'lantern[hanging=true]')
        for x in (x0+1, x0+6): b.box(x, x+1, 5, 6, 22, 22, 'gray_stained_glass')
        vent(b, x0+4, 10, 14)
        for k, t in enumerate(('barrel[facing=north]', 'crafting_table', 'smithing_table', 'barrel[facing=up]', 'grindstone[face=floor,facing=north]')): b.put(x0+2+k, 1, 21, t)
        for z in (10, 14, 18): b.box(1 if x0 == 2 else 22, 1 if x0 == 2 else 22, 5, 6, z, z+1, 'gray_stained_glass')
    truck(b, 5, 9); jeep(b, 16, 9); [lamp_post(b, x, z) for x, z in ((2, 0), (11, 0), (21, 0), (0, 14), (23, 14))]; b.deco(0, 1, 0, 'down')
def helipad(b, w, d, r):
    """yellow border with lights every eight blocks, H in a ring"""
    b.pad(0, w-1, 0, d-1, 'gray_concrete'); b.box(0, w-1, 1, 5, 0, d-1, AIR); cx, cz = (w-1)/2, (d-1)/2; X, Z = int(cx), int(cz); s, t = int(r/3), int(r/2)
    for x in range(w):
        for z in range(d):
            if x in (0, w-1) or z in (0, d-1): b.put(x, 0, z, 'glowstone' if (x % 8 == 0 or x == w-1) and (z % 8 == 0 or z == d-1) else 'yellow_concrete')
            elif r <= ((x-cx)**2+(z-cz)**2)**.5 < r+1.15: b.put(x, 0, z, 'white_concrete')
    for a, c in ((X-s-1, X-s), (X+1+s, X+2+s)): b.box(a, c, 0, 0, Z-t, Z+1+t, 'white_concrete')
    b.box(X-s, X+1+s, 0, 0, Z, Z+1, 'white_concrete'); b.deco(0, 1, 0, 'down')
    for x in range(w):                                                   # touchdown lights set into the ring, or the middle stays pitch dark
        for z in range(d):
            u, v = abs(x-cx), abs(z-cz)
            if r <= (u*u+v*v)**.5 < r+1.15 and (min(u, v) < 1 or abs(u-v) < 1): b.put(x, 0, z, 'glowstone')
@deco(A+'helipad', 24, 24, 6, None, 1)
def hp(b): helipad(b, 24, 24, 8.6)
@deco(A+'helipad_large', 56, 32, 6, None, 1)
def hpl(b): helipad(b, 56, 32, 11.6)
def strip(b):
    """runway tile, 24 long and 24 wide between the lights"""
    b.pad(0, 23, 0, 23, 'gray_concrete'); b.box(0, 23, 1, 5, 0, 23, AIR)
    for x in (1, 22): b.box(x, x, 0, 0, 0, 23, 'white_concrete')
    for x in (0, 23):
        for z in (4, 12, 20): b.put(x, 0, z, 'glowstone')
    b.deco(0, 1, 0, 'down')
@deco(A+'runway_middle', 24, 24, 6, None, 1)
def rw1(b): strip(b); b.box(11, 12, 0, 0, 3, 9, 'white_concrete'); b.box(11, 12, 0, 0, 15, 21, 'white_concrete'); b.box(11, 12, 0, 0, 0, 0, 'glowstone'); b.box(11, 12, 0, 0, 12, 12, 'glowstone')
@deco(A+'runway_end', 24, 24, 6, None, 1)
def rw2(b):
    strip(b); b.box(11, 12, 0, 0, 15, 21, 'white_concrete'); b.box(11, 12, 0, 0, 12, 12, 'glowstone')
    for x in (3, 6, 9, 13, 16, 19): b.box(x, x+1, 0, 0, 2, 10, 'white_concrete')
    for x in range(2, 22, 3): b.put(x, 0, 0, 'glowstone')
def taxi(b, cells):
    """taxiway tile, 16 wide, two-block centre line on 7 and 8"""
    b.pad(0, 15, 0, 15, 'light_gray_concrete'); b.box(0, 15, 1, 5, 0, 15, AIR); b.deco(0, 1, 0, 'down')
    for x, z in cells: b.put(x, 0, z, 'yellow_concrete')
MID = (7, 8)
@deco(A+'taxiway_straight', 16, 16, 6, None, 1)
def tx1(b): taxi(b, [(x, z) for x in MID for z in range(16)]); [b.put(x, 0, z, 'glowstone') for x in (0, 15) for z in (4, 12)]
@deco(A+'taxiway_corner', 16, 16, 6, None, 1)
def tx2(b): taxi(b, [(x, z) for x in MID for z in range(7, 16)]+[(x, z) for z in MID for x in range(7, 16)]); [b.put(x, 0, z, 'glowstone') for x, z in ((0, 4), (0, 12), (4, 0), (12, 0), (15, 15))]
@deco(A+'taxiway_tee', 16, 16, 6, None, 1)
def tx3(b): taxi(b, [(x, z) for z in MID for x in range(16)]+[(x, z) for x in MID for z in range(9, 16)]); [b.put(x, 0, z, 'glowstone') for x, z in ((4, 0), (12, 0), (0, 12), (15, 12))]
@deco(A+'windsock', 7, 3, 9)
def sock(b):
    b.put(1, 0, 1, 'stone_bricks'); b.box(1, 1, 1, 7, 1, 1, 'spruce_fence')
    for k, c in enumerate(('orange', 'white', 'orange', 'white')): b.put(2+k, 6, 1, c+'_wool')
    plaque(b, 1, 0, 'stone_bricks')

# ================= SMALL BASE PIECES =================
A = 'decorations/base/'
@deco(A+'flagpole', 13, 5, 16)
def d1(b): b.pad(8, 12, 0, 4, 'smooth_stone'); flagpole(b, 10, 2, 14); b.put(9, 0, 2, 'glowstone'); plaque(b, 8, 0)
@deco(A+'floodlight', 3, 4, 11)
def d2(b): flood(b, 1, 2, 9, 'north'); plaque(b, 1, 3)
@deco(A+'lamp_post', 1, 2, 6)
def d3(b): lamp_post(b, 0, 0); plaque(b, 0, 1)
@deco(A+'crate_stack', 6, 5, 5)
def d4(b):
    b.pad(0, 5, 0, 4, 'smooth_stone'); crates(b, 0, 1, 6); crates(b, 3, 2, 5, 1); b.put(3, 1, 1, 'barrel[facing=north]'); b.put(5, 1, 4, 'lantern'); plaque(b, 0, 4)
def bay(b, d):
    b.pad(0, 4, 0, d-1, 'gray_concrete'); [b.box(x, x, 0, 0, 0, d-1, 'white_concrete') for x in (0, 4)]; [b.put(2, 0, z, 'glowstone') for z in (0, d-1)]; b.deco(0, 1, d-1, 'down')
@deco(A+'parked_truck', 5, 9, 6)
def d5(b): bay(b, 9); truck(b, 1, 1)
@deco(A+'parked_jeep', 5, 7, 6)
def d6(b): bay(b, 7); jeep(b, 1, 1)
@deco(A+'radar_station', 16, 16, 16)
def d7(b):
    """fenced pad with an equipment hut and a radar tower"""
    b.pad(0, 15, 0, 15, 'smooth_stone'); ring = [(x, z) for x in range(16) for z in range(16) if x in (0, 15) or z in (0, 15)]
    chain(b, [c for c in ring if c not in ((7, 0), (8, 0))], {(x, z) for x, z in ring if x in (0, 5, 10, 15) and z in (0, 5, 10, 15)}-{(5, 0), (10, 0)} | {(6, 0), (9, 0)})
    for x in (7, 8): gate(b, x, 0)
    flat(b, 2, 7, 6, 12, m5, 3, win=False, lights=False); door(b, 4, 6, 'south'); b.put(7, 2, 9, m5.glass); b.put(2, 2, 9, m5.glass); b.put(4, 3, 9, 'lantern[hanging=true]'); vent(b, 5, 5, 10)
    b.put(3, 1, 11, 'barrel[facing=north]'); b.put(4, 1, 11, 'lectern[facing=north]'); b.box(5, 6, 1, 2, 11, 11, 'bookshelf'); b.put(6, 1, 7, 'cartography_table')
    b.box(9, 11, 1, 7, 9, 11, 'light_gray_concrete'); b.box(8, 12, 8, 8, 8, 12, 'polished_deepslate')
    for x, z in ((8, 8), (12, 8), (8, 12), (12, 12)): b.put(x, 9, z, 'lantern')
    jumpladder(b, 10, 8, 8, 'north')
    radar(b, 10, 9, 11, 4); b.put(8, 0, 2, 'glowstone'); b.deco(5, 1, 1, 'north')
@deco(A+'water_tower', 11, 11, 17)
def d8(b):
    """tank on four legs; the ladder climbs a leg to a railed walkway"""
    for x in (3, 7):
        for z in (3, 7): b.box(x, x, 0, 8, z, z, 'polished_deepslate')
    for y in (4, 7): b.shell(3, 7, y, y, 3, 7, 'iron_bars'); [b.put(x, y, z, 'polished_deepslate') for x in (3, 7) for z in (3, 7)]
    b.box(5, 5, 0, 8, 5, 5, 'light_gray_concrete'); b.oy = 9; tank(b, 5, 5, 5, 3, 'green_concrete'); b.oy = 0
    b.box(0, 10, 9, 9, 0, 10, 'polished_deepslate'); b.shell(0, 10, 10, 10, 0, 10, 'iron_bars'); [b.put(x, 10, z, 'polished_deepslate') for x in (0, 10) for z in (0, 10)]; [b.put(x, 11, z, 'lantern') for x in (0, 10) for z in (0, 10)]
    jumpladder(b, 3, 2, 9, 'north')
    for x, z in ((5, 1), (5, 9), (1, 5), (9, 5)): b.put(x, 8, z, 'lantern[hanging=true]')
    b.put(3, 0, 2, 'stone_bricks'); plaque(b, 5, 2, 'stone_bricks')
@deco(A+'comms_mast', 7, 7, 24)
def d9(b):
    """lattice mast with panel antennas and a lit ring"""
    b.pad(0, 6, 0, 6, 'smooth_stone'); b.box(2, 4, 1, 1, 2, 4, 'stone_bricks')
    for y in range(2, 17):
        [b.put(x, y, z, 'iron_bars') for x in (2, 4) for z in (2, 4)]
        if y % 5 == 1: b.box(2, 4, y, y, 2, 4, 'polished_deepslate')
        elif y % 5 in (0, 2): b.shell(2, 4, y, y, 2, 4, 'iron_bars')
    for x, y, z in ((3, 12, 1), (5, 13, 3), (1, 14, 3), (3, 13, 5)): b.box(x, x, y, y+1, z, z, 'white_concrete')
    for x, y, z in ((3, 12, 2), (4, 13, 3), (2, 14, 3), (3, 13, 4)): b.box(x, x, y, y+1, z, z, 'iron_bars')
    mast(b, 3, 3, 17, 5); [b.put(x, 17, z, 'lantern') for x, z in ((2, 2), (4, 4))]; b.box(0, 0, 1, 1, 5, 6, 'light_gray_concrete'); b.put(0, 2, 5, 'lantern'); plaque(b, 0, 0)
@deco(A+'parade_ground', 32, 24, 6, None, 1)
def d10(b):
    b.pad(0, 31, 0, 23, 'smooth_stone'); b.box(0, 31, 1, 5, 0, 23, AIR); [b.put(x, 0, z, 'yellow_concrete') for x in range(5, 27, 3) for z in range(3, 16, 3)]
    [b.put(x, 0, z, 'glowstone') for x in (11, 20) for z in (6, 12)]                    # four of the marks are lit: the corner posts cannot reach the middle
    b.box(11, 20, 1, 1, 20, 23, 'polished_andesite'); [b.put(x, 1, 19, 'polished_andesite_stairs[facing=south]') for x in range(11, 21)]; b.box(11, 20, 2, 2, 23, 23, 'polished_deepslate_wall'); b.put(15, 2, 21, 'lectern[facing=north]')
    [b.put(x, 3, 23, 'lantern') for x in (11, 20)]; [lamp_post(b, x, z) for x in (0, 31) for z in (0, 23)]; b.deco(1, 1, 0, 'down')
@deco(A+'break_area', 8, 8, 7, None, 1)
def d11(b):
    """open-sided shelter; tagged as a leisure spot, so colonists come here to sit"""
    b.pad(0, 7, 0, 7, 'gravel'); [b.box(x, x, 1, 3, z, z, m5.post) for x in (1, 6) for z in (1, 6)]
    for z in range(8):
        y = 4+min(z, 7-z)//2
        for x in range(8): b.put(x, y, z, m5.top if x in (0, 7) else m5.roof)
    for x in (1, 6): b.box(x, x, 4, 4, 1, 6, m5.top)
    for z0 in (1, 4):
        for x in (3, 4):
            b.put(x, 1, z0+1, 'dark_oak_slab[type=top]')
            for z, f in ((z0, 'north'), (z0+2, 'south')): b.put(x, 1, z, f'dark_oak_stairs[facing={f}]'); b.tag(x, 1, z, 'sit')
    [b.put(x, 4, 3, 'lantern[hanging=true]') for x in (3, 4)]; b.put(6, 1, 3, 'barrel[facing=up]'); b.put(6, 1, 4, 'smoker[facing=west]'); b.deco(0, 1, 7, 'down'); b.tag(0, 1, 7, 'leisure')

# ================= DEFENCES =================
A = 'decorations/defences/'
@deco(A+'ammo_bunker', 16, 16, 9, None, 1)
def e1(b):
    """cut from the airbase and turned so the door faces the road"""
    b.frame(1, 0, 2, 13, 16); b.box(4, 8, 1, 3, 4, 12, AIR); b.box(5, 7, 1, 3, 14, 15, AIR); lift(b, 142, 154, 108, 123); b.box(5, 7, 0, 0, 13, 15, 'smooth_stone'); b.pop(); b.deco(9, 1, 1, 'south')
@deco(A+'barriers', 8, 2, 3)
def e2(b): b.box(0, 7, 0, 0, 0, 0, 'smooth_stone'); [b.put(x, 1, 0, 'light_gray_concrete' if x % 4 else 'red_concrete') for x in range(8)]; b.deco(0, 1, 1, 'north')
@deco(A+'sandbag_post', 8, 8, 6)
def e3(b):
    """sandbags on three sides under a camouflage net, open at the back"""
    b.pad(0, 7, 0, 7, 'coarse_dirt')
    for x, z in [(x, 1) for x in range(1, 7)]+[(x, z) for x in (1, 6) for z in range(2, 6)]: b.put(x, 1, z, 'mud_bricks'); b.put(x, 2, z, 'mud_bricks' if x in (1, 6) and z in (1, 5) else 'mud_brick_slab')
    for x in (1, 6):
        for z in (1, 5): b.put(x, 3, z, 'spruce_fence')
    for x in range(8):
        for z in range(7): b.put(x, 4, z, 'green_wool' if (x*3+z*5) % 7 < 3 or (x, z) == (4, 4) else 'spruce_leaves[persistent=true]')
    b.put(3, 1, 2, 'mud_bricks'); b.put(3, 2, 2, 'grindstone[face=floor,facing=north]'); b.put(3, 1, 1, 'mud_brick_wall'); b.put(3, 2, 1, 'chain[axis=z]')          # gun on a rest, barrel through the gap, on a wall nobody stands on
    b.put(5, 1, 2, 'barrel[facing=up]'); b.put(5, 1, 3, 'spruce_planks'); b.put(2, 1, 4, 'barrel[facing=up]'); b.put(4, 3, 4, 'lantern[hanging=true]'); b.deco(0, 1, 7, 'down')
@deco(A+'vehicle_checkpoint', 16, 8, 8, None, 1)
def e4(b):
    """one road tile through the fence line, raised barrier arms and a guard booth"""
    surface(b, 2, 8, 8, SIDES, 5); hazard(b, 1, 6, 2); hazard(b, 1, 6, 5); chain(b, row(16, 8), set())
    for x in (0, 7):
        b.box(x, x, 1, 4, 0, 0, 'polished_deepslate'); b.put(x, 5, 0, 'polished_deepslate_slab'); b.put(x, 1, 3, 'polished_deepslate')
        for y in range(2, 7): b.put(x, y, 3, 'red_concrete' if y % 2 else 'white_concrete')
    b.pad(8, 15, 1, 7, 'smooth_stone'); flat(b, 9, 13, 2, 6, m5, 3, win=False, lights=False); b.box(9, 9, 2, 2, 3, 5, m5.glass); b.box(10, 12, 2, 2, 2, 2, m5.glass); door(b, 13, 4, 'west')
    b.put(11, 3, 4, 'lantern[hanging=true]'); b.put(10, 1, 3, 'dark_oak_slab[type=top]'); b.put(10, 1, 4, 'dark_oak_slab[type=top]'); b.put(11, 1, 3, 'dark_oak_stairs[facing=east]'); b.put(10, 1, 5, 'barrel[facing=up]'); [b.put(0, 0, z, 'glowstone') for z in (2, 6)]; b.deco(15, 1, 1, 'north')

# ================= FARM FIELDS =================
# One scarecrow works five blocks each way (the mod caps the four sides at 20 together), so soil comes in plots of 11 x 11.
A = 'infrastructure/fields/'
def field(b, x0, z0, n, gates):
    """fenced field of n x n plots"""
    s = 11*n+1; x1, z1 = x0+s, z0+s; b.box(x0, x1, 0, 0, z0, z1, 'dirt'); b.box(x0, x1, 1, 4, z0, z1, AIR); fence_line(b, [(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)])
    for x in (x0, x1):
        for z in (z0, z1): b.put(x, 2, z, 'lantern')
    for x in gates: gate(b, x, z0)
    for x in (gates[0]-1, gates[-1]+1): b.box(x, x, 1, 2, z0, z0, 'spruce_log[axis=y]'); b.put(x, 3, z0, 'lantern')
    wet = {1: (3, 9), 2: (5, 12, 18)}[n]
    for x in wet:
        for z in wet: b.put(x0+x, 0, z0+z, 'spruce_slab[type=top,waterlogged=true]')      # covered water, every soil block lies within four of one
    for i in range(n):
        for k in range(n):
            for y, half in ((1, 'lower'), (2, 'upper')): b.b[b.g(x0+6+11*i, y, z0+6+11*k)] = f'minecolonies:blockhutfield[facing=north,half={half},lantern=true]'
    b.deco(gates[0], 2, z0, 'west')
@deco(A+'field_small', 16, 16, 5, None, 1)
def g1(b):
    """one plot, with a farm track along two sides"""
    for x in range(16):
        for z in range(16):
            if x > 12 or z < 3: b.put(x, 0, z, 'gravel'); b.box(x, x, 1, 4, z, z, AIR)
    field(b, 0, 3, 1, (6,)); b.put(1, 1, 1, 'hay_block'); b.put(2, 1, 1, 'hay_block[axis=x]'); b.put(1, 2, 1, 'hay_block[axis=x]'); b.put(3, 1, 1, 'composter'); crates(b, 13, 13, 3); street_lamp(b, 15, 0, 1)
@deco(A+'field_large', 24, 24, 5, None, 1)
def g2(b): field(b, 0, 0, 2, (11, 12))

# ================= PLANTATION FIELDS =================
# The planter works at most 20 tagged spots (10 sea pickles, 121 on bone-mealed ground), so no field has more than that.
A = 'agriculture/fields/'
def plot(kind, h=5, f=1):
    def wrap(fn):
        def go(b):
            b.keep = False; b.pad(0, 15, 0, 7, 'gravel'); b.shell(0, 15, 0, 0, 0, 7, 'stone_bricks'); lamp_post(b, 15, 0); lamp_post(b, 0, 7); fn(b)
            b.anchor = (0, 1, 0); b.put(0, 1, 0, 'blockhutplantationfield[facing=north]'); b.tag(0, 0, 0, 'groundlevel'); b.tag(0, 1, 0, kind)
        REG.append((A+fn.__name__, 16, 8, h, None, f, go)); return fn
    return wrap
def bed(b, cells, soil, tag, y=0):
    for x, z in cells: b.put(x, y, z, soil); b.tag(x, y, z, tag)
TWENTY = [(x, z) for z in (2, 6) for x in range(2, 15, 2)]+[(x, 4) for x in range(3, 14, 2)]              # staggered, no two side by side
@plot('sugar_field')
def sugar_cane(b):                                                       # shallow stone channel: always wet, never freezes, safe to step in
    b.box(2, 13, 0, 0, 4, 4, 'stone_bricks'); b.box(3, 12, 0, 0, 4, 4, 'smooth_stone_slab[type=bottom,waterlogged=true]'); bed(b, [(x, z) for x in range(3, 13) for z in (3, 5)], 'sand', 'sugar')
@plot('cactus_field')
def cactus(b): bed(b, TWENTY, 'sand', 'cactus')
@plot('bamboo_field', 17)
def bamboo(b): bed(b, TWENTY, 'dirt', 'bamboo')
@plot('cocoa_field', 7)
def cocoa(b):                                                            # five trunks, one ring of pods each
    for x in range(2, 15, 3): b.box(x, x, 1, 3, 4, 4, 'jungle_log[axis=y]'); b.tag(x, 2, 4, 'cocoa'); b.box(x, x, 4, 4, 2, 6, m5.edge)
    b.box(1, 15, 4, 4, 4, 4, m5.top)
@plot('vine_field', 6)
def vines(b):
    """two trellises; caps, ledges and thin posts keep the vines on the tagged spots"""
    for x0 in (2, 9):
        b.box(x0, x0+4, 1, 1, 3, 4, 'stone_bricks'); b.box(x0, x0+4, 2, 3, 4, 4, 'stone_bricks')
        for x in (x0-1, x0+5): b.box(x, x, 1, 3, 3, 4, 'polished_deepslate_wall')
        b.box(x0-1, x0+5, 4, 4, 3, 4, m5.edge)
        for x in range(x0, x0+5):
            for y in (2, 3): b.tag(x, y, 3, 'vine')
def rack(b, beam, tag):
    """two long beams five up, four free blocks under each spot"""
    for x in (1, 14): [b.box(x, x, 1, 4, z, z, m5.post) for z in (1, 6)]; b.box(x, x, 5, 5, 1, 6, m5.top)
    for z in (2, 5): b.box(2, 13, 5, 5, z, z, beam); [b.tag(x, 5, z, tag) for x in range(3, 13)]
@plot('glowb_field', 7)
def glow_berries(b): rack(b, 'stone_bricks', 'glowb_vine')
@plot('weepv_field', 7)
def weeping_vines(b): rack(b, 'nether_bricks', 'weepv_vine')
@plot('twistv_field', 16)
def twisting_vines(b): bed(b, TWENTY, 'warped_nylium', 'twistv_vine')
GROUND = [(x, z) for x in range(2, 14) for z in range(2, 6)]
@plot('crimsonp_field', 6)
def crimson_fungus(b): bed(b, GROUND, 'crimson_nylium', 'crimsonp_ground')
@plot('warpedp_field', 6)
def warped_fungus(b): bed(b, GROUND, 'warped_nylium', 'warpedp_ground')
def pool(b, depth, floor):
    """water between the stone rim; sides are whatever solid ground is there"""
    b.box(1, 14, 0, 0, 1, 6, 'smooth_stone'); b.box(2, 13, 1-depth, 0, 2, 5, 'water'); b.box(2, 13, -depth, -depth, 2, 5, floor)
@plot('kelp_field', 5, 7)
def kelp(b): pool(b, 6, 'dirt'); bed(b, [(x, z) for x in range(3, 13) for z in (2, 5)], 'dirt', 'kelp', -6)
@plot('seagrass_field', 5, 3)
def seagrass(b): pool(b, 2, 'dirt'); bed(b, GROUND, 'dirt', 'seagrass', -2); lamp_post(b, 8, 0); lamp_post(b, 7, 7)
@plot('seapickle_field', 5, 3)
def sea_pickles(b):                                                      # live coral under two blocks of water, no two side by side
    pool(b, 2, 'sand'); bed(b, [(x, z) for i, x in enumerate(range(3, 13)) for z in ((2, 4)[i % 2],)], 'brain_coral_block', 'seapickle', -2); lamp_post(b, 8, 0); lamp_post(b, 7, 7)

# ================= MINE TUNNELS =================
# 7 x 7 x 5 with a 3 x 3 bore, floor on the anchor layer; the miner turns each piece so its west side meets the piece before it.
# Levels are 4 apart, so a tunnel's ceiling is the floor of the level above it: the path must not fall (loose gravel gets a stone put under
# it, right in the lower tunnel), and the block the lantern hangs on is the path block, so digging the level above never takes the lantern down.
A = 'infrastructure/mineshafts/'
BORE = {'W': (0, 4, 2, 4), 'E': (2, 6, 2, 4), 'N': (2, 4, 0, 4), 'S': (2, 4, 2, 6)}; LINE = {'W': (0, 3, 3, 3), 'E': (3, 6, 3, 3), 'N': (3, 3, 0, 3), 'S': (3, 3, 3, 6)}
def tunnel(name, sides):
    def go(b):
        b.keep = False; b.box(0, 6, 0, 4, 0, 6, SOLID)
        for s in sides: x0, x1, z0, z1 = BORE[s]; b.box(x0, x1, 1, 3, z0, z1, AIR)
        for s in sides: x0, x1, z0, z1 = LINE[s]; b.box(x0, x1, 0, 0, z0, z1, 'cobblestone')
        if sides == 'WE': b.box(3, 3, 1, 3, 1, 1, 'spruce_log[axis=y]'); b.box(3, 3, 1, 3, 5, 5, 'spruce_log[axis=y]'); b.box(3, 3, 4, 4, 1, 5, 'spruce_log[axis=z]')
        else:
            for x in (1, 5): [b.box(x, x, 1, 3, z, z, 'spruce_log[axis=y]') for z in (1, 5)]
            for z in (1, 5): b.box(1, 5, 4, 4, z, z, 'spruce_log[axis=x]')
            b.box(3, 3, 4, 4, 2, 4, 'spruce_log[axis=z]')
        b.put(3, 4, 3, 'cobblestone'); b.put(3, 3, 3, 'lantern[hanging=true]'); b.anchor = (3, 0, 3)
    REG.append((A+name, 7, 7, 5, None, 0, go))
for n, s in (('minerx2top', 'WE'), ('minerx2right', 'WN'), ('minerx2left', 'WS'), ('minerx3leftright', 'WNS'), ('minerx3topleft', 'WEN'), ('minerx3topright', 'WES'), ('minerx4', 'WENS')): tunnel(n, s)
def mainshaft(b):
    """platform around the ladder; the outer ring is shared with the first tunnel on each side"""
    b.keep = False; b.box(0, 8, 0, 3, 0, 8, SOLID); b.box(1, 7, 1, 3, 1, 7, AIR); b.box(1, 7, 0, 0, 1, 7, 'spruce_planks')
    for a in (0, 8): b.box(a, a, 0, 0, 3, 5, 'spruce_planks'); b.box(a, a, 1, 3, 3, 5, AIR); [b.box(a, a, 1, 3, z, z, 'spruce_log[axis=y]') for z in (2, 6)]
    b.box(3, 5, 0, 0, 0, 0, 'spruce_planks'); b.box(3, 5, 1, 3, 0, 0, AIR); [b.box(x, x, 1, 3, 0, 0, 'spruce_log[axis=y]') for x in (2, 6)]
    for x, f in ((1, 'east'), (7, 'west')): [b.put(x, 2, z, f'wall_torch[facing={f}]') for z in (2, 6)]
    b.box(4, 4, 0, 3, 8, 8, 'cobblestone'); b.box(4, 4, 0, 3, 7, 7, 'ladder[facing=north]')
    b.put(3, 2, 7, 'spruce_wall_sign[facing=north]'); b.txt[(3, 2, 7)] = ['level_placeholder']                    # the mod writes level, depth and tunnel count here
    b.anchor = (4, 0, 4)
REG.append((A+'minermainshaft', 9, 9, 4, None, 0, mainshaft))

# ================= STARTER SUPPLIES =================
A = 'decorations/supplies/'
def items(*its): return List[Compound]([Compound({'Slot': Byte(i), 'id': String(n if ':' in n else 'minecraft:'+n), 'count': Int(c)}) for i, (n, c) in enumerate(its)])
START = (('minecolonies:blockhuttownhall', 1), ('structurize:sceptergold', 1), ('structurize:caliper', 1))
RATION = (('bread', 32), ('carrot', 16), ('potato', 16), ('spruce_sapling', 4), ('wheat_seeds', 16), ('torch', 32))
STOCK = (('spruce_log', 64), ('cobblestone', 64), ('sand', 32), ('gravel', 32), ('green_dye', 8), ('stone_axe', 1), ('stone_pickaxe', 1), ('stone_shovel', 1), ('stone_hoe', 1))
def stuff(b, x, y, z, its, facing='north'): b.put(x, y, z, f'barrel[facing={facing}]'); b.txt[b.g(x, y, z)] = items(*its)
def tent(b, d):
    """wall tent, 7 wide, door flaps to the front: log frame and ridge beam, canvas in between"""
    b.pad(0, 6, 0, d-1, 'spruce_planks'); C = 'green_wool'
    for z in range(d):
        for x in (0, 6): b.box(x, x, 1, 2, z, z, 'spruce_log[axis=y]' if z in (0, d-1) else C)
        for y, xs in ((3, (0, 1, 5, 6)), (4, (1, 2, 4, 5)), (5, (2, 3, 4))): [b.put(x, y, z, C) for x in xs]
        b.put(3, 4, z, 'spruce_log[axis=z]')
    for z in (0, d-1): [b.put(x, 3, z, C) for x in (2, 4)]; [b.box(x, x, 1, 2, z, z, C) for x in (1, 5)]; b.put(3, 3, z, C)
    b.box(2, 4, 1, 2, d-1, d-1, C); b.put(3, 3, d//2, 'lantern[hanging=true]')
@deco(A+'supplycamp', 16, 16, 9, None, 1, False)
def camp(b):
    """sleeping tent and stores tent behind a yard with a truck, a fire and the flag"""
    b.pad(0, 15, 0, 15, 'gravel'); b.frame(0, 9, 0, 7, 7); tent(b, 7)
    for x in (1, 5):
        for z in (1, 4): b.put(x, 1, z, 'green_bed[facing=north,part=head]'); b.put(x, 1, z+1, 'green_bed[facing=north,part=foot]')
        b.put(x, 1, 3, 'barrel[facing=up]')
    b.pop(); b.frame(9, 9, 0, 7, 7); tent(b, 7); stuff(b, 2, 1, 5, START); stuff(b, 3, 1, 5, RATION); stuff(b, 4, 1, 5, STOCK); b.put(1, 1, 5, 'crafting_table'); b.put(5, 1, 5, 'furnace[facing=north]')
    b.put(1, 1, 2, 'blockminecoloniesrack[facing=south,variant=blockrackempty]'); b.put(1, 1, 3, 'blockminecoloniesrack[facing=north,variant=blockrackair]'); b.put(5, 1, 2, 'cartography_table'); b.pop()
    truck(b, 7, 0); b.put(3, 0, 4, 'cobblestone'); b.put(3, 1, 4, 'campfire')
    for x, z, f in ((1, 4, 'west'), (5, 4, 'east'), (3, 2, 'north')): b.put(x, 1, z, f'spruce_stairs[facing={f}]')
    flagpole(b, 14, 1, 7, False); crates(b, 13, 4, 6); crates(b, 11, 5, 2, 1); [lamp_post(b, x, z, 3) for x, z in ((0, 0), (15, 0), (0, 8), (15, 8))]; b.camp(8, 1, 8)
@deco(A+'supplyship', 15, 32, 14, None, 2, False)
def landing_craft(b):
    """landing craft with a shallow hull: the deck is level with the water, so nothing below it has to be pumped dry"""
    HULL, TRIM, DECK, RIB = 'gray_concrete', 'light_gray_concrete', 'spruce_planks', 'polished_deepslate'; b.box(0, 14, -2, 0, 0, 31, WATERSUB)
    foot = {(x, z) for z in range(3, 31) for x in range(15) if abs(x-7) <= {3: 4, 4: 5, 30: 5}.get(z, 6)}
    for x, z in foot:
        side = any((x+i, z+k) not in foot for i in (-1, 0, 1) for k in (-1, 0, 1)); b.put(x, -1, z, HULL); b.put(x, 0, z, HULL if side else DECK)
        if side and not (z == 3 and 4 <= x <= 10):
            b.box(x, x, 1, 2, z, z, RIB if z % 6 == 0 else HULL); b.put(x, 3, z, 'lantern' if z % 6 == 0 and x in (1, 13) else 'polished_deepslate_slab')
    b.box(4, 10, -2, -2, 8, 27, HULL)
    b.box(4, 10, 0, 0, 0, 2, 'polished_deepslate_slab[type=bottom,waterlogged=true]'); b.box(4, 10, 0, 0, 3, 3, RIB); hazard(b, 4, 10, 4)            # lowered bow ramp, half a block under water so swimmers can step onto it
    for x in (3, 11): b.box(x, x, 0, 4, 3, 3, RIB); b.put(x, 5, 3, 'lantern')
    # deckhouse, bridge on its roof
    b.shell(3, 11, 1, 4, 19, 27, TRIM); b.shell(3, 11, 1, 1, 19, 27, HULL); b.box(3, 11, 5, 5, 18, 28, RIB); door(b, 7, 19); [b.put(x, 2, 19, m5.glass) for x in (5, 9)]; [b.put(x, 2, z, m5.glass) for x in (3, 11) for z in (21, 24)]
    b.shell(4, 10, 6, 8, 20, 26, TRIM); b.shell(4, 10, 7, 7, 20, 26, m5.glass); [b.put(x, 7, z, TRIM) for x in (4, 10) for z in (20, 26)]; b.box(3, 11, 9, 9, 19, 27, RIB)
    b.box(9, 9, 1, 4, 26, 26, TRIM); jumpladder(b, 9, 25, 5, 'north')                                                                                # inside ladder up to the bridge
    for x in (4, 6): b.put(x, 1, 26, 'green_bed[facing=south,part=head]'); b.put(x, 1, 25, 'green_bed[facing=south,part=foot]')
    b.put(5, 1, 26, 'barrel[facing=up]'); b.put(4, 1, 20, 'crafting_table'); b.put(10, 1, 20, 'furnace[facing=west]'); b.put(10, 1, 22, 'blockminecoloniesrack[facing=south,variant=blockrackempty]'); b.put(10, 1, 23, 'blockminecoloniesrack[facing=north,variant=blockrackair]')
    b.put(7, 4, 23, 'lantern[hanging=true]'); b.put(7, 8, 23, 'lantern[hanging=true]'); b.box(5, 9, 6, 6, 21, 21, 'polished_deepslate_stairs[facing=north,half=top]'); b.put(7, 6, 21, 'lectern[facing=south]'); b.put(7, 6, 23, 'dark_oak_stairs[facing=south]')
    b.box(7, 7, 10, 11, 22, 22, RIB); b.box(5, 9, 12, 12, 22, 22, 'white_concrete'); mast(b, 5, 26, 10, 2); vent(b, 9, 10, 25)
    # deck cargo, starter barrels under the overhang by the door
    jeep(b, 6, 7); crates(b, 2, 9, 6); crates(b, 11, 8, 5, 1); crates(b, 11, 12, 3); b.put(2, 1, 14, 'hay_block'); b.put(2, 1, 15, 'barrel[facing=up]')
    stuff(b, 4, 1, 18, START); stuff(b, 5, 1, 18, RATION); stuff(b, 9, 1, 18, STOCK); flagpole(b, 10, 29, 8, False); b.camp(7, 1, 17)
