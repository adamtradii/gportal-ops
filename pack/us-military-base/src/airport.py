"""Military airbase schematic. x = along runway (west->east), z = north->south, y=0 is the ground layer."""
import nbtlib, collections, sys
from nbtlib import Compound, List, Int, String

W, H, D = 457, 35, 164          # 457 blocks = 500 yards
BX, BZ, BW, BD = 140, 26, 176, 138   # where the base sits, and its own size
OX = OZ = 0
B = {}

def put(x, y, z, b):
    x += OX; z += OZ
    if 0 <= x < W and 0 <= y < H and 0 <= z < D:
        if b is None: B.pop((x, y, z), None)
        else: B[(x, y, z)] = b

def box(x0, x1, y0, y1, z0, z1, b):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1): put(x, y, z, b)

def shell(x0, x1, y0, y1, z0, z1, b):
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            if x in (x0, x1) or z in (z0, z1):
                for y in range(y0, y1 + 1): put(x, y, z, b)

M = 'minecraft:'
RWY, TAXI, APRON = M+'gray_concrete', M+'light_gray_concrete', M+'smooth_stone'
WHT, YEL, RED, BLK = M+'white_concrete', M+'yellow_concrete', M+'red_concrete', M+'black_concrete'
GRN, OLV, GRASS = M+'green_concrete', M+'green_terracotta', M+'grass_block[snowy=false]'
LAMP, FROG_W, FROG_G = M+'sea_lantern', M+'ochre_froglight[axis=y]', M+'verdant_froglight[axis=y]'
FROG_P = M+'pearlescent_froglight[axis=y]'
IRON, BRICK, DEEP = M+'iron_block', M+'stone_bricks', M+'polished_deepslate'
GLASS = M+'gray_stained_glass'
CYT = M+'cyan_terracotta'
AIRB = M+'air'

def stairs(mat, facing, half='bottom'):
    return f'{M}{mat}_stairs[facing={facing},half={half},shape=straight,waterlogged=false]'
def slab(mat, t='bottom'): return f'{M}{mat}_slab[type={t},waterlogged=false]'
def door(facing, half, hinge='left', mat='iron'):
    return f'{M}{mat}_door[facing={facing},half={half},hinge={hinge},open=false,powered=false]'
def ladder(f): return f'{M}ladder[facing={f},waterlogged=false]'
def button(f): return f'{M}stone_button[face=wall,facing={f},powered=false]'
def lantern(hang): return f'{M}lantern[hanging={"true" if hang else "false"},waterlogged=false]'

# ---------- 3x5 font for painted markings
FONT = {'0':'111101101101111','1':'010110010010111','2':'111001111100111','7':'111001001010010','9':'111101111001111',
        'H':'101101111101101','A':'010101111101101','B':'110101110101110','R':'110101110101101','L':'100100100100111'}

def paint(ch, x, z, b, s=1, rot=0):
    """paint character with top-left at x,z; rot in quarter turns clockwise (seen from above)"""
    p = [(c, r) for r in range(5) for c in range(3) if FONT[ch][r*3+c] == '1']
    w, h = 3, 5
    for _ in range(rot):
        p = [(h-1-r, c) for c, r in p]; w, h = h, w
    for c, r in p: box(x+c*s, x+c*s+s-1, 0, 0, z+r*s, z+r*s+s-1, b)

# ================= GROUND =================
TZ0, TZ1 = 63, 75; TC = 69
EXT = 80                                                          # depth of the runway strip
box(0, W-1, 0, 0, 0, EXT, GRASS)
box(BX, BX+BW-1, 0, 0, EXT+1, D-1, GRASS)

# ---- two 25-wide lanes side by side, full length, ends open
LANES = ((5, 29, 'L', 'R'), (31, 55, 'R', 'L'))                   # z0, z1, letter heading east, letter heading west
box(0, W-1, 0, 0, 5, 55, RWY)
for z0, z1, le, lw in LANES:
    rc = (z0+z1)//2
    for z in (z0+1, z1-1): box(0, W-1, 0, 0, z, z, WHT)
    for x0 in (3, W-15):
        for dz in (3, 6, 9, 14, 17, 20): box(x0, x0+11, 0, 0, z0+dz, z0+dz+1, WHT)
    paint(le, 19, rc-3, WHT, 2, 1); paint('0', 33, rc-8, WHT, 2, 1); paint('9', 33, rc+2, WHT, 2, 1)
    paint(lw, W-29, rc-3, WHT, 2, 3); paint('2', W-43, rc+2, WHT, 2, 3); paint('7', W-43, rc-8, WHT, 2, 3)
    for x in range(51, W-56, 12): box(x, x+6, 0, 0, rc, rc, WHT)
    for x0 in (70, W-75):
        for z in (z0+5, z1-7): box(x0, x0+4, 0, 0, z, z+2, WHT)
    for z in range(z0+2, z1-1, 2): put(0, 0, z, FROG_G); put(W-1, 0, z, FROG_G)
