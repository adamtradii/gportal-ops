"""Schools and research (education/), signals, cemetery, memorial and portal bunker (mystic/)."""
from shapes import *
REG = []
def hut(path, w, d, h, levels=5, f=1):
    def deco(fn): REG.append((path, w, d, h, levels, f, fn)); return fn
    return deco
def pick(l, *v): return v[min(l, len(v))-1]

def apron(b, l, m, x0, x1, z1, cx0, cx1):
    """path to the door, a paved hazard-striped apron from level 4"""
    if l >= 4: b.pad(x0, x1, 0, z1, m.road); hazard(b, x0, x1, 0)
    b.pad(cx0, cx1, 0, z1, m.pad)

# ---------- small parts
LEAF = 'spruce_leaves[persistent=true]'                                    # leaves that stay without a trunk
INK = {'g': 'green_concrete', 's': 'light_blue_concrete', 'w': 'white_concrete', 'k': 'black_concrete', 'y': 'yellow_concrete', 'r': 'red_concrete'}
WORLD = ('gggwsgggg', 'sggssgggs', 'ssgssgssg')                            # wall map of the world, land and sea
def seat(b, x, z, f, m, tag='sit', y=1):
    """chair with its back to side f"""
    b.put(x, y, z, f'{m.chair}_stairs[facing={f}]'); b.tag(x, y, z, tag)
def picture(b, wall, fix, a, y, rows):
    """coloured rows on a room wall (F B W E = front, back, west, east); a is the left end as seen from inside the room"""
    for r, row in enumerate(rows):
        for c, ch in enumerate(row):
            k = a+c if wall in 'FE' else a-c; x, z = (k, fix) if wall in 'FB' else (fix, k); b.put(x, y+len(rows)-1-r, z, INK[ch])
def ribs(b, pts, y0, y1, m):
    for x, z in pts: b.box(x, x, y0, y1, z, z, m.rib)
def rooflights(b, x0, x1, z0, z1, y):
    """small lamps on the corners of a flat roof, keeps monsters off it"""
    for x in (x0, x1):
        for z in (z0, z1): b.put(x, y, z, 'lantern')
def low_lamp(b, x, z):
    """knee-high path light"""
    b.put(x, 0, z, 'stone_bricks'); b.put(x, 1, z, 'stone_brick_wall'); b.put(x, 2, z, 'lantern')
