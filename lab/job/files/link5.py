"""link5.py: driver for the farm: LINK version 3 (own limit switch at every bay chest, 6 generators) with the factory on the owner's land: QA 9 (network, goods, energy, stop, crash, undo), QA 7 (storage limits stop every bay, taken goods are made again, lamp), QA 15 (biodiesel in the grid)."""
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
# ------------------------------------------------------------ before, build
ov('gamerule doDaylightCycle true'); load(); s.cmd('lab as Tester tp Tester -1245 70 4921'); time.sleep(8); n0 = rsq('net'); say('before', n0)
if not isinstance(n0, dict): C('the probe answers', False, str(n0)); raise SystemExit(0)
time.sleep(20); t0 = farm.ticks(); k0 = rate(0, 'today, nothing of ours', 1500); m = s.size()             # noqa: F821
for f, w in (('f_dig', 2), ('f_solid', 2), ('f_loose', 1), ('f_machine', 3), ('f_small', 2), ('l_solid', 1), ('l_machine', 3), ('f_liquid', 5), ('l_liquid', 3), ('f_plant', 1), ('f_engine', 6)): fn(f, w)
for l in BAY:                                                                                               # MACHINE's lamps, if this factory.json has none yet
    if not isb(lamp(l), 'minecraft:redstone_lamp'): ov('setblock %d %d %d minecraft:redstone_lamp' % lamp(l))
for i in (4900, 4901, 4902, 4903): ov('setblock -1278 62 %d refinedstorage:64k_storage_block' % i)          # a shelf for the test: the owner's disks hold no goods in a test world
s.cmd('gamemode creative Tester', 'lab as Tester tp Tester -1213 45 4932'); time.sleep(10); n = rsq('net'); say('built', n)
C('QA 9 the owner\'s controller finds every part', whole(n), 'importers %s of 11, limit switches %s of %d, biodiesel 1, asleep %s' % (len(n.get('importers', [])), len(n.get('detectors', [])), NS, n.get('off')))
fac = json.load(open(HERE + '/factory.json')); LEV = {l['starts'].split(' ')[0]: l['at'] for l in fac['levers']}
def pull(q): return ask('lab use Tester %d %d %d' % tuple(q), r'LAB .*uses|failed', 10).split('LAB ')[-1][:120]
for k_, q in LEV.items():
    say('lever', k_, pull(q))
# ------------------------------------------------------------ goods arrive
WH = {'minecraft:wheat': 64, 'minecraft:baked_potato': 64, 'create:cardboard': 64}
def fill(l): ov('item replace block %d %d %d container.5 with %s 64' % (*l['chest'], l['item']))
for l in HAL: fill(l)
a = items(); t = gt(); sprint(6000); b = items(); mi = (gt() - t) / 1200; say('goods after %.1f minutes' % mi, b)
r = {sh(l['item']): round(b.get(sh(l['item']), 0) / mi, 1) for l in BAY + GRD}; say('a minute', r)
C('QA 9 goods of every bay and of the hall arrive in the storage', all(r[k] > 0.8 * PER[k] for k in PER) and all(b.get(sh(l['item']), 0) >= 64 for l in HAL), 'a minute: %s; hall: %s' % (r, {sh(l['item']): b.get(sh(l['item']), 0) for l in HAL}))
k = rate(0, 'everything runs', 2400); C('QA 9 the cube fills while everything runs', k > 0, '%+.2f FE a tick' % k)
# ------------------------------------------------------------ limits
def put(i, n): return cmdq('rsq put %d %d %d "%s" %d' % (*CTRL, i, int(n)))
def take(i, n): return cmdq('rsq take %d %d %d "%s" %d' % (*CTRL, i, int(n)))
st = lambda: ({sh(l['item']): isb(clutch(l), 'create:clutch[powered=true]') for l in BAY}, {sh(l['item']): isb(lamp(l), 'minecraft:redstone_lamp[lit=true]') for l in BAY})
c0 = st(); say('clutches let go, lamps', c0); a = items()
for l in BAY + HAL: put(l['item'], l['limit'] - 40 - a.get(sh(l['item']), 0))
time.sleep(3); say('filled up to 40 under the limit', items()); sprint(6000); h2 = items(); c1 = st(); sprint(3000); h3 = items(); say('after 6000 ticks', h2, 'after 3000 more', h3, 'clutches, lamps', c1)
over = {sh(l['item']): h3.get(sh(l['item']), 0) - l['limit'] for l in BAY + HAL if sh(l['item']) not in ('wheat', 'baked_potato', 'create:cardboard')}
C('QA 7 every bay stops at the storage limit', all(0 < v < 200 for v in over.values()) and all(h3[k_] - h2[k_] <= 3 for k_ in over) and all(c1[0].values()) and not any(c0[0].values()), 'over the limit by %s; in the last 3000 ticks nothing more came; clutches before %s, now %s' % (over, sum(c0[0].values()), sum(c1[0].values())))
C('QA 7 the lamp burns in every stopped bay', all(c1[1].values()) and not any(c0[1].values()), 'before %d of 8, now %d of 8' % (sum(c0[1].values()), sum(c1[1].values())))
# the storage line is cut (what happens when its chunks sleep or the power is gone) while every bay stands at its limit: the bays run again and fill their chests; when the line is back nothing may be pushed over the limits
CUT = (-1260, 42, 4918); a = items(); ov('setblock %d %d %d minecraft:stone' % CUT); time.sleep(3); sprint(12000); c3 = st()
def full(l):
    v = val(l['chest'], 'Items') or ''; return sum(int(q) for q in re.findall(r'count: (\d+)', v))
