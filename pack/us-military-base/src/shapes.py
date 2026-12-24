"""Airbase look: arched hangars, pitched barracks, flat blocks, towers and base props. y=0 ground."""
import math
from engine import *

class M:  # material tier per level: 1-2 field build, 3+ permanent base
    def __init__(m, l):
        m.l = l
        m.wall = ['spruce_planks', 'green_concrete', 'green_terracotta'][min(l, 3)-1]
        m.base = ['spruce_planks', 'stone_bricks', 'cyan_terracotta'][min(l, 3)-1]
        m.rib = ['spruce_log[axis=y]', 'dark_oak_planks', 'polished_deepslate'][min(l, 3)-1]
        m.roof = 'green_concrete'
        m.edge = ['spruce_slab', 'dark_oak_slab', 'polished_deepslate_slab'][min(l, 3)-1]
        m.top = ['spruce_planks', 'dark_oak_planks', 'polished_deepslate'][min(l, 3)-1]   # flat roofs
        m.floor = ['spruce_planks', 'spruce_planks', 'polished_andesite'][min(l, 3)-1]
        m.pad = ['gravel', 'gravel', 'smooth_stone'][min(l, 3)-1]
        m.road = ['gravel', 'smooth_stone', 'gray_concrete'][min(l, 3)-1]
        m.glass = 'glass' if l < 3 else 'gray_stained_glass'
        m.sky = 'glass' if l < 4 else 'glowstone'
        m.post = 'spruce_log[axis=y]' if l < 3 else 'polished_deepslate'
        m.desk = 'spruce_slab[type=top]' if l < 3 else 'dark_oak_slab[type=top]'
        m.chair = 'spruce' if l < 3 else 'dark_oak'
        m.block = ['spruce_planks', 'stone_bricks', 'stone_bricks'][min(l, 3)-1]

FONT = {'0':'111101101101111','1':'010110010010111','2':'111001111100111','3':'111001111001111','4':'101101111001001','5':'111100111001111','A':'010101111101101','B':'110101110101110','C':'111100100100111',
        'D':'110101101101110','E':'111100110100111','F':'111100110100100','G':'111100101101111','H':'101101111101101','I':'111010010010111','L':'100100100100111','M':'101111111101101','N':'111101101101101',
        'O':'111101101101111','P':'111101111100100','Q':'111101101111001','R':'110101110101101','S':'111100111001111','T':'111010010010010','U':'101101101101111','V':'101101101101010','W':'101101111111101','X':'101101010101101','+':'000010111010000'}
def text(b, s, x, z, col='white_concrete', y=0, scale=1):
    """flat lettering readable from the front (north side), i.e. seen from above with north down"""
    w = (4*len(s)-1)*scale
    for i, ch in enumerate(s):
        for r in range(5):
            for c in range(3):
                if FONT[ch][r*3+c] == '1':
                    for a in range(scale):
                        for q in range(scale): b.put(x+w-1-((i*4+c)*scale+a), y, z+(4-r)*scale+(scale-1-q), col)
def walltext(b, s, x, y, z, col='white_concrete'):
    """lettering on a north-facing wall, bottom-left seen from outside at x (east end)"""
    for i, ch in enumerate(s):
        for r in range(5):
            for c in range(3):
                if FONT[ch][r*3+c] == '1': b.put(x-(i*4+c), y+4-r, z, col)

# ---------- openings
def door(b, x, z, face='south', wood='spruce', hinge='left', y=1):
    for h, q in (('lower', y), ('upper', y+1)): b.put(x, q, z, f'{wood}_door[facing={face},half={h},hinge={hinge}]')
def door2(b, x, z, face='south', wood='spruce', y=1):
    """double door occupying x and x+1 (north/south walls) or z and z+1 (east/west walls)"""
    if face in ('south', 'north'):
        door(b, x, z, face, wood, 'right' if face == 'south' else 'left', y); door(b, x+1, z, face, wood, 'left' if face == 'south' else 'right', y)
    else:
        door(b, x, z, face, wood, 'left' if face == 'west' else 'right', y); door(b, x, z+1, face, wood, 'right' if face == 'west' else 'left', y)
