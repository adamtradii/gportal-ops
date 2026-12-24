#!/usr/bin/env python3
"""sleepers.py <folder with playerdata/*.dat> [usercache.json]: which players who are offline would wake up inside tonight's new ground (finding F8). Reads the stored place of every player and looks it up in the finished world of the last rehearsal.
Prints one line for each player; BURIED = head or feet inside a block of the finished base: somebody types /tp NAME -1180 69 4862 the moment he joins (he has about 20 seconds), or he is moved before the start."""
import sys, os, json, glob, math; H = os.path.dirname(os.path.abspath(__file__)); folder = sys.argv[1]; folder = folder + '/playerdata' if os.path.isdir(folder + '/playerdata') else folder; names = {}
for f in sys.argv[2:]:
    for q in json.load(open(f)): names[q['uuid']] = q['name']
n = os.environ.get('RUN', '8'); P = '%s/runs/%s/parts' % (H, n); W = '%s/runs/%s/world' % (H, n); sys.argv = ['checks.py', n, '--world', W, '--air', P + '/airbase', '--hill', P + '/hill', '--huts', P + '/colony/huts.json']
src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0]; G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G); A = G['A']; np = G['np']; a = G['ap'].parse_args(); pal = A.Palette(); sh = G['Shapes']('%s/runs/%s/a_shapes.txt' % (H, n)); bad = 0; F = sorted(glob.glob(folder + '/*.dat'))
for f in F:
    t = A.load_gz(f); t = t.get('', t) if isinstance(t, dict) and 'Pos' not in t else t; u = os.path.basename(f)[:-4]; name = names.get(u, u[:8]); x, y, z = [float(v) for v in t['Pos']]; dim = str(t.get('Dimension', '?'))
    if dim != 'minecraft:overworld': print('ok      %-18s in %s' % (name, dim)); continue
    i, j, k = math.floor(x), math.floor(y + 1e-6), math.floor(z); where = G['planned'](a, np.array([[i, j, k, 0, 0], [i, j + 1, k, 0, 0]])); area = ' '.join(sorted({{0: '', 1: 'in the airbase area', 2: 'in the hill work', 3: 'on a building site'}[int(w)] for w in where})).strip()
    if not (-1536 <= i < -512 and 4096 <= k < 5120): print('ok      %-18s %.0f %.0f %.0f, far away' % (name, x, y, z)); continue
    b = A.Box(A.Regions(W + '/region'), pal, i, i, j - 1, j + 2, k, k, False, False); lo, hi = sh.arrays(pal); full = [str(b.at(i, j + d, k)) for d in (0, 1)]; solid = [float(hi[pal.get(s)]) > .55 for s in full]; bur = any(solid); bad += bur; print('%s %-18s %.1f %.1f %.1f %s; tonight there will be: at the feet %s, at the head %s' % ('BURIED ' if bur else 'ok     ', name, x, y, z, area, A.base(full[0]), A.base(full[1])))
print('RESULT: %d players stored, %d would wake up inside a block' % (len(F), bad))
