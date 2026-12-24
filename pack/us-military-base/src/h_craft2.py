from shapes import *
REG = []
def hut(path, w, d, h, levels=5, f=1):
    def deco(fn): REG.append((path, w, d, h, levels, f, fn)); return fn
    return deco
def pick(l, *v): return v[min(l, len(v))-1]

# ---------- helpers for this module
BARREL = 'barrel[facing=up]'
def front(b, l, m, x0, x1, z1, c0, c1):
    """walk to the door in columns c0..c1; from level 4 the whole front is paved up to a hazard line at the road"""
    if l >= 4: b.pad(x0, x1, 0, z1, m.road); hazard(b, x0, x1, 0)
    b.pad(c0, c1, 0, z1, m.pad)
def posts(b, xs, zs, h, q, y=1):
    for x in xs:
        for z in zs: b.box(x, x, y, h, z, z, q)
def porch(b, x0, x1, z, m):
    """roofed landing in front of a door in the wall at z"""
    posts(b, (x0, x1), (z-2,), 3, m.post); b.box(x0, x1, 4, 4, z-2, z-1, m.top); b.put((x0+x1)//2, 3, z-2, 'lantern[hanging=true]')
def sdoor(b, x, z, m):
    """framed door in an east wall"""
    posts(b, (x,), (z-1, z+1), 2, m.rib); b.box(x, x, 3, 3, z-1, z+1, m.top); door(b, x, z, 'west')
def seat(b, x, z, back, m, tag='sit_in'): b.put(x, 1, z, f'{m.chair}_stairs[facing={back}]'); b.tag(x, 1, z, tag)
def bench(b, x, z, m): seat(b, x, z, 'south', m, 'sit_out'); seat(b, x+1, z, 'south', m, 'sit_out')
def work(b, *spots):
    """free floor cells the worker walks to while crafting"""
    for x, z in spots: b.tag(x, 1, z, 'work')
def roof(b, x, z):
    """first free height above everything in this column"""
    return max(y for y in range(b.h) if b.get(x, y, z) not in (None, AIR))+1
def rvent(b, x, z): vent(b, x, roof(b, x, z), z)
def lamp(b, x, z):
    """lantern under the ceiling of this column"""
    b.put(x, min(y for y in range(4, b.h) if b.get(x, y, z) not in (None, AIR))-1, z, 'lantern[hanging=true]')
def hangar(b, x0, x1, z1, l, m):
    """quonset from z 3 to z1; the field build gets plank ribs on the roof, since upright logs would show end grain on every step"""
    quonset(b, x0, x1, 3, z1, m)
    if l < 2:
        for (x, y, z), q in list(b.b.items()):
            if y > 3 and q == norm('spruce_log[axis=y]'): b.put(x, y, z, 'spruce_planks')
def stack(b, x, z, y1, q):
    """3x3 chimney from the ground up with the fire sunk in the top, so only smoke shows"""
    b.box(x-1, x+1, 1, y1, z-1, z+1, q); b.put(x, y1, z, 'campfire')
def vessel(b, x, z, h, band, body='white_concrete', r=1):
    """tank with a lantern inside, so nothing spawns in the dark hollow"""
    tank(b, x, z, h, r, band, body)
    if h > 3: b.put(x, 2, z, 'lantern')
def picture(b, x1, y1, z, rows, pal):
    """flat sign facing the road; rows from the top, first letter at column x1 (east, left as seen from the road)"""
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            if ch != '.': b.put(x1-c, y1-r, z, pal[ch])
def logs(b, x, z0, z1, rows):
    """log pile with its ends towards the road; rows = logs per layer, 1 or 3, centred on x"""
    for y, n in enumerate(rows): b.box(x-n//2, x+n//2, y+1, y+1, z0, z1, 'spruce_log[axis=z]')
def lumber(b, x0, x1, z0, z1, h, w='spruce'): b.box(x0, x1, 1, h, z0, z1, w+'_planks'); b.box(x0, x1, h+1, h+1, z0, z1, w+'_slab')

# ---------- carpentry
@hut('craftsmanship/carpentry/sawmill', 16, 24, 12)
def sawmill(b, l, m):
    z1 = pick(l, 11, 13, 15, 17, 19); floor = m.floor if l < 3 else 'smooth_stone'; end = z1+2 if l < 5 else 22
    b.pad(12, 15, 3 if l < 5 else 0, end, m.pad); b.pad(5, 12, z1+1, z1+2, m.pad); front(b, l, m, 2, 12, 2, 5, 8)
    gable(b, 2, 11, 3, z1, m, 'z', 4, open_=True, floor=floor); b.shell(2, 11, 1, 1, 3, z1, m.base)
    for z in (3, z1):                                                # both gable ends are open gates, so logs go in at the front and lumber out at the back
        b.box(3, 10, 2, 3, z, z, AIR); b.box(5, 8, 1, 1, z, z, AIR); posts(b, (4, 9), (z,), 3, m.post)
        for x in (3, 10): hang(b, x, 3, z)
        if l >= 2:
            k = 'dark_oak' if l == 2 else 'polished_deepslate'; b.put(5, 3, z, k+'_stairs[facing=west,half=top]'); b.put(8, 3, z, k+'_stairs[facing=east,half=top]')
        if l >= 4:
            for y in (1, 2, 3): posts(b, (4, 9), (z,), y, 'yellow_concrete' if y % 2 else 'black_concrete', y)
    sign(b, 2, 2, 2)
    Row(b, 'W', 3, 10, 4, z1-1, m).add('_ H@sawmill C _ R2 _ R4 _ R5', l); Row(b, 'E', 3, 10, 4, z1-1, m).add('_ r _ R3 _ b4 _ R4 _ R5', l)
    line = pick(l, 'LLSB', 'LLSBB', 'LLLSBBP', 'LLLSBBSPP', 'LLLSBBSPPP')          # saw line down the middle: logs in, blade, boards out
    for k, c in enumerate(line):
        for x in (6, 7):
            b.put(x, 1, 6+k, 'spruce_planks' if c == 'S' else 'spruce_slab[type=top]')
            b.put(x, 2, 6+k, {'L': 'stripped_spruce_log[axis=z]', 'S': 'stonecutter[facing=north]', 'B': 'spruce_slab', 'P': 'spruce_planks'}[c])
    saw = 6+line.index('S'); work(b, (5, saw), (8, saw))
    if l >= 2: bench(b, 10, 2, m); seat(b, 3, 7, 'west', m)
    if l >= 3:                                                       # old saw blade over the gate
        picture(b, 9, 10, 2, ('..gg..', '.gssg.', 'gsddsg', 'gsddsg', '.gssg.', '..gg..'), {'g': 'light_gray_concrete', 's': 'smooth_stone', 'd': 'polished_deepslate'})
    # timber yard on the east side, clear of the walk under the eaves (x 12)
    if l < 4: logs(b, 14, 4, pick(l, 6, 7, 7), pick(l, (3, 1), (3, 3), (3, 3, 1)))
    if l == 1: b.box(13, 14, 1, 1, 8, 9, 'spruce_planks')
    if l in (2, 3): lumber(b, 13, 15, 9, 11, 1)
    if l == 3: lumber(b, 13, 15, 14, 16, 1, 'dark_oak')
    if l >= 4:                                                       # jib crane over the log pile
        logs(b, 14, 9, 12, (3, 3, 1)); posts(b, (14,), (14,), 7, 'yellow_concrete'); b.box(14, 14, 8, 8, 8, 15, 'yellow_concrete'); b.put(14, 8, 16, 'polished_deepslate')
        b.box(14, 14, 6, 7, 10, 10, 'chain[axis=y]'); b.box(14, 14, 5, 5, 9, 11, 'stripped_spruce_log[axis=z]'); lumber(b, 13, 15, 16, 18, 2)
    if l == 4: lumber(b, 13, 15, 4, 6, 1, 'dark_oak')
    if l in (3, 4): lamp_post(b, 12, 1)
    if l < 5: logs(b, 7, z1+3, z1+5, (3, 1))
    else:
        truck(b, 13, 1, canvas=False); b.box(13, 15, 3, 3, 4, 7, 'spruce_log[axis=z]'); b.box(14, 14, 4, 4, 4, 7, 'spruce_log[axis=z]')
        vessel(b, 14, 22, 9, 'yellow_concrete', 'light_gray_concrete')           # sawdust collector, its duct runs over the ridge
        b.box(7, 14, 8, 8, 19, 19, 'light_gray_concrete'); b.put(14, 8, 20, 'light_gray_concrete')
        lumber(b, 2, 4, 21, 23, 1, 'dark_oak'); lumber(b, 6, 8, 22, 23, 1); flood(b, 1, 1, 8, 'north')
    for x, z in ((3, 18), (10, 20), (13, 18), (4, 22), (12, 23))[:pick(l, 5, 3, 0)]: b.put(x, 1, z, 'spruce_log[axis=y]')       # stumps where the shed grows later

@hut('craftsmanship/carpentry/fletcher', 16, 16, 12)
def fletcher(b, l, m):
    z1 = pick(l, 9, 10, 11, 12, 13); front(b, l, m, 1, 9, 2, 4, 6); gable(b, 1, 9, 3, z1, m, 'z'); fdoor(b, 5, 3, m); sign(b, 6, 2, 2)
    for x, z in ((3, 3), (7, 3), (3, z1), (4, z1), (6, z1), (7, z1)): b.put(x, 2, z, m.glass)
    b.pad(10, 10, 2, 7, m.pad); sdoor(b, 9, 6, m)                    # side door to the range
    if l < 4: lamp(b, 5, z1-2)
    Row(b, 'W', 2, 8, 4, z1-1, m).add('H@fletcher l _ R2 _ R4', l); Row(b, 'E', 2, 8, 4, z1-1, m).add('C L2 _ r _ R3 b4 b5', l)
    work(b, (3, 5), (6, 7))
    if l >= 2: b.put(5, 1, 7, 'fletching_table'); b.put(5, 1, 8, m.desk); seat(b, 6, 8, 'east', m); bench(b, 2, 2, m)
    if l >= 3: seat(b, 4, 8, 'west', m)
    b.box(2, 6, 1, 1, 15, 15, 'spruce_log[axis=x]')                  # shaft wood behind the shop
    # test range beside the shop: firing line in front, butts and an arrow stop at the back
    b.pad(11, 15, 2, 13, 'coarse_dirt')
    if l == 1:
        for y in (1, 2, 3): b.box(11, 15, y, y, 12+y, 15, 'coarse_dirt')
        b.box(12, 14, 1, 2, 12, 12, 'hay_block'); b.put(13, 2, 12, 'red_wool')
    else:
        b.box(11, 15, 1, 3, 15, 15, m.block if l == 2 else m.wall); posts(b, (11, 15), (15,), 3, m.post); b.box(11, 15, 4, 4, 15 if l < 4 else 14, 15, m.top)
        b.box(11, 15, 1, 1, 13, 14, 'sand'); b.box(11, 15, 2, 2, 14, 14, 'sand')
        for x in pick(l-1, (13,), (12, 14), (12, 14), (11, 13, 15)): b.put(x, 1, 12, 'hay_block'); b.put(x, 2, 12, 'target')
        posts(b, (10,), (15,), 6, 'spruce_fence'); b.box(11, 12, 6, 6, 15, 15, 'red_wool')       # red range flag
    if l < 3: b.box(11, 12, 1, 1, 4, 4, 'spruce_fence'); b.box(14, 15, 1, 1, 4, 4, 'spruce_fence')
    else:
        posts(b, (11, 13, 15), (4,), 1, m.desk); b.pad(11, 15, 5, 5, 'white_concrete'); b.put(15, 1, 2, BARREL)
        picture(b, 7, 9, 2, ('.rrr.', 'rwwwr', 'rwrwr', 'rwwwr', '.rrr.'), {'r': 'red_concrete', 'w': 'white_concrete'})
    if l < 5: lamp_post(b, 15, 8)                                    # night light on the range
    if l == 3: lamp_post(b, 10, 1)
    if l >= 4:                                                       # roof over the firing line
        posts(b, (11, 15), (1, 5), 3, m.post); b.box(11, 15, 4, 4, 1, 6, m.top); b.box(12, 14, 4, 4, 2, 5, m.roof); b.put(13, 3, 3, 'lantern[hanging=true]')
    if l >= 5: posts(b, (11, 15), (9,), 3, m.post); b.box(11, 15, 4, 4, 9, 9, m.top); flood(b, 10, 1, 8, 'south')

# ---------- food
@hut('craftsmanship/luxury/baker', 16, 16, 13)
def baker(b, l, m):
    z1 = pick(l, 10, 11, 12, 13, 14); front(b, l, m, 1, 11, 3, 5, 7); gable(b, 1, 11, 4, z1, m, 'z'); fdoor(b, 6, 4, m); sign(b, 7, 2, 3)
    if l < 4: lamp(b, 6, z1-2)
    # oven wall on the west side: furnaces set in masonry, a second chimney from level 4
    ovens = (6, 8, 9, 11, 12)[:l]; brick = pick(l, 'cobblestone', 'stone_bricks', 'bricks'); b.box(1, 2, 1, 3, 5, ovens[-1]+1, brick)
    for z in (6, 11)[:pick(l, 1, 1, 1, 2)]: stack(b, 1, z, 8 if l < 3 else 9, brick)
    for z in ovens: b.put(2, 1, z, 'furnace[facing=east]'); b.put(3, 0, z, 'cobblestone' if l < 2 else 'smooth_stone')
    Row(b, 'E', 2, 10, 5, z1-1, m).add('H@baker C r2 r R3 _ R5', l)
    b.box(6, 6, 1, 1, 7, pick(l, 8, 8, 9, 9, 10), m.desk if l < 3 else 'smooth_stone_slab[type=top]'); b.put(6, 2, 7, 'white_carpet')   # kneading table
    work(b, (5, 7), (7, 8)); seat(b, 7, 7, 'east', m)
    for x, q, k in ((4, 'hay_block', 1), (5, BARREL, 1), (7, BARREL, 2), (8, 'white_wool', 3), (3, 'hay_block', 5)):       # wheat and flour store
        if l >= k: b.put(x, 1, z1-1, q)
    if l >= 3: b.put(5, 2, z1-1, 'barrel[facing=north]'); b.put(7, 2, z1-1, 'barrel[facing=north]')
    if l >= 4: b.put(8, 2, z1-1, 'white_wool')
    if l >= 2: bench(b, 9, 3, m); b.box(4, 7, 1, 1, z1+1, z1+1, 'spruce_log[axis=x]')                        # firewood at the back
    for x0 in (8, 2)[:max(0, l-3)]:                                  # striped awnings over the shop windows
        for x in range(x0, x0+3): b.put(x, 3, 3, 'white_wool' if x == x0+1 else 'red_wool')
    # yard: hay under a roof, flour silo from level 3
    b.pad(13, 15, 4, 8 if l < 3 else 13, m.pad); b.box(14, 15, 1, 1, 5, 6 if l < 2 else 7, 'hay_block')
    if l >= 2:
        posts(b, (13, 15), (4, 8), 2, 'spruce_fence'); b.put(14, 2, 6, 'hay_block'); b.box(13, 15, 3, 3, 4, 8, m.top); b.box(13, 15, 3, 3, 5, 7, m.roof)
    if l >= 3: vessel(b, 14, 11, pick(l-2, 6, 8, 10), 'yellow_concrete')
    lamp_post(b, 13, 1)
    if l >= 3: lamp_post(b, 15, 14)                                  # behind the silo
    if l >= 4: lamp_post(b, 0, 2)
    if l >= 5: flood(b, 14, 1, 8, 'north')

@hut('craftsmanship/luxury/kitchen', 16, 16, 12)
def kitchen(b, l, m):
    z1 = pick(l, 9, 10, 11, 13, 14); front(b, l, m, 2, 12, 2, 6, 8); hangar(b, 2, 12, z1, l, m); fdoor(b, 7, 3, m); sign(b, 8, 2, 2)
    # range along the east wall: stoves with counters between, a hood above and flues through the roof
    stoves = (5, 6, 8, 9, 11)[:l]; end = stoves[-1]+1; top, slab = ('cobblestone', 'cobblestone_slab[type=top]') if l < 2 else ('smooth_stone', 'smooth_stone_slab[type=top]')
    for z in range(4, end+1): b.put(11, 1, z, 'furnace[facing=west]' if z in stoves else top)
    b.box(11, 11, 3, 3, 5, end-1, slab)
    for z in (5, 8, 11)[:(l+1)//2]: b.put(11, 4, z, top); b.put(11, roof(b, 11, z), z, top); rvent(b, 11, z)
    if l >= 2: b.put(11, 1, 4, 'water_cauldron[level=3]')
    Row(b, 'W', 3, 11, 4, z1-1, m).add('H@kitchen C R _ R3 b4 R5', l); seat(b, 3, 8, 'west', m)
    n = min(l+1, 5); b.box(7, 7, 1, 1, 6, 5+n, m.desk if l < 2 else slab); work(b, (8, 6), (6, 7))           # prep island with cutting boards
    for z in range(6, 6+n, 2): b.put(7, 2, z, 'spruce_pressure_plate')
    for x, q, k in ((5, BARREL, 1), (6, BARREL, 2), (9, 'hay_block', 2), (8, 'pumpkin', 3), (10, BARREL, 4)):                               # pantry
        if l >= k: b.put(x, 1, z1-1, q)
    if l >= 3: b.put(5, 2, z1-1, 'barrel[facing=north]'); b.put(6, 2, z1-1, 'barrel[facing=north]')
    if l >= 2: bench(b, 3, 2, m); b.put(9, 1, z1+1, BARREL); b.put(10, 1, z1+1, BARREL)                          # bins at the back
    # yard: field stove under a tarp at first, water tank from level 3, cold store from level 4
    b.pad(13, 15, 3, 9 if l < 3 else 13, m.pad)
    if l < 4:
        posts(b, (13, 15), (4, 7), 2, 'spruce_fence'); b.box(13, 15, 3, 3, 4, 7, 'green_wool'); b.put(14, 1, 7, 'smoker[facing=north]'); b.put(13, 1, 8, BARREL)
        if l >= 2: b.put(14, 1, 8, BARREL); b.put(15, 1, 8, BARREL)       # one high: a stack was a stair up over the tarp to the tank top
    else:
        b.box(13, 15, 1, 3, 4, 8, 'white_concrete'); b.box(13, 15, 2, 2, 4, 8, 'light_blue_concrete'); posts(b, (13, 15), (4, 8), 3, 'light_gray_concrete')
        b.box(14, 14, 1, 2, 4, 4, 'light_gray_concrete'); b.put(14, 2, 3, 'polished_deepslate')
    lamp_post(b, 13, 1)
    if l >= 3: vessel(b, 14, 11, pick(l-2, 4, 5, 7), 'light_blue_concrete'); lamp_post(b, 15, 14)
    if l >= 5: porch(b, 5, 9, 3, m)

# ---------- dyes and glass
CAMO = ('GGBBBGGKG', 'GBBBGGKKG', 'KGBGGKKGG', 'KKGGGGGBB', 'GKKGBBBBB', 'GGGGGBBBG', 'BBGKKGBGG', 'BBBGKKGGK', 'GBGGGKGKK', 'GGGBBGGKG')
@hut('craftsmanship/luxury/dyer', 16, 16, 12)
def dyer(b, l, m):
    z1 = pick(l, 9, 10, 11, 13, 14); front(b, l, m, 1, 9, 2, 4, 6); hangar(b, 1, 9, z1, l, m); fdoor(b, 5, 3, m); sign(b, 6, 2, 2)
    if l >= 2:                                                       # woodland camouflage painted over the whole arch as one sheet: CAMO has a row per z, read from wall to wall
        paint = {'G': 'green_concrete', 'B': 'brown_concrete', 'K': 'green_concrete' if l < 3 else 'black_concrete'}
        for z in range(4, z1):
            for ch, (x, y) in zip(CAMO[z-4], ((2, 4), (2, 5), (3, 6), (4, 6), (5, 6), (6, 6), (7, 6), (8, 5), (8, 4))): b.put(x, y, z, paint[ch])
    Row(b, 'W', 2, 8, 4, z1-1, m).add('H@dyer C r R2 _ R4', l); Row(b, 'E', 2, 8, 4, z1-1, m).add('F _ r2 L3 _ F3 R5', l)
    seat(b, 8, 5, 'east', m); work(b, (4, 7), (6, 7))
    if l >= 2: b.put(5, 1, 7, 'water_cauldron[level=3]'); b.put(5, 1, 8, m.desk); b.put(5, 2, 8, 'potted_poppy')
    for k, c in enumerate(('white', 'yellow', 'red', 'light_blue', 'orange', 'lime')[:pick(l, 1, 3, 3, 6)]): b.put(4+k % 3, 1+k//3, z1-1, c+'_wool')      # dyed cloth on the back shelf
    # yard: vats, cloth drying on frames, a bed of dye flowers by the road
    b.pad(11, 14, 3, pick(l, 7, 7, 10, 14), m.pad)
    for z, (p, q) in zip((5, 8, 11), pick(l, (('green', 'brown'),), (('green', 'brown'),), (('orange', 'light_blue'), ('green', 'brown')), (('orange', 'light_blue'), ('green', 'brown'), ('red', 'white')))):
        posts(b, (11, 14), (z,), 3, 'spruce_fence'); b.box(11, 14, 4, 4, z, z, m.edge); b.box(12, 12, 2, 3, z, z, p+'_wool'); b.box(13, 13, 2, 3, z, z, q+'_wool')
    for x, z in ((12, 6), (13, 6), (12, 9), (13, 9), (12, 12))[:l]: b.put(x, 1, z, 'water_cauldron[level=3]')
    if l >= 2:
        b.pad(11, 14, 1, 2, 'grass_block')
        for k, q in enumerate(('poppy', 'cornflower', 'dandelion', 'oxeye_daisy', 'orange_tulip', 'dandelion', 'cornflower', 'poppy')[:pick(l, 0, 4, 8)]): b.put(11+k % 4, 1, 1+(k+k//4) % 2, q)
    lamp_post(b, 10, 1)
    if l == 3: lamp_post(b, 14, 10)
    if l >= 4: lamp_post(b, 14, 14)
    if l >= 5: porch(b, 3, 7, 3, m); crates(b, 12, 13, 2)

@hut('craftsmanship/luxury/glassblower', 16, 16, 12)
def glassblower(b, l, m):
    z1 = pick(l, 9, 10, 11, 12, 13); front(b, l, m, 1, 11, 3, 5, 7); flat(b, 1, 11, 4, z1, m, 4, win=False); fdoor(b, 6, 4, m); sign(b, 7, 2, 3)
    for x in (3, 8): b.box(x, x+1, 2, 3, 4, 4, 'glass'); b.box(x, x+1, 2, 3, z1, z1, m.glass)
    for z in (6, 7, 8, 10, 11):
        if z < z1-1: b.box(1, 1, 2, 3, z, z, m.glass)
    # kiln wall on the east side, its stack stands outside
    kilns = (6, 8, 9, 11, 12)[:l]; brick = 'cobblestone' if l < 2 else 'stone_bricks'; h = pick(l, 8, 9, 9, 10, 11); b.box(10, 11, 1, 3, 5, min(kilns[-1]+1, z1-1), brick)
    stack(b, 11, 6, h, brick); b.shell(10, 12, h, h, 5, 7, brick if l < 3 else m.top)
    for z in kilns: b.put(10, 1, z, 'furnace[facing=west]'); b.put(9, 0, z, 'cobblestone' if l < 2 else 'smooth_stone')
    Row(b, 'W', 2, 10, 5, z1-1, m).add('H@glassblower C _ r R3 _ r5', l)
    b.put(6, 1, 7, m.desk); work(b, (7, 7), (8, 8))                  # blowing bench, quench tub behind it
    if l >= 2: b.put(6, 1, 8, m.desk); b.put(6, 2, 8, 'light_blue_stained_glass'); seat(b, 5, 7, 'west', m); bench(b, 2, 3, m)
    if l >= 3: b.put(6, 1, 9, 'water_cauldron[level=3]')
    for k, c in enumerate(('', 'white_stained_', 'light_blue_stained_', 'orange_stained_')[:l]): b.put(4+k, 1, z1-1, c+'glass')                                  # finished glass
    if l >= 4: b.box(4, 6, 2, 2, z1-1, z1-1, 'glass')
    # roof light: a flush strip first, a raised glass lantern from level 3
    if l < 3: b.box(5, 8, 5, 5, z1-1-l, z1-2, 'glass')               # between the lamps (rule 15)
    else:
        z2 = z1-2; y = pick(l-2, 6, 7, 7); b.box(5, 7, 5, 5, 8, z2-1, AIR); b.shell(4, 8, 6, y, 7, z2, 'light_blue_stained_glass')
        posts(b, (4, 8), (7, z2), y, m.rib, 6); b.box(5, 7, y+1, y+1, 8, z2-1, 'glass'); b.shell(4, 8, y+1, y+1, 7, z2, m.top)
    if l >= 4: rvent(b, 2, 6); rvent(b, 2, 9)
    # yard: sand bay, and from level 2 a sample frame of coloured glass by the road
    b.pad(12, 15, 4, 13, m.pad); b.box(13, 14, 1, 1, 9, 11, 'sand')
    if l >= 2:
        b.box(14, 14, 2, 2, 9, 11, 'sand'); b.box(13, 15, 1, 2, 8, 8, m.block); b.box(13, 15, 1, 2, 12, 12, m.block); b.box(15, 15, 1, 2, 9, 11, m.block)
        posts(b, (12, 15), (2,), 4, m.post); b.box(13, 14, 1, 1, 2, 2, m.block); b.box(12, 15, 5, 5, 2, 2, m.edge); b.box(13, 14, 2, 4, 2, 2, 'glass')
    if l >= 3: picture(b, 14, 4, 2, ('aw', 'oa', 'wl'), {k: c+'_stained_glass' for k, c in zip('awol', ('light_blue', 'white', 'orange', 'lime'))})
    if l in (3, 4): lamp_post(b, 0, 2)
    lamp_post(b, 12, 13)                                             # night light by the sand bay
    if l >= 5: porch(b, 4, 8, 4, m); b.box(5, 7, 4, 4, 2, 3, 'light_blue_stained_glass'); b.put(6, 4, 2, m.top); flood(b, 14, 14, 8, 'north')

# ---------- concrete and potions
def leg_silo(b, cx, cz, y1, m):
    """round 5 wide silo on legs, high enough underneath for a truck"""
    posts(b, (cx-2, cx+2), (cz-2, cz+2), 4, m.post); b.box(cx-2, cx+2, 5, 5, cz-2, cz+2, m.top); b.put(cx, 5, cz, 'hopper[facing=down]')
    for x, z in ((x, z) for x in range(-2, 3) for z in range(-2, 3) if x*x+z*z < 7):
        for y in range(6, y1+1):
            if x*x+z*z > 2 or y in (6, y1): b.put(cx+x, y, cz+z, 'yellow_concrete' if y == y1-1 else 'light_gray_concrete')
    b.put(cx, 7, cz, 'lantern'); b.put(cx, y1+1, cz, 'polished_deepslate_slab')

@hut('craftsmanship/luxury/concretemixer', 16, 24, 15)
def concretemixer(b, l, m):
    z1 = pick(l, 10, 11, 13, 15, 16); hard = 'cobblestone' if l < 2 else 'smooth_stone'
    b.pad(8, 15, 3, 21, hard); b.pad(1, 7, 18, 22, 'coarse_dirt' if l < 3 else hard); front(b, l, m, 1, 7, 3, 3, 5)
    if l >= 4: b.pad(8, 15, 0, 2, m.road); hazard(b, 8, 15, 0)
    flat(b, 1, 7, 4, z1, m, 4); fdoor(b, 4, 4, m); sdoor(b, 7, 7, m); sign(b, 5, 2, 3); posts(b, (2, 6), (4,), 3, m.glass, 2)
    Row(b, 'W', 2, 6, 5, z1-1, m).add('H@concretemixer C _ R2 _ R4', l); Row(b, 'E', 2, 6, 5, z1-1, m).add('r r _ _ _ R3 _ R5', l); work(b, (3, 6), (5, 8))
    for k, q in enumerate(('light_gray_concrete_powder', 'white_concrete', 'yellow_concrete', 'red_concrete', 'light_blue_concrete')[:pick(l, 2, 3, 5)]): b.put(2+k, 1, z1-1, q)     # cement and colour samples
    for k, c in enumerate(('green', 'orange', 'gray', 'black', 'white')[:pick(l, 0, 0, 0, 3, 5)]): b.put(2+k, 2, z1-1, c+'_concrete')
    if l >= 2: b.put(4, 1, 8, m.desk); seat(b, 4, 9, 'south', m); bench(b, 1, 3, m)
    # Setting channels, sunk flush with the yard: a source at the north end, then the levels vanilla water takes on a straight closed run.
    # Powder placed on levels 3 to 7 hardens there. The hut never forgets a spot and would mine whatever replaced it, so a channel must stay put on later levels.
    for x in (14, 12, 10)[:pick(l, 1, 1, 2, 2, 3)]:
        b.box(x-1, x+1, -1, -1, 11, 20, 'cobblestone'); posts(b, (x,), (11,), 2, 'light_blue_concrete'); b.put(x, 3, 11, m.edge)     # bed, and a standpipe behind the source
        for k in range(8): b.put(x, 0, 12+k, f'water[level={k}]')
    if l < 2: b.put(13, 1, 11, 'spruce_fence'); b.put(13, 2, 11, 'lantern')          # close enough to keep the open source from freezing
    else:
        x0 = pick(l-1, 12, 10, 10, 8); posts(b, (x0, 15), (11, 20), 4, m.post); b.box(x0, 15, 5, 5, 11, 20, m.top); b.box(x0+1, 14, 5, 5, 12, 19, m.roof)
        posts(b, (13, 11, 9)[:pick(l-1, 1, 2, 2, 3)], (13, 18), 4, 'lantern[hanging=true]', 4)
    # cement silo by the road, from level 3 on legs over a loading bay, from level 4 with a mixer truck below
    if l < 3: vessel(b, 12, 6, pick(l, 4, 6), 'yellow_concrete', 'light_gray_concrete', 2)
    else: leg_silo(b, 12, 6, pick(l-2, 9, 10, 11), m); hazard(b, 11, 13, 4); hazard(b, 11, 13, 8)
    if l >= 4:
        truck(b, 11, 1, canvas=False)
        for z in (4, 5, 6, 7): q = 'white_concrete' if z % 2 else 'yellow_concrete'; b.box(11, 13, 3, 3, z, z, q); b.put(12, 4, z, q)
    # aggregate bays behind the office
    for x, q in ((1, 'sand'), (4, 'gravel')):
        b.box(x+1, x+2, 1, 1, 19, 21, q)
        if l >= 3 or (l == 2 and x == 1):
            b.box(x, x+3, 1, 2, 22, 22, 'stone_bricks'); b.box(x, x, 1, 2, 19, 21, 'stone_bricks'); b.box(x+3, x+3, 1, 2, 19, 21, 'stone_bricks'); b.box(x+1, x+2, 2, 2, 20, 21, q)
        if l >= 4: b.box(x+1, x+2, 3, 3, 21, 21, q)
    lamp_post(b, 8, 1); lamp_post(b, 8, 18)                        # night light by the road and at the aggregate bays
    if l == 4: rvent(b, 3, 7); rvent(b, 5, 11)
    if l >= 5:                                                       # control cabin on the office roof, railing round the silo top
        b.shell(3, 7, 6, 8, 5, 9, m.wall); b.shell(3, 7, 7, 7, 5, 9, 'glass'); posts(b, (3, 7), (5, 9), 8, m.rib, 6); b.box(3, 7, 9, 9, 5, 9, m.top); b.put(5, 8, 7, 'lantern[hanging=true]')
        rvent(b, 3, 12); flood(b, 14, 22, 8, 'north')
        posts(b, (10, 14), (4, 8), 11, m.edge+'[type=top]', 11); b.shell(10, 14, 12, 12, 4, 8, 'iron_bars')

@hut('craftsmanship/luxury/alchemist', 16, 24, 12)
def alchemist(b, l, m):
    front(b, l, m, 1, 10, 3, 4, 7); flat(b, 1, 10, 4, 12, m, 4, wall='white_concrete'); fdoor(b, 5, 4, m, n=2); sign(b, 7, 2, 3)
    # lab: one brewing stand per level, three on the wall counter and two on the island
    Row(b, 'W', 2, 9, 5, 11, m).add('H@alchemist C _ R2 R4', l); b.put(3, 1, 11, 'blockminecoloniesrack[facing=north]'); end = pick(l, 5, 7, 9); b.box(9, 9, 1, 1, 5, end, 'polished_andesite')                      # no work tags: see check.py
    for z, q in zip(range(5, end+1), ('brewing_stand', 'potted_red_mushroom', 'brewing_stand', 'potted_brown_mushroom', 'brewing_stand')): b.put(9, 2, z, q)
    if l >= 2: posts(b, (9,), (11,), 2, 'bookshelf'); seat(b, 2, 7, 'west', m); bench(b, 1, 3, m)
    if l >= 3: b.put(9, 1, 10, 'water_cauldron[level=3]'); b.box(5, 6, 1, 1, 7, 8, 'polished_andesite'); b.put(6, 2, 7, 'potted_fern')
    if l >= 4: b.put(5, 2, 7, 'brewing_stand')
    if l >= 5: b.put(6, 2, 8, 'brewing_stand')
    # grow house behind the lab: raised soul sand beds for wart on the west side, a planter of shrubs for mistletoe on the east side, a wide aisle between
    z1 = pick(l, 15, 16, 19, 19, 22); b.pad(1, 10, 13, z1, 'cobblestone' if l < 2 else 'smooth_stone'); fdoor(b, 5, 12, m, n=2)
    for z in range(13, z1+1):
        rib = (z-13) % 3 == 0 or z == z1; q = m.rib if rib else 'glass'
        posts(b, (1, 10), (z,), 1, m.rib if rib else m.base); posts(b, (1, 10), (z,), 3, q, 2); posts(b, (2, 9), (z,), 4, m.top if rib else 'glass', 4); b.box(3, 8, 5, 5, z, z, m.top if rib else 'glass')
        if rib and z < z1: b.put(5, 4, z+1, 'lantern[hanging=true]')      # under the glass, not under the rib, which is built of something else at the next level (rule 15)
    b.box(2, 9, 1, 1, z1, z1, m.base); b.box(2, 9, 2, 3, z1, z1, 'glass'); b.box(3, 8, 4, 4, z1, z1, 'glass')
    b.box(2, 3, 1, 1, 14, pick(l, 14, 15, 17, 18, 21), 'soul_sand')
    shrub = 'spruce_leaves[persistent=true]'                         # mistletoe: the mod wants leaves to shear from level 1 on
    b.box(8, 9, 1, 1, 13, z1-1, 'dirt'); b.box(8, 9, 2, 2, 13, z1-1, shrub); b.box(2, 3, 1, 1, 13, 13, 'dirt'); b.box(2, 3, 2, 2, 13, 13, shrub)
    for z in range(13, z1, 2 if l >= 3 else 1): b.put(9, 3, z, shrub)
    if l < 3: b.box(8, 8, 3, 3, 13, z1-1, shrub)
    if l >= 3: picture(b, 8, 11, 4, ('.gggg.', '..gg..', '..gg..', '.gppg.', 'gppppg', 'gggggg'), {'g': 'light_gray_concrete', 'p': 'purple_concrete'})             # flask on the roof edge
    # yard: tanks in a bund with a pipe to the lab, gas bottles, a herb bed that moves back when the tanks come
    if l >= 2: b.pad(11, 15, 5, 9 if l < 4 else 13, 'smooth_stone' if l < 3 else 'gray_concrete')
    if l >= 4: b.shell(11, 15, 1, 1, 5, 13, m.top)                     # whole blocks: from a slab nobody gets back up on a half-built tank (rule 14)
    for z, h in ((7, pick(l, 0, 3, 4, 5, 6)), (11, pick(l, 0, 0, 0, 4, 6))):
        if h: vessel(b, 13, z, h, 'purple_concrete'); b.put(11, 2, z, 'light_gray_concrete')
    if l >= 3:
        for x, c in ((12, 'light_blue'), (13, 'red'), (14, 'yellow')): posts(b, (x,), (15,), 2, c+'_concrete'); b.put(x, 3, 15, 'stone_button[face=floor]')
    z0 = 5 if l < 2 else 17; b.pad(12, 14, z0, z0+4, 'coarse_dirt')
    for x, z, q in ((12, 0, 'fern'), (13, 1, 'oxeye_daisy'), (14, 0, 'fern'), (12, 2, 'poppy'), (14, 2, 'fern'), (13, 3, 'fern'), (12, 4, 'azure_bluet'), (14, 4, 'fern')): b.put(x, 1, z0+z, q)
    if l < 5: lamp_post(b, 12, 1)
    if l >= 2: lamp_post(b, 15, 19)
    if l >= 4: rvent(b, 3, 8); rvent(b, 8, 8)
    if l >= 5: porch(b, 3, 8, 4, m); mast(b, 9, 11, 6, 5); flood(b, 13, 1, 8, 'north')