def conifer(b, x, z, h=6):
    """slim evergreen"""
    b.put(x, 0, z, 'grass_block'); b.box(x, x, 1, h-1, z, z, 'spruce_log[axis=y]'); b.put(x, h, z, LEAF)
    for y in range(2, h):
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                if abs(dx)+abs(dz) == 1 or (abs(dx)+abs(dz) == 2 and y % 2 == 0 and y < h-1): b.put(x+dx, y, z+dz, LEAF)
def bed(b, x0, x1, z0, z1, flowers, step=2):
    """flower bed: every step-th cell planted"""
    b.pad(x0, x1, z0, z1, 'grass_block')
    for x in range(x0, x1+1):
        for z in range(z0, z1+1):
            if (x+z) % step == 0: b.put(x, 1, z, flowers[(x+z)//step % len(flowers)])
def bench(b, x, z, along, spec, y=1, top='polished_andesite'):
    """row of worktops and shelves from x,z towards the given side, one letter per block"""
    dx, dz = STEP[along]
    on = {'P': 'brewing_stand', 'f': 'potted_fern', '*': 'lantern', 'p': 'flower_pot', 'r': 'note_block', 's': 'lime_stained_glass', 'c': 'grindstone[face=floor,facing=north]'}
    one = {'w': 'water_cauldron[level=3]', 'm': 'composter', 'C': 'crafting_table', 'M': 'cartography_table', 'b': 'barrel[facing=up]', 'S': 'bookshelf', 'N': 'note_block'}
    for k, c in enumerate(spec):
        a, q = x+dx*k, z+dz*k
        if c in one: b.put(a, y, q, one[c])
        elif c in 'KT': b.box(a, a, y, y+1, q, q, 'bookshelf') if c == 'K' else tube(b, a, y, q)
        elif c != '_':
            b.put(a, y, q, top)
            if c in on: b.put(a, y+1, q, on[c])
def tube(b, x, y, z, q='lime_stained_glass'):
    """glass specimen column"""
    b.put(x, y, z, 'polished_deepslate'); b.box(x, x, y+1, y+2, z, z, q); b.put(x, y+3, z, 'polished_deepslate_slab')
def panel(b, x, y, z, r=4, foot=2):
    """curved radar panel on a mast, looking north; the bent outer columns overlap so it stays one piece"""
    b.box(x, x, y, y+foot, z, z, 'polished_deepslate')
    for k in range(-r, r+1):
        a = abs(k)
        for q in range(3):
            if a == r and q != 1: continue
            for s in (0,) if a < r-1 else (0, -1) if a == r-1 else (-1,): b.put(x+k, y+foot+q, z+s, 'red_concrete' if q == 1 and k % 2 == 0 else 'white_concrete')
def dish(b, x, y0, z, r=3, minz=0):
    """round dish tilted up to the north, standing on y0; nothing is put north of minz"""
    y = y0+r; b.box(x, x, y0, y-1, z+1, z+1, 'polished_deepslate'); inside = lambda u, v: u*u+v*v <= r*r+r*.7
    for v in range(-r, r+1):
        for u in range(-r, r+1):
            if not inside(u, v): continue
            rim = not all(inside(u+a, v+c) for a, c in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            for s in (-1, 0, 1) if rim else (0, 1):
                if z+v+s >= minz: b.put(x+u, y+v, z+v+s, 'light_gray_concrete' if s == 1 else 'white_concrete')
    for q in ((x, y, z-1), (x, y+1, z-1), (x, y+1, z-2)): b.put(*q, 'polished_deepslate_wall')
    b.put(x, y+2, z-2, 'red_concrete')

# ---------- school
def bus(b, x, z):
    """yellow school bus, 7 long and 3 wide, nose to the west"""
    Y, W = 'yellow_concrete', 'gray_stained_glass'
    b.box(x, x+6, 1, 1, z+1, z+1, 'polished_deepslate')
    for q in (z, z+2):
        for k in range(7): b.put(x+k, 1, q, 'black_concrete' if k in (1, 5) else 'polished_deepslate_slab[type=top]')
    b.box(x, x+6, 2, 2, z, z+2, Y); b.box(x+2, x+6, 3, 3, z, z+2, W); b.box(x+3, x+5, 3, 3, z+1, z+1, 'green_wool')
    b.put(x+6, 3, z, Y); b.put(x+6, 3, z+2, Y); b.box(x+2, x+6, 4, 4, z, z+2, Y)
def swing(b, x, z):
    """two-seat swing along x, 5 wide"""
    for k in (0, 4): b.box(x+k, x+k, 1, 3, z, z, 'spruce_fence')
    b.box(x, x+4, 4, 4, z, z, 'spruce_log[axis=x]')
    for k in (1, 3): b.box(x+k, x+k, 2, 3, z, z, 'iron_bars'); b.put(x+k, 1, z, 'spruce_trapdoor[half=top]')          # no chains: rule 17

@hut('education/school', 16, 24, 17)
def school(b, l, m):
    x0, x1 = pick(l, (3, 12), (2, 13), (1, 14)); rows = pick(l, 1, 2, 2, 3); big = l >= 3; z1 = 11+2*rows+big; H = 4 if big else 3; zb = z1-1; mid = (6+z1)//2
    b.pad(6, 9, 0, 5, m.pad)
    if l >= 2:                                                             # fenced yard behind, one more thing to play with every level
        b.pad(1, 14, z1, 22, 'grass_block'); fence_line(b, [(x0-1, z1), (0, z1), (0, 23), (15, 23), (15, z1), (x1+1, z1)]); gate(b, 7, 23); b.pad(1, 3, 20, 22, 'sand')
        flagpole(b, 5, 4, 9, False)
        for x in (3, 4, 11, 12): b.put(x, 0, 5, 'grass_block'); b.put(x, 1, 5, ('poppy', 'oxeye_daisy')[x % 2] if l < 4 else LEAF)
    top = gable(b, x0, x1, 6, z1, m, 'x', H, win=False, lights=False); fdoor(b, 7, 6, m, n=2); sign(b, 9, 2, 5)
    hi = 3 if big else 2
    for x in (x0+2, x0+3, x1-3, x1-2): b.box(x, x, 2, hi, 6, 6, m.glass)
    for z in (8, 9, z1-3, z1-2):
        b.box(x0, x0, 2, hi, z, z, m.glass)
        if z > 9 or not big: b.box(x1, x1, 2, hi, z, z, m.glass)
    for x in (x0, x1):
        if big: b.box(x, x, 1, H, mid, mid, m.rib); b.put(x, H+2, mid, 'iron_bars')
    lamps = [(x, z) for x in ((5, 10) if l < 2 else (4, 11)) for z in ((9,) if l < 2 else (8, 12) if l < 4 else (8, 12, 16))]
    for x, z in lamps:
        y = top[z]-1 if l < 2 else 4; b.box(x, x, y+1, top[z]-1, z, z, 'chain[axis=y]' if z > 8 else m.roof); b.put(x, y, z, 'lantern[hanging=true]')     # z 8: under the roof itself at level 2 (rule 15)
    b.put(11 if l > 1 else 8, H, z1+1, 'lantern[hanging=true]')               # under the back eave
    # class: rows of desks facing the blackboard on the back wall
    b.hut(4, 7, 'school', 'south'); b.put(10, 1, 7, 'barrel[facing=up]')
    for r in range(rows):
        for x in (4, 6, 9, 11): seat(b, x, 9+2*r, 'north', m); b.put(x, 1, 10+2*r, m.desk)
    if big: seat(b, 12, 13, 'north', m); b.put(12, 1, 14, m.desk)          # one more desk beside the rows
    if l < 4: low_lamp(b, 5, 1)                                            # by the path (the street pad takes over later)
    b.box(5, 10, 1, 1, zb, zb, m.desk); b.box(5, 10, 2, 3, zb, zb, 'black_concrete')
    for x in (4, 11): b.box(x, x, 1, min(l, 2), zb, zb, 'bookshelf')
    b.put(9, 1, zb-1, 'lectern[facing=north]')
    if l >= 2: b.put(11, 1, 7, 'blockminecoloniesrack[facing=south]'); fdoor(b, 12, z1, m, 'north')
    if big:
        b.put(12, 1, 7, 'bookshelf'); b.put(13, 1, 7, 'potted_fern'); b.put(2, 1, 7, m.desk); b.put(2, 2, 7, 'potted_fern')
        b.box(2, 2, 1, 2, 10, z1-4, 'bookshelf'); b.box(2, 2, 1, 1, 8, 9, m.desk); b.put(2, 1, zb, 'barrel[facing=up]')
        n = 6 if l == 3 else 8; bench(b, 13, 8, 'south', 'SbSbSbSb'[:n]); picture(b, 'E', 13, 8, 2, [r[:n] for r in WORLD])
        b.put(6, 1, zb-1, m.desk); b.put(6, 2, zb-1, 'lantern')
        b.box(5, 10, 4, 4, 4, 5, m.top); b.pad(1 if l > 3 else 5, 14 if l > 3 else 10, 4, 4, m.pad); b.pad(5, 10, 5, 5, m.pad); ribs(b, [(5, 4), (10, 4)], 1, 3, m); b.put(8, 3, 4, 'lantern[hanging=true]')
        swing(b, 10, 21)
    if l >= 2:
        for x in (0, 15): b.put(x, 2, 23, 'lantern')                       # yard corners
    if l >= 4:                                                             # bus stop and ball court
        b.pad(0, 15, 1, 3, m.road); b.pad(0, 15, 0, 0, 'smooth_stone'); b.pad(6, 8, 1, 1, 'white_concrete'); b.pad(6, 8, 3, 3, 'white_concrete'); bus(b, 9, 1)
        b.box(7, 8, 1, 1, 7, zb-2, 'green_carpet'); b.pad(5, 9, 19, 22, 'gray_concrete'); b.pad(5, 9, 21, 21, 'white_concrete')
        b.box(6, 8, 3, 4, z1, z1, 'white_concrete'); b.put(7, 3, z1+1, 'hopper[facing=down]')
    if l >= 5:                                                             # clock tower over the porch
        b.shell(6, 9, 5, 9, 4, 7, 'white_concrete'); ribs(b, [(x, z) for x in (6, 9) for z in (4, 7)], 10, 11, m); b.box(7, 8, 7, 8, 4, 4, 'white_stained_glass'); b.box(7, 8, 6, 8, 5, 6, 'glowstone')
        b.box(6, 9, 9, 9, 4, 7, m.top); b.box(5, 10, 12, 12, 3, 8, m.edge); b.box(6, 9, 12, 12, 4, 7, m.roof); b.box(7, 8, 13, 13, 5, 6, m.roof); b.put(7, 11, 5, 'lantern[hanging=true]')
        b.put(7, 14, 5, 'lightning_rod[facing=up]')
        for x in (0, 15): b.put(x, 2, z1, 'lantern')
        b.box(2, 2, 1, 1, 8, 9, 'polished_andesite'); b.put(2, 2, 8, 'brewing_stand'); b.put(2, 2, 9, 'potted_fern'); b.put(3, 1, zb, 'water_cauldron[level=3]')

# ---------- library
def portico(b, m, x0, x1, z0, z1, y, posts):
    """pitched green porch on columns, gable end to the road; y is the beam height"""
    b.box(x0, x1, y, y, z0, z1, m.top)
    for x in posts: b.box(x, x, 1, y-1, z0, z0, 'smooth_stone'); b.put(x, 1, z0, m.post); b.put(x, y-1, z0, m.post)
    for x in (x0+2, x1-2): b.put(x, y-1, z0+1, 'lantern[hanging=true]')
    k = 0
    while x0+2*k < x1-2*k:
        b.box(x0+2*k, x1-2*k, y+1+k, y+1+k, z0, z1, m.roof); b.box(x0+2*k+1, x1-2*k-1, y+1+k, y+1+k, z0, z0, 'stone_bricks'); k += 1

@hut('education/library', 24, 24, 14)
def library(b, l, m):
    x0, x1 = pick(l, (5, 18), (4, 19), (2, 21)); z1 = pick(l, 11, 13, 15, 18, 21); big = l >= 3; zb = z1-1; H = pick(l, 3, 3, 5, 5, 9)
    b.pad(10, 13, 0, 3, m.pad)
    n0, n1 = pick(l, (7, 8), (8, 10), (9, 11), (9, 13), (9, 14))              # the long reading table
    if not big:
        top = gable(b, x0, x1, 4, z1, m, 'z', H, win=False, lights=False); fdoor(b, 11, 4, m, n=2); sign(b, 13, 2, 3)
        for x in (x0+2, x0+3, x1-3, x1-2): b.put(x, 2, 4, m.glass)
        for x in (11, 12): b.box(x, x, 2, 3, z1, z1, m.glass); b.put(x, 5, 4, m.glass)
        for z in range(6, z1-2):
            if z % 4 in (2, 3): b.put(x0, 2, z, m.glass); b.put(x1, 2, z, m.glass)
        for x in (8, 15):
            for z in ((7,) if l < 2 else (8, 11)): k = x if l < 2 else x-1 if x < 9 else x+1; b.put(k, top[k]-1, z, 'lantern[hanging=true]')     # level 2: where the pillars of level 3 come (rule 15)
        for x in range(x0+1, x1):                                          # shelves along the back, plants by the window
            if x < 9 or x > 14: b.box(x, x, 1, 2, zb, zb, 'bookshelf')
            elif x in (10, 13): b.put(x, 1, zb, 'barrel[facing=up]')
        for x in (9, 14): b.put(x, 1, zb, m.desk); b.put(x, 2, zb, 'potted_fern')
        b.put(16, 1, 5, 'cartography_table'); b.put(15, 1, 5, 'barrel[facing=up]')
        if l == 2:
            for x in (5, 18): b.box(x, x, 1, 2, 9, 9, 'bookshelf')
            for x in (7, 8, 15, 16): b.put(x, 0, 2, 'grass_block'); b.put(x, 1, 2, ('poppy', 'oxeye_daisy')[x % 2])
    else:
        infill = 'green_terracotta'; bays = [z for z in (8, 11, 14, 17) if z < zb-1]; floors = ((2, 3),) if l < 5 else ((2, 3), (7, 8))
        flat(b, x0, x1, 4, z1, m, H, wall='stone_bricks', win=False, lights=False); fdoor(b, 11, 4, m, n=2); sign(b, 13, 2, 3)
        def window(x, z, up=True):                                         # glass with green panels above and below
            b.box(x, x, 2, H, z, z, infill)
            for y0, y1 in floors[:None if up else 1]: b.box(x, x, y0, y1+(l < 5), z, z, m.glass)
        for z in [6]+[z+1 for z in bays]+[z+2 for z in bays]: window(x0, z); window(x1, z)
        for x in (4, 5, 18, 19): window(x, 4)
        for x in (8, 9, 14, 15): window(x, 4, False)                       # the porch roof covers the upper ones
        for x in (5, 18): window(x, z1)
        ribs(b, [(x, z) for x in (x0, x1) for z in bays]+[(x, z) for x in (7, 16) for z in (4, z1)], 1, H, m)
        for z in bays:                                                     # a book stack at every rib
            for x in (3, 4, 5, 6, 17, 18, 19, 20): b.box(x, x, 1, 2 if l < 4 else 3, z, z, 'bookshelf')
            for x in (7, 16): b.box(x, x, 1, min(H, 5), z, z, m.rib)
        for x in (3, 4, 19, 20): b.box(x, x, 1, 2 if l < 4 else 3, zb, zb, 'bookshelf')
        for x in (5, 6, 17, 18): b.put(x, 1, zb, m.desk)
        if l >= 4: b.box(19, 20, 1, 3, 7, 7, 'bookshelf')                  # one more short stack by the east wall
        for x in (5, 18): b.put(x, 2, zb, 'potted_fern')
        b.box(8, 15, 1, 1, zb, zb, m.desk); picture(b, 'B', zb, 15, 2, [r[:8] for r in WORLD])
        b.put(3, 1, 5, 'barrel[facing=up]'); b.put(3, 1, 7, 'cartography_table'); b.put(4, 1, 7, 'barrel[facing=up]')
        b.put(19, 1, 5, 'cartography_table'); b.put(20, 1, 5, 'potted_fern'); b.put(17, 1, 7, 'lectern[facing=west]')
        for x in (5, 18) if l < 5 else ():
            for z in [6]+[z+1 for z in bays]: b.put(x, H, z, 'lantern[hanging=true]')
        for x in (4, 5, 6, 17, 18, 19): b.put(x, 0, 2, 'grass_block'); b.put(x, 1, 2, LEAF)
        b.pad(8, 15, z1+1, z1+1, 'grass_block'); b.box(8, 15, 1, 1, z1+1, z1+1, LEAF)
        if l < 5: b.box(8, 15, 5, 5, z1, z1, m.glass)
    if l >= 2: b.put(5, 1, 5, 'blockminecoloniesrack[facing=south]')
    if big: rooflights(b, 4, 19, 6, z1-2, H+2)
    if l == 3: lamp_post(b, 7, 1); lamp_post(b, 16, 1); b.box(11, 12, 6, 6, 9, 11, m.sky); b.box(9, 14, 4, 4, 2, 3, m.top); ribs(b, [(9, 2), (14, 2)], 1, 3, m); b.put(12, 5, 6, 'lantern[hanging=true]')
    if l == 4:                                                             # glazed roof lantern over the reading table
        b.box(9, 14, 6, 6, 9, 13, AIR); b.shell(8, 15, 7, 8, 8, 14, m.glass); ribs(b, [(x, z) for x in (8, 15) for z in (8, 14)], 7, 8, m)
        b.shell(7, 16, 9, 9, 7, 15, m.edge); b.box(8, 15, 9, 9, 8, 14, m.top); b.box(10, 13, 9, 9, 10, 12, m.roof)
        for x, z in ((11, 10), (12, 12)): b.box(x, x, 5, 8, z, z, 'chain[axis=y]'); b.put(x, 4, z, 'lantern[hanging=true]')
        b.put(12, 5, 6, 'lantern[hanging=true]')
    if l == 4: portico(b, m, 8, 15, 1, 3, 4, (8, 15))
    if l == 5: gallery(b, m, bays); portico(b, m, 7, 16, 1, 3, 6, (7, 10, 13, 16))
    b.hut(7, 6, 'library', 'east'); b.put(7, 1, 7, m.desk); b.put(7, 2, 7, 'lantern')
    for z in range(n0, n1+1): b.box(11, 12, 1, 1, z, z, m.desk); seat(b, 10, z, 'west', m); seat(b, 13, z, 'east', m)
    b.put(11, 2, n0, 'lantern'); b.put(12, 2, n1, 'lantern')

def gallery(b, m, bays):
    """upper floor of the big library: a ring around the reading hall (open x 8..15, z 8..17), stairs in the hall"""
    b.box(3, 20, 5, 5, 5, 20, 'spruce_planks'); b.box(8, 15, 5, 5, 8, 17, AIR); b.shell(2, 21, 5, 5, 4, 21, m.rib)
    b.box(7, 7, 6, 6, 8, 17, 'iron_bars'); b.box(16, 16, 6, 6, 8, 16, 'iron_bars')
    for x in range(8, 16): b.put(x, 6, 7, 'iron_bars'); b.put(x, 6, 18, 'iron_bars')
    ribs(b, [(x, z) for x in (7, 16) for z in (7, 18)], 6, 9, m)
    for k in range(5):                                                     # stairs up to the east side
        b.put(11+k, 1+k, 17, 'polished_andesite_stairs[facing=east]')
        if k: b.box(11+k, 11+k, 1, k, 17, 17, 'polished_andesite')
    for z in bays:
        for x in (3, 4, 19, 20): b.box(x, x, 6, 7, z, z, 'bookshelf')
    for z in [z+1 for z in bays if z < 17]:                                # reading corners under the upper windows
        for x, s, f in ((3, 4, 'east'), (20, 19, 'west')): b.put(x, 6, z, m.desk); seat(b, s, z, f, m, 'sit_in', 6)
    for x in (8, 9, 14, 15): b.put(x, 6, 5, 'barrel[facing=up]' if x % 2 else 'cartography_table')
    for x in (9, 14): seat(b, x, 20, 'south', m, 'sit_in', 6)
    for x in (5, 8, 15, 18): b.put(x, 6, 20, m.desk); b.put(x, 7, 20, 'potted_fern')
    for x in (5, 18):
        for z in (6, 9, 12, 15, 19): b.put(x, 4, z, 'lantern[hanging=true]'); b.put(x, 9, z, 'lantern[hanging=true]')
    for x, z in ((12, 6), (11, 19)): b.put(x, 4, z, 'lantern[hanging=true]'); b.put(x, 9, z, 'lantern[hanging=true]')
    for x in (9, 10, 13, 14):                                              # upper windows at the back
        b.box(x, x, 7, 8, 21, 21, m.glass)
    b.box(9, 14, 10, 10, 9, 16, AIR); b.shell(8, 15, 11, 11, 8, 17, m.glass); ribs(b, [(x, z) for x in (8, 15) for z in (8, 17)], 11, 11, m)
    b.shell(7, 16, 12, 12, 7, 18, m.edge); b.box(8, 15, 12, 12, 8, 17, m.top); b.box(10, 13, 12, 12, 10, 15, m.roof)
    for x, z in ((11, 11), (12, 14)): b.box(x, x, 8, 11, z, z, 'chain[axis=y]'); b.put(x, 7, z, 'lantern[hanging=true]')

# ---------- university
def radome(b, cx, y, cz, r=4):
    """white radar dome on a red and dark ring, lit from inside so nothing hides in it"""
    for x in range(int(cx-r)-1, int(cx+r)+3):
        for z in range(int(cz-r)-1, int(cz+r)+3):
            h = ((x-cx)**2+(z-cz)**2)**.5
            if h <= r-.6: b.put(x, y, z, 'polished_deepslate')
            for q in range(1, 2*r+1):
                if r-.7 < (h*h+(q+1-r)**2)**.5 <= r+.45: b.put(x, y+q, z, 'red_concrete' if q == 1 else 'white_concrete')
    b.put(int(cx), y+1, int(cz), 'glowstone')
def rocket(b, x, z):
    """test rocket on a plinth"""
    b.pad(x-1, x+1, z-1, z+1, 'smooth_stone'); b.put(x, 1, z, 'polished_deepslate'); b.box(x, x, 2, 6, z, z, 'white_concrete'); b.put(x, 5, z, 'red_concrete'); b.put(x, 7, z, 'red_concrete'); b.put(x, 8, z, 'lightning_rod[facing=up]')
    for dx, dz in STEP.values(): b.put(x+dx, 2, z+dz, 'red_concrete'); b.put(x+dx, 1, z+dz, 'polished_deepslate_slab')

@hut('education/university', 32, 32, 26)
def university(b, l, m):
    b.pad(14, 17, 0, 7, m.pad)
    if l < 3:                                                              # arched field laboratory
        x0, x1, z1 = pick(l, (10, 21, 15), (8, 23, 18)); quonset(b, x0, x1, 8, z1, m, 3, pick(l, 3, 4), 4 if l == 1 else 5, lights=l > 1); fdoor(b, 15, 8, m, n=2); sign(b, 17, 2, 7); zb = z1-1
        if l == 1: b.put(15, 5, 12, 'chain[axis=y]'); b.put(15, 4, 12, 'lantern[hanging=true]')
        bench(b, x0+1, 10, 'south', 'Cfw_*m' if l == 1 else 'Cfw_*-_mf'[:zb-9]); bench(b, x1-1, zb-3, 'south', 'KK' if l == 1 else 'KKK')
        b.box(15, 16, 1, 1, zb, zb, m.desk); b.box(14, 17, 2, 3, zb, zb, 'black_concrete'); bench(b, 14, zb, 'west', 'S' if l == 1 else 'SK'); bench(b, 17, zb, 'east', 'S' if l == 1 else 'SK')
        for z in (12,) if l == 1 else (12, 15): b.box(15, 16, 1, 1, z, z, m.desk); seat(b, 15, z-1, 'north', m, 'sit_in'); seat(b, 16, z+1, 'south', m, 'sit_in'); b.put(16, 2, z, 'lantern')
        bed(b, 3, 6, 10, 13, ('oxeye_daisy', 'cornflower', 'poppy'))
        if l == 2: bed(b, 3, 6, 15, 18, ('azure_bluet', 'poppy', 'oxeye_daisy')); b.pad(26, 28, 11, 13, m.pad); mast(b, 27, 12, 1, 7)
    else: labs(b, l, m)
    if l < 3: lamp_post(b, 13, 3); lamp_post(b, 18, 3)
    if l == 2: low_lamp(b, 28, 13)
    b.hut(18, 10, 'university', 'west'); b.put(18, 1, 11, m.desk); b.put(18, 2, 11, 'lantern'); b.put(18, 1, 9, 'lectern[facing=west]')
    if l >= 2: b.put(13, 1, 9, 'blockminecoloniesrack[facing=south]'); b.put(14, 1, 9, 'blockminecoloniesrack[facing=south]')

def labs(b, l, m):
    """main block x 4..27, z 8..21: chemistry west, hall in the middle, reading room east"""
    G = 'light_gray_concrete'; flat(b, 4, 27, 8, 21, m, 5, wall=G, win=False, lights=False); fdoor(b, 15, 8, m, n=2); sign(b, 17, 2, 7)
    b.shell(4, 27, 5, 5, 8, 21, 'green_terracotta'); ribs(b, [(x, z) for x in (4, 8, 12, 19, 23, 27) for z in (8, 21)]+[(x, z) for x in (4, 27) for z in (12, 17)], 1, 5, m)
    for x in (5, 6, 7, 9, 10, 11, 20, 21, 22, 24, 25, 26): b.box(x, x, 2, 4, 8, 8, m.glass)
    for x in (9, 10, 11, 14, 15, 16): b.box(x, x, 2, 4, 21, 21, m.glass)
    for z in (9, 10, 11, 13, 14, 15, 16, 18, 19): b.box(4, 4, 2, 4, z, z, m.glass)
    for z in (9, 10, 11, 14, 15, 18): b.box(27, 27, 2, 4, z, z, m.glass)
    for x in (12, 19):                                                     # glass walls to the wings; the west one opens once, the stairs stand behind the rest
        b.box(x, x, 1, 5, 9, 20, m.glass); b.box(x, x, 1, 1, 9, 20, 'polished_deepslate'); b.box(x, x, 5, 5, 9, 20, G)
        for z in (12, 17)[:1 if x == 12 else 2]: b.box(x, x, 1, 3, z, z+1, AIR); ribs(b, [(x, z-1), (x, z+2)], 1, 5, m); b.box(x, x, 4, 4, z, z+1, m.top)
    # chemistry
    bench(b, 5, 9, 'south', 'fp-*w-P-f*-m' if l < 4 else 'fP-*w-P-f*-m'); bench(b, 8, 11, 'south', 'p-*-fw' if l < 4 else 'P-*-fP'); bench(b, 9, 11, 'south', '-f--*-')
    for x in (7, 9, 11): tube(b, x, 1, 20, 'lime_stained_glass' if x != 9 else 'light_blue_stained_glass')
    for x in (8, 10): b.put(x, 1, 20, 'barrel[facing=up]')
    # reading room
    for x in range(20, 27): b.box(x, x, 1, 3, 20, 20, 'bookshelf')
    for z in (12, 13, 16, 17): b.box(26, 26, 1, 3, z, z, 'bookshelf')   # (26, 19) stays free: the corner is reached from there
    for z in (10, 15): b.box(22, 23, 1, 1, z, z, m.desk); b.put(22, 2, z, 'lantern'); seat(b, 22, z-1, 'north', m, 'sit_in'); seat(b, 23, z+1, 'south', m, 'sit_in')
    b.put(26, 1, 9, 'cartography_table'); b.put(26, 1, 10, 'potted_fern')
    # hall
    for z in (10, 11): b.put(13, 1, z, 'blockminecoloniesrack[facing=east]')
    fdoor(b, 18, 21, m, 'north'); b.pad(14, 19, 22, 23, m.pad)              # back door to the radar yard
    b.put(18, 1, 15, 'cartography_table'); b.put(18, 1, 14, m.desk); b.put(18, 2, 14, 'potted_fern'); b.put(18, 1, 16, 'barrel[facing=up]')
    for x, z in ((6, 12), (6, 16), (10, 14), (10, 19), (15, 11), (16, 18), (21, 12), (24, 12), (21, 18), (25, 17)):
        b.put(x, 5, z, 'lantern[hanging=true]')
        if l == 3 and 9 <= x <= 22: b.put(x, 6, z, 'polished_andesite')     # the floor of the upper storey later on (rule 15)
    # grounds and roof
    b.box(13, 18, 4, 4, 5, 7, m.top); ribs(b, [(13, 5), (18, 5)], 1, 3, m)
    for x in (5, 6, 7, 9, 10, 11, 20, 21, 22, 24, 25, 26): b.put(x, 0, 7, 'grass_block'); b.put(x, 1, 7, LEAF)
    for x in (6, 24):
        for z in (10, 14, 18)[:3 if l < 4 or x == 6 else 1]: b.box(x, x+1, 6, 6, z, z+1, m.sky)
    b.pad(3, 13, 23, 31, 'gravel' if l == 3 else m.pad); panel(b, 8, 1, 27, 4, 4); rooflights(b, 6, 25, 9, 20, 7)
    for x in (3, 13):
        for z in (23, 31): b.put(x, 1, z, 'yellow_concrete'); b.put(x, 2, z, 'lantern')
    b.box(15, 16, 0, 0, 9, 13, 'yellow_concrete'); conifer(b, 3, 3, 7); conifer(b, 11, 3, 6)
    lamp_post(b, 13, 2); lamp_post(b, 18, 2)
    if l == 3: bench(b, 14, 20, 'east', 'fMf')
    if l >= 4:
        upper(b, l, m); dish(b, 25, 7, 15, 2); flood(b, 1, 7, 9, 'north'); flood(b, 30, 7, 9, 'north'); vent(b, 5, 7, 20)
        b.pad(20, 29, 0, 5, m.road); jeep(b, 21, 1); lamp_post(b, 30, 1)
        for x in (20, 24, 28): b.pad(x, x, 1, 5, 'white_concrete')
    if l >= 5:
        radome(b, 15.5, 13, 16, 4); mast(b, 21, 20, 13, 6); vent(b, 10, 13, 20); rocket(b, 7, 3)
        b.pad(17, 30, 22, 31, m.pad); hazard(b, 17, 30, 31); hazard(b, 17, 30, 22); dish(b, 24, 1, 26, 4, 22)     # clear of the back wall
        for x in (20, 28): b.put(x, 0, 24, 'glowstone'); b.put(x, 0, 29, 'glowstone')

def upper(b, l, m):
    """planning floor over the hall: x 9..22, z 11..21, floor at y 6, stairs from the hall"""
    G = 'light_gray_concrete'; b.oy = 6; flat(b, 9, 22, 11, 21, m, 5, wall=G, base='green_terracotta', win=False, lights=False); b.oy = 0
    rooflights(b, 10, 21, 12, 20, 13); b.box(10, 21, 7, 11, 11, 11, 'green_terracotta'); walltext(b, 'LAB', 21, 7, 11)
    for z in (13, 14, 16, 17, 19): b.box(9, 9, 8, 10, z, z, m.glass)
    for z in (14, 17): b.box(22, 22, 8, 10, z, z, m.glass)
    for x in (11, 12, 14, 15, 16, 17): b.box(x, x, 8, 10, 21, 21, m.glass)
    b.box(13, 14, 6, 6, 15, 18, AIR)
    for k in range(6):                                                     # stairs along the west side of the hall
        for x in (13, 14):
            b.put(x, 1+k, 14+k, 'polished_andesite_stairs[facing=south]')
            if k: b.box(x, x, 1, k, 14+k, 14+k, 'polished_andesite')
    for z in range(14, 20): b.put(12, 7, z, 'iron_bars'); b.put(15, 7, z, 'iron_bars')
    b.box(13, 14, 7, 7, 14, 14, 'iron_bars')
    bench(b, 16, 12, 'east', 'NM*NMN', 7); picture(b, 'F', 12, 16, 9, ['kskkgk']); bench(b, 10, 12, 'east', 'bM', 7)
    bench(b, 10, 14, 'south', '-P-f', 7); bench(b, 21, 13, 'south', 'KS_KSKK', 7); bench(b, 20, 20, 'west', 'KKK', 7)
    bench(b, 10, 18, 'south', 'KKK', 7)
    b.put(21, 7, 20, 'potted_fern')
    if l >= 5:                                                             # third shelf on the tall stacks
        for x, z in ((21, 13), (21, 16), (21, 18), (21, 19), (20, 20), (19, 20), (18, 20), (10, 18), (10, 19), (10, 20)): b.put(x, 9, z, 'bookshelf')
    b.box(17, 19, 7, 7, 15, 16, m.desk); b.put(18, 8, 15, 'lantern')
    for x in (17, 19): seat(b, x, 14, 'north', m, 'sit_in', 7); seat(b, x, 17, 'south', m, 'sit_in', 7)
    for x, z in ((11, 13), (11, 19), (18, 13), (18, 18), (14, 16)): b.put(x, 11, z, 'lantern[hanging=true]')

# ---------- signals station
def pole(b, x, z, h):
    """wooden aerial with cross arms"""
    b.put(x, 0, z, 'cobblestone'); b.box(x, x, 1, 2, z, z, 'spruce_log[axis=y]'); b.box(x, x, 3, h, z, z, 'spruce_fence')
    for k, y in enumerate(range(h, 5, -3)): b.box(x-1-k, x+1+k, y, y, z, z, 'spruce_fence')
    b.put(x, h+1, z, 'lantern')
def lattice(b, x, z, h):
    """red and white mast inside a square lattice, with a slim top"""
    foot = h*3//5//3*3
    for dx in (-1, 1):
        for dz in (-1, 1): b.put(x+dx, 0, z+dz, 'stone_bricks'); b.box(x+dx, x+dx, 1, foot, z+dz, z+dz, 'iron_bars')
    for y in range(3, foot+1, 3): b.box(x-1, x+1, y, y, z-1, z+1, 'polished_deepslate_slab[type=top]')
    for y in range(1, h): b.put(x, y, z, ('red_concrete', 'white_concrete')[(y-1)//3 % 2])
    b.put(x, h, z, 'lightning_rod[facing=up]')
    for dx, dz in STEP.values(): b.put(x+dx, h-2, z+dz, 'iron_bars')

@hut('mystic/enchanter', 16, 16, 24)
def enchanter(b, l, m):
    big = l >= 3; z1 = pick(l, 8, 9, 11, 12, 13); H = 4 if big else 3; zb = z1-1; apron(b, l, m, 1, 9, 2, 4, 6)
    if big: flat(b, 1, 9, 3, z1, m, H, win=False, lights=False); ribs(b, [(x, 7) for x in (1, 9)]+[(5, z1)], 1, H, m)
    else: top = gable(b, 1, 9, 3, z1, m, 'x', H, win=False, lights=False)
    fdoor(b, 5, 3, m); sign(b, 6, 2, 2); hi = 3 if big else 2
    for x, z in ((2, 3), (3, 3), (7, 3), (8, 3), (1, 5), (1, 6)): b.box(x, x, 2, hi, z, z, m.glass)
    if l < 4:
        for x in (3, 7): b.box(x, x, 2, hi, z1, z1, m.glass)
    # radio watch on the east wall, code books and orders on the west
    b.hut(2, 4, 'enchanter', 'east'); b.put(2, 1, 5, 'lectern[facing=east]'); b.put(2, 1, 6, 'blockminecoloniesrack[facing=east]')
    bench(b, 8, 4, 'south', 'r*s' if l < 4 else 'rs*r'); seat(b, 7, 4, 'west', m); seat(b, 7, 6, 'west', m)
    b.put(2, 1, zb, 'cartography_table')
    if l == 1: b.box(4, 6, 1, 1, zb, zb, m.desk); b.put(5, 2, zb, 'potted_fern')
    if l >= 2: b.put(2, 1, 7, 'blockminecoloniesrack[facing=east]'); bench(b, 4, zb, 'east', 'KKK' if l < 5 else 'KKKK')
    if big: picture(b, 'E', 8, 4, 3, ['kgk'])
    if 3 <= l < 5: b.box(9, 9, 2, 3, 8, 9, m.glass)
    if l >= 4: b.put(2, 1, 8, 'blockminecoloniesrack[facing=east]'); b.put(2, 1, 9, 'barrel[facing=up]')
    if l >= 5: bench(b, 8, 8, 'south', 'KKKK'); b.put(6, 1, 10, 'enchanting_table')   # shelves two steps away on two sides give it full power
    if big: b.put(4, 5, 5, m.roof); b.put(6, 5, 7, m.roof if l == 3 else m.top)      # where the lamps of level 2 hang under the green roof (rule 15)
    for x, z in ((4, 5), (6, 7)) if l < 3 else ((4, 5), (6, 8)) if l < 5 else ((4, 5), (4, 9), (7, 11)): y = H if big else top[z]-1; b.put(x, y, z, 'lantern[hanging=true]')
    # aerial yard
    b.pad(11, 15, 5, 11, m.pad)
    if not big: pole(b, 13, 8, pick(l, 8, 11))
    else:
        for z in (9,) if l == 3 else (9, 10): b.box(1, 1, 2, 3, z, z, m.glass)
        rooflights(b, 2, 8, 4, z1-1, 6); lattice(b, 13, 8, pick(l, 0, 0, 13, 17, 21)); b.box(10, 11, 4, 4, 8, 8, 'chain[axis=x]'); dish(b, 5, 6, pick(l, 0, 0, 7, 7, 8), 2 if l < 5 else 3)
    if l >= 2: b.put(11, 1, 11, 'barrel[facing=up]'); b.put(12, 1, 11, 'barrel[facing=up]')
    if l >= 4:                                                             # fenced yard with a generator
        fence_line(b, [(10, 4), (15, 4), (15, 12), (10, 12)], 'iron_bars'); b.box(15, 15, 1, 1, 4, 12, 'iron_bars'); gate(b, 11, 4); b.pad(10, 11, 0, 4, m.pad); b.pad(10, 15, 4, 12, m.pad)
        b.box(14, 14, 1, 2, 10, 11, 'yellow_concrete'); b.put(14, 3, 10, 'iron_trapdoor[half=bottom]'); b.put(14, 3, 11, 'polished_deepslate_wall'); vent(b, 8, 6, 11 if l == 4 else 12)
    if l == 2: low_lamp(b, 15, 11)
    if l >= 4: b.put(11, 2, 11, 'lantern')                                 # on the barrel
    if l >= 5: flood(b, 14, 2, 8, 'south')

# ---------- cemetery
@hut('mystic/graveyard', 24, 24, 16)
def graveyard(b, l, m):
    big = l >= 3; back = 11+2*l+(l == 5); wire = 'iron_bars' if big else 'spruce_fence'
    b.pad(1, 22, 10, back-1, 'grass_block'); b.pad(11, 12, 0, back-1, m.pad)
    # burial plots: the builder only reserves them, so each has a flush stone marker that stays the same at every level
    for r in range(l):
        for x in (1, 3, 5, 7, 9, 14, 16, 18, 20, 22): b.put(x, 0, 11+2*r, 'smooth_stone'); b.put(x, 1, 11+2*r, 'blockminecoloniesnamedgrave[facing=north]')
        for x in (1, 22): b.put(x, 1, 12+2*r, ('oxeye_daisy', 'azure_bluet')[r % 2])
    fence_line(b, [(10, 9), (0, 9), (0, back), (23, back), (23, 9), (13, 9)], wire)
    if big:
        for x, z in [(x, z) for x in (0, 23) for z in (9, (9+back)//2, back)]+[(6, back), (17, back)]: b.box(x, x, 1, 2, z, z, 'stone_bricks'); b.put(x, 3, z, 'stone_brick_slab')
    for x in (10, 13): b.put(x, 3, 9, 'lantern' if l < 5 else m.post); b.box(x, x, 1, 2, 9, 9, m.post)
    # chapel and office
    H = 4 if big else 3; top = gable(b, 1, 9, 2, 8, m, 'z', H, win=False, lights=False); fdoor(b, 5, 2, m); sign(b, 6, 2, 1); b.pad(4, 6, 0, 1, m.pad)
    door(b, 9, 5, 'west'); ribs(b, [(9, 4), (9, 6)], 1, 2, m); b.box(9, 9, 3, 3, 4, 6, m.top); b.pad(10, 10, 4, 6, m.pad)
    glass = 'light_blue_stained_glass' if big else m.glass
    for x, z in ((3, 2), (7, 2), (1, 4), (1, 6), (5, 8)): b.box(x, x, 2, 3 if big else 2, z, z, glass)
    if big: b.box(4, 6, 4, 5, 2, 2, glass); b.put(5, 6, 2, glass)
    b.hut(2, 4, 'graveyard', 'east'); b.put(2, 1, 3, 'crafting_table'); b.put(2, 1, 5, 'lectern[facing=east]')
    for x in (2, 8, 3, 7)[:min(l, 4)]: b.put(x, 1, 7, 'blockminecoloniesrack[facing=north]')
    b.box(4, 6, 1, 1, 7, 7, m.desk); b.put(5, 2, 7, 'potted_poppy')
    for z in (4, 6)[:l]: b.put(5, top[5]-1, z, 'lantern[hanging=true]')
    # grounds
    flagpole(b, 23, 5, pick(l, 8, 9, 11, 12, 13), big)
    if l >= 2:
        for x in (4, 6): seat(b, x, 5, 'north', m, 'sit_in')
        for z in range(12, back-1, 4): low_lamp(b, 10, z); low_lamp(b, 13, z)
        b.box(11, 12, 1, 1, back-1, back-1, 'stone_bricks'); b.put(11, 2, back-1, 'potted_poppy'); b.put(12, 2, back-1, 'potted_oxeye_daisy')
    if big:                                                                # quiet corner: stone wall, flowers and two benches
        b.box(16, 21, 1, 2, 7, 7, 'polished_deepslate'); b.box(16, 21, 3, 3, 7, 7, m.edge); bed(b, 16, 21, 6, 6, ('poppy', 'white_tulip')); b.pad(15, 22, 3, 5, m.pad); b.pad(13, 14, 3, 4, m.pad)
        for x in (17, 20): seat(b, x, 3, 'north', m, 'sit_out')
        low_lamp(b, 22, 5)
    if l >= 4:
        b.box(4, 6, 7, 7, 3, 5, m.top); b.put(5, 7, 4, m.roof); ribs(b, [(x, z) for x in (4, 6) for z in (3, 5)], 8, 9, m); b.put(5, 9, 4, 'lantern[hanging=true]')   # bell turret, lit
        b.box(3, 7, 10, 10, 2, 6, m.edge); b.box(4, 6, 10, 10, 3, 5, m.roof); b.put(5, 11, 4, m.edge)
        for z in (0, 1, 2, 6, 7, 8): b.put(13, 0, z, 'grass_block'); b.put(13, 1, z, LEAF)
        conifer(b, 22, 1, 6); conifer(b, 16, 1, 6)
    if l >= 5:                                                             # gate beam, trees and a closing stone at the end of the path
        b.box(10, 13, 4, 4, 9, 9, m.top); b.put(11, 3, 9, 'lantern[hanging=true]'); b.put(12, 3, 9, 'lantern[hanging=true]')
        for x in (4, 8, 15, 19): conifer(b, x, 21, 6)
        b.box(10, 13, 1, 1, 21, 21, 'polished_deepslate'); b.box(11, 12, 2, 4, 21, 21, 'white_concrete'); b.box(11, 12, 5, 5, 21, 21, m.edge); b.put(10, 2, 21, 'lantern'); b.put(13, 2, 21, 'lantern')

# ---------- memorial plaza
@hut('mystic/mysticalsite', 24, 24, 20)
def memorial(b, l, m):
    """round plaza with a column that rises level by level; no words anywhere"""
    big = l >= 3; R = pick(l, 5, 7, 8.6, 9.8, 10.9); far = lambda x, z: math.hypot(x-11.5, z-12.5); turn = lambda x, z: math.degrees(math.atan2(z-12.5, x-11.5)) % 360
    def arc(r0, r1, a0=0, a1=360):
        """cells between two radii and two bearings (0 east, 90 back, 180 west, 270 road), sorted by bearing"""
        return sorted(((x, z) for x in range(24) for z in range(24) if r0 < far(x, z) <= r1 and a0 <= turn(x, z) <= a1), key=lambda c: turn(*c))
    def plant(cells, flowers):
        for k, (x, z) in enumerate(cells):
            b.put(x, 0, z, 'grass_block')
            if k % 2 == 0: b.put(x, 1, z, flowers[k//2 % len(flowers)])
    floor = pick(l, 'gravel', 'andesite', 'smooth_stone', 'polished_andesite'); rim = pick(l, 'cobblestone', 'stone_bricks', 'polished_deepslate')
    b.pad(10, 13, 0, 8, m.pad)
    for x, z in arc(-1, R): b.put(x, 0, z, rim if far(x, z) > R-1 else floor)
    for x, z in arc(4.4, 5.4) if big else (): b.put(x, 0, z, rim)
    # plinth and column
    b.box(10, 13, 1, 1, 11, 14, 'stone_bricks' if not big else 'polished_deepslate'); top = pick(l, 3, 5, 9, 13, 17); shaft = pick(l, 'cobblestone', 'stone_bricks', 'light_gray_concrete', 'white_concrete')
    b.box(11, 12, 2, top, 12, 13, shaft); b.box(11, 12, top+1, top+1, 12, 13, 'stone_brick_slab' if not big else 'polished_deepslate_slab')
    for x, z in [(x, z) for x in range(10, 14) for z in range(11, 15) if x in (10, 13) or z in (11, 14)] if big else (): b.put(x, 2, z, 'polished_deepslate_slab')
    b.hut(11, 9, 'mysticalsite', 'north'); b.put(12, 1, 9, 'lectern[facing=north]')
    for x, f in ((7, 'west'), (16, 'east')):                               # benches facing the column, places to stand in front of it
        for z in (11, 14): seat(b, x, z, f, m, 'sit_out')
    for x in (9, 14):
        b.tag(x, 1, 8, 'stand_out')
        if l < 4: b.put(x, 1, 10, 'stone_brick_wall' if l > 1 else 'cobblestone_wall'); b.put(x, 2, 10, 'lantern')
        else: b.put(x, 1, 10, 'polished_deepslate'); b.put(x, 2, 10, 'campfire')
    # planting
    if l <= 2:
        for a in (45, 135, 225, 315): plant(arc(R-.2, R+1.2, a-9, a+9) if l == 1 else arc(4.6, 6, a-14, a+14), ('oxeye_daisy', 'poppy'))
    else: plant(arc(R-2, R-1, *pick(l, 0, 0, (45, 135), (22, 158), (0, 180))), ('white_tulip', 'poppy', 'white_tulip', 'azure_bluet'))
    if l == 2:
        for x, z in ((6, 7), (17, 7), (6, 18), (17, 18)): low_lamp(b, x, z)
    # memorial wall behind the column, a colonnade in the end
    if l == 3:
        for x, z in arc(R-1, R, 40, 140): b.box(x, x, 1, 2, z, z, 'polished_deepslate'); b.put(x, 3, z, m.edge)
    if l == 4:
        for x, z in arc(R-1, R, 15, 165): b.box(x, x, 1, 3, z, z, 'polished_deepslate'); b.put(x, 4, z, m.edge)
        for x, z in arc(R-1, R, 15, 165)[::5]: b.box(x, x, 1, 4, z, z, 'white_concrete'); b.put(x, 5, z, 'lantern')
    if l == 5:
        row = arc(R-1, R, 0, 180)
        for k, (x, z) in enumerate(row):
            b.put(x, 6, z, 'smooth_stone'); b.put(x, 7, z, m.edge)
            if k % 4 in (0, 1): b.put(x, 1, z, 'polished_deepslate'); b.box(x, x, 2, 4, z, z, 'white_concrete'); b.put(x, 5, z, 'polished_deepslate')
            elif k % 4 == 2: b.put(x, 5, z, 'lantern[hanging=true]')
    if l >= 4:                                                             # reflecting pool between the road and the column
        b.pad(9, 14, 2 if l == 5 else 3, 8, rim); b.pad(10, 13, 3 if l == 5 else 4, 7, 'water')
        for x in (9, 14) if l == 5 else (): b.put(x, 0, 2, 'glowstone'); b.put(x, 0, 8, 'glowstone')
    if big: flagpole(b, 21, 21, pick(l, 0, 0, 10, 12, 14)); b.pad(20, 22, 20, 22, 'smooth_stone'); b.put(21, 0, 21, 'stone_bricks'); low_lamp(b, 20, 20); low_lamp(b, 8, 1); low_lamp(b, 15, 1)
    for x, z, h in ((2, 21, 6), (2, 2, 6), (21, 2, 6))[:pick(l, 0, 0, 1, 3, 3)]: conifer(b, x, z, h)

# ---------- portal bunker
def mound(b, x0, x1, z0, z1, m, h, floor):
    """stone box under an earth bank that runs down to the ground on three sides, retaining wall to the north"""
    b.pad(x0, x1, z0, z1, floor); wall, post = [('spruce_planks', m.rib), ('stone_bricks', m.rib), ('gray_concrete', m.rib)][min(m.l, 3)-1]
    for x in range(x0-3, x1+4):
        for z in range(z0, z1+4):
            top = h+2-2*max(x0-x, x-x1, z-z1, 0)
            for y in range(1, top+1):
                if x0 < x < x1 and z0 < z < z1 and y <= h: continue
                b.put(x, y, z, (post if (x-x0) % 3 == 0 or y == top else wall) if z == z0 else 'grass_block' if y == top else 'stone_bricks' if x0 <= x <= x1 and z <= z1 and (y <= h or (x0 < x < x1 and z < z1)) else 'dirt')
        if h+2-2*max(x0-x, x-x1, 0) > 0: b.put(x, h+3-2*max(x0-x, x-x1, 0), z0, m.edge)
    for x, z in ((2, 7), (0, 10), (1, 12), (13, 10), (14, 6), (6, 14), (4, 13), (10, 15), (11, 13)):   # shrubs on the bank
        top = h+2-2*max(x0-x, x-x1, z-z1, 0)
        if m.l >= 2 and top > 1: b.put(x, top+1, z, LEAF)                  # none on the lowest step, so nobody can climb up

@hut('mystic/netherworker', 16, 16, 15)
def netherworker(b, l, m):
    """bunker around a portal frame along x; the block above the 'portal' tag is the lower corner of the opening"""
    big = l >= 3; H = 5 if big else 4; z1 = 12 if big else 11; zp = 9
    mound(b, 3, 12, 3, z1, m, H, 'stone_bricks' if not big else 'polished_deepslate'); apron(b, l, m, 1, 14, 2, 6, 9)
    for x, z in ((5, 6), (10, 6), (5, 10), (10, 10)): b.put(x, H, z, 'lantern[hanging=true]')
    Row(b, 'W', 4, 11, 4, z1-1, m).add('H@netherworker C G2 R2', l); Row(b, 'E', 4, 11, 4, z1-1, m).add('b R c', l)
    if big: Row(b, 'B', 4, 11, 4, z1-1, m).add('R4 _ R5 _ R3', l)
    # portal frame, 4 wide and 5 high, bottom row in the floor; the opening stays empty so it can be lit
    b.box(6, 9, 0, 4, zp, zp, 'obsidian'); b.box(7, 8, 1, 3, zp, zp, AIR); b.tag(7, 0, zp, 'portal')
    if l >= 2: hazard(b, 5, 10, zp-1); seat(b, 10, 4, 'north', m)
    if big:                                                                # control desk with a switch and status lights, warning lamps by the frame, samples behind it
        b.put(11, 1, 8, 'polished_andesite'); b.put(11, 2, 8, 'lever[face=floor,facing=west]'); b.box(12, 12, 2, 3, 8, 8, 'black_concrete'); b.put(12, 3, 7, 'red_concrete'); b.put(12, 2, 7, 'lime_concrete'); b.tag(10, 1, 7, 'stand_in')
        for x in (6, 9): b.put(x, 1, zp-1, 'polished_deepslate_wall'); b.put(x, 2, zp-1, 'lantern'); b.put(x, 1, 11, 'netherrack' if x == 6 else 'soul_sand')
        if l < 5: b.put(7, 1, 11, 'nether_bricks'); b.put(8, 1, 11, 'barrel[facing=up]')
    # front: door in a heavy frame that stands out from the wall
    fdoor(b, 7, 3, m, n=2); sign(b, 9, 2, 2)
    for x in (5, 10): b.box(x, x, 1, 4, 2, 2, m.post)
    b.box(5, 10, 5, 5, 2, 2, m.top)
    for x in (3, 4, 11, 12) if l == 1 else (): b.put(x, 1, 1, 'packed_mud')
    if l >= 2: b.put(6, 5, 2, 'black_concrete'); b.put(6, 4, 2, 'lantern[hanging=true]')      # part of the hazard stripe later on (rule 15)
    if big: hazard(b, 5, 10, 2, 5); vent(b, 5, 8, 7 if l < 5 else 8); vent(b, 10, 8, 10)
    if l >= 4:
        for x in (6, 9): b.put(x, 4, 2, 'glowstone')
        mast(b, 11, 5, 8, 4); b.box(3, 12, 8, 8, 3, 3, 'iron_bars'); lamp_post(b, 1, 1); lamp_post(b, 14, 1); b.box(7, 8, H+1, H+1, 7, 7, 'glowstone')
    if l >= 5:                                                             # lookout on the roof with a slit all round, exhaust stack behind
        b.box(6, 9, 8, 8, 4, 7, 'polished_deepslate'); b.shell(6, 9, 9, 9, 4, 7, m.glass); ribs(b, [(x, z) for x in (6, 9) for z in (4, 7)], 9, 9, m); b.box(7, 8, 9, 9, 5, 6, 'glowstone')
        b.shell(5, 10, 10, 10, 3, 8, m.edge); b.box(6, 9, 10, 10, 4, 7, m.top); b.box(7, 8, 11, 11, 5, 6, m.edge)
        b.box(5, 5, 8, 10, 10, 10, 'polished_deepslate'); b.put(5, 11, 10, 'campfire')
