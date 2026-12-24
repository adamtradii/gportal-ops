"""Read a small window of the newest world copy WITH block states (name + properties) and block entities.
Read-only. Output: yard/win.npz (int16 index array [y-Y0, z-Z0, x-X0]) + yard/win.pkl (state strings, block entities)."""
import sys, zlib, gzip, pickle, numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad/'; sys.path.insert(0, S)
from nbtlib_ import nbt
X0, X1, Z0, Z1, Y0, Y1 = -1216, -1105, 4752, 4895, 48, 127        # chunk aligned in x/z (z from 4752: the door road; was 4816 for the yard road alone)


def state_str(p):
    pr = p.get('Properties')
    if not pr: return p['Name']
    return p['Name'] + '[' + ','.join('%s=%s' % (k, pr[k]) for k in sorted(pr)) + ']'


def chunk(d, cx, cz):
    b = open(f'{d}/r.{cx >> 5}.{cz >> 5}.mca', 'rb')
    i = 4 * ((cx & 31) + (cz & 31) * 32); b.seek(i); o = int.from_bytes(b.read(3), 'big') * 4096
    if not o: return None
    b.seek(o); n = int.from_bytes(b.read(4), 'big'); c = b.read(1)[0]; raw = b.read(n - 1)
    return nbt(zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw)


def load(d):
    states = ['minecraft:air']; ix = {'minecraft:air': 0}
    W = np.zeros((Y1 - Y0 + 1, Z1 - Z0 + 1, X1 - X0 + 1), np.int16); BE = []; miss = []
    for cx in range(X0 >> 4, (X1 >> 4) + 1):
        for cz in range(Z0 >> 4, (Z1 >> 4) + 1):
            ch = chunk(d, cx, cz)
            if ch is None: miss.append((cx, cz)); continue
            for s in ch['sections']:
                if 'block_states' not in s: continue
                Y = s['Y']
                if Y * 16 > Y1 or Y * 16 + 15 < Y0: continue
                bs = s['block_states']; pal = [state_str(p) for p in bs['palette']]; da = bs.get('data')
                if da is None: ids = np.zeros(4096, np.int32)
                else:
                    bits = max(4, (len(pal) - 1).bit_length()); per = 64 // bits
                    w = np.array(da, np.uint64)
                    ids = np.stack([(w >> np.uint64(k * bits)) & np.uint64((1 << bits) - 1) for k in range(per)], 1).reshape(-1)[:4096].astype(np.int32)
                m = []
                for n in pal:
                    if n not in ix: ix[n] = len(states); states.append(n)
                    m.append(ix[n])
                blk = np.array(m, np.int16)[ids].reshape(16, 16, 16)          # [y, z, x]
                ya, yb = max(Y * 16, Y0), min(Y * 16 + 15, Y1)
                x = cx * 16 - X0; z = cz * 16 - Z0
                W[ya - Y0:yb - Y0 + 1, z:z + 16, x:x + 16] = blk[ya - Y * 16:yb - Y * 16 + 1]
            for e in ch.get('block_entities', []):
                if Y0 <= e['y'] <= Y1: BE.append(e)
    return W, states, BE, miss


if __name__ == '__main__':
    W, states, BE, miss = load(S + 'fresh/region')
    print(W.shape, len(states), 'states;', len(BE), 'block entities; missing chunks', miss)
    np.savez_compressed(S + 'road/yard/win.npz', W=W, win=np.array([X0, X1, Z0, Z1, Y0, Y1]))
    pickle.dump((states, BE), open(S + 'road/yard/win.pkl', 'wb'))
