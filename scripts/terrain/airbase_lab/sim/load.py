"""Loads one region folder into an int16 array [y][z][x] + list of state names. Read-only. Own code (uses only the small nbt reader)."""
import sys, os, zlib, gzip, pickle, time
import numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad/'
sys.path.insert(0, S)
from nbtlib_ import nbt
X0, X1, Z0, Z1, YA, YB = -1216, -912, 4544, 5136, 0, 144
def key(p):
    n = p['Name']
    if p.get('Properties'):
        n += '[' + ','.join('%s=%s' % (k, v) for k, v in sorted(p['Properties'].items())) + ']'
    return n
def load(rd, cache=None):
    if cache and os.path.exists(cache + '.npy'):
        return np.load(cache + '.npy', mmap_mode='r'), pickle.load(open(cache + '.pkl', 'rb'))
    names = ['minecraft:air']; ix = {'minecraft:air': 0}
    A = np.full((YB - YA, Z1 - Z0, X1 - X0), -1, np.int16)
    hdr = {}
    miss = 0
    for cx in range(X0 >> 4, X1 >> 4):
        for cz in range(Z0 >> 4, Z1 >> 4):
            p = '%s/r.%d.%d.mca' % (rd, cx >> 5, cz >> 5)
            if not os.path.exists(p) or os.path.getsize(p) < 8192: miss += 1; continue
            with open(p, 'rb') as f:
                h = f.read(4096); i = 4 * ((cx & 31) + (cz & 31) * 32); o = int.from_bytes(h[i:i+3], 'big') * 4096
                if not o: miss += 1; continue
                f.seek(o); n = int.from_bytes(f.read(4), 'big'); c = f.read(1)[0]; raw = f.read(n - 1)
            raw = zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw
            ch = nbt(raw)
            if ch.get('Status') != 'minecraft:full': miss += 1; continue
            for s in ch['sections']:
                Y = s['Y'] * 16
                if not YA <= Y < YB: continue
                x = cx * 16 - X0; z = cz * 16 - Z0; y = Y - YA
                bs = s.get('block_states')
                if bs is None: A[y:y+16, z:z+16, x:x+16] = 0; continue
                pal = bs['palette']; da = bs.get('data'); mm = []
                for q in pal:
                    k = key(q)
                    if k not in ix: ix[k] = len(names); names.append(k)
                    mm.append(ix[k])
                if da is None: A[y:y+16, z:z+16, x:x+16] = mm[0]; continue
                bits = max(4, (len(pal) - 1).bit_length()); per = 64 // bits
                w = np.array(da, np.uint64)
                ids = np.stack([(w >> np.uint64(k * bits)) & np.uint64((1 << bits) - 1) for k in range(per)], 1).reshape(-1)[:4096].astype(np.int64)
                A[y:y+16, z:z+16, x:x+16] = np.array(mm, np.int16)[ids].reshape(16, 16, 16)
    if cache:
        np.save(cache + '.npy', A); pickle.dump(names, open(cache + '.pkl', 'wb'))
    print('loaded', rd, 'missing chunks', miss, 'states', len(names))
    return A, names
if __name__ == '__main__':
    t = time.time()
    load(sys.argv[1], sys.argv[2]); print('%.1f s' % (time.time() - t))
