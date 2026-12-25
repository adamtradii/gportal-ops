"""t2b.py (farm driver): the station was built by /function power:start (typed before). Black start, a machine in a socket with the storage, main switch, battery hours, cut-off below 7 percent, with loads that really draw (power-2 had set the heater wrongly: 100 J a tick only)."""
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
def heater(j, x=-1253):
    """a resistive heater in a socket that draws j joules a tick"""
    ov('setblock %d 69 4784 minecraft:air' % x)
    if j: ov('setblock %d 69 4784 mekanism:resistive_heater[active=false,facing=west]{energy_containers:[{container:0b,stored:0L,energy_usage:%dL}]}' % (x, j))
    time.sleep(.6)
use = lambda x=-1253: (nbt((x, 69, 4784), 'energy_containers[0].energy_usage'), num((x, 69, 4784), 'energy_containers[0].stored'))
def on(L, x=-1253): return L.prop((x, 69, 4784), 'active')
def lit(p, w): return 'passed' in ask('execute in minecraft:overworld if block %d %d %d %s' % (*p, w), r'Test (passed|failed)')
CUT = lambda: lit((-1259, 71, 4810), 'minecraft:redstone_wall_torch[lit=true]')
GEN = [(-1250, 70, z) for z in (4812, 4814, 4816, 4818)]
def empty():
    for g in GEN: ov('setblock %d %d %d minecraft:air' % g)
    time.sleep(1)
    for g in GEN: q = PLAN[g]; ov('setblock %d %d %d %s%s' % (*g, q['state'], q.get('nbt', '')))
    time.sleep(1)

ov('forceload add -1280 4776 -1232 4911'); time.sleep(6); s.cmd('gamemode creative Tester'); ov('tp Tester -1252.5 69 4800.5'); time.sleep(3); ov('gamerule doWeatherCycle false'); assert all('gas_burning_generator' in PLAN[g]['state'] for g in GEN), [PLAN[g]['state'] for g in GEN]
def black():
    ov('gamerule doDaylightCycle false'); ov('time set 18000'); ov('weather rain 1000000'); charge(0); empty(); r = []; t0 = pa.gametime(s)
    for i in range(6): pa.sprint(s, 2000); r.append((pa.gametime(s) - t0, round(batt() / 1e6, 1)))
    C('black start: battery empty, night, rain, no gas', r[-1][1] > r[0][1] > 0, 'ticks and MJ in the battery: %s' % r)
part('black', black)
def socket():
    charge(.3); ov('setblock -1273 66 4840 refinedstorage:64k_storage_block'); time.sleep(4)
    ov('setblock -1256 69 4784 mekanism:energized_smelter[active=false,facing=south]{component_config:{config0:[I;1,1,1,1,1,1],config3:[I;1,1,4,8,1,1],eject0:0b,eject3:0b}}'); ov('data merge block -1256 70 4784 {rf:{s0:{resource:{type:"refinedstorage:item",item:"minecraft:raw_iron",components:{}},amount:1L}}}'); time.sleep(1)
    h0 = rsq('has'); i0 = h0['items'].get('iron_ingot', 0); say(ask('rsq put -1273 69 4876 "minecraft:raw_iron" 32', r'RSQ put', 20)[-150:]); res = []
    for i in range(8): pa.sprint(s, 1000); h1 = rsq('has'); res.append((h1['items'].get('raw_iron', 0), h1['items'].get('iron_ingot', 0)))
    C('a machine in a socket works with the storage', h1['items'].get('iron_ingot', 0) - i0 >= 30, 'raw iron and iron ingots in the storage every 1000 ticks: %s; by-product shown in the storage %s; smelter %s' % (res, {k: v for k, v in h1['items'].items() if 'substrate' in k}, nbt((-1256, 69, 4784), 'items')))
    ov('setblock -1256 69 4784 minecraft:air')
