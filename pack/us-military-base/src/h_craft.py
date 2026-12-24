from shapes import *
from h_fund import pick
REG = []
def hut(path, w, d, h, levels=5, f=1):
    def deco(fn): REG.append((path, w, d, h, levels, f, fn)); return fn
    return deco
def apron(b, l, m, x0, x1, z1, cx0, cx1):
    """path to the door, then a paved hazard-striped apron from level 4"""
    if l >= 4: b.pad(x0, x1, 0, z1, m.road); hazard(b, x0, x1, 0)
    b.pad(cx0, cx1, 0, z1, m.pad)

# ---------- parts of buildings
def lamp(b, x, y, z, n=0):
    """lantern under the block at y+1, lowered on n links of chain"""
    for k in range(n): b.put(x, y-k, z, 'chain[axis=y]')
    b.put(x, y-n, z, 'lantern[hanging=true]')
def post(b, x, z, m):
    """yard light: the timber lamp post, in deepslate on the permanent base"""
    if m.l < 3: lamp_post(b, x, z); return
    b.put(x, 0, z, 'stone_bricks'); b.box(x, x, 1, 3, z, z, 'polished_deepslate_wall'); b.put(x, 4, z, 'lantern')
def seat(b, x, z, back, m):
    """chair with its back to the given side"""
    b.put(x, 1, z, f'{m.chair}_stairs[facing={back}]'); b.tag(x, 1, z, 'sit')
def boards(b, x, zs, face, y0=2, y1=3):
    """tool boards flat on a wall, over the benches"""
    for z in zs: b.box(x, x, y0, y1, z, z, f'dark_oak_trapdoor[facing={face},open=true]')
