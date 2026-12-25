"""oil_d2.py: driver for the farm (complete server pack, finished base): an engineer of the living colony builds the slim oil station at place 3 from a normal order; right blocks, does it run"""
import collections, json, os, re, time
s = farm.srv; A = 'TankContent.Fluid.amount'; C = farm.check             # noqa: F821
B = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'oil_cells.json')))['oil_station_slim']; O = (-1140, 69, 4811)
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=15): return s.ask(c, p, t)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def at(x, y, z): return O[0]+x, O[1]+y, O[2]+z
def val(q, path=''): r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else ''
def num(q, path=A): m = re.match(r'-?[\d.]+', val(q, path)); return float(m.group(0)) if m else 0.0
s.cmd('gamemode creative Tester'); s.cmd('execute in minecraft:overworld run tp Tester -1146 71 4838'); time.sleep(20); t0 = gt()
say((ask('oilorder -1140 70 4820 NONE decorations/oil/oil_station_slim -1134 70 4932', 'OILORDER', 20) or 'no answer')[-160:]); time.sleep(5); done = None
for i in range(200):
    m = s.size(); s.cmd('tick sprint 700'); s.wait(r'[Ss]print completed|not sprinting', 120, m); s.ask('lab supply', r'handed over|LAB', 30)
    c = farm.colony('now'); o = [q for q in c[0]['orders'] if 'oil_station' in str(q.get('path'))]          # noqa: F821
    if not o: done = gt()-t0; break
    if i % 10 == 9: say('tick', gt()-t0, 'order', o, [(z.get('work_ai'), z.get('at')) for z in c[0]['citizens'] if str(z.get('job')).endswith('builder')][:3])
C('the engineer finishes the slim oil station', done is not None, '%s ticks' % done); time.sleep(30)
f = os.path.join(farm.r, 'dump-slim.json'); w, h, d = B['size']; s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (*at(0, 0, 0), *at(w-1, h-1, d-1), f), 'LAB dump|failed', 60); j = json.load(open(f)); x0, y0, z0, x1, y1, z1 = map(int, j['box'].split()); W, D = x1-x0+1, z1-z0+1          # noqa: F821
have = {(x0+i % W, y0+i//(W*D), z0+(i//W) % D): j['palette'][k] for i, k in enumerate(j['blocks'])}; kinds = collections.Counter(); states = []
for c, v in B['cells'].items():
    g = have.get(at(*map(int, c.split(','))), 'minecraft:air')
    if v.split('[')[0] != g.split('[')[0]: kinds[(v.split('[')[0], g.split('[')[0])] += 1
    elif v != g and 'distillation' not in v and 'stockpile' not in v: states.append((c, v, g))
moving = sum(k for (v, g), k in kinds.items() if g == 'minecraft:air' and v.split(':')[1] in ('yellow_concrete', 'black_concrete', 'industrial_iron_block', 'pumpjack_bearing_b', 'linear_chassis', 'radial_chassis', 'pumpjack_head')); rest = {k: v for k, v in kinds.items() if k[1] != 'minecraft:air' or k[0].split(':')[1] not in ('yellow_concrete', 'black_concrete', 'industrial_iron_block', 'pumpjack_bearing_b', 'linear_chassis', 'radial_chassis', 'pumpjack_head')}
C('every block is right (only the moving beam is not in its place)', moving == 22 and not rest and not states, 'beam %d; other blocks %s; other states %s' % (moving, rest, states[:8]))
def lv(): return {'t': gt(), 'D': num(at(1, 1, 2)), 'own': num(at(6, 3, 8)), 'oD': num(at(1, 1, 0)), 'G': num(at(4, 1, 2)), 'oG': num(at(6, 1, 0)), 'engine': num(at(6, 1, 8)), 'rpm': num(at(6, 1, 7), 'Speed')}
a = lv(); time.sleep(60); b = lv(); n = max(1, b['t']-a['t']); r = (sum(b[k]-a[k] for k in ('D', 'own', 'oD'))/n, sum(b[k]-a[k] for k in ('G', 'oG'))/n)
C('it runs by itself after he has gone', r[0] > 9 and r[1] > 9 and 'Running: 1b' in val(at(4, 6, 16)), 'diesel %.1f, gasoline %.1f mB a tick; %s' % (*r, b))
say([l.split(']: ')[-1][:200] for l in s.text().split('\n') if '[Oil] pump' in l][-3:])
