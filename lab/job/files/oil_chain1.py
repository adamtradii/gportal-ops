"""oil_chain1.py: driver for the farm (all mods, finished base): the whole chain at place 1. Station with pump house (turned by 180 degrees), Create pumps driven by the station's own engine, head tank, Mekanism pipe
two and four blocks under the ground to the real tanks of the white towers (fuel_pack.zip). Questions: does it flow, lever, reserve, towers full, power cut, restart, nobody near, cost."""
import re, time
s = farm.srv                                                             # noqa: F821
A, O, RM = 'TankContent.Fluid.amount', (-1111, 70, 4732), 'R180'
MEK = 'mekanism:basic_mechanical_pipe'
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=10): return s.ask(c, p, t)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def at(q): return [O[0]-q[0], O[1]+q[1], O[2]-q[2]]
def val(q, path):
    r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else ('asleep' if 'not loaded' in (r or '') else None)
def num(q, path): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def ctl(l, w=3): g = [at((l[0]+i, l[1], l[2]+j)) for i in (0, w-1) for j in (0, w-1)]; return [min(q[0] for q in g), g[0][1], min(q[2] for q in g)]
TW = {'T1': (-1096, 70, 4889), 'T2': (-1088, 70, 4889), 'T3': (-1096, 70, 4899), 'T4': (-1088, 70, 4899)}
def state():
    r = {'t': gt(), 'hole': num(at((0, 0, 4)), 'Tanks[0].'+A)}
    for n, l in (('crude', (0, 0, 6)), ('L2', (0, 1, 6)), ('L3', (0, 2, 6)), ('D', (4, 0, 0)), ('G', (4, 0, 4))): r[n] = num(ctl(l), A)
    for n, l in (('HD', (8, 1, 0)), ('HG', (8, 1, 6)), ('engine', (0, 0, -6)), ('flare', (5, 7, 8))): r[n] = num(at(l), A)
    r['rpm'] = num(at((0, 0, -5)), 'Speed'); r['P6'] = num(at((8, 1, 1)), 'Speed'); r['P7'] = num(at((8, 1, 5)), 'Speed')
    for n, q in TW.items(): r[n] = num(q, A)
    return r
def flow(sec, what):
    a = state(); time.sleep(sec); b = state(); n = max(1, b['t']-a['t']); d = {k: (b[k]-a[k])/n for k in a if k not in ('t', 'rpm', 'P6', 'P7')}
    say(what, '| %d ticks | mB a tick: towers diesel %+.1f, gasoline %+.1f; station D %+.1f G %+.1f, head tanks %+.1f %+.1f' % (n, d['T1']+d['T3'], d['T2']+d['T4'], d['D'], d['G'], d['HD'], d['HG']), '| now', ' '.join('%s=%g' % (k, v) for k, v in b.items() if k != 't'))
    return d, b
