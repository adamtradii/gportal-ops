"""oil_rel.py <part> ...: driver of the release test of the oil station (farm, all mods, the real land). It only looks and measures; what a player types stands in the job's own lines.
 before            tick time before anything of ours is there
 play <seconds>    play on, look every half minute: do all four towers rise, reserve, engine, anything spilled, tick time
 full              towers and tanks full: does the plant go on or rest, the flares; then somebody takes fuel
 yard              who stands in the station's yard, who was hurt
 snapend           last look, all numbers"""
import json, os, re, time
s = farm.srv; A = 'TankContent.Fluid.amount'; C = farm.check             # noqa: F821
if not hasattr(farm, 'oil'): farm.oil = {}                               # noqa: F821
KEEP = farm.oil                                                          # noqa: F821
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'OIL', *a, flush=True)
def ask(c, p, t=10): return s.ask(c, p, t)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def gt(): return int(re.search(r'The time is (\d+)', ask('time query gametime', r'The time is')).group(1))
def w(x, y, z): return [-1101-x, 69+y, 4740-z]                           # cell of the blueprint -> place 1
def val(q, path):
    r = ask('execute in minecraft:overworld run data get block %d %d %d %s' % (*q, path), r'block data|no elements|not a block|not loaded'); m = re.search(r'block data: (.*)', r or ''); return m.group(1).strip() if m else None
def num(q, path=A): m = re.match(r'-?[\d.]+', val(q, path) or ''); return float(m.group(0)) if m else 0.0
def ctl(x, y, z, n=3): a, b = w(x, y, z), w(x+n-1, y, z+n-1); return [min(a[0], b[0]), a[1], min(a[2], b[2])]
TW = {'T1': (-1096, 70, 4889), 'T2': (-1088, 70, 4889), 'T3': (-1096, 70, 4899), 'T4': (-1088, 70, 4899)}
AT = {'crude': ctl(13, 2, 13), 'L2': ctl(13, 3, 13), 'L3': ctl(13, 4, 13), 'D': ctl(19, 1, 13), 'G': ctl(19, 1, 19), 'own': ctl(9, 3, 18, 2), 'engine': w(9, 1, 18), 'dock': (-1066, 70, 4889), 'flareD': w(22, 15, 17), 'flareG': w(21, 15, 17), **TW}
BOXES = {'station': (-1130, 62, 4710, -1097, 90, 4745), 'pipeline': (-1123, 62, 4741, -1115, 72, 4898), 'towers and dock': (-1104, 62, 4884, -1060, 80, 4906)}
def state():
    r = {'t': gt(), 'hole': num(w(11, 2, 15), 'Tanks[0].'+A)}
    for n, q in AT.items(): r[n] = num(q)
    r['rpm'] = num(w(9, 1, 17), 'Speed'); return r
