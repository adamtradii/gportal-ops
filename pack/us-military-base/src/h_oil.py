"""Oil field: stations that pump crude oil, make diesel and gasoline and run on their own diesel. Every machine really works; the parts and the reasons are in machines.py.
After a paste somebody has to right-click the big bearing of the pumpjack once with an empty hand (nothing else starts it), the rest runs from the first second."""
from h_deco import *
from machines import *
REG = []
def deco(path, w, d, h, f=0):
    def wrap(fn): REG.append((path, w, d, h, None, f, lambda b: (setattr(b, 'keep', True), fn(b)))); return fn
    return wrap
O = 'decorations/oil/'
DARK, STEEL, LIGHT, WALL = 'polished_deepslate', C+'industrial_iron_block', 'light_gray_concrete', 'polished_deepslate_wall'
BURN, STOP, REST = .95, .90, .85                                             # a flare starts when its tank is 95 % full and ends at 90 %; the diesel flare rests while gasoline is over 85 %
KEEP = (60000, 30000)                                                        # the diesel outlet opens at 60 buckets and shuts at 30: that much always stays for the plant's own engine

def note(b, x, y, z, facing, *lines, wood='spruce'):
    """wall sign with up to four short lines (15 letters each)"""
    assert all(len(i) <= 17 for i in lines), lines
    b.put(x, y, z, f'{wood}_wall_sign[facing={facing}]'); b.txt[b.g(x, y, z)] = list(lines)
def stripes(b, x0, x1, y, z0, z1, first=0):
    """black and yellow, one block each"""
    for x in range(x0, x1+1):
        for z in range(z0, z1+1): b.put(x, y, z, 'yellow_concrete' if (x+z+first) % 2 else 'black_concrete')
def round_tank(b, cx, cz, h, band, letter=None):
    """product tank: the real 3 x 3 tank (cx, cz +-1, from the floor, h high) in a round white shell"""
    core(b, cx-1, 1, cz-1, 3, h)
    for x in range(cx-2, cx+3):
        for z in range(cz-2, cz+3):
            ax, az = abs(x-cx), abs(z-cz)
            if ax == az == 2: continue
            b.put(x, 0, z, 'smooth_stone')
            if max(ax, az) == 2:
                for y in range(1, h+1): b.put(x, y, z, band if y == h else DARK if y == 1 else 'white_concrete')
            b.put(x, h+1, z, 'white_concrete')
def glazing(b, x, z, y0, y1): b.box(x, x, y0, y1, z, z, 'light_gray_stained_glass')         # shows the level in the tank behind it

def head(b, x, y, z, out):
    """horse head round the pumpjack_head at x, y: five high, rounded towards the well. out = +1 when the well lies at higher x"""
    for k, q in ((1, 'yellow_concrete'), (-1, 'yellow_concrete')): b.put(x, y+k, z, q)
    for k, q in ((2, 'black_concrete'), (1, 'yellow_concrete'), (-1, 'yellow_concrete'), (-2, 'black_concrete')): b.put(x-out, y+k, z, q)
def low_fence(b, cells, posts):
    """two high, so that the machines behind it are seen from the road"""
    for x, z in cells:
        p = (x, z) in posts; b.put(x, 0, z, 'stone_bricks'); b.put(x, 1, z, DARK if p else 'stone_bricks'); b.put(x, 2, z, DARK if p else 'iron_bars')
        if p: b.put(x, 3, z, DARK+'_slab')

