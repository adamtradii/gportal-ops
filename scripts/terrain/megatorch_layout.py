#!/usr/bin/env python3
"""Draw the airbase megatorch layout, north up, from the schematic arrays.
python3 megatorch_layout.py --sch <dir with A.npy and P.pkl> --out layout.png
A.npy = int16 [sy, sz, sx] palette indexes (-1 = none), P.pkl = block names.
Placement: template at -969 69 4600, clockwise_90: x=-969-sz, y=69+sy, z=4600+sx."""
import argparse, pickle
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OX, OY, OZ, R = -969, 69, 4600, 64
ROW_A = [(s, 59) for s in (32, 88, 144, 200, 256, 312, 368, 424)]
ROW_B = [(s, 158) for s in (144, 200, 256, 312)]
COL = {'grass_block': (112, 165, 72), 'dirt': (134, 96, 67), 'white_concrete': (235, 235, 235),
       'black_concrete': (35, 35, 40), 'light_gray_concrete': (160, 160, 155), 'gray_concrete': (85, 88, 92),
       'yellow_concrete': (240, 200, 40), 'red_concrete': (170, 40, 40), 'green_concrete': (80, 100, 40),
       'green_terracotta': (76, 83, 42), 'cyan_terracotta': (87, 92, 92), 'smooth_stone': (175, 175, 175),
       'andesite': (140, 142, 140), 'glass': (120, 170, 220), 'iron': (105, 108, 112), 'spruce': (115, 85, 50),
       'dark_oak': (70, 45, 25), 'deepslate': (75, 75, 80), 'froglight': (250, 240, 190),
       'lantern': (200, 225, 220), 'stone_brick': (120, 120, 120), 'wool': (200, 120, 60), 'water': (45, 95, 190)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--sch', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    A = np.load(a.sch + '/A.npy')
    P = pickle.load(open(a.sch + '/P.pkl', 'rb'))
    SY, SZ, SX = A.shape
    air = [i for i, p in enumerate(P) if p.endswith(':air')]
    solid = (A >= 0) & ~np.isin(A, air)
    top = SY - 1 - np.argmax(solid[::-1], 0)
    has = solid.any(0)
    lut = np.array([next((v for k, v in COL.items() if k in p), (190, 120, 190)) for p in P], float)
    idx = np.take_along_axis(A, top[None], 0)[0]
    rgb = np.clip(lut[np.where(has, idx, 0)] * (0.8 + np.minimum(top, 30) * 0.014)[..., None], 0, 255)

    S = 3
    x0, x1, z0, z1 = -1215, -925, 4530, 5125           # picture window, world blocks
    W, H = (x1 - x0) * S, (z1 - z0) * S
    HEAD, FOOT = 190, 150
    px = lambda x: (x - x0) * S
    pz = lambda z: HEAD + (z - z0) * S
    img = Image.new('RGB', (W, HEAD + H + FOOT), (38, 48, 62))

    # schematic -> north-up: columns go west->east as sz falls, rows north->south as sx grows
    view = rgb.transpose(1, 0, 2)[:, ::-1]
    mask = has.T[:, ::-1]
    tile = Image.fromarray(view.astype(np.uint8)).resize((SZ * S, SX * S), 0)
    m = Image.fromarray((mask * 255).astype(np.uint8)).resize((SZ * S, SX * S), 0)
    img.paste(tile, (px(OX - SZ + 1), pz(OZ)), m)

    torches = [(OX - sz, OY + 1, OZ + sx) for sx, sz in ROW_A + ROW_B]
    shade = Image.new('L', img.size, 0)
    sd = ImageDraw.Draw(shade)
    for x, _, z in torches:
        sd.rectangle([px(x - R), pz(z - R), px(x + R + 1) - 1, pz(z + R + 1) - 1], fill=55)
    img.paste(Image.new('RGB', img.size, (255, 214, 90)), (0, 0), shade)
    d = ImageDraw.Draw(img)
    for x, _, z in torches:
        d.rectangle([px(x - R), pz(z - R), px(x + R + 1) - 1, pz(z + R + 1) - 1], outline=(196, 160, 80))

    def font(n, bold=False):
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), n)

    def label(x, y, text, f, anchor='mm', fg=(255, 255, 255), bg=(20, 22, 28)):
        b = d.textbbox((x, y), text, font=f, anchor=anchor)
        d.rectangle([b[0] - 5, b[1] - 3, b[2] + 5, b[3] + 3], fill=bg)
        d.text((x, y), text, font=f, anchor=anchor, fill=fg)

    def arrow(p, q):
        d.line([p, q], fill=(20, 22, 28), width=6)
        d.line([p, q], fill=(255, 255, 255), width=2)
        ux, uy = np.subtract(q, p) / np.hypot(*np.subtract(q, p))
        for end, s in ((p, 1), (q, -1)):
            for side in (1, -1):
                w = (end[0] + s * ux * 11 - side * uy * 5, end[1] + s * uy * 11 + side * ux * 5)
                d.line([end, w], fill=(255, 255, 255), width=2)

    ra, rb = torches[:len(ROW_A)], torches[len(ROW_A):]
    for row, off in ((ra, 16), (rb, -16)):
        lx = px(row[0][0] + 0.5) + off * S
        for t in row:
            d.line([(px(t[0] + 0.5), pz(t[2] + 0.5)), (lx, pz(t[2] + 0.5))], fill=(255, 255, 255), width=1)
        for u, v in zip(row, row[1:]):
            arrow((lx, pz(u[2] + 0.5)), (lx, pz(v[2] + 0.5)))
            label(lx, (pz(u[2]) + pz(v[2])) / 2, '%d blocks' % (v[2] - u[2]), font(17))
    for x, _, z in torches:
        c, e = px(x + 0.5), pz(z + 0.5)
        d.ellipse([c - 13, e - 13, c + 13, e + 13], fill=(20, 22, 28))
        d.ellipse([c - 9, e - 9, c + 9, e + 9], fill=(255, 150, 20), outline=(255, 255, 255), width=2)
        d.ellipse([c - 3, e - 3, c + 3, e + 3], fill=(255, 250, 200))

    for row in (ra, rb):
        for t, dy in ((row[0], -34), (row[-1], 34)):
            label(px(t[0] + 0.5), pz(t[2]) + dy, 'x %d, y %d, z %d' % t, font(18, True))
    label(px(ra[0][0]), pz(ra[0][2] - R) - 22, 'ROW A: 8 torches', font(22, True), bg=(150, 80, 10))
    label(px(rb[0][0]), pz(rb[0][2] - R) - 22, 'ROW B: 4 torches', font(22, True), bg=(150, 80, 10))

    # gap between the two rows
    gy = pz(rb[-1][2] + R) + 24
    arrow((px(rb[0][0] + 0.5), gy), (px(ra[0][0] + 0.5), gy))
    label((px(rb[0][0]) + px(ra[0][0])) / 2, gy, '%d blocks between the rows' % (ra[0][0] - rb[0][0]), font(17))

    d.text((20, 18), 'Airbase: 12 megatorches', font=font(40, True), fill='white')
    d.text((20, 76), 'Seen from above. North is up, east (sea side, runways) is right.', font=font(21), fill=(220, 225, 232))
    d.text((20, 108), 'Yellow shading: where each torch stops monsters spawning', font=font(21), fill=(255, 220, 130))
    d.text((20, 136), '(64 blocks in every direction, also up and down).', font=font(21), fill=(255, 220, 130))
    nx = W - 50
    d.line([(nx, 135), (nx, 60)], fill='white', width=4)
    d.polygon([(nx, 36), (nx - 12, 66), (nx + 12, 66)], fill='white')
    d.text((nx, 160), 'NORTH', font=font(20, True), fill='white', anchor='mm')
    fy = HEAD + H + 20
    for i, line in enumerate(['Every part of the airbase that has something built on it is inside the yellow.',
                              'The two plain corners on the west side are empty in the building plan.',
                              'Row A: grass strip between runway and taxiway. Row B: grass behind the hangars.',
                              'Neighbouring torches in a row are 56 blocks apart.']):
        d.text((20, fy + 30 * i), line, font=font(20), fill=(220, 225, 232))
    img.save(a.out)
    print(img.size, torches)


if __name__ == '__main__':
    main()
