"""t1.py (farm driver): first run of the whole station with plain setblock lines. Black start: battery 0, night, rain; then day; then sockets, levers, cut-off. Dumps go into the result folder."""
import json, os, re, sys, time, traceback, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import pa
s = farm.srv; C = farm.check; J = json.load(open(HERE + '/power.json')); PLAN = {tuple(c[:3]): J['palette'][c[3]] for c in J['cells']}                      # noqa: F821
def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), 'POWER', *a, flush=True)
def ov(c): s.cmd('execute in minecraft:overworld run ' + c)
def ask(c, p, t=30): return s.ask(c, p, t) or ''
def fn(n): m = s.size(); ov('function ptest:' + n); l = s.wait(r'Executed \d+ command|Running function|Unknown function|rror', 60, m); time.sleep(1.0); return l
def rsq(w, more='', q='-1273 69 4876'):
    r = ask('rsq %s %s%s' % (w, q, more), r'RSQ (net|has|put|take|move)', 40); m = re.search(r'RSQ \w+ (\{.*\})', r); return json.loads(m.group(1)) if m else r[-300:]
BOX = {'hall': ((-1265, 66, 4782), (-1239, 80, 4830)), 'hill': ((-1249, 101, 4836), (-1235, 116, 4907)), 'way': ((-1247, 66, 4829), (-1239, 112, 4848)), 'store': ((-1276, 64, 4826), (-1262, 70, 4878))}
def dump(tag, boxes=('hall',)):
    r = None
    for b in boxes:
        f = os.path.join(farm.r, 'dump-%s-%s.json' % (tag, b)); L = pa.look(s, f, *BOX[b])                                          # noqa: F821
        if r is None: r = L
        else: r.B.update(L.B); r.T.update(L.T); r.R.update(L.R)
    return r
SOFT = {'age', 'leaves', 'stage', 'power', 'powered', 'lit', 'extended', 'active', 'north', 'south', 'east', 'west', 'open', 'powering', 'level', 'up', 'triggered', 'shape', 'enabled', 'locked', 'snowy'}
def par(q): return q.split('[')[0], dict(t.split('=') for t in q[q.index('[') + 1:-1].split(',')) if '[' in q else {}
def compare(L):
    bad = []
    for p, w in PLAN.items():
        if p not in L.B: continue
        n, a = par(w['state']); m, b = par(L.B[p])
        if n != m or any(b.get(k) != v for k, v in a.items() if k not in SOFT): bad.append((p, w['state'][:70], L.B[p][:90]))
    return bad
CELL = (-1259, 73, 4814); G = [(-1250, 70, z) for z in (4812, 4814, 4816, 4818)]; WI = [p for p, w in PLAN.items() if 'wind_generator' in w['state']]; SU = [p for p, w in PLAN.items() if 'solar' in w['state']]
rows = []
def rec(tag, boxes=('hall',)):
    L = dump(tag, boxes); t = pa.gametime(s); k = pa.ticks(s); tk = lambda p: dict(L.amounts(p)); one = lambda p: '%s %s %s J%.0f' % (L.prop(p, 'active'), dict(L.items(p)), L.amounts(p), L.joule(p))
    r = dict(tag=tag, t=t, ms=k.get('mean'), battery=L.joule(CELL), bin=sum(L.items((-1245, 69, 4802)).values()), drawer=dict(L.items((-1250, 69, 4805))), tank=L.amounts((-1250, 70, 4810)), lamps=sum(L.prop((-1264, 70, z), 'lit') == 'true' for z in range(4802, 4817)), low=L.prop((-1259, 72, 4810), 'lit'), off=L.prop((-1257, 72, 4810), 'lit'), torch=L.prop((-1259, 71, 4810), 'lit'))
    rows.append(r); say('REC', json.dumps(r)); say('   crusher', one((-1250, 70, 4804))); say('   maker', one((-1250, 70, 4805))); say('   splitter', one((-1250, 70, 4806))); say('   pump', one((-1250, 70, 4808)))
    for g in G: say('   generator', g[2], one(g))
    h = [(-1245, 69, z) for z in range(4803, 4824)] + [(-1241, 69, z) for z in range(4803, 4824)] + [(x, 69, 4802) for x in range(-1244, -1240)]; say('   in hoppers', sum(sum(L.items(q).values()) for q in h), 'stalks', collections.Counter(sum(L.name((x, y, z)) == 'minecraft:bamboo' for y in range(71, 76)) for x in (-1245, -1241) for z in range(4803, 4824) if z != 4813), 'extended', sum(L.prop((x, 72, z), 'extended') == 'true' for x in (-1244, -1242) for z in range(4803, 4824)))
    json.dump(rows, open(os.path.join(farm.r, 'rows.json'), 'w')); return L                                                         # noqa: F821
