"""oil_ops1.py: driver for the farm (all mods): the FINISHED oil station (decorations/oil/oil_station, set by oil_pack.zip at place 1, turned by 180 degrees) with its pump house, both pipelines and the real towers.
Does it start by itself, what flows, big levers, the reserve, towers full, flares, clean stop, power cut, nobody near, tick time."""
import re, time
s = farm.srv; A = 'TankContent.Fluid.amount'; C = farm.check             # noqa: F821
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=10): return s.ask(c, p, t)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def w(x, y, z): return [-1101-x, 69+y, 4740-z]
def val(q, path):
    r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else ('asleep' if 'not loaded' in (r or '') else None)
def num(q, path=A): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def ctl(x, y, z, n=3): a, b = w(x, y, z), w(x+n-1, y, z+n-1); return [min(a[0], b[0]), a[1], min(a[2], b[2])]
TW = {'T1': (-1096, 70, 4889), 'T2': (-1088, 70, 4889), 'T3': (-1096, 70, 4899), 'T4': (-1088, 70, 4899)}
AT = {'crude': ctl(13, 2, 13), 'L2': ctl(13, 3, 13), 'L3': ctl(13, 4, 13), 'D': ctl(19, 1, 13), 'G': ctl(19, 1, 19), 'own': ctl(9, 3, 18, 2), 'engine': w(9, 1, 18), 'sD': w(22, 1, 9), 'sG': w(15, 1, 9), 'hD': w(20, -1, 9), 'hG': w(17, -1, 9),
      'oD': w(22, 1, 7), 'oG': w(15, 1, 7), 'fD': w(22, 15, 17), 'fG': w(21, 15, 17), **TW}
def state():
    r = {'t': gt(), 'hole': num(w(11, 2, 15), 'Tanks[0].'+A)}
    for n, q in AT.items(): r[n] = num(q)
    r['rpm'] = num(w(9, 1, 17), 'Speed'); r['p1D'] = num(w(21, 2, 11), 'Speed'); r['p2D'] = num(w(21, 1, 9), 'Speed'); r['p2G'] = num(w(16, 1, 9), 'Speed'); return r
def short(b): return ' '.join('%s=%g' % (k, v) for k, v in b.items() if k != 't')
def flow(sec, what):
    a = state(); time.sleep(sec); b = state(); n = max(1, b['t']-a['t']); d = {k: (b[k]-a[k])/n for k in a if k != 't'}
    d['made D'] = sum(d[k] for k in ('L2', 'D', 'own', 'sD', 'hD', 'oD', 'T1', 'T3')); d['made G'] = sum(d[k] for k in ('L3', 'G', 'sG', 'hG', 'oG', 'T2', 'T4'))
    say(what, '| %d ticks | mB a tick: to the towers diesel %+.1f gasoline %+.1f, made diesel %.1f gasoline %.1f' % (n, d['T1']+d['T3'], d['T2']+d['T4'], d['made D'], d['made G']), '|', short(b)); return d, b
