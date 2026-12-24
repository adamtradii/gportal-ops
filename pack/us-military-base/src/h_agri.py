"""Farm section of the base: animal units, fish pond, cavalry stable, greenhouse and fields.
Fences are 1.5 high, so an animal standing on any full block next to one walks straight over it. Nothing climbable (bale, tub, step)
may stand in the eight cells around a fence or gate that holds animals in."""
from shapes import *
REG = []
def hut(path, w, d, h, levels=5, f=1):
    def deco(fn): REG.append((path, w, d, h, levels, f, fn)); return fn
    return deco
def pick(l, *v): return v[min(l, len(v))-1]

# ---------- shared pieces
def front(b, l, m, x0, x1, z1, c0, c1):
    """walkway to the door, from level 4 a hazard-striped apron across the whole front"""
    if l >= 4: b.pad(x0, x1, 0, z1, m.road); hazard(b, x0, x1, 0)
    b.pad(c0, c1, 0, z1, m.pad)
def gateway(b, gates, post):
    """fence gates (x, z, facing) set into a fence. A full block at both ends of every opening keeps people who wait in front of the shut gate from sliding off
    beside it (rule 18), the fence on top of it keeps the animals in"""
    at = {(x, z) for x, z, f in gates}
    for x, z, f in gates:
        dx, dz = STEP[f]; gate(b, x, z, f)
        for i, k in {(x-dz, z-dx), (x+dz, z+dx)}-at: b.put(i, 1, k, post); b.put(i, 2, k, 'spruce_fence')
def ring(b, pts, gates=(), lamps=(), post=None):
    """fence run through the points, then gates (x, z, facing) between blocks of `post` and lantern posts (x, z) set into it"""
    fence_line(b, pts); gateway(b, gates, post)
    for x, z in lamps: b.put(x, 2, z, 'spruce_fence'); b.put(x, 3, z, 'lantern')
def bracket(b, x, y, z): b.put(x, y, z, 'spruce_fence'); b.put(x, y-1, z, 'lantern[hanging=true]')
def folded(b, xs, z, m, h=2, f='north'):
    """door leaves folded back flat against the wall behind them"""
    for x in xs:
        for y in range(1, h+1): b.put(x, y, z, f'{"spruce" if m.l < 2 else "dark_oak"}_trapdoor[facing={f},open=true]')
def rack(b, x, z, f, y=1): b.put(x, y, z, f'blockminecoloniesrack[facing={f}]')
def racks(b, x, z, along, y=1):
    """double rack running from x, z in the given direction"""
    dx, dz = STEP[along]
    b.put(x, y, z, f'blockminecoloniesrack[facing={along},variant=blockrackempty]'); b.put(x+dx, y, z+dz, f'blockminecoloniesrack[facing={OPP[along]},variant=blockrackair]')
def backgate(b, x, z, m):
    """pair of fence gates framed into a back wall, between two full blocks (rule 18)"""
    b.box(x, x+1, 1, 2, z, z, AIR); b.box(x-1, x+2, 3, 3, z, z, m.top); gate(b, x, z); gate(b, x+1, z)
    for i in (x-1, x+2): b.box(i, i, 1, 2, z, z, m.rib)
def each(b, y, q, *cells):
    for x, z in cells: b.put(x, y, z, q)
def trough(b, x0, x1, z0, z1): b.box(x0, x1, 0, 0, z0, z1, 'spruce_slab[waterlogged=true]')       # sunk in the ground, so nothing to climb on
def leanto(b, x0, x1, z0, z1, m):
    """open shelter on four posts"""
    for x in (x0, x1):
        for z in (z0, z1): b.box(x, x, 1, 2, z, z, 'spruce_fence')
    b.box(x0, x1, 3, 3, z0, z1, m.edge); b.box(x0+1, x1-1, 3, 3, z0+1, z1-1, m.roof); [b.put(x, 3, z, m.top) for x in (x0, x1) for z in (z0, z1)]       # whole blocks on the corners: rule 14
