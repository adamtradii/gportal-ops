"""link1.py: driver for the farm: the factory of team MACHINE + the LINK piece on the owner's land. Questions: is everything ONE network with the owner's controller, do goods arrive, do the limits stop the bays,
is the energy enough, what do the heat generators really give, a restart, a power cut."""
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
def sprint(n): m = s.size(); s.cmd('tick sprint %d' % n); s.wait(r'[Ss]print completed|not sprinting', 900, m)
def fn(n, wait=1.0): m = s.size(); ov('function flink:' + n); l = s.wait(r'Executed \d+ command|Running function|Unknown function|rror', 60, m); time.sleep(wait); return l
def rate(sec, what, spr=0):
    a, t = cube(), gt()
    if spr: sprint(spr)
    else: time.sleep(sec)
    b, u = cube(), gt(); k = (b - a) / 2.5 / max(1, u - t); say('%s: cube %.0f -> %.0f J in %d ticks = %+.2f FE a tick' % (what, a, b, u - t, k)); return k
BOX = [min(c[0] for c in J['cells']) - 1, min(c[2] for c in J['cells']) - 1, -1188, 4945]
def load(): ov('forceload add %d %d %d %d' % tuple(BOX)); time.sleep(6)
GENS = [c[:3] for c in J['cells'] if 'heat_generator' in J['palette'][c[3]]['state']]
# ------------------------------------------------------------ before
ov('gamerule doDaylightCycle true'); load(); s.cmd('lab as Tester tp Tester -1266 69 4920'); time.sleep(10)
n0 = rsq('net'); say('the owner\'s network before:', n0); h0 = rsq('has'); say('goods before:', str(h0)[:300])
if not isinstance(n0, dict): C('the probe answers', False, str(n0)); raise SystemExit(0)
k0 = rate(60, 'before, nothing of ours')
base = [farm.ticks() and 0]; time.sleep(30); t0 = farm.ticks(); say('server before', t0)            # noqa: F821
# ------------------------------------------------------------ the power source alone
m = s.size(); fn('l_solid'); fn('l_machine', 3); fn('l_liquid', 3); fn('l_liquid', 3)
bad = [l for l in s.text(m).split('\n') if re.search(r'Could not set|not loaded|rror|Invalid|Expected', l)]; say('lines about trouble:', len(bad), bad[:4])
for g in GENS: say('generator', g, val(g, 'energy_containers'), 'heat', (val(g, 'heat_capacitors') or '')[:200])
time.sleep(20); k1 = rate(60, 'with generators, importers and limit switches (factory not there yet)')
n1 = rsq('net'); say('network with our parts:', n1)
C('the owner\'s controller finds every part', isinstance(n1, dict) and len(n1['importers']) == 11 and len(n1['detectors']) == len(J['limits']) and not n1['off'], 'importers %s of 11, limit switches %s of %d, asleep %s, usage %s FE a tick' % (len(n1.get('importers', [])), len(n1.get('detectors', [])), len(J['limits']), n1.get('off'), n1.get('usage')))
sprint(3000); k2 = rate(0, 'after warming up', 6000); C('the small power source carries the storage network', k2 > 0, '%+.2f FE a tick into the cube with everything of ours on the network (before: %+.2f)' % (k2, k0))
for g in GENS: say('generator', g, val(g, 'energy_containers'), 'heat', (val(g, 'heat_capacitors') or '')[:200])
# ------------------------------------------------------------ the factory
for f, w in (('f_dig', 2), ('f_solid', 2), ('f_loose', 1), ('f_machine', 3), ('f_small', 2), ('l_solid', 1), ('l_machine', 3), ('f_liquid', 5), ('f_plant', 1), ('f_engine', 6)): fn(f, w)
time.sleep(20); n2 = rsq('net'); C('factory built: still one network', isinstance(n2, dict) and len(n2['importers']) == 11 and len(n2['detectors']) == len(J['limits']) and not n2['off'], str(n2)[:600])
# a shelf for the test: the disks of the owner hold no goods in a test world (their list is not in the copy)
SH = (-1278, 62, 4900); ov('setblock %d %d %d refinedstorage:64k_storage_block' % SH); time.sleep(3); say('test shelf', rsq('has'))
LEV = {}
fac = json.load(open(HERE + '/factory.json'))
for l in fac['levers']: LEV[l['starts'].split(' ')[0]] = l['at']
def pull(n): return ask('lab use Tester %d %d %d' % tuple(LEV[n]), r'LAB .*uses|failed', 10).split('LAB ')[-1][:160]
def off(on): return [n for n in LEV if n not in on]
eng = lambda: ask('execute in minecraft:overworld run data get block %d %d %d Speed' % (-1237, 47, 4942), 'block data|no elements|not a', 8)[-60:]
say('levers', LEV); say('shaft at the iron bay', eng())
for n in ('iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm', 'biodiesel', 'bone', 'food', 'wheat'):
    if n in LEV: say('lever', n, pull(n))
