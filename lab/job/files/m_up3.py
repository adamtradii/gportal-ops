"""m_up3.py (driver): the step from version 2 to version 3 on a factory that stands and RUNS: nothing stops, nothing is lost; typed twice; with the arm standing; with the fuel low; power cut right after it"""
import os, sys, time, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
H = os.path.dirname(os.path.abspath(__file__)); J2, J3 = H + '/factory.json', H + '/factory3.json'; U = json.load(open(H + '/up3.json')); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']; W = fa.W; P = fa.P
LAMPS = [(8, 6, -4), (8, 6, -2)]; BEAR = '%d %d %d' % W((49, 9, 0))
def signs(L):
    """[signs that are not white and glowing], [signs whose words differ from the list]"""
    j = json.load(open(J3)); dark = []; words = []
    for x, y, z, k in j['cells']:
        q = j['palette'][k]
        if 'wall_sign' not in q['state']: continue
        p = P((x, y, z)); f = L.T.get(p, {}).get('front_text', {}); w = fa.snbt(q['nbt'])['front_text']
        if f.get('color') != 'white' or f.get('has_glowing_text') != 1: dark.append(p)
        if f.get('messages') != w['messages']: words.append((p, f.get('messages'), w['messages']))
    return dark, words
def arm():
    q = 'execute positioned %s run data get entity @e[type=create:stationary_contraption,sort=nearest,limit=1] ' % BEAR; l = s.ask(q + 'UUID', r'has the following entity data|No entity', 15) or ''; a = s.ask(q + 'Angle', r'has the following entity data|No entity', 15) or ''
    return l.split('data:')[-1].strip(), (re.findall(r'data: ([-\d.]+)f', a) or ['?'])[0]
def plants(L): return sum(b.split('[')[0] in ('minecraft:wheat', 'minecraft:potatoes') for b in L.B.values())
def improve(label, ticks=40, fn='improve'):
    """types it and reads the bearing's speed 40 ticks long"""
    m = s.size(); fa.ticks(s); s.cmd('data get block %s Speed' % BEAR, gap=0.05); s.cmd('function flab:' + fn, gap=0.0)
    for i in range(ticks): s.cmd('data get block %s Speed' % BEAR, gap=0.05)
    time.sleep(1.2); v = [float(q) for q in re.findall(r'following block data: ([-\d.]+)f', s.text(m))]; k = fa.ticks(s); say('%s: speed of the farm bearing, reading after reading: %s | longest tick %s ms' % (label, v, k.get('max'))); return v, k
box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2]); s.cmd('forceload add ' + box); time.sleep(3)
t.build(J2); t.lever(*ALL); t.period(6000, 'first 5'); r0 = t.period(12000, 'version 2, 10')
L0 = t.look(); a0 = arm(); g0 = t.guard(L0); n0 = plants(L0); d, w = signs(L0); say('before: arm %s, plants %d, dark signs %d, %s' % (a0, n0, len(d), g0))
v, k = improve('typed while everything runs'); L1 = t.look(); a1 = arm(); g1 = t.guard(L1); bad = t.compare(J3, L1); d, w = signs(L1); st = t.state(L1)
say('after: arm %s, plants %d, %s, lying %d %s' % (a1, plants(L1), g1, st['lying'], st['pile']))
farm.check('typed on the running factory: every block as in version 3, all signs white and glowing with the same words', not bad and not d and not w, '%d blocks wrong %s, %d signs dark %s, words changed %s' % (len(bad), bad[:4], len(d), d[:4], w[:2]))
farm.check('the farm arm goes on (the same arm, no more than 5 ticks without power), plants, load, tanks as before', a0[0] == a1[0] and sum(x == 0 for x in v) <= 5 and v[-1] == v[0] and plants(L1) >= n0 - 3 and g1['load'] == g0['load'] and st['arm'] == 1, 'arm %s -> %s, readings without power %d, plants %d -> %d, load %s -> %s' % (a0, a1, sum(x == 0 for x in v), n0, plants(L1), g0['load'], g1['load']))
r1 = t.period(12000, 'after the step, 10')
def same(name, a, b):
    keep = lambda r: {n: round(sum(q.values())) for n, q in r['made'].items() if n not in ('food', 'cardboard', 'wheat')}; x, y = keep(a), keep(b); bad = {n: (x[n], y.get(n)) for n in x if y.get(n, 0) < 0.85 * x[n]}
    farm.check(name, not bad and not b['off'] and b['cross'] != 0 and b['arm'] == 1, 'made before %s, after %s; off %s, arm %d, load %d of %d' % (x, y, b['off'], b['arm'], b['stress'], b['capacity']))
