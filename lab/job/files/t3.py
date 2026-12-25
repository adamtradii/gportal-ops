"""t3.py (farm driver): ms a tick before and after, the walk of a player to 48 parts, does the land stay awake when nobody is near, 48,000 ticks with a restart in the middle."""
import json, os, re, sys, time, traceback, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import pa
s = farm.srv; J = json.load(open(HERE + '/power.json')); PLAN = {tuple(c[:3]): J['palette'][c[3]] for c in J['cells']}; LOG = open(os.path.join(farm.r, 'log.txt'), 'a')                      # noqa: F821
def say(*a): t = ' '.join(str(q) for q in (time.strftime('%H:%M:%S', time.gmtime()),) + a); print('POWER', t, flush=True); LOG.write(t + '\n'); LOG.flush()
def C(n, ok, t): say('CHECK', {True: 'PASS', False: 'FAIL', None: 'INFO'}[ok], n, '|', t); farm.check(n, ok, t)                                       # noqa: F821
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def ask(c, p, t=30): return s.ask(c, p, t) or ''
def nbt(p, path): r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*p, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r); return m.group(1).strip() if m else None
def num(p, path): m = re.match(r'-?[\d.]+', nbt(p, path) or ''); return float(m.group(0)) if m else 0.0
CELL = (-1259, 73, 4814); batt = lambda: num(CELL, 'energy_containers[0].stored')
def cost(what, n=6000): pa.ticks(s); pa.sprint(s, n); k = pa.ticks(s); say('COST %-34s %6.2f ms a tick (%s ticks, longest %s)' % (what, k.get('mean', 0), k.get('ticks'), k.get('max'))); return k.get('mean', 0)
def part(name, f):
    try: f()
    except Exception as e: C(name, False, 'the test itself failed: %s' % e); say(traceback.format_exc()[-900:])
AREA = '-1280 4776 -1232 4911'; ov('forceload add ' + AREA); time.sleep(6); ov('gamerule doDaylightCycle false'); ov('time set 6000'); ov('weather clear 1000000'); ov('tp Tester -1270.5 69 4800.5'); time.sleep(3); base = []
def before(): cost('warming up', 3000); base.extend([cost('before the station'), cost('before the station')])
part('before', before)
farm.type('function power:start', done=r'\[Power\] (Now type /save-all|PROBLEM|STOPPED)', seconds=400)                                               # noqa: F821
def after():
    cost('warming up', 3000); a = [cost('with the station, noon') for _ in range(3)]; ov('time set 18000'); b = [cost('with the station, night')]; m = lambda v: sum(v) / len(v); C('cost', m(a) - m(base) < 1.5, 'before %s, with the station %s, at night %s: %+.2f ms a tick' % (['%.2f' % v for v in base], ['%.2f' % v for v in a], ['%.2f' % v for v in b], m(a) - m(base)))
part('after', after)
def walk():
    ov('time set 6000'); m0 = s.size(); s.cmd('gamemode survival Tester', 'effect give Tester minecraft:resistance infinite 4 true'); s.ask('pwalk', 'PWALK start', 15); e = s.wait(r'PWALK (done|FAILED)', 400, m0); l = [q[q.index('PWALK'):] for q in s.text(m0).split('\n') if 'PWALK' in q]; [say(q[:300]) for q in l]
    C('a player walks from the street to every part and touches it (no jump, no flight)', bool(e) and ' 0 bad' in e, (e or 'no answer')[-120:]); s.cmd('gamemode creative Tester'); ov('tp Tester -1270.5 69 4800.5')
part('walk', walk)
def sleepy():
    ov('gamerule doDaylightCycle true'); ov('forceload remove all'); ov('tp Tester -500 200 4200'); time.sleep(20); P = {'hall': (-1250, 70, 4810), 'way': (-1244, 80, 4839), 'wind': (-1240, 107, 4860), 'sun': (-1240, 104, 4890), 'storage': (-1273, 69, 4876), 'bamboo': (-1245, 71, 4805)}
    def awake(): return {n: 'passed' in ask('execute in minecraft:overworld if loaded %d %d %d' % q, r'Test (passed|failed)') for n, q in P.items()}
    a = awake(); g0 = pa.gametime(s); b0 = batt(); pa.sprint(s, 3000); b1 = batt(); say('nobody near, 20 seconds:', a, 'battery', b0, b1)
    res = [(round((pa.gametime(s) - g0) / 1200, 1), awake())]
    for i in range(5): pa.sprint(s, 6000); res.append((round((pa.gametime(s) - g0) / 1200, 1), awake()))
    for q in res: say('nobody near for %.1f minutes: loaded' % q[0], q[1])
    C('does the land stay awake with nobody near', None, 'after 20 s %s; %s' % (a, res)); ov('forceload add ' + AREA); ov('tp Tester -1270.5 69 4800.5'); time.sleep(6)
part('nobody near', sleepy)
def long():
    def row(t): L = pa.look(s, os.path.join(farm.r, 'dump-%s.json' % t), (-1265, 66, 4782), (-1239, 84, 4830)); return dict(battery=round(batt() / 8e7, 2), bin=dict(L.items((-1245, 69, 4802))), drawer=(L.R.get((-1250, 69, 4805)) or '')[10:24], tank=L.amounts((-1250, 70, 4810)), lamps=sum(L.prop((-1264, 70, z), 'lit') == 'true' for z in range(4801, 4816)))          # noqa: F821
    say('start', row('long0'))
    for i in range(3): pa.sprint(s, 8000); say('ticks', 8000 * (i + 1), row('long%d' % (i + 1)))
    s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 400)); time.sleep(2); farm.again('stop'); ov('forceload add ' + AREA); time.sleep(12); ov('tp Tester -1270.5 69 4800.5'); time.sleep(5)                                                       # noqa: F821
    for i in range(3): pa.sprint(s, 8000); say('after the restart, ticks', 8000 * (i + 1), row('long%d' % (i + 4)))
    e = pa.ents(s, os.path.join(farm.r, 'ents.txt'), (-1264, 69, 4783), (-1241, 84, 4828)); k = collections.Counter(q[0] for q in e); C('nothing piles up on the floor', k.get('minecraft:item', 0) < 150, 'in the hall: %s' % dict(k))                                                                    # noqa: F821
part('long', long)
ov('gamerule doWeatherCycle true'); ov('forceload remove all'); time.sleep(3)