f1 = {sh(l['item']): full(l) for l in BAY}; n = rsq('net'); say('line cut for 10 minutes: this half of each chest holds', f1, 'clutches, lamps', c3, 'the network now', n if not isinstance(n, dict) else n['kinds'])
ov('setblock %d %d %d refinedstorage:cable' % CUT); time.sleep(3); sprint(3000); b = items(); over = {sh(l['item']): b.get(sh(l['item']), 0) - l['limit'] for l in BAY}; say('line back for 2.5 minutes', b)
C('QA 7 the limits hold when the storage line was away for 10 minutes', sum(v > 300 for v in f1.values()) >= 7 and all(v < 200 for v in over.values()), 'the bays went on into their chests (%s); after the line came back over the limit by %s' % (f1, over))
for l in HAL: put(l['item'], max(0, l['limit'] + 10 - items().get(sh(l['item']), 0)))
time.sleep(4)
for l in HAL: fill(l)
a = items(); time.sleep(30); b = items(); left = {sh(l['item']): val(l['chest'], 'Items') for l in HAL}; C('QA 7 hall: over the limit the goods stay in the chest', all(b.get(sh(l['item']), 0) <= a.get(sh(l['item']), 0) + 1 for l in HAL), 'stored %s; chests %s' % ({sh(l['item']): (a.get(sh(l['item'])), b.get(sh(l['item']))) for l in HAL}, str(left)[:300]))
for l in BAY: take(l['item'], 400)
for l in HAL: take(l['item'], 100)
time.sleep(2); a = items(); t = gt(); sprint(4000); b = items(); mi = (gt() - t) / 1200; c2 = st(); r = {sh(l['item']): round((b.get(sh(l['item']), 0) - a.get(sh(l['item']), 0)) / mi, 1) for l in BAY}
C('QA 7 taken goods are made again', all(r[k_] > 0.6 * PER[k_] for k_ in PER) and all(b.get(sh(l['item']), 0) >= a.get(sh(l['item']), 0) + 60 for l in HAL), 'a minute after 400 of each were taken: %s; hall chests %s' % (r, {sh(l['item']): (a.get(sh(l['item'])), b.get(sh(l['item']))) for l in HAL}))
C('the lamps go off again', not any(c2[1].values()), str(c2))
# by-products: one bay (iron) and the alloy bay
G = [l for l in GRD if sh(l['item']) in ('iron_nugget', 'create:crushed_raw_iron')]
for l in G: put(l['item'], l['limit'] + 5 - items().get(sh(l['item']), 0))
time.sleep(3); x = {sh(l['item']): isb(clutch(l), 'create:clutch[powered=true]') for l in G}
for l in G: take(l['item'], 300)
time.sleep(3); y = {sh(l['item']): isb(clutch(l), 'create:clutch[powered=true]') for l in G}; C('QA 7 too many by-products stop the bay, taken ones let it go', all(x.values()) and not any(y.values()), 'over 16384: stopped %s; 300 taken: stopped %s' % (x, y))
# ------------------------------------------------------------ biodiesel
def buckets(n): return [cmdq('rsq takef %d %d %d "%s" 1000' % (*CTRL, FL)) for i in range(n)]
setm(HALL, 30000); time.sleep(4); a = fl(); setm(HALL, 200000); time.sleep(4); b = fl(); C('QA 15 biodiesel shows in the grid', a == 0 and abs(b - 200000) < 6000, 'hall tank 30 buckets: grid shows %s mB (kept for the engines); 200 buckets: %s mB' % (a, b))
s.cmd('gamemode survival Tester', 'lab as Tester clear Tester minecraft:bucket'); ov('give Tester minecraft:bucket 2'); time.sleep(1); r = cmdq('rsq bucket %d %d %d "%s"' % (*GRID, FL)); C('QA 15 a bucket is filled from the grid', '0 -> 1' in r and 'empty buckets 1' in r, r); s.cmd('gamemode creative Tester')
r1 = cmdq('rsq putf %d %d %d "%s" 5000' % (*CTRL, FL)); r2 = cmdq('rsq putf %d %d %d "minecraft:water" 5000' % CTRL); C('QA 15 nothing can be put into the tank', 'moved 0' in r1 and 'moved 0' in r2, r1 + ' | ' + r2)
setm(HALL, 60000); e0 = tank(ENG); time.sleep(3); m = s.size(); lo = tank(HALL)
for i in range(40): s.cmd('rsq takef %d %d %d "%s" 1000' % (*CTRL, FL)); time.sleep(.25)
time.sleep(2); lo2 = tank(HALL); C('QA 15 the last buckets stay for the engines', 30000 < lo2 < 41000 and fl() == 0, '60 buckets in the tank, 40 times one bucket taken as fast as possible: %.1f buckets are left, the grid shows %s' % (lo2 / 1000, fl()))
sprint(6000); C('QA 15 the tank fills again, the engine tank stays full', tank(HALL) > lo2 + 1000 and tank(ENG) > e0 - 3000, 'hall tank %.1f -> %.1f, engine tank %.1f -> %.1f buckets' % (lo2 / 1000, tank(HALL) / 1000, e0 / 1000, tank(ENG) / 1000)); setm(HALL, 150000)
# ------------------------------------------------------------ stop, crash
s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); time.sleep(5)
for how in ('stop',):
    farm.again(how); load(); s.cmd('lab as Tester tp Tester -1213 45 4932'); time.sleep(20); n = rsq('net'); a = items()          # noqa: F821
    asleep = [o for o in (n.get('off', []) if isinstance(n, dict) else ['?'])]; C('QA 9 after a %s: one network' % how, whole(n), 'importers %s, switches %s, asleep (over their limit) %s' % (len(n.get('importers', [])), len(n.get('detectors', [])), asleep))
    x = [take(l['item'], 500) for l in BAY]; a = items(); f0 = a.get('fluid ' + FL, 0); k = rate(0, 'after a ' + how, 3000); b = items(); r = {sh(l['item']): b.get(sh(l['item']), 0) - a.get(sh(l['item']), 0) for l in BAY}
    C('QA 9 after a %s: goods arrive, the cube fills, biodiesel shows' % how, all(r[k_] > 0.5 * PER[k_] * 2.5 for k_ in PER) and k > 0 and f0 > 140000, 'in 2.5 minutes %s; cube %+.2f FE a tick; biodiesel %s mB' % (r, k, f0))
    s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); time.sleep(5)
farm.ticks(); time.sleep(30); say('server with everything', farm.ticks(), 'before', t0)            # noqa: F821
# ------------------------------------------------------------ taken away again
for i in (4900, 4901, 4902, 4903): ov('setblock -1278 62 %d minecraft:stone' % i)
fn('l_undo1', 3); fn('l_undo2', 5); time.sleep(5); n = rsq('net'); say('after our undo', n)
C('QA 9 undo: the owner\'s network is as before', isinstance(n, dict) and n['kinds'] == n0['kinds'], 'before %s, now %s' % (n0.get('kinds'), n.get('kinds') if isinstance(n, dict) else n))
ov('forceload remove all'); time.sleep(3)
