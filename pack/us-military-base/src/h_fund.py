from shapes import *
REG = []
def hut(path, w, d, h, levels=5, f=1):
    def deco(fn): REG.append((path, w, d, h, levels, f, fn)); return fn
    return deco
def pick(l, *v): return v[min(l, len(v))-1]

# ================= FITTINGS SHARED BY THE HUTS BELOW =================
RACK = 'blockminecoloniesrack'
def rack(b, x, z, along='east', y=1):
    """double storage rack: this cell and the next one in the given direction"""
    dx, dz = STEP[along]
    b.put(x, y, z, f'{RACK}[facing={along},variant=blockrackempty]'); b.put(x+dx, y, z+dz, f'{RACK}[facing={OPP[along]},variant=blockrackair]')
def chair(b, x, z, back, m, tag='sit_in', y=1):
    """seat with its backrest towards `back`; whoever sits there looks the other way"""
    b.put(x, y, z, f'{m.chair}_stairs[facing={back}]')
    if tag: b.tag(x, y, z, tag)
def bed(b, x, z, head, y=1, col='green'):
    """foot end at x,z, pillow one step towards `head`"""
    dx, dz = STEP[head]; b.put(x, y, z, f'{col}_bed[facing={head},part=foot]'); b.put(x+dx, y, z+dz, f'{col}_bed[facing={head},part=head]')
def bunk(b, x, z, head, both=True):
    """bunk bed; the mod accepts a bed directly under another bed"""
    bed(b, x, z, head)
    if both: bed(b, x, z, head, 2)
def lamp(b, x, y, z): b.put(x, y, z, 'lantern[hanging=true]')
def stove(b, x, z, f, roof, q='stone_brick_wall'):
    """furnace with a pipe up to the roof block and a short stack above it"""
    b.put(x, 1, z, f'furnace[facing={f}]'); b.box(x, x, 2, roof-1, z, z, q); b.put(x, roof+1, z, q)
def panes(b, q, y0, y1, xs=(), zs=(), X=(), Z=()):
    """windows: columns xs in the walls at Z, columns zs in the walls at X"""
    for z in Z: [b.box(x, x, y0, y1, z, z, q) for x in xs]
    for x in X: [b.box(x, x, y0, y1, z, z, q) for z in zs]
def wallmap(b, x0, y1, z, rows):
    """painted wall map: w water, g land, r marker, y road, e empty"""
    C = {'w': 'light_blue_concrete', 'g': 'green_concrete', 'r': 'red_concrete', 'y': 'yellow_concrete', 'e': 'white_concrete'}
    for i, r in enumerate(rows):
        for k, c in enumerate(r): b.put(x0+k, y1-i, z, C[c])
def path_light(b, x, z):
    """low lantern post for paved forecourts"""
    b.put(x, 0, z, 'stone_bricks'); b.box(x, x, 1, 2, z, z, 'polished_deepslate_wall'); b.put(x, 3, z, 'lantern')
def hedge(b, x0, x1, z0, z1): b.pad(x0, x1, z0, z1, 'grass_block'); b.box(x0, x1, 1, 1, z0, z1, 'spruce_leaves[persistent=true]')

# ================= HOMES AND THE ENGINEER SHOP =================
@hut('fundamentals/builder', 16, 24, 12)
def builder(b, l, m):
    z1 = pick(l, 11, 13, 15, 17, 19); quonset(b, 2, 12, 3, z1, m)
    b.pad(5, 9, 0, 2, m.pad); fdoor(b, 7, 3, m); sign(b, 8, 2, 2)
    Row(b, 'W', 3, 11, 4, z1-1, m).add('H@builder C R2 _ R3 F3 _ R4 _ R5', l)
    Row(b, 'E', 3, 11, 4, z1-1, m).add('_ r _ R2 _ S3 R4 _ R5', l)
    # drawing table in the middle, tools along the back wall, second bench from level 4
    for z in range(8, pick(l, 9, 9, 10, 10, 11)):
        for x in (6, 7): b.put(x, 1, z, m.desk); b.put(x, 2, z, 'white_carpet' if l == 1 or x+z == 15 else 'light_blue_carpet')
        chair(b, 5, z, 'west', m)
        if l >= 2: chair(b, 8, z, 'east', m)
    for k, q in enumerate(('barrel[facing=up]', 'stonecutter[facing=north]', 'grindstone[face=floor,facing=north]', 'cartography_table', 'anvil[facing=east]')[:l]): b.put(5+k, 1, z1-1, q)
    if l >= 4:
        for x, q in zip((6, 7, 8), ('crafting_table', m.desk, 'barrel[facing=up]')): b.put(x, 1, 13, q)
        for x, q in zip((6, 7, 8), (m.desk, 'fletching_table', m.desk)): b.put(x, 1, 14, q)
    b.tag(4, 1, 5, 'work')
    lamp_post(b, 15, 9)                                                # yard light
    # yard: timber, stone, crates, crane
    b.pad(13, 15, 5, pick(l, 7, 9, 14, 18, 19), m.pad)
    for z in range(5, pick(l, 7, 9)): b.box(14, 15, 1, pick(l, 1, 2), z, z, 'spruce_log[axis=x]' if z % 2 else 'stripped_spruce_log[axis=x]')
    if l >= 3: b.box(14, 15, 1, 2, 11, 12, 'stone_bricks'); b.box(14, 15, 1, 1, 13, 14, 'smooth_stone'); lamp_post(b, 4, 1)
    if l >= 4:
        b.pad(2, 12, 0, 2, m.road); b.pad(5, 9, 0, 2, m.pad); hazard(b, 2, 12, 0); crates(b, 14, 16, 5); flood(b, 14, 2, 8, 'south'); lamp_post(b, 4, 1); lamp_post(b, 10, 1)
    if l >= 5:
        b.put(14, 0, 20, 'stone_bricks'); b.box(14, 14, 1, 8, 20, 20, 'yellow_concrete'); b.box(14, 14, 9, 9, 13, 21, 'yellow_concrete'); b.put(14, 9, 22, 'polished_deepslate')
        b.box(14, 14, 6, 8, 13, 13, 'chain[axis=y]'); b.put(14, 5, 13, 'polished_deepslate')
        b.pad(3, 11, 21, 23, m.pad)                                    # practice wall behind the shop
        for x, h in zip(range(4, 11), (1, 2, 3, 3, 3, 2, 1)): b.box(x, x, 1, h, 22, 22, 'stone_bricks')
        lamp_post(b, 12, 22)

