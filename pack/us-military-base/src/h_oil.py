"""Oil field: stations that pump crude oil, make diesel and gasoline and run on their own diesel. Every machine really works; the parts and the reasons are in machines.py.
A small server script (oil_start.js, in the base kit) starts the pumpjack after a paste; without it one right click on its big bearing with an empty hand does it (a second click stops it). The rest runs from the first second.
Bedrock (1 piece under the well) has no survival source. When a builder asks for it: an operator types /give @s minecraft:bedrock, opens the builder's hut and presses + beside Bedrock on the page with the material list."""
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
def round_tank_front(b, cx, cz, h, band):
    """sets the front wall of a round tank again after something was built against it"""
    for x in range(cx-1, cx+2):
        for y in range(1, h+1): b.put(x, y, cz-2, band if y == h else DARK if y == 1 else 'white_concrete')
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

@deco(O+'oil_station', 24, 24, 18, 2)
def station(b):
    """24 x 24, front to the road. Lane z 0..6, kerb with the filling stands z 7, pump house x 14..23 z 8..12, pumpjack x 1..11 z 13..17, tower x 13..15 z 13..15, diesel tank x 18..22 z 12..16,
    gasoline tank x 18..22 z 18..22, engine x 9 z 17..19, control room x 12..16 z 18..22. Two layers below the ground: the start of the pipeline to other tanks, x 17 gasoline and x 20 diesel"""
    b.box(0, 23, 1, 17, 0, 23, AIR)
    # ================= ground
    b.pad(0, 23, 0, 7, 'gray_concrete'); b.pad(0, 23, 8, 23, 'smooth_stone'); b.pad(0, 23, 7, 7, LIGHT)
    text(b, 'FUEL', 1, 1, 'white_concrete'); stripes(b, 14, 23, 0, 7, 7)
    for x, z in ((2, 7), (10, 7), (7, 10), (11, 11), (2, 11), (10, 13), (10, 22), (2, 20), (6, 21), (5, 18), (16, 17)): b.put(x, 0, z, 'glowstone')
    # ================= pumpjack: beam along x at y 6 in the plane z 15, tail x 1, pivot x 5, head and well x 11
    P = 15; b.pad(1, 11, P-2, P+2, LIGHT); b.pad(3, 7, P-1, P+1, 'stone_bricks')
    pumpjack(b, 1, 5, 11, P, 3, 'yellow_concrete'); head(b, 11, 6, P, 1)
    for x in (2, 8): b.put(x, 6, P, 'black_concrete')
    for x in (4, 5, 6): b.put(x, 7, P, STEEL)                                                                     # stiffener over the pivot
    well(b, 11, 2, P)
    b.box(1, 2, 1, 2, P-1, P+1, 'stone_bricks'); b.put(1, 3, P, STEEL)                                            # gear case between the two cranks
    for z in (P-2, P+2):                                                                                          # samson post: two legs on each side, leaning to the pivot
        for x, dx in ((3, 1), (7, -1)):
            b.box(x, x, 1, 2, z, z, DARK); b.box(x+dx, x+dx, 3, 4, z, z, DARK); b.put(x, 3, z, DARK+'_stairs[facing=%s]' % ('east' if dx > 0 else 'west'))
        b.put(4, 5, z, DARK+'_slab'); b.put(6, 5, z, DARK+'_slab'); b.put(5, 5, z, DARK); b.put(5, 3, z, 'iron_bars'); b.put(5, 4, z, 'iron_bars')
    b.put(5, 5, P+1, DARK); b.put(5, 5, P-1, DARK); b.put(5, 6, P-1, STEEL)
    note(b, 7, 2, P+3, 'south', 'START / STOP', 'right-click the', 'big bearing above', 'with empty hand'); note(b, 3, 2, P+3, 'south', 'PUMPJACK', 'moving beam,', 'keep off')
    # ================= line shaft, y 3, z 16 (people walk below it)
    L = P+1
    for z in (P-1, P, P+1): cog(b, 2, 3, z, 'x')
    shaft(b, 3, 8, 3, 3, L, L, 'x'); gearbox(b, 9, 3, L, 'y'); shaft(b, 10, 11, 3, 3, L, L, 'x'); cog(b, 12, 3, L, 'x'); shaft(b, 13, 15, 3, 3, L, L, 'x'); cog(b, 16, 3, L, 'x'); cog(b, 17, 3, L, 'x')
    # ================= engine with its own diesel tank above it, under a roof
    E = L+1; b.pad(8, 11, E, E+3, LIGHT)
    for k in (1, 2, 3): cog(b, 9, k, E, 'z')
    engine(b, 9, 1, E+1, 'north'); feed(b, 9, 2, E+1)
    core(b, 9, 3, E+1, 2, 2, T+'steel_fluid_tank', DIESEL)
    b.put(10, 1, E+1, 'red_concrete'); b.put(10, 2, E+1, 'lever[face=floor,facing=east]'); b.box(10, 10, 1, 2, E+2, E+2, DARK); note(b, 11, 2, E+2, 'east', 'STOP', 'pull the lever:', 'the engine and', 'all pumps stop')
    for z in (E, E+3): b.box(8, 8, 1, 4, z, z, DARK)                           # posts on the yard side only: on the other side the roof leans on the control room, x 11 is the way between the two
    b.box(8, 11, 5, 5, E, E+3, DARK+'_slab'); b.put(8, 5, E+3, DARK); b.put(8, 6, E+3, T+'exhaust[facing=up]')
    # ================= tower x 13..15, z 13..15: burners, crude, diesel, gasoline; above it the tall column with two ring walks
    b.pad(12, 16, 13, 16, LIGHT); tower(b, 13, 1, 13); b.box(13, 15, 5, 5, 13, 15, STEEL)
    for y in range(6, 14):
        for x, z in ((14, 14), (13, 14), (15, 14), (14, 13), (14, 15)): b.put(x, y, z, STEEL if y in (8, 12) else LIGHT)
    for y0 in (8, 12):                                                        # nothing of them at x 12: there the horse head swings
        for x in range(13, 17):
            for z in range(12, 17):
                if b.get(x, y0, z) in (None, AIR): b.put(x, y0, z, DARK+'_slab[type=top]')
                if x == 16 or z in (12, 16): b.put(x, y0+1, z, 'iron_bars')
    b.put(14, 14, 14, DARK); b.put(14, 15, 14, 'lantern'); [b.put(x, 14, z, DARK+'_slab') for x, z in ((13, 14), (15, 14), (14, 13), (14, 15))]
    # ================= product tanks
    H = 6; cap = 9*H*8000
    round_tank(b, 20, 14, H, 'yellow_concrete'); round_tank(b, 20, 20, H, 'red_concrete')
    for x, z in ((18, 20), (20, 22), (22, 14), (22, 20)): glazing(b, x, z, 2, 4)
    # ================= pumps and pipes of the tower
    pump(b, 12, 2, P, 'east'); cog(b, 12, 2, L, 'x')                           # crude oil: well -> tower
    pump(b, 16, 3, P, 'east'); pipe(b, 'diesel', (16, 3, P), (19, 3, P), wall={(18, 3, P)})
    pump(b, 16, 4, P, 'east'); pipe(b, 'gasoline', (16, 4, P), (17, 4, P), (17, 5, P), (17, 5, 19), (19, 5, 19), wall={(18, 5, 19)})
    pump(b, 16, 4, L, 'west'); pipe(b, 'diesel', (19, 4, P), (19, 4, L), (16, 4, L), wall={(19, 4, L)}); pipe(b, 'diesel', (16, 4, L), (10, 4, L), (10, 4, E+1))      # big tank -> the engine's own tank
    # ================= between the tanks (z 17): the drive goes up here to both flares
    F = 17
    cog(b, 17, 3, F, 'x'); cog(b, 18, 3, F, 'x'); cog(b, 18, 4, F, 'x'); cog(b, 18, 5, F, 'x')
    clutch(b, 19, 3, F, 'x', True); gearbox(b, 20, 3, F, 'z'); cog(b, 20, 2, F, 'y'); pump(b, 21, 2, F, 'up')
    switch(b, 19, 3, F-1, 'north', cap*BURN, cap*STOP, True); switch(b, 19, 3, F+1, 'south', cap*REST, cap*(REST-.1), False)
    pipe(b, 'diesel', (21, 1, F-2), (21, 1, F), (21, 2, F), wall={(21, 1, F-1)}); pipe(b, 'diesel', (21, 2, F), (21, 3, F), (22, 3, F), (22, 15, F)); flare(b, 22, 15, F)
    clutch(b, 19, 5, F, 'x', True); gearbox(b, 20, 5, F, 'z'); cog(b, 20, 6, F, 'y'); pump(b, 21, 6, F, 'up')
    switch(b, 19, 5, F+1, 'south', cap*BURN, cap*STOP, True)
    pipe(b, 'gasoline', (21, 5, F+2), (21, 5, F), (21, 6, F), wall={(21, 5, F+1)}); pipe(b, 'gasoline', (21, 6, F), (21, 15, F)); flare(b, 21, 15, F)
    for y in (8, 11, 14):                                                     # the flares' mast: rungs of bars around both pipes
        for x in (20, 21, 22, 23):
            for z in (F-1, F, F+1):
                if (x, z) not in ((21, F), (22, F)): b.put(x, y, z, DARK if y == 8 else 'iron_bars')
    for x in (20, 23):
        for z in (F-1, F+1): b.box(x, x, 9, 14, z, z, 'iron_bars')
    # ================= PUMP HOUSE: glass to the road, four pumps in it. Drive: from the line shaft down at x 16, then along x 17 to the front
    cog(b, 16, 2, L, 'x'); cog(b, 16, 1, L, 'x'); gearbox(b, 17, 1, L, 'y'); shaft(b, 17, 17, 1, 1, 12, L-1, 'z')
    b.pad(14, 23, 8, 12, LIGHT); b.shell(14, 23, 1, 4, 8, 12, DARK)
    for x in range(15, 23): b.box(x, x, 1, 4, 8, 8, 'glass')
    for x in (14, 23): b.box(x, x, 2, 3, 9, 11, 'glass')
    b.box(18, 22, 1, 4, 12, 12, None); round_tank_front(b, 20, 14, H, 'yellow_concrete')
    b.box(15, 22, 1, 4, 9, 11, AIR); b.box(14, 23, 5, 5, 8, 12, DARK); b.box(18, 22, 5, 5, 12, 12, None); round_tank_front(b, 20, 14, H, 'yellow_concrete')
    stripes(b, 14, 23, 5, 8, 8, 1); b.box(15, 22, 6, 6, 9, 11, DARK+'_slab')
    gearbox(b, 17, 1, 11, 'y'); shaft(b, 17, 17, 1, 1, 12, 12, 'z')
    #   the row at z 11: pump 1 of each product. West gasoline (always), east diesel (only above the reserve)
    cog(b, 16, 1, 11, 'x'); pump(b, 16, 2, 11, 'west')
    cog(b, 18, 1, 11, 'x'); shaft(b, 19, 19, 1, 1, 11, 11, 'x'); clutch(b, 20, 1, 11, 'x', True); switch(b, 20, 1, 12, 'south', *KEEP, True); cog(b, 21, 1, 11, 'x'); pump(b, 21, 2, 11, 'east')
    #   the row at z 9: the drive comes over by three wheels, then a clutch for each lever, then pump 2 of each product
    cog(b, 18, 2, 11, 'x'); cog(b, 18, 2, 10, 'x'); cog(b, 18, 2, 9, 'x'); shaft(b, 19, 19, 2, 2, 9, 9, 'x')
    clutch(b, 17, 2, 9, 'x', False); cog(b, 16, 2, 9, 'x'); pump(b, 16, 1, 9, 'east'); clutch(b, 20, 2, 9, 'x', False); cog(b, 21, 2, 9, 'x'); pump(b, 21, 1, 9, 'west')
    #   gasoline: big tank -> pump 1 -> service tank, stand; service tank -> pump 2 -> head tank under the floor -> pipeline
    ST = T+'steel_fluid_tank'
    pipe(b, 'gasoline', (19, 2, 19), (19, 2, F), (17, 2, F), (17, 2, 11), (16, 2, 11), wall={(19, 2, F+1)})
    core(b, 15, 1, 9, 1, 1, ST); pipe(b, 'gasoline', (16, 2, 11), (15, 2, 11), (15, 2, 9), (15, 3, 9), (15, 3, 7), (15, 2, 7)); pipe(b, 'gasoline', (15, 2, 9), (15, 1, 9)); pipe(b, 'gasoline', (15, 3, 7), (16, 3, 7))
    core(b, 17, -1, 9, 1, 1, ST); pipe(b, 'gasoline', (16, 1, 9), (17, 1, 9), (17, -1, 9), wall={(17, 0, 9)}, colour='light_gray'); pipeline(b, 17, -2, 9, (17, -2, 0))
    #   diesel the same way
    pipe(b, 'diesel', (20, 2, 13), (20, 2, 11), (21, 2, 11), wall={(20, 2, 12)})
    core(b, 22, 1, 9, 1, 1, ST); pipe(b, 'diesel', (21, 2, 11), (22, 2, 11), (22, 2, 9), (22, 3, 9), (22, 3, 7), (22, 2, 7)); pipe(b, 'diesel', (22, 2, 9), (22, 1, 9)); pipe(b, 'diesel', (22, 3, 7), (21, 3, 7))
    core(b, 20, -1, 9, 1, 1, ST); pipe(b, 'diesel', (21, 1, 9), (20, 1, 9), (20, -1, 9), wall={(20, 0, 9)}, colour='light_gray'); pipeline(b, 20, -2, 9, (20, -2, 0))
    #   outside: outlet tanks, spouts over depots, the two big switches
    for x, s in ((15, 16), (22, 21)): core(b, x, 1, 7, 1, 2, ST); b.put(s, 3, 7, C+'spout'); b.put(s, 1, 7, C+'depot')
    for x, q in ((17, 'red_concrete'), (20, 'yellow_concrete')): b.put(x, 2, 8, q); b.put(x, 3, 8, q); b.put(x, 2, 7, 'lever[face=wall,facing=north]')
    b.put(18, 3, 8, DARK); b.put(19, 3, 8, DARK)                               # everything else is glass down to the floor: one sees wheels and pumps turn
    note(b, 17, 3, 7, 'north', 'GASOLINE PIPE', 'to the towers', 'lever up = ON', 'lever down = OFF'); note(b, 20, 3, 7, 'north', 'DIESEL PIPE', 'to the towers', 'lever up = ON', 'lever down = OFF')
    note(b, 18, 3, 7, 'north', 'PUMP HOUSE', 'to fill: bucket', 'on the plate', 'below the spout'); note(b, 19, 3, 7, 'north', 'OIL STATION', 'no fire, no', 'smoking')
    note(b, 14, 2, 7, 'north', 'GASOLINE', 'join your pipe', 'at this tank'); note(b, 23, 2, 7, 'north', 'DIESEL', 'join your pipe', 'at this tank')
    for x in (17, 20): b.put(x, 4, 10, 'lantern[hanging=true]')
    # ================= control room, looks at the tanks and the pumpjack
    flat(b, 12, 16, 18, 22, m5, 3, win=False, lights=False, floor='polished_andesite'); door(b, 12, 20, 'east')
    for x in (13, 14, 15): b.put(x, 2, 18, m5.glass)
    for z in (19, 20, 21): b.put(16, 2, z, m5.glass)
    hang(b, 14, 3, 20); b.box(14, 15, 1, 1, 19, 19, 'dark_oak_slab[type=top]'); b.put(14, 1, 20, 'dark_oak_stairs[facing=south]'); b.put(15, 2, 19, 'lantern')
    b.box(15, 15, 1, 2, 21, 21, 'bookshelf'); b.put(14, 1, 21, 'cartography_table'); b.put(13, 1, 21, 'barrel[facing=up]')
    b.put(14, 5, 20, 'smooth_stone'); b.put(14, 6, 20, 'polished_deepslate_slab'); b.box(13, 13, 5, 7, 21, 21, 'iron_bars'); b.put(13, 8, 21, 'lantern'); b.put(17, 0, 21, 'glowstone')
    note(b, 11, 2, 21, 'west', 'CONTROL ROOM')
    # ================= yard
    crates(b, 1, 21, 6); b.put(4, 1, 22, 'barrel[facing=up]'); b.put(5, 1, 22, 'barrel[facing=up]'); b.put(4, 2, 22, 'barrel[facing=north]'); b.put(1, 1, 19, 'water_cauldron[level=3]')
    # ================= fence: low in front, high behind
    low_fence(b, [(x, 8) for x in range(0, 14) if x not in (5, 6)], {(0, 8), (4, 8), (7, 8), (10, 8), (13, 8)})
    ring = [(23, z) for z in range(13, 24)]+[(x, 23) for x in range(22, -1, -1)]+[(0, z) for z in range(22, 8, -1)]
    chain(b, [c for c in ring if c not in {(8, 23), (9, 23)}], {(23, 13), (23, 18), (23, 23), (17, 23), (13, 23), (10, 23), (7, 23), (3, 23), (0, 23), (0, 18), (0, 13)})
    for x in (5, 6): gate(b, x, 8)
    for x in (8, 9): gate(b, x, 23); b.put(x, 4, 23, DARK)
    for x, z in ((4, 8), (7, 8)): b.put(x, 3, z, DARK); b.put(x, 4, z, 'lantern')
    plaque(b, 1, 9)

