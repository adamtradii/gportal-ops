"""routes.png for the owner: the yard road on a top-down map (north up) with a small side view. Pillow only, read-only.
Run after yard_road.py:  python3 yard_picture.py
"""
import json, math, pickle, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = '/tmp/claude-0/s/964308353904/scratchpad/'
R = S + 'road/'
sys.path.insert(0, R)
import yard_road as Y

XA, XB, ZA, ZB = -1206, -1117, 4824, 4878          # map window
SC = 12                                            # pixels per block
ML, MT = 60, 104                                   # map offset on the canvas
MW, MH = (XB - XA + 1) * SC, (ZB - ZA + 1) * SC


def font(sz, bold=False):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''),
              '/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf' % ('Bold' if bold else 'Regular')):
        try: return ImageFont.truetype(p, sz)
        except Exception: pass
    return ImageFont.load_default()


F10, F11, F12, F13, FB12, FB13, FB22 = font(10), font(11), font(12), font(13), font(12, True), font(13, True), font(22, True)
w = Y.World(); sch = Y.Schem()
routes = json.load(open(R + 'routes.json'))['options']['yard']
cells = {}; lamp = {}
for x, z, y, b, k in routes['cells']:
    if k == 'lamp': lamp[(x, z)] = max(lamp.get((x, z), 0), y)
    else: cells[(x, z)] = (y, b, k)
P, rad, deg = Y.control_points(); t, cx, cz, L = Y.centre_line(P)

# ------------------------------------------------------------------ colours
C_ROAD_HI, C_ROAD_RAMP, C_ROAD_LO = (74, 74, 84), (112, 112, 128), (52, 52, 60)
C_KERB, C_KERB_SLAB, C_LINE = (198, 198, 198), (170, 170, 170), (240, 196, 40)
C_PAD, C_SHAFT, C_HUMVEE, C_TANK, C_MACH = (66, 72, 82), (96, 102, 112), (206, 186, 132), (176, 122, 78), (128, 96, 66)
C_MOUTH, C_ENT, C_LAMP, C_STRIP = (249, 153, 10), (200, 0, 150), (255, 236, 90), (20, 90, 200)
SCH_COL = {'gray_concrete': (58, 61, 66), 'yellow_concrete': (236, 178, 24), 'grass_block': (128, 172, 98), 'stone_bricks': (120, 120, 120),
           'smooth_stone': (162, 162, 162), 'black_concrete': (16, 18, 22), 'light_gray_concrete': (128, 128, 118), 'white_concrete': (210, 214, 215),
           'polished_deepslate': (72, 72, 74), 'green_terracotta': (78, 86, 44), 'cyan_terracotta': (88, 92, 92), 'iron_bars': (104, 104, 104),
           'polished_andesite': (134, 136, 135), 'red_concrete': (146, 36, 36), 'gray_stained_glass': (84, 84, 88), 'polished_deepslate_slab': (72, 72, 74)}


def ground_colour(x, z):
    """top-down colour of today's world (the copy) for one column"""
    ty, st = w.top(x, z); n = st.split('[')[0]
    if n == 'create:industrial_iron_block': return C_PAD
    if n.startswith('tfmg:heavy_casing') or 'gearbox' in n: return C_SHAFT
    if -1184 <= x <= -1173 and 4852 <= z <= 4858 and ty >= 69: return C_HUMVEE
    if 'tank' in n: return C_TANK
    if n in ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:stone') or n.endswith('_ore') or n in ('minecraft:andesite', 'minecraft:granite', 'minecraft:diorite', 'minecraft:gravel'):
        # tree canopy over the ground?
        for yy in range(ty + 1, min(ty + 14, w.Y1)):
            q = w.nm(x, yy, z)
            if q.endswith('leaves') or q.endswith('_log'): return (62, 118, 62)
        f = min(max((ty - 62) / 14.0, 0), 1)
        base = np.array([122, 160, 98]) * (1 - f) + np.array([206, 214, 160]) * f
        if n == 'minecraft:stone' or n.endswith('_ore'): base = base * .55 + np.array([138, 138, 138]) * .45
        return tuple(int(v) for v in base)
    return C_MACH