@hut('fundamentals/residence', 16, 16, 12)
def residence(b, l, m):
    """barracks: one room up to level 3, then a day room below and a dormitory above. One bed per level"""
    x0, x1 = pick(l, (4, 10), (3, 11), (2, 12), (2, 12), (1, 13)); w, e = x0+1, x1-1; two = l >= 4; pipe = 'cobblestone_wall' if l < 3 else 'stone_brick_wall'
    top = gable(b, x0, x1, 4, 11, m, hw=7 if two else 3, win=False, lights=False)
    b.pad(6, 8, 0, 3, m.pad); fdoor(b, 7, 4, m); sign(b, 8, 2, 3)
    panes(b, m.glass, 2, 2, xs=pick(l, (5, 9), (4, 5, 9, 10), (3, 4, 10, 11), (3, 4, 10, 11), (2, 3, 5, 9, 11, 12)), Z=(4,)); panes(b, m.glass, 2, 2, zs=(6, 7) if two else (7, 8), X=(x0,)); panes(b, m.glass, 2, 2, zs=pick(l, (7, 8), (8,), (8,), (8, 9), (9,)), X=(x1,))
    b.hut(5, 5, 'citizen', 'south'); b.put(9, 1, 5, 'crafting_table'); b.tag(7, 1, 6, 'stand_in')
    if l >= 2: stove(b, e, 7, 'west', top[7], pipe)
    if two: barracks_floors(b, l, m, x0, x1)
    else:
        panes(b, m.glass, 2, 2, xs=pick(l, (7,), (6, 7, 8)), Z=(11,))
        for x in pick(l, (7,), (w+1, 7, e-1)): b.box(x, x, 4, 4, 5, 10, m.top); hang(b, x, 3, 7 if l < 3 else 6 if x == w+1 else 8)     # roof ties carry the lamps, never right in front of a seat, nor of one that comes with level 4
        bunk(b, e, 9, 'south', l >= 2); b.put(e-1, 1, 10, 'barrel[facing=up]')
        if l == 1: b.put(5, 1, 9, m.desk); chair(b, 6, 9, 'east', m); b.put(5, 1, 10, 'barrel[facing=up]')
        else: b.put(e-1, 2, 10, 'barrel[facing=north]'); b.put(e, 1, 5, 'barrel[facing=up]')
        if l == 2: table(b, 5, 8, m, ('east', 'west'), 'sit_in'); b.put(4, 1, 10, 'bookshelf'); b.put(5, 1, 10, 'barrel[facing=up]')
        if l == 3:
            bed(b, w, 9, 'south'); b.put(w+1, 1, 10, 'barrel[facing=up]'); b.put(w+1, 2, 10, 'barrel[facing=north]'); b.box(w, w, 1, 2, 6, 6, 'bookshelf'); b.put(w, 1, 5, 'water_cauldron[level=3]')
            table(b, 7, 8, m, ('north', 'south', 'east', 'west'), 'sit_in'); b.box(6, 8, 1, 1, 10, 10, m.desk)
    if l in (2, 3, 4): b.put(x1+1, 1, 9, 'barrel[facing=up]')
    if l >= 3:                                                         # porch, seats in the back yard
        b.box(5, 9, 4, 4, 1, 2, m.edge if not two else m.top); [b.box(x, x, 1, 3, 1, 1, m.post) for x in (5, 9)]; b.pad(5, 9, 1, 1, m.pad)
        b.pad(3, 6, 13, 15, m.pad); table(b, 4, 14, m, ('east', 'west'), 'sit_out')
    if two: b.pad(x0, x1, 3, 3, m.pad); path_light(b, 3, 1); path_light(b, 11, 1); lamp(b, 7, 3, 2); b.pad(9, 12, 13, 15, m.pad); table(b, 11, 14, m, ('east', 'west'), 'sit_out')
    if l >= 5:
        for k in range(4): b.box(14, 14, 1, 1+k, 5+k, 5+k, 'stone_bricks'); b.put(14, 1+k, 5+k, 'stone_brick_stairs[facing=south]')     # outside stair to the dormitory
        b.box(14, 15, 4, 4, 9, 10, m.top); b.put(15, 4, 8, m.top); b.put(14, 4, 11, m.top); b.box(15, 15, 1, 3, 10, 10, m.post); b.box(15, 15, 5, 5, 8, 10, 'dark_oak_fence'); b.put(14, 5, 11, 'dark_oak_fence')
        b.pad(14, 14, 3, 4, m.pad); door(b, 13, 9, 'west', y=5)
        for x in (4, 10): b.box(x-1, x+1, 9, 9, 4, 4, m.wall); b.put(x, 9, 4, m.glass); b.put(x, 9, 5, AIR); b.box(x-1, x+1, 10, 10, 5, 6, m.roof); b.box(x-1, x+1, 10, 10, 4, 4, m.top)     # dormers
        hedge(b, 1, 4, 2, 2); hedge(b, 10, 13, 2, 2)
def barracks_floors(b, l, m, x0, x1):
    w, e = x0+1, x1-1
    b.box(w, e, 4, 4, 5, 10, 'spruce_planks'); b.shell(x0, x1, 4, 4, 4, 11, m.top); panes(b, m.glass, 2, 2, xs=(w+1, 9, 10), Z=(11,))
    # stairs along the back wall, railing round the opening
    for k in range(4): b.box(5+k, 5+k, 1, 1+k, 10, 10, 'spruce_planks'); b.put(5+k, 1+k, 10, 'spruce_stairs[facing=east]')
    b.box(5, 7, 4, 4, 10, 10, AIR); b.box(5, 7, 5, 5, 9, 9, 'spruce_fence'); b.put(4, 5, 10, 'spruce_fence')
    # day room
    for x, z in ((w+2, 8), (7, 7), (e-2, 8)): lamp(b, x, 3, z)         # not right in front of the seats at w: whoever climbs on a seat hits a lamp there
    for x in (9, 10): table(b, x, 8, m, ('north', 'south'), 'sit_in')
    b.put(10, 1, 5, 'barrel[facing=up]'); b.put(e, 1, 5, 'water_cauldron[level=3]'); b.put(e, 1, 6, 'barrel[facing=up]')
    for z in (7, 8): chair(b, w, z, 'west', m)
    b.put(w, 1, 6, 'note_block'); b.box(w, w, 1, 2, 10, 10, 'bookshelf'); b.box(e, e, 1, 2, 10, 10, 'bookshelf'); b.box(w+1, w+2, 1, 1, 7, 8, 'green_carpet')
    # dormitory: a bed and a locker for everyone, writing desk, wash stand
    panes(b, m.glass, 6, 6, xs=pick(l-3, (3, 5, 7, 9, 11), (2, 4, 6, 8, 10, 12)), Z=(4,)); panes(b, m.glass, 6, 6, xs=(3, 4, 7, 10, 11), Z=(11,)); panes(b, m.glass, 6, 6, zs=(6, 9), X=(x0, x1))
    for x in pick(l-3, (3, 5, 9, 11), (2, 4, 6, 10, 12)): bed(b, x, 6, 'north', 5)
    for x in pick(l-3, (4, 10), (3, 5, 11)): b.put(x, 5, 5, 'barrel[facing=up]'); b.put(x, 6, 5, 'barrel[facing=south]')
    x = pick(l-3, 7, 8); b.put(x, 5, 5, m.desk); chair(b, x, 6, 'south', m, y=5)
    b.box(10, e, 5, 5, 10, 10, 'barrel[facing=up]'); b.put(w, 5, 10, 'water_cauldron[level=3]'); b.box(w+1, e-1, 5, 5, 8, 8, 'gray_carpet')
    for x in (w+1, 7, e-1): b.box(x, x, 8, 8, 5, 10, m.top); lamp(b, x, 7, 8)
    # pent roof between the floors; the east side makes room for the outside stair at level 5
    for z in (3, 12): b.box(x0-1, x1+(l == 4), 4, 4, z, z, m.edge)
    for x in (x0-1, x1+1)[:2 if l == 4 else 1]: b.box(x, x, 4, 4, 4, 11, m.edge)

