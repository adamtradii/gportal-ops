"""link9.py: driver for the farm, UPLOAD 2: the four white fuel towers on the storage network (External Storage, take only, buried cable). LINK version 3 without the factory + the fuel pack + towers.json."""
import re, time, json
s = farm.srv; C = farm.check                                                                      # noqa: F821
import os
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(HERE + '/link.json')); T = json.load(open(HERE + '/towers.json')); CTRL = (-1273, 69, 4876); CUBE = (-1274, 68, 4876); GRID = (-1273, 69, 4875)
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'LINK', *a, flush=True)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def ask(c, p, t=20): return s.ask(c, p, t) or ''
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def val(q, path):
    r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded|is not'); m = re.search(r'block data: (.*)', r); return m.group(1).strip() if m else None
def num(q, path): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else -1.0
def rsq(w, q=CTRL, more=''):
    r = ask('rsq %s %d %d %d%s' % (w, *q, more), r'RSQ (net|has|put|take|move)', 30); m = re.search(r'RSQ \w+ (\{.*\})', r); return json.loads(m.group(1)) if m else r[-200:]
def items(): h = rsq('has'); return h['items'] if isinstance(h, dict) else {}
def cmdq(t): r = ask(t, r'RSQ (put|take|move|bucket)', 20); return r.split('RSQ ')[-1].strip()[:200]
def fn(n, wait=1.0): m = s.size(); ov('function flink:' + n); s.wait(r'Executed \d+ command|Running function|Unknown function|rror', 60, m); time.sleep(wait)
def rate(n):
    a, t = num(CUBE, 'energy_containers[0].stored'), gt(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed', 900, max(0, s.size() - 100)); b, u = num(CUBE, 'energy_containers[0].stored'), gt(); return (b - a) / 2.5 / max(1, u - t)
TW = {'diesel 1': (-1096, 70, 4889), 'gasoline 2': (-1088, 70, 4889), 'diesel 3': (-1096, 70, 4899), 'gasoline 4': (-1088, 70, 4899)}; G = 'createdieselgenerators:'
def tank(q): return max(0, num(q, 'TankContent.Fluid.amount'))
def grid(): h = items(); return {k: h.get('fluid ' + G + k, 0) for k in ('diesel', 'gasoline')}
def nets(n): return n['kinds'].get('ExternalStorageNetworkNode', 0) if isinstance(n, dict) else -1
xs = [c[0] for c in J['cells'] + T['cells']]; zs = [c[2] for c in J['cells'] + T['cells']]
def load(): ov('forceload add %d %d %d %d' % (min(xs) - 1, min(zs) - 1, -1190, 4945)); ov('forceload add -1189 4880 -1060 4945'); time.sleep(8)
load(); s.cmd('lab as Tester tp Tester -1273 70 4880'); time.sleep(8); n0 = rsq('net'); say('before', n0)
fn('l_solid', 1); fn('l_machine', 3); fn('l_liquid', 3); time.sleep(8); n1 = rsq('net'); say('LINK version 3', n1)
s.cmd('lab as Tester tp Tester -1079.5 70 4890.5'); time.sleep(8); farm.type('function fuel:start'); time.sleep(6)     # noqa: F821
fn('t_machine', 4); time.sleep(6); n2 = rsq('net'); say('with the towers', n2)
C('the four towers hang on the storage', nets(n2) == nets(n1) + 4, 'External Storages %s -> %s, network parts %s' % (nets(n1), nets(n2), n2.get('kinds') if isinstance(n2, dict) else n2))
for i, (k, q) in enumerate(TW.items()): ov('data modify block %d %d %d TankContent set value {Fluid:{id:"%s",amount:%d}}' % (*q, G + k.split(' ')[0], 100000 * (i + 1)))
time.sleep(5); tk = {k: tank(q) for k, q in TW.items()}; g = grid(); say('towers', tk, 'grid', g)
C('diesel and gasoline show in the grid', abs(g['diesel'] - tk['diesel 1'] - tk['diesel 3']) < 2000 and abs(g['gasoline'] - tk['gasoline 2'] - tk['gasoline 4']) < 2000 and g['diesel'] > 300000 and g['gasoline'] > 500000, 'towers %s, grid %s' % (tk, g))
s.cmd('gamemode survival Tester', 'lab as Tester clear Tester minecraft:bucket'); ov('give Tester minecraft:bucket 2'); time.sleep(1); r = [cmdq('rsq bucket %d %d %d "%s"' % (*GRID, G + k)) for k in ('diesel', 'gasoline')]; time.sleep(1); g2 = grid(); s.cmd('gamemode creative Tester')
C('a bucket of each is filled from the grid', all('0 -> 1' in x for x in r) and g['diesel'] - g2['diesel'] == 1000 and g['gasoline'] - g2['gasoline'] == 1000, '%s; grid %s -> %s' % (r, g, g2))
r = [cmdq('rsq putf %d %d %d "%s" 5000' % (*CTRL, k)) for k in (G + 'diesel', G + 'gasoline', 'minecraft:water')]; C('nothing can be put into the towers', all('moved 0' in x for x in r), str(r))
a = {k: tank(q) for k, q in TW.items()}; r = [cmdq('rsq takef %d %d %d "%s" 60000' % (*CTRL, G + k)) for k in ('diesel', 'gasoline')]; time.sleep(2); b = {k: tank(q) for k, q in TW.items()}; C('60 buckets of each come out of the towers', all('moved 60000' in x for x in r) and sum(a.values()) - sum(b.values()) == 120000, '%s; towers %s -> %s' % (r, a, b))
k = rate(3000); C('the cube still fills', k > 0, '%+.2f FE a tick' % k)
# the dock still gets its diesel
s.cmd('lab as Tester tp Tester -1079.5 70 4890.5'); time.sleep(6); farm.type('function fuel:dock'); time.sleep(20); d = tank((-1066, 70, 4889)); C('the dock still gets diesel from the towers', d > 0, 'tank at the dock holds %.0f mB, towers %s' % (d, {k: tank(q) for k, q in TW.items()}))     # noqa: F821
s.cmd('lab as Tester tp Tester -1273 70 4880'); time.sleep(5)
# asleep and back: nobody near for 3 minutes, then at the depot without forced chunks
ov('forceload remove all'); s.cmd('lab as Tester tp Tester -1273 70 4880'); time.sleep(60); n = rsq('net'); say('player at the depot, nothing forced', n); C('player at the depot, no forced chunk: the towers are there', nets(n) == nets(n2), 'External Storages %s, grid %s' % (nets(n), grid()))
s.cmd('lab as Tester tp Tester 3000 150 3000'); time.sleep(150); s.cmd('lab as Tester tp Tester -1273 70 4880'); time.sleep(40); n = rsq('net'); C('after 2.5 minutes far away: everything is back', nets(n) == nets(n2) and grid()['diesel'] > 200000, 'External Storages %s, grid %s' % (nets(n), grid()))
load(); a = grid(); s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); time.sleep(5); farm.again('stop'); load(); s.cmd('lab as Tester tp Tester -1273 70 4880'); time.sleep(20); b = grid(); n = rsq('net')    # noqa: F821
C('after a restart the same', nets(n) == nets(n2) and abs(a['diesel'] - b['diesel']) < 3000 and abs(a['gasoline'] - b['gasoline']) < 3000, 'grid %s -> %s' % (a, b))
fn('t_undo', 4); time.sleep(4); n = rsq('net'); C('undo: only the towers\' part is gone, the tanks keep their fuel', nets(n) == nets(n1) and min(tank(q) for q in TW.values()) > 0, 'External Storages %s, towers %s' % (nets(n), {k: tank(q) for k, q in TW.items()}))
fn('l_undo1', 3); fn('l_undo2', 5); ov('forceload remove all'); time.sleep(3)