def striped(b, x, z, h, n=2):
    """yellow and black post in stripes n high, like the door posts of the airbase hangars"""
    for k in range(h): b.put(x, 1+k, z, 'yellow_concrete' if k//n % 2 == 0 else 'black_concrete')
def portal(b, x0, x1, h, z, m):
    """vehicle doorway in a north or south wall: posts, lintel and a hazard line on the floor"""
    b.box(x0, x1, 1, h, z, z, AIR); b.box(x0-1, x1+1, h+1, h+1, z, z, m.top)
    for x in (x0-1, x1+1):
        if m.l >= 4: striped(b, x, z, h)
        else: b.box(x, x, 1, h, z, z, m.rib)
    if m.l >= 2: hazard(b, x0, x1, z)
def leaf(b, x0, x1, h, z, m):
    """sliding door leaf pushed aside"""
    b.box(x0, x1, 1, h, z, z, m.roof if m.l > 2 else 'spruce_planks')
    for x in (x0, x1): b.box(x, x, 1, h, z, z, m.top)
    for y in (1, h//2+1, h): b.box(x0, x1, y, y, z, z, m.top)
def stack(b, x, z, y0, y1, q, band=None):
    """3 x 3 smokestack with a fire set down inside the rim"""
    b.shell(x-1, x+1, y0, y1, z-1, z+1, q); b.box(x, x, y0, y1-2, z, z, q); b.put(x, y1-1, z, 'campfire'); b.put(x, y1, z, AIR)
    if band: b.shell(x-1, x+1, y1-1, y1-1, z-1, z+1, band)
def hearth(b, x, z0, n, face, q, stair):
    """row of n furnaces built into a wall of q, with a hood over the working side"""
    dx = STEP[face][0]; b.box(x, x, 1, 3, z0, z0+2*n, q)
    for k in range(n): b.put(x, 1, z0+1+2*k, f'furnace[facing={face}]')
    for z in range(z0, z0+2*n+1): b.put(x+dx, 3, z, f'{stair}_stairs[facing={OPP[face]},half=top]')
def sawtooth(b, x0, x1, z, y, m):
    """factory roof light: glass to the north, sloping down over the next two rows"""
    for x in range(x0, x1+1):
        b.box(x, x, y, y+1, z, z, m.rib if x == x1 or (x-x0) % 4 == 0 else m.glass); b.put(x, y+2, z, m.edge); b.put(x, y, z+1, m.rib)
        b.put(x, y+1, z+1, 'polished_deepslate_stairs[facing=north]'); b.put(x, y, z+2, 'polished_deepslate_stairs[facing=north]')
    for x in range(x0+2, x1, 4): b.put(x, y, z+1, 'glowstone')
def mound(b, x0, x1, z0, z1, m, h=4):
    """earth-covered box: grass banks on both sides and behind, retaining wall to the north"""
    b.pad(x0, x1, z0, z1, m.floor)
    for x in range(x0-3, x1+4):
        for z in range(z0, z1+4):
            o = max(x0-x, x-x1, z-z1, 0); H = h+3-2*o if o else h+2
            for y in range(1, H+1):
                if x0 < x < x1 and z0 < z < z1 and y <= h: continue
                b.put(x, y, z, m.rib if z == z0 else 'grass_block' if y == H else m.block if not o and y <= h+1 else 'dirt')

# ---------- stock and machines
GOODS = ('spruce_planks', 'barrel[facing=up]', 'spruce_planks', 'green_wool', 'barrel[facing=up]', 'hay_block', 'spruce_planks', 'barrel[facing=up]', 'white_wool')
def racks(b, x, z0, z1, h=1):
    """double racks in a line along z"""
    for z in range(z0, z1, 2):
        for y in range(1, h+1):
            b.put(x, y, z, 'blockminecoloniesrack[facing=south,variant=blockrackempty]'); b.put(x, y, z+1, 'blockminecoloniesrack[facing=north,variant=blockrackair]')
def pallet(b, x, z, h=2, seed=0):
    """two by two stack of goods"""
    for k, (dx, dz) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        low = k == 3 or (k == 1 and seed % 2 == 0)
        for y in range(1, h if low else h+1): b.put(x+dx, y, z+dz, GOODS[(seed+k+3*y) % 9])
def bins(b, z, items, q):
    """loose material in open bays, 3 wide and 3 deep, walls in q"""
    for k, it in enumerate(items):
        x = 1+4*k; b.box(x, x+4, 1, 2, z+3, z+3, q)
        for a in (x, x+4): b.box(a, a, 1, 2, z+1, z+2, q); b.put(a, 1, z, q)
        b.box(x+1, x+3, 1, 1, z, z+2, it); b.box(x+1, x+3, 2, 2, z+2, z+2, it); b.put(x+2, 2, z+1, it)
def tyres(b, x, z, hs):
    """stacks of tyres in a row along x"""
    for k, h in enumerate(hs): b.box(x+k, x+k, 1, h, z, z, 'black_concrete')
def container(b, x, z, q, n=6):
    """shipping container, n long along x and 3 deep"""
    b.box(x, x+n-1, 1, 3, z, z+2, q)
    for a in (x, x+n-1): b.box(a, a, 1, 3, z, z+2, 'polished_deepslate'); b.box(a, a, 1, 2, z+1, z+1, q)
def cart(b, x, z):
    """loaded hand cart, 2 wide and 4 long, shafts to the north"""
    for dx in (0, 1): b.put(x+dx, 1, z, 'spruce_fence'); b.box(x+dx, x+dx, 1, 1, z+1, z+3, 'spruce_slab[type=top]')
    b.put(x-1, 1, z+2, 'dark_oak_trapdoor[facing=west,open=true]'); b.put(x+2, 1, z+2, 'dark_oak_trapdoor[facing=east,open=true]')
    b.put(x, 2, z+2, 'barrel[facing=up]'); b.put(x+1, 2, z+2, 'spruce_planks'); b.put(x, 2, z+3, 'hay_block'); b.put(x+1, 2, z+3, 'barrel[facing=up]')
def forklift(b, x, z):
    """2 wide, 4 long, loaded forks to the north. The cab roof is a slab: the mod walks people under a closed trapdoor, where they get stuck"""
    for a in (x, x+1):
        b.put(a, 1, z, 'spruce_slab[type=top]'); b.put(a, 2, z, 'barrel[facing=up]'); b.box(a, a, 1, 3, z+1, z+1, 'iron_bars'); b.put(a, 1, z+2, 'dark_oak_stairs[facing=south]')
        b.put(a, 1, z+3, 'black_concrete'); b.put(a, 2, z+3, 'yellow_concrete'); b.box(a, a, 3, 3, z+2, z+3, 'dark_oak_slab')
def lift(b, x, z):
    """two-post vehicle lift: posts at x and x+4, a jeep held up between them from z to z+4"""
    b.frame(x+1, z, 0, 3, 5, 2); jeep(b, 0, 0); b.pop()
    for a, c in ((x, x+1), (x+4, x+3)): b.box(a, a, 1, 5, z+2, z+2, 'yellow_concrete'); b.box(c, c, 2, 2, z+1, z+3, 'polished_deepslate_slab[type=top]')
    b.box(x, x+4, 6, 6, z+2, z+2, 'polished_deepslate')
def gantry(b, x0, x1, z, h, m):
    """rail crane across a yard: legs at x0 and x1 on both sides of z, trolley and hook in the middle"""
    c = (x0+x1)//2; beam = 'yellow_concrete' if m.l >= 4 else m.top
    for x in (x0, x1):
        for q in (z-1, z+1):
            if m.l >= 4: striped(b, x, q, h)
            else: b.box(x, x, 1, h, q, q, m.post)
        b.box(x, x, h, h, z-1, z+1, beam)
    for q in (z-1, z+1) if m.l >= 5 else (z,): b.box(x0, x1, h+1, h+1, q, q, beam)
    b.box(c, c, h+1, h+1, z-1, z+1, 'spruce_log[axis=z]' if m.l < 3 else 'polished_deepslate')
    b.box(c, c, 5, h, z, z, 'chain[axis=y]'); b.put(c, 4, z, 'stone_bricks')
def belt(b, x, z, y, m):
    """conveyor climbing north to height y at z: belt on a carrying beam, a post under every third step"""
    top, beam = ('spruce_stairs[facing=north]', 'spruce_planks') if m.l < 3 else ('polished_deepslate_stairs[facing=north]', 'yellow_concrete')
    for k in range(y):
        b.put(x, y-k, z+k, top)
        if k < y-1: b.put(x, y-k-1, z+k, beam)
        if k < y-2 and k % 3 == 1: b.box(x, x, 1, y-k-2, z+k, z+k, m.post)
        if y-k <= 4: b.put(x, y-k+1, z+k, 'cobblestone_wall')       # rock riding up: nobody can climb the belt and fall off
def kiln(b, cx, cz, q, vent_q):
    """domed kiln 5 across with a fire behind bars, open to the north"""
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            r = dx*dx+dz*dz
            if r > 5: continue
            b.put(cx+dx, 0, cz+dz, 'smooth_stone')
            if r > 1: b.box(cx+dx, cx+dx, 1, 2, cz+dz, cz+dz, q)
            if r < 4: b.put(cx+dx, 3, cz+dz, q)
    b.put(cx, 1, cz-2, 'iron_bars'); b.put(cx, 1, cz, 'campfire'); b.put(cx, 4, cz, vent_q)

# ---------- storage
@hut('craftsmanship/storage/warehouse', 32, 40, 18)
def warehouse(b, l, m):
    low = l < 3; x0, x1 = (7, 24) if low else (2, 29); z1 = 9+5*l; d0 = 14-l; d1 = 31-d0; dh = l+3      # hall, then front doorway
    b.pad(*pick(l, (12, 19), (8, 23), (2, 29)), 0, 3, m.road)
    pr = quonset(b, x0, x1, 4, z1, m, 4 if low else 5, pick(l, 4, 5, 6), 5, win=False, lights=False, floor=pick(l, 'gravel', 'spruce_planks', m.floor))
    skin = lambda x: pr[min(x-x0, x1-x)]
    portal(b, d0, d1, dh, 4, m)
    if l >= 5:                                                      # the last level opens right up to the arch
        for x in range(d0, d1+1): b.box(x, x, 1, skin(x)-1, 4, 4, AIR)
        for x in (4, 26): b.box(x, x+1, 3, 4, 4, 4, m.glass)
    for z in range(5, z1):
        k = (z-4) % 5
        if k in (2, 3): b.box(x0, x0, 3, 3 if low else 4, z, z, m.glass); b.box(x1, x1, 3, 3 if low else 4, z, z, m.glass)
        if k == 0:
            for x, n in ((11, 1), (20, 1)) if low else ((5, 2), (11, 3), (20, 3), (26, 2)): lamp(b, x, skin(x)-1, z, n)
        if k == 2 and not low:
            for x in (8, 23): b.put(x, skin(x), z, m.sky)
    # storage: tall rows beside the lane, low rows under the windows, cross aisles between the blocks
    for z, e, n in ((6, 11, 1), (14, 17, 2), (18, 19, 3), (22, 27, 4), (30, 33, 5)):
        if l >= n: racks(b, 8, z, e, 2); racks(b, 23, z, e, 2)
    for z, e, n in ((6, 11, 3), (14, 19, 3), (22, 27, 5)):
        if l >= n: racks(b, 3, z, e); racks(b, 28, z, e)
    b.hut(8, 5, 'warehouse', 'east'); b.put(23, 1, 5, 'crafting_table')
    if l >= 3:                                                      # painted lane, bulk goods backed onto the tall rows
        for x in (12, 19): b.pad(x, x, 0, z1-1, 'yellow_concrete')
        hazard(b, d0, d1, 4)
        for z in [*range(6, 12), *range(14, 20), *(range(22, 28) if l > 3 else ())]:
            for x in (7, 24):
                if l == 5 and x == 24 and 14 <= z < 20: continue    # the truck is loaded from this aisle
                for y in range(1, 3 if (z*5+x) % 3 else 2): b.put(x, y, z, GOODS[(z*2+x+y) % 9])
    if l >= 4:
        for x, zs in ((8, (7, 8, 14, 18, 19, 24, 25)), (23, (6, 10, 11, 23, 27))):
            for z in zs: b.put(x, 3, z, GOODS[(x+z) % 9])
        forklift(b, 10, 22); pallet(b, 20, 24, 2, 2)
    if l == 3: racks(b, 8, 22, 23, 2); racks(b, 23, 22, 23, 2)        # the next level's first pair, already in place
    if l == 2: pallet(b, 10, 16); pallet(b, 20, 7, 1, 3)
    if l >= 3: pallet(b, 10, 8, 2, 1); pallet(b, 10, 16, 2, 4)
    if l in (3, 4): pallet(b, 20, 15, 2, 5)
    if l >= 5:
        truck(b, 20, 14); pallet(b, 10, 31, 2, 7)
        for r, row in enumerate(('BBBBRRRRRR', 'BBBBWWWWWW', 'BBBBRRRRRR', 'WWWWWWWWWW', 'RRRRRRRRRR')):   # flag over the back door
            for c, ch in enumerate(row): b.put(20-c, 9-r, z1-1, {'R': 'red_wool', 'W': 'white_wool', 'B': 'blue_wool'}[ch])
    # front yard
    sign(b, pick(l, 11, 9, 8, 7, 6), 2, 3 if l in (1, 5) else 2)
    if 1 < l < 5: a = max(x0, d0-6); leaf(b, a, d0-2, dh, 3, m); leaf(b, d1+2, 31-a, dh, 3, m); b.box(a, 31-a, dh+1, dh+1, 3, 3, m.edge)
    for x in (6, 25) if low else (1, 30):
        if l < 4: lamp_post(b, x, 2)
        else: flood(b, x, 2, 9, 'north')
    if l >= 4: hazard(b, 2, 29, 0)
    if low: crates(b, 4, 6, 2+2*l); pile(b, 26, 29, 6, 9+2*l, 'spruce_log[axis=z]', 2)
    if l == 2: crates(b, 4, 10, 4, 1); pallet(b, 26, 16)
    # network hatch: two free cells by the hut block for a storage link put down by hand, and a shaft under them for its cable.
    # The builder leaves these four cells as they are, so an upgrade takes away neither the link nor the cable
    for x in (9, 10, 11):
        for z in (5, 6, 7): b.put(x, 0, z, ('black_concrete', 'yellow_concrete')[(x+z) % 2])
    b.box(10, 10, -1, 2, 6, 6, SUB)
    # yard lights
    for x in (10, 21) if l < 4 else (8, 23): post(b, x, 1, m)         # clear of the doorway
    if l <= 3: post(b, 13, z1+1, m)                                  # beside the back door
    if l == 4: post(b, 7, 32, m); post(b, 24, 32, m)
    if l >= 4: post(b, 10, 37, m); post(b, 21, 37, m)
    if l >= 5: post(b, 29, 35, m)
    # back wall, ridge and rear yard
    if l < 5: fdoor(b, 15, z1, m, 'north', 2); b.pad(14, 17, z1+1, z1+1, m.pad)
    else: portal(b, 14, 17, 4, z1, m)
    if l >= 3:
        for x in (7, 11, 20, 24): b.box(x, x, 1, skin(x)-1, z1, z1, m.rib)
        b.box(8, 9, 4, 5, z1, z1, m.glass); b.box(22, 23, 4, 5, z1, z1, m.glass)
    if l >= 4: b.pad(2, 29, z1+1, 39, m.road); container(b, 3, 36, 'green_concrete'); container(b, 23, 36, 'light_gray_concrete')
    if l == 4: vent(b, 15, 12, 13); vent(b, 15, 12, 23)
    if l >= 5:                                                      # glazed ridge with lights inside
        for z in range(6, z1-1):
            end = z in (6, z1-2)
            for x in (14, 17): b.put(x, 12, z, m.rib if end or (z-4) % 5 == 0 else m.glass)
            if end or (z-4) % 5 == 2: b.box(15, 16, 12, 12, z, z, m.rib if end else 'glowstone')
            b.box(13, 18, 13, 13, z, z, m.edge)
        b.frame(23, 36, 0, 6, 3, 3); container(b, 0, 0, 'cyan_terracotta'); b.pop()

@hut('craftsmanship/storage/deliveryman', 16, 16, 12)
def deliveryman(b, l, m):
    z1 = pick(l, 11, 12, 12, 13, 13); g = pick(l, 'gravel', 'gravel', 'smooth_stone')
    if l >= 2:                                                      # dispatch office beside the bay
        flat(b, 9, 14, 6, z1, m, 3, step=5, lights=False); hang(b, 11, 3, 9)
        b.box(10, 13, 1, 3, 6, 6, m.wall); b.put(10, 2, 6, m.glass); door(b, 12, 6); sign(b, 13, 2, 5)
    if l == 1:                                                      # timber shed, open to the front and one side
        gable(b, 2, 9, 4, z1, m, 'z', 4, open_=True, floor=g); b.box(6, 6, 1, 3, 4, 4, AIR); sign(b, 9, 2, 3)
        b.box(3, 8, 1, 3, z1, z1, m.wall); b.box(9, 9, 1, 2, 5, z1-1, m.wall)
    elif l == 2: gable(b, 2, 9, 4, z1, m, 'z', 4, floor=g, step=6)
    else: flat(b, 2, 9, 4, z1, m, 5, floor=g, step=6); vent(b, 4, 7, 9); vent(b, 7, 7, 9)
    if l >= 2: portal(b, 3, 8, 4, 4, m); door(b, 9, 10, 'west'); b.put(9, 3, 10, m.top)
    # bay: hut and shelves along the east wall, vehicle in the middle
    b.hut(8, 7, 'deliveryman', 'west'); b.put(8, 1, 8, 'barrel[facing=up]')
    Row(b, 'E', 3, 8, 5, z1-1, m, 4).add('r2 _ r4 b4', l); Row(b, 'W', 3, 8, 5, z1-1, m, 5).add('b b2', l)
    if l < 3: cart(b, 4, 6)
    elif l == 3: jeep(b, 4, 6)
    else: truck(b, 4, 5)
    if l >= 2: Row(b, 'W', 10, 13, 7, z1-1, m).add('R3 _ _ C', l); Row(b, 'E', 10, 13, 7, z1-1, m).add('_ b D K3 K3', l)
    # front yard and roof
    if l >= 4: b.pad(2, 14, 1, 3, m.road); hazard(b, 2, 14, 0); flood(b, 1, 3, 7, 'north')
    b.pad(3, 8, 0 if l < 4 else 1, 3, m.road)
    if l >= 2: b.pad(12, 12, 0 if l < 4 else 1, 5, m.pad)
    if l >= 3: b.pad(3, 3, 1, 3, 'yellow_concrete'); b.pad(8, 8, 1, 3, 'yellow_concrete')
    if l == 1: lamp_post(b, 12, 3); crates(b, 11, 8, 4)
    if l == 2: lamp_post(b, 10, 2)
    if l == 4: mast(b, 11, 10, 5, 5)
    if l >= 5:                                                      # radio room over the office, reached by ladder
        b.frame(0, 0, 0, 16, 16, 4); flat(b, 9, 14, 8, z1, m, 3, step=4, lights=False); b.shell(9, 14, 0, 0, 8, z1, m.top); b.box(10, 13, 2, 2, 8, 8, m.glass)
        lamp(b, 11, 3, 10); Row(b, 'F', 10, 13, 9, z1-1, m).add('O E K c', l); b.put(11, 1, 10, 'dark_oak_stairs[facing=south]'); b.pop()
        b.box(13, 13, 1, 5, z1-1, z1-1, 'ladder[facing=north]'); mast(b, 13, 12, 9, 2)
        b.pad(2, 14, 14, 15, m.pad); crates(b, 3, 14, 5); crates(b, 6, 14, 3, 1); b.put(4, 2, 14, 'lantern')

# ---------- metallurgy
@hut('craftsmanship/metallurgy/blacksmith', 16, 24, 12)
def blacksmith(b, l, m):
    z1 = pick(l, 11, 13, 15, 18, 20); q = 'cobblestone' if l < 3 else 'stone_bricks'
    mound(b, 3, 12, 4, z1, m); b.box(3, 12, 7, 7, 4, 4, m.edge); apron(b, l, m, 1, 14, 3, 6, 9)
    if l < 5:                                                       # heavy door frame standing out of the retaining wall
        for x in (6, 9):
            if l < 4: b.box(x, x, 1, 2, 3, 3, m.rib)
            else: striped(b, x, 3, 2, 1)
            b.put(x, 4, 3, 'lantern')
        b.box(6, 9, 3, 3, 3, 4, m.top); door2(b, 7, 4); sign(b, 9, 2, 2)
    else:                                                           # blast doors rolled back
        portal(b, 6, 9, 3, 4, m); b.box(2, 13, 5, 5, 3, 3, m.edge); sign(b, 12, 2, 2)
        for x in (2, 11): b.box(x, x+2, 1, 4, 3, 3, 'gray_concrete'); b.box(x+1, x+1, 1, 4, 3, 3, m.rib)
    # forge line on the west wall
    b.hut(4, 6, 'blacksmith', 'east'); b.put(4, 1, 7, 'crafting_table')
    b.box(4, 4, 1, 4, 9, 10, 'cobblestone' if l < 3 else 'bricks'); b.put(4, 1, 9, 'furnace[facing=east]'); stack(b, 4, 9, 7, pick(l, 8, 9, 9, 10, 10), q)
    if l >= 3: b.put(4, 1, 10, 'blast_furnace[facing=east]'); b.put(6, 1, 10, 'anvil[facing=north]')
    b.put(4, 1, 8, 'barrel[facing=up]'); Row(b, 'W', 4, 11, 11, z1-1, m).add('W3 G2 S3 b3 _ R4 b5 b5', l); boards(b, 4, (6, 7), 'east')
    if l >= 3: boards(b, 4, (12, 13), 'east'); boards(b, 11, (6, 7, 9, 10, 12, 13), 'west')
    if l >= 3:
        for x, z in ((5, 6), (7, 10), (5, 12)): b.tag(x, 1, z, 'work')
    # stores on the east wall, from level 4 behind a barred arms cage
    Row(b, 'E', 4, 11, 5, z1-1, m, 1).add('R _ R2 _ R3 _ _ RR4 RR5', l); seat(b, 11, 8, 'east', m)
    if l >= 4:
        b.box(4, 11, 1, 3, 15, 15, 'iron_bars'); b.box(4, 11, 4, 4, 15, 15, m.rib); b.box(6, 9, 1, 3, 15, 15, m.rib); b.box(7, 8, 1, 3, 15, 15, AIR)
    if l >= 5: pallet(b, 7, 18, 2, 3)
    for z in range(7, z1, 4):
        if l < 4: hang(b, 8, 4, z)
        else: b.box(7, 8, 5, 5, z-1, z-1, m.sky)                    # never where a lamp of the level before hangs (rule 15)
    # yard and roof
    for x in (2, 13):
        if l in (2, 3): lamp_post(b, x, 2)
    for x, z, n in ((1, 2, 4), (14, 2, 5)):
        if l >= n: flood(b, x, z, 8, 'north')
    for z, n in ((12, 3), (16, 4), (8, 5)):
        if l >= n: vent(b, 9, 7, z)

@hut('craftsmanship/metallurgy/mechanic', 24, 24, 13)
def mechanic(b, l, m):
    z1 = pick(l, 13, 15, 16, 18, 18); g = pick(l, 'gravel', 'gravel', 'smooth_stone')
    if l < 3:                                                       # timber garage with one bay
        gable(b, 2, 11, 5, z1, m, 'z', 5, floor=g, win=False); b.put(6, 7, 11, 'lantern[hanging=true]')
        for z in (7, 8, 11): b.box(2, 2, 2, 3, z, z, m.glass); b.box(11, 11, 2, 3, z, z, m.glass)
    else:                                                           # two bays with a passage between them
        flat(b, 2, 20, 5, z1, m, 6, floor=g, step=6, lights=False)
        b.box(11, 11, 1, 6, 6, z1-1, m.wall); b.box(11, 11, 1, 3, 13, 14, AIR); b.box(11, 11, 4, 4, 13, 14, m.top)
        for x in (7, 15):
            for z in (6, 14):
                if l < 4: b.put(x, 6, z, 'lantern[hanging=true]')
                else: b.box(x, x+1, 7, 7, z+1, z+1, m.sky)       # never where a lamp of the level before hangs (rule 15)
    for k, x in enumerate((3, 12) if l > 2 else (3,)):
        b.pad(x, x+7, 0, 4, m.road); portal(b, x, x+7, 5 if l > 2 else 4, 5, m)
        if l > 2: text(b, str(k+1), x+3, 0)
    sign(b, 11, 2, 4)
    # first bay: hut and benches on the west wall, parts racks on the east wall, lift from level 3
    b.hut(3, 8, 'mechanic', 'east'); b.put(3, 1, 9, 'crafting_table'); b.tag(4, 1, 8, 'work'); b.tag(4, 1, 11, 'work')
    Row(b, 'W', 3, 10, 11, z1-1, m).add('S2 b G2 A3 _ b4', l); Row(b, 'E', 3, 10, 7, z1-1, m).add('R _ R2 _ _ _ _ R4', l); seat(b, 10, 12, 'east', m); boards(b, 3, (9, 10) if l < 3 else (9, 10, 11, 12), 'east')
    if l == 1: cart(b, 6, 7)
    elif l == 2: jeep(b, 6, 7)
    else: lift(b, 5, 8); b.tag(7, 1, 10, 'work')
    # second bay: engine hoist, machine tools on the east wall
    if l >= 3:
        jeep(b, 15, 8); b.box(12, 19, 6, 6, 8, 8, 'yellow_concrete'); b.box(16, 16, 4, 5, 8, 8, 'chain[axis=y]'); b.put(16, 3, 8, 'smooth_stone')
        Row(b, 'W', 12, 19, 7, z1-1, m).add('R _ R4', l); Row(b, 'E', 12, 19, 7, z1-1, m).add('b BF C _ T b _ B4 b4', l); tyres(b, 13, z1-1, (2, 3, 1))
        vent(b, 4, 8, 10); vent(b, 18, 8, 10)
    else: lamp_post(b, 13, 3); crates(b, 13, 7, 2+2*l)
    # yard and roof
    if l >= 3: post(b, 11, 1, m)
    if l >= 4: post(b, 10, 21, m); post(b, 20, 19, m)
    if l >= 5: post(b, 23, 1, m)
    if l < 3: post(b, 2, 2, m)
    if l == 2: tyres(b, 13, 11, (2, 1))
    if l >= 4:
        b.pad(11, 11, 0, 4, m.road); b.pad(2, 20, z1+1, 22, m.pad)
        crates(b, 3, 20, 6); tyres(b, 6, 20, (3, 2, 3, 1)); tyres(b, 7, 21, (2, 1)); container(b, 13, 20, 'green_concrete', 7)
    if l >= 5:                                                      # roof lantern over both bays, parking strip with a truck
        b.shell(6, 16, 8, 9, 8, 12, m.glass); b.box(5, 17, 10, 10, 7, 13, m.edge); b.box(8, 9, 8, 8, 10, 10, m.sky); b.box(13, 14, 8, 8, 10, 10, m.sky)
        for x in (6, 11, 16): b.box(x, x, 8, 9, 8, 8, m.rib); b.box(x, x, 8, 9, 12, 12, m.rib)
        b.pad(20, 23, 0, 4, m.road); b.pad(21, 23, 5, 14, m.road); truck(b, 21, 6); flood(b, 22, 17, 9, 'north')

@hut('craftsmanship/metallurgy/smeltery', 16, 24, 18)
def smeltery(b, l, m):
    z1 = 8+2*l; low = l < 3; w = 'cobblestone' if low else 'stone_bricks'
    if low: gable(b, 2, 13, 4, z1, m, 'z', 4, floor='cobblestone'); b.put(7, 7, z1-1, 'lantern[hanging=true]')
    else: flat(b, 2, 13, 4, z1, m, 6, step=5)
    fdoor(b, 7, 4, m, n=2); sign(b, 9, 2, 3); apron(b, l, m, 2, 13, 3, 6, 9); door2(b, 7, z1, 'north'); b.pad(7, 8, z1+1, 18, m.pad)
    # one furnace per level in the hearth on the west wall, smokestacks outside
    hearth(b, 3, 5, l, 'east', 'cobblestone' if low else 'bricks', 'cobblestone' if low else 'brick')
    for z, y, n in ((7, pick(l, 8, 10, 11, 13, 14), 1), (12, pick(l, 0, 0, 10, 12, 13), 3), (17, 14, 5)):
        if l >= n: stack(b, 1, z, 0, y, w, 'red_concrete' if l >= 4 else None)
    Row(b, 'E', 3, 12, 5, z1-1, m).add('H@smeltery C R2 _ R3 _ R4 _ R5', l); b.put(3, 1, z1-1, 'cobbled_deepslate')
    if l == 1: b.box(12, 12, 1, 1, 8, 9, 'spruce_planks'); b.put(12, 2, 9, 'spruce_planks')
    # casting floor with a ladle on the crane beam, the pour glows from level 4
    if l >= 3:
        b.box(3, 12, 6, 6, 9, 9, 'yellow_concrete'); b.box(8, 8, 4, 5, 9, 9, 'chain[axis=y]'); b.put(8, 3, 9, 'cauldron'); b.pad(7, 9, 8, 11, 'sand')
        for x, z in ((7, 8), (9, 8), (7, 10), (9, 10)): b.put(x, 0, z, 'smooth_stone')
    if l >= 4:
        for x, z in [(5, z) for z in range(6, 5+2*l)]+[(6, 9), (7, 9), (8, 9), (8, 10)]: b.put(x, -1, z, 'glowstone'); b.put(x, 0, z, 'orange_stained_glass')
    # roof and ore yard
    if l == 3: vent(b, 6, 8, 8); vent(b, 10, 8, 8)
    for z, n in ((6, 4), (10, 4), (14, 5)):
        if l >= n: sawtooth(b, 4, 12, z, 8, m)
    b.pad(1, 14, 19, 23, 'coarse_dirt' if low else m.pad); bins(b, 20, ('granite', 'cobbled_deepslate', 'gravel')[:l], 'spruce_planks' if low else 'smooth_stone')
    if l == 1: crates(b, 10, 20, 4)
    if l >= 4: post(b, 14, 19, m); post(b, 14, 1, m)
    post(b, 9, 19, m)

# ---------- masonry
@hut('craftsmanship/masonry/stonesmeltery', 16, 24, 16)
def stonesmeltery(b, l, m):
    z1 = 8+2*l; low = l < 3; q = 'cobblestone' if low else 'mud_bricks'; w = 'cobblestone' if low else 'bricks'; band = 'white_concrete' if l >= 4 else None
    top = gable(b, 2, 12, 4, z1, m, 'z', 4, step=6); b.put(7, 7, z1-1, 'lantern[hanging=true]' if l != 3 else AIR)     # level 3 would hang it from a skylight that is swapped at level 4 (rule 15)
    if l >= 2:
        b.shell(2, 12, 1, 1, 4, z1, 'stone_bricks')
        for z in range(8, z1, 5): b.put(7, top[7], z, m.sky)
    fdoor(b, 7, 4, m); sign(b, 8, 2, 3); apron(b, l, m, 2, 12, 3, 6, 8); fdoor(b, 7, z1, m, 'north'); b.pad(7, 7, z1+1, 19, m.pad)
    # one furnace per level in the hearth on the east wall, smokestacks outside
    hearth(b, 11, 5, l, 'west', q, 'cobblestone' if low else 'mud_brick'); stack(b, 14, 7, 0, pick(l, 8, 9, 11, 12, 13), w, band)
    if l >= 4: stack(b, 14, 13, 0, l+6, w, band)
    Row(b, 'W', 3, 11, 5, z1-1, m).add('H@stonesmeltery C R2 _ R3 _ R4 _ R5', l); seat(b, 3, 9, 'west', m); b.put(11, 1, z1-1, 'cobbled_deepslate')
    if l == 1: b.box(3, 3, 1, 1, 7, 8, 'cobblestone'); b.put(3, 2, 8, 'cobblestone')
    if l >= 4: b.box(5, 6, 1, 1, 12, 13, 'stone_bricks'); b.put(5, 2, 13, 'stone_bricks')
    if l >= 5: b.box(5, 6, 1, 1, 15, 16, 'bricks'); b.put(6, 2, 15, 'bricks')
    # kiln yard with fired stone set out to cool
    b.pad(1, 14, 19, 23, 'coarse_dirt' if low else m.pad)
    post(b, 9, 20, m)
    if l >= 4: post(b, 1, 1, m); post(b, 13, 1, m)
    if l >= 2: kiln(b, 3, 21, q, 'cobblestone_wall' if low else 'brick_wall')
    if l >= 4: kiln(b, 12, 21, q, 'brick_wall')
    else: pile(b, 10, 14, 19, 23, 'cobblestone', 2)
    if l >= 3: b.box(6, 6, 1, 1, 21, 23, 'smooth_stone'); b.box(6, 6, 2, 2, 22, 23, 'smooth_stone'); b.box(8, 8, 1, 2, 22, 23, 'stone_bricks')
    if l >= 5:
        b.box(9, 9, 1, 1, 22, 23, 'bricks'); flood(b, 14, 17, 8, 'south')
        for z in range(6, z1-1):                                    # raised ridge vent
            for x in (6, 8): b.put(x, 8, z, m.rib if z % 5 == 1 else 'iron_bars')
            b.box(5, 9, 9, 9, z, z, m.edge)

@hut('craftsmanship/masonry/stonemason', 16, 24, 13)
def stonemason(b, l, m):
    z1 = 9+2*l; quonset(b, 1, 9, 3, z1, m); fdoor(b, 5, 3, m); sign(b, 6, 2, 2); apron(b, l, m, 1, 15, 2, 4, 6)
    b.box(9, 9, 1, 2, 7, 9, m.rib); door(b, 9, 8, 'west')           # side door to the yard
    Row(b, 'W', 2, 8, 4, z1-1, m).add('H@stonemason C _ R2 _ R4 _ R5', l); Row(b, 'E', 2, 8, 4, z1-1, m).add('R T _ _ R3 _ R4 _ b5', l); seat(b, 2, 6, 'west', m)
    b.tag(3, 1, 5, 'work'); b.tag(7, 1, 6, 'work'); b.tag(10, 1, 10, 'stand_out')
    if l >= 4: b.put(5, 1, 12, 'smooth_stone'); b.put(5, 2, 12, 'chiseled_stone_bricks'); b.tag(5, 1, 11, 'work')
    # stone yard: finished work between the crane rails, a clear path along the hall
    b.pad(10, 15, 2, 21, m.pad)
    if l >= 3: b.pad(11, 11, 3, 20, 'polished_deepslate'); b.pad(15, 15, 3, 20, 'polished_deepslate')
    pile(b, 12, 14, 3, 5, 'cobblestone', 2); gantry(b, 11, 15, 11, pick(l, 5, 5, 6, 7, 8), m)
    if l >= 2: b.box(12, 14, 1, 1, 7, 9, 'stone_bricks'); b.box(12, 14, 2, 2, 8, 9, 'stone_brick_stairs[facing=south]')
    if l >= 3: b.box(12, 14, 1, 1, 13, 15, 'polished_andesite'); b.box(12, 13, 2, 2, 14, 15, 'polished_andesite'); b.box(14, 14, 2, 2, 13, 15, 'polished_andesite_slab')
    if l >= 4: b.box(12, 14, 1, 1, 17, 19, 'smooth_stone'); b.box(12, 14, 2, 2, 17, 17, 'smooth_stone'); b.box(12, 13, 2, 2, 18, 18, 'smooth_stone_slab'); flood(b, 13, 22, 8, 'north')
    else: lamp_post(b, 10, 2)
    post(b, 10, 12, m); post(b, 10, 21, m)
    if l >= 4: post(b, 13, 1, m)
    if l >= 5:
        for x in (11, 13, 15): b.box(x, x, 1, 3, 21, 21, 'stone_brick_wall')

@hut('craftsmanship/masonry/crusher', 16, 24, 14)
def crusher(b, l, m):
    z1 = 8+2*l; low = l < 3; H = l+2; y = max(H-1, 3)
    if low: gable(b, 1, 8, 4, z1, m, 'z', 3, step=6)
    else: flat(b, 1, 8, 4, z1, m, 4, step=6); vent(b, 3, 6, 8); vent(b, 6, 6, 11)
    if l >= 4: b.box(4, 5, 5, 5, 8, 8, m.sky); b.box(4, 5, 5, 5, 13, 13, m.sky)     # beside the lamps (rule 15)
    fdoor(b, 4, 4, m); sign(b, 5, 2, 3); apron(b, l, m, 1, 15, 3, 3, 5); door(b, 8, 8, 'west'); b.pad(9, 15, 3, 22, 'gravel' if low else m.pad)
    Row(b, 'W', 2, 7, 5, z1-1, m).add('H@crusher C _ R3 _ R5 _ D4', l); Row(b, 'E', 2, 7, 5, z1-1, m).add('R _ _ b2 R2 _ R4 _ R5', l); seat(b, 2, 7, 'west', m); b.tag(9, 1, 14, 'stand_out')
    # crushing tower on four legs: housing and chute under the deck, feed funnel on top
    for x in (10, 14):
        for z in (6, 10):
            b.box(x, x, 1, H, z, z, m.post)
            if l >= 4: striped(b, x, z, 4)
    b.box(10, 14, H+1, H+1, 6, 10, m.top); b.shell(10, 14, H+2, H+3, 6, 10, 'spruce_planks' if low else 'yellow_concrete'); b.put(12, H+3, 10, AIR)
    b.box(11, 13, y, H, 7, 9, 'polished_andesite'); b.put(12, y-1, 8, 'composter' if low else 'hopper[facing=down]')
    if l < 5: pile(b, 11, 13, 7, 9, 'gravel', 1)
    else: b.pad(9, 14, 1, 10, m.road); truck(b, 11, 2, False); b.box(12, 12, 4, 4, 5, 8, 'gravel')
    # rock pile at the foot of the feed conveyor, crushed stone in bins behind the office
    belt(b, 12, 11, H+3, m); pile(b, 10, 14, min(14+H, 20), 23, 'cobblestone', 2)
    if l >= 2: bins(b, 20, ('gravel', 'sand')[:l-1], 'spruce_planks' if low else 'smooth_stone')
    if l < 4: lamp_post(b, 9, 3)
    else: flood(b, 15, 13, 9, 'west')
    for x, z in ((15, 4), (9, 16), (15, 18)): post(b, x, z, m)

@hut('craftsmanship/masonry/sifter', 16, 16, 12)
def sifter(b, l, m):
    z1 = 8+l; quonset(b, 1, 9, 3, z1, m); fdoor(b, 5, 3, m); sign(b, 6, 2, 2); apron(b, l, m, 1, 15, 2, 4, 6)
    b.box(9, 9, 1, 2, 5, 7, m.rib); door(b, 9, 6, 'west')           # side door to the yard
    Row(b, 'W', 2, 8, 4, z1-1, m).add('H@sifter C _ R r4', l); Row(b, 'E', 2, 8, 4, z1-1, m).add('M r _ R3 _ R4 r5', l); seat(b, 2, 6, 'west', m); b.tag(10, 1, 7, 'stand_out')
    b.pad(10, 15, 2, 14, 'coarse_dirt' if l < 3 else m.pad)
    if l < 3:                                                       # upright screens to throw sand through
        for z in (4, 8)[:l]:
            for x in (11, 14): b.box(x, x, 1, 3, z, z, m.post)
            b.box(12, 13, 1, 2, z, z, 'iron_bars'); b.box(11, 14, 4, 4, z, z, m.top); pile(b, 12, 13, z+1, z+2, 'sand', 1)
    else:                                                           # screening drum held in frames on legs, sifted sand underneath
        e = 6+l
        for x, y in ((12, 3), (13, 3), (11, 4), (14, 4), (12, 5), (13, 5)): b.box(x, x, y, y, 4, e, 'iron_bars')
        for z in (4, 7, e): b.box(11, 14, 3, 3, z, z, m.top); b.box(11, 14, 5, 5, z, z, m.top); b.put(11, 4, z, m.top); b.put(14, 4, z, m.top)
        for z in (4, e): b.box(11, 11, 1, 2, z, z, m.post); b.box(14, 14, 1, 2, z, z, m.post)
        pile(b, 12, 13, 4, e-1, 'sand', 1)
    if l >= 4: b.box(11, 15, 6, 6, 3, 5, m.top); b.shell(11, 15, 7, 8, 3, 5, 'yellow_concrete'); b.box(12, 14, 7, 7, 4, 4, 'sand')       # feed hopper, filled so nobody gets stuck inside
    if l >= 5: b.put(15, 8, 5, AIR); belt(b, 15, 6, 8, m); flood(b, 10, 14, 8, 'north')
    else: lamp_post(b, 10, 14)
    post(b, 15, 2, m)
    if l >= 5: b.put(14, 0, 7, 'glowstone')                         # light under the drum
    pile(b, 11, 14, 12 if l < 5 else 13, 14, 'gravel', 1)