def sch_colour(x, z):
    for yy in range(69 + sch.A.shape[0] - 1, 68, -1):
        s_ = sch.st(x, yy, z)
        if s_: return SCH_COL.get(s_.split('[')[0].split(':')[1], (140, 140, 140))
    return None


# ------------------------------------------------------------------ map
arr = np.zeros((ZB - ZA + 1, XB - XA + 1, 3), np.uint8); hgt = np.zeros((ZB - ZA + 1, XB - XA + 1))
for z in range(ZA, ZB + 1):
    for x in range(XA, XB + 1):
        c = sch_colour(x, z) if x >= Y.GATE_X else None
        arr[z - ZA, x - XA] = c or ground_colour(x, z); hgt[z - ZA, x - XA] = 69 if c else w.top(x, z)[0]
gz, gx = np.gradient(hgt); sh = np.clip(1 + (-gx * .6 - gz * .6) * .10, .72, 1.22)[..., None]
natural = np.array([[not (x >= Y.GATE_X) and tuple(arr[z - ZA, x - XA]) not in (C_PAD, C_SHAFT, C_HUMVEE, C_TANK, C_MACH) for x in range(XA, XB + 1)] for z in range(ZA, ZB + 1)])
arr = np.where(natural[..., None], np.clip(arr * sh, 0, 255), arr).astype(np.uint8)
# the cleared slab west of the airbase: a touch paler so it reads as "ground the datapack reshapes"
for z in range(ZA, ZB + 1):
    for x in range(max(XA, Y.BOX_X), Y.GATE_X):
        arr[z - ZA, x - XA] = (arr[z - ZA, x - XA] * .86 + np.array([255, 255, 255]) * .14).astype(np.uint8)
im = Image.fromarray(arr).resize((MW, MH), Image.NEAREST)
W_, H_ = ML + MW + 300, MT + MH + 520
cv = Image.new('RGB', (W_, H_), (255, 255, 255)); cv.paste(im, (ML, MT)); d = ImageDraw.Draw(cv)
px = lambda x: ML + (x - XA) * SC                  # left edge of block column x
pz = lambda z: MT + (z - ZA) * SC                  # top edge of block row z


def cell_rect(x, z, col, inset=0):
    d.rectangle([px(x) + inset, pz(z) + inset, px(x) + SC - 1 - inset, pz(z) + SC - 1 - inset], fill=col)


for (x, z), (y, b, k) in cells.items():
    n = b.split('[')[0]; slab = '_slab' in n
    if k == 'shoulder': col = C_KERB_SLAB if slab else C_KERB
    elif n.endswith('yellow_concrete'): col = C_LINE
    elif slab: col = C_ROAD_RAMP
    else: col = C_ROAD_HI if y == 69 else C_ROAD_LO
    cell_rect(x, z, col)
    if slab and k != 'shoulder':                   # hatch the ramp
        d.line([px(x), pz(z) + SC - 1, px(x) + SC - 1, pz(z)], fill=(150, 150, 168))
# thin outline round the whole road
for (x, z) in cells:
    for a, b_, seg in ((1, 0, [px(x) + SC - 1, pz(z), px(x) + SC - 1, pz(z) + SC - 1]), (-1, 0, [px(x), pz(z), px(x), pz(z) + SC - 1]),
                       (0, 1, [px(x), pz(z) + SC - 1, px(x) + SC - 1, pz(z) + SC - 1]), (0, -1, [px(x), pz(z), px(x) + SC - 1, pz(z)])):
        if (x + a, z + b_) not in cells and not (x + a < Y.X_LAST or x + a > Y.X_FIRST): d.line(seg, fill=(30, 30, 30))
