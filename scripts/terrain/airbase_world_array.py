#!/usr/bin/env python3
"""World copy (region folder) -> dense array of block names for the airbase terrain generator.
   python3 world_array.py <region dir> <out prefix>
PREFIX.npz: W [y 0..191, z - 4512, x + 1440] = index into names;  HI [z, x] = lowest y of 192..319 that holds something else than air, 999 if none
PREFIX.pkl: (names, block entities [(id, x, y, z)])          The same input gives the same output, name order included."""
import os, sys, struct, zlib, gzip, pickle
import numpy as np
from concurrent.futures import ProcessPoolExecutor
X0, X1, Z0, Z1 = -1440, -929, 4512, 5119
Y0, Y1 = 0, 191
AIR = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air')


def nbt(b):
    p = 0

    def r(n):
        nonlocal p
        v = b[p:p + n]; p += n
        return v

    def u(f): return struct.unpack('>' + f, r(struct.calcsize(f)))[0]

    def s(): return r(u('H')).decode('utf8', 'replace')

    def t(k):
        if 1 <= k <= 6: return u('bhiqfd'[k - 1])
        if k == 7: return r(u('i'))
        if k == 8: return s()
        if k == 9:
            e = u('b'); n = u('i')
            return [t(e) for _ in range(n)]
        if k == 10:
            o = {}
            while True:
                e = u('b')
                if e == 0: return o
                nm = s(); o[nm] = t(e)
        if k == 11: n = u('i'); return struct.unpack('>%di' % n, r(4 * n))
        if k == 12: n = u('i'); return struct.unpack('>%dQ' % n, r(8 * n))
        raise ValueError('tag %d' % k)
    k = u('b'); s()
    return t(k)


def one(a):
    d, cx, cz = a; fp = '%s/r.%d.%d.mca' % (d, cx >> 5, cz >> 5)
    if not os.path.exists(fp): return cx, cz, 'no region file'
    with open(fp, 'rb') as b:
        b.seek(4 * ((cx & 31) + (cz & 31) * 32)); o = int.from_bytes(b.read(3), 'big') * 4096
        if not o: return cx, cz, 'not generated'
        b.seek(o); n = int.from_bytes(b.read(4), 'big'); c = b.read(1)[0]; raw = b.read(n - 1)
    if c not in (1, 2): return cx, cz, 'compression %d' % c
    ch = nbt(zlib.decompress(raw) if c == 2 else gzip.decompress(raw)); out = {}
    if ch.get('Status') != 'minecraft:full': return cx, cz, 'status %s' % ch.get('Status')
    for s in ch['sections']:
        if 'block_states' not in s: continue
        bs = s['block_states']; pal = [p['Name'] for p in bs['palette']]; da = bs.get('data')
        if da is None: ids = np.zeros(4096, np.int32)
        else:
            bits = max(4, (len(pal) - 1).bit_length()); per = 64 // bits; w = np.array(da, np.uint64)
            ids = np.stack([(w >> np.uint64(k * bits)) & np.uint64((1 << bits) - 1) for k in range(per)], 1).reshape(-1)[:4096].astype(np.int32)
        out[s['Y']] = (pal, ids.reshape(16, 16, 16))
    return cx, cz, (out, [(e['id'], e['x'], e['y'], e['z']) for e in ch.get('block_entities', [])])


def load(d):
    names = ['minecraft:air']; ix = {'minecraft:air': 0}
    W = np.zeros((Y1 - Y0 + 1, Z1 - Z0 + 1, X1 - X0 + 1), np.int32); HI = np.full((Z1 - Z0 + 1, X1 - X0 + 1), 999, np.int32); BE = []; miss = []
    jobs = [(d, cx, cz) for cx in range(X0 >> 4, (X1 >> 4) + 1) for cz in range(Z0 >> 4, (Z1 >> 4) + 1)]
    with ProcessPoolExecutor(4) as p:
        for cx, cz, r in p.map(one, jobs, chunksize=8):
            if isinstance(r, str): miss.append((cx, cz, r)); continue
            o, be = r; BE += be; x = cx * 16 - X0; z = cz * 16 - Z0
            for Y, (pal, ids) in sorted(o.items()):
                if Y * 16 > Y1:
                    m = ~np.array([n in AIR for n in pal])[ids]
                    if m.any(): HI[z:z + 16, x:x + 16] = np.minimum(HI[z:z + 16, x:x + 16], np.where(m.any(0), Y * 16 + np.argmax(m, 0), 999))
                if not Y0 <= Y * 16 <= Y1: continue
                m = []
                for n in pal:
                    if n not in ix: ix[n] = len(names); names.append(n)
                    m.append(ix[n])
                W[Y * 16 - Y0:Y * 16 - Y0 + 16, z:z + 16, x:x + 16] = np.array(m)[ids]
    return W, HI, names, BE, miss


if __name__ == '__main__':
    W, HI, n, BE, miss = load(sys.argv[1])
    print('world array', W.shape, 'names', len(n), 'missing or unfinished chunks', len(miss), miss[:4])
    if miss: sys.exit('STOP: the copy is incomplete')
    np.savez_compressed(sys.argv[2] + '.npz', W=W, HI=HI); pickle.dump((n, BE), open(sys.argv[2] + '.pkl', 'wb'))