@deco(O+'oil_station_slim', 8, 24, 17)
def slim(b):
    """8 x 24, the short side to the road. Outlets and spouts z 0, tanks z 2..4 (dark = diesel, white = gasoline), tower z 6..8, engine x 6 z 7..9, pumpjack z 12..22 with the well at x 3, z 22. No pipe between tower and tanks: the pumps stand right between them"""
    b.box(0, 7, 1, 16, 0, 23, AIR); b.pad(0, 7, 0, 23, 'smooth_stone'); b.pad(0, 7, 0, 0, LIGHT); b.pad(1, 5, 10, 22, LIGHT)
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
    engine(b, 6, 1, 8, 'north'); feed(b, 6, 2, 8); core(b, 6, 3, 8, 1, 4, ST, DIESEL)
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
    for y in (10, 13): [b.put(x, y, 3, DARK+'_slab[type=top]') for x in (3, 4)]       # ties between the two flare pipes
    # ================= column on the tower with a ring walk
    for x in (2, 3, 4):
        for z in (6, 7, 8):
            if (x, z) not in ((3, 6), (4, 6)): b.put(x, 5, z, STEEL)
    for y in range(6, 13):
        for x, z in ((3, 7), (2, 7), (4, 7), (3, 6), (3, 8)): b.put(x, y, z, STEEL if y == 9 else LIGHT)
    for x in range(1, 6):
        for z in range(5, 10):
            if b.get(x, 9, z) in (None, AIR): b.put(x, 9, z, DARK+'_slab[type=top]')
            if x in (1, 5) or z in (5, 9): b.put(x, 10, z, 'iron_bars')
    b.put(3, 13, 7, DARK); b.put(3, 14, 7, 'lantern'); [b.put(x, 13, z, DARK+'_slab') for x, z in ((2, 7), (4, 7), (3, 6), (3, 8))]
    # ================= gear case, samson post, skid
    [b.box(x, x, 1, 2, 11, 12, 'stone_bricks') for x in (2, 4)]; b.box(3, 3, 2, 2, 11, 12, 'stone_bricks'); b.put(3, 3, 12, STEEL)
    for x in (1, 5):
        for z, dz in ((14, 1), (18, -1)):
            b.box(x, x, 1, 2, z, z, DARK); b.box(x, x, 3, 4, z+dz, z+dz, DARK); b.put(x, 3, z, DARK+'_stairs[facing=%s]' % ('south' if dz > 0 else 'north')); b.put(x, 5, z+dz, DARK+'_slab')
        b.put(x, 5, 16, DARK); b.put(x, 4, 16, 'iron_bars'); b.put(x, 3, 16, 'iron_bars')
    for x in (2, 4): b.put(x, 5, 16, DARK)
    b.put(2, 6, 16, STEEL); [b.put(3, 7, z, STEEL) for z in (15, 16, 17)]; [b.put(3, 6, z, 'black_concrete') for z in (13, 19)]
    # ================= front: header over both stands
    for x in (0, 7): b.box(x, x, 1, 3, 0, 0, DARK)
    stripes(b, 0, 7, 4, 0, 0); [b.put(x, 5, 0, 'lantern') for x in (0, 7)]; [b.put(x, 3, 0, 'lantern[hanging=true]') for x in (3, 4)]; stripes(b, 0, 7, 0, 1, 1)
    note(b, 2, 2, 1, 'north', 'DIESEL', 'put a bucket on', 'the plate, the', 'spout fills it'); note(b, 5, 2, 1, 'north', 'GASOLINE', 'put a bucket on', 'the plate, the', 'spout fills it')
    # ================= signs, engine room, fence, light
    note(b, 5, 2, 13, 'north', 'START / STOP', 'right-click the', 'big bearing above', 'with empty hand'); note(b, 5, 2, 19, 'south', 'PUMPJACK', 'moving beam,', 'keep off')
    note(b, 7, 3, 8, 'east', 'STOP', 'pull the lever:', 'the engine and', 'all pumps stop'); b.put(6, 7, 8, T+'exhaust[facing=up]')
    low_fence(b, [(0, z) for z in range(10, 24)]+[(x, 23) for x in range(1, 8)]+[(7, z) for z in range(22, 10, -1)], {(0, 10), (0, 14), (0, 18), (0, 23), (4, 23), (7, 23), (7, 18), (7, 14), (7, 11)})
    for x, z in ((0, 14), (7, 14), (0, 23), (7, 23)): b.put(x, 3, z, DARK); b.put(x, 4, z, 'lantern')
    for x, z in ((3, 1), (7, 5), (1, 9), (6, 11), (6, 20), (2, 14), (2, 20)): b.put(x, 0, z, 'glowstone')
    b.put(6, 1, 21, 'barrel[facing=up]'); b.put(6, 1, 22, 'barrel[facing=up]'); b.put(6, 2, 22, 'barrel[facing=west]')
    plaque(b, 0, 9)