box(0, W-1, 0, 0, 30, 30, YEL)                                    # lane divider
for x in range(4, W, 8):
    for z in (5, 30, 55): put(x, 0, z, FROG_W)

# ---- taxiway along the whole runway, with connectors
def taxi(x0, x1, z0, z1): box(x0, x1, 0, 0, z0, z1, TAXI)
taxi(8, W-9, TZ0, TZ1)
CONN = (14, 121, 228, 335, 442)
for c in CONN: taxi(c-6, c+6, 56, TZ0-1)
box(14, 442, 0, 0, TC, TC, YEL)
for c in CONN:
    box(c, c, 0, 0, 56, TC, YEL)
    box(c-6, c+6, 0, 0, 59, 59, YEL)
    for x in range(c-6, c+7, 2): put(x, 0, 58, YEL)
    for z in range(57, TZ0, 3):
        for x in (c-7, c+7): put(x, 0, z, LAMP)
for x in range(10, W-8, 8):
    if all(abs(x-c) > 7 for c in CONN): put(x, 0, TZ0-1, LAMP)
for x in range(12, W-8, 8):
    if not BX+6 <= x <= BX+169: put(x, 0, TZ1+1, LAMP)
for wx in (100, 356):                                             # windsocks
    put(wx, 0, 59, BRICK)
    for y in range(1, 7): put(wx, y, 59, M+'spruce_fence[east=false,north=false,south=false,waterlogged=false,west=false]')
    for k, c in enumerate(('orange', 'white', 'orange', 'white')): put(wx+1+k, 6, 59, f'{M}{c}_wool')

OX, OZ = BX, BZ                                                   # everything below is in base coordinates
# ---- apron z 50..75
AZ0, AZ1 = 50, 75
box(8, 167, 0, 0, AZ0, AZ1, APRON)
box(8, 167, 0, 0, AZ0, AZ0, YEL)
for x in range(12, 168, 12):
    if x < 114: put(x, 0, AZ0+1, LAMP)