def tick(sec, n=3):
    farm.ticks(); out = []                                               # noqa: F821
    for _ in range(n): time.sleep(sec); k = farm.ticks(); out.append(k.get('mean_ms', 0))         # noqa: F821
    return sorted(out)[len(out)//2], out
def here(x=-1106, y=80, z=4812): ov('tp Tester %d %d %d' % (x, y, z)); s.cmd('gamemode creative Tester', 'effect give Tester minecraft:slow_falling infinite 0 true'); s.cmd('lab as Tester setblock ~ ~-1 ~ minecraft:glass')
def setm(q, path, v): return ask('execute in minecraft:overworld run data modify block %d %d %d %s set value %s' % (*q, path, v), 'Modified|Nothing|not|rror')
def sprint(n): m = s.size(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed|not sprinting', 400, m)
def log(): return [l.split(']: ')[-1][:160] for l in s.text().split('\n') if '[Oil]' in l]
C = farm.check                                                           # noqa: F821

here(); time.sleep(45); base, x = tick(25); say('without the station: %.2f ms' % base, x)
# ---- the lot: meadow away, flat ground at y 69
ov('fill -1124 70 4717 -1101 85 4740 minecraft:air'); ov('fill -1124 68 4717 -1101 69 4740 minecraft:smooth_stone'); time.sleep(3)
m = s.size(); farm.ticks(); r = ask('structurize paste %d %d %d "US Military Base" "decorations.oiltest.s4t" %s true Tester' % (*O, RM), 'uccess|FAIL|no such|rror|ncorrect', 60); time.sleep(6)          # noqa: F821
say('paste', (r or 'no answer')[-60:], farm.ticks())          # noqa: F821
RUN = {'diesel': [((-1119, 67, 4732), (-1119, 67, 4880)), ((-1118, 67, 4880), (-1100, 67, 4880)), ((-1100, 67, 4881), (-1100, 67, 4891)), ((-1100, 68, 4891), (-1096, 68, 4891)), ((-1096, 69, 4891), (-1096, 69, 4891)), ((-1100, 68, 4892), (-1100, 68, 4901)), ((-1099, 68, 4901), (-1096, 68, 4901)), ((-1096, 69, 4901), (-1096, 69, 4901))],
       'gasoline': [((-1119, 67, 4726), (-1119, 65, 4726)), ((-1119, 65, 4727), (-1119, 65, 4880)), ((-1118, 65, 4880), (-1087, 65, 4880)), ((-1087, 65, 4881), (-1087, 65, 4891)), ((-1087, 66, 4891), (-1087, 69, 4891)), ((-1087, 65, 4892), (-1087, 65, 4899)), ((-1087, 66, 4899), (-1087, 69, 4899))]}
n = 0
for k, v in RUN.items():
    for a, b in v: ov('fill %d %d %d %d %d %d %s' % (*a, *b, MEK)); n += sum(abs(a[i]-b[i]) for i in range(3))+1
time.sleep(20); say('pipes laid:', n, 'blocks; the script says', log())
C('a station turned by 180 degrees starts by itself', any('runs' in l for l in log()), str(log()))
time.sleep(30); d, b = flow(60, 'first minutes')
for i in range(8):
    if b['D'] > 41000 or b['T1']+b['T3'] > 0: break
    time.sleep(25); b = state(); say('waiting for the reserve', {k: b[k] for k in ('D', 'G', 'P6', 'HD', 'T1', 'T3', 'engine')})
low = 1e9; seen = []
for i in range(14): b = state(); low = min(low, b['D']); seen.append((round(b['D']/1000), 1 if b['P6'] else 0)); time.sleep(4)
say('diesel tank (buckets) and pump on/off:', seen)
d, b = flow(80, 'the chain runs')
C('diesel and gasoline reach the towers', d['T1']+d['T3'] > 5 and d['T2']+d['T4'] > 5, 'mB a tick: diesel %.1f, gasoline %.1f; T1..T4 %s' % (d['T1']+d['T3'], d['T2']+d['T4'], [b[k] for k in TW]))
C('the reserve stays', low > 21000, 'lowest diesel in the station %d mB with the switch at 24000 / 40000; engine %d of 1000' % (low, b['engine']))
withit, x = tick(25); say('with the station and both pipelines: %.2f ms' % withit, x)
# ---- the levers
for z in (2, 4): q = at((9, 0, z)); ov('setblock %d %d %d minecraft:lever[face=wall,facing=west,powered=true]' % tuple(q))
time.sleep(4); setm(ctl((4, 0, 0)), A, 120000); d, b = flow(30, 'both levers on OFF')
C('the levers stop the pumps', b['P6'] == 0 and b['P7'] == 0 and abs(d['T1']+d['T3']) < 1 and abs(d['T2']+d['T4']) < 1, 'pump speed %g %g, towers %.1f %.1f' % (b['P6'], b['P7'], d['T1']+d['T3'], d['T2']+d['T4']))
for z in (2, 4): q = at((9, 0, z)); ov('setblock %d %d %d minecraft:lever[face=wall,facing=west,powered=false]' % tuple(q))
time.sleep(4); d, b = flow(30, 'levers on ON again, much in the tank')
C('full speed of one pump', d['T1']+d['T3'] > 30, 'diesel %.1f mB a tick at %g turns' % (d['T1']+d['T3'], abs(b['P6'])))
# ---- stop and power cut
s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size()-300)); time.sleep(8)
for how in ('stop', 'crash'):
    farm.again(how); here(); time.sleep(40); d, b = flow(50, 'after a '+how)          # noqa: F821
    C('after a %s everything goes on by itself' % how, b['rpm'] != 0 and d['T2']+d['T4'] > 5, 'gasoline to the towers %.1f, diesel %.1f mB a tick' % (d['T2']+d['T4'], d['T1']+d['T3']))
    s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size()-300)); time.sleep(8)