def tick(sec, n=3):
    farm.ticks(); out = []                                               # noqa: F821
    for _ in range(n): time.sleep(sec); out.append(farm.ticks().get('mean_ms', 0))         # noqa: F821
    return sorted(out)[len(out)//2], out
def here(x=-1106, y=80, z=4812): ov('tp Tester %d %d %d' % (x, y, z)); s.cmd('gamemode creative Tester', 'effect give Tester minecraft:slow_falling infinite 0 true'); s.cmd('lab as Tester setblock ~ ~-1 ~ minecraft:glass')
def setm(q, v): return ask('execute in minecraft:overworld run data modify block %d %d %d %s set value %s' % (*q, A, v), 'Modified|Nothing|not|rror')
def sprint(n): m = s.size(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed|not sprinting', 500, m)
def save(): m = s.size(); s.cmd('save-all flush'); s.wait('Saved the game', 200, m); time.sleep(6)
def log(): return [l.split(']: ')[-1][:160] for l in s.text().split('\n') if '[Oil] pumpjack' in l]
def lever(x, on): ov('setblock %d %d %d minecraft:lever[face=wall,facing=south,powered=%s]' % (*w(x, 2, 7), 'false' if on else 'true'))

here(); time.sleep(20); b = state(); say('after oil:start', short(b), log())
C('the pumpjack starts by itself after oil:start', any('runs' in l for l in log()), str(log())); C('the engine turns', b['rpm'] != 0, 'speed %g, own tank %d mB' % (b['rpm'], b['own']))
d, b = flow(60, 'first minutes'); C('crude becomes diesel and gasoline', d['made D'] > 10 and d['made G'] > 10, 'made %.1f and %.1f mB a tick' % (d['made D'], d['made G']))
for i in range(12):
    if b['T1']+b['T3'] > 500 and b['T2']+b['T4'] > 500: break
    time.sleep(25); b = state(); say('waiting for the first diesel at the towers:', {k: b[k] for k in ('own', 'D', 'G', 'sD', 'hD', 'p1D', 'T1', 'T2', 'T3', 'T4')})
low = 1e9
for i in range(12): b = state(); low = min(low, b['D']); time.sleep(4)
d, b = flow(70, 'everything runs'); C('both fuels reach the towers', d['T1']+d['T3'] > 5 and d['T2']+d['T4'] > 5, 'diesel %.1f, gasoline %.1f mB a tick; towers %s' % (d['T1']+d['T3'], d['T2']+d['T4'], [b[k] for k in TW]))
C('the reserve of diesel stays', low > 28000 and b['engine'] > 900, 'lowest in the big tank %d mB, own tank of the engine %d, in the engine %d' % (low, b['own'], b['engine']))
withit, x = tick(25); say('with station and pipelines, player near: %.2f ms' % withit, x); say('power:', val(w(9, 1, 17), 'Network'))
setm(AT['D'], 200000); setm(AT['G'], 200000); time.sleep(3); d, b = flow(30, 'much in both tanks'); say('one pump at %g turns gives diesel %.1f, gasoline %.1f' % (abs(b['p2D']), d['T1']+d['T3'], d['T2']+d['T4']))
lever(17, False); lever(20, False); time.sleep(6); d, b = flow(30, 'both big levers down'); C('levers down stop the pipelines', b['p2D'] == 0 and b['p2G'] == 0 and abs(d['T1']+d['T3']) < 1.5 and abs(d['T2']+d['T4']) < 1.5, 'pumps %g %g, towers %.1f %.1f' % (b['p2D'], b['p2G'], d['T1']+d['T3'], d['T2']+d['T4']))
lever(17, True); lever(20, True); time.sleep(6); d, b = flow(30, 'levers up again'); C('levers up: it flows again', d['T1']+d['T3'] > 5 and d['T2']+d['T4'] > 5, 'diesel %.1f, gasoline %.1f' % (d['T1']+d['T3'], d['T2']+d['T4']))
for how in ('stop', 'crash'):
    save(); farm.again(how); here(); time.sleep(40); d, b = flow(50, 'after a '+how)          # noqa: F821
    C('after a %s everything goes on by itself' % how, b['rpm'] != 0 and d['made G'] > 10 and d['T2']+d['T4'] > 5, 'made %.1f and %.1f, to the towers %.1f and %.1f' % (d['made D'], d['made G'], d['T1']+d['T3'], d['T2']+d['T4']))
# towers full
for q in TW.values(): setm(q, 431000)
setm(AT['D'], 300000); setm(AT['G'], 380000); t0 = gt()
for i in range(8): sprint(6000); b = state(); say('towers full, %d ticks later:' % (b['t']-t0), short(b), '| in one pipe block', num((-1119, 67, 4800), 'fluid.amount'), num((-1119, 65, 4800), 'fluid.amount'))
C('towers and tanks full: the plant lives', b['engine'] > 900 and b['rpm'] != 0 and b['own'] > 40000, short(b))
setm(TW['T1'], 100000); setm(TW['T2'], 100000); time.sleep(45); b2 = state(); d, b = flow(40, 'a truck took fuel, it goes on')
C('after somebody took fuel everything goes on', b['T1'] > 100000 and b['T2'] > 100000, short(b))
# nobody near
for q in TW.values(): setm(q, 50000)
setm(AT['D'], 100000); setm(AT['G'], 100000); time.sleep(15)
def away(name, x, y, z, sec=60):
    a = state(); here(x, y, z); time.sleep(sec); aw = {k: val(q, 'id') for k, q in (('station', AT['engine']), ('pipe in the middle', (-1119, 67, 4800)), ('tower 1', TW['T1']))}; here(); time.sleep(1.5); b = state(); n = b['t']-a['t']; time.sleep(12)
    say(name, '| %d ticks | awake there: %s | in the station: G %+.1f D %+.1f mB a tick, at the towers gasoline %+.1f diesel %+.1f' % (n, {k: ('no' if v in ('asleep', None) else 'yes') for k, v in aw.items()}, (b['G']-a['G'])/n, (b['D']-a['D'])/n, (b['T2']+b['T4']-a['T2']-a['T4'])/n, (b['T1']+b['T3']-a['T1']-a['T3'])/n))
for n, p in {'nobody near (400 blocks west)': (-1519, 110, 4641), 'player at the headquarters': (-1184, 90, 4904), 'player at the towers': (-1091, 90, 4905), 'player at the south gate': (-1068, 90, 5040)}.items(): away(n, *p)
here(-1519, 110, 4641); time.sleep(30); f0, x = tick(20); say('nobody near: %.2f ms' % f0, x); m = s.size(); ov('forceload query'); time.sleep(2); say([l[-300:] for l in s.text(m).split('\n') if 'orce' in l][:2])
C('tick time', None, 'player near the station %.2f ms, nobody near %.2f ms' % (withit, f0)); here(); time.sleep(4)
