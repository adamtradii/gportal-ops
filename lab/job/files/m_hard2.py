"""m_hard2.py (driver, version 2): power cuts while everything runs; the tank runs dry with nobody near, the land falls asleep for a day; somebody comes, pours ten buckets by hand: does everything go on"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']; W = fa.W
box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])
def on(): global s; s = farm.srv; t.s = s; time.sleep(4)
s.cmd('forceload add ' + box); time.sleep(4); t.build(J); time.sleep(4); t.lever(*ALL); s.cmd('forceload remove ' + box); t.period(12000, 'first 10'); t.period(12000, '20')
def same(name, a, b):
    keep = lambda r: {n: round(sum(q.values())) for n, q in r['made'].items() if n not in ('food', 'cardboard', 'wheat')}
    x, y = keep(a), keep(b); bad = {n: (x[n], y.get(n)) for n in x if y.get(n, 0) < 0.8 * x[n]}
    farm.check(name, not bad and not b['off'] and b['cross'] != 0 and b['arm'] == 1, 'made before %s, after %s; off %s, arm %d, load %d of %d' % (x, y, b['off'], b['arm'], b['stress'], b['capacity']))
ref = t.rows[-1]
s.ask('save-all flush', 'Saved the game', 200); farm.again('crash'); on(); say('after cut 1:', t.guard()); same('power cut 1 (just saved): everything goes on', ref, t.period(12000, 'after cut 1'))
t.wait_ticks(300); farm.again('crash'); on(); say('after cut 2:', t.guard()); same('power cut 2 (nothing saved for a while): everything goes on', ref, t.period(12000, 'after cut 2'))
bad = t.compare(J, t.look()); farm.check('all blocks still stand after the cuts', not bad, bad[:10])
# dry tank with nobody near
near = '%d %d %d' % W((2, 1, -8)); s.cmd('tp Tester 3000 100 3000'); time.sleep(6); t.lever('biodiesel'); t.fuel(0, 0); time.sleep(1); t.fuel(0, 0); fa.sprint(s, 5000); time.sleep(1); m = s.size(); s.cmd('execute if loaded %d %d %d run say FIELD LOADED' % W((45, 9, 0))); time.sleep(2); awake = 'FIELD LOADED' in s.text(m)
g = fa.gametime(s); fa.sprint(s, 24000); say('nobody near, no fuel: field loaded %s, then %d ticks go by' % (awake, fa.gametime(s) - g))
s.cmd('gamemode survival Tester', 'effect give Tester minecraft:resistance infinite 4 true', 'tp Tester ' + near); time.sleep(8); g0 = t.guard(); say('somebody comes:', g0)
for i in range(10): s.cmd('item replace entity Tester weapon.mainhand with createdieselgenerators:biodiesel_bucket'); time.sleep(.15); l = s.ask('lab use Tester %d %d %d' % W((5, 2, -8)), r'LAB .*uses|failed', 15)
fa.sprint(s, 2400); g1 = t.guard(); say('two minutes after 10 buckets by hand:', g1); farm.check('dry tank, land asleep for a day, then 10 buckets by hand: engine, farm arm and both chunk loaders start by themselves', g0['cross'] == 0 and g1['cross'] != 0 and g1['arm_speed'] != 0 and all(abs(v) == 120 for v in g1['loaders']), g1)
t.lever('biodiesel'); t.fuel(100000, 0); time.sleep(3); s.cmd('gamemode creative Tester'); t.period(6000, 'full again'); same('tank full again: everything goes on by itself', ref, t.period(12000, 'after the dry tank'))
L = t.look(); bad = t.compare(J, L); farm.check('all blocks still stand at the end', not bad, bad[:10])