def fdoor(b, x, z, m, face='south', n=1):
    """framed door in a north/south wall: posts and lintel in the rib material"""
    for y in (1, 2): b.put(x-1, y, z, m.rib); b.put(x+n, y, z, m.rib)
    b.box(x-1, x+n, 3, 3, z, z, m.top)
    door(b, x, z, face) if n == 1 else door2(b, x, z, face)
def opening(b, x0, x1, z0, z1, h=2): b.box(x0, x1, 1, h, z0, z1, AIR)
def hazard(b, x0, x1, z, y=0):
    for x in range(x0, x1+1): b.put(x, y, z, 'yellow_concrete' if x % 2 else 'black_concrete')
def sign(b, x, y, z, face='north', wood='spruce'):
    b.put(x, y, z, f'{wood}_wall_sign[facing={face}]'); b.tag(x, y, z, 'building_sign')

PLATE = 'stone_bricks'
def hang(b, x, y, z):
    """lamp under a ceiling that is built of something else at the next level: its plate stays the same, so the lamp keeps its hold (rule 15)"""
    b.put(x, y+1, z, PLATE); b.put(x, y, z, 'lantern[hanging=true]')

# ---------- buildings
def arch(w, hw, hr):
    r = (w-1)/2; o = []
    for i in range(int(math.ceil(w/2))):
        o.append(hw if i == 0 else hw+int(round(hr*math.sqrt(max(0, 1-((r-i)/r)**2)))))
    return o
