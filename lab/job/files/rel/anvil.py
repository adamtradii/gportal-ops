#!/usr/bin/env python3
"""anvil.py: the release tester's own reader for world files (region, entities, level.dat, .blueprint). Written from the file format, not from any team's code."""
import gzip, os, struct, zlib
import numpy as np

_H, _I = struct.Struct('>H'), struct.Struct('>i')
_N = {1: struct.Struct('>b'), 2: struct.Struct('>h'), 3: struct.Struct('>i'), 4: struct.Struct('>q'), 5: struct.Struct('>f'), 6: struct.Struct('>d')}
_A = {7: 'i1', 11: '>i4', 12: '>i8'}


def nbt(b):
    """the root compound of an uncompressed NBT blob; arrays come as numpy arrays"""
    p = 0
    def text():
        nonlocal p
        n = _H.unpack_from(b, p)[0]; p += 2 + n; return b[p - n:p].decode('utf-8', 'replace')
    def val(t):
        nonlocal p
        if t in _N: s = _N[t]; p += s.size; return s.unpack_from(b, p - s.size)[0]
        if t == 8: return text()
        if t == 10:
            d = {}
            while True:
                k = b[p]; p += 1
                if k == 0: return d
                n = text(); d[n] = val(k)
        if t == 9:
            k = b[p]; n = _I.unpack_from(b, p + 1)[0]; p += 5; return [val(k) for _ in range(n)] if n > 0 else []
        n = _I.unpack_from(b, p)[0]; p += 4; a = np.frombuffer(b, _A[t], n, p); p += a.nbytes; return a
    t = b[0]; p = 1; text(); return val(t)


def load_gz(path):
    raw = open(path, 'rb').read(); return nbt(gzip.decompress(raw) if raw[:2] == b'\x1f\x8b' else raw)


def state_name(q):
    pr = q.get('Properties'); return q['Name'] + ('[' + ','.join('%s=%s' % k for k in sorted(pr.items())) + ']' if pr else '')


def base(st): return st.split('[', 1)[0]


def props(st): return dict(q.split('=', 1) for q in st[st.index('[') + 1:-1].split(',')) if '[' in st else {}


class Regions:
    """chunks of one folder of .mca files"""
    def __init__(self, folder): self.folder, self.raw, self.stamp = folder, {}, {}

    def data(self, rx, rz):
        if (rx, rz) not in self.raw:
            p = '%s/r.%d.%d.mca' % (self.folder, rx, rz); self.raw[rx, rz] = open(p, 'rb').read() if os.path.exists(p) and os.path.getsize(p) >= 8192 else b''
        return self.raw[rx, rz]

    def chunk(self, cx, cz):
        d = self.data(cx >> 5, cz >> 5)
        if not d: return None
        i = 4 * ((cx & 31) + 32 * (cz & 31)); o = int.from_bytes(d[i:i + 3], 'big') * 4096
        if not o: return None
        n = int.from_bytes(d[o:o + 4], 'big'); c = d[o + 4]; b = d[o + 5:o + 4 + n]
        if c & 128:
            p = '%s/c.%d.%d.mcc' % (self.folder, cx, cz); b = open(p, 'rb').read(); c &= 127
        return nbt(zlib.decompress(b) if c == 2 else gzip.decompress(b) if c == 1 else b if c == 3 else lz4(b))


def lz4(b): raise ValueError('lz4 chunk: not supported')


def unpack(longs, n_pal):
    """4096 palette indexes of one section"""
    bits = max(4, (n_pal - 1).bit_length()); per = 64 // bits; v = np.asarray(longs).astype('>i8').view('>u8').astype(np.uint64)
    sh = (np.arange(per, dtype=np.uint64) * np.uint64(bits)); return ((v[:, None] >> sh[None, :]) & np.uint64((1 << bits) - 1)).reshape(-1)[:4096].astype(np.int32)


class Palette:
    """block states of all worlds that are compared, as small numbers"""
    def __init__(self): self.names, self.ix = [], {}

    def get(self, st):
        i = self.ix.get(st)
        if i is None: i = self.ix[st] = len(self.names); self.names.append(st)
        return i

    def mask(self, f): return np.array([bool(f(n)) for n in self.names], bool)


