#!/usr/bin/env python3
"""The land as it was before the work, in small files: only the places that a pack's generator really reads (this repository is public: no copy of the world lies in it).

  Old(file)        reads such a file. A place that is not on record is an error: the plan has grown, and the generator needs a copy of the world once more.
  World(folder)    the same questions, answered out of a copy of the world (a folder with region/r.X.Z.mca, workflow "Copy world regions"). It writes down what it was asked;
                   save(file) makes the small file out of that.
  load(file)       Old, or World when the environment names a copy: OLD_LAND=<folder>. The generators write the small file anew then, when they are called with --record.
                   What is on record already stays as it is, only new places are read in the copy: so a copy of today's world will do, in which the work itself stands already.
                   (Everything from the beginning: first empty the lists states, rows and ground in the file, and take a copy from before the work.)

Questions: at(x, y, z) = the block with all its properties, properties in the order of the alphabet | has(x, y, z) = inside the box | isair | ground(x, z) = height of the ground
(plants, trees, snow, water do not count) | ores = the kinds of ore that the land holds round the place (in `orebox`, or in the box; [] = not asked)."""
import json, os, re, struct, sys, zlib, gzip

AIRS = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air')
SOFT = ('leaves', 'leaf_pile', 'grass', 'fern', 'sprout', 'toadstool', 'mushroom', 'kelp', 'seagrass', 'sea_grass', 'vine', 'lichen', 'bush', 'flower', 'poppy', 'dandelion', 'allium', 'tulip', 'daisy', 'lily', 'cornflower', 'barley', 'reed',
        'sugar_cane', 'snow', 'roots', 'moss_carpet')
BUILT = ('stripped', 'carved', 'planks', '_slab', '_stairs', 'fence', 'door', '_sign', 'chest')      # a log or leaves with one of these words in the name was put there by somebody
bid = lambda s: s.split('[')[0]


def soft(s):
    """air, liquid, snow, a plant"""
    n = bid(s).split(':')[1]; return bid(s) in AIRS or n in ('water', 'lava', 'bubble_column') or n != 'grass_block' and any(q in n for q in SOFT)


def tree(s):
    n = bid(s); return ('_log' in n or 'leaves' in n) and n.split(':')[0] in ('minecraft', 'biomesoplenty', 'garnished') and not any(q in n for q in BUILT)


class Land:
    box = None                                                                 # x0, y0, z0, x1, y1, z1

    def has(s, x, y, z): b = s.box; return b[0] <= x <= b[3] and b[1] <= y <= b[4] and b[2] <= z <= b[5]
    def isair(s, x, y, z): return bid(s.at(x, y, z)) in AIRS


def load_json(path):
    with open(path) as f: return json.load(f)


class Old(Land):
    def __init__(s, path):
        s.path, d = path, load_json(path); s.box, s.ores, s.cells = d['box'], d.get('ores', []), {}; S = d['states']
        for y, z, x, *r in d['rows']:
            for k, n in zip(r[::2], r[1::2]):
                if k >= 0: s.cells.update({(q, y, z): S[k] for q in range(x, x + n)})
                x += n
        s.top = {(x + i, z): y for z, x, *r in d.get('ground', ()) for i, y in enumerate(r) if y is not None}

    def at(s, x, y, z):
        q = s.cells.get((x, y, z))
        if q is None: raise KeyError('%d %d %d is not on record in %s: the plan reads new land. Give it a copy of the world: OLD_LAND=<folder> ... --record' % (x, y, z, os.path.basename(s.path)))
        return q

    def ground(s, x, z):
        if (x, z) not in s.top: raise KeyError('the height of the ground at %d %d is not on record in %s: OLD_LAND=<folder of a copy of the world> ... --record' % (x, z, os.path.basename(s.path)))
        return s.top[x, z]


def nbt(b):
    """the game's data format as plain Python values; arrays of long numbers unsigned"""
    p = 0

    def num(f, n):
        nonlocal p
        v = struct.unpack_from('>' + f, b, p)[0]; p += n; return v

    def text():
        nonlocal p
        n = num('H', 2); s = b[p:p + n].decode('utf-8', 'replace'); p += n; return s

    def val(t):
        nonlocal p
        if t <= 6: return num(*(('b', 1), ('h', 2), ('i', 4), ('q', 8), ('f', 4), ('d', 8))[t - 1])
        if t == 8: return text()
        if t == 9: k, n = num('b', 1), num('i', 4); return [val(k) for _ in range(n)]
        if t == 10:
            o = {}
            while True:
                k = num('b', 1)
                if not k: return o
                q = text(); o[q] = val(k)
        n = num('i', 4); f, size = {7: ('b', 1), 11: ('i', 4), 12: ('Q', 8)}[t]; v = struct.unpack_from('>%d%s' % (n, f), b, p); p += n * size; return v
    k = num('b', 1); text(); return val(k)


