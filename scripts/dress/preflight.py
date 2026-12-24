#!/usr/bin/env python3
"""preflight.py <newest world copy> [<copy that was rehearsed>]: what is different on the real world since the rehearsal, sorted by the places the evening touches. Read only, about 20 s.
Every changed block, chest, machine, vehicle and animal with a name; the places: airbase work, hill work, the 13 building boxes, the pad, the way of the drive, elsewhere."""
import sys, os, json, re, collections; H = os.path.dirname(os.path.abspath(__file__)); new = os.path.abspath(sys.argv[1]); old = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else os.path.dirname(H) + '/live/now0422'
n = os.environ.get('RUN', '8'); P = '%s/runs/%s/parts' % (H, n); sys.argv = ['checks.py', n, '--before', old, '--world', new, '--air', P + '/airbase', '--hill', P + '/hill', '--huts', P + '/colony/huts.json']
src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0]; G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G); A = G['A']; np = G['np']; a = G['ap'].parse_args(); a.world = new; a.before = old
pal = A.Palette(); D, B0, B1, cnt, gone = G['differences'](a, pal); why = G['planned'](a, D); nm = [A.base(s) for s in pal.names]; N = {0: 'elsewhere', 1: 'airbase work', 2: 'hill work', 3: 'building lots'}; look = 0
print('%d chunks compared, %d gone, %d cells different' % (cnt, len(gone), len(D)))
for w in (1, 2, 3, 0):
    q = D[why == w]; kinds = collections.Counter(); ex = {}
    for x, y, z, p, r in q.tolist():
        u, v = nm[p], nm[r]; natural = u == v or any(re.search(i, u) and re.search(j, v) for i, j in G['NOISE']); k = ('by itself' if natural else 'BY SOMEBODY', u.split(':')[1] + ('' if u != v else ' (state)'), v.split(':')[1]); kinds[k] += 1; ex.setdefault(k, (x, y, z))
    some = sum(c for k, c in kinds.items() if k[0] == 'BY SOMEBODY'); look += some if w else 0; print('%-14s %5d cells, by somebody %d' % (N[w], len(q), some)); [print('      %-11s %s -> %s: %d, for example %s' % (*k, c, ex[k])) for k, c in kinds.most_common(14) if k[0] == 'BY SOMEBODY' or w]
keys = set(B0) | set(B1); ch = [k for k in keys if (B0.get(k) or {}).get('id') != (B1.get(k) or {}).get('id')]; ww = G['planned'](a, np.array([[*k, 0, 0] for k in ch])) if ch else []; print('chests and machines new, gone or other: %d' % len(ch)); [print('      %s: %s -> %s, %s' % (k, (B0.get(k) or {}).get('id'), (B1.get(k) or {}).get('id'), N[int(w)])) for k, w in list(zip(ch, ww))[:20]]
own = re.compile(r'contraption|minecart|glue|item_frame|armor_stand|boat|painting|package|cannon|carriage|drone|_rover|airship|leash|player'); e0, e1 = A.entities(old + '/entities'), A.entities(new + '/entities'); f = lambda E: collections.Counter((e[0], round(e[1]), round(e[2]), round(e[3])) for e in E if own.search(e[0])); u, v = f(e0), f(e1); print('placed things new: %s; gone: %s' % (list((v - u).items())[:10], list((u - v).items())[:10]))
G['vehicles_'](a, G['Look'](a))
print('RESULT: ' + ('nothing was built or taken in the places of the evening since the rehearsed copy' if not look and not ch else 'LOOK: %d cells changed by somebody in the places of the evening, %d chests or machines' % (look, len(ch))))