@hut('fundamentals/residencealt', 16, 16, 12)
def residencealt(b, l, m):
    """Quonset billet with bunks down both sides. One bed per level"""
    z1 = pick(l, 9, 10, 12, 13, 14); q = z1-1; quonset(b, 3, 13, 3, z1, m)
    b.pad(7, 9, 0, 2, m.pad); fdoor(b, 8, 3, m); sign(b, 9, 2, 2)
    b.hut(4, 4, 'citizen', 'east'); b.put(4, 1, 5, 'barrel[facing=up]'); b.put(12, 1, 4, 'crafting_table'); b.tag(8, 1, 5, 'stand_in')
    for x, z, f, lv in ((5, 7, 'west', 1), (11, 9, 'east', 3), (5, 10, 'west', 5)):
        if l >= lv:
            k = 4 if f == 'west' else 12; bunk(b, x, z, f, l > lv); b.put(k, 1, z+1, 'barrel[facing=up]')
            if l > lv: b.put(k, 2, z+1, f'barrel[facing={OPP[f]}]')
    if l == 1: b.put(12, 1, 7, m.desk); chair(b, 11, 7, 'west', m)
    else:
        stove(b, 12, 6, 'west', 5, 'cobblestone_wall' if l < 3 else 'stone_brick_wall'); b.put(12, 1, 5, 'barrel[facing=up]'); b.put(12, 1, 7, 'water_cauldron[level=3]')
        for z in (8, 9)[:pick(l, 1, 1, 1, 2)]: table(b, 8, z, m, ('east', 'west'), 'sit_in')
        b.put(14, 1, 5, 'barrel[facing=up]')
    if l >= 3:
        for x in (7, 9): b.box(x, x, 1, 2, q, q, 'bookshelf')
        b.put(8, 1, q, m.desk); chair(b, 8, q-1, 'north', m)
        b.box(6, 10, 4, 4, 1, 2, m.top); b.box(6, 10, 5, 5, 1, 1, m.edge); [b.box(x, x, 1, 3, 1, 1, m.post) for x in (6, 10)]; b.pad(6, 10, 1, 2, m.pad); lamp(b, 8, 3, 1)
    if l >= 4:
        b.box(6, 6, 1, 1, 5, q-2, 'green_carpet'); b.box(10, 10, 1, 1, 5, 8, 'green_carpet'); b.put(12, 1, 12, m.desk); b.put(12, 2, 12, 'potted_fern')
        b.pad(3, 13, 2, 2, m.pad); path_light(b, 4, 1); path_light(b, 12, 1); b.pad(0, 2, 6, 10, m.pad); table(b, 1, 8, m, ('north', 'south'), 'sit_out')
    if l >= 5: b.put(12, 1, 13, 'note_block'); b.pad(14, 15, 9, 12, m.pad); crates(b, 14, 10, 4); hedge(b, 1, 2, 3, 3); hedge(b, 14, 15, 3, 3)

# ================= FORESTER AND MINER =================
@hut('fundamentals/lumberjack', 16, 24, 12)
def lumberjack(b, l, m):
    z1 = pick(l, 10, 11, 12, 13, 14); q = z1-1; top = gable(b, 2, 10, 4, z1, m, 'z', lights=False)
    b.pad(5, 7, 0, 3, m.pad); fdoor(b, 6, 4, m); sign(b, 7, 2, 3)
    Row(b, 'W', 3, 9, 5, q, m).add('H@lumberjack C _ R3 _ R5', l); Row(b, 'E', 3, 9, 5, q, m).add('_ r2 _ R2 _ R4', l)
    for z in (7, q): b.box(3, 9, 4, 4, z, z, m.top); hang(b, 6, 3, z)              # roof ties carry the lamps
    b.tag(4, 1, 6, 'work'); b.tag(5, 1, 7, 'stand_in'); b.put(9, 1, 5, 'stonecutter[facing=west]' if l >= 3 else 'barrel[facing=up]')
    if l >= 2: b.box(6, 6, 1, 1, 8, 8 if l < 4 else 9, 'stripped_spruce_log[axis=z]')     # trunk on the saw bench
    b.put(5, 1, q, m.desk); chair(b, 6, q, 'east', m)
    if l in (1, 2, 4): b.put(4, 1, q, 'barrel[facing=up]')
    if l >= 3: stove(b, 7, q, 'north', top[7])
    # log deck, longer every level
    n = pick(l, 8, 10, 13, 16, 20); b.pad(12, 14, 4, n, m.pad)
    for z in range(5, n): b.box(12, 14, 1, 1, z, z, 'spruce_log[axis=x]' if z % 2 else 'stripped_spruce_log[axis=x]')
    for z in range(6, n-1): b.box(12, 14, 2, 2, z, z, 'spruce_log[axis=x]')
    if l >= 4:
        for z in range(8, n-3): b.put(13, 3, z, 'stripped_spruce_log[axis=x]')
        for z in (4, n): [b.box(x, x, 1, 3, z, z, 'spruce_fence') for x in (12, 14)]
    # nursery: potted seedlings stay the size they are, the mod never cuts trees inside a hut lot
    b.pad(2, 10, 17, 22, 'coarse_dirt'); b.put(11, 1, 17, 'composter'); lamp_post(b, 6, 19)
    for z in (18, 20, 22)[:pick(l, 1, 2, 2, 3)]:
        for x in (3, 5, 7, 9): b.put(x, 1, z, 'potted_spruce_sapling')
    if l >= 2: b.put(11, 1, 18, 'water_cauldron[level=3]'); b.put(11, 1, 15, 'spruce_log[axis=y]'); b.put(11, 2, 15, 'grindstone[face=floor,facing=west]')
    if l >= 3: fence_line(b, [(4, 16), (1, 16), (1, 23), (11, 23), (11, 21)]); lamp_post(b, 4, 1)
    if l >= 4: b.pad(2, 14, 1, 3, m.road); b.pad(5, 7, 0, 3, m.pad); hazard(b, 2, 4, 0); hazard(b, 8, 14, 0); lamp_post(b, 4, 1); lamp_post(b, 8, 1)
    if l >= 5: flood(b, 14, 22, 8, 'north')