class Box:
    """ids[y, z, x], block light, sky light, block entities of a box of the world; origin x0 y0 z0. Missing chunks: id of 'missing'."""
    def __init__(self, reg, pal, x0, x1, y0, y1, z0, z1, light=True, be=True):
        self.x0, self.x1, self.y0, self.y1, self.z0, self.z1, self.pal = x0, x1, y0, y1, z0, z1, pal
        shape = (y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1); self.ids = np.full(shape, pal.get('missing'), np.int32); air = pal.get('minecraft:air')
        self.bl = np.zeros(shape, np.uint8) if light else None; self.sl = np.zeros(shape, np.uint8) if light else None; self.be = {}; self.status = {}
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            for cx in range(x0 >> 4, (x1 >> 4) + 1):
                c = reg.chunk(cx, cz)
                if c is None: self.status[cx, cz] = None; continue
                self.status[cx, cz] = c.get('Status'); xa, xb, za, zb = max(cx * 16, x0), min(cx * 16 + 15, x1), max(cz * 16, z0), min(cz * 16 + 15, z1)
                for s in c.get('sections', ()):
                    Y = s['Y'] * 16; ya, yb = max(Y, y0), min(Y + 15, y1)
                    if ya > yb: continue
                    to = (slice(ya - y0, yb - y0 + 1), slice(za - z0, zb - z0 + 1), slice(xa - x0, xb - x0 + 1)); fr = (slice(ya - Y, yb - Y + 1), slice(za - cz * 16, zb - cz * 16 + 1), slice(xa - cx * 16, xb - cx * 16 + 1))
                    bs = s.get('block_states')
                    if bs:
                        pl = np.array([pal.get(state_name(q)) for q in bs['palette']], np.int32)
                        self.ids[to] = pl[0] if 'data' not in bs else pl[unpack(bs['data'], len(pl))].reshape(16, 16, 16)[fr]
                    else: self.ids[to] = air
                    if light:
                        for k, a in (('BlockLight', self.bl), ('SkyLight', self.sl)):
                            if k in s: q = np.asarray(s[k]).view(np.uint8); v = np.empty(4096, np.uint8); v[0::2] = q & 15; v[1::2] = q >> 4; a[to] = v.reshape(16, 16, 16)[fr]
                            elif k == 'SkyLight' and s.get('SkyLight') is None: pass
                if be:
                    for t in c.get('block_entities', ()):
                        if x0 <= t['x'] <= x1 and y0 <= t['y'] <= y1 and z0 <= t['z'] <= z1: self.be[t['x'], t['y'], t['z']] = t

    def at(self, x, y, z): return self.pal.names[self.ids[y - self.y0, z - self.z0, x - self.x0]]

    def cut(self, x0, x1, y0, y1, z0, z1): return (slice(y0 - self.y0, y1 - self.y0 + 1), slice(z0 - self.z0, z1 - self.z0 + 1), slice(x0 - self.x0, x1 - self.x0 + 1))


def entities(folder):
    """every saved entity of all files of an entities folder: (id, x, y, z, nbt)"""
    out = []; r = Regions(folder)
    for n in sorted(os.listdir(folder)):
        if not n.endswith('.mca'): continue
        _, rx, rz, _ = n.split('.'); d = r.data(int(rx), int(rz))
        if not d: continue
        for i in range(1024):
            if int.from_bytes(d[4 * i:4 * i + 3], 'big'):
                c = r.chunk(int(rx) * 32 + i % 32, int(rz) * 32 + i // 32)
                for e in (c or {}).get('Entities', ()): out.append((e.get('id'), *[float(q) for q in e['Pos']], e))
    return out


def plain(v):
    """NBT without numpy, for comparing and printing"""
    if isinstance(v, dict): return {k: plain(q) for k, q in v.items()}
    if isinstance(v, list): return [plain(q) for q in v]
    if isinstance(v, np.ndarray): return v.tolist()
    return v


class Blueprint:
    """a Structurize .blueprint: size, blocks[y, z, x] as state names, hut block place (anchor)"""
    def __init__(self, path):
        n = load_gz(path); self.w, self.h, self.d = int(n['size_x']), int(n['size_y']), int(n['size_z']); self.names = [state_name(q) for q in n['palette']]
        v = np.asarray(n['blocks']).astype(np.int64) & 0xffffffff; q = np.empty(len(v) * 2, np.int64); q[0::2] = v >> 16; q[1::2] = v & 0xffff
        self.ids = q[:self.w * self.h * self.d].reshape(self.h, self.d, self.w); o = n['optional_data']['structurize']['primary_offset']; self.anchor = int(o['x']), int(o['y']), int(o['z']); self.te = n.get('tile_entities', [])

    def turned(self, r):
        """ids after r quarter turns clockwise seen from above, and the anchor after them (block states themselves are not turned here)"""
        a, (x, y, z), w, d = self.ids, self.anchor, self.w, self.d
        for _ in range(r % 4): a = np.rot90(a, -1, (1, 2)) if False else np.flip(np.swapaxes(a, 1, 2), 2); x, z, w, d = d - 1 - z, x, d, w
        return a, (x, y, z)
