"""oil_d1.py: driver for the farm (complete server pack): both oil stations of building pack version 5 pasted into the sky in all eight ways: right blocks, start by themselves, what they make, clean stop, power cut, tick time"""
import collections, json, os, re, time
s = farm.srv; A = 'TankContent.Fluid.amount'; C = farm.check; P = 'US Military Base'          # noqa: F821
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'oil_cells.json'))); WAYS = ['NONE', 'R90', 'R180', 'R270', 'MIR_NONE', 'MIR_R90', 'MIR_R180', 'MIR_R270']
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=15): return s.ask(c, p, t)
def ov(c): s.cmd('execute in minecraft:overworld run '+c)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def turn(way, dx, dz):
    if way.startswith('MIR'): dx = -dx
    return {'NONE': (dx, dz), 'R90': (-dz, dx), 'R180': (-dx, -dz), 'R270': (dz, -dx)}[way.split('_')[-1]]
X0, Y, Z0 = -1290, 200, 4760; SITES = [(n, w, X0+48*(i % 4), Z0+48*(i//4)+(0 if n == 'oil_station' else 96)) for n in B for i, w in enumerate(WAYS)]
def at(site, x, y, z): n, way, ax, az = site; a, f = B[n]['a'], B[n]['f']; dx, dz = turn(way, x-a[0], z-a[2]); return ax+dx, Y+y, az+dz
def val(q, path): r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else ''
def num(q, path=A): m = re.match(r'-?[\d.]+', val(q, path)); return float(m.group(0)) if m else 0.0
def low(site, cs): p = [at(site, *c) for c in cs]; return tuple(min(q[i] for q in p) for i in range(3))
sq = lambda x0, z0, y=1, k=2: [(x, y, z) for x in (x0, x0+k) for z in (z0, z0+k)]
TK = {'oil_station': {'D': [sq(19, 13), sq(9, 18, 3, 1), [(22, 1, 9)], [(20, -1, 9)], [(22, 1, 7)]], 'G': [sq(19, 19), [(15, 1, 9)], [(17, -1, 9)], [(15, 1, 7)]], 'E': (9, 1, 18), 'piv': (5, 6, 16), 'hole': (11, 2, 15)},
      'oil_station_slim': {'D': [sq(1, 2), [(6, 3, 8)], [(1, 1, 0)]], 'G': [sq(4, 2), [(6, 1, 0)]], 'E': (6, 1, 8), 'piv': (4, 6, 16), 'hole': (3, 2, 22)}}
def level(site, k): return sum(num(low(site, c)) for c in TK[site[0]][k])
def here(): ov('tp Tester %d %d %d' % (X0+72, Y+4, Z0+72)); s.cmd('gamemode creative Tester'); ov('setblock %d %d %d minecraft:glass' % (X0+72, Y+3, Z0+72)); ov('tp Tester %d %d %d' % (X0+72, Y+4, Z0+72))
def tick(sec, n=3):
    farm.ticks(); out = []                                               # noqa: F821
    for _ in range(n): time.sleep(sec); out.append(farm.ticks().get('mean_ms', 0))         # noqa: F821
    return sorted(out)[len(out)//2], out
def rates(sec, what):
    t0 = gt(); a = [(level(q, 'D'), level(q, 'G')) for q in SITES]; time.sleep(sec); t1 = gt(); b = [(level(q, 'D'), level(q, 'G')) for q in SITES]; n = max(1, t1-t0); r = [((v[0]-u[0])/n, (v[1]-u[1])/n) for u, v in zip(a, b)]
    for q, x, v in zip(SITES, r, b): say('%s | %-16s %-8s diesel %5.1f gasoline %5.1f mB a tick, now %d and %d mB, engine %d' % (what, q[0], q[1], *x, *v, num(at(q, *TK[q[0]]['E']))))
    bad = [(q[0], q[1], x) for q, x in zip(SITES, r) if x[0] < 9 or x[1] < 9]; C(what+': all 16 make diesel and gasoline', not bad, 'too little: %s' % bad if bad else 'diesel %.1f to %.1f, gasoline %.1f to %.1f mB a tick' % (min(x[0] for x in r), max(x[0] for x in r), min(x[1] for x in r), max(x[1] for x in r)))
here(); time.sleep(25); t_before, x = tick(15); say('tick time before: %.2f ms' % t_before, x)
for q in SITES:
    h = at(q, *TK[q[0]]['hole']); ov('execute positioned %d %d %d run cdg oil set infinity' % ((h[0]//16)*16+8, h[1], (h[2]//16)*16+8))
    a = B[q[0]]['a']; m = (q[2], Y+a[1]-B[q[0]]['f'], q[3]); r = (ask('structurize paste %d %d %d "%s" "decorations.oil.%s" %s true Tester' % (*m, P, q[0], q[1]), r'uccess|FAIL|no such|nknown|rror|ncorrect', 60) or 'no answer').strip()[-60:]; say('paste', q[0], q[1], r); time.sleep(2)
time.sleep(30); allbad = {}
for q in SITES:
    n, way, ax, az = q; b = B[n]; w, h, d = b['size']; c0, c1 = at(q, 0, 0, 0), at(q, w-1, 0, d-1); lo = (min(c0[0], c1[0]), Y-b['f'], min(c0[2], c1[2])); hi = (max(c0[0], c1[0]), Y-b['f']+h-1, max(c0[2], c1[2])); f = os.path.join(farm.r, 'dump-%s-%s.json' % (n, way))          # noqa: F821
    s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (*lo, *hi, f), 'LAB dump|failed', 60); j = json.load(open(f)); x0, y0, z0, x1, y1, z1 = map(int, j['box'].split()); W, D = x1-x0+1, z1-z0+1
    have = {(x0+i % W, y0+i//(W*D), z0+(i//W) % D): j['palette'][k] for i, k in enumerate(j['blocks'])}; os.remove(f); kinds, states = collections.Counter(), []
    for c, v in b['cells'].items():
        x, y, z = map(int, c.split(',')); g = have.get(at(q, x, y-b['f'], z), 'minecraft:air')
        if v.split('[')[0] != g.split('[')[0] and not v.startswith('structurize:'): kinds[(v.split('[')[0], g.split('[')[0])] += 1
        elif way == 'NONE' and v != g and 'distillation' not in v and 'stockpile' not in v: states.append((c, v, g))
    moving = sum(k for (v, g), k in kinds.items() if g == 'minecraft:air' and v.split(':')[1] in ('yellow_concrete', 'black_concrete', 'industrial_iron_block', 'pumpjack_bearing_b', 'linear_chassis', 'radial_chassis', 'pumpjack_head')); rest = sum(kinds.values())-moving
    run = 'Running: 1b' in val(at(q, *TK[n]['piv']), ''); say('%-16s %-8s other blocks %d (beam that moves %d), pumpjack runs %s; other states (only looked at when not turned) %s' % (n, way, rest, moving, run, states[:6])); allbad[(n, way)] = rest+len(states)+(moving != 22)+(not run)
    if rest: say([(k, v) for k, v in kinds.items()][:12])
C('all 16 stand as in the file and started by themselves', not any(allbad.values()), str({k: v for k, v in allbad.items() if v} or 'nothing else than the moving beam differs'))
rates(60, 'first minute'); t_with, x = tick(20); say('tick time with 16 stations: %.2f ms' % t_with, x); C('tick time', (t_with-t_before)/16 < 1, 'without %.2f ms, with 16 stations %.2f ms = %.2f ms for one' % (t_before, t_with, (t_with-t_before)/16))
for how in ('stop', 'crash'):
    m = s.size(); s.cmd('save-all flush'); s.wait('Saved the game', 200, m); time.sleep(6); farm.again(how); here(); time.sleep(45); rates(60, 'after a '+how)          # noqa: F821
r = [l.split(']: ')[-1][:200] for l in s.text().split('\n') if '[Oil]' in l]; say('script says:', len(r), r[-4:])