@hut('fundamentals/miner', 16, 24, 14, f=6)
def miner(b, l, m):
    """hut in front, shaft behind. The shaft is the 7x7 the miner digs: ladder in the middle of its south side, cobblestone behind it"""
    z1 = pick(l, 8, 9, 10, 11, 11); flat(b, 1, 9, 3, z1, m, 4, lights=False)
    b.pad(4, 6, 0, 2, m.pad); fdoor(b, 5, 3, m); sign(b, 6, 2, 2); b.pad(2, 14, z1+1, 23, m.pad); door(b, 5, z1, 'south')
    Row(b, 'W', 2, 8, 4, z1-1, m).add('H@miner C b R3 B3 F4', l); Row(b, 'E', 2, 8, 4, z1-1, m).add('_ R _ R4 r5', l)
    b.put(8, 1, 4, m.desk); chair(b, 7, 4, 'west', m); b.tag(4, 1, 5, 'stand_in'); hang(b, 5, 4, 5)
    if l >= 3: lamp(b, 5, 4, z1-2); vent(b, 3, 6, 6); vent(b, 7, 6, 6)
    # shaft: lined walls, collar level with the floor, top rung flush with it so the miner steps on from the south
    X, Z = 8, 20; b.pad(4, 12, 13, 21, 'cobblestone' if l < 3 else 'smooth_stone')
    for y in range(-6, 0): b.shell(4, 12, y, y, 13, 21, 'cobblestone')
    b.box(5, 11, -5, 0, 14, 20, AIR); b.box(5, 11, -6, -6, 14, 20, SUB)            # the bottom layer keeps whatever is there, so an upgrade never plugs a dug mine
    for y in range(-6, 1): b.put(X, y, Z, 'ladder[facing=north]')
    for x in (X-1, X+1): b.box(x, x, -5, -1, Z, Z, 'cobblestone')      # walls on both sides of the ladder: beside a free one the miner slides off now and then and needs a minute
    b.put(X, 0, Z+1, 'cobblestone'); b.tag(X, 0, Z, 'ladder'); b.tag(X, 0, Z+1, 'cobble')
    fence = 'spruce_fence' if l < 3 else 'dark_oak_fence'; b.shell(4, 12, 1, 1, 13, 21, fence); b.put(X, 1, Z+1, AIR)     # rail all round, open only at the ladder
    for x, z in ((X-1, Z), (X+1, Z), (X-1, Z-1), (X, Z-1), (X+1, Z-1)): b.put(x, 0, z, 'cobblestone' if l < 3 else 'smooth_stone'); b.put(x, 1, z, fence)     # a manhole at the ladder: without it the miner oversteps the top rung and falls down his own shaft
    # head frame
    H = 5 if l == 1 else 6; T = H if l == 1 else H+2; wood = l < 3
    for x in (4, 12):
        for z in (13, 21): b.box(x, x, 1, H, z, z, m.post)
    for z in (13, 21): b.box(5, 11, H, H, z, z, 'spruce_log[axis=x]' if wood else m.post)
    for x in (4, 12): b.box(x, x, H, H, 14, 20, 'spruce_log[axis=z]' if wood else m.post)
    if l == 1: b.box(5, 11, H, H, 17, 17, 'spruce_log[axis=x]')
    else: b.shell(5, 11, H, H, 14, 20, m.top); b.shell(5, 11, H+1, H+1, 14, 20, m.roof); b.shell(6, 10, H+1, H+1, 15, 19, m.roof); b.box(6, 10, T, T, 15, 19, m.roof)
    b.box(8, 8, 3, T-1, 17, 17, 'chain[axis=y]'); lamp(b, 8, 2, 17)
    if l >= 3:                                                         # winding wheel, bigger from level 4
        r = 1 if l == 3 else 2; c = T+r+1
        for z in (16, 18): b.box(8, 8, T+1, c, z, z, 'polished_deepslate_wall')
        for i in range(-r, r+1):
            for j in range(-r, r+1):
                if max(abs(i), abs(j)) == r and abs(i)+abs(j) < 2*r: b.put(8+i, c+j, 17, 'yellow_concrete')
                elif i*j == 0: b.put(8+i, c+j, 17, 'polished_deepslate')
        if r == 1:
            for i, f in ((-1, 'east'), (1, 'west')): b.put(8+i, c+1, 17, f'polished_deepslate_stairs[facing={f}]'); b.put(8+i, c-1, 17, f'polished_deepslate_stairs[facing={f},half=top]')
    # spoil heap and forecourt
    if l >= 2: b.pad(11, 15, 3, 9, m.pad); pile(b, *pick(l, None, (12, 14, 4, 7, 'gravel', 1), (11, 15, 3, 9, 'cobblestone', 2), (11, 15, 3, 9, 'cobblestone', 2), (11, 15, 3, 9, 'cobblestone', 3)))
    lamp_post(b, 14, 22); lamp_post(b, 2, 22); lamp_post(b, 12, 10)     # yard and spoil heap
    if l >= 4:
        b.pad(0, 15, 1, 2, m.road); b.pad(4, 6, 0, 2, m.pad); lamp_post(b, 10, 1); hazard(b, 0, 3, 0); hazard(b, 7, 15, 0); hazard(b, 3, 13, 12); hazard(b, 3, 13, 22); b.put(8, 0, 22, m.pad)
        for z in range(13, 22): [b.put(x, 0, z, 'yellow_concrete' if z % 2 else 'black_concrete') for x in (3, 13)]
    if l >= 5: flood(b, 14, 11, 8, 'south'); pile(b, 0, 1, 12, 17, 'gravel', 1); crates(b, 0, 19, 4)

# ================= TOWN HALL =================
@hut('fundamentals/townhall', 32, 32, 34)
def townhall(b, l, m):
    """command post, permanent headquarters, second storey, control tower. The centre line runs between x=15 and x=16"""
    b.pad(14, 17, 0, 15, m.pad); (command_post if l <= 2 else headquarters)(b, l, m)
    b.hut(16, 20, 'townhall', 'north'); b.put(15, 1, 20, 'cartography_table'); b.put(14, 1, 20, m.desk); b.put(17, 1, 20, m.desk)
    for x in (14, 17): chair(b, x, 21, 'south', m)
    if l >= 2: rack(b, 22, 26)                                         # same spot in every later level

def command_post(b, l, m):
    x0, x1, z0 = (10, 21, 16) if l == 1 else (6, 25, 15); w, e = x0+1, x1-1; top = gable(b, x0, x1, z0, 27, m, win=False, lights=False); fdoor(b, 15, z0, m, n=2); sign(b, 17, 2, z0-1)
    panes(b, m.glass, 2, 2, xs=pick(l, (12, 19), (8, 9, 11, 12, 19, 20, 22, 23)), Z=(z0,)); panes(b, m.glass, 2, 2, zs=pick(l, (19, 20, 23, 24), (22, 23, 24)), X=(x0,)); panes(b, m.glass, 2, 2, zs=pick(l, (19, 20, 23, 24), (17, 19, 20, 24)), X=(x1,)); panes(b, m.glass, 2, 2, xs=pick(l, (12, 13, 18, 19), (8, 9, 22, 23)), Z=(27,))
    for x in pick(l, (13, 18), (9, 14, 17, 22)): b.box(x, x, 4, 4, z0+1, 26, m.top); lamp(b, x, 3, 18); lamp(b, x, 3, 23)     # roof ties carry the lamps
    # signals bench on the back wall
    for x in range(14, 18): b.put(x, 1, 26, m.desk)
    for x in (14, 17): b.put(x, 2, 26, 'smoker[facing=north]')
    for x in (15, 16): chair(b, x, 25, 'north', m)
    b.put(e, 1, 26, 'barrel[facing=up]'); b.put(20, 1, 26, 'barrel[facing=up]'); stove(b, e, 22 if l == 1 else 23, 'west', top[22 if l == 1 else 23], 'cobblestone_wall')
    if l == 1:
        for z in (18, 19): chair(b, w, z, 'west', m); chair(b, e, z, 'east', m)
        b.put(w, 1, 26, 'barrel[facing=up]'); b.put(w, 2, 26, 'barrel[facing=up]'); b.put(w, 1, 25, 'crafting_table'); b.box(15, 16, 1, 1, 18, 18, 'green_carpet')
        flagpole(b, 10, 5, 9, False)
    else:
        wallmap(b, 13, 3, 27, ('gggwww', 'wggrgw')); b.box(15, 16, 1, 1, 17, 18, 'green_carpet')
        for x in (12, 19): b.box(x, x, 1, 3, 23, 26, m.wall); b.box(x, x, 1, 3, 22, 22, m.rib)     # back rooms: reading room west, stores east
        b.box(w, w, 2, 3, 17, 20, 'white_concrete'); b.put(w+1, 1, 21, 'lectern[facing=north]')
        for x in (9, 11): [chair(b, x, z, 'east', m) for z in (17, 18, 19, 20)]
        b.box(w, w, 1, 2, 25, 26, 'bookshelf'); table(b, 9, 25, m, ('east', 'west'), 'sit_in'); b.put(11, 1, 26, 'barrel[facing=up]')
        for z in (17, 20): b.put(e, 1, z, m.desk); chair(b, e-1, z, 'west', m); b.box(e, e, 1, 2, z+1, z+1, 'bookshelf')
        b.put(e, 2, 26, 'barrel[facing=up]'); b.put(e, 1, 25, 'crafting_table')
        for x in (13, 18): b.box(x, x, 1, 3, 13, 13, m.post)
        b.box(12, 19, 4, 4, 13, 14, m.top); b.put(28, 0, 24, 'stone_bricks'); mast(b, 28, 24, 1, 7); flagpole(b, 11, 5, 12)
        for x in (10, 11, 12, 19, 20, 21): b.put(x, 1, 9, 'mud_bricks'); b.put(x, 2, 9, 'mud_brick_slab')     # sandbags beside the path
    for x in (13, 18):
        for z in (3, 12 if l == 1 else 11): lamp_post(b, x, z)
    for x in (12, 19): b.tag(x, 1, 7, 'stand_out'); b.tag(x, 1, 19, 'stand_in')

