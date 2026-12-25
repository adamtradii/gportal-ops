"""link8.py: driver for the farm: the REAL factory pack of GROUND (/function factory:start) and the owner's storage: is LINK's part right when it is built by the real pack, in its order; goods, limits, energy, undo."""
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
def items(): h = rsq('has'); return h['items'] if isinstance(h, dict) else {}
def cmdq(t): r = ask(t, r'RSQ (put|take|move|bucket)', 20); return r.split('RSQ ')[-1].strip()[:200]
def sprint(n): m = s.size(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed|not sprinting', 900, m)
def fn(n, wait=1.0): m = s.size(); ov('function flink:' + n); l = s.wait(r'Executed \d+ command|Running function|Unknown function|rror', 60, m); time.sleep(wait); return l
def rate(sec, what, spr=0):
    a, t = cube(), gt()
    if spr: sprint(spr)
    else: time.sleep(sec)
    b, u = cube(), gt(); k = (b - a) / 2.5 / max(1, u - t); say('%s: cube %.0f -> %.0f J in %d ticks = %+.2f FE a tick' % (what, a, b, u - t, k)); return k
def isb(q, st): return 'passed' in ask('execute in minecraft:overworld if block %d %d %d %s' % (*q, st), r'Test passed|Test failed', 8)
BOX = [min(c[0] for c in J['cells']) - 1, min(c[2] for c in J['cells']) - 1, -1188, 4945]
def load(): ov('forceload add %d %d %d %d' % tuple(BOX)); time.sleep(6)
sh = lambda i: i.replace('minecraft:', '')
BAY = [l for l in J['limits'] if 'lamp_switch' in l]; GRD = [l for l in J['limits'] if 'beside the switch' in l['stops']]; HAL = [l for l in J['limits'] if 'importer' in l['stops']]
clutch = lambda l: (l['switch'][0], l['switch'][1] + 1, l['switch'][2]) if 'lamp_switch' in l else (l['switch'][0] - 1, l['switch'][1], l['switch'][2])
lamp = lambda l: (l['lamp_switch'][0], l['lamp_switch'][1] + 1, l['lamp_switch'][2])
PER = {'iron_ingot': 26, 'copper_ingot': 50, 'create:zinc_ingot': 19, 'gold_ingot': 12.6, 'create:andesite_alloy': 27, 'gravel': 66, 'sand': 66, 'glass': 65}          # MACHINE's measured output a minute
HALL, ENG, GRID, FL = (-1208, 44, 4927), (-1244, 44, 4923), (-1273, 69, 4875), 'createdieselgenerators:biodiesel'
def tank(q): v = num(q, 'TankContent.Fluid.amount'); return max(0, v)
def fl(): return items().get('fluid ' + FL, 0)
def setm(q, mb): ov('data modify block %d %d %d TankContent set value {Fluid:{id:"%s",amount:%d}}' % (*q, FL, mb)); time.sleep(2)
NS = len(J['limits']) + 2 * len(BAY)
def whole(n): return isinstance(n, dict) and len(n['importers']) == 11 and len(n['detectors']) == NS and n['kinds'].get('ExternalStorageNetworkNode') == 1

# ------------------------------------------------------------ before, build with the real pack
s.cmd('gamemode creative Tester', 'lab as Tester tp Tester -1240.5 70 4920.5'); time.sleep(10); n0 = rsq('net'); say('before', n0); k0 = rate(0, 'today', 1200)
m = s.size(); t = gt(); farm.type('function factory:start'); l = s.wait(r'switched off: switch on the ones you want|one lever each|\] PROBLEM|STOPPED', 420, m); say('start line', (l or 'NO ANSWER')[-200:], 'after', gt() - t, 'ticks')          # noqa: F821
C('the pack builds and says finished', bool(l) and 'PROBLEM' not in l and 'STOPPED' not in l, (l or 'no answer')[-220:]); time.sleep(20)
n = rsq('net'); say('built', n); C('QA 9 real pack: the owner\'s controller finds every part', whole(n), 'importers %s of 11, limit switches %s of %d, asleep %s, usage %s' % (len(n.get('importers', [])), len(n.get('detectors', [])), NS, n.get('off'), n.get('usage')))
load(); k = rate(0, 'with the factory, four levers on', 2400); C('QA 9 real pack: the cube fills', k > 0, '%+.2f FE a tick (before %+.2f)' % (k, k0))
for i in (4900, 4901, 4902, 4903): ov('setblock -1278 62 %d refinedstorage:64k_storage_block' % i)
s.cmd('lab as Tester tp Tester -1213 45 4932'); time.sleep(6); fac = json.load(open(HERE + '/factory.json')); LEV = {l_['starts'].split(' ')[0]: l_['at'] for l_ in fac['levers']}
st = lambda: ({sh(l['item']): isb(clutch(l), 'create:clutch[powered=true]') for l in BAY}, {sh(l['item']): isb(lamp(l), 'minecraft:redstone_lamp[lit=true]') for l in BAY})
c00 = st(); say('all bays off: clutches, lamps', c00)
for k_ in ('iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass'): say('lever', k_, ask('lab use Tester %d %d %d' % tuple(LEV[k_]), r'LAB .*uses|failed', 10).split('LAB ')[-1][:120])
a = items(); t = gt(); sprint(6000); b = items(); mi = (gt() - t) / 1200; r = {sh(l['item']): round((b.get(sh(l['item']), 0) - a.get(sh(l['item']), 0)) / mi, 1) for l in BAY + GRD}; c0 = st(); say('goods after %.1f minutes' % mi, b, c0)
C('QA 9 real pack: goods of every bay arrive', all(r[k_] > 0.75 * PER[k_] for k_ in PER) and all(c00[1].values()) and not any(c0[1].values()), 'a minute: %s; lamps with the levers off %d, on %d' % (r, sum(c00[1].values()), sum(c0[1].values())))
def put(i, n): return cmdq('rsq put %d %d %d "%s" %d' % (*CTRL, i, int(n)))
def take(i, n): return cmdq('rsq take %d %d %d "%s" %d' % (*CTRL, i, int(n)))
for l in BAY: put(l['item'], l['limit'] - 40 - b.get(sh(l['item']), 0))
time.sleep(3); sprint(6000); h2 = items(); c1 = st(); sprint(2000); h3 = items(); over = {sh(l['item']): h3.get(sh(l['item']), 0) - l['limit'] for l in BAY}
C('QA 7 real pack: every bay stops at the storage limit, its lamp burns', all(0 < v < 200 for v in over.values()) and all(h3[k_] - h2[k_] <= 3 for k_ in over) and all(c1[0].values()) and all(c1[1].values()), 'over the limit by %s; clutches %d, lamps %d of 8' % (over, sum(c1[0].values()), sum(c1[1].values())))
iron = BAY[0]; three = [iron['switch'], iron['lamp_switch'], iron['chest_switch']]                    # can a limit be changed later by one line of a data pack?
for q in three: ov('data modify block %d %d %d amount set value 8192.0d' % tuple(q))
time.sleep(2); a = items(); sprint(1200); b = items(); C('a limit can be changed by `data modify` (iron 4096 -> 8192 at its three switches)', b.get('iron_ingot', 0) > a.get('iron_ingot', 0) + 10, 'iron %s -> %s in one minute, switches %s' % (a.get('iron_ingot'), b.get('iron_ingot'), [val(q, 'amount') for q in three]))
for q in three: ov('data modify block %d %d %d amount set value %.1fd' % (*q, iron['limit']))
setm(HALL, 200000); time.sleep(4); C('QA 15 real pack: biodiesel shows in the grid', abs(fl() - 200000) < 6000, '200 buckets in the tank, the grid shows %s mB' % fl())
h = items(); say('hall goods', {sh(l['item']): h.get(sh(l['item']), 0) for l in HAL})
farm.ticks(); time.sleep(30); say('server', farm.ticks(), 'before', t0 if 't0' in dir() else '')            # noqa: F821
# ------------------------------------------------------------ undo with the real pack
for i in (4900, 4901, 4902, 4903): ov('setblock -1278 62 %d minecraft:stone' % i)
s.cmd('lab as Tester tp Tester -1240.5 70 4920.5'); time.sleep(5); farm.type('function factory:undo'); s.wait(r'Are you sure', 30, max(0, s.size() - 500)); m = s.size(); farm.type('function factory:undo'); l = s.wait(r'\] (Done[.,]|STOPPED)', 300, m); time.sleep(10); n = rsq('net')          # noqa: F821
C('QA 9 real pack: after the undo the owner\'s network is as before', isinstance(n, dict) and n['kinds'] == n0['kinds'], '%s | before %s, now %s' % ((l or 'no answer')[-160:], n0.get('kinds'), n.get('kinds') if isinstance(n, dict) else n))
ov('forceload remove all'); time.sleep(3)