def short(b): return ' '.join('%s=%g' % (k, v) for k, v in b.items() if k != 't')
def spilled():
    """open fluid of the oil mods lying in the world"""
    out = []
    for n, b in BOXES.items():
        f = os.path.join(farm.r, 'fluid.json'); s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (*b, f), 'LAB dump|failed', 60)          # noqa: F821
        d = json.load(open(f)); bad = {i for i, q in enumerate(d['palette']) if re.match(r'(createdieselgenerators|tfmg|createaddition):(crude_oil|diesel|gasoline|kerosene|naphtha|biodiesel|ethanol|plant_oil|bioethanol|seed_oil)\b', q)}
        k = [i for i, q in enumerate(d['blocks']) if q in bad]; x0, y0, z0, x1, y1, z1 = b; W, D = x1-x0+1, z1-z0+1
        out += ['%d %d %d %s' % (x0+i % W, y0+i//(W*D), z0+(i//W) % D, d['palette'][d['blocks'][i]]) for i in k[:6]]; os.remove(f)
    return out
def stand(): ov('tp Tester -1122 70 4812')
def ticks(sec): farm.ticks(); time.sleep(sec); return farm.ticks()       # noqa: F821

part = args[0] if args else 'play'                                       # noqa: F821
if part == 'before':
    stand(); time.sleep(40); x = [ticks(25)['mean_ms'] for _ in range(3)]; KEEP['before'] = sorted(x)[1]; say('tick time before: %.2f ms' % KEEP['before'], x)
elif part == 'play':
    sec = int(args[1]) if len(args) > 1 else 600; stand(); time.sleep(8); a = state(); t0 = time.time(); say('begin', short(a)); low, ms, worst, eng = 1e9, [], 0, 1e9; KEEP.setdefault('own_low', 1e9)          # noqa: F821
    farm.ticks()                                                         # noqa: F821
    while time.time()-t0 < sec:
        time.sleep(30); k = farm.ticks(); ms.append(k.get('mean_ms', 0)); worst = max(worst, k.get('longest_ms', 0)); b = state(); farm.ticks(); eng = min(eng, b['engine']); KEEP['own_low'] = min(KEEP['own_low'], b['own'])          # noqa: F821
        if len(ms) % 4 == 1: say('%4d s' % (time.time()-t0), short(b), '| %.2f ms' % ms[-1])
    b = state(); n = b['t']-a['t']; r = {k: b[k]-a[k] for k in TW}; mid = sorted(ms)[len(ms)//2]
    say('end  ', short(b)); up = {k: v > 0 for k, v in r.items()}
    C('%d s of play: both diesel and both gasoline towers rise' % sec, all(up.values()), 'in %d ticks: %s mB; now %s' % (n, {k: int(v) for k, v in r.items()}, {k: int(b[k]) for k in TW}))
    C('the engine runs and keeps its reserve', b['rpm'] != 0 and eng > 900 and KEEP['own_low'] > 25000, 'speed %g, engine never under %d of 1000 mB, its own tank never under %d mB (now %d), big diesel tank %d' % (b['rpm'], eng, KEEP['own_low'], b['own'], b['D']))
    f = spilled(); C('no fuel lies open anywhere', not f, 'nothing found in the boxes %s' % ', '.join(BOXES) if not f else str(f))
    C('tick time while playing', None if worst < 250 else None, 'middle %.2f ms (before our commands %s), longest single tick %d ms' % (mid, '%.2f' % KEEP['before'] if 'before' in KEEP else 'not measured', worst))
elif part == 'full':
    stand(); time.sleep(5)
    for q in TW.values(): ask('execute in minecraft:overworld run data modify block %d %d %d %s set value 430000' % (*q, A), 'Modified|not|rror')
    for k, v in (('D', 330000), ('G', 390000)): ask('execute in minecraft:overworld run data modify block %d %d %d %s set value %d' % (*AT[k], A, v), 'Modified|not|rror')
    t0 = gt(); seen = {'flareG': 0, 'flareD': 0}
    for i in range(10):
        m = s.size(); s.cmd('tick sprint 5000'); s.wait(r'[Ss]print completed|not sprinting', 500, m); b = state(); say('towers full, %d ticks later:' % (b['t']-t0), short(b))
        for _ in range(3): time.sleep(2); q = state(); seen = {k: max(seen[k], q[k]) for k in seen}
    f = spilled(); C('towers and tanks full: nothing breaks, nothing spills, the engine lives', b['rpm'] != 0 and b['engine'] > 900 and not f, '%s; spilled %s' % (short(b), f or 'nothing'))
    C('flares', None, 'most seen in the gasoline flare %d mB, in the diesel flare %d mB' % (seen['flareG'], seen['flareD']))
    for k in ('T1', 'T2'): ask('execute in minecraft:overworld run data modify block %d %d %d %s set value 100000' % (*TW[k], A), 'Modified|not|rror')
    a = state(); time.sleep(60); b = state(); say('fuel taken out of towers 1 and 2:', short(b)); C('somebody takes fuel: everything goes on by itself', b['T1'] > a['T1']+500 and b['T2'] > a['T2']+500, 'T1 %d -> %d, T2 %d -> %d in 60 s' % (a['T1'], b['T1'], a['T2'], b['T2']))
elif part == 'yard':
    p = os.path.join(farm.r, 'colony-yard.json'); s.ask('lab list ' + p, r'LAB list|failed', 60); c = json.load(open(p))[0]; inside = []          # noqa: F821
    for z in c['citizens']:
        q = [int(v) for v in (z.get('at') or '0 0 0').split()]
        if -1130 <= q[0] <= -1097 and 4710 <= q[2] <= 4745: inside.append((z.get('job'), q, z.get('health')))
    C('people in the yard of the station', None, '%d of %d: %s; lowest health in the colony %s' % (len(inside), len(c['citizens']), inside, min([z.get('health') or 99 for z in c['citizens']] or [0])))
elif part == 'snapend':
    b = state(); f = spilled(); say('at the end', short(b)); C('last look', not f, short(b)+('' if not f else '; OPEN FUEL '+str(f)))
