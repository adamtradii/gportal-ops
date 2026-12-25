"""link2.py: driver for the farm: QA 15 (biodiesel of the hall tank in the owner's grid, take only, engines first) and what the heat generators really give. Version 2 of the LINK piece + the factory."""
import re, time, json
s = farm.srv; C = farm.check                                                                      # noqa: F821
import os
HERE = os.path.dirname(os.path.abspath(__file__)); J = json.load(open(HERE + '/link.json')); CTRL = (-1273, 69, 4876); CUBE = (-1274, 68, 4876)
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'LINK', *a, flush=True)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def ask(c, p, t=20): return s.ask(c, p, t) or ''
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def val(q, path):
    r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded|is not'); m = re.search(r'block data: (.*)', r); return m.group(1).strip() if m else None
def num(q, path): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else -1.0
def cube(): return num(CUBE, 'energy_containers[0].stored')
def rsq(w, q=CTRL, more=''):
    r = ask('rsq %s %d %d %d%s' % (w, *q, more), r'RSQ (net|has|put|take|move)', 30); m = re.search(r'RSQ \w+ (\{.*\})', r)
    return json.loads(m.group(1)) if m else r[-200:]
def sprint(n): m = s.size(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed|not sprinting', 900, m)
def fn(n, wait=1.0): m = s.size(); ov('function flink:' + n); l = s.wait(r'Executed \d+ command|Running function|Unknown function|rror', 60, m); time.sleep(wait); return l
def rate(sec, what, spr=0):
    a, t = cube(), gt()
    if spr: sprint(spr)
    else: time.sleep(sec)
    b, u = cube(), gt(); k = (b - a) / 2.5 / max(1, u - t); say('%s: cube %.0f -> %.0f J in %d ticks = %+.2f FE a tick' % (what, a, b, u - t, k)); return k
BOX = [min(c[0] for c in J['cells']) - 1, min(c[2] for c in J['cells']) - 1, -1188, 4945]
def load(): ov('forceload add %d %d %d %d' % tuple(BOX)); time.sleep(6)
GENS = [c[:3] for c in J['cells'] if 'heat_generator' in J['palette'][c[3]]['state']]

HALL, ENG, GRID, FL = (-1208, 44, 4927), (-1244, 44, 4923), (-1273, 69, 4875), 'createdieselgenerators:biodiesel'
def tank(q): return num(q, 'TankContent.Fluid.amount')
def ctl(q):
    """the block of a Create tank that holds the liquid"""
    r = val(q, 'Controller') or ''; m = re.findall(r'-?\d+', r.replace('I;', '')); return tuple(int(v) for v in m[:3]) if len(m) >= 3 else q
def fl():
    h = rsq('has'); return (h['items'].get('fluid ' + FL, 0) if isinstance(h, dict) else -1)
def cmdq(t): r = ask(t, r'RSQ (put|take|move|bucket)', 20); return r.split('RSQ ')[-1].strip()[:200]
ov('gamerule doDaylightCycle true'); load(); s.cmd('lab as Tester tp Tester -1245 70 4921'); time.sleep(8); n0 = rsq('net'); say('before', n0)
if not isinstance(n0, dict): C('the probe answers', False, str(n0)); raise SystemExit(0)
k0 = rate(0, 'today, nothing of ours', 2000)
for f, w in (('f_dig', 2), ('f_solid', 2), ('f_loose', 1), ('f_machine', 3), ('f_small', 2), ('l_solid', 1), ('l_machine', 3), ('f_liquid', 5), ('l_liquid', 3), ('f_plant', 1), ('f_engine', 6)): fn(f, w)
s.cmd('gamemode creative Tester', 'lab as Tester tp Tester -1213 45 4932'); time.sleep(10); n = rsq('net'); say('built', n)
C('one network, everything awake', isinstance(n, dict) and len(n['importers']) == 11 and len(n['detectors']) == len(J['limits']), 'usage %s FE a tick, parts %s, asleep %s' % (n.get('usage'), n.get('kinds'), n.get('off')))
h, e = ctl(HALL), ctl(ENG); say('hall tank', h, tank(h), 'engine tank', e, tank(e))
# ---- generators
for g in GENS: say('generator', g, val(g, 'energy_containers'), (val(g, 'heat_capacitors') or '')[:160])
sprint(4000); g0 = [num(g, 'energy_containers[0].stored') for g in GENS]
k = rate(0, 'everything of ours on the network', 6000); u = rsq('net').get('usage', 0); C('small power source', k > 0, 'cube %+.2f FE a tick, the network uses %s: so the four generators give %.1f FE a tick together' % (k, u, k + u))
# ---- biodiesel in the grid
def setm(q, mb): ov('data modify block %d %d %d TankContent set value {Fluid:{id:"%s",amount:%d}}' % (*q, FL, mb)); time.sleep(2)
say('hall tank as built', tank(h), 'in the grid', fl()); setm(h, 30000); sprint(100); a = fl(); setm(h, 200000); sprint(100); b = fl()
C('QA 15 biodiesel shows in the grid', a == 0 and abs(b - 200000) < 3000, 'hall tank 30 buckets: grid shows %s mB (kept for the engines); 200 buckets: grid shows %s mB' % (a, b))
s.cmd('gamemode survival Tester', 'lab as Tester clear Tester minecraft:bucket'); ov('give Tester minecraft:bucket 2'); time.sleep(1); t0 = tank(h); r = cmdq('rsq bucket %d %d %d "%s"' % (*GRID, FL)); time.sleep(1); t1 = tank(h)
C('QA 15 a bucket is filled from the grid', '0 -> 1' in r and -1100 < t1 - t0 < -900 + 60, '%s; hall tank %.0f -> %.0f mB' % (r, t0, t1)); s.cmd('gamemode creative Tester')
r1 = cmdq('rsq putf %d %d %d "%s" 5000' % (*CTRL, FL)); r2 = cmdq('rsq putf %d %d %d "minecraft:water" 5000' % CTRL); say(r1, '|', r2)
ov('setblock -1278 62 4902 refinedstorage:4096b_fluid_storage_block'); time.sleep(3); t0 = tank(h); r3 = cmdq('rsq putf %d %d %d "%s" 7000' % (*CTRL, FL)); r4 = cmdq('rsq putf %d %d %d "minecraft:water" 7000' % CTRL); time.sleep(1); t1 = tank(h)
C('QA 15 nothing can be put into the tank', 'moved 0' in r1 and 'moved 0' in r2 and 'moved 7000' in r3 and 'moved 7000' in r4 and abs(t1 - t0) < 300, 'without a liquid disk: %s, %s; with one it goes into the disk: %s, %s; hall tank %.0f -> %.0f' % (r1, r2, r3, r4, t0, t1))
cmdq('rsq takef %d %d %d "%s" 7000' % (*CTRL, FL))
ov('setblock -1278 62 4902 minecraft:stone'); time.sleep(2)
# ---- the engines come first: the grid empties the hall tank as fast as it can while the plant and the engines run
fac = json.load(open(HERE + '/factory.json')); LEV = {l['starts'].split(' ')[0]: l['at'] for l in fac['levers']}
def pull(n): return ask('lab use Tester %d %d %d' % tuple(LEV[n]), r'LAB .*uses|failed', 10).split('LAB ')[-1][:120]
for k_ in ('farm', 'biodiesel', 'bone', 'food', 'iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass'): say('lever', k_, pull(k_))
e0 = tank(e); t = gt(); row = []
for i in range(24):
    cmdq('rsq takef %d %d %d "%s" 2000000' % (*CTRL, FL)); sprint(500); row.append((round(tank(h) / 1000, 1), round(tank(e) / 1000, 1)))
say('drained as fast as possible, %d ticks: hall tank, engine tank in buckets' % (gt() - t), row)
C('QA 15 engines first', row[-1][1] > e0 / 1000 - 3 and min(q[0] for q in row) > 30, 'hall tank lowest %.1f buckets, engine tank %.1f -> %.1f buckets in %d ticks' % (min(q[0] for q in row), e0 / 1000, row[-1][1], gt() - t))
a = tank(h); sprint(6000); b = tank(h); C('QA 15 the tank fills again', b > a, 'hall tank %.0f -> %.0f mB in 6000 ticks, engine tank %.0f' % (a, b, tank(e)))
setm(h, 150000); s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); time.sleep(5)
farm.again('stop'); load(); s.cmd('lab as Tester tp Tester -1245 70 4921'); time.sleep(20); a, b = tank(h), fl()          # noqa: F821
C('QA 15 after a restart', b > 140000, 'hall tank %.0f mB, the grid shows %s mB' % (a, b)); t0 = tank(h); r = cmdq('rsq takef %d %d %d "%s" 10000' % (*CTRL, FL)); time.sleep(1); C('QA 15 after a restart 10 buckets come out', 'moved 10000' in r, '%s; hall tank %.0f -> %.0f' % (r, t0, tank(h)))
k = rate(0, 'after the restart', 3000); C('after the restart the cube fills', k > 0, '%+.2f FE a tick' % k)
ov('forceload remove all'); time.sleep(3)