# ---- towers full
for q in TW.values(): setm(q, A, 431000)
setm(ctl((4, 0, 0)), A, 270000); setm(ctl((4, 0, 4)), A, 250000)
t0 = gt()
for i in range(7): sprint(6000); b = state(); say('towers full, after %d ticks:' % (b['t']-t0), {k: b[k] for k in ('T1', 'T2', 'T3', 'T4', 'HD', 'HG', 'D', 'G', 'L2', 'L3', 'crude', 'flare', 'engine', 'rpm', 'P6', 'P7')}, 'in one pipe block', num((-1119, 67, 4800), 'fluid.amount'), num((-1119, 65, 4800), 'fluid.amount'))
C('towers full: engine alive, nothing overflows', b['engine'] > 900 and b['rpm'] != 0, str({k: b[k] for k in ('D', 'G', 'L2', 'L3', 'engine', 'rpm')}))
setm(TW['T1'], A, 100000); setm(TW['T2'], A, 100000); time.sleep(3); b0 = state(); time.sleep(40); b = state()
say('a truck took fuel out of towers 1 and 2:', {k: (b0[k], b[k]) for k in ('T1', 'T2', 'HD', 'HG', 'D', 'G', 'L2', 'L3')}); d, b = flow(40, 'and it goes on')
C('after somebody took fuel it goes on by itself', b['T1'] > 100000 and b['T2'] > 100000 and b['rpm'] != 0, str({k: b[k] for k in TW}))
# ---- nobody near / at the headquarters / at the towers / nobody online
def away(name, x, y, z, sec=60):
    a = state(); here(x, y, z); time.sleep(20); g = gt(); aw = {k: val(q, 'id') for k, q in (('station', at((0, 0, -6))), ('pipe', (-1119, 67, 4800)), ('tower 1', TW['T1']))}; h0 = num(at((0, 0, -6)), A); time.sleep(sec); t = gt()-g
    here(); time.sleep(1.5); b = state(); dt = b['t']-a['t']
    say(name, '| %d ticks away | loaded there: %s | in the whole time: hole %g -> %g, G %g -> %g, T2+T4 %g -> %g' % (dt, {k: ('no' if v in ('asleep', None) else 'yes') for k, v in aw.items()}, a['hole'], b['hole'], a['G'], b['G'], a['T2']+a['T4'], b['T2']+b['T4'])); time.sleep(10); return (b['T2']+b['T4']+b['G']+b['HG']-a['T2']-a['T4']-a['G']-a['HG'])/dt
for q in TW.values(): setm(q, A, 50000)
r = {n: away(n, *p) for n, p in {'nobody near (400 blocks west)': (-1519, 110, 4641), 'player at the headquarters': (-1184, 90, 4904), 'player at the towers': (-1091, 90, 4905), 'player at the south gate': (-1068, 90, 5040)}.items()}
say('gasoline made in that time, mB a tick (runs = about 15):', {k: round(v, 1) for k, v in r.items()}); C('who must be near', None, str({k: round(v, 1) for k, v in r.items()}))
# ---- kept awake by forceload, nobody near: does it run and what does it cost
here(-1519, 110, 4641); time.sleep(30); f0, x = tick(20); say('nobody near, asleep: %.2f ms' % f0, x)
ov('forceload add -1124 4717 -1080 4902'); time.sleep(25); a = state(); f1, x = tick(20); b = state(); n = b['t']-a['t']
say('kept awake by forceload (-1124 4717 -1080 4902): %.2f ms' % f1, x, 'gasoline to the towers %.1f mB a tick' % ((b['T2']+b['T4']-a['T2']-a['T4'])/n))
C('forceload keeps the chain running without anybody', b['T2']+b['T4'] > a['T2']+a['T4'], '%.2f ms instead of %.2f' % (f1, f0)); ov('forceload remove -1124 4717 -1080 4902')
C('cost of station and pipelines', None, 'player near: %.2f ms without, %.2f with' % (base, withit)); here(); time.sleep(5)