same('ten minutes later: the same goods as before', r0, r1)
v, k = improve('typed a second time'); L2 = t.look(); ch = [(p, L1.B[p], L2.B[p]) for p in [tuple(P(tuple(q[:3]))) for q in U['blocks']] if L1.B[p] != L2.B[p]]; farm.check('typed a second time: nothing changes, the arm does not even stop', 0.0 not in v and not ch and not t.compare(J3, L2) and not signs(L2)[0], 'readings without power %d, changed %s' % (v.count(0.0), ch))
# fuel guard and the two lamps
lit = lambda L: [L.prop(p, 'lit') for p in LAMPS] + [L.prop((7, 6, -3), 'lit')]
def at(mb, n=60): t.fuel(mb, 0); t.wait_ticks(n); L = t.look(); return lit(L), t.guard(L)
a, b, c = at(120000), at(39000), at(81000); farm.check('fuel low (39 buckets): both new lamps burn with the red one; at 120 and 81 buckets all three are dark', a[0] == ['false'] * 3 and b[0] == ['true'] * 3 and c[0] == ['false'] * 3 and b[1]['bays_off'] == 8 and c[1]['bays_off'] == 0, '%s %s %s' % (a[0], b[0], c[0]))
# typed while the fuel is low
s.cmd('function flab:back'); t.wait_ticks(20); at(39000); s.cmd('function flab:improve'); t.wait_ticks(5); L = t.look(); x = lit(L); y = at(120000)[0]; farm.check('typed while the fuel is low: the new lamps burn at once, and go out with the red one', x == ['true'] * 3 and y == ['false'] * 3, '%s then %s' % (x, y))
# arm stopped by its lever
t.lever('farm arm'); t.wait_ticks(20); s.cmd('function flab:back'); t.wait_ticks(20); L = t.look(); say('back to version 2 with the arm standing: shafts', L.B[(49, 8, 4)], 'arm', arm()); s.cmd('function flab:improve'); t.wait_ticks(20); L = t.look(); z = L.speed((49, 9, 0)); t.lever('farm arm'); t.wait_ticks(40); L = t.look(); bad = t.compare(J3, L)
farm.check('typed while the arm stands: it stays still, and turns again when the lever is on', z == 0 and L.speed((49, 9, 0)) == v[0] and not bad, 'speed %s then %s, blocks wrong %s, arm %s' % (z, L.speed((49, 9, 0)), bad[:4], arm()))
# power cut
s.cmd('function flab:back'); t.wait_ticks(20); s.ask('save-all flush', 'Saved the game', 200); s.cmd('function flab:improve'); time.sleep(1); farm.again('crash'); s = farm.srv; t.s = s; time.sleep(4); L = t.look(); say('after the power cut one second later: %d cells not version 3 yet, arm %s' % (len(t.compare(J3, L)), arm()))
s.cmd('function flab:improve'); t.wait_ticks(40); L = t.look(); bad = t.compare(J3, L); d, w = signs(L); farm.check('power cut one second after it, typed again: all is there', not bad and not d and not w and t.state(L)['arm'] == 1, '%s %s' % (bad[:4], d[:4])); r2 = t.period(12000, 'after the power cut, 10'); same('after the power cut: the same goods', r0, r2)
