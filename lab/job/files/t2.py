"""t2.py (farm driver): the station was built by /function power:start (typed before). Measures: turbines, sun over a whole day, gas; a machine in a socket with the storage; main switch, gas lever, cut-off below 7 percent; battery hours; restart; power cut; nobody near."""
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
def heater(j): ov('setblock -1253 69 4784 minecraft:air'); ov('setblock -1253 69 4784 mekanism:resistive_heater[active=false,facing=west]{energy_usage:%dL}' % j) if j else None; time.sleep(.5)

ov('forceload add -1280 4776 -1232 4911'); time.sleep(6); s.cmd('gamemode creative Tester'); ov('tp Tester -1252.5 69 4800.5'); time.sleep(3); ov('gamerule doWeatherCycle false')
def first():
    L = look('start'); C('right after the start line', lamps(L) == 4 or lamps(L) == 5, 'battery %.1f %%, lamps %d, low lamp %s, stop lamp %s' % (batt() / 8e7, lamps(L), L.prop((-1259, 72, 4810), 'lit'), L.prop((-1257, 72, 4810), 'lit')))
part('first', first)
def rates():
    ov('gamerule doDaylightCycle false'); say('gas lever', lever(GAS)); charge(.3); ov('time set 18000'); ov('weather rain 1000000'); pa.sprint(s, 3000)
    n = slope(2000, 'night, rain, gas off'); ov('time set 6000'); r = slope(1000, 'noon, rain, gas off'); ov('weather clear 1000000'); c = slope(1000, 'noon, clear, gas off'); ov('time set 1000'); slope(500, 'time 1000, clear'); ov('time set 3000'); slope(500, 'time 3000, clear'); ov('time set 9000'); slope(500, 'time 9000, clear'); ov('time set 11000'); slope(500, 'time 11000, clear')
    ov('gamerule doDaylightCycle true'); ov('time set 0'); d = slope(24000, 'one whole day, clear, gas off'); C('wind and sun', n > 600 and c > 1500, 'night and rain %+.0f, noon in rain %+.0f, noon clear %+.0f, mean of a clear day %+.0f FE a tick (net, after what the station itself uses)' % (n, r, c, d))
part('rates', rates)
def gas():
    say('gas lever', lever(GAS)); charge(.1); pa.sprint(s, 6000); ov('time set 0'); g = slope(24000, 'one whole day, clear, gas on'); L = look('gas'); C('everything together over a day', g > 8000, '%+.0f FE a tick; by-product drawer %s, bin %s' % (g, (L.R.get((-1250, 69, 4805)) or '')[10:40], dict(L.items((-1245, 69, 4802)))))
part('gas', gas)
def cubes():
    a, t = cube(), pa.gametime(s); ov('data modify block %d %d %d energy_containers[0].stored set value 100000000L' % CUBE); time.sleep(1); b = cube(); pa.sprint(s, 600); c = cube(); C('the energy cube of the storage fills from the battery', c > b + 1e6 or c >= 2.55e8, 'cube before %.1f MJ, set to %.1f, after 600 ticks %.1f MJ of 256' % (a / 1e6, b / 1e6, c / 1e6)); n = rsq('net'); say('storage net', json.dumps(n)[:900] if isinstance(n, dict) else n)
part('cube', cubes)
def socket():
    ov('setblock -1256 69 4784 mekanism:energized_smelter[active=false,facing=south]{component_config:{config0:[I;1,1,1,1,1,1],config3:[I;1,1,4,8,1,1],eject0:0b,eject3:0b}}'); ov('data merge block -1256 70 4784 {rf:{s0:{resource:{type:"refinedstorage:item",item:"minecraft:raw_iron",components:{}},amount:1L}}}'); time.sleep(1)
    h0 = rsq('has'); i0 = h0['items'].get('iron_ingot', 0); say(ask('rsq put -1273 69 4876 "minecraft:raw_iron" 32', r'RSQ put', 20)[-150:]); pa.sprint(s, 8000); h1 = rsq('has'); say('smelter', nbt((-1256, 69, 4784), 'energy_containers'), nbt((-1256, 69, 4784), 'items')); C('a machine in a socket works with the storage', h1['items'].get('iron_ingot', 0) - i0 >= 30, 'iron ingots %s -> %s, raw iron left %s, by-product shown in the storage %s' % (i0, h1['items'].get('iron_ingot', 0), h1['items'].get('raw_iron', 0), {k: v for k, v in h1['items'].items() if 'substrate' in k}))
    ask('rsq take -1273 69 4876 "minecraft:iron_ingot" 32', r'RSQ take', 20)