t = gt(); sprint(6000); h1 = rsq('has'); say('goods after %d ticks:' % (gt() - t), h1)
its = h1['items'] if isinstance(h1, dict) else {}
want = {l['item'].replace('minecraft:', ''): l for l in J['limits']}
got = {k: its.get(k, 0) for k in want}; C('goods of the bays arrive in the storage', sum(v > 0 for v in got.values()) >= 12, str(got))
json.dump({'before': n0, 'k0': k0, 'k1': k1, 'k2': k2, 'net': n2, 'goods': h1}, open(farm.r + '/link1-a.json', 'w'))          # noqa: F821
# ------------------------------------------------------------ limits: the storage is filled up to just under the limit, then the bays run into it
for l in J['limits']:
    have = its.get(l['item'].replace('minecraft:', ''), 0)
    if have < l['limit'] - 40: s.cmd('rsq put %d %d %d "%s" %d' % (*CTRL, l['item'], int(l['limit'] - 40 - have)))
time.sleep(5); say('filled up to 40 under the limit', rsq('has')); sprint(6000); h2 = rsq('has'); time.sleep(5); n3 = rsq('net'); say('after 6000 ticks', h2, n3); sprint(6000); h3 = rsq('has'); say('after 6000 more ticks', h3)
i2, i3 = h2['items'], h3['items']; over = {k: (i3.get(k, 0), l['limit']) for k, l in want.items() if i3.get(k, 0) > l['limit'] + 130}; grew = {k: i3.get(k, 0) - i2.get(k, 0) for k in want if i3.get(k, 0) - i2.get(k, 0) > 20}
C('the limits hold', not over and not grew, 'more than 130 over the limit: %s; still growing: %s; stored %s' % (over or 'nothing', grew or 'nothing', {k: i3.get(k, 0) for k in want}))
CL = {n: (l['switch'][0], l['switch'][1] + 1, l['switch'][2]) for l in J['limits'] for n in [l['item'].replace('minecraft:', '')] if 'clutch above' in l['stops']}
st = {n: ask('execute in minecraft:overworld if block %d %d %d create:clutch[powered=true]' % c, 'passed|failed', 8)[-12:] for n, c in CL.items()}; say('clutches let go', st)
# something is taken out: the bay goes on
s.cmd('rsq take %d %d %d "minecraft:iron_ingot" 300' % CTRL); s.cmd('rsq take %d %d %d "minecraft:gravel" 300' % CTRL); s.cmd('rsq take %d %d %d "minecraft:baked_potato" 100' % CTRL); time.sleep(2); a = rsq('has')['items']; sprint(4000); b = rsq('has')['items']
C('taken goods are made again', b.get('iron_ingot', 0) > a.get('iron_ingot', 0) + 40 and b.get('gravel', 0) > a.get('gravel', 0) + 100, 'iron %s -> %s, gravel %s -> %s, potatoes %s -> %s in 4000 ticks' % tuple(x for k in ('iron_ingot', 'gravel', 'baked_potato') for x in (a.get(k), b.get(k))))
# ------------------------------------------------------------ stop, power cut
s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); time.sleep(5)
for how in ('stop', 'crash'):
    farm.again(how); s.cmd('lab as Tester tp Tester -1266 69 4920'); time.sleep(25); n = rsq('net')                    # noqa: F821
    C('after a %s: one network, everything awake' % how, isinstance(n, dict) and len(n['importers']) == 11 and len(n['detectors']) == len(J['limits']) and not n['off'], str(n)[:500])
    k = rate(0, 'after a ' + how, 3000); C('after a %s the cube fills' % how, k > 0, '%+.2f FE a tick' % k)
    a = rsq('has')['items']; s.cmd('rsq take %d %d %d "minecraft:sand" 300' % CTRL); time.sleep(1); sprint(3000); b = rsq('has')['items']; C('after a %s goods arrive again' % how, b.get('sand', 0) > a.get('sand', 0) - 300 + 60, 'sand %s -> 300 taken -> %s' % (a.get('sand'), b.get('sand')))
    s.cmd('save-all flush'); s.wait('Saved the game', 200, max(0, s.size() - 300)); time.sleep(5)
farm.ticks(); time.sleep(40); say('server with everything', farm.ticks(), 'before', t0)            # noqa: F821
# ------------------------------------------------------------ taken away again
fn('l_undo1', 3); fn('l_undo2', 5); time.sleep(5); n = rsq('net'); say('after our undo', n)
C('undo: the owner\'s network is as before', isinstance(n, dict) and n['kinds'] == n0['kinds'], 'before %s, now %s' % (n0.get('kinds'), n.get('kinds') if isinstance(n, dict) else n))
ov('forceload remove all'); time.sleep(3)
