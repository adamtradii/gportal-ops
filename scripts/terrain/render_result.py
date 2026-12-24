#!/usr/bin/env python3
"""BEFORE | AFTER top-down picture of two Anvil region folders, north up.
python3 render_result.py --before <regiondir> --after <regiondir> --out <png>
    [--torches '[[x,y,z],...]'] [--window x0 x1 z0 z1]
Without --torches, the megatorch blocks found in each world are marked."""
import argparse, gzip, json, os, struct, zlib
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont

Y0, Y1 = 0, 255
SCALE = 2
TORCH = 'torchmaster:megatorch'


def nbt(b):
    p = 0

    def r(n):
        nonlocal p
        v = b[p:p + n]
        p += n
        return v

    def u(f):
        return struct.unpack('>' + f, r(struct.calcsize(f)))[0]

    def s():
        return r(u('H')).decode('utf8', 'replace')

    def t(k):
        if k in (1, 2, 3, 4, 5, 6):
            return u('bhiqfd'[k - 1])
        if k == 7:
            return r(u('i'))
        if k == 8:
            return s()
        if k == 9:
            e, n = u('b'), u('i')
            return [t(e) for _ in range(n)]
        if k == 10:
            o = {}
            while True:
                e = u('b')
                if e == 0:
                    return o
                name = s()
                o[name] = t(e)
        if k == 11:
            n = u('i')
            return struct.unpack(f'>{n}i', r(4 * n))
        if k == 12:
            n = u('i')
            return struct.unpack(f'>{n}Q', r(8 * n))
        raise ValueError('nbt tag %d' % k)

    kind = u('b')
    s()
    return t(kind)


def chunk(args):
    d, cx, cz = args
    path = f'{d}/r.{cx >> 5}.{cz >> 5}.mca'
    if not os.path.exists(path):
        return cx, cz, None
    with open(path, 'rb') as f:
        f.seek(4 * ((cx & 31) + (cz & 31) * 32))
        off = int.from_bytes(f.read(3), 'big') * 4096
        if not off:
            return cx, cz, None
        f.seek(off)
        n = int.from_bytes(f.read(4), 'big')
        comp = f.read(1)[0]
        raw = f.read(n - 1)
    if comp not in (1, 2, 3):
        return cx, cz, None
    data = zlib.decompress(raw) if comp == 2 else gzip.decompress(raw) if comp == 1 else raw
    out = {}
    for s in nbt(data).get('sections', []):
        if 'block_states' not in s or not Y0 <= s['Y'] * 16 <= Y1:
            continue
        bs = s['block_states']
        pal = [q['Name'] for q in bs['palette']]
        da = bs.get('data')
        if da is None:
            ids = np.zeros(4096, np.int16)
        else:
            bits = max(4, (len(pal) - 1).bit_length())
            per = 64 // bits
            w = np.array(da, np.uint64)
            ids = np.stack([(w >> np.uint64(k * bits)) & np.uint64((1 << bits) - 1)
                            for k in range(per)], 1).reshape(-1)[:4096].astype(np.int16)
        out[s['Y']] = (pal, ids.reshape(16, 16, 16))
    return cx, cz, out


def load(d, win):
    x0, x1, z0, z1 = win
    names, ix = ['minecraft:air'], {'minecraft:air': 0}
    W = np.zeros((Y1 - Y0 + 1, z1 - z0 + 1, x1 - x0 + 1), np.int16)
    seen = np.zeros((z1 - z0 + 1, x1 - x0 + 1), bool)
    jobs = [(d, cx, cz) for cx in range(x0 >> 4, (x1 >> 4) + 1) for cz in range(z0 >> 4, (z1 >> 4) + 1)]
    with ProcessPoolExecutor(4) as pool:
        for cx, cz, sections in pool.map(chunk, jobs, chunksize=8):
            if not sections:
                continue
            bx, bz = cx * 16, cz * 16
            ax, bx2 = max(bx, x0), min(bx + 16, x1 + 1)
            az, bz2 = max(bz, z0), min(bz + 16, z1 + 1)
            seen[az - z0:bz2 - z0, ax - x0:bx2 - x0] = True
            for sy, (pal, ids) in sections.items():
                m = []
                for name in pal:
                    if name not in ix:
                        ix[name] = len(names)
                        names.append(name)
                    m.append(ix[name])
                lo = sy * 16 - Y0
                W[lo:lo + 16, az - z0:bz2 - z0, ax - x0:bx2 - x0] = \
                    np.array(m, np.int16)[ids][:, az - bz:bz2 - bz, ax - bx:bx2 - bx]
    return W, names, seen