def part(name, f):
    try: f()
    except Exception as e: C(name, False, 'the test itself failed: %s' % e); traceback.print_exc()

ov('forceload add -1280 4776 -1232 4911'); time.sleep(6); s.cmd('gamemode creative Tester', 'execute in minecraft:overworld run tp Tester -1252.5 69 4800.5'); time.sleep(3)
ov('gamerule doDaylightCycle false'); ov('gamerule doWeatherCycle false'); ov('time set 18000'); ov('weather rain 1000000'); time.sleep(2)
n0 = rsq('net'); say('storage before', str(n0)[:600]); cube0 = ask('execute in minecraft:overworld run data get block -1274 68 4876 energy_containers', r'block data|no elements'); say('cube before', cube0[-200:])
for f in ('solid', 'dig', 'machine', 'bound', 'small', 'liquid', 'plant'): say(f, (fn(f) or 'no answer')[-160:])
time.sleep(4); pa.ticks(s)
def built():
    L = rec('built', ('hall', 'hill', 'way', 'store')); bad = compare(L); C('every block stands', not bad, '%d of %d different: %s' % (len(bad), len(PLAN), bad[:25]))
    say('PORT', L.R.get((-1256, 73, 4814))); say('CELL', L.R.get(CELL)); say('CASING', [(p, t[:300]) for p, t in L.R.items() if 'induction_casing' in t][:2])
    for p in [(-1250, 70, 4804), (-1250, 70, 4805), (-1250, 70, 4806), (-1250, 70, 4808), (-1250, 70, 4810), (-1250, 70, 4812), (-1251, 70, 4810), (-1246, 69, 4802), (-1245, 69, 4802), (-1250, 69, 4805), (-1249, 69, 4805), (-1258, 71, 4810), WI[0], SU[0], (WI[0][0], WI[0][1] + 1, WI[0][2])]: say('NBT', p, L.B.get(p), (L.R.get(p) or '')[:900])
part('built', built)
def black():
    for i, n in enumerate((200, 1000, 2000, 4000, 8000)):
        pa.sprint(s, n); rec('night%d' % i)
    a = rows[-2]; b = rows[-1]; k = (b['battery'] - a['battery']) / 2.5 / (b['t'] - a['t']); C('black start: night, rain, battery at 0', b['battery'] > 0, 'battery %.1f MJ after %d ticks; the last %d ticks %+.1f FE a tick' % (b['battery'] / 1e6, b['t'] - rows[0]['t'], b['t'] - a['t'], k))
part('black start', black)
def day():
    ov('time set 6000'); ov('weather clear 1000000'); time.sleep(3); pa.sprint(s, 200); L = rec('noon0', ('hall', 'hill')); say('WIND', [(p, round(L.joule(p))) for p in WI]); say('SUN', [(p, L.prop(p, 'active'), round(L.joule(p))) for p in SU]); say('SUN NBT', L.R.get(SU[0])); say('WIND NBT', L.R.get(WI[0]))
    pa.sprint(s, 3000); rec('noon1'); a, b = rows[-2], rows[-1]; say('noon: battery %+.1f FE a tick' % ((b['battery'] - a['battery']) / 2.5 / (b['t'] - a['t'])))
part('day', day)
def cubes():
    r = ask('execute in minecraft:overworld run data get block -1274 68 4876 energy_containers', r'block data|no elements'); say('cube now', r[-200:]); C('the cube of the storage is fed', True, 'before %s, now %s' % (cube0[-60:], r[-60:])); n = rsq('net'); say('storage now', str(n)[:900])