# tunnel mouth, borer heads, yard strip, lamps
d.rectangle([px(XA), pz(4850), px(-1197) + SC - 1, pz(4869) + SC - 1], fill=C_MOUTH)
d.line([px(-1197) + SC - 1, pz(4850), px(-1197) + SC - 1, pz(4870) - 1], fill=(120, 60, 0), width=3)
ex = ML + (-1159.2 - XA) * SC
d.line([ex, MT + (4845.5 - ZA) * SC, ex, MT + (4867.7 - ZA) * SC], fill=C_ENT, width=4)
x0, x1 = px(Y.STRIP[0]), px(Y.STRIP[1]) + SC - 1; z0, z1 = pz(4850), pz(4860) + SC - 1
for a in range(z0, z1, 8): d.line([x0, a, x0, min(a + 4, z1)], fill=C_STRIP, width=2); d.line([x1, a, x1, min(a + 4, z1)], fill=C_STRIP, width=2)
for a in range(x0, x1, 8): d.line([a, z0, min(a + 4, x1), z0], fill=C_STRIP, width=2); d.line([a, z1, min(a + 4, x1), z1], fill=C_STRIP, width=2)
for (x, z) in lamp:
    c0 = (px(x) + SC // 2, pz(z) + SC // 2)
    d.ellipse([c0[0] - 9, c0[1] - 9, c0[0] + 9, c0[1] + 9], outline=(255, 236, 90), width=2)
    d.ellipse([c0[0] - 5, c0[1] - 5, c0[0] + 5, c0[1] + 5], fill=C_LAMP, outline=(60, 50, 0))
# gate marker (green triangle pointing at the gate from inside the base)
gxp, gzp = px(-1131), pz(4843) + SC // 2
d.polygon([(gxp + 4, gzp), (gxp + 20, gzp - 9), (gxp + 20, gzp + 9)], fill=(20, 150, 30), outline=(0, 60, 0))
d.rectangle([ML - 1, MT - 1, ML + MW, MT + MH], outline=(0, 0, 0))
# ticks
for x in range(-1200, XB + 1, 10):
    d.line([px(x), MT - 5, px(x), MT], fill=(0, 0, 0)); d.text((px(x), MT - 7), 'x %d' % x, fill=(0, 0, 0), font=F11, anchor='mb')
for z in range(4830, ZB + 1, 10):
    d.line([ML - 5, pz(z), ML, pz(z)], fill=(0, 0, 0)); d.text((ML - 7, pz(z)), 'z %d' % z, fill=(0, 0, 0), font=F11, anchor='rm')


def label(box_xy, text, target=None, fnt=F12, col=(0, 0, 0), bold_first=False, anchor='lt'):
    """white box with text at box_xy (canvas pixels), thin leader to target (canvas pixels)"""
    lines = text.split('\n'); ws = [d.textlength(q, font=(FB12 if bold_first and i == 0 else fnt)) for i, q in enumerate(lines)]
    lh = fnt.size + 3; bw, bh = int(max(ws)) + 10, lh * len(lines) + 7
    bx, by = box_xy
    if anchor == 'rt': bx -= bw
    if target:
        cxb = min(max(target[0], bx), bx + bw); cyb = min(max(target[1], by), by + bh)
        d.line([cxb, cyb, target[0], target[1]], fill=(0, 0, 0), width=1)
        d.ellipse([target[0] - 2, target[1] - 2, target[0] + 2, target[1] + 2], fill=(0, 0, 0))
    d.rectangle([bx, by, bx + bw, by + bh], fill=(252, 252, 248), outline=(40, 40, 40))
    for i, q in enumerate(lines): d.text((bx + 5, by + 4 + i * lh), q, fill=col, font=(FB12 if bold_first and i == 0 else fnt))
    return bx, by, bw, bh


mid = lambda x, z: (px(x) + SC // 2, pz(z) + SC // 2)
Lr = routes['length']
label((px(-1162), pz(4825)), 'NEW ROAD, about %.0f blocks long\n11 wide with its kerbs, the same as the gate.\nDark = driving surface, pale = kerbs,\nyellow = centre marks.' % Lr, mid(-1141, 4841), bold_first=True)
label((px(-1130) - 30, pz(4825)), 'Airbase rear gate\n(green arrow)', (px(-1131) + 12, pz(4843) + 2), col=(0, 100, 20))
label((px(-1151), pz(4864)), 'RAMP (hatched): half-height slabs.\nThe road drops one block here,\nin two steps of half a block.', mid(-1149, 4852), bold_first=True)
label((px(-1146), pz(4856) + 6), 'Lamp post (4 in all)', mid(-1137, 4849))
label((px(-1205), pz(4873)), 'YOUR IRON PAD: nothing on it changes.\nThe road ends level with its east edge,\nin line with the bay where the Humvee stands.', mid(-1171, 4861), bold_first=True)
label((px(-1192), pz(4838)), 'Humvee', mid(-1179, 4853), col=(150, 0, 0))
label((px(-1205), pz(4826)), 'TUNNEL MOUTH (orange):\nthe way in to your tunnels,\nlevel with the pad', (px(-1198), pz(4853)), bold_first=True)
label((px(-1185), pz(4831)), 'These 6 blocks of your yard\nget paved (blue dashes)', mid(-1166, 4851), col=(10, 60, 160))
label((px(-1163), pz(4872)), 'Loose borer heads hang across the road line\n(pink). You are removing them.', (ex, MT + (4865 - ZA) * SC), col=(150, 0, 110))
label((px(-1190), pz(4866)) , 'Pumpjack, tanks, engines', None, fnt=F11)
label((px(-1162), pz(4833)), 'Cleared area: this ground is reshaped\nround the road by the terrain work', None, fnt=F11, col=(70, 70, 70))
label((px(-1129) - 4, pz(4869)), 'AIRBASE\n(fence, ring road)', None, fnt=F11, col=(40, 40, 40))
# north arrow + scale
nx, ny = ML + MW - 24, MT + 34
d.rectangle([nx - 14, ny - 28, nx + 14, ny + 24], fill=(252, 252, 248), outline=(40, 40, 40))
d.polygon([(nx, ny - 22), (nx - 8, ny + 4), (nx, ny - 2), (nx + 8, ny + 4)], fill=(0, 0, 0)); d.text((nx, ny + 6), 'N', fill=(0, 0, 0), font=FB13, anchor='mt')
sx0, sy0 = ML + MW - 150, MT + MH - 20
d.rectangle([sx0 - 8, sy0 - 20, sx0 + 10 * SC + 8, sy0 + 11], fill=(252, 252, 248), outline=(40, 40, 40))
d.rectangle([sx0, sy0, sx0 + 10 * SC, sy0 + 5], fill=(0, 0, 0)); d.text((sx0 + 5 * SC, sy0 - 3), '10 blocks', fill=(0, 0, 0), font=F11, anchor='mb')

# ------------------------------------------------------------------ title
d.text((ML - 40, 14), 'Road from the airbase gate to your yard', fill=(0, 0, 0), font=FB22)
d.text((ML - 40, 46), 'A short road (%.0f blocks) from the rear gate to the east edge of your iron pad. It goes down one block in all, never more than half a block at once.' % Lr, fill=(0, 0, 0), font=F13)
d.text((ML - 40, 66), 'North is up. Your pad and every machine stay exactly as they are. World copy fetched 2026-12-23 23:52 Pacific.', fill=(90, 90, 90), font=F12)

# ------------------------------------------------------------------ legend (right of the map)
lx, ly = ML + MW + 22, MT + 2
d.text((lx, ly), 'What the colours mean', fill=(0, 0, 0), font=FB13); ly += 24
for col, txt in ((C_ROAD_HI, 'Road, level with the gate'), (C_ROAD_RAMP, 'Ramp: half-height slabs'), (C_ROAD_LO, 'Road, level with your pad'),
                 (C_KERB, 'Kerb (smooth stone)'), (C_LINE, 'Centre marks (yellow)'), (C_LAMP, 'Lamp post'), (C_PAD, 'Your iron pad'),
                 (C_HUMVEE, 'Humvee (parked)'), (C_TANK, 'Tanks'), (C_MOUTH, 'Tunnel mouth'), (C_ENT, 'Loose borer heads'),
                 (SCH_COL['gray_concrete'], 'Airbase roads (concrete)'), (SCH_COL['stone_bricks'], 'Airbase fence')):
    d.rectangle([lx, ly, lx + 22, ly + 14], fill=col, outline=(40, 40, 40)); d.text((lx + 30, ly + 7), txt, fill=(0, 0, 0), font=F12, anchor='lm'); ly += 21
d.rectangle([lx, ly, lx + 22, ly + 14], outline=C_STRIP, width=2); d.text((lx + 30, ly + 7), 'Your yard that gets paved', fill=(0, 0, 0), font=F12, anchor='lm'); ly += 30
d.text((lx, ly), 'The numbers', fill=(0, 0, 0), font=FB13); ly += 22
for q in ('Length: %.0f blocks' % Lr, 'Width: 9 to drive on + 2 kerbs', 'Drop: 1 block (2 half steps)', 'Bend: wide, radius %.0f blocks' % rad, '(the Humvee can turn in 12)',
          'Lamp posts: 4', 'Blocks: the same kinds as', 'on the airbase itself'):
    d.text((lx, ly), q, fill=(0, 0, 0), font=F12); ly += 18

# ------------------------------------------------------------------ side view along the road, same left-right scale as the map
VY0, VY1, VS = 64.0, 77.0, 26                      # y range and pixels per block of height
ST = MT + MH + 62; SH = int((VY1 - VY0) * VS)
d.text((ML - 40, ST - 44), 'Side view along the road, looking north. Left = your pad, right = the gate.', fill=(0, 0, 0), font=FB13)
d.text((ML - 40, ST - 24), 'Heights are stretched about 2 times so the half steps show. Pale band = ground that is dug away (1 to 2 blocks); dashes = the ground today.', fill=(60, 60, 60), font=F12)
d.rectangle([ML, ST, ML + MW, ST + SH], fill=(214, 230, 247))
py = lambda yv: ST + SH - (yv - VY0) * VS
zc = {}                                            # the centre-line row for every column
for x in range(XA, XB + 1):
    if x < Y.X_LAST: zc[x] = Y.END[1]
    elif x > Y.X_FIRST: zc[x] = Y.START[1]
    else:
        i = int(np.argmin(np.abs(cx - x) + (t < 0) * 99 + (t > L) * 99)); zc[x] = int(round(cz[i]))
BROWN, BROWN2 = (140, 116, 98), (104, 86, 72)
for x in range(XA, XB + 1):
    z = zc[x]; ty, st = w.top(x, z); n = st.split('[')[0]; xa, xb = px(x), px(x) + SC - 1
    if x >= Y.GATE_X:                                # the airbase: its floor layer at y 69 (schematic)
        d.rectangle([xa, py(69), xb, ST + SH], fill=BROWN); s_ = sch.st(x, 69, z)
        d.rectangle([xa, py(70), xb, py(69)], fill=SCH_COL.get(s_.split('[')[0].split(':')[1], (140, 140, 140)) if s_ else BROWN)
        for yy in range(70, 76):
            s2 = sch.st(x, yy, z) or (sch.st(x, yy, 4837) if x == -1130 else None)      # show the fence post beside the gate
            if s2: d.rectangle([xa + 3, py(yy + 1), xb - 3, py(yy)], fill=(120, 120, 120))
        continue
    gy = ty
    if n == 'create:industrial_iron_block' or n.startswith('tfmg:heavy_casing') or 'gearbox' in n: gy = 67
    if -1184 <= x <= -1173: gy = 67
    d.rectangle([xa, py(min(gy, 76) + 1), xb, ST + SH], fill=BROWN)
    if gy == 67 and x <= Y.PAD_X: d.rectangle([xa, py(69), xb, py(68)], fill=C_PAD)
    if (x, z) in cells:
        y, b, k = cells[(x, z)]; slab = '_slab' in b
        if ty >= y: d.rectangle([xa, py(y), xb, ST + SH], fill=BROWN)                  # ground left under the road
        if ty > y or (ty == y and not slab):
            pass
        top_ = Y.surface_of(y, b)
        if ty + 1 > top_:                            # ground that is dug away: pale, with today's surface as a dashed line
            d.rectangle([xa, py(ty + 1), xb, py(top_)], fill=(226, 220, 206))
            d.line([xa, py(ty + 1), xa + 6, py(ty + 1)], fill=BROWN2, width=2)
        if slab: d.rectangle([xa, py(y), xb, py(y - 1)], fill=BROWN2)                   # the solid block under the slab
        d.rectangle([xa, py(top_), xb, py(y)], fill=C_ROAD_RAMP if slab else (C_ROAD_HI if y == 69 else C_ROAD_LO))
        if not slab and ty < y - 1: d.rectangle([xa, py(y), xb, py(ty + 1)], fill=BROWN2)  # fill under the road
# Humvee, tunnel, borer heads
d.rectangle([px(-1184), py(74), px(-1173) + SC - 1, py(69.6)], fill=C_HUMVEE, outline=(90, 70, 30))
for wx in (-1182, -1175): d.ellipse([px(wx) - 8, py(71.4), px(wx) + SC + 8, py(69)], fill=(40, 40, 40))
d.text((px(-1178.5), py(72.2)), 'Humvee', fill=(60, 40, 0), font=F12, anchor='mm')
d.rectangle([px(XA), py(VY1), px(-1197) + SC - 1, py(69)], fill=C_MOUTH); d.text((px(-1202) + 6, py(73)), 'tunnel', fill=(80, 40, 0), font=F12, anchor='mm')
d.line([ex, py(72.9), ex, py(VY1)], fill=C_ENT, width=4)
d.rectangle([ML - 1, ST - 1, ML + MW, ST + SH], outline=(0, 0, 0))
for yv in (66, 68, 70, 72, 74, 76):
    d.line([ML - 5, py(yv), ML, py(yv)], fill=(0, 0, 0)); d.text((ML - 7, py(yv)), 'y %d' % yv, fill=(0, 0, 0), font=F11, anchor='rm')
for x in range(-1200, XB + 1, 10):
    d.line([px(x), ST + SH, px(x), ST + SH + 5], fill=(0, 0, 0)); d.text((px(x), ST + SH + 7), 'x %d' % x, fill=(0, 0, 0), font=F11, anchor='mt')
hi_x = [x for x in range(Y.X_LAST, Y.X_FIRST + 1) if cells[(x, zc[x])][0] == 69 and '_slab' not in cells[(x, zc[x])][1]]
rp_x = [x for x in range(Y.X_LAST, Y.X_FIRST + 1) if '_slab' in cells[(x, zc[x])][1]]
lo_x = [x for x in range(Y.X_LAST, Y.X_FIRST + 1) if cells[(x, zc[x])][0] == 68]
label((px(-1173), py(76.2)), 'Level with your pad (69)', (px(-1164), py(69.0)))
label((px(-1157.5), py(75.4)), 'Ramp: half a block lower (69.5)', (px((min(rp_x) + max(rp_x)) / 2 + .5), py(69.5)))
label((px(-1140), py(76.7)), 'Level with the gate\n(you drive at height 70)', (px(-1137.5), py(70.0)))
label((px(-1158.3), py(76.75)), 'borer heads', (ex, py(76.3)), fnt=F11, col=(150, 0, 110))
label((px(-1147), py(66.9)), 'half-block step', (px(max(rp_x) + 1), py(69.75)), fnt=F11)
label((px(-1163), py(66.9)), 'half-block step', (px(max(lo_x) + 1), py(69.25)), fnt=F11)
label((px(-1196), py(66.4)), 'your iron pad', (px(-1186), py(68.5)), fnt=F11)
label((px(-1129), py(66.4)), 'airbase', None, fnt=F11)
label((px(-1127.5), py(74.3)), 'gate (fence post)', (px(-1130) + 6, py(72.5)), fnt=F11)
d.text((ML - 40, ST + SH + 30), 'Every block of the road is one of the kinds the airbase itself is built from (polished deepslate, smooth stone, yellow concrete, sea lantern). '
       , fill=(90, 90, 90), font=F12)
d.text((ML - 40, ST + SH + 48), 'The road and its kerbs are laid on %d of your yard\'s blocks (the 6 columns between the cleared area and the pad); nothing west of that is touched.' % len(routes['yard_strip_cells']), fill=(90, 90, 90), font=F12)
cv = cv.crop((0, 0, W_, min(H_, ST + SH + 76)))
cv.save(R + 'routes.png'); print('routes.png', cv.size)
