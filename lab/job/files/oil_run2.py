"""oil_run2.py: driver for the farm: (1) small stands: what a tower of each size and heat makes, two pumps on one tower level, a Create pump that pushes into a Mekanism pipe;
(2) an engineer of the living colony builds the machine core by hand from a normal order: what he asks for, does he finish, is every block right, does the plant start by itself"""
import json, os, re, time
s = farm.srv                                                             # noqa: F821
P, A = 'US Military Base', 'TankContent.Fluid.amount'
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=10): return s.ask(c, p, t)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def val(q, path):
    r = ask('data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else None
def num(q, path): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def paste(p, f, rm='NONE'): return (ask('structurize paste %d %d %d "%s" "decorations.oiltest.%s" %s true Tester' % (*p, P, f, rm), r'uccess|FAIL|no such|nknown|rror|ncorrect', 60) or 'no answer').strip()[-80:]
def log(): return [l.split(']: ')[-1][:160] for l in s.text().split('\n') if '[Oil]' in l or 'OILORDER' in l]
s.cmd('gamemode creative Tester'); s.cmd('execute in minecraft:overworld run tp Tester -1146 71 4838'); time.sleep(20)
if 'hired' not in args:                                                  # noqa: F821
    # ---- 1 stands, in the sky
    Y, Z = 150, 4850
    R = {'r1': -1180, 'r1k': -1170, 'r2': -1160, 'r3k': -1150, 'r3f': -1140, 'r3': -1130}; T = {'two23': (-1180, 2, 3), 'two24': (-1150, 2, 4), 'two26': (-1115, 2, 6), 'two62': (-1085, 6, 2)}
    for n, x in R.items(): say('paste', n, paste((x, Y, Z), n))
    for n, (x, a, b) in T.items(): say('paste', n, paste((x, Y, Z+20), n))
    say('paste', 'push', paste((-1120, Y, Z), 'push')); time.sleep(12)
    def look():
        r = {'t': gt()}
        for n, x in R.items(): r[n] = (num((x+1, Y+1, Z+1), A), num((x+1, Y+2, Z+1), A), num((x+1, Y, Z+1), A))
        for n, (x, a, b) in T.items(): r[n] = (num((x+5+a, Y+1, Z+21), A), num((x-3-b, Y+1, Z+21), A), num((x+1, Y+1, Z+21), A))
        return r
    a = look(); time.sleep(70); b = look(); n = b['t']-a['t']
    for k in R: say('tower %-4s diesel %.2f gasoline %.2f mB a tick (crude in it %d)' % (k, (b[k][0]-a[k][0])/n, (b[k][1]-a[k][1])/n, b[k][2]))
    for k, (x, p, q) in T.items(): say('two pumps on one level: way of %d pipes gets %.2f, way of %d pipes gets %.2f mB a tick (%d and %d in the tanks)' % (p, (b[k][0]-a[k][0])/n, q, (b[k][1]-a[k][1])/n, b[k][0], b[k][1]))
    say('Create pump into a Mekanism pipe: tank behind it %d mB; with two Create pipes between %d mB' % (num((-1119, Y, Z+4), A), num((-1115, Y, Z+5), A)))
    farm.check('stands', b['r3'][0] > a['r3'][0], str(b)[:400])              # noqa: F821
# ---- 2 the engineer
O = (-1139, 70, 4820)
for q in ((0, 0, 4), (0, 0, 3)): s.cmd('execute in minecraft:overworld positioned %d %d %d run cdg oil set infinity' % (O[0]+q[0], O[1], O[2]+q[2]))
t0 = gt(); say((ask('oilorder %d %d %d NONE decorations/oiltest/s3h -1134 70 4932' % O, 'OILORDER', 20) or 'no answer')[-160:]); time.sleep(5)
done = None
for i in range(90):
    m = s.size(); s.cmd('tick sprint 700'); s.wait(r'[Ss]print completed|not sprinting', 120, m); s.ask('lab supply', r'handed over|LAB', 30)
    if i in (1, 3, 6, 10) or i % 10 == 9: say((ask('oilneeds', 'OILORDER', 20) or '')[-10:]); say([l[:900] for l in s.text(m).split('\n') if 'OILORDER builder' in l and 'nothing' not in l][-2:])
    c = farm.colony('now'); o = [q for q in c[0]['orders'] if 'oiltest' in str(q.get('path'))]          # noqa: F821
    if not o: done = gt()-t0; break
    if i % 6 == 5: say('order', o, [(z.get('work_ai'), z.get('at'), z.get('inv')[:6]) for z in c[0]['citizens'] if str(z.get('job')).endswith('builder')])
farm.check('the engineer finishes the order', done is not None, '%s ticks' % done)          # noqa: F821
time.sleep(25); say('the script:', [l for l in log() if 'pumpjack' in l])
cells = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 's3h_cells.json')))
f = os.path.join(farm.r, 'dump-hired.json'); s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (O[0]-1, O[1]-2, O[2]-6, O[0]+6, O[1]+7, O[2]+8, f), 'LAB dump|failed', 60)          # noqa: F821
d = json.load(open(f)); x0, y0, z0, x1, y1, z1 = map(int, d['box'].split()); W, D = x1-x0+1, z1-z0+1
have = {(x0+i % W-O[0], y0+i//(W*D)-O[1], z0+(i//W) % D-O[2]): d['palette'][q] for i, q in enumerate(d['blocks'])}
if cells:
    bad = [(k, v, have.get(tuple(map(int, k.split(','))))) for k, v in cells.items() if have.get(tuple(map(int, k.split(',')))) != v]; kind = [q for q in bad if q[1].split('[')[0] != str(q[2]).split('[')[0]]
    say('%d of %d cells are not exactly as in the file, %d of another kind: %s' % (len(bad), len(cells), len(kind), kind[:20])); say('other states:', [q for q in bad if q not in kind][:12])
def state():
    g = lambda q, path=A: num([O[i]+q[i] for i in range(3)], path)
    return {'t': gt(), 'hole': g((0, 0, 4), 'Tanks[0].'+A), 'L2': g((0, 1, 6)), 'L3': g((0, 2, 6)), 'D': g((4, 0, 0)), 'G': g((4, 0, 4)), 'engine': g((0, 0, -6)), 'rpm': g((0, 0, -5), 'Speed')}
a = state(); time.sleep(60); b = state(); n = b['t']-a['t']; r = ((b['D']+b['L2']-a['D']-a['L2'])/n, (b['G']+b['L3']-a['G']-a['L3'])/n)
farm.check('the plant built by the engineer works by itself', r[0] > 9 and r[1] > 9, 'diesel %.1f, gasoline %.1f mB a tick; %s' % (*r, b))          # noqa: F821