def bales(b, x, z, n):
    """hay stack that fills a 2 x 3 footprint two high"""
    for k in range(n): b.put(x+k % 2, 1+k//6, z+(k//2) % 3, f'hay_block[axis={"xz"[k//6]}]')
def cupola(b, x, z, y, m, rod):
    b.box(x, x+1, y, y, z, z+1, m.wall); b.box(x, x+1, y+1, y+1, z, z+1, m.edge)
    if rod: b.put(x, y+1, z, m.top); b.put(x, y+2, z, 'lightning_rod[facing=up]')

# ---------- animal units
@hut('agriculture/husbandry/cowboy', 16, 24, 11)
def cowboy(b, l, m):
    """dairy barn with its gable to the road; from level 3 the back half is a loafing shed open to the herd"""
    big = l >= 3; zb = 12 if big else 8; ze = pick(l, 16, 18, 20, 21, 22)
    b.pad(1, 14, 8, ze, 'grass_block'); ring(b, [(1, 8), (1, ze), (14, ze), (14, 8), (11, 8)], (), [(14, 11), (1, 15)]+[(14, ze-1)]*(l >= 3))
    gable(b, 1, 10, 3, zb, m, 'z', win=False); front(b, l, m, 1, 10, 2, 5, 6); fdoor(b, 5, 3, m, n=2); folded(b, (3, 4, 7, 8), 2, m); sign(b, 5, 3, 2); bracket(b, 6, 5, 2)
    for x in (1, 10): each(b, 2, m.glass, (x, 5), (x, 6), *[(x, 10)]*big)
    if big:
        fence_line(b, [(2, 8), (9, 8)]); b.pad(2, 9, 9, 11, 'coarse_dirt'); b.box(3, 8, 1, 3, 12, 12, AIR); b.box(2, 9, 4, 4, 12, 12, m.top)
        each(b, 1, 'hay_block', (2, 11), (9, 11)); trough(b, 4, 7, 10, 10)
        gateway(b, [(5, 8, 'south'), (6, 8, 'south')], m.post)
    else: backgate(b, 5, 8, m)
    b.hut(2, 4, 'cowboy', 'east'); each(b, 1, 'composter[level=8]', (2, 5)); each(b, 1, 'barrel[facing=up]', (2, 6)); each(b, 1, 'hay_block', (2, 7)); rack(b, 9, 4, 'west')
    if l >= 2:                                                                        # hay loft over the door, seen from the road
        racks(b, 9, 6, 'south'); b.box(2, 9, 4, 4, 4, 4, 'spruce_planks'); b.box(4, 7, 5, 5, 4, 4, 'hay_block[axis=x]'); each(b, 5, 'hay_block', (5, 3), (6, 3))
        leanto(b, 8, 12, ze-5, ze-2, m)
    if l >= 3: racks(b, 9, 6, 'south', 2); each(b, 1, 'cauldron', (3, 7)); each(b, 1, 'barrel[facing=up]', (8, 4))
    if l >= 4: cupola(b, 5, 7, 7, m, l >= 5); b.box(2, 9, 4, 4, 5, 5, 'spruce_planks'); each(b, 5, 'hay_block', (4, 5), (7, 5)); rack(b, 9, 4, 'west', 2)
    if l >= 5: rack(b, 9, 5, 'west'); rack(b, 9, 5, 'west', 2); leanto(b, 2, 6, ze-5, ze-2, m); flood(b, 0, 16, 8, 'east')
    zt = 15 if big else 13; trough(b, 3, 5, zt, zt); each(b, 1, 'hay_block', (11, 11))
    b.pad(11, 14, 1, 7, m.pad if big else 'coarse_dirt')                              # feed yard beside the barn
    if big: tank(b, 13, 5, l+3, 1, 'green_concrete')
    else: bales(b, 12, 4, 4*l)
    if l >= 5: tank(b, 13, 2, 6, 1, 'green_concrete')

@hut('agriculture/husbandry/shepherd', 16, 24, 11)
def shepherd(b, l, m):
    """arched shearing shed on the east side, wool yard beside it, little arched folds for the flock"""
    z1 = pick(l, 9, 9, 12, 12, 12); ze = pick(l, 16, 18, 20, 21, 22)
    b.pad(1, 14, z1, ze, 'grass_block'); ring(b, [(4, z1), (1, z1), (1, ze), (14, ze), (14, z1)], (), [(1, z1+3), (14, z1+2)]+[(1, ze-1), (14, ze-1)]*(l >= 3))
    quonset(b, 5, 14, 3, z1, m, 3, 3, 3); front(b, l, m, 5, 14, 2, 9, 10); fdoor(b, 9, 3, m, n=2); folded(b, (7, 8, 11, 12), 2, m); sign(b, 9, 3, 2); bracket(b, 10, 5, 2)
    backgate(b, 9, z1, m)
    W = ('white_wool', 'light_gray_wool', 'gray_wool', 'black_wool', 'green_wool')
    b.hut(6, 4, 'shepherd', 'east'); each(b, 1, 'loom[facing=east]', (6, 5)); rack(b, 13, 4, 'west')
    for k in range(min(l+1, 3)): b.put(6, 1, 6+k, W[k])                               # wool sorted by colour
    b.box(7, 8, 1, 1, 6, 7, 'white_carpet')                                           # shearing floor
    if l >= 2: racks(b, 13, 6, 'south'); each(b, 1, 'barrel[facing=up]', (13, 5))
    if l >= 3: racks(b, 13, 9, 'south'); each(b, 1, 'loom[facing=east]', (6, 10)); each(b, 1, 'barrel[facing=up]', (6, 11)); each(b, 1, 'water_cauldron[level=3]', (6, 9))
    if l >= 4: racks(b, 13, 6, 'south', 2); [b.put(6, 2, 6+k, W[(k+3) % 5]) for k in range(3)]
    if l >= 5: racks(b, 13, 9, 'south', 2); flood(b, 15, z1+4, 8, 'west')
    b.pad(0, 3, 1, 8, 'coarse_dirt' if l < 3 else m.pad)                              # wool yard
    if l < 4:
        for k in range(2*l): b.put(1+k % 2, 1+k//4, 4+(k//2) % 2, W[(k//2) % l])
    else: leanto(b, 0, 3, 4, 7, m); [b.put(1+k % 2, 1, 5+(k//2) % 2, W[k % 5]) for k in range(4)]
    for x in (3, 9)[:pick(l, 0, 1, 1, 1, 2)]: quonset(b, x, x+4, ze-5, ze-2, m, 2, 1, 3, front='open', win=False, floor='coarse_dirt')      # folds
    zt = ze-3 if l < 2 else ze-1; trough(b, 7, 8, zt, zt); each(b, 1, 'hay_block', (11, z1+3))

def arc(b, x, z, m):
    """round-topped pig shelter, 3 wide and 3 long, open to the north and tall enough for the herder"""
    for k in range(3):
        q = m.roof if k == 1 else m.rib
        for i in (x, x+2): b.box(i, i, 1, 2, z+k, z+k, q)
        b.put(x+1, 3, z+k, m.roof if k == 1 else m.top)
    b.box(x+1, x+1, 1, 2, z+2, z+2, m.wall)

@hut('agriculture/husbandry/swineherder', 16, 24, 11)
def swineherder(b, l, m):
    """long piggery across the front, one bay wider each level, mud yard with round shelters behind"""
    x0, x1 = pick(l, (4, 11), (3, 12), (2, 13)); ze = pick(l, 16, 18, 20, 21, 22)
    b.pad(1, 14, 9, ze, 'coarse_dirt'); ring(b, [(x0-1, 9), (1, 9), (1, ze), (14, ze), (14, 9), (x1+1, 9)], (), [(1, 12), (14, 12)]+[(1, ze-1), (14, ze-1)]*(l >= 3))
    gable(b, x0, x1, 3, 9, m, win=False); front(b, l, m, x0, x1, 2, 7, 8); fdoor(b, 7, 3, m, n=2); folded(b, (5, 6, 9, 10), 2, m); sign(b, 7, 3, 2)
    backgate(b, 7, 9, m)
    for x in (x0, x1): each(b, 2, m.glass, (x, 5), (x, 7))
    if l >= 3: each(b, 2, m.glass, (4, 3), (11, 3), (4, 9), (11, 9))
    b.hut(5, 8, 'swineherder', 'north'); each(b, 1, 'composter[level=8]', (6, 8)); each(b, 1, 'barrel[facing=up]', (9, 8)); rack(b, 10, 8, 'north'); each(b, 1, 'hay_block', (5, 4))
    if l >= 2: racks(b, 9, 4, 'east'); each(b, 1, 'composter[level=8]', (4, 8)); each(b, 1, 'hay_block', (4, 4))
    if l >= 3: racks(b, 11, 8, 'east'); each(b, 1, 'water_cauldron[level=3]', (12, 6)); each(b, 1, 'hay_block', (3, 4), (3, 5), (12, 4)); each(b, 2, 'hay_block', (3, 4)); each(b, 1, 'barrel[facing=up]', (3, 8))
    if l >= 4: racks(b, 9, 4, 'east', 2); vent(b, 4, 7, 6); vent(b, 11, 7, 6)
    if l >= 5: racks(b, 11, 8, 'east', 2); rack(b, 10, 8, 'north', 2); cupola(b, 7, 6, 7, m, True); flood(b, 15, 15, 8, 'west')
    zs = ze-4
    for x, z in ((10, zs), (2, zs), (6, zs), (11, 12), (2, 12))[:l]: arc(b, x, z, m)
    x = pick(l, 4, 5, 6); b.pad(x, x+3, 12, 13, 'mud')                                # wallow
    if l >= 3: b.pad(x-1, x+4, 13, 14, 'mud')
    trough(b, x+1, x+2, 13, 13)

def coop(b, x, z, m):
    """walk-in hen house, 5 x 4, with the door hole to the north and two nests against the back wall"""
    b.box(x+1, x+3, 0, 0, z+1, z+2, 'spruce_planks'); b.shell(x, x+4, 1, 3, z, z+3, m.wall); b.shell(x, x+4, 1, 1, z, z+3, m.base)
    for i in (x, x+4):
        for k in (z, z+3): b.box(i, i, 1, 3, k, k, m.rib)
        b.put(i, 2, z+1, m.glass)
    b.box(x+2, x+2, 1, 2, z, z, AIR); each(b, 1, 'hay_block', (x+1, z+2), (x+3, z+2))
    for i in range(x, x+5):
        q = m.top if i in (x, x+4) else m.roof; each(b, 4, q, (i, z), (i, z+3)); each(b, 5, q, (i, z+1), (i, z+2))
        if i in (x, x+4): each(b, 4, m.wall, (i, z+1), (i, z+2))

@hut('agriculture/husbandry/chickenherder', 16, 24, 11)
def chickenherder(b, l, m):
    """small arched hut on the west side, hen run round it that can be seen from the road"""
    z1 = pick(l, 9, 9, 12, 12, 15); ze = pick(l, 14, 16, 18, 20, 22)
    b.pad(8, 14, 3, ze, 'grass_block'); b.pad(1, 7, z1, ze, 'grass_block')
    ring(b, [(8, 3), (14, 3), (14, ze), (1, ze), (1, z1)], (), [(11, 3), (14, 9), (4, ze)]+[(14, 16)]*(l >= 3)+[(1, ze-3)]*(l >= 4))
    quonset(b, 1, 7, 3, z1, m, 3, 2, 3); front(b, l, m, 1, 7, 2, 3, 5); fdoor(b, 4, 3, m); sign(b, 4, 3, 2)
    b.put(7, 2, 5, AIR); gate(b, 7, 5, 'east')
    b.hut(2, 4, 'chickenherder', 'east'); rack(b, 6, 4, 'west'); each(b, 1, 'composter[level=8]', (2, 5)); each(b, 1, 'hay_block', (6, 7)); each(b, 1, 'barrel[facing=up]', (2, 6))
    if l >= 2: racks(b, 2, 7, 'south')
    if l >= 3: racks(b, 2, 10, 'south'); each(b, 1, 'hay_block', (6, 8), (6, 11)); each(b, 1, 'water_cauldron[level=3]', (6, 10))
    if l >= 4: racks(b, 2, 7, 'south', 2)
    if l >= 5: racks(b, 2, 13, 'south'); each(b, 1, 'barrel[facing=up]', (6, 13)); each(b, 1, 'composter[level=8]', (6, 14))
    coop(b, 9, 10, m)
    if l >= 3: coop(b, 2, 14 if l < 5 else 18, m)
    if l >= 5: coop(b, 9, 17, m); flood(b, 15, 6, 8, 'west')
    b.pad(10, 12, 5, 7, 'coarse_dirt'); trough(b, 11, 11, 6, 6)                       # dust bath and water
    if l >= 4: lamp_post(b, 8, 1)

def hutch(b, x, z, m, f):
    """row of three barred cages on a closed base, 2 deep; f is the side the bars face"""
    i, j = (x+1, x) if f == 'east' else (x, x+1)
    b.box(x, x+1, 1, 1, z, z+2, 'spruce_planks' if m.l < 2 else m.block); b.box(x, x+1, 3, 3, z, z+2, m.edge)
    for k in range(3): b.put(i, 2, z+k, 'spruce_fence' if m.l < 3 else 'iron_bars'); b.put(j, 2, z+k, 'hay_block' if k == 1 else 'spruce_planks')

@hut('agriculture/husbandry/rabbithutch', 16, 24, 11)
def rabbithutch(b, l, m):
    """hut at the back, two runs either side of a fenced path that acts as an airlock"""
    zs = pick(l, 8, 6, 4, 2, 2); x0, x1 = pick(l, (4, 11), (4, 11), (3, 12), (3, 12), (2, 13))
    b.pad(1, 14, zs, 14, 'grass_block'); front(b, l, m, 1, 14, 1, 7, 8); b.pad(7, 8, 0, 14, m.pad)
    ring(b, [(6, 14), (6, zs), (1, zs), (1, 13), (6, 13)], [(6, 11, 'east')], [(6, zs), (1, 13)], m.post)
    ring(b, [(9, 14), (9, zs), (14, zs), (14, 13), (9, 13)], [(7, zs, 'south'), (8, zs, 'south'), (9, 11, 'east')], [(9, zs), (14, 13)], m.post)
    for x, z, f in ((2, 10, 'east'), (12, 10, 'west'), (2, 6, 'east'), (12, 6, 'west'), (2, 3, 'east'), (12, 3, 'west'))[:pick(l, 1, 2, 3, 4, 6)]: hutch(b, x, z, m, f)
    for x, z in ((4, 12), (11, 12), (5, 9), (10, 9), (4, 7), (11, 7), (5, 5), (10, 5), (4, 3), (11, 3)):                   # clover and flowers in the runs
        if z > zs: b.put(x, 0, z, 'moss_block'); b.put(x, 1, z, 'short_grass' if (x+z) % 3 else 'dandelion')
    for x in (4, 11): trough(b, x, x, 9, 9)
    gable(b, x0, x1, 15, 21, m, win=False); fdoor(b, 7, 15, m, n=2); sign(b, 7, 3, 14)
    each(b, 2, m.glass, (x0, 17), (x0, 19), (x1, 17), (x1, 19), (7, 21), (8, 21))
    b.hut(5, 20, 'rabbithutch', 'north'); rack(b, 10, 20, 'north'); each(b, 1, 'composter[level=8]', (6, 20)); each(b, 1, 'hay_block', (9, 20), (5, 16))
    if l >= 2: racks(b, 9, 16, 'east'); each(b, 1, 'barrel[facing=up]', (6, 16))
    if l >= 3: rack(b, 11, 20, 'north'); each(b, 1, 'composter[level=8]', (4, 20)); each(b, 1, 'hay_block', (4, 16), (4, 17)); each(b, 2, 'hay_block', (4, 16)); each(b, 1, 'water_cauldron[level=3]', (11, 16)); each(b, 2, m.glass, (4, 15), (11, 15))
    if l >= 4: racks(b, 9, 16, 'east', 2); vent(b, 5, 7, 18); vent(b, 10, 7, 18)
    if l >= 5: rack(b, 12, 20, 'north'); [rack(b, x, 20, 'north', 2) for x in (10, 11, 12)]; flood(b, 15, 17, 8, 'west'); cupola(b, 7, 18, 7, m, True)

def flag(b, x, z, h):
    """small US flag flying west of its pole, so the blue field is top left when seen from the road"""
    b.box(x, x, 0, 1, z, z, 'stone_bricks'); b.box(x, x, 2, h, z, z, 'spruce_fence')
    for r, row in enumerate(('BBRRR', 'BBWWW', 'RRRRR')):
        for c, q in enumerate(row): b.put(x-1-c, h-r, z, {'R': 'red_wool', 'W': 'white_wool', 'B': 'blue_wool'}[q])

@hut('agriculture/husbandry/stable', 24, 24, 12)
def stable(b, l, m):
    """cavalry stable: tack room and bunkhouse on the west end, one more open-fronted stall every level, paddock behind.
    Mounts never open gates on their own, so road, aisle, stalls and paddock are joined by open gaps. The gap to the paddock is one block
    wide between full posts: a trained mount fits through, an untrained horse does not."""
    x1 = pick(l, 10, 13, 16, 19, 22); X, Z = pick(l, 16, 18, 20, 22, 22), pick(l, 18, 19, 20, 21, 22); zb = pick(l, 15, 15, 18, 18, 21)
    b.pad(5, X, 12, Z, 'grass_block'); ring(b, [(x1, 11), (X, 11), (X, Z), (5, Z), (5, 12)], [(12, Z, 'south'), (13, Z, 'south')], [(X, 15), (9, Z)]+[(5, Z), (X, Z), (17, Z)]*(l >= 3), m.post)
    b.pad(7, X-2, 14, Z-2, 'coarse_dirt' if l < 3 else 'sand'); trough(b, 9, 10, 12, 12)
    top = gable(b, 1, x1, 4, 11, m, hw=4, win=False)
    quonset(b, 1, 5, 12, zb, m, 3, 1, 3, front='open', lights=False); door(b, 3, 11)    # bunkhouse, its lamps between the lockers: beside a bed they stop the builder (rule 14)
    for z in range(12, zb, 3): b.put(3, 4, z, m.roof); b.put(3, 3, z, 'lantern[hanging=true]')
    for z in range(5, 11): b.box(5, 5, 1, top[z]-1, z, z, m.wall if z % 5 else m.rib)
    door(b, 5, 6, 'east'); b.box(6, 6, 1, 3, 11, 11, AIR); b.box(6, x1-1, 5, 5, 8, 8, m.top)
    # tack room
    fdoor(b, 3, 4, m); sign(b, 3, 3, 3); each(b, 2, m.glass, (1, 6), (1, 9)); b.hut(2, 5, 'stable', 'east'); each(b, 1, 'crafting_table', (2, 6)); racks(b, 2, 7, 'south')
    each(b, 1, 'barrel[facing=up]', (4, 5)); b.put(4, 1, 8, f'{m.chair}_stairs[facing=east]'); b.tag(4, 1, 8, 'sit_in')
    if l >= 2: racks(b, 2, 9, 'south')
    if l >= 3: racks(b, 4, 9, 'south')
    if l >= 4: racks(b, 2, 7, 'south', 2)
    if l >= 5: racks(b, 2, 9, 'south', 2)
    # bunks: every head has the middle aisle beside it, the locker stands at the head: from a bed nobody gets up on a half-built wall (rule 14)
    for x, z in ((2, 12), (4, 12), (2, 15), (4, 15), (2, 18))[:l]:
        b.put(x, 1, z, 'barrel[facing=up]'); b.put(x, 1, z+1, 'green_bed[facing=north,part=head]'); b.put(x, 1, z+2, 'green_bed[facing=north,part=foot]')
    if l >= 5: table(b, 4, 18, m, ('south',), 'sit_in'); each(b, 1, 'bookshelf', (4, 20))
    # stalls
    for i in range(l):
        x = 8+3*i; b.pad(x, x+1, 8, 10, 'coarse_dirt'); b.tag(x, 1, 9, 'stall'); b.box(x-1, x-1, 1, 4, 8, 8, m.post); b.box(x-1, x-1, 1, 1, 9, 10, 'spruce_planks'); b.box(x-1, x-1, 2, 2, 9, 10, 'spruce_fence')
        each(b, 1, 'hay_block', (x+1, 10)); each(b, 1, 'composter[level=5]' if l < 4 else 'water_cauldron[level=3]', (x, 10)); each(b, 3, m.glass, (x, 11), (x+1, 11)); hang(b, x, 4, 8)
    # open bays to the road, one more every second level, hazard-striped posts from level 4
    for x in (7, 13, 19)[:(l+1)//2]:
        b.box(x, x+2, 1, 3, 4, 4, AIR); b.box(x-1, x+3, 4, 4, 4, 4, m.top)
        for y in (1, 2, 3): each(b, y, m.rib if l < 4 else ('yellow', 'black')[y % 2]+'_concrete', (x-1, 4), (x+3, 4))
    for x in (11, 17)[:l//2]:
        b.box(x, x, 2, 3, 4, 4, m.glass); b.put(x, 1, 5, 'hay_block' if x == 11 else 'barrel[facing=up]')
        if l < 4: b.box(x-1, x+1, 1, 1, 2, 2, 'spruce_fence')                         # hitching rail
    front(b, l, m, 1, 22, 3, 2, 4); b.pad(6, 10, 0, 3, m.pad)
    if l == 3: b.pad(12, 16, 0, 3, m.pad)
    for x in (8, 14)[:1 if l < 3 else 2]: b.tag(x, 1, 1, 'patrol_point')
    # paddock: feed by the barn wall, show jumps in the middle
    each(b, 1, 'hay_block', (7, 12))
    for x, z in ((10, 16), (15, 16), (12, 18))[:pick(l, 0, 1, 2, 2, 3)]:
        for k in range(3): b.put(x+k, 1, z, ('red', 'white')[k % 2]+('_wool' if l < 3 else '_concrete'))
    if l < 5: bales(b, x1+2, 6, pick(l, 4, 6, 8, 6))
    if l >= 4: cupola(b, 11, 7, 8, m, l >= 5); lamp_post(b, 23, 2); lamp_post(b, 0, 2)
    if l >= 5: flag(b, 17, 1, 10); flood(b, 23, 17, 8, 'west')

def skiff(b, x, z):
    """open rowing boat, 3 wide and 5 long, bow to the north"""
    b.box(x, x+2, 0, 0, z+1, z+4, 'spruce_planks'); b.put(x+1, 0, z, 'spruce_planks'); b.box(x+1, x+1, 0, 0, z+1, z+3, 'spruce_slab')
    b.box(x, x, 1, 1, z+1, z+4, 'spruce_slab'); b.box(x+2, x+2, 1, 1, z+1, z+4, 'spruce_slab'); b.put(x+1, 1, z, 'spruce_slab'); b.put(x+1, 1, z+4, 'spruce_slab')
def launch(b, x, z):
    """harbour launch, 3 wide and 7 long, bow to the north"""
    b.box(x, x+2, 0, 0, z+1, z+6, 'gray_concrete'); b.put(x+1, 0, z, 'gray_concrete'); b.box(x+1, x+1, 0, 0, z+2, z+5, 'spruce_planks')
    b.box(x, x+2, 1, 1, z+1, z+1, 'gray_concrete'); b.put(x+1, 1, z, 'polished_deepslate_slab')
    for i in (x, x+2): b.box(i, i, 1, 1, z+2, z+6, 'gray_concrete'); b.put(i, 2, z+3, 'gray_stained_glass_pane')
    b.put(x+1, 1, z+6, 'gray_concrete'); b.put(x+1, 1, z+3, 'gray_concrete'); b.put(x+1, 2, z+3, 'gray_stained_glass_pane'); b.put(x+1, 1, z+5, 'dark_oak_stairs[facing=south]')
    b.box(x+1, x+1, 2, 3, z+6, z+6, 'iron_bars'); b.put(x+1, 4, z+6, 'lantern')

@hut('agriculture/husbandry/fisherman', 24, 24, 12, f=3)
def fisherman(b, l, m):
    """boathouse, quay, jetty and a pond two blocks deep that is large enough to fish on its own away from the coast"""
    z1 = pick(l, 9, 10, 11, 12, 13)
    b.box(11, 23, -2, -1, 4, 22, 'cobblestone'); b.pad(11, 23, 4, 22, 'cobblestone' if l < 2 else 'stone_bricks'); b.box(12, 22, -1, 0, 5, 21, 'water'); b.pad(10, 11, 3, 22, m.pad)
    gable(b, 2, 9, 3, z1, m, 'z', win=False); front(b, l, m, 2, 9, 2, 5, 6); fdoor(b, 5, 3, m, n=2); folded(b, (3, 4, 7, 8), 2, m); sign(b, 5, 3, 2); door(b, 9, 7, 'west')
    # jetty on piles, a block longer every level
    L = pick(l, 3, 4, 5, 6, 6); deck = 'spruce_slab[type=top,waterlogged=true]'; b.box(12, 11+L, 0, 0, 12, 13, deck)
    if l >= 3: b.box(10+L, 11+L, 0, 0, 11, 14, deck)
    for x in range(13, 12+L, 3): each(b, -1, 'spruce_log[axis=y]', (x, 12), (x, 13))
    fence_line(b, [(11, 10), (11, 4), (23, 4)])                                       # rail on the hut and road sides
    if l >= 4: launch(b, 13, 15)
    elif l >= 2: skiff(b, 13, 16)
    each(b, 1, 'spruce_fence', (11+L, 12), (11, 16), (11, 20)); each(b, 2, 'lantern', (11+L, 12), (11, 4), (11, 20))
    each(b, 1, 'spruce_fence', (23, 20)); each(b, 2, 'lantern', (23, 20), (17, 4), (23, 4))
    # inside
    for x in (2, 9): each(b, 2, m.glass, (x, 5), *[(x, 9)]*(l >= 2), *[(x, 11)]*(l >= 5))
    b.hut(3, 4, 'fisherman', 'east'); rack(b, 8, 4, 'west'); each(b, 1, 'barrel[facing=up]', (3, 5), (8, 5)); each(b, 2, 'barrel[facing=west]', (8, 5))
    if l >= 2: racks(b, 3, 7, 'south')
    if l >= 3: racks(b, 8, 9, 'south'); each(b, 1, 'smoker[facing=east]', (3, 6)); each(b, 1, 'water_cauldron[level=3]', (3, 9))
    if l >= 4: racks(b, 3, 10, 'south'); each(b, 1, m.desk, (5, 9), (6, 9)); each(b, 1, f'{m.chair}_stairs[facing=south]', (5, 10), (6, 10))
    if l >= 5: racks(b, 3, 7, 'south', 2); racks(b, 8, 9, 'south', 2); each(b, 1, 'barrel[facing=up]', (8, 11), (8, 12)); each(b, 2, 'barrel[facing=west]', (8, 12))
    # yard: net frames, smokehouse, fish crates
    for x, z in ((3, 16), (3, 18))[:min(l, 2)]:
        for i in (x, x+4): b.box(i, i, 1, 2, z, z, 'spruce_fence')
        b.box(x, x+4, 3, 3, z, z, 'spruce_slab'); b.box(x+1, x+3, 2, 2, z, z, 'iron_bars')          # no chains: rule 17
    crates(b, 9, 19 if l < 3 else 20, pick(l, 1, 2, 3, 4, 6))
    if l >= 3:
        b.box(4, 6, 1, 2, 21, 22, 'stone_bricks'); b.put(5, 1, 21, 'smoker[facing=north]'); b.box(4, 6, 3, 3, 21, 22, 'stone_brick_slab'); b.box(5, 5, 3, 4, 22, 22, 'stone_bricks'); b.put(5, 5, 22, 'campfire'); lamp_post(b, 9, 17)
    if l >= 4: b.pad(2, 9, z1+1, 23, m.pad); lamp_post(b, 1, 14); cupola(b, 5, 7, 7, m, l >= 5)
    if l >= 5: flood(b, 13, 2, 8, 'south')

@hut('agriculture/husbandry/beekeeper', 16, 16, 11)
def beekeeper(b, l, m):
    """honey house with a side door to a fenced flower meadow, one hive per level on stands along the far fence"""
    z1 = pick(l, 9, 9, 12, 12, 12); quonset(b, 1, 7, 3, z1, m, 3, 2, 3); front(b, l, m, 1, 7, 2, 3, 5); fdoor(b, 4, 3, m); sign(b, 4, 3, 2); door(b, 7, 5, 'east'); b.pad(8, 8, 3, 7, m.pad)
    b.pad(9, 15, 1, 14, 'grass_block'); ring(b, [(9, 1), (15, 1), (15, 14), (9, 14), (9, 1)], [(9, 5, 'west')], [(9, 1), (15, 14)]+[(15, 1), (9, 14)]*(l >= 3), m.post)
    for k in range(l):                                                                # bees leave by the front, so the block west of each hive stays open
        z = 3+2*k; b.put(13, 1, z, 'stripped_spruce_log[axis=y]'); b.put(13, 2, z, 'beehive[facing=west]')
        if l < 3: b.put(13, 3, z, m.edge)
    if l >= 3:                                                                        # common roof over the hives
        zr = 4+2*l
        for z in (2, zr): b.box(14, 14, 1, 3, z, z, m.post if l > 3 else 'spruce_fence')
        b.box(12, 14, 4, 4, 2, zr, m.edge); b.box(13, 13, 4, 4, 3, zr-1, m.roof)
    F = ('dandelion', 'poppy', 'azure_bluet', 'oxeye_daisy', 'cornflower'); trough(b, 11, 11, 13, 13)
    for x in (10, 11, 12):
        for z in range(2, 14):
            if (x*5+z*3) % 7 < l+1 and (x, z) not in ((10, 5), (11, 13)): b.put(x, 1, z, F[(x+z*2) % 5])
    b.hut(2, 4, 'beekeeper', 'east'); rack(b, 6, 4, 'west'); each(b, 1, 'barrel[facing=up]', (2, 5), (6, 7))
    if l >= 2: racks(b, 2, 6, 'south'); each(b, 1, 'crafting_table', (6, 8))
    if l >= 3: racks(b, 2, 9, 'south'); each(b, 1, 'water_cauldron[level=3]', (6, 9)); each(b, 1, 'barrel[facing=up]', (2, 11))
    if l >= 4: racks(b, 6, 10, 'south'); each(b, 1, m.desk, (4, 11)); each(b, 2, 'potted_oxeye_daisy', (4, 11)); lamp_post(b, 0, 2)
    if l >= 5: racks(b, 2, 6, 'south', 2); racks(b, 2, 9, 'south', 2); tank(b, 5, 14, 4, 1, 'yellow_concrete'); b.pad(1, 3, 13, 15, m.pad); crates(b, 1, 14, 5)        # a step clear of the wall, or they lead onto the roof

def tractor(b, x, z):
    """field tractor, 3 wide and 4 long, nose to the north, big wheels at the back"""
    b.box(x+1, x+1, 1, 1, z, z+3, 'polished_deepslate'); b.box(x+1, x+1, 2, 2, z, z+1, 'green_concrete'); b.put(x+1, 3, z, 'polished_deepslate_wall'); b.put(x+1, 2, z+2, 'polished_deepslate_slab'); b.put(x+1, 2, z+3, 'dark_oak_stairs[facing=south]')
    for i in (x, x+2): b.put(i, 1, z, 'black_concrete'); b.box(i, i, 1, 2, z+2, z+3, 'black_concrete')
def silo(b, l, m, cx, cz, h, r):
    """grain silo: timber, then brick, then painted concrete"""
    body, band = pick(l, ('spruce_planks', 'spruce_log[axis=y]'), ('stone_bricks', 'dark_oak_planks'), ('white_concrete', 'red_concrete')); tank(b, cx, cz, h, r, band, body); b.put(cx, h+1, cz, m.edge)
    for x in range(cx-r, cx+r+1):
        for z in range(cz-r, cz+r+1):
            if l < 3 and b.get(x, 0, z) == norm('smooth_stone'): b.put(x, 0, z, 'cobblestone')
def trailer(b, x, z):
    """hay trailer, 3 wide and 5 long"""
    b.box(x, x+2, 1, 1, z, z+4, 'spruce_slab[type=top]'); b.put(x+1, 1, z-1, 'polished_deepslate_slab')
    for i in (x, x+2): b.box(i, i, 1, 1, z+1, z+1, 'black_concrete'); b.box(i, i, 1, 1, z+3, z+3, 'black_concrete')
    b.box(x, x+2, 2, 2, z+1, z+4, 'hay_block[axis=z]'); b.box(x+1, x+1, 3, 3, z+2, z+4, 'hay_block[axis=z]')

@hut('agriculture/horticulture/farmer', 16, 24, 14)
def farmer(b, l, m):
    """arched field barn with grain silos, a hay shelter and, later, a tractor and trailer in the yard"""
    z1, st = pick(l, (11, 4), (13, 5), (15, 4), (18, 5), (19, 4)); quonset(b, 1, 9, 3, z1, m, 4, 3, st, lights=pick(l, (6,), (6,), (6, 12), (6, 12), (6, 10, 14))); front(b, l, m, 1, 9, 2, 4, 6); fdoor(b, 5, 3, m); folded(b, (2, 3, 7, 8), 2, m); sign(b, 5, 3, 2); bracket(b, 5, 6, 2)     # lamps where no rib or skylight comes at the next level (rule 15)
    b.hut(2, 4, 'farmer', 'east'); each(b, 1, 'crafting_table', (2, 5)); b.tag(3, 1, 5, 'work'); racks(b, 2, 7, 'south'); each(b, 1, 'composter[level=8]', (2, 9)); each(b, 1, 'barrel[facing=up]', (8, 4))
    b.put(8, 1, 6, m.desk); b.put(8, 1, 7, f'{m.chair}_stairs[facing=south]'); b.tag(8, 1, 7, 'sit_in'); each(b, 1, 'hay_block', (8, 9), (8, 10), (7, 10)); each(b, 2, 'hay_block', (8, 10))
    if l >= 2: racks(b, 2, 11, 'south'); each(b, 1, 'composter[level=8]', (2, 10)); each(b, 1, 'barrel[facing=up]', (8, 12)); each(b, 2, 'lantern', (8, 6))
    if l >= 3: racks(b, 8, 13, 'south'); each(b, 1, m.desk, (5, 9), (5, 10)); each(b, 1, 'composter[level=4]', (5, 11)); each(b, 1, 'barrel[facing=up]', (2, 13)); each(b, 1, 'water_cauldron[level=3]', (2, 14))
    if l >= 4: racks(b, 8, 15, 'south'); racks(b, 2, 7, 'south', 2); each(b, 2, 'barrel[facing=east]', (2, 13))
    if l >= 5:                                                                        # hay loft over the back bay
        racks(b, 2, 15, 'south'); racks(b, 2, 11, 'south', 2); racks(b, 8, 13, 'south', 2); b.box(2, 8, 4, 4, 16, 18, 'spruce_planks'); b.box(7, 7, 1, 3, 16, 16, m.post); b.box(3, 6, 5, 5, 16, 16, 'spruce_fence'); b.put(5, 3, 17, 'lantern[hanging=true]')
        for y in range(1, 5): b.put(7, y, 15, 'ladder[facing=north]')
        b.box(3, 4, 5, 5, 17, 18, 'hay_block[axis=x]'); b.box(3, 3, 6, 6, 17, 18, 'hay_block'); each(b, 5, 'hay_block', (6, 18), (7, 18)); each(b, 1, 'hay_block', (3, 18), (4, 18), (5, 18), (2, 18), (4, 17)); each(b, 2, 'hay_block', (2, 18), (3, 18))
    # yard
    b.pad(10, 15, 3, 21, 'coarse_dirt' if l < 3 else m.pad); silo(b, l, m, 13, 7, pick(l, 4, 5, 7, 8, 9), 2)
    for k in range(pick(l, 4, 8, 12, 14, 16)): b.put(11+k % 4, 1+k//8, 12+(k//4) % 2, f'hay_block[axis={"xz"[k//8]}]')
    if l >= 3:                                                                        # open hay barn
        for x in (10, 15): [b.box(x, x, 1, 3, z, z, m.post) for z in (11, 15)]
        b.box(10, 15, 4, 4, 11, 15, m.edge); b.box(11, 14, 4, 4, 12, 14, m.roof); b.put(12, 3, 14, 'lantern[hanging=true]')
    lamp_post(b, 10, 2); lamp_post(b, 15, 9); lamp_post(b, 10 if l < 3 else 15, 16 if l < 3 else 22)
    if l >= 4: tractor(b, 12, 0)
    if l >= 5: trailer(b, 10, 17); tank(b, 14, 19, 6, 1, 'green_concrete'); flood(b, 14, 23, 8, 'north')

def loader(b, x, z):
    """wheel loader, 3 wide and 5 long, bucket to the north"""
    b.box(x, x+2, 1, 1, z, z, 'polished_deepslate_slab'); b.box(x+1, x+1, 1, 1, z+1, z+4, 'yellow_concrete'); b.put(x+1, 2, z+3, 'yellow_concrete'); b.put(x+1, 2, z+2, 'gray_stained_glass'); b.put(x+1, 3, z+2, 'polished_deepslate_slab'); b.put(x+1, 2, z+4, 'polished_deepslate_slab')
    for i in (x, x+2): b.put(i, 1, z+1, 'black_concrete'); b.put(i, 1, z+4, 'black_concrete'); b.put(i, 1, z+3, 'yellow_concrete')

@hut('agriculture/horticulture/composter', 16, 16, 10)
def composter(b, l, m):
    """three-sided compost bays under one roof, another bay at levels 2 and 4, heaps of raw material in the yard"""
    x1 = pick(l, 5, 9, 9, 13, 13); b.pad(1, x1, 7, 14, m.pad); front(b, l, m, 1, 14, 1, 6, 8); b.pad(6 if l > 1 else 2, 8, 2, 6, m.pad)
    b.box(1, x1, 1, 3, 14, 14, m.block)
    for x in range(1, x1+1, 4): b.box(x, x, 1, 2, 10, 13, m.block); b.box(x, x, 1, 4, 8, 8, m.post); b.box(x, x, 1, 3, 14, 14, m.post)
    for x in (1, x1): b.box(x, x, 3, 3, 10, 13, m.wall); b.box(x, x, 4, 4, 9, 10, m.top)
    b.box(0, x1+1, 5, 5, 7, 10, m.top); b.box(1, x1, 5, 5, 8, 10, m.roof); b.box(0, x1+1, 4, 4, 11, 15, m.top); b.box(1, x1, 4, 4, 11, 14, m.roof)
    for x in range(3, x1, 4): b.put(x, 4, 9, 'lantern[hanging=true]')
    b.hut(2, 13, 'composter', 'north'); each(b, 1, 'composter[level=8]', (3, 13)); sign(b, 1, 2, 7)
    for x in (4, 6, 8, 10, 12)[:l]: b.put(x, 1, 13, 'barrel_block[facing=north]')
    for x in (7, 11)[:l//2]: b.box(x, x, 1, 1, 12, 13, 'coarse_dirt'); b.put(x, 2, 13, 'coarse_dirt')
    if l >= 2: racks(b, 2, 10, 'south')
    if l >= 3: racks(b, 4, 10, 'south')
    if l >= 4: racks(b, 12, 10, 'south')
    for x, z in ((15, 6), (0, 6), (5, 1)): lamp_post(b, x, z)
    if l >= 5: racks(b, 2, 10, 'south', 2); racks(b, 12, 10, 'south', 2)
    h = 1 if l < 3 else 2; z = 2 if l < 5 else 1; pile(b, 10, 13, z, z+2, 'coarse_dirt', h)
    if l >= 2: pile(b, 1, 4, 2, 4, 'spruce_leaves[persistent=true]', h)
    if l < 4: b.pad(10, 15, 8, 13, 'coarse_dirt'); pile(b, 11, 14, 9, 12, 'podzol', h)
    if l >= 5: b.frame(10, 4, 3, 3, 5); loader(b, 0, 0); b.pop()

def bed(b, x, z0, z1, rows):
    """planting bed two blocks wide: composted soil in the given rows, ferns and flowers in between"""
    P = ('fern', 'poppy', 'short_grass', 'cornflower', 'azure_bluet', 'dandelion', 'oxeye_daisy')
    for z in range(z0, z1+1):
        for i in (x, x+1):
            if z in rows: b.put(i, 0, z, 'composted_dirt')
            else: b.put(i, 0, z, 'podzol'); b.put(i, 1, z, P[(z*3+i) % 7])

@hut('agriculture/horticulture/florist', 16, 24, 11)
def florist(b, l, m):
    """glasshouse with a solid potting room in front; four plots of composted soil per level either side of the middle walk"""
    z1, st = pick(l, (11, 4), (13, 5), (15, 4), (18, 5), (21, 6)); pr = arch(11, 3, 3)
    quonset(b, 2, 12, 3, z1, m, 3, 3, st, win=False, skin='glass', lights=pick(l, (6,), (6,), (6, 12), (6, 11), (8, 14))); front(b, l, m, 2, 12, 2, 6, 8); fdoor(b, 7, 3, m); folded(b, (4, 5, 9, 10), 2, m); sign(b, 7, 3, 2); bracket(b, 7, 5, 2)
    for z in range(4, 3+st):
        for x in range(3, 12): d = min(x-2, 12-x); b.box(x, x, min(pr[d-1]+1, pr[d]), pr[d], z, z, m.roof)
    for z in range(4+st, z1):
        if (z-3) % st: b.box(2, 2, 2, 3, z, z, 'glass'); b.box(12, 12, 2, 3, z, z, 'glass')
    b.pad(3, 11, 3+st, z1-1, m.pad); rows = [9+2*k for k in range(l)]; bed(b, 4, 8, min(rows[-1]+2, z1-1), rows); bed(b, 9, 8, min(rows[-1]+2, z1-1), rows)
    b.hut(4, 4, 'florist', 'south'); rack(b, 3, 5, 'east'); each(b, 1, 'barrel[facing=up]', (3, 4)); each(b, 1, m.desk, (9, 4), (10, 4)); each(b, 2, 'potted_poppy', (9, 4)); each(b, 2, 'flower_pot', (10, 4)); each(b, 1, 'composter[level=8]', (11, 4))
    if l >= 2: rack(b, 11, 5, 'west')
    if l >= 3: racks(b, 3, 6, 'south')
    if l >= 4: racks(b, 11, 6, 'south'); lamp_post(b, 0, 2)
    if l >= 5: racks(b, 3, 6, 'south', 2); racks(b, 11, 6, 'south', 2); tank(b, 14, 20, 5, 1, 'light_blue_concrete')
    lamp_post(b, 14, 2); lamp_post(b, 13, 22)
    n = pick(l, 6, 8, 10, 12, 12); b.pad(14, 15, 5, 5+n, 'grass_block')                # cutting garden
    for k in range(2*n): b.put(14+k % 2, 1, 5+k//2, ('poppy', 'cornflower', 'oxeye_daisy', 'dandelion', 'azure_bluet')[(k//2+k % 2) % 5])
    if l >= 3: b.pad(0, 0, 5, z1, 'grass_block'); b.box(0, 0, 1, 1, 5, z1, 'spruce_leaves[persistent=true]')

@hut('agriculture/horticulture/plantation', 24, 24, 11)
def plantation(b, l, m):
    """work barn on the west side; cane along a ditch, a cactus yard and a bamboo strip to the east"""
    z1, st = pick(l, (11, 4), (13, 5), (15, 4), (15, 4), (19, 4)); quonset(b, 1, 9, 3, z1, m, 3, 3, st, lights=pick(l, (6,), (6,), (6, 10), (6, 10), (6, 10, 14))); front(b, l, m, 1, 9, 2, 4, 6); fdoor(b, 5, 3, m); folded(b, (2, 3, 7, 8), 2, m); sign(b, 5, 3, 2); bracket(b, 5, 5, 2); door(b, 9, 9, 'east')
    b.pad(10, 11, 2, 22, m.pad)
    b.hut(2, 4, 'plantation', 'east'); each(b, 1, 'crafting_table', (2, 5)); b.tag(3, 1, 5, 'work'); rack(b, 8, 4, 'west'); each(b, 1, 'barrel[facing=up]', (2, 6), (8, 5))
    b.put(8, 1, 7, m.desk); b.put(8, 1, 6, f'{m.chair}_stairs[facing=north]'); b.tag(8, 1, 6, 'sit_in')
    if l >= 2: racks(b, 2, 7, 'south'); each(b, 1, 'composter[level=8]', (8, 11)); each(b, 2, 'potted_fern', (8, 7))
    if l >= 3: racks(b, 2, 10, 'south'); racks(b, 8, 12, 'south'); each(b, 1, 'cartography_table', (2, 9)); each(b, 1, 'water_cauldron[level=3]', (2, 13)); each(b, 1, m.desk, (5, 9), (5, 10)); each(b, 1, 'stonecutter[facing=west]', (5, 11))
    if l >= 4: racks(b, 2, 7, 'south', 2); racks(b, 8, 12, 'south', 2); each(b, 1, 'bookshelf', (8, 14)); each(b, 2, 'bookshelf', (8, 14)); each(b, 1, 'barrel[facing=up]', (2, 14))
    if l >= 5: racks(b, 2, 16, 'south'); racks(b, 2, 10, 'south', 2); racks(b, 8, 16, 'south'); each(b, 1, 'barrel[facing=up]', (5, 17), (5, 18)); each(b, 2, 'barrel[facing=north]', (5, 18))
    # cane: both banks of a ditch, so every plot touches water
    n = pick(l, 4, 5, 6, 8, 10); curb = 'cobblestone' if l < 2 else 'stone_bricks'
    b.pad(12, 23, 1, 7, 'grass_block'); b.box(12, 13+n, 0, 0, 3, 5, curb); b.pad(13, 12+n, 4, 4, 'water')
    for x in range(13, 13+n):
        for z in (3, 5): b.put(x, 0, z, 'sand'); b.tag(x, 0, z, 'sugar')
    # cactus: plots two apart both ways, open air on all four sides; 4, 8, 12, 16, 20 plots
    c = pick(l, 2, 4, 4, 4, 5); rows = (9, 11, 13, 15)[:pick(l, 2, 2, 3, 4, 4)]
    b.pad(12, 23, 8, 15, 'coarse_dirt' if l < 3 else 'smooth_stone'); b.pad(13, 12+2*c, 9, rows[-1]+1 if rows[-1] < 15 else 15, 'sand')
    for x in range(13, 13+2*c, 2):
        for z in rows: b.put(x, 0, z, 'sand'); b.tag(x, 0, z, 'cactus')
    # bamboo: two hedges with walks either side
    k = pick(l, 2, 4, 6, 8, 10); b.pad(12, 23, 17, 22, 'grass_block')
    for z in (18, 21):
        b.pad(12, 13+k, z, z, curb)
        for x in range(13, 13+k): b.put(x, 0, z, 'dirt'); b.tag(x, 0, z, 'bamboo')
    for x, z in ((12, 7), (12, 16), (23, 7), (23, 16)): lamp_post(b, x, z)
    if 2 <= l < 5:                                                                    # packing shed, replaced by the longer barn at level 5
        b.pad(2, 8, z1+1, 19, m.pad); leanto(b, 2, 8, z1+2, 19, m); crates(b, 3, 17, 3+l); each(b, 1, 'barrel[facing=up]', (7, 18)); each(b, 1, 'composter[level=8]', (6, 18)); each(b, 2, 'lantern', (7, 18))
    if l >= 4:                                                                        # irrigation tower
        for x in (4, 6): [b.box(x, x, 1, 3, z, z, m.post) for z in (20, 22)]
        b.oy = 3; tank(b, 5, 21, 4, 1, 'light_blue_concrete'); b.oy = 0
    if l >= 5: flood(b, 14, 0, 8, 'south')
