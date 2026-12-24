"""All blocks used by the pack, with number of files, cells and property combinations. usage: palette.py <folder>"""
import sys, glob, os, collections, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from nbtread import load
from tags_dump import grid
c = collections.Counter(); f = collections.defaultdict(set); st = collections.defaultdict(collections.Counter)
for p in sorted(glob.glob(sys.argv[1]+'/**/*.blueprint', recursive=True)):
    n = load(p); W, H, D, g = grid(n); u, k = np.unique(g, return_counts=True); u = dict(zip(u.tolist(), k.tolist()))
    for i, x in enumerate(n['palette'][2]):
        nm = x[1]['Name'][1]; pr = ','.join(f'{a}={b[1]}' for a, b in sorted(x[1].get('Properties', ('cmp', {}))[1].items()))
        if i in u: c[nm] += u[i]; f[nm].add(p); st[nm][pr] += u[i]
        else: st[nm]['UNUSED '+pr] += 1
for nm in sorted(c): print(nm, 'cells', c[nm], 'files', len(f[nm]), 'states', len(st[nm]), '|', '; '.join(f'{a or "-"}:{b}' for a, b in st[nm].most_common(4)))