def quonset(b, x0, x1, z0, z1, m, hw=3, hr=3, step=4, front='wall', back='wall', win=True, floor=None, lights=True, skin=None):
    w = x1-x0+1; pr = arch(w, hw, hr); skin = skin or m.roof
    b.pad(x0, x1, z0, z1, floor or m.floor)
    for z in range(z0, z1+1):
        rib = (z-z0) % step == 0 or z == z1
        for i in range(w):
            d = min(i, w-1-i); h = pr[d]; lo = pr[d-1]+1 if d else 1; x = x0+i
            for y in range(min(lo, h), h+1):
                q = ('spruce_planks' if d and m.l < 2 else m.rib) if rib else (m.base if y == 1 else m.wall) if d == 0 else skin
                if win and d == 0 and y == 2 and not rib and (z-z0) % step in ((step//2,) if step < 6 else (step//2-1, step//2, step//2+1)): q = m.glass
                b.put(x, y, z, q)
        if not rib and (z-z0) % step == step//2 and m.l >= 2:
            for x in {x0+(w-1)//2, x0+w//2}: b.put(x, pr[-1], z, m.sky)
        if z in lights if isinstance(lights, tuple) else lights and (z-z0+1) % step == 0 and z0 < z < z1-1: b.put(x0+(w-1)//2, pr[-1]-1, z, 'lantern[hanging=true]')     # beside a rib: the skin there is the same at every level (rule 15)
    if lights is True and z1-z0 <= step: b.put(x0+(w-1)//2, pr[-1]-1, (z0+z1)//2+(1 if (z0+z1)//2-z0 == step//2 and m.l >= 2 else 0), 'lantern[hanging=true]')
    for z, kind in ((z0, front), (z1, back)):
        if kind == 'open': continue
        for i in range(1, w-1):
            for y in range(1, pr[min(i, w-1-i)]): b.put(x0+i, y, z, m.base if y == 1 else m.wall)
        if win:
            for i in (2, w-3): b.put(x0+i, 2, z, m.glass)
        if m.l >= 3:
            for i in {(w-1)//2, w//2}: b.put(x0+i, pr[-1]-2, z, 'iron_bars')
    return pr
def gable(b, x0, x1, z0, z1, m, axis='x', hw=3, over=1, win=True, floor=None, lights=True, step=5, roof=None, open_=False):
    """pitched roof, ridge along axis; wall height hw"""
    roof = roof or m.roof
    b.pad(x0, x1, z0, z1, floor or m.floor)
    if open_:
        for x in range(x0, x1+1):
            for z in range(z0, z1+1):
                if x in (x0, x1) or z in (z0, z1):
                    a = (x-x0) if z in (z0, z1) else (z-z0)
                    if a % 4 == 0 or (x in (x0, x1) and z in (z0, z1)): b.box(x, x, 1, hw, z, z, m.post)
                    b.put(x, hw, z, m.top)
    else:
        b.shell(x0, x1, 1, hw, z0, z1, m.wall); b.shell(x0, x1, 1, 1, z0, z1, m.base)
        for x in (x0, x1):
            for z in (z0, z1): b.box(x, x, 1, hw, z, z, m.rib)
        if win:
            for x in range(x0+2, x1-1):
                if (x-x0) % step in (2, 3):
                    for z in (z0, z1): b.put(x, 2, z, m.glass)
            for z in range(z0+2, z1-1):
                if (z-z0) % step in (2, 3):
                    for x in (x0, x1): b.put(x, 2, z, m.glass)
    lo, hi = (z0, z1) if axis == 'x' else (x0, x1); a0, a1 = (x0, x1) if axis == 'x' else (z0, z1)
    top = {}
    for t in range(lo-over, hi+over+1):
        d = min(t-(lo-over), hi+over-t); y = hw+1+d//2; top[t] = y
        for a in range(a0-over, a1+over+1):
            x, z = (a, t) if axis == 'x' else (t, a); edge = a in (a0-over, a1+over)
            b.put(x, y, z, m.top if edge else roof)
        if lo <= t <= hi:
            for yy in range(hw+1, y):
                for a in (a0, a1): x, z = (a, t) if axis == 'x' else (t, a); b.put(x, yy, z, m.wall if not open_ else m.top)
    c = (lo+hi)//2
    if lights:
        for a in range(a0+2, a1-1, 5): x, z = (a, c) if axis == 'x' else (c, a); b.put(x, top[c]-1, z, 'lantern[hanging=true]')
    return top
def flat(b, x0, x1, z0, z1, m, h=4, wall=None, base=None, win=True, floor=None, parapet=True, lights=True, step=5, top=None):
    wall = wall or m.wall; base = base or m.base; b.pad(x0, x1, z0, z1, floor or m.floor)
    b.shell(x0, x1, 1, h, z0, z1, wall); b.shell(x0, x1, 1, 1, z0, z1, base)
    for x in (x0, x1):
        for z in (z0, z1): b.box(x, x, 1, h, z, z, m.rib)
    if win:
        for x in range(x0+2, x1-1):
            if (x-x0) % step in (2, 3):
                for z in (z0, z1): b.box(x, x, 2, 3 if h > 3 else 2, z, z, m.glass)
        for z in range(z0+2, z1-1):
            if (z-z0) % step in (2, 3):
                for x in (x0, x1): b.box(x, x, 2, 3 if h > 3 else 2, z, z, m.glass)
    b.box(x0, x1, h+1, h+1, z0, z1, top or m.top)
    if parapet: b.shell(x0, x1, h+2, h+2, z0, z1, m.edge)
    if lights:
        for x in range(x0+3, x1-1, 5):
            for z in range(z0+3, z1-1, 5): hang(b, x, h, z)
def bunker(b, x0, x1, z0, z1, m, h=4, slope=3, floor=None):
    """earth-covered: solid box with grass banks on the sides and roof, dark face to the north"""
    b.pad(x0, x1, z0, z1, floor or m.floor)
    for x in range(x0-slope, x1+slope+1):
        out = max(x0-x, x-x1, 0); H = h+2-out if out else h+2
        for z in range(z0, z1+1):
            for y in range(1, H+1):
                inside = x0 < x < x1 and z0 < z < z1 and y <= h
                if inside: continue
                edge = z == z0
                q = m.rib if edge else 'grass_block' if y == H else ('stone_bricks' if (x0 <= x <= x1 and y <= h+1) else 'dirt')
                b.put(x, y, z, q)
    for x in range(x0+3, x1, 5):
        for z in range(z0+3, z1, 5): b.put(x, h, z, 'lantern[hanging=true]')

# ---------- interior rows
class Row:
    """things standing along a wall. kind: W E B F (west/east/back/front wall of the room x0..x1,z0..z1 = inner cells)"""
    def __init__(s, b, kind, x0, x1, z0, z1, m, start=0):
        s.b, s.m, s.k = b, m, start; s.end = start
        s.at, s.face, s.along = {'W': (lambda k, d: (x0+d, z0+k), 'east', 'south'), 'E': (lambda k, d: (x1-d, z0+k), 'west', 'south'),
                                 'B': (lambda k, d: (x0+k, z1-d), 'north', 'east'), 'F': (lambda k, d: (x0+k, z0+d), 'south', 'east')}[kind]
    def P(s, d, y, q, dk=0): x, z = s.at(s.k+dk, d); s.b.put(x, y, z, q); return x, z
    def add(s, spec, lvl):
        """spec: 'H@builder C r2 R3 _ X4' = item code + first level it appears at"""
        for it in spec.split():
            code = it.rstrip('0123456789') if '@' not in it else it; mn = int(it[len(code):] or 1) if '@' not in it else 1
            n = {'R': 2, 'RR': 2, 'RRR': 2}.get(code, 1)
            if lvl >= mn and code != '_': s.paint(code); s.end = s.k+n
            s.k += n
        return s
    def rack2(s, y): s.P(0, y, f'blockminecoloniesrack[facing={s.along},variant=blockrackempty]'); s.P(0, y, f'blockminecoloniesrack[facing={OPP[s.along]},variant=blockrackair]', 1)
    def paint(s, c):
        f, b, m = s.face, s.b, s.m
        if c.startswith('H@'): x, z = s.at(s.k, 0); b.hut(x, z, c[2:], f); return
        one = {'r': f'blockminecoloniesrack[facing={f}]', 'C': 'crafting_table', 'F': f'furnace[facing={f}]', 'BF': f'blast_furnace[facing={f}]', 'SM': f'smoker[facing={f}]', 'A': f'anvil[facing={s.along}]',
               'S': 'smithing_table', 'T': f'stonecutter[facing={f}]', 'L': f'loom[facing={f}]', 'W': 'water_cauldron[level=3]', 'b': 'barrel[facing=up]', 'bf': f'barrel[facing={f}]', 'G': f'grindstone[face=floor,facing={f}]',
               'c': 'cartography_table', 'l': 'fletching_table', 'E': f'lectern[facing={f}]', 'J': 'jukebox', 'N': 'note_block', 'h': 'hay_block', 'M': 'composter', 'CH': f'chest[facing={f}]', 'EC': f'ender_chest[facing={f}]', 'K': 'bookshelf',
               'ET': 'enchanting_table', 'O': 'polished_andesite'}.get(c)
        if c == 'R': s.rack2(1)
        elif c == 'RR': s.rack2(1); s.rack2(2)
        elif c == 'RRR': s.rack2(1); s.rack2(2); s.rack2(3)
        elif c == 'KK': s.P(0, 1, 'bookshelf'); s.P(0, 2, 'bookshelf')
        elif c == 'KKK': [s.P(0, y, 'bookshelf') for y in (1, 2, 3)]
        elif c == 'B': s.P(0, 1, 'barrel[facing=up]'); s.P(0, 2, f'barrel[facing={f}]')
        elif c == 'P': s.P(0, 1, 'polished_andesite'); s.P(0, 2, 'brewing_stand')
        elif c == 'X': s.P(0, 1, f'green_bed[facing={OPP[f]},part=head]'); s.P(1, 1, f'green_bed[facing={OPP[f]},part=foot]')
        elif c == 'XW': s.P(0, 1, f'white_bed[facing={OPP[f]},part=head]'); s.P(1, 1, f'white_bed[facing={OPP[f]},part=foot]')
        elif c == 'D': s.P(0, 1, m.desk); x, z = s.P(1, 1, f'{m.chair}_stairs[facing={f}]'); b.tag(x, 1, z, 'sit')
        elif c == 'MAP': s.P(0, 1, 'cartography_table'); s.P(0, 2, 'light_blue_concrete')
        elif one: s.P(0, 1, one)
        else: raise KeyError(c)

# ---------- props
def flagpole(b, x, z, h, big=True):
    """US flag flying west of its pole, so the blue field is top left when seen from the road"""
    b.put(x, 0, z, 'stone_bricks'); b.put(x, 1, z, 'polished_deepslate' if big else 'stone_bricks')
    for y in range(2, h+1): b.put(x, y, z, 'iron_bars' if big else 'spruce_fence')
    R, W, B = 'red_wool', 'white_wool', 'blue_wool'
    rows = ['BBBBRRRRR', 'BBBBWWWWW', 'BBBBRRRRR', 'WWWWWWWWW', 'RRRRRRRRR'] if big else ['BBRRR', 'BBWWW', 'RRRRR']
    for r, row in enumerate(rows):
        for c, ch in enumerate(row): b.put(x-1-c, h-r, z, {'R': R, 'W': W, 'B': B}[ch])
def flood(b, x, z, h=8, face='north', lamp=None):
    lamp = lamp or 'glowstone'; dx, dz = STEP[face]
    b.put(x, 0, z, 'stone_bricks'); b.put(x, 1, z, 'polished_deepslate')
    for y in range(2, h): b.put(x, y, z, 'polished_deepslate_wall')
    b.put(x, h, z, 'polished_deepslate')
    for k in (-1, 0, 1):
        ax, az = (k, 0) if dz else (0, k); b.put(x+ax, h, z+az, 'polished_deepslate'); b.put(x+ax+dx, h, z+az+dz, lamp)
def lamp_post(b, x, z, h=4):
    b.put(x, 0, z, 'stone_bricks')
    for y in range(1, h): b.put(x, y, z, 'spruce_fence')
    b.put(x, h, z, 'lantern')
def tank(b, cx, cz, h, r=2, band='red_concrete', body='white_concrete'):
    for x in range(cx-r-1, cx+r+2):
        for z in range(cz-r-1, cz+r+2):
            q = ((x-cx)**2+(z-cz)**2)**.5
            if q < r+.6:
                b.put(x, 0, z, 'smooth_stone')
                for y in range(1, h+1):
                    if q >= r-.5 or y in (1, h): b.put(x, y, z, band if y == h-1 and q >= r-.5 else body)
    b.put(cx, h+1, cz, 'polished_deepslate_slab')
    if h > 3: b.put(cx, 2, cz, 'lantern')
def crates(b, x, z, n=3, seed=0):
    P = [(0, 1, 0), (1, 1, 0), (0, 1, 1), (0, 2, 0), (1, 1, 1), (1, 2, 0)]
    for k in range(min(n, 6)): dx, y, dz = P[k]; b.put(x+dx, y, z+dz, 'barrel[facing=up]' if (k+seed) % 3 else 'spruce_planks')
def pile(b, x0, x1, z0, z1, q, h=2):
    for x in range(x0, x1+1):
        for z in range(z0, z1+1):
            e = min(x-x0, x1-x, z-z0, z1-z)
            for y in range(1, min(h, 1+e)+1): b.put(x, y, z, q)
def truck(b, x, z, canvas=True):
    """3 wide, 7 long, cab to the north; own simple design"""
    for q in range(7): b.put(x+1, 1, z+q, 'polished_deepslate')
    for wz in (1, 4, 5): b.put(x, 1, z+wz, 'black_concrete'); b.put(x+2, 1, z+wz, 'black_concrete')
    for q in (0, 2, 3, 6): b.put(x, 1, z+q, 'polished_deepslate_slab[type=top]'); b.put(x+2, 1, z+q, 'polished_deepslate_slab[type=top]')
    b.box(x, x+2, 2, 2, z+1, z+1, 'green_concrete'); b.box(x, x+2, 2, 2, z+2, z+2, 'green_concrete'); b.box(x, x+2, 3, 3, z+2, z+2, 'gray_stained_glass')
    b.put(x, 2, z, 'polished_deepslate_slab'); b.put(x+2, 2, z, 'polished_deepslate_slab'); b.put(x+1, 2, z, 'polished_deepslate_slab')
    b.box(x, x+2, 2, 2, z+3, z+6, 'green_concrete')
    b.box(x, x+2, 3, 3, z+3, z+6, 'green_wool' if canvas else 'spruce_planks')
    if canvas: b.box(x+1, x+1, 4, 4, z+3, z+6, 'moss_carpet')
def jeep(b, x, z):
    """3 wide, 5 long, nose to the north"""
    for wz in (1, 3): b.put(x, 1, z+wz, 'black_concrete'); b.put(x+2, 1, z+wz, 'black_concrete')
    for q in range(5): b.put(x+1, 1, z+q, 'polished_deepslate')
    for q in (0, 2, 4): b.put(x, 1, z+q, 'polished_deepslate_slab[type=top]'); b.put(x+2, 1, z+q, 'polished_deepslate_slab[type=top]')
    b.box(x, x+2, 2, 2, z, z+1, 'green_concrete'); b.box(x, x+2, 2, 2, z+3, z+4, 'green_concrete')
    b.put(x, 2, z+2, 'dark_oak_trapdoor[facing=west,open=true]'); b.put(x+2, 2, z+2, 'dark_oak_trapdoor[facing=east,open=true]')
    b.box(x, x+2, 3, 3, z+1, z+1, 'gray_stained_glass_pane')
def dish(b, x, y, z, r=4):
    """radar panel on a short mast"""
    b.box(x, x, y, y+1, z, z, 'polished_deepslate')
    for k in range(-r, r+1):
        for q in range(3):
            if abs(k) == r and q != 1: continue
            b.put(x+k, y+2+q, z+(-1 if abs(k) >= r-1 else 0), 'red_concrete' if q == 1 and k % 2 == 0 else 'white_concrete')
    for k in (1-r, r-1): b.put(x+k, y+3, z, 'white_concrete')
def mast(b, x, z, y0, h):
    for y in range(y0, y0+h): b.put(x, y, z, 'red_concrete' if (y-y0)//2 % 2 == 0 else 'white_concrete')
    b.put(x, y0+h, z, 'lightning_rod[facing=up]')
def vent(b, x, y, z): b.put(x, y, z, 'smooth_stone'); b.put(x, y+1, z, 'iron_trapdoor[half=bottom]')
def chimney(b, x, z, y0, y1, q='stone_bricks', smoke=True):
    b.box(x-1, x+1, y0, y1, z-1, z+1, q); b.box(x, x, y0, y1-(0 if smoke else 1), z, z, q)
    if smoke: b.put(x, y1, z, 'hay_block') if False else None; b.put(x, y1+1, z, 'campfire') 
def fence_line(b, pts, q='spruce_fence', y=1):
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        for x in range(min(x0, x1), max(x0, x1)+1):
            for z in range(min(z0, z1), max(z0, z1)+1): b.put(x, y, z, q)
def gate(b, x, z, face='south', y=1): b.put(x, y, z, f'spruce_fence_gate[facing={face}]')
def winding(b, cells, y1, wood):
    """winding stair in a shaft of 2x2, one turn for every four blocks. cells: the four corners in the order people walk them, the first step stands at
    cells[0], the step at height y1 is level with the upper floor. Three blocks stay free above every step, which also opens the floors on the way.
    Colonists go up here instead of on a ladder (rule 11 in CLAUDE.md)"""
    face = {v: k for k, v in STEP.items()}
    for y in range(1, y1+1):
        (x, z), (u, v) = cells[(y-1) % 4], cells[(y-2) % 4]
        b.put(x, y, z, f'{wood}_stairs[facing={face[(x-u, z-v)]}]')
        for k in range(y+1, min(y+3, y1)+1): b.put(x, k, z, AIR)
def jumpladder(b, x, z, y1, f, y=2):
    """ladder for players only, where nobody from the colony has to go: the lowest rung is missing. The mod sends people up a ladder only from a
    spot that has a rung in it, a player jumps on. So no colonist and no builder ever hangs at its upper end (rule 11 in CLAUDE.md)"""
    b.box(x, x, y, y1, z, z, f'ladder[facing={f}]')
def table(b, x, z, m, seats=(), tag='sit'):
    """one-block table, chairs on the listed sides"""
    b.put(x, 1, z, m.desk)
    for s in seats:
        dx, dz = STEP[s]; b.put(x+dx, 1, z+dz, f'{m.chair}_stairs[facing={s}]'); b.tag(x+dx, 1, z+dz, tag)