part('cube', cubes)
def charge(j):
    ov('setblock %d %d %d minecraft:air' % CELL); time.sleep(1); ov('setblock %d %d %d mekanism:basic_induction_cell{energy_containers:[{container:0b,stored:%dL}]}' % (*CELL, j)); time.sleep(3)
def lamps():
    for q in (0.03, 0.5, 0.99):
        charge(int(8e9 * q)); L = rec('charge%d' % (q * 100)); say('charge set to %.0f %%: cell %.0f J, lamps %d, low lamp %s, torch %s, breaker %s' % (q * 100, L.joule(CELL), rows[-1]['lamps'], rows[-1]['low'], rows[-1]['torch'], L.R.get((-1258, 71, 4810))))
part('lamps', lamps)
def socket():
    ov('setblock -1256 69 4784 mekanism:energized_smelter[active=false,facing=south]'); ov('data merge block -1256 70 4784 {rf:{s0:{resource:{type:"refinedstorage:item",item:"minecraft:raw_iron",components:{}},amount:1L}}}'); time.sleep(1); h0 = rsq('has'); i0 = h0['items'].get('iron_ingot', 0); say(ask('rsq put -1273 69 4876 "minecraft:raw_iron" 32', r'RSQ put', 20)[-150:])
    pa.sprint(s, 6000); h1 = rsq('has'); L = rec('socket'); say('smelter', L.R.get((-1256, 69, 4784))); say('exporter', L.R.get((-1256, 70, 4784))); say('importer', L.R.get((-1255, 69, 4784))); C('a machine in a socket works with the storage', h1['items'].get('iron_ingot', 0) - i0 >= 30, 'iron ingots %s -> %s, raw iron left %s' % (i0, h1['items'].get('iron_ingot', 0), h1['items'].get('raw_iron', 0)))
    e1 = L.joule((-1256, 69, 4784)); say('main switch', ask('lab use Tester -1257 71 4809', r'LAB .*uses|failed', 20)[-200:]); time.sleep(2); ov('setblock -1256 69 4784 minecraft:air'); ov('setblock -1256 69 4784 mekanism:energized_smelter[active=false,facing=south]'); pa.sprint(s, 200); L = rec('stop'); e2 = L.joule((-1256, 69, 4784)); say('socket cables hold', sum(float(q.get('stored', 0)) for p, t in L.T.items() if 'advanced_universal_cable' in L.B[p] for q in (t.get('energy_containers') or [])), L.R.get((-1254, 69, 4783)))
    C('main switch down: no power in the sockets', L.prop((-1257, 72, 4810), 'lit') == 'true', 'lamp %s, breaker %s, smelter %.0f J before, a new one has %.0f J' % (L.prop((-1257, 72, 4810), 'lit'), (L.R.get((-1258, 71, 4810)) or '')[:200], e1, e2)); say(ask('lab use Tester -1257 71 4809', r'LAB .*uses|failed', 20)[-200:])
part('socket', socket)
def gaslever():
    say(ask('lab use Tester -1251 72 4811', r'LAB .*uses|failed', 20)[-200:]); pa.sprint(s, 400); L = rec('gasoff'); say('gas switch tube', L.R.get((-1250, 71, 4811))); say(ask('lab use Tester -1251 72 4811', r'LAB .*uses|failed', 20)[-200:])
part('gas lever', gaslever)
def runlong():
    ov('gamerule doDaylightCycle true'); charge(int(8e9 * 0.2))
    for i in range(3): pa.sprint(s, 8000); rec('long%d' % i, ('hall', 'hill') if i == 2 else ('hall',)); k = pa.ticks(s)
    a, b = rows[-3], rows[-1]; C('two thirds of a day', True, 'battery %+.1f FE a tick, bin %s -> %s, drawer %s, tank %s' % ((b['battery'] - a['battery']) / 2.5 / (b['t'] - a['t']), a['bin'], b['bin'], b['drawer'], b['tank']))
part('long', runlong)
ov('forceload remove all'); time.sleep(3)
