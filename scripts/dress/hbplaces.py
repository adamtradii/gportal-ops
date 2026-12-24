#!/usr/bin/env python3
"""hbplaces.py <run>: every /tp of the owner's handbook on the finished world: free for the body, solid floor, how far from the hut block, light"""
import sys, os, re, html, json, math; H = os.path.dirname(os.path.abspath(__file__)); n = sys.argv[1]; P = '%s/runs/%s/parts' % (H, n); world = '%s/runs/%s/world' % (H, n)
sys.argv = ['checks.py', n, '--world', world, '--air', P + '/airbase', '--hill', P + '/hill', '--huts', P + '/colony/huts.json']; src = open(H + '/checks.py').read().split("if __name__ == '__main__':")[0]; G = {'__name__': 'x', '__file__': H + '/checks.py'}; exec(compile(src, 'checks', 'exec'), G); A = G['A']; pal = A.Palette()
t = html.unescape(re.sub(r'src="data:[^"]*"', '', open(os.path.dirname(H) + '/handbook/index.html', encoding='utf-8').read())); tp = list(dict.fromkeys(re.findall(r'/tp @s (-?\d+) (-?\d+) (-?\d+)', t))); huts = json.load(open(P + '/colony/huts.json'))['buildings']
b = A.Box(A.Regions(world + '/region'), pal, -1330, -1080, 55, 112, 4672, 4960, True, True); sh = G['Shapes']('%s/runs/%s/a_shapes.txt' % (H, n)); lo, hi = sh.arrays(pal); bad = 0
for q in tp:
    x, y, z = map(int, q); f, h, u = b.at(x, y, z), b.at(x, y + 1, z), b.at(x, y - 1, z); top = lambda s: float(hi[pal.get(s)]); free = top(f) <= 0.51 and top(h) <= 0; near = min(huts, key=lambda k: math.dist(k['hut'], (x, y, z))); d = math.dist(near['hut'], (x, y, z)); ok = free and (top(f) > 0 or top(u) > .4); bad += not ok
    print('%s /tp %d %d %d: at the feet %s, at the head %s, under him %s; %.1f from the hut block of the %s' % ('ok  ' if ok else 'BAD ', x, y, z, A.base(f), A.base(h), A.base(u), d, near['name']))
print('%d places, %d bad' % (len(tp), bad))