def full(q): v = q.get('Properties') or {}; return q['Name'] + ('[%s]' % ','.join('%s=%s' % (k, v[k]) for k in sorted(v)) if v else '')


class World(Land):
    def __init__(s, folder, box, orebox=None, known=None):
        s.folder = os.path.join(folder, 'region') if os.path.isdir(os.path.join(folder, 'region')) else folder; s.box, s.orebox, s.sec, s.asked, s.heights = tuple(box), orebox, {}, {}, {}
        s.known = dict(cells=known.cells, top=known.top, ores=known.ores) if known else dict(cells={}, top={}, ores=[])

    def chunk(s, cx, cz):
        """{height of the section // 16: (its blocks, numbers of 4 bits and more packed in long numbers or None)}"""
        if (cx, cz) not in s.sec:
            with open(os.path.join(s.folder, 'r.%d.%d.mca' % (cx >> 5, cz >> 5)), 'rb') as f:
                f.seek(4 * ((cx & 31) + 32 * (cz & 31))); at = int.from_bytes(f.read(3), 'big')
                if not at: raise SystemExit('the copy of the world has no land at chunk %d %d' % (cx, cz))
                f.seek(4096 * at); n, kind = struct.unpack('>IB', f.read(5)); d = f.read(n - 1)
            d = {1: gzip.decompress, 2: zlib.decompress, 3: bytes}[kind](d); s.sec[cx, cz] = {q['Y']: ([full(k) for k in q['block_states']['palette']], q['block_states'].get('data')) for q in nbt(d)['sections'] if q.get('block_states')}
        return s.sec[cx, cz]

    def read(s, x, y, z):
        pal, data = s.chunk(x >> 4, z >> 4).get(y >> 4, (['minecraft:air'], None))
        if data is None: return pal[0]
        w = max(4, (len(pal) - 1).bit_length()); n = 64 // w; i = (y & 15) * 256 + (z & 15) * 16 + (x & 15); return pal[(data[i // n] >> w * (i % n)) & ((1 << w) - 1)]

    def at(s, x, y, z):
        if not s.has(x, y, z): raise KeyError((x, y, z))
        q = s.known['cells'].get((x, y, z)); s.asked[x, y, z] = q = s.read(x, y, z) if q is None else q; return q

    def ground(s, x, z):
        y = s.known['top'].get((x, z)); s.heights[x, z] = y = next((y for y in range(s.box[4], s.box[1] - 1, -1) for q in [s.read(x, y, z)] if not soft(q) and not tree(q)), -999) if y is None else y; return y

    @property
    def ores(s):
        if s.orebox == []: return []
        x0, y0, z0, x1, y1, z1 = s.orebox or s.box; out = set(s.known['ores'])
        for cx in range(x0 >> 4, (x1 >> 4) + 1):
            for cz in range(z0 >> 4, (z1 >> 4) + 1): out |= {bid(q) for y, (pal, data) in s.chunk(cx, cz).items() if y0 >> 4 <= y <= y1 >> 4 for q in pal if bid(q).endswith('_ore')}
        return sorted(out)

    def save(s, path, about):
        S = sorted(set(s.asked.values())); ix = {q: i for i, q in enumerate(S)}; by = {}
        for (x, y, z), q in s.asked.items(): by.setdefault((y, z), {})[x] = ix[q]
        rows = [[y, z, min(r), *(v for k, n in runs([r.get(x, -1) for x in range(min(r), max(r) + 1)]) for v in (k, n))] for (y, z), r in sorted(by.items())]; g = {}
        for (x, z), y in s.heights.items(): g.setdefault(z, {})[x] = y
        d = dict(about=about, box=list(s.box), orebox=s.orebox, ores=s.ores, states=S, ground=[[z, min(r), *(r.get(x) for x in range(min(r), max(r) + 1))] for z, r in sorted(g.items())], rows=rows); j = lambda v: json.dumps(v, separators=(',', ':'))
        with open(path + '.new', 'w') as f: f.write('{%s}\n' % ',\n'.join('%s:%s' % (j(k), '[\n%s]' % ',\n'.join(map(j, v)) if k in ('rows', 'ground') and v else j(v)) for k, v in d.items() if v or k == 'orebox' and v == []))
        os.replace(path + '.new', path); print('%s: %d places, %d heights, %d kinds of blocks, %d bytes' % (path, len(s.asked), len(s.heights), len(S), os.path.getsize(path)))


def runs(l):
    out = []
    for k in l:
        if out and out[-1][0] == k: out[-1][1] += 1
        else: out.append([k, 1])
    return out


def load(path):
    """the small file, or a copy of the world when the environment names one"""
    f = os.environ.get('OLD_LAND'); q = load_json(path) if f else {}; return World(f, q['box'], q.get('orebox'), Old(path)) if f else Old(path)
