#!/usr/bin/env python3
"""vehicles.py <sublevels folder before> <after>: every assembled vehicle (Sable sub-level) in both, block by block. Own reader: finds every compressed NBT blob in the .slvls files."""
import collections, glob, sys, zlib, gzip, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import anvil as A


def blobs(path):
    b = open(path, 'rb').read(); out = []; i = 0
    while i < len(b) - 2:
        if b[i] == 0x78 and b[i + 1] in (0x01, 0x5e, 0x9c, 0xda) or b[i:i + 3] == b'\x1f\x8b\x08':
            d = zlib.decompressobj(47)
            try: t = d.decompress(b[i:]) + d.flush()
            except zlib.error: i += 1; continue
            if len(t) > 100 and t[0] == 10:
                try: out.append((i, A.nbt(t))); i = len(b) - len(d.unused_data) - (0 if d.unused_data else 0); i = max(i, out[-1][0] + 1); continue
                except Exception: pass
        i += 1
    return out


def find(d, want, path=()):
    """all places in an NBT tree that hold a chunk section or a block entity"""
    if isinstance(d, dict):
        if want(d): yield path, d
        for k, v in d.items(): yield from find(v, want, path + (k,))
    elif isinstance(d, list):
        for i, v in enumerate(d): yield from find(v, want, path + (i,))


def vehicle(n):
    blocks = collections.Counter(); cells = {}
    for p, s in find(n, lambda d: isinstance(d.get('block_states'), dict) and 'palette' in d.get('block_states', {})):
        pl = [A.state_name(q) for q in s['block_states']['palette']]; ids = A.unpack(s['block_states']['data'], len(pl)) if 'data' in s['block_states'] else np.zeros(4096, int)
        for k in np.nonzero(np.array([q != 'minecraft:air' for q in pl])[ids])[0].tolist(): blocks[A.base(pl[ids[k]])] += 1; cells[p[:-1] + (s.get('Y'), k)] = pl[ids[k]]
    be = {(t['x'], t['y'], t['z']): t for _, t in find(n, lambda d: 'id' in d and 'x' in d and 'y' in d and 'z' in d and isinstance(d.get('x'), int))}; return blocks, cells, be


def ident(n):
    for k in ('uuid', 'UUID', 'id'):
        for p, d in find(n, lambda d: k in d and not isinstance(d[k], str) and hasattr(d[k], '__len__') and len(d[k]) == 4 and 'block_states' not in d): return ''.join('%08x' % (int(q) & 0xffffffff) for q in d[k])
    return '?'


if __name__ == '__main__':
    V = []
    for f in sys.argv[1:3]:
        L = {}
        for p in sorted(glob.glob(f + '/*.slvls')):
            for o, n in blobs(p):
                b, c, e = vehicle(n); L.setdefault(ident(n), []).append((o, sum(b.values()), b, c, e, sorted(n)[:12]))
        V.append(L); print(f); [print('  ', k, [(q[0], q[1], len(q[4]), q[5]) for q in v]) for k, v in L.items()]
    for k in V[0].keys() & V[1].keys():
        x, y = V[0][k][-1], V[1][k][-1]; d = {q: (x[2][q], y[2][q]) for q in x[2].keys() | y[2].keys() if x[2][q] != y[2][q]}; print(k, 'blocks before', x[1], 'after', y[1], 'other numbers:', d)
        ch = [(q, x[3].get(q), y[3].get(q)) for q in x[3].keys() | y[3].keys() if x[3].get(q) != y[3].get(q)]; print('   cells that differ', len(ch), [(a[-2:], u, v) for a, u, v in ch][:12]); print('   block entities', len(x[4]), len(y[4]), 'gone', [q for q in x[4] if q not in y[4]][:5], 'new', [q for q in y[4] if q not in x[4]][:5])