def headquarters(b, l, m):
    flat(b, 3, 28, 11, 27, m, 4, win=False, lights=False); Q = 'stone_bricks'
    for x in (10, 21): b.box(x, x, 1, 4, 11, 11, m.rib); b.box(x, x, 1, 4, 27, 27, m.rib)
    panes(b, m.glass, 2, 3, xs=(5, 6, 7, 8, 12, 19, 23, 24, 25, 26), Z=(11,)); panes(b, m.glass, 2, 3, xs=(5, 7, 8, 25, 26), Z=(27,)); panes(b, m.glass, 2, 3, zs=(13, 14, 17, 18, 24, 25), X=(3, 28))
    fdoor(b, 15, 11, m, n=2); sign(b, 17, 2, 10); door(b, 19, 27, 'south'); b.box(18, 20, 4, 4, 28, 28, m.top); lamp(b, 20, 3, 28); lamp_post(b, 11, 30)
    for x in (10, 21): b.box(x, x, 1, 4, 12, 26, Q); b.box(x, x, 1, 3, 17, 18, AIR); b.box(x, x, 1, 2, 24, 24, AIR)     # hall in the middle, a wing on either side
    b.box(4, 9, 1, 4, 21, 21, Q); b.box(22, 27, 1, 4, 21, 21, Q)
    # middle of the back wall: map room at level 3, stairwell from level 4
    b.box(13, 18, 1, 4, 22, 26, Q); b.box(14, 17, 1, 4, 23, 26, AIR); b.box(13, 13, 1, 2, 24, 25, AIR); wallmap(b, 13, 4, 22, ('wwggww', 'wgggrw', 'wwgyww'))
    if l == 3:
        b.box(14, 17, 1, 3, 26, 26, 'bookshelf'); b.box(17, 17, 1, 2, 23, 24, 'bookshelf'); b.put(15, 1, 23, m.desk); b.put(14, 1, 23, 'lectern[facing=south]'); lamp(b, 15, 4, 24)
        b.box(14, 17, 5, 5, 13, 18, 'glass'); b.shell(13, 18, 6, 6, 12, 19, m.top)       # skylight over the hall, later the second storey. No slabs: the old ridge is still there while the builder is sent down (rule 14)
    # entrance hall and command desk
    b.pad(14, 17, 12, 19, 'smooth_stone'); b.box(15, 16, 1, 1, 12, 18, 'green_carpet')
    for x in (13, 18): b.put(x, 1, 20, m.desk); b.put(x, 2, 20, 'potted_fern')
    for z in (13, 14, 15): chair(b, 11, z, 'west', m); chair(b, 20, z, 'east', m)
    # west wing: briefing room, archive
    b.box(5, 8, 2, 3, 21, 21, 'white_concrete'); b.put(4, 1, 20, 'lectern[facing=north]')
    for z in (13, 15, 17): [chair(b, x, z, 'north', m) for x in (5, 6, 7, 8)]
    for z in (22, 23, 26): b.box(4, 4, 1, 3, z, z, 'bookshelf')
    b.box(5, 6, 1, 1, 26, 26, 'bookshelf'); b.box(9, 9, 1, 2, 26, 26, 'bookshelf'); table(b, 7, 24, m, ('east', 'west'), 'sit_in')
    # east wing: offices, stores
    for z in (13, 16, 19): b.put(27, 1, z, m.desk); b.put(27, 1, z+1, m.desk if z == 16 else 'barrel[facing=up]'); chair(b, 26, z, 'west', m)
    b.box(22, 22, 1, 2, 12, 14, 'bookshelf'); b.put(22, 1, 15, 'barrel[facing=up]'); b.box(23, 25, 1, 1, 15, 18, 'gray_carpet')         # no carpet beside the shelf: the mod sends people from it up two blocks
    rack(b, 25, 26); b.put(27, 1, 22, 'crafting_table'); [b.put(x, 1, z, 'barrel[facing=up]') for x, z in ((24, 26), (27, 26), (26, 22))]
    if l >= 4: rack(b, 27, 23, 'south'); b.put(27, 1, 25, 'barrel[facing=up]')
    for x, z in ((7, 13), (7, 17), (7, 24), (13, 14), (18, 14), (15, 21), (12, 24), (19, 24), (24, 13), (24, 18), (24, 24)): lamp(b, x, 4, z)
    if l == 3: [b.put(x, 5, z, 'spruce_planks') for x, z in ((15, 21), (12, 24), (19, 24))]     # these hang from the upper floor later on (rule 15)
    # portico, flag, car park
    b.pad(10, 21, 7, 10, m.pad); b.box(10, 21, 5, 5, 7, 10, m.top); b.box(10, 21, 6, 6, 7, 7, m.edge); [b.box(x, x, 6, 6, 8, 10, m.edge) for x in (10, 21)]
    for x in (11, 14, 17, 20): b.box(x, x, 1, 4, 8, 8, m.rib)
    lamp(b, 12, 4, 9); lamp(b, 19, 4, 9); path_light(b, 13, 2); path_light(b, 18, 2); path_light(b, 1, 5); path_light(b, 29, 5); b.pad(9, 13, 3, 7, m.pad); flagpole(b, 11, 5, pick(l, 14, 14, 14, 22))
    b.pad(2, 6, 3, 7, m.pad); b.put(4, 1, 5, Q); b.box(4, 4, 2, 3, 5, 5, 'polished_andesite'); b.put(4, 4, 5, 'polished_andesite_slab'); chair(b, 2, 5, 'west', m, 'sit_out'); chair(b, 6, 5, 'east', m, 'sit_out')     # memorial stone with two benches
    b.pad(20, 28, 0, 5, m.road); b.pad(22, 26, 6, 7, m.pad); [b.box(x, x, 0, 0, 0, 5, 'white_concrete') for x in (20, 24, 28)]
    for x in (5, 26): [vent(b, x, 6, z) for z in (14, 20)]
    mast(b, 27, 24, 6, 5)
    for x in (12, 19): b.tag(x, 1, 6, 'stand_out'); b.tag(x, 1, 18, 'stand_in')
    if l >= 4: second_storey(b, l, m); jeep(b, 21, 0); flood(b, 1, 10, 9, 'north'); flood(b, 30, 10, 9, 'north'); hedge(b, 4, 9, 10, 10); hedge(b, 22, 27, 10, 10); [hedge(b, x, x, z, z) for x in (2, 6) for z in (3, 7)]
    if l >= 5: control_tower(b, m); jeep(b, 25, 0); crates(b, 25, 29, 5); [b.put(x, 0, z, 'glowstone') for x in (9, 13) for z in (3, 7)]

