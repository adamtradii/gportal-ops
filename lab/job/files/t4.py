"""t4.py (farm driver): the factory stands (typed before). Types the start of the station itself; then: the owner's cube fed by LINK's heat generators and by my battery together (nothing flows back, side settings stay), a missing block comes back, a player walks to 48 parts."""
import json, os, re, sys, time, traceback, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import pa
s = farm.srv; J = json.load(open(HERE + '/power.json')); PLAN = {tuple(c[:3]): J['palette'][c[3]] for c in J['cells']}; LOG = open(os.path.join(farm.r, 'log.txt'), 'a')                      # noqa: F821
def say(*a): t = ' '.join(str(q) for q in (time.strftime('%H:%M:%S', time.gmtime()),) + a); print('POWER', t, flush=True); LOG.write(t + '\n'); LOG.flush()
def C(n, ok, t): say('CHECK', {True: 'PASS', False: 'FAIL', None: 'INFO'}[ok], n, '|', t); farm.check(n, ok, t)                                       # noqa: F821
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def ask(c, p, t=30): return s.ask(c, p, t) or ''
def rsq(w, more='', q='-1273 69 4876'):
    r = ask('rsq %s %s%s' % (w, q, more), r'RSQ (net|has|put|take|move)', 40); m = re.search(r'RSQ \w+ (\{.*\})', r); return json.loads(m.group(1)) if m else r[-300:]
def nbt(p, path): r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*p, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r); return m.group(1).strip() if m else None
def num(p, path): m = re.match(r'-?[\d.]+', nbt(p, path) or ''); return float(m.group(0)) if m else 0.0
CELL, CUBE = (-1259, 73, 4814), (-1274, 68, 4876)
batt = lambda: num(CELL, 'energy_containers[0].stored'); cube = lambda: num(CUBE, 'energy_containers[0].stored')
HALL = ((-1265, 66, 4782), (-1239, 84, 4830))
def look(tag, keep=True):
    f = os.path.join(farm.r, 'dump-%s.json' % tag); L = pa.look(s, f, *HALL); keep or os.remove(f); return L                                        # noqa: F821
def slope(n, what):
    """FE a tick into the battery over n ticks"""
    pa.ticks(s); a, t = batt(), pa.gametime(s); pa.sprint(s, n); b, u = batt(), pa.gametime(s); k = pa.ticks(s); v = (b - a) / 2.5 / max(1, u - t); say('SLOPE %-46s %+9.1f FE a tick (%d ticks, battery %.1f -> %.1f %%, %.2f ms a tick, longest %s)' % (what, v, u - t, a / 8e7, b / 8e7, k.get('mean', 0), k.get('max'))); return v
def charge(q): ov('setblock %d %d %d minecraft:air' % CELL); time.sleep(.6); ov('setblock %d %d %d mekanism:basic_induction_cell{energy_containers:[{container:0b,stored:%dL}]}' % (*CELL, int(8e9 * q))); time.sleep(2)
def lever(p): r = ask('lab use Tester %d %d %d' % p, r'LAB .*uses|failed', 20); time.sleep(.5); return re.sub(r'.*LAB ', '', r)[-170:]
GAS, MAIN = (-1251, 72, 4811), (-1257, 71, 4809)
def part(name, f):
    try: f()
    except Exception as e: C(name, False, 'the test itself failed: %s' % e); say(traceback.format_exc()[-900:])