# ================= HANGARS =================
def hangar(x0, letter):
    """37 wide outside (35 inside), 48 deep, arched roof, open to the north"""
    x1, z0, z1 = x0+36, 76, 123
    cx = x0+18
    box(x0, x1, 0, 0, z0, z1, M+'polished_andesite')
    box(cx, cx, 0, 0, AZ0, z1-6, YEL)
    prof = {}
    for i in range(19):                                          # arch: height by distance from the wall
        prof[i] = 9 + round(6.5 * (1 - ((18-i)/18.0)**2) ** .5)
    for z in range(z0, z1+1):
        rib = (z-z0) % 6 == 0 or z == z1
        for i in range(37):
            d = min(i, 36-i); x = x0+i; h = prof[d]
            lo = prof[d-1]+1 if d else 1
            for y in range(min(lo, h), h+1):
                put(x, y, z, DEEP if rib else (GRN if y > 9 else OLV) if not (d == 0 and y in (5, 6) and (z-z0) % 6 in (2, 3, 4)) else GLASS)
            if rib and d and h-1 > 9: put(x, h-1, z, DEEP)
        if (z-z0) % 6 == 3:                                      # roof strip lights
            for x in (cx-10, cx, cx+10):
                hh = prof[min(x-x0, 36-(x-x0))]; put(x, hh, z, LAMP)
    for i in range(1, 36):                                       # rear wall
        for y in range(1, prof[min(i, 36-i)]): put(x0+i, y, z1, CYT if y <= 3 else OLV)
    for x in range(x0+6, x1-5):
        if (x-x0) % 4: box(x, x, 6, 7, z1, z1, GLASS)
    # opening frame + hazard stripe
    for y in range(1, 10):
        for x in (x0, x1): put(x, y, z0, YEL if (y//2) % 2 else BLK)
    for x in range(x0+1, x1): put(x, 0, z0, YEL if (x//2) % 2 else BLK)
    # hangar letter above the rear windows, facing the apron
    for r in range(5):
        for c in range(3):
            if FONT[letter][r*3+c] == '1': put(cx+1-c, 13-r, z1-1, WHT)
    # rear personnel door
    for hh, y in (('lower', 1), ('upper', 2)): put(cx, y, z1, door('north', hh))
    put(cx+1, 2, z1-1, button('north')); put(cx+1, 2, z1+1, button('south'))
    put(cx, 0, z1+1, APRON)
    # workshop along the back wall
    fit = ['crafting_table', 'smithing_table', 'barrel[facing=north,open=false]', 'barrel[facing=north,open=false]', 'stonecutter[facing=north]',
           'anvil[facing=east]', 'chest[facing=north,type=single,waterlogged=false]', 'blast_furnace[facing=north,lit=false]']
    for k, b in enumerate(fit): put(x0+3+k, 1, z1-1, M+b)
    for k in range(5):
        put(x1-3-k, 1, z1-1, M+'barrel[facing=north,open=false]')
        if k % 2 == 0: put(x1-3-k, 2, z1-1, M+'barrel[facing=up,open=false]')

hangar(10, 'A')
hangar(52, 'B')

# ================= CONTROL TOWER =================
tx0, tx1, tz0, tz1 = 94, 104, 78, 88
box(tx0-1, tx1+1, 0, 0, tz0-2, tz1+1, APRON)
box(tx0, tx1, 0, 0, tz0, tz1, M+'polished_andesite')
shell(tx0, tx1, 1, 5, tz0, tz1, BRICK)                           # base
for x in range(tx0+2, tx1-1):
    if x != 99:
        for y in (2, 3): put(x, y, tz0, GLASS); put(x, y, tz1, GLASS)
for z in range(tz0+2, tz1-1):
    for y in (2, 3): put(tx0, y, z, GLASS); put(tx1, y, z, GLASS)
box(tx0, tx1, 6, 6, tz0, tz1, DEEP)
for x in range(tx0, tx1+1):
    for z in range(tz0, tz1+1):
        if x in (tx0, tx1) or z in (tz0, tz1): put(x, 7, z, slab('polished_deepslate'))
sx0, sx1, sz0, sz1 = 96, 102, 80, 86                             # shaft
shell(sx0, sx1, 1, 21, sz0, sz1, WHT)
for y in range(8, 21):
    if y % 6 in (0, 1): shell(sx0, sx1, y, y, sz0, sz1, RED)
for y in (10, 11, 15, 16):
    for p in ((99, sz0), (99, sz1), (sx0, 83), (sx1, 83)): put(p[0], y, p[1], GLASS)
for y in (6, 11, 16, 21): box(sx0+1, sx1-1, y, y, sz0+1, sz1-1, DEEP)
cx0, cx1, cz0, cz1 = 93, 105, 77, 89                             # cab
box(cx0, cx1, 22, 22, cz0, cz1, DEEP)
shell(cx0, cx1, 23, 23, cz0, cz1, WHT)
shell(cx0, cx1, 24, 26, cz0, cz1, M+'light_blue_stained_glass')
for x in (cx0, cx1):
    for z in (cz0, cz1): box(x, x, 23, 26, z, z, IRON)
box(cx0-1, cx1+1, 27, 27, cz0-1, cz1+1, DEEP)
for p in ((96, 80), (102, 80), (96, 86), (102, 86)): put(p[0], 27, p[1], LAMP)
for x in range(cx0+1, cx1):                                      # consoles look over the field
    put(x, 23, cz0+1, stairs('polished_blackstone', 'south', 'top') if x % 3 else M+'lectern[facing=south,has_book=false,powered=false]')
for x in (95, 99, 103): put(x, 23, cz0+3, stairs('dark_oak', 'south'))
put(101, 28, 85, RED); put(97, 28, 85, RED); put(101, 28, 81, RED); put(97, 28, 81, RED)
# ladder up the shaft, through every floor
for y in range(1, 23): put(99, y, sz1-1, ladder('north'))
# doorways: ground floor base + shaft
for z, f in ((tz0, 'south'), (sz0, 'south')):
    for hh, y in (('lower', 1), ('upper', 2)): put(99, y, z, door(f, hh, mat='spruce'))
put(99, 3, tz0, BRICK)
put(98, 1, 85, None)
for x, z in ((95, 79), (103, 79), (95, 87), (103, 87)): put(x, 5, z, lantern(True))
for y in (5, 10, 15, 20): put(98, y, 83, lantern(True))
box(95, 95, 1, 1, 81, 85, M+'bookshelf');
for z in (81, 83, 85): put(103, 1, z, M+'cartography_table')

# ================= HELIPADS (sized for a 45 x 29 CH-47) =================
def helipad(x0, z0, x1, z1):
    box(x0, x1, 0, 0, z0, z1, RWY)
    for x in range(x0, x1+1):
        for z in range(z0, z1+1):
            if x in (x0, x1) or z in (z0, z1): put(x, 0, z, YEL if (x+z) % 6 else FROG_P)
    cx, cz = (x0+x1)//2, (z0+z1)//2
    for x in range(cx-10, cx+11):
        for z in range(cz-10, cz+11):
            r = ((x-cx)**2+(z-cz)**2)**.5
            if 9 <= r < 10.4: put(x, 0, z, WHT)
    box(cx-4, cx-3, 0, 0, cz-5, cz+5, WHT); box(cx+3, cx+4, 0, 0, cz-5, cz+5, WHT); box(cx-2, cx+2, 0, 0, cz, cz+1, WHT)
helipad(114, 52, 164, 82)

# ================= FUEL DEPOT =================
fx0, fx1, fz0, fz1 = 142, 166, 87, 105
box(fx0, fx1, 0, 0, fz0, fz1, APRON)
shell(fx0, fx1, 1, 1, fz0, fz1, DEEP)
for z in (95, 96, 97): put(fx0, 1, z, None); put(fx0, 0, z, YEL)
def tank(cx, cz, h):
    for x in range(cx-3, cx+4):
        for z in range(cz-3, cz+4):
            r = ((x-cx)**2+(z-cz)**2)**.5
            if r < 3.6:
                for y in range(1, h+1):
                    if r >= 2.5 or y in (1, h): put(x, y, z, RED if y == h-1 and r >= 2.5 else WHT)
    put(cx, h+1, cz, slab('smooth_stone'))
    for y in range(1, h+1): put(cx-4, y, cz, ladder('west'))
for cx, cz in ((150, 91), (160, 91), (150, 101), (160, 101)): tank(cx, cz, 7)
box(151, 159, 1, 1, 96, 96, M+'polished_andesite')
for x in (152, 155, 158): put(x, 2, 96, M+'red_wool')

# ================= BARRACKS / OPS =================
def block(x0, x1, z0, z1, doorx, beds):
    box(x0, x1, 0, 0, z0, z1, M+'spruce_planks')
    shell(x0, x1, 1, 4, z0, z1, OLV)
    shell(x0, x1, 1, 1, z0, z1, CYT)
    for x in range(x0+2, x1-1):
        if (x-x0) % 5 in (2, 3) and abs(x-doorx) > 1:
            for y in (2, 3): put(x, y, z0, GLASS); put(x, y, z1, GLASS)
    zm = (z0+z1)//2
    for z in range(z0-1, z1+2):                                  # pitched roof
        d = min(z-(z0-1), (z1+1)-z); y = 4+d//2
        for x in range(x0-1, x1+2): put(x, y+1 if d >= 0 else y, z, GRN)
        if z0 <= z <= z1:
            for yy in range(5, y+1):
                for x in (x0, x1): put(x, yy, z, OLV)
    for hh, y in (('lower', 1), ('upper', 2)): put(doorx, y, z0, door('south', hh, mat='spruce'))
    put(doorx, 3, z0, OLV)
    for x in range(x0+4, x1-2, 6): put(x, 1, zm, M+'crafting_table') if not beds else None
    top = lambda z: 4+min(z-(z0-1), (z1+1)-z)//2+1
    for x in range(x0+5, x1-2, 7): put(x, top(zm)-1, zm, lantern(True))
    if beds:
        for x in range(x0+2, x1-1, 3):
            put(x, 1, z1-1, M+'green_bed[facing=south,occupied=false,part=head]'); put(x, 1, z1-2, M+'green_bed[facing=south,occupied=false,part=foot]')
            put(x+1, 1, z1-1, M+'barrel[facing=up,open=false]')
            if abs(x-doorx) > 1:
                put(x, 1, z0+1, M+'green_bed[facing=north,occupied=false,part=head]'); put(x, 1, z0+2, M+'green_bed[facing=north,occupied=false,part=foot]')
    else:
        for x in range(x0+2, x1-1, 4): put(x, 1, z1-1, M+'chest[facing=north,type=single,waterlogged=false]')

box(112, 140, 0, 0, 84, 86, APRON)
block(112, 138, 87, 95, 125, True)
box(112, 138, 0, 0, 97, 98, APRON)
block(112, 138, 99, 107, 125, True)
box(91, 109, 0, 0, 90, 93, APRON)
block(92, 108, 94, 103, 100, False)

# ================= ROADS, GARAGE, MOTOR POOL, BUNKERS, GATE =================
box(3, 172, 0, 0, 125, 129, RWY)
for x in range(5, 172, 6): box(x, x+2, 0, 0, 127, 127, YEL)
for x0 in (10, 52): put(x0+18, 0, 124, APRON)
box(110, 111, 0, 0, 84, 124, APRON); box(139, 141, 0, 0, 83, 124, APRON)
box(112, 138, 0, 0, 110, 124, TAXI)                              # parking, 13-long trucks fit
for x in (112, 121, 130, 138): box(x, x, 0, 0, 110, 122, WHT)
# garage: two 8-wide bays opening onto the road (humvee is 7 wide, 6 tall)
box(91, 109, 0, 0, 106, 124, APRON)
shell(91, 109, 1, 8, 106, 121, OLV); shell(91, 109, 1, 1, 106, 121, CYT)
box(90, 110, 9, 9, 105, 122, DEEP); shell(91, 109, 10, 10, 106, 121, slab('polished_deepslate'))
box(100, 100, 1, 8, 107, 121, OLV)
for b0 in (92, 101):
    box(b0, b0+7, 1, 7, 121, 121, None)
    for x in range(b0, b0+8): put(x, 0, 121, YEL if x % 2 else BLK); put(x, 8, 121, IRON)
    for z in (111, 117): put(b0+3, 8, z, lantern(True))
    for k, t in enumerate(('barrel[facing=south,open=false]', 'crafting_table', 'smithing_table', 'barrel[facing=south,open=false]')): put(b0+2+k, 1, 107, M+t)
# earth-covered ammo bunkers
for bx in (143, 156):
    for k in range(6): box(bx-1+k, bx+11-k, 1+k, 1+k, 108+k, 121, GRASS)
    box(bx+2, bx+8, 1, 3, 111, 121, BRICK); box(bx+3, bx+7, 4, 4, 113, 121, BRICK); box(bx+3, bx+7, 1, 3, 112, 120, None); box(bx+3, bx+7, 0, 0, 112, 120, BRICK)
    for k in range(6): box(bx-1+k, bx+11-k, 1+k, 1+k, 121, 121, DEEP)
    for hh, y in (('lower', 1), ('upper', 2)): put(bx+5, y, 121, door('north', hh))
    put(bx+6, 2, 122, button('south')); put(bx+6, 2, 120, button('north'))
    put(bx+5, 3, 116, lantern(True)); box(bx+4, bx+6, 0, 0, 122, 124, APRON)
    for z in range(112, 119, 2):
        put(bx+3, 1, z, M+'barrel[facing=east,open=false]'); put(bx+7, 1, z, M+'barrel[facing=west,open=false]')
gx0, gx1 = 98, 108                                               # main gate, 11 wide
box(gx0, gx1, 0, 0, 130, BD-1, RWY)

# ================= FENCE + TOWERS + FLOODLIGHTS =================
def bars(**k):
    d = dict(east='false', north='false', south='false', waterlogged='false', west='false'); d.update(k)
    return M+'iron_bars['+','.join(f'{a}={d[a]}' for a in sorted(d))+']'
def fence_run(axis, fixed, a0, a1, skip=()):
    for a in range(a0, a1+1):
        if any(s <= a <= e for s, e in skip): continue
        x, z = (a, fixed) if axis == 'x' else (fixed, a)
        post = (a-a0) % 8 == 0 or a == a1
        put(x, 0, z, BRICK); put(x, 1, z, BRICK)
        for y in (2, 3, 4): put(x, y, z, DEEP if post else bars(east='true', west='true') if axis == 'x' else bars(north='true', south='true'))
        if post: put(x, 5, z, slab('polished_deepslate'))
fence_run('x', BD-3, 1, BW-2, skip=((gx0, gx1),))
fence_run('z', 1, 53, BD-3); fence_run('z', BW-2, 53, BD-3)
OX = OZ = 0
fence_run('x', 1, 1, W-2)                                         # north side
fence_run('x', 79, 1, BX+1); fence_run('x', 79, BX+BW-2, W-2)     # south of the taxiway, either side of the base
for fx in (1, W-2): fence_run('z', fx, 1, 79, skip=((4, 56),))    # runway ends stay open
OX, OZ = BX, BZ

def guard(x0, z0):
    x1, z1 = x0+4, z0+4
    box(x0, x1, 0, 0, z0, z1, BRICK)
    for x in (x0, x1):
        for z in (z0, z1): box(x, x, 1, 12, z, z, M+'spruce_log[axis=y]')
    box(x0, x1, 7, 7, z0, z1, M+'spruce_planks')
    shell(x0, x1, 8, 8, z0, z1, M+'dark_oak_planks')
    for x in (x0, x1):
        for z in (z0, z1): box(x, x, 8, 11, z, z, M+'spruce_log[axis=y]')
    for x in range(x0-1, x1+2):
        for z in range(z0-1, z1+2): put(x, 12, z, M+'dark_oak_planks' if x0 <= x <= x1 and z0 <= z <= z1 else slab('dark_oak', 'top'))
    put(x0+2, 11, z0+2, lantern(True))
    # ladder on a backing column inside the legs
    box(x0+2, x0+2, 1, 6, z0+3, z0+3, M+'spruce_planks')
    for y in range(1, 8): put(x0+2, y, z0+2, ladder('north'))
    put(x0+2, 7, z0+3, M+'spruce_planks')
guard(3, 52); guard(168, 52); guard(3, 118); guard(168, 118)
# gate booth and raised barrier arms
box(110, 114, 0, 0, 130, 134, BRICK); shell(110, 114, 1, 3, 130, 134, DEEP)
for k in (111, 112, 113):
    for y in (2, 3): put(k, y, 130, GLASS)
for z in (131, 132, 133): put(110, 2, z, GLASS); put(110, 3, z, GLASS)
box(109, 115, 4, 4, 129, 135, OLV); put(112, 3, 132, lantern(True))
for hh, y in (('lower', 1), ('upper', 2)): put(114, y, 132, door('west', hh, mat='spruce'))
for x in (gx0-1, gx1+1):
    put(x, 0, 133, BRICK); put(x, 1, 133, DEEP)
    for y in range(2, 9): put(x, y, 133, RED if y % 2 else WHT)

def flood(x, z, dx=0, dz=0):
    put(x, 0, z, BRICK); put(x, 1, z, DEEP)
    for y in range(2, 11): put(x, y, z, M+'polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]')
    put(x, 11, z, DEEP)
    for k in (-1, 0, 1): put(x+(k if dz else 0)+dx, 11, z+(k if dx else 0)+dz, LAMP)
    if dz: put(x-1, 11, z, DEEP); put(x+1, 11, z, DEEP)
    else: put(x, 11, z-1, DEEP); put(x, 11, z+1, DEEP)
for x in (50, 90): flood(x, 77, dz=-1)
flood(110, 77, dz=-1)
for x in (49, 89): flood(x, 124-1, dz=1)
flood(142, 107, dx=-1)

# radar dish on the tower roof
box(99, 99, 28, 29, 83, 83, IRON)
for k in range(-4, 5):
    for y in range(30, 33):
        if abs(k) == 4 and y != 31: continue
        put(99+k, y, 83+(-1 if abs(k) >= 3 else 0), RED if y == 31 and k % 2 == 0 else WHT)
put(103, 28, 87, IRON); put(103, 29, 87, M+'lightning_rod[facing=up,powered=false,waterlogged=false]')

OX = OZ = 0
def parse(b):
    if '[' not in b: return b, {}
    n, p = b[:-1].split('['); return n, dict(i.split('=') for i in p.split(','))

def save(path):
    pal, idx, blocks = [], {}, []
    for (x, y, z), b in sorted(B.items(), key=lambda t: (t[0][1], t[0][2], t[0][0])):
        if b not in idx:
            n, p = parse(b); idx[b] = len(pal)
            e = {'Name': String(n)}
            if p: e['Properties'] = Compound({k: String(v) for k, v in p.items()})
            pal.append(Compound(e))
        blocks.append(Compound({'pos': List[Int]([Int(x), Int(y), Int(z)]), 'state': Int(idx[b])}))
    root = Compound({'size': List[Int]([Int(W), Int(H), Int(D)]), 'entities': List[Compound]([]),
                     'blocks': List[Compound](blocks), 'palette': List[Compound](pal), 'DataVersion': Int(3955)})
    nbtlib.File(root, gzipped=True).save(path)

if __name__ == '__main__':
    from paths import HOME
    save(HOME+'/military_airbase.nbt')
    c = collections.Counter(parse(b)[0] for b in B.values())
    print(len(B), 'blocks', len(c), 'types'); print(c.most_common(50))
