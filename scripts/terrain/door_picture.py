"""routes-door.png for the owner: the yard road, the new door road with its apron, the future door and bore ("you dig this"),
the airbase fence and hangars. Top-down, north up, plain words. Pillow only, read-only. Run after door_road.py.
"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

S = '/tmp/claude-0/s/964308353904/scratchpad/'
R = S + 'road/'
sys.path.insert(0, R)
import yard_road as Y

XA, XB, ZA, ZB = -1216, -1086, 4762, 4874
SC = 8
ML, MT = 62, 104
MW, MH = (XB - XA + 1) * SC, (ZB - ZA + 1) * SC
BORE = (-1196, 4778, -1164, 4797)                 # the future bore (owner digs): x0, z0, x1, z1
T2 = (-1216, 4765, -1197, 4849); T3 = (-1302, 4850, -1197, 4869)


def font(sz, bold=False):
    for p in ('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''),
              '/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf' % ('Bold' if bold else 'Regular')):
        try: return ImageFont.truetype(p, sz)
        except Exception: pass
    return ImageFont.load_default()


F11, F12, F13, FB12, FB13, FB22 = font(11), font(12), font(13), font(12, True), font(13, True), font(22, True)
w = Y.World(); sch = Y.Schem()
opt = json.load(open(R + 'routes.json'))['options']; cb, dr, yd = opt['combined'], opt['door'], opt['yard']
cells = {}; lamp = set()
for x, z, y, b, k in cb['cells']:
    if k == 'lamp': lamp.add((x, z))
    else: cells[(x, z)] = (y, b, k)
door_cells = {(c[0], c[1]) for c in dr['cells'] if c[4] != 'lamp'}

C_LO, C_RAMP, C_HI = (52, 52, 60), (112, 112, 128), (78, 78, 90)
C_KERB, C_KERB_SLAB, C_LINE = (198, 198, 198), (172, 172, 172), (240, 196, 40)
C_PAD, C_SHAFT, C_HUMVEE, C_TANK, C_MACH = (66, 72, 82), (96, 102, 112), (206, 186, 132), (176, 122, 78), (128, 96, 66)
C_TUN, C_ENT, C_LAMP, C_DIG, C_ROCK = (249, 153, 10), (200, 0, 150), (255, 236, 90), (214, 60, 20), (120, 96, 78)
SCH_COL = {'gray_concrete': (58, 61, 66), 'yellow_concrete': (236, 178, 24), 'grass_block': (128, 172, 98), 'stone_bricks': (120, 120, 120),
           'smooth_stone': (162, 162, 162), 'black_concrete': (16, 18, 22), 'light_gray_concrete': (128, 128, 118), 'white_concrete': (210, 214, 215),
           'polished_deepslate': (72, 72, 74), 'green_terracotta': (78, 86, 44), 'cyan_terracotta': (88, 92, 92), 'iron_bars': (104, 104, 104),
           'polished_andesite': (134, 136, 135), 'red_concrete': (146, 36, 36), 'gray_stained_glass': (84, 84, 88), 'polished_deepslate_slab': (72, 72, 74),
           'green_concrete': (74, 92, 38), 'spruce_planks': (114, 84, 48), 'dark_oak_planks': (66, 43, 20), 'light_blue_stained_glass': (120, 160, 200),
           'sea_lantern': (200, 220, 215), 'iron_block': (200, 200, 200), 'dark_oak_slab': (66, 43, 20), 'spruce_log': (90, 66, 40)}


def ground_colour(x, z):
    ty, st = w.top(x, z); n = st.split('[')[0]
    if n == 'create:industrial_iron_block': return C_PAD, ty
    if n.startswith('tfmg:heavy_casing') or 'gearbox' in n: return C_SHAFT, ty
    if -1184 <= x <= -1173 and 4852 <= z <= 4858 and ty >= 69: return C_HUMVEE, 69
    if 'tank' in n: return C_TANK, 69
    if n in ('minecraft:grass_block', 'minecraft:dirt', 'minecraft:stone', 'minecraft:andesite', 'minecraft:granite', 'minecraft:diorite', 'minecraft:gravel') or n.endswith('_ore'):
        for yy in range(ty + 1, min(ty + 14, w.Y1)):
            q = w.nm(x, yy, z)
            if q.endswith('leaves') or q.endswith('_log'): return (62, 118, 62), ty
        f = min(max((ty - 62) / 40.0, 0), 1)
        base = np.array([122, 160, 98]) * (1 - f) + np.array([232, 230, 178]) * f
        if n == 'minecraft:stone' or n.endswith('_ore'): base = base * .6 + np.array([138, 138, 138]) * .4
        return tuple(int(v) for v in base), ty
    return C_MACH, min(ty, 75)


def sch_colour(x, z):
    for yy in range(69 + sch.A.shape[0] - 1, 68, -1):
        s_ = sch.st(x, yy, z)
        if s_: return SCH_COL.get(s_.split('[')[0].split(':')[1], (140, 140, 140)), yy
    return None, None


arr = np.zeros((ZB - ZA + 1, XB - XA + 1, 3), np.uint8); hgt = np.zeros((ZB - ZA + 1, XB - XA + 1)); nat = np.zeros((ZB - ZA + 1, XB - XA + 1), bool); roof = {}
for z in range(ZA, ZB + 1):
    for x in range(XA, XB + 1):
        if x >= Y.GATE_X:
            c, yy = sch_colour(x, z); arr[z - ZA, x - XA] = c or (128, 172, 98); hgt[z - ZA, x - XA] = 69; roof[(x, z)] = yy or 69
        else:
            c, ty = ground_colour(x, z); arr[z - ZA, x - XA] = c; hgt[z - ZA, x - XA] = ty; nat[z - ZA, x - XA] = c not in (C_PAD, C_SHAFT, C_HUMVEE, C_TANK, C_MACH)
gz, gx = np.gradient(hgt); sh = np.clip(1 + (-gx * .6 - gz * .6) * .07, .7, 1.25)[..., None]
arr = np.where(nat[..., None], np.clip(arr * sh, 0, 255), arr).astype(np.uint8)
for z in range(ZA, ZB + 1):                         # the cleared slab, a touch paler
    for x in range(max(XA, Y.BOX_X), Y.GATE_X):
        arr[z - ZA, x - XA] = (arr[z - ZA, x - XA] * .86 + np.array([255, 255, 255]) * .14).astype(np.uint8)
im = Image.fromarray(arr).resize((MW, MH), Image.NEAREST)
W_, H_ = ML + MW + 318, MT + MH + 70
cv = Image.new('RGB', (W_, H_), (255, 255, 255)); cv.paste(im, (ML, MT)); d = ImageDraw.Draw(cv, 'RGBA')
px = lambda x: ML + (x - XA) * SC
pz = lambda z: MT + (z - ZA) * SC
box = lambda b: [px(max(b[0], XA)), pz(max(b[1], ZA)), px(min(b[2], XB)) + SC - 1, pz(min(b[3], ZB)) + SC - 1]

# tunnels under the hill, the future bore, the door
d.rectangle(box(T2), fill=C_TUN + (150,), outline=(120, 60, 0)); d.rectangle(box(T3), fill=C_TUN + (150,), outline=(120, 60, 0))
bx = box(BORE)
d.rectangle(bx, fill=(255, 205, 150, 120))
for k in range(bx[0] - (bx[3] - bx[1]), bx[2], 12):   # hatching
    a0 = (max(k, bx[0]), bx[3] - max(bx[0] - k, 0)); a1 = (min(k + (bx[3] - bx[1]), bx[2]), bx[1] + max(k + (bx[3] - bx[1]) - bx[2], 0))
    d.line([a0, a1], fill=C_DIG + (200,), width=1)
for a in range(bx[0], bx[2], 14):
    d.line([a, bx[1], min(a + 8, bx[2]), bx[1]], fill=C_DIG, width=3); d.line([a, bx[3], min(a + 8, bx[2]), bx[3]], fill=C_DIG, width=3)
# room for the new hillside (schematic): beside the road and round the notch
wr = dr['slope_room']['west_of_road']
for b in ([wr[0], wr[1], wr[2], 4812], [wr[0], ZA, wr[2], Y.GATE_X and 4777]):
    r_ = box(b); d.rectangle(r_, fill=C_ROCK + (120,))
    for k in range(r_[1], r_[3], 6): d.line([r_[0], k, r_[2], k], fill=(90, 70, 56, 170), width=1)

for (x, z), (y, b, k) in cells.items():
    n = b.split('[')[0]; slab = '_slab' in n
    if k == 'shoulder': col = C_KERB_SLAB if slab else C_KERB
    elif n.endswith('yellow_concrete'): col = C_LINE
    elif slab: col = C_RAMP
    else: col = C_HI if y == 69 else C_LO
    d.rectangle([px(x), pz(z), px(x) + SC - 1, pz(z) + SC - 1], fill=col)
    if slab and k != 'shoulder': d.line([px(x), pz(z) + SC - 1, px(x) + SC - 1, pz(z)], fill=(150, 150, 168))
for (x, z) in cells:                                 # outline; the new road in a stronger line
    for a, b_, seg in ((1, 0, [px(x) + SC - 1, pz(z), px(x) + SC - 1, pz(z) + SC - 1]), (-1, 0, [px(x), pz(z), px(x), pz(z) + SC - 1]),
                       (0, 1, [px(x), pz(z) + SC - 1, px(x) + SC - 1, pz(z) + SC - 1]), (0, -1, [px(x), pz(z), px(x) + SC - 1, pz(z)])):
        q = (x + a, z + b_)
        if q not in cells and not (q[0] < Y.X_LAST or q[0] > Y.X_FIRST) and not (q[0] < -1162 and (x, z) in door_cells):
            d.line(seg, fill=(20, 20, 20), width=1)
# drive lines
for key, col in (('door_gate', (255, 255, 255)), ('door_yard', (140, 220, 255))):
    pts = [(ML + (x - XA + .5) * SC, MT + (z - ZA + .5) * SC) for x, z in dr['drive_lines'][key] if XA + 22 <= x <= -1128]
    for i in range(0, len(pts) - 3, 6): d.line(pts[i:i + 4], fill=col, width=2)
# the door itself, the borer heads, lamps, gate marker
xd = px(-1162)
d.line([xd, pz(4778), xd, pz(4797) + SC], fill=(170, 20, 20), width=5)
ex = ML + (-1159.2 - XA + .5) * SC
d.line([ex, MT + (4845.5 - ZA + .5) * SC, ex, MT + (4867.7 - ZA + .5) * SC], fill=C_ENT, width=3)
for (x, z) in lamp:
    c0 = (px(x) + SC // 2, pz(z) + SC // 2); d.ellipse([c0[0] - 6, c0[1] - 6, c0[0] + 6, c0[1] + 6], outline=(255, 236, 90), width=2)
    d.ellipse([c0[0] - 3, c0[1] - 3, c0[0] + 3, c0[1] + 3], fill=C_LAMP, outline=(60, 50, 0))
gxp, gzp = px(-1131), pz(4843) + SC // 2
d.polygon([(gxp + 2, gzp), (gxp + 15, gzp - 7), (gxp + 15, gzp + 7)], fill=(20, 150, 30), outline=(0, 60, 0))
d.rectangle([ML - 1, MT - 1, ML + MW, MT + MH], outline=(0, 0, 0))
for x in range(-1210, XB + 1, 10):
    d.line([px(x), MT - 5, px(x), MT], fill=(0, 0, 0))
    if x % 20 == 0: d.text((px(x), MT - 7), 'x %d' % x, fill=(0, 0, 0), font=F11, anchor='mb')
for z in range(4770, ZB + 1, 10):
    d.line([ML - 5, pz(z), ML, pz(z)], fill=(0, 0, 0)); d.text((ML - 7, pz(z)), 'z %d' % z, fill=(0, 0, 0), font=F11, anchor='rm')


def label(box_xy, text, target=None, fnt=F12, col=(0, 0, 0), bold_first=False, fill=(252, 252, 248)):
    lines = text.split('\n'); ws = [d.textlength(q, font=(FB12 if bold_first and i == 0 else fnt)) for i, q in enumerate(lines)]
    lh = fnt.size + 3; bw, bh = int(max(ws)) + 10, lh * len(lines) + 7; bx_, by_ = box_xy
    if target:
        cxb = min(max(target[0], bx_), bx_ + bw); cyb = min(max(target[1], by_), by_ + bh)
        d.line([cxb, cyb, target[0], target[1]], fill=(0, 0, 0), width=1); d.ellipse([target[0] - 2, target[1] - 2, target[0] + 2, target[1] + 2], fill=(0, 0, 0))
    d.rectangle([bx_, by_, bx_ + bw, by_ + bh], fill=fill, outline=(40, 40, 40))
    for i, q in enumerate(lines): d.text((bx_ + 5, by_ + 4 + i * lh), q, fill=col, font=(FB12 if bold_first and i == 0 else fnt))


mid = lambda x, z: (px(x) + SC // 2, pz(z) + SC // 2)
LG = dr['length']
label((px(-1205), pz(4801)), 'YOU DIG THIS (hatched): the new bore from\ntunnel 2 to the door, 20 wide and 10 high,\nfloor at the same height as your tunnels.', mid(-1180, 4795), bold_first=True, col=(150, 30, 0))
label((px(-1213), pz(4764)), 'FUTURE DOOR (red line): the bore comes out\nhere, in a notch of rock, facing the airbase.', (xd, pz(4781)), bold_first=True, col=(150, 20, 20))
label((px(-1160), pz(4764)), 'APRON: level with your tunnel floor,\n22 blocks deep, room to come out and turn.', mid(-1147, 4782), bold_first=True)
label((px(-1139), pz(4806)), 'NEW DOOR ROAD: the same road as the yard road\n(9 to drive on + kerbs), about %.0f blocks from\nthe door to the gate.' % (LG + 2), mid(-1146, 4812), bold_first=True)
label((px(-1139), pz(4826)), 'Half a block up here (hatched = half slabs)', mid(-1147, 4823), fnt=F11)
label((px(-1214), pz(4822)), 'NEW HILLSIDE (brown lines): the terrain work\nlets the hill rise as rock beside the road\nand round the door, 8 blocks wide.', mid(-1158, 4806), bold_first=True, col=(90, 60, 40))
label((px(-1128), pz(4835) - 4), 'Left to the gate\n(white dashes)', mid(-1141, 4840), fnt=F11)
label((px(-1147), pz(4864)), 'Straight on and right to your yard\n(blue dashes)', mid(-1152, 4851), fnt=F11)
label((px(-1214), pz(4853)), 'Tunnel mouth', (px(-1198), pz(4860)), fnt=F11)
label((px(-1211), pz(4812)), 'Tunnel 2', None, fnt=F11)
label((px(-1190), pz(4870) - 4), 'Your iron pad and Humvee', mid(-1180, 4862), fnt=F11)
label((px(-1166), pz(4870) - 4), 'Yard road (planned before)', mid(-1163, 4857), fnt=F11)
label((px(-1129), pz(4852)), 'Airbase rear gate', (gxp + 8, gzp + 2), fnt=F11, col=(0, 100, 20))
label((px(-1112), pz(4797)), 'AIRBASE HANGARS', None, fnt=FB12, col=(30, 30, 30))
label((px(-1127), pz(4770)), 'Airbase fence', (px(-1130) + 4, pz(4775)), fnt=F11, col=(40, 40, 40))
label((px(-1119), pz(4860)), 'ring road', None, fnt=F11, col=(40, 40, 40))
label((px(-1136), pz(4790)), 'The road keeps 5 blocks\nfrom the fence', (px(-1136), pz(4815)), fnt=F11)
nx, ny = ML + MW - 22, MT + MH - 60
d.rectangle([nx - 14, ny - 28, nx + 14, ny + 24], fill=(252, 252, 248), outline=(40, 40, 40))
d.polygon([(nx, ny - 22), (nx - 8, ny + 4), (nx, ny - 2), (nx + 8, ny + 4)], fill=(0, 0, 0)); d.text((nx, ny + 6), 'N', fill=(0, 0, 0), font=FB13, anchor='mt')
sx0, sy0 = ML + MW - 240, MT + MH - 18
d.rectangle([sx0 - 8, sy0 - 20, sx0 + 20 * SC + 8, sy0 + 11], fill=(252, 252, 248), outline=(40, 40, 40))
d.rectangle([sx0, sy0, sx0 + 20 * SC, sy0 + 5], fill=(0, 0, 0)); d.text((sx0 + 10 * SC, sy0 - 3), '20 blocks', fill=(0, 0, 0), font=F11, anchor='mb')

d.text((ML - 40, 14), 'A door for your underground base, with its road to the airbase gate', fill=(0, 0, 0), font=FB22)
d.text((ML - 40, 46), 'The new hillside leaves a notch for a future door. From it a road runs behind the hangars to the yard road: left to the gate, right to your yard.', fill=(0, 0, 0), font=F13)
d.text((ML - 40, 66), 'North is up. You dig the bore and the door yourself, later; nothing on your side of the hill is changed. World copy fetched 2026-12-23 23:52 Pacific.', fill=(90, 90, 90), font=F12)

lx, ly = ML + MW + 22, MT + 2
d.text((lx, ly), 'What the colours mean', fill=(0, 0, 0), font=FB13); ly += 24
for col, txt in ((C_LO, 'Road at tunnel and pad level (69)'), (C_RAMP, 'Half a block higher (half slabs)'), (C_HI, 'Road at airbase level (70)'),
                 (C_KERB, 'Kerb / apron border'), (C_LINE, 'Centre marks'), (C_LAMP, 'Lamp post'), ((255, 205, 150), 'You dig this: the new bore'),
                 ((170, 20, 20), 'Future door'), (C_TUN, 'Your tunnels (under the hill)'), (C_ROCK, 'New hillside, rock'), (C_PAD, 'Your iron pad'),
                 (C_HUMVEE, 'Humvee (parked)'), (C_ENT, 'Loose borer heads'), (SCH_COL['gray_concrete'], 'Airbase roads'), (SCH_COL['stone_bricks'], 'Airbase fence')):
    d.rectangle([lx, ly, lx + 22, ly + 14], fill=col, outline=(40, 40, 40)); d.text((lx + 30, ly + 7), txt, fill=(0, 0, 0), font=F12, anchor='lm'); ly += 21
ly += 10; d.text((lx, ly), 'The numbers', fill=(0, 0, 0), font=FB13); ly += 22
nlamp = len(dr['lamp_posts'])
for q in ('Apron: 22 deep, 20 wide (the door)', 'Door to gate: about %.0f blocks' % (LG + 2), 'Road: 9 to drive on + 2 kerbs', 'Up 1 block in all, door to gate,',
          'in two steps of half a block', 'Door to yard: half a block up,', 'then half a block down again', 'Bends: radius 13 to 14 blocks', '(the Humvee can turn in 12)',
          'New lamp posts: %d' % nlamp, 'Moved a little: 3 lamp posts of', 'the yard road (out of the way', 'of a turning Humvee)', 'Hill left for rock: 8 blocks wide'):
    d.text((lx, ly), q, fill=(0, 0, 0), font=F12); ly += 18
d.text((ML - 40, MT + MH + 26), 'The door road changes nothing west of the old cleared edge (x -1163): the hill, your tunnels and your yard stay as they are until you dig.', fill=(90, 90, 90), font=F12)
d.text((ML - 40, MT + MH + 44), 'Every block is one of the kinds the airbase itself is built from. The loose borer heads (pink) are the ones you are removing.', fill=(90, 90, 90), font=F12)
cv.convert('RGB').save(R + 'routes-door.png'); print('routes-door.png', cv.size)