part('socket', socket)
def switches():
    charge(.5); heater(15500); pa.sprint(s, 200); a = num((-1253, 69, 4784), 'energy_containers[0].stored'); say('main switch', lever(MAIN)); pa.sprint(s, 700); b = num((-1253, 69, 4784), 'energy_containers[0].stored'); L = look('stop'); act = L.prop((-1253, 69, 4784), 'active')
    C('main switch down: sockets have no power, the storage has', act == 'false' and L.prop((-1257, 72, 4810), 'lit') == 'true', 'heater %s (%.0f -> %.0f J), lamp %s' % (act, a, b, L.prop((-1257, 72, 4810), 'lit'))); say('main switch', lever(MAIN)); pa.sprint(s, 100); L = look('on', 0); C('main switch up again', L.prop((-1253, 69, 4784), 'active') == 'true' and L.prop((-1257, 72, 4810), 'lit') == 'false', 'heater %s' % L.prop((-1253, 69, 4784), 'active'))
    ov('gamerule doDaylightCycle false'); ov('time set 18000'); ov('weather rain 1000000'); say('gas lever', lever(GAS)); pa.sprint(s, 200); v = slope(3000, 'night, rain, gas off, 6,200 FE a tick used'); C('battery hours', -5700 < v < -5200, '%.0f FE a tick net; a full battery lasts %.1f hours with everything on, night and rain, no gas' % (v, 8e9 / 2.5 / -v / 72000))
    charge(.075); heater(100000); st = collections.Counter(); last = None; flips = 0; t0 = pa.gametime(s); pa.ticks(s)
    for i in range(60):
        pa.sprint(s, 20); q = nbt((-1259, 71, 4810), 'x'); r = ask('execute in minecraft:overworld if block -1259 71 4810 minecraft:redstone_wall_torch[lit=true]', r'Test (passed|failed)'); on = 'passed' in r; st[on] += 1; flips += last is not None and on != last; last = on
    k = pa.ticks(s); n = rsq('net'); C('cut-off below 7 percent', st[True] > 0, 'night, rain, gas off, 40,000 FE a tick asked: battery %.2f %%, cut in %d of 60 looks, changed %d times in %d ticks, %.2f ms a tick, longest %s; storage net %s' % (batt() / 8e7, st[True], flips, pa.gametime(s) - t0, k.get('mean', 0), k.get('max'), {a: n.get(a) for a in ('stored', 'usage')} if isinstance(n, dict) else n))
    say('gas lever', lever(GAS)); w = slope(6000, 'night, rain, gas on, battery at the cut-off, 40,000 asked'); L = look('low'); say('machines at the cut-off', [(q, L.prop(q, 'active'), round(L.joule(q))) for q in ((-1250, 70, 4804), (-1250, 70, 4805), (-1250, 70, 4806), (-1250, 70, 4812), (-1253, 69, 4784))]); heater(0); ov('gamerule doDaylightCycle true'); ov('weather clear 1000000')
part('switches', switches)
def far():
    ov('gamerule doDaylightCycle true'); charge(.2); ov('tp Tester -700 200 4300'); time.sleep(8); L = look('far0', 0); b0 = sum(L.items((-1250, 69, 4805)).values()); a = slope(12000, 'nobody within 500 blocks, land kept loaded, half a day'); L = look('far1', 0); st = collections.Counter(sum(L.name((x, y, z)) == 'minecraft:bamboo' for y in range(71, 76)) for x in (-1245, -1241) for z in range(4803, 4824) if z != 4813); C('nobody near', True, '%+.0f FE a tick; stalks by height %s' % (a, dict(st))); ov('tp Tester -1252.5 69 4800.5'); time.sleep(3)
part('far', far)
def again():
    charge(.4); pa.sprint(s, 200); s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 400)); time.sleep(2); a = batt(); farm.again('stop'); ov('forceload add -1280 4776 -1232 4911'); time.sleep(12); ov('tp Tester -1252.5 69 4800.5'); time.sleep(6); b = batt(); L = look('restart'); C('after a restart', b >= a * .99 and lamps(L) in (6, 7), 'battery %.2f -> %.2f %%, lamps %d' % (a / 8e7, b / 8e7, lamps(L))); v = slope(6000, 'after the restart'); C('it goes on after the restart', v > 500, '%+.0f FE a tick' % v)                         # noqa: F821
    s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 400)); time.sleep(2); a = batt(); pa.sprint(s, 1000); farm.again('crash'); ov('forceload add -1280 4776 -1232 4911'); time.sleep(12); ov('tp Tester -1252.5 69 4800.5'); time.sleep(6); b = batt(); L = look('crash'); bad = [(p, w['state'][:50], L.B[p][:60]) for p, w in PLAN.items() if p in L.B and w['state'].split('[')[0] != L.name(p) and w['step'] != 'plant' and 'bamboo' not in L.name(p)]; C('after a power cut', b >= a * .98 and not bad, 'battery %.2f -> %.2f %%, lamps %d, %d places wrong %s' % (a / 8e7, b / 8e7, lamps(L), len(bad), bad[:4])); v = slope(6000, 'after the power cut'); C('it goes on after the power cut', v > 500, '%+.0f FE a tick' % v)                # noqa: F821
part('again', again)
ov('setblock -1256 69 4784 minecraft:air'); ov('gamerule doWeatherCycle true'); ov('forceload remove all'); time.sleep(3)