part('socket', socket)
def switches():
    charge(.5); heater(15500); pa.sprint(s, 300); L = look('on0', 0); a = use(); C('6,200 FE a tick come out of a socket', on(L) == 'true' and a[1] > 15500, 'heater %s, setting and store %s J' % (on(L), a))
    say('main switch', lever(MAIN)); w = []
    for i in range(8): pa.sprint(s, 150); L = look('off', 0); w.append((150 * (i + 1), on(L), round(use()[1])))
    n = rsq('net'); C('main switch down: sockets have no power, the storage has', on(L) == 'false' and lit((-1257, 72, 4810), 'minecraft:redstone_lamp[lit=true]') and n.get('stored', 0) > 0, 'ticks, heater, its store: %s; storage net %s' % (w, {q: n.get(q) for q in ('stored', 'usage')}))
    say('main switch', lever(MAIN)); pa.sprint(s, 200); L = look('on1', 0); C('main switch up again', on(L) == 'true' and lit((-1257, 72, 4810), 'minecraft:redstone_lamp[lit=false]'), 'heater %s' % on(L))
part('switches', switches)
def hours():
    ov('gamerule doDaylightCycle false'); ov('time set 18000'); ov('weather rain 1000000'); say('gas lever', lever(GAS)); empty(); charge(.6); heater(15500); pa.sprint(s, 1500); v = slope(4000, 'night, rain, no gas, 6,200 FE a tick used'); L = look('hours', 0); C('battery hours', -6300 < v < -4800, '%+.0f FE a tick net (heater %s); a full battery lasts %.1f hours with everything on, night and rain, every generator but the wind off' % (v, on(L), 8e9 / 2.5 / -v / 72000))
    C('gas lever down: the generators get no gas', all(L.prop(g, 'active') == 'false' for g in GEN), str([L.prop(g, 'active') for g in GEN]))
part('hours', hours)
def cutoff():
    charge(.0765); heater(100000); heater(100000, -1250); hist = []; flips = 0; last = None; st = collections.Counter(); t0 = pa.gametime(s); pa.ticks(s)
    for i in range(70):
        pa.sprint(s, 40); q = CUT(); st[q] += 1; flips += last is not None and q != last; last = q
        if i % 10 == 9: hist.append((pa.gametime(s) - t0, round(batt() / 8e7, 2), q))
    k = pa.ticks(s); n = rsq('net'); C('cut-off below 7 percent', st[True] > 0 and batt() / 8e7 > 6.5, 'night, rain, no gas, 80,000 FE a tick asked: ticks, percent, cut: %s; cut in %d of 70 looks, changed %d times, %.2f ms a tick, longest %s; low lamp %s; storage net %s' % (hist, st[True], flips, k.get('mean', 0), k.get('max'), lit((-1259, 72, 4810), 'minecraft:redstone_lamp[lit=true]'), {q: n.get(q) for q in ('stored', 'usage')}))
    say('gas lever', lever(GAS)); hist = []
    for i in range(6): pa.sprint(s, 2000); hist.append((round(batt() / 8e7, 2), CUT()))
    L = look('low'); C('at the cut-off with gas: the gas plant goes on, the big consumers wait', L.prop((-1250, 70, 4805), 'active') == 'true' or batt() / 8e7 > 6.9, 'every 2000 ticks percent and cut: %s; machines %s' % (hist, [(q, L.prop(q, 'active'), round(L.joule(q))) for q in [(-1250, 70, 4804), (-1250, 70, 4805), (-1250, 70, 4806)] + GEN])); heater(0); heater(0, -1250); w = slope(3000, 'night, rain, gas on, sockets free'); C('it charges again', w > 5000, '%+.0f FE a tick' % w)
part('cutoff', cutoff)
ov('setblock -1273 66 4840 minecraft:air'); ov('gamerule doDaylightCycle true'); ov('gamerule doWeatherCycle true'); ov('forceload remove all'); time.sleep(3)