@deco(O+'oil_station', 24, 24, 18)
def station(b):
    """24 x 24, front to the road. Lane z 0..6, filling stands z 7..8, pumpjack x 1..11, tower x 13..15, diesel tank x 18..22 z 9..13, gasoline tank z 15..19, engine x 9 z 14..16, control room x 1..7 z 17..22"""
    b.box(0, 23, 1, 17, 0, 23, AIR)
    # ================= ground
    b.pad(0, 23, 0, 7, 'gray_concrete'); b.pad(0, 23, 8, 23, 'smooth_stone'); b.pad(0, 23, 7, 7, LIGHT)
    text(b, 'FUEL', 4, 1, 'white_concrete'); stripes(b, 14, 20, 0, 7, 7)
    for x, z in ((2, 7), (10, 7), (23, 7), (8, 9), (16, 10), (13, 15), (5, 15), (12, 19), (16, 21), (21, 21), (9, 21)): b.put(x, 0, z, 'glowstone')
    # ================= pumpjack: beam along x at y 6 in the plane z 12, tail x 1, pivot x 5, head and well x 11
    b.pad(1, 11, 10, 14, LIGHT); b.pad(3, 7, 11, 13, 'stone_bricks')
    pumpjack(b, 1, 5, 11, 12, 3, 'yellow_concrete'); head(b, 11, 6, 12, 1)
    for x in (2, 8): b.put(x, 6, 12, 'black_concrete')
    for x in (4, 5, 6): b.put(x, 7, 12, STEEL)                                                                    # stiffener over the pivot
    well(b, 11, 2, 12)
    b.box(1, 2, 1, 2, 11, 13, 'stone_bricks'); b.put(1, 3, 12, STEEL)                                             # gear case between the two cranks
    for z in (10, 14):                                                                                            # samson post: two legs on each side, leaning to the pivot
        for x, dx in ((3, 1), (7, -1)):
            b.box(x, x, 1, 2, z, z, DARK); b.box(x+dx, x+dx, 3, 4, z, z, DARK); b.put(x, 3, z, DARK+'_stairs[facing=%s]' % ('east' if dx > 0 else 'west'))
        b.put(4, 5, z, DARK+'_slab'); b.put(6, 5, z, DARK+'_slab'); b.put(5, 5, z, DARK); b.put(5, 3, z, 'iron_bars'); b.put(5, 4, z, 'iron_bars')
    b.put(5, 5, 13, DARK); b.put(5, 5, 11, DARK); b.put(5, 6, 11, STEEL)
    note(b, 7, 2, 15, 'south', 'START', 'right-click the', 'big bearing above', 'with empty hand'); note(b, 3, 2, 15, 'south', 'PUMPJACK', 'moving beam,', 'keep off')
    # ================= line shaft, y 3, z 13 (people walk below it)
    for z in (11, 12, 13): cog(b, 2, 3, z, 'x')
    shaft(b, 3, 8, 3, 3, 13, 13, 'x'); gearbox(b, 9, 3, 13, 'y'); shaft(b, 10, 11, 3, 3, 13, 13, 'x'); cog(b, 12, 3, 13, 'x'); shaft(b, 13, 15, 3, 3, 13, 13, 'x'); cog(b, 16, 3, 13, 'x'); cog(b, 17, 3, 13, 'x')
    # ================= engine with its own diesel tank above it, under a roof
    b.pad(8, 11, 14, 17, LIGHT)
    for k in (1, 2, 3): cog(b, 9, k, 14, 'z')
    engine(b, 9, 1, 15, 'north'); gearbox(b, 9, 1, 16, 'x'); cog(b, 9, 2, 16, 'y'); pump(b, 9, 2, 15, 'down')
    core(b, 9, 3, 15, 2, 2, T+'steel_fluid_tank', DIESEL)
    b.put(10, 1, 15, 'red_concrete'); b.put(10, 2, 15, 'lever[face=floor,facing=east]'); b.box(10, 10, 1, 2, 16, 16, DARK); note(b, 11, 1, 15, 'east', 'STOP', 'pull this lever:', 'the engine and', 'all pumps stop')
    for x, z in ((8, 17), (11, 17), (11, 14)): b.box(x, x, 1, 4, z, z, DARK)
    b.box(8, 11, 5, 5, 14, 17, DARK+'_slab'); b.put(8, 5, 17, DARK); b.put(8, 6, 17, T+'exhaust[facing=up]')
    # ================= tower x 13..15, z 10..12: burners, crude, diesel, gasoline; above it the tall column with two ring walks
    b.pad(12, 16, 9, 13, LIGHT); b.put(16, 0, 10, 'glowstone'); tower(b, 13, 1, 10); b.box(13, 15, 5, 5, 10, 12, STEEL)
    for y in range(6, 14):
        for x, z in ((14, 11), (13, 11), (15, 11), (14, 10), (14, 12)): b.put(x, y, z, STEEL if y in (8, 12) else LIGHT)
    for y0, x1 in ((8, 16), (12, 16)):                                        # nothing of them at x 12: there the horse head swings
        for x in range(13, x1+1):
            for z in range(9, 14):
                if b.get(x, y0, z) in (None, AIR): b.put(x, y0, z, DARK+'_slab[type=top]')
                if x == x1 or z in (9, 13): b.put(x, y0+1, z, 'iron_bars')
    for y in (9, 10, 11): b.put(15, y, 12, 'ladder[facing=south]') if False else None
    b.put(14, 14, 11, DARK); b.put(14, 15, 11, 'lantern'); [b.put(x, 14, z, DARK+'_slab') for x, z in ((13, 11), (15, 11), (14, 10), (14, 12))]
    # ================= product tanks
    H = 6; cap = 9*H*8000
    round_tank(b, 20, 11, H, 'yellow_concrete'); round_tank(b, 20, 17, H, 'red_concrete')
    glazing(b, 20, 9, 2, 5); glazing(b, 18, 17, 2, 4); glazing(b, 20, 19, 2, 5); glazing(b, 22, 11, 2, 5); glazing(b, 22, 17, 2, 5)
    note(b, 17, 2, 18, 'west', 'GASOLINE', '432 buckets', 'white pipes'); note(b, 19, 5, 8, 'north', 'DIESEL', '432 buckets', 'yellow pipes') if False else None
    # ================= pumps and pipes of the tower
    pump(b, 12, 2, 12, 'east'); cog(b, 12, 2, 13, 'x')                         # crude oil: well -> tower
    pump(b, 16, 3, 12, 'east'); pipe(b, 'diesel', (16, 3, 12), (19, 3, 12), wall={(18, 3, 12)})
    pump(b, 16, 4, 12, 'east'); pipe(b, 'gasoline', (16, 4, 12), (17, 4, 12), (17, 5, 12), (17, 5, 16), (19, 5, 16), wall={(18, 5, 16)})
    pump(b, 16, 4, 13, 'west'); pipe(b, 'diesel', (19, 4, 12), (19, 4, 13), (16, 4, 13), wall={(19, 4, 13)}); pipe(b, 'diesel', (16, 4, 13), (10, 4, 13), (10, 4, 15))      # big tank -> the engine's own tank
    # ================= between the tanks (z 14): pump of the gasoline outlet, drive of the diesel outlet, both flares
    cog(b, 17, 3, 14, 'x'); cog(b, 18, 3, 14, 'x'); cog(b, 18, 4, 14, 'x'); cog(b, 18, 5, 14, 'x')
    pump(b, 18, 2, 14, 'west'); pipe(b, 'gasoline', (19, 2, 16), (19, 2, 14), (18, 2, 14), wall={(19, 2, 15)})
    cog(b, 18, 1, 14, 'x'); gearbox(b, 17, 1, 14, 'y'); shaft(b, 17, 17, 1, 1, 12, 13, 'z'); clutch(b, 17, 1, 11, 'z', True); shaft(b, 17, 17, 1, 1, 10, 10, 'z'); cog(b, 17, 1, 9, 'z')
    clutch(b, 19, 3, 14, 'x', True); gearbox(b, 20, 3, 14, 'z'); cog(b, 20, 2, 14, 'y'); pump(b, 21, 2, 14, 'up')
    switch(b, 19, 3, 13, 'north', cap*BURN, cap*STOP, True); switch(b, 19, 3, 15, 'south', cap*REST, cap*(REST-.1), False)
    pipe(b, 'diesel', (21, 1, 12), (21, 1, 14), (21, 2, 14), wall={(21, 1, 13)}); pipe(b, 'diesel', (21, 2, 14), (21, 3, 14), (22, 3, 14), (22, 15, 14)); flare(b, 22, 15, 14)
    clutch(b, 19, 5, 14, 'x', True); gearbox(b, 20, 5, 14, 'z'); cog(b, 20, 6, 14, 'y'); pump(b, 21, 6, 14, 'up')
    switch(b, 19, 5, 15, 'south', cap*BURN, cap*STOP, True)
    pipe(b, 'gasoline', (21, 5, 16), (21, 5, 14), (21, 6, 14), wall={(21, 5, 15)}); pipe(b, 'gasoline', (21, 6, 14), (21, 15, 14)); flare(b, 21, 15, 14)
    for y in (8, 11, 14):                                                     # the flares' mast: rungs of bars around both pipes
        for x in (20, 21, 22, 23):
            for z in (13, 14, 15):
                if (x, z) not in ((21, 14), (22, 14)): b.put(x, y, z, DARK if y == 8 else 'iron_bars')
    for x in (20, 23):
        for z in (13, 15): b.box(x, x, 9, 14, z, z, 'iron_bars')
    # ================= filling stands: outlet tanks on the kerb (z 7), spouts over depots in the fence line (z 8)
    pump(b, 18, 1, 9, 'north'); pipe(b, 'diesel', (19, 1, 10), (18, 1, 10), (18, 1, 9), wall={(18, 1, 10)}); switch(b, 18, 1, 11, 'east', *KEEP, True)
    pipe(b, 'diesel', (18, 1, 9), (18, 1, 7)); pipe(b, 'diesel', (18, 1, 8), (18, 3, 8), (19, 3, 8))
    pipe(b, 'gasoline', (18, 2, 14), (17, 2, 14), (17, 2, 9), (17, 3, 9), (17, 3, 8), (15, 3, 8)); pipe(b, 'gasoline', (16, 3, 8), (16, 3, 7), (16, 2, 7))
    for x, s in ((18, 19), (16, 15)): core(b, x, 1, 7, 1, 2, T+'steel_fluid_tank'); b.put(s, 3, 8, C+'spout'); b.put(s, 1, 8, C+'depot')
    for x in (14, 20): b.box(x, x, 1, 5, 8, 8, DARK); b.put(x, 6, 8, 'lantern')
    b.box(17, 17, 1, 2, 8, 8, DARK); stripes(b, 14, 20, 5, 8, 8, 1); [b.put(x, 4, 8, 'lantern[hanging=true]') for x in (15, 19)]
    note(b, 17, 2, 7, 'north', 'OUTLETS', 'join your pipe', 'to these tanks'); note(b, 17, 1, 7, 'north', '< DIESEL', 'GASOLINE >')
    note(b, 20, 2, 7, 'north', 'DIESEL', 'put a bucket on', 'the plate below', 'the spout'); note(b, 14, 2, 7, 'north', 'GASOLINE', 'put a bucket on', 'the plate below', 'the spout')
    # ================= control room
    flat(b, 1, 7, 17, 22, m5, 3, win=False, lights=False, floor='polished_andesite'); door(b, 4, 17, 'south')
    for x in (2, 3, 5, 6): b.put(x, 2, 17, m5.glass)
    for z in (19, 20): b.put(7, 2, z, m5.glass)
    hang(b, 4, 3, 20); b.put(4, 4, 20, 'polished_deepslate'); b.box(5, 6, 1, 1, 18, 18, 'dark_oak_slab[type=top]'); b.put(5, 1, 19, 'dark_oak_stairs[facing=south]'); b.put(6, 2, 18, 'lantern')
    b.put(2, 1, 18, 'lectern[facing=south]'); b.box(2, 2, 1, 2, 21, 21, 'barrel[facing=east]'); b.put(3, 1, 21, 'cartography_table'); b.put(4, 1, 21, 'crafting_table'); b.box(6, 6, 1, 2, 21, 21, 'bookshelf')
    b.put(6, 5, 19, 'smooth_stone'); b.put(6, 6, 19, 'polished_deepslate_slab'); b.box(2, 2, 5, 7, 21, 21, 'iron_bars'); b.put(2, 8, 21, 'lantern')
    note(b, 5, 2, 16, 'north', 'OIL STATION', 'control room')
    # ================= yard
    crates(b, 18, 21, 4); b.put(12, 1, 22, 'barrel[facing=up]'); b.put(11, 1, 22, 'barrel[facing=up]'); b.put(11, 2, 22, 'barrel[facing=north]'); b.put(12, 1, 21, 'water_cauldron[level=3]')
    # ================= fence: low in front, high behind
    low_fence(b, [(x, 8) for x in range(0, 14) if x not in (5, 6)]+[(x, 8) for x in (21, 22, 23)], {(0, 8), (4, 8), (7, 8), (10, 8), (13, 8), (23, 8)})
    ring = [(23, z) for z in range(9, 24)]+[(x, 23) for x in range(22, -1, -1)]+[(0, z) for z in range(22, 8, -1)]
    chain(b, [c for c in ring if c not in {(14, 23), (15, 23)}], {(23, 12), (23, 18), (23, 23), (16, 23), (13, 23), (8, 23), (4, 23), (0, 23), (0, 18), (0, 13)})
    for x in (5, 6): gate(b, x, 8)
    for x in (14, 15): gate(b, x, 23); b.put(x, 4, 23, DARK)
    for x, z in ((4, 8), (7, 8)): b.put(x, 3, z, DARK); b.put(x, 4, z, 'lantern')
    plaque(b, 1, 9)