WATERY = ('water', 'kelp', 'kelp_plant', 'seagrass', 'sea_grass', 'bubble_column')
# first match wins, so the narrow names come first
COLOURS = [
    ('white_concrete', (235, 235, 235)), ('black_concrete', (35, 35, 40)), ('light_gray_concrete', (165, 165, 158)),
    ('gray_concrete', (85, 88, 92)), ('yellow_concrete', (240, 200, 40)), ('red_concrete', (170, 40, 40)),
    ('green_concrete', (80, 100, 40)), ('brown_concrete', (105, 70, 45)), ('green_terracotta', (76, 83, 42)),
    ('cyan_terracotta', (87, 92, 92)), ('terracotta', (150, 92, 66)), ('smooth_stone', (188, 188, 190)),
    ('glass', (120, 175, 225)), ('iron_bars', (100, 104, 110)), ('stone_brick', (125, 125, 128)),
    ('deepslate', (72, 72, 78)), ('andesite', (140, 142, 140)), ('grass_block', (112, 165, 72)),
    ('short_grass', (108, 160, 68)), ('tall_grass', (100, 150, 62)), ('fern', (95, 150, 65)),
    ('leaves', (48, 105, 40)), ('_log', (100, 75, 45)), ('spruce', (115, 85, 50)), ('dark_oak', (70, 45, 25)),
    ('sandstone', (215, 200, 145)), ('sand', (222, 208, 155)), ('gravel', (150, 145, 142)),
    ('dirt', (134, 96, 67)), ('froglight', (250, 240, 190)), ('lantern', (245, 215, 130)),
    ('wool', (200, 120, 60)), ('lava', (230, 100, 20)), ('snow', (240, 244, 248)), ('moss', (90, 120, 50)),
    ('poppy', (200, 60, 50)), ('dandelion', (230, 210, 60)), ('pumpkin', (215, 125, 30)),
    ('concrete', (200, 200, 200)), ('planks', (165, 130, 80)), ('stone', (128, 128, 128)),
]


def view(W, names, seen):
    base = [n.split(':')[-1] for n in names]
    water = np.array([b in WATERY for b in base])
    air = np.array([b in ('air', 'cave_air', 'void_air') for b in base])
    lut = np.array([next((c for k, c in COLOURS if k in b), (160, 140, 160)) for b in base], float)
    solid_ids = ~air[W]
    top = W.shape[0] - 1 - np.argmax(solid_ids[::-1], 0)
    T = np.take_along_axis(W, top[None], 0)[0]
    floor = W.shape[0] - 1 - np.argmax((~(air | water))[W][::-1], 0)
    wet = water[T]
    rgb = lut[T].copy()
    depth = np.clip((top - floor) / 16.0, 0, 1)[..., None]
    rgb = np.where(wet[..., None], np.array((100, 175, 220)) * (1 - depth) + np.array((18, 42, 115)) * depth, rgb)
    h = top.astype(float)
    slope = np.zeros_like(h)
    slope[1:, 1:] = h[1:, 1:] - h[:-1, :-1]          # light from the north-west
    rgb += np.where(wet, 0, np.clip(slope, -3, 3) * 14 + np.clip(h - 69, -12, 30) * 0.9)[..., None]
    rgb[~seen] = (60, 60, 66)
    im = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8))
    return im.resize((im.width * SCALE, im.height * SCALE), 0)


def font(n):
    try:
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', n)
    except OSError:
        return ImageFont.load_default(n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--before', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--torches', type=json.loads, help='JSON list of [x, y, z]')
    ap.add_argument('--window', type=int, nargs=4, default=[-1440, -929, 4512, 5119],
                    metavar=('X0', 'X1', 'Z0', 'Z1'))
    a = ap.parse_args()
    x0, x1, z0, z1 = a.window
    halves = []
    for title, d in (('BEFORE', a.before), ('AFTER', a.after)):
        W, names, seen = load(d, a.window)
        im = view(W, names, seen)
        marks = a.torches
        if marks is None:
            marks = []
            if TORCH in names:
                marks = [(int(x) + x0, int(y) + Y0, int(z) + z0)
                         for y, z, x in np.argwhere(W == names.index(TORCH))]
        dr = ImageDraw.Draw(im)
        for x, _, z in marks:
            if x0 <= x <= x1 and z0 <= z <= z1:
                c, e = (x - x0) * SCALE + 1, (z - z0) * SCALE + 1
                dr.ellipse([c - 7, e - 7, c + 7, e + 7], fill=(255, 140, 0), outline=(0, 0, 0), width=2)
                dr.ellipse([c - 2, e - 2, c + 2, e + 2], fill=(255, 255, 210))
        print(title, 'torches marked:', len(marks), 'columns not generated:', int((~seen).sum()))
        halves.append((title, im, len(marks)))
        del W
    w, h = halves[0][1].size
    gap, head, foot = 24, 56, 36
    out = Image.new('RGB', (w * 2 + gap, head + h + foot), (24, 26, 30))
    d = ImageDraw.Draw(out)
    for i, (title, im, n) in enumerate(halves):
        ox = i * (w + gap)
        out.paste(im, (ox, head))
        d.text((ox + 12, 10), title, fill='white', font=font(32))
        d.text((ox + w - 12, 18), 'megatorches marked: %d' % n, fill=(255, 170, 60), font=font(20), anchor='ra')
    d.text((12, head + h + 8), 'North is up. x %d to %d, z %d to %d.' % (x0, x1, z0, z1),
           fill=(200, 205, 212), font=font(18))
    out.save(a.out)
    print(a.out, out.size)


if __name__ == '__main__':
    main()