RING = [(14, 26), (15, 26), (16, 26), (17, 26), (17, 25), (17, 24), (17, 23), (16, 23), (15, 23), (14, 23), (14, 24), (14, 25)]     # stairwell cells round the 2x2 pillar
def flight(b, a, n, y):
    """n cells of winding stair after ring cell a, starting with feet at height y; the corners are landings"""
    for i in range(a+1, a+n+1):
        x, z = RING[i % 12]; f = ('east', 'north', 'west', 'south')[(i % 12)//3]
        if i % 3 == 0: b.put(x, y-1, z, 'stone_bricks'); b.put(x, max(y-2, 0), z, 'stone_bricks')
        else: b.put(x, y, z, f'stone_brick_stairs[facing={f}]'); b.put(x, y-1, z, 'stone_bricks'); y += 1
def second_storey(b, l, m):
    b.oy = 5; flat(b, 7, 24, 14, 27, m, 5, base=m.wall, win=False, lights=False, floor='spruce_planks'); b.oy = 0; b.shell(7, 24, 5, 5, 14, 27, m.top); Q = 'stone_bricks'
    panes(b, m.glass, 7, 8, xs=(9, 10, 21, 22), Z=(14, 27)); panes(b, m.glass, 7, 8, xs=(15, 16), Z=(27,)); panes(b, m.glass, 3, 3, xs=(15, 16), Z=(27,)); panes(b, m.glass, 7, 8, zs=(17, 18, 23, 24), X=(7,)); panes(b, m.glass, 7, 8, zs=(17, 19, 23, 24), X=(24,))
    # HQ sign board
    b.box(11, 20, 6, 12, 13, 13, m.top); b.box(12, 19, 7, 11, 13, 13, 'green_terracotta'); walltext(b, 'H', 19, 7, 13)
    for r, s in enumerate(('0110', '1001', '1001', '1010', '0101')): [b.put(15-c, 11-r, 13, 'white_concrete') for c in range(4) if s[c] == '1']
    # stairwell from the ground floor
    b.box(13, 18, 6, 10, 22, 26, Q); b.box(14, 17, 5, 10, 23, 26, AIR); b.box(15, 16, 1, 10, 24, 25, 'white_concrete')
    for x, z in RING[8:]+RING[:2]: b.put(x, 5, z, 'smooth_stone')
    for x, z, y in ((16, 26, 1), (17, 26, 1), (17, 25, 2), (17, 24, 3), (17, 23, 3), (16, 23, 4)): b.box(x, x, 1, y, z, z, Q)
    flight(b, 0, 7, 1); b.box(14, 15, 6, 7, 22, 22, AIR); [b.put(x, y, z, 'glowstone') for x, y, z in ((15, 3, 24), (16, 4, 25), (15, 8, 24), (16, 9, 25))]
    if l == 4: b.put(15, 6, 26, 'dark_oak_fence')
    # war room in front of the stairs
    for x in (12, 19): b.box(x, x, 6, 10, 15, 21, Q); b.box(x, x, 6, 8, 19, 20, AIR)
    wallmap(b, 13, 9, 14, ('wggggw', 'wgyrgw', 'wwggww'))
    b.box(14, 17, 6, 6, 17, 18, m.desk); b.box(14, 17, 7, 7, 17, 18, 'green_carpet'); b.put(15, 7, 17, 'light_blue_carpet'); b.put(16, 7, 18, 'light_blue_carpet')
    for x in range(14, 18): chair(b, x, 16, 'north', m, y=6); chair(b, x, 19, 'south', m, y=6)
    # west: commander's office, quarters behind it with a bed for the player
    b.box(8, 12, 6, 10, 21, 21, Q); b.box(10, 10, 6, 7, 21, 21, AIR); b.box(8, 8, 6, 8, 19, 20, 'bookshelf'); b.put(8, 6, 15, 'barrel[facing=up]'); b.put(11, 6, 15, 'lectern[facing=south]')
    b.put(9, 6, 17, m.desk); b.put(10, 6, 17, m.desk); b.put(9, 7, 17, 'potted_fern'); chair(b, 10, 16, 'north', m, y=6); chair(b, 9, 19, 'south', m, y=6); chair(b, 10, 19, 'south', m, y=6)
    bed(b, 9, 26, 'west', 6); b.put(8, 6, 25, 'barrel[facing=up]'); b.put(12, 6, 26, 'barrel[facing=up]'); b.put(12, 7, 26, 'barrel[facing=west]'); b.put(12, 6, 24, m.desk); chair(b, 11, 24, 'west', m, y=6); b.put(12, 6, 22, 'water_cauldron[level=3]'); b.box(9, 10, 6, 6, 23, 24, 'green_carpet')
    # east: signals room, tea kitchen behind it
    for z in (15, 17, 19): b.put(23, 6, z, m.desk); chair(b, 22, z, 'west', m, y=6); b.put(23, 6, z+1, 'polished_deepslate'); b.put(23, 7, z+1, 'blast_furnace[facing=west]')
    b.box(20, 20, 6, 7, 15, 16, 'bookshelf'); b.box(19, 23, 6, 10, 21, 21, Q); b.box(21, 21, 6, 7, 21, 21, AIR)
    for x, q in zip(range(20, 24), ('crafting_table', 'furnace[facing=north]', 'water_cauldron[level=3]', 'barrel[facing=up]')): b.put(x, 6, 26, q)
    b.put(21, 6, 24, m.desk); chair(b, 20, 24, 'west', m, y=6); chair(b, 22, 24, 'east', m, y=6); b.put(23, 6, 22, 'barrel[facing=up]')
    for x, z in ((10, 18), (14, 18), (17, 18), (21, 18), (10, 24), (21, 24)): b.put(x, 11, z, 'glowstone')

def control_tower(b, m):
    W, R, D = 'white_concrete', 'red_concrete', 'polished_deepslate'
    b.box(13, 18, 11, 20, 22, 27, W); [b.shell(13, 18, y, y+1, 22, 27, R) for y in (14, 18)]; b.box(12, 19, 20, 20, 21, 28, D); b.box(14, 17, 11, 20, 23, 26, AIR); b.box(15, 16, 1, 20, 24, 25, W)
    panes(b, m.glass, 12, 13, xs=(15, 16), zs=(24, 25), X=(18,), Z=(27,)); panes(b, m.glass, 16, 17, xs=(15, 16), zs=(24, 25), X=(13,), Z=(22,))     # windows follow the stairs
    b.box(15, 16, 7, 8, 27, 27, m.wall); b.box(15, 16, 10, 10, 27, 27, m.glass)
    b.box(14, 14, 6, 6, 25, 26, 'stone_bricks'); b.box(15, 15, 6, 7, 26, 26, 'stone_bricks'); flight(b, 9, 18, 6)
    [b.put(x, y, z, 'glowstone') for x, y, z in ((15, 3, 24), (16, 4, 25), (15, 8, 24), (16, 9, 25), (15, 13, 25), (16, 14, 24), (15, 18, 24), (16, 18, 25))]
    # glass cab, the stairs go on up into it
    b.box(11, 20, 21, 21, 20, 29, D); b.box(12, 19, 21, 21, 21, 28, 'gray_concrete'); b.shell(11, 20, 22, 22, 20, 29, W); b.shell(11, 20, 23, 25, 20, 29, 'light_blue_stained_glass'); b.box(10, 21, 26, 26, 19, 30, D)
    for x in (11, 20): [b.box(x, x, 22, 25, z, z, D) for z in (20, 29)]
    b.box(17, 17, 21, 21, 23, 25, AIR); b.put(16, 21, 23, AIR); flight(b, 3, 5, 18)
    for x in range(12, 20): b.put(x, 22, 21, 'lectern[facing=south]' if x in (15, 16) else 'polished_deepslate_stairs[facing=north,half=top]')
    for z in range(22, 27): b.put(12, 22, z, 'polished_deepslate_stairs[facing=west,half=top]'); b.put(19, 22, z, 'polished_deepslate_stairs[facing=east,half=top]')
    for x in (13, 15, 18): chair(b, x, 22, 'south', m, y=22)
    chair(b, 13, 25, 'east', m, y=22); b.box(15, 15, 22, 22, 24, 25, m.desk); b.put(15, 23, 24, 'light_blue_carpet'); b.put(15, 23, 25, 'green_carpet')
    for x in (12, 13, 18, 19): b.put(x, 22, 28, 'barrel[facing=up]' if x in (12, 19) else 'bookshelf')
    for x, z in ((13, 22), (18, 22), (13, 27), (18, 27), (10, 19), (21, 19), (10, 30), (21, 30)): b.put(x, 26, z, 'glowstone')
    radar(b, 12, 19, 27, 23); mast(b, 19, 28, 27, 5); mast(b, 12, 28, 27, 3)
def radar(b, x0, x1, y, z):
    """curved radar panel on a short mast; every column shares a face with the next one"""
    b.box((x0+x1)//2, (x0+x1+1)//2, y, y+2, z+1, z+1, 'polished_deepslate')
    for x in range(x0, x1+1):
        e = min(x-x0, x1-x)
        for q in range(3) if e else (1,):
            for dz in ((-1,) if e < 2 else (-1, 0) if e == 2 else (0,)): b.put(x, y+1+q, z+dz, 'red_concrete' if q == 1 and e % 2 == 0 else 'white_concrete')

# ================= MESS HALL, CLUB, HOSPITAL =================
@hut('fundamentals/cook', 24, 24, 12)
def cook(b, l, m):
    """mess hall: guests come in at the front, the kitchen line runs along the back wall"""
    x0, x1 = 7-l, 16+l; w, e = x0+1, x1-1; gable(b, x0, x1, 4, 17, m, win=False, lights=False)
    b.pad(10, 13, 0, 3, m.pad); fdoor(b, 11, 4, m, n=2); sign(b, 13, 2, 3); b.pad(w, e, 13, 16, 'smooth_stone')
    pair = lambda *d: [x for k in d for x in (11-k, 12+k) if w <= x <= e]      # columns mirrored about the door
    panes(b, m.glass, 2, 2, xs=pair(3, 4, 6, 7), Z=(4,)); panes(b, m.glass, 2, 2, zs=(6, 7, 10, 11, 14), X=(x0, x1)); panes(b, m.glass, 2, 2, xs=(9, 10, 13, 14), Z=(17,))
    for x in pair(2, *pick(l, (), (), (6,))): b.box(x, x, 4, 4, 5, 16, m.top); hang(b, x, 3, 8); hang(b, x, 3, 14)     # roof ties carry the lamps
    # kitchen
    b.hut(12, 16, 'cook', 'north')
    for x in (11, 13, 10, 14, 9)[:l]: b.put(x, 1, 16, 'furnace[facing=north]')
    for x in (15, 7, 17, 5)[:l]: rack(b, x, 16)
    if l >= 5: rack(b, 15, 16, y=2); rack(b, 7, 16, y=2)
    b.box(x0+3, x1-3, 1, 1, 13, 13, 'smooth_stone_slab[type=top]'); b.box(11, 12, 1, 1, 13, 13, AIR)      # serving counter with a gap for the staff
    for x in (10, 13): b.tag(x, 1, 14, 'work')
    if l >= 2: b.put(8, 1, 14, 'crafting_table'); b.put(w, 1, 13, 'barrel[facing=up]')
    if l >= 3: b.put(15, 1, 14, 'water_cauldron[level=3]'); b.put(16, 1, 14, 'barrel[facing=up]'); b.box(9, 14, 3, 3, 16, 16, 'smooth_stone_slab[type=top]'); b.put(8, 2, 13, 'cake'); b.put(15, 2, 13, 'potted_fern')
    # two more table bays every level
    for x in (9, 14, 8, 15, 7, 16, 6, 17, 5, 18)[:2*l]: [table(b, x, z, m, ('north', 'south')) for z in (6, 10)]
    if l >= 3: b.put(e, 1, 5, 'barrel[facing=up]'); b.put(w, 1, 5, 'water_cauldron[level=3]')
    if l >= 4: b.box(11, 12, 1, 1, 5, 12, 'green_carpet')
    for x in pick(l, (11,), (11,), (8, 15)): chimney(b, x, 14, 6, pick(l, 8, 8, 9))
    # terrace, pantry, delivery yard
    if l in (2, 3): lamp_post(b, 9, 1); lamp_post(b, 14, 1)
    if l >= 4: b.pad(2, 21, 0, 3, m.pad); b.box(9, 14, 4, 4, 1, 2, m.top); [b.box(x, x, 1, 3, 1, 1, m.post) for x in (9, 14)]; lamp(b, 10, 3, 2); lamp(b, 13, 3, 2)
    if l >= 3:
        for x in pick(l, (), (), (5, 18), (5, 18), (3, 6, 17, 20)): b.pad(x-1, x+1, 0, 2, m.pad); table(b, x, 1, m, ('east', 'west'), 'sit_out')
    if l >= 4:
        flat(b, 15, 21, 17, 22, m, 3, win=False, lights=False); door(b, 19, 17, 'south'); lamp(b, 18, 3, 20); b.box(21, 21, 2, 2, 18, 19, m.glass)
        b.box(16, 17, 1, 2, 21, 21, 'barrel[facing=up]'); b.put(18, 1, 21, 'barrel[facing=up]'); b.box(20, 20, 1, 2, 20, 21, 'hay_block'); b.put(16, 1, 19, 'water_cauldron[level=3]'); b.put(16, 1, 20, 'barrel[facing=up]')
    if l >= 5: hedge(b, 1, 1, 3, 3); hedge(b, 22, 22, 3, 3); b.pad(2, 13, 18, 23, m.road); hazard(b, 2, 13, 18); door(b, 4, 17); crates(b, 11, 21, 5, 1); crates(b, 3, 21, 4); flood(b, 1, 20, 8, 'north')

@hut('fundamentals/tavern', 24, 24, 14, levels=3)
def tavern(b, l, m):
    """off-duty club: long bar on the west side, tables, and a guest wing with two rooms of two beds"""
    if l == 3: m = M(4)
    z1 = pick(l, 14, 17, 20); n = pick(l, 11, 12, 13); D = m.desk
    quonset(b, 2, 14, 4, z1, m, 4, 4); b.pad(6, 10, 0, 3, m.pad); fdoor(b, 8, 4, m); sign(b, 9, 2, 3)
    # bar: kegs and shelves behind, stools in front, standing room for the staff in between
    b.hut(3, 6, 'tavern', 'east'); b.box(5, 5, 1, 1, 6, n, D); b.put(5, 2, n, 'lantern'); b.put(3, 1, n+1, 'crafting_table')
    for z in range(7, n+1): b.put(3, 1, z, 'barrel[facing=east]' if z % 2 else 'barrel[facing=up]')
    for z in (8, 9, 12, 13): b.put(3, 2, z, 'barrel[facing=east]') if z <= n else None
    for z in (8, 10): b.tag(4, 1, z, 'work')
    for z in range(7, n+1, 2): chair(b, 6, z, 'east', m, 'sit')
    if l == 2: chair(b, 6, 12, 'east', m, 'sit')                        # a 16th visitor seat
    # tables, bookcase or pool table and stage at the far end
    for z in pick(l, (7, 12), (7, 13)): table(b, 10, z, m, ('north', 'south', 'east', 'west'))
    if l >= 2: table(b, 10, 16 if l == 2 else 17, m, ('east', 'west')); b.put(13, 1, 5, 'note_block'); b.put(12, 1, 5, 'bookshelf'); b.put(3, 1, 7, 'water_cauldron[level=3]')
    if l < 3: b.box(12, 13, 1, 1, z1-1, z1-1, 'bookshelf')
    else:
        b.put(5, 2, 6, 'potted_fern'); b.box(6, 7, 1, 1, 15, 17, D); b.box(6, 7, 2, 2, 15, 17, 'green_carpet'); b.box(3, 3, 1, 2, 17, 17, 'bookshelf'); b.box(3, 3, 1, 2, 19, 19, 'bookshelf'); chair(b, 3, 18, 'west', m, 'sit'); b.box(5, 9, 1, 1, 19, 19, 'spruce_planks'); b.put(7, 2, 19, 'jukebox')
        b.put(13, 1, 18, D); [chair(b, 13, z, back, m, 'sit') for z, back in ((17, 'north'), (19, 'south'))]
    if l >= 2:                                                         # painted mug over the door
        b.box(7, 10, 4, 6, 4, 4, 'yellow_concrete'); b.box(7, 10, 7, 7, 4, 4, 'white_concrete')
        for x, y in ((6, 6), (5, 5), (6, 4)): b.put(x, y, 4, 'yellow_concrete')
    # guest wing: corridor in the middle, a room on either side
    flat(b, 15, 22, 6, 16, m, 4, win=False, lights=False); b.box(14, 15, 1, 2, 11, 11, AIR); b.box(14, 15, 3, 3, 11, 11, m.top); [b.put(14, 2, z, m.wall) for z in (6, 10, 14)]
    panes(b, m.glass, 2, 3, xs=(18, 19), Z=(6, 16)); panes(b, m.glass, 2, 3, zs=(8, 11, 14), X=(22,)); hang(b, 18, 4, 11); b.put(21, 1, 11, D)
    for z, h, s, d in ((8, 'north', -1, 17), (14, 'south', 1, 20)):    # one room is the other one turned round, so their doors do not face each other (rule 18)
        b.box(16, 21, 1, 4, z-2*s, z-2*s, m.wall); door(b, d, z-2*s, h); hang(b, 18, 4, z)
        for x in (16, 21): bed(b, x, z, h)
        for x in (17, 20): b.put(x, 1, z+s, 'barrel[facing=up]')
        b.put(d-2*s, 1, z+s, D); chair(b, d-2*s, z, OPP[h], m, None); b.box(d, d, 1, 1, min(z, z-s), max(z, z-s), 'green_carpet')
    # outside
    lamp_post(b, 5, 1); lamp_post(b, 11, 1)
    if l >= 2: b.pad(15, 21, 2, 5, m.pad); table(b, 18, 3, m, ('east', 'west'), 'sit_out')
    if l >= 3:
        b.pad(2, 21, 0, 3, m.pad); lamp_post(b, 5, 1); lamp_post(b, 11, 1); [b.box(x, x, 1, 3, 1, 1, 'dark_oak_fence') for x in (15, 21)]
        b.box(15, 21, 4, 4, 1, 5, m.edge); b.box(15, 21, 4, 4, 1, 1, m.top); lamp(b, 18, 3, 1); vent(b, 17, 6, 9); vent(b, 20, 6, 13); b.pad(3, 13, 21, 22, m.pad); crates(b, 6, 21, 5); b.box(9, 10, 1, 1, 21, 21, 'barrel[facing=south]'); lamp_post(b, 13, 22)

@hut('fundamentals/hospital', 24, 24, 14)
def hospital(b, l, m):
    """white field hospital: reception inside the door, a ward along each side wall, treatment island down the middle"""
    z1 = pick(l, 12, 14, 16, 18, 20); G, W = 'green_concrete', 'white_concrete'
    flat(b, 5, 18, 5, z1, m, 4, wall=W, base=G, floor='smooth_stone', win=False, lights=False); b.pad(9, 14, 0, 4, m.pad); fdoor(b, 11, 5, m, n=2); sign(b, 13, 2, 4)
    panes(b, m.glass, 2, 3, xs=(7, 8, 15, 16), Z=(5, z1)); panes(b, m.glass, 2, 3, xs=(11, 12), Z=(z1,)); panes(b, m.glass, 2, 3, zs=range(8, z1-1, 2), X=(5, 18))
    for x in (9, 14): b.pad(x, x, 6, z1-1, G)                          # floor lines to the wards
    b.hut(11, 9, 'hospital', 'north'); b.put(12, 1, 9, m.desk); b.put(11, 1, 10, 'crafting_table'); b.put(12, 1, 10, f'{RACK}[facing=south]')
    for z in (6, 7): chair(b, 6, z, 'west', m); chair(b, 17, z, 'east', m)
    for z in range(9, 9+2*l, 2): bed(b, 7, z, 'west', col='white'); bed(b, 16, z, 'east', col='white'); b.put(6, 1, z+1, 'barrel[facing=up]'); b.put(17, 1, z+1, 'barrel[facing=up]')     # two beds and lockers more every level
    # treatment island and cabinets
    if l >= 2: rack(b, 11, 12)
    if l >= 3: b.put(12, 2, 9, 'potted_fern'); b.put(11, 1, 14, 'water_cauldron[level=3]'); b.put(12, 1, 14, 'polished_andesite'); [b.put(x, 1, z1-1, 'barrel[facing=up]') for x in (10, 13)]; b.box(11, 12, 1, 1, z1-1, z1-1, 'smooth_stone_slab[type=top]')
    if l >= 4: b.put(12, 2, 14, 'brewing_stand'); b.box(11, 12, 1, 2, 16, 16, 'bookshelf')
    for z in range(7, z1, 4):
        for x in (9, 14):
            if l < 4: hang(b, x, 4, z)
            else: b.put(x, 5, z, PLATE); b.put(x, 5, z-1, 'glowstone')  # beside the place of the old lamp (rule 15)
    # canopy, road and ambulance
    if l <= 2: lamp_post(b, 8, 2); lamp_post(b, 15, 2)
    else: b.box(8, 15, 4, 4, 1, 4, m.top); [b.box(x, x, 1, 3, 1, 1, m.rib) for x in (8, 15)]; lamp(b, 10, 3, 2); lamp(b, 13, 3, 2)
    if l >= 4: b.pad(0, 23, 1, 3, m.road); b.pad(9, 14, 0, 4, m.pad); [b.put(x, 0, 2, W) for x in (1, 2, 5, 6, 17, 18, 21, 22)]; b.pad(20, 23, 4, 11, m.road); ambulance(b, 20, 4); lamp_post(b, 23, 7)
    if l >= 5: helipad(b, m, z1)
    b.box(9, 14, 5, 9, 5, 5, G); b.box(10, 13, 7, 7, 5, 5, W); b.box(11, 12, 6, 8, 5, 5, W)     # white cross on green over the door
def ambulance(b, x, z):
    """3 wide, 7 long, nose to the road, own simple design; white cross on green on the roof"""
    W, G, D = 'white_concrete', 'green_concrete', 'polished_deepslate'
    b.box(x+1, x+1, 1, 1, z, z+6, D)
    for s in (0, 2): [b.put(x+s, 1, z+q, 'black_concrete' if q in (1, 5) else D+'_slab[type=top]') for q in range(7)]
    b.box(x, x+2, 2, 2, z, z+6, W); b.box(x, x+2, 3, 3, z+1, z+1, 'gray_stained_glass'); b.box(x, x+2, 3, 3, z+2, z+6, W); b.box(x, x+2, 4, 4, z+3, z+6, W)
    b.box(x, x+2, 5, 5, z+4, z+6, G); b.box(x, x+2, 5, 5, z+5, z+5, W); b.box(x+1, x+1, 5, 5, z+4, z+6, W)
def helipad(b, m, z1):
    """marked landing pad on the roof with a rail nobody can step over and a ladder up the east side"""
    W = 'white_concrete'; b.shell(5, 18, 6, 6, 5, z1, 'polished_deepslate_wall')
    b.box(7, 16, 5, 5, 8, 17, 'gray_concrete'); b.shell(7, 16, 5, 5, 8, 17, 'yellow_concrete'); [b.put(x, 5, z, 'glowstone') for x in (7, 16) for z in (8, 17)]
    b.box(9, 9, 5, 5, 10, 15, W); b.box(14, 14, 5, 5, 10, 15, W); b.box(9, 14, 5, 5, 12, 13, W)
    jumpladder(b, 19, 19, 5, 'east'); b.pad(19, 21, 18, 20, m.pad); b.put(18, 6, 19, AIR)