def lamps(L): return sum(L.prop((-1264, 70, z), 'lit') == 'true' for z in range(4801, 4816))
HEAT = [(x, 59, 4872) for x in (-1277, -1275, -1273, -1271, -1269, -1267)]; IN = (-1255, 73, 4814)
def cfg(): return re.sub(r'\s', '', nbt(CUBE, 'component_config') or '?'), nbt(CUBE, 'component_security.owner'), nbt(CUBE, 'control_type')
def setcube(v): ov('data modify block %d %d %d energy_containers[0].stored set value %dL' % (*CUBE, v)); time.sleep(1)
def run(n): pa.sprint(s, n)
ov('forceload add -1280 4776 -1232 4911'); time.sleep(6); s.cmd('gamemode creative Tester'); ov('tp Tester -1270.5 69 4800.5'); time.sleep(3); mem = {}
def before():
    mem['cfg'] = cfg(); setcube(100000000); a, t = cube(), pa.gametime(s); run(2000); b, u = cube(), pa.gametime(s); mem['heat'] = (b - a) / 2.5 / (u - t); say('side settings of the cube', mem['cfg']); C('LINK alone, before the station', b > a, 'the cube gets %+.1f FE a tick net from the six heat generators (after what the storage uses)' % mem['heat'])
part('before', before)
farm.type('function power:start', done=r'\[Power\] (Now type /save-all|PROBLEM|STOPPED)', seconds=400)                                               # noqa: F821
def both():
    c = cfg(); C('the side settings of the cube stay as the owner has them', c == mem['cfg'], '%s -> %s' % (mem['cfg'], c)); L = pa.look(s, os.path.join(farm.r, 'dump-join.json'), (-1280, 58, 4870), (-1262, 70, 4880)); n = rsq('net')                                                      # noqa: F821
    say('storage net', {q: n.get(q) for q in ('stored', 'capacity', 'usage', 'off')} if isinstance(n, dict) else n)
    charge(.5); setcube(100000000); x0 = batt(); r = []
    for i in range(4): run(200); r.append((round(cube() / 1e6, 1), round(batt() / 1e6, 1)))
    C('both together fill the cube', r[-1][0] > 250, 'every 200 ticks: MJ in the cube (256 = full), MJ in my battery: %s' % r)
    # nothing may flow back: my battery empty, its supply cut off, the cube and the heat generators full
    setcube(256000000); ov('setblock %d %d %d minecraft:air' % IN); time.sleep(1); charge(0); r = []
    for i in range(4): run(1000); r.append((round(cube() / 1e6, 2), batt(), [round(num(h, 'energy_containers[0].stored')) for h in HEAT]))
    C('nothing flows back into my battery', all(q[1] == 0 for q in r), 'battery at 0 and its supply cut: every 1000 ticks MJ in the cube, J in my battery, J in the six heat generators: %s' % r); C('the cube stays full without my station', r[-1][0] > 255, '%.2f MJ' % r[-1][0])
    a, t = 100000000, pa.gametime(s); setcube(a); run(2000); b, u = cube(), pa.gametime(s); C('my battery is empty: LINK alone still fills the cube', b > a, '%+.1f FE a tick (before the station %+.1f)' % ((b - a) / 2.5 / (u - t), mem['heat'])); charge(.3)
part('both', both)
def mend():
    farm.type('function power:start', done=r'\[Power\] (All is there|Done\. The power station is whole|PROBLEM|STOPPED)', seconds=200); r = ask('execute in minecraft:overworld if block %d %d %d mekanism:ultimate_universal_cable' % IN, r'Test (passed|failed)'); C('a missing block comes back when the line is typed again', 'passed' in r, r[-60:])                       # noqa: F821
part('mend', mend)
def walk():
    ov('time set 6000'); m0 = s.size(); s.cmd('gamemode survival Tester', 'effect give Tester minecraft:resistance infinite 4 true'); s.ask('pwalk', 'PWALK start', 15); e = s.wait(r'PWALK (done|FAILED)', 400, m0); l = [q[q.index('PWALK'):] for q in s.text(m0).split('\n') if 'PWALK' in q]; [say(q[:300]) for q in l]
    C('a player walks from the street to every part and touches it (no jump, no flight)', bool(e) and ' 0 bad' in e, (e or 'no answer')[-120:]); s.cmd('gamemode creative Tester'); ov('tp Tester -1270.5 69 4800.5')
part('walk', walk)
ov('gamerule doWeatherCycle true'); ov('forceload remove all'); time.sleep(3)