@deco(O+'oil_station_slim', 8, 24, 17)
def slim(b):
    """8 x 24, the short side to the road. Outlets and spouts z 0, tanks z 2..4 (dark = diesel, white = gasoline), tower z 6..8, engine x 6 z 7..9, pumpjack z 12..22 with the well at x 3, z 22. No pipe between tower and tanks: the pumps stand right between them"""
    b.box(0, 7, 1, 16, 0, 23, AIR); b.pad(0, 7, 0, 23, 'smooth_stone'); b.pad(0, 7, 0, 0, LIGHT)
    H = 6; cap = 9*H*8000; ALU = T+'aluminum_fluid_tank'; ST = T+'steel_fluid_tank'
    # ================= tanks: two kinds of block, so they never join
    core(b, 1, 1, 2, 3, H, ST); core(b, 4, 1, 2, 3, H, ALU)
    # ================= tower x 2..4, z 6..8, its pumps in the row z 5
    tower(b, 2, 1, 6)
    pump(b, 2, 3, 5, 'north'); pump(b, 4, 4, 5, 'north'); pump(b, 3, 5, 5, 'south')
    for x in (0, 1, 3, 4, 5, 6, 7): cog(b, x, 3, 5, 'z')
    for y in (5, 6, 7): cog(b, 4, y, 5, 'z')
    for x in (3, 5, 6): cog(b, x, 7, 5, 'z')
    pipe(b, 'diesel', (3, 5, 5), (3, 5, 6), (5, 5, 6), (5, 5, 8), (6, 5, 8))     # big tank -> the engine's own tank
    # ================= line shaft x 5, y 3 from the pumps to the cranks
    shaft(b, 5, 5, 3, 3, 6, 6, 'z'); cog(b, 5, 3, 7, 'z'); shaft(b, 5, 5, 3, 3, 8, 8, 'z'); cog(b, 5, 3, 9, 'z'); shaft(b, 5, 5, 3, 3, 10, 10, 'z')
    for x in (2, 3, 4, 5): cog(b, x, 3, 11, 'z')
    # ================= engine x 6
    for y in (1, 2, 3): cog(b, 6, y, 7, 'z')
    engine(b, 6, 1, 8, 'north'); gearbox(b, 6, 1, 9, 'x'); cog(b, 6, 2, 9, 'y'); pump(b, 6, 2, 8, 'down'); core(b, 6, 3, 8, 1, 4, ST, DIESEL)
    b.put(7, 1, 8, 'lever[face=wall,facing=east]')
    # ================= crude oil: well -> along the skid -> tower
    well(b, 3, 2, 22); pipe(b, 'crude', (3, 2, 22), (3, 2, 21), (3, 1, 21), (3, 1, 10), (3, 2, 10), (3, 2, 9)); pump(b, 3, 2, 9, 'north'); cog(b, 4, 2, 9, 'z'); cog(b, 5, 2, 9, 'z')
    # ================= pumpjack along z: tail z 12, pivot z 16, head z 22, plane x 3
    b.frame(0, 0, 1, 24, 8); pumpjack(b, 12, 16, 22, 4, 3, 'yellow_concrete', -1); head(b, 22, 6, 4, 1); b.pop()
    # ================= outlets: gasoline always, diesel only above the reserve
    shaft(b, 7, 7, 3, 3, 2, 4, 'z'); cog(b, 7, 3, 1, 'z'); pump(b, 6, 3, 1, 'north')
    shaft(b, 0, 0, 3, 3, 4, 4, 'z'); clutch(b, 0, 3, 3, 'z', True); switch(b, 0, 2, 3, 'east', *KEEP, True); shaft(b, 0, 0, 3, 3, 2, 2, 'z'); cog(b, 0, 3, 1, 'z'); pump(b, 1, 3, 1, 'north')
    for k, x, s in (('diesel', 1, 2), ('gasoline', 6, 5)):
        pipe(b, k, (x, 3, 1), (x, 3, 0), (s, 3, 0)); pipe(b, k, (x, 3, 0), (x, 2, 0)); core(b, x, 1, 0, 1, 2, ST); b.put(s, 3, 0, C+'spout'); b.put(s, 1, 0, C+'depot')
    # ================= flares on the roofs of the tanks
    clutch(b, 3, 7, 4, 'z', True); switch(b, 2, 7, 4, 'down', cap*BURN, cap*STOP, True); switch(b, 4, 7, 4, 'down', cap*REST, cap*(REST-.1), False)
    gearbox(b, 3, 7, 3, 'x'); cog(b, 3, 8, 3, 'y'); pump(b, 2, 8, 3, 'up'); pipe(b, 'diesel', (2, 6, 3), (2, 8, 3)); pipe(b, 'diesel', (2, 8, 3), (2, 14, 3)); flare(b, 2, 14, 3)
    clutch(b, 6, 7, 4, 'z', True); switch(b, 5, 7, 4, 'down', cap*BURN, cap*STOP, True)
    gearbox(b, 6, 7, 3, 'x'); cog(b, 6, 8, 3, 'y'); pump(b, 5, 8, 3, 'up'); pipe(b, 'gasoline', (5, 6, 3), (5, 8, 3)); pipe(b, 'gasoline', (5, 8, 3), (5, 14, 3)); flare(b, 5, 14, 3)
    plaque(b, 0, 23)
