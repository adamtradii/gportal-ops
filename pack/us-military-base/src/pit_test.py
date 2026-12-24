"""stack yard on pit the way the mod does, then walk it and measure the light"""
import sys, collections, numpy as np
from check import S, ROOT, walk, light
def stack(name):
    a, p = S(ROOT+f'infrastructure/mineshafts/{name}1.blueprint'), S(ROOT+f'infrastructure/mineshafts/{name}shaft1.blueprint')
    assert (a.w, a.d) == (p.w, p.d) and (a.a[0], a.a[2]) == (p.a[0], p.a[2]) and p.a[1] == p.h-1 and a.a[1] == 1, (a.a, p.a)
    pal = list(a.pal)+list(p.pal); s = S.__new__(S); s.w, s.d = a.w, a.d; s.h = a.h+p.h; s.pal = pal; s.te = {}; s.path = name; s.tags = {}
    s.b = np.concatenate([p.b+len(a.pal), a.b]); s.g = p.h; s.a = (a.a[0], p.h+1, a.a[2])
    for i, (n, q) in enumerate(s.pal):
        if n.endswith(':blocksubstitution') or n.endswith('tagsubstitution'): s.pal[i] = ('structurize:blocksolidsubstitution', {})     # untouched rock
    return s, p.h
for name in ('simplequarry', 'mediumquarry'):
    s, D = stack(name); w = walk(s); low = [c for c in w if c[1] == 1]; L = light(s)
    dark = [c for c in w if c[1] < D and L.get(c, 0) == 0]; lev = collections.Counter(c[1] for c in w)
    print(name, 'pit', D, 'deep; standable floor cells reached', len(low), 'lowest', min(lev), 'dark standable spots', len(dark), sorted(dark)[:5])
    # every standable floor cell must get back up: walk is symmetric for one-block steps, so look for drops of more than one block
    A = s.b; air = sum(int((A == i).sum()) for i, q in enumerate(s.pal) if q[0].endswith(':air') and i < 10**9); dug = int(sum((A[:D] == i).sum() for i, q in enumerate(s.pal) if q[0].endswith(':air')))
    print('   blocks to dig', dug, 'torches', sum(int((A[:D] == i).sum()) for i, q in enumerate(s.pal) if 'torch' in q[0]))
