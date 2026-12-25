"""m_hard.py (farm driver): power cuts while everything runs, nobody near for an hour (land kept loaded), land asleep, one engine without fuel, empty tank and fuel again"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']; W = fa.W
box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])
def on(): global s; s = farm.srv; t.s = s; time.sleep(4)
s.cmd('forceload add ' + box); time.sleep(4); t.build(J); time.sleep(4); t.lever(*ALL); t.period(12000, 'first 10'); t.period(12000, '20'); t.period(12000, '30')
def same(name, a, b):
    keep = lambda r: {n: round(sum(q.values())) for n, q in r['made'].items() if n not in ('food', 'cardboard', 'wheat')}
    x, y = keep(a), keep(b); bad = {n: (x[n], y.get(n)) for n in x if y.get(n, 0) < 0.8 * x[n]}
    farm.check(name, not bad and not b['off'] and b['cross'] != 0 and b['arm'] == 1, 'made before %s, after %s; off %s, arm %d, load %d of %d' % (x, y, b['off'], b['arm'], b['stress'], b['capacity']))
ref = t.rows[-1]
s.ask('save-all flush', 'Saved the game', 200); farm.again('crash'); on(); same('power cut 1 (just saved): everything goes on', ref, t.period(12000, 'after cut 1'))
t.wait_ticks(300); farm.again('crash'); on(); same('power cut 2 (nothing saved for a while): everything goes on', ref, t.period(12000, 'after cut 2'))
bad = t.compare(J, t.look()); farm.check('all blocks still stand after the cuts', not bad, bad[:10])
s.cmd('tp Tester 3000 100 3000'); time.sleep(6); far = t.period(36000, 'player 4,000 blocks away, land kept loaded, 30'); far = t.period(36000, 'player far, 60')
same('nobody near, land kept loaded: the foundry goes on', ref, far)
s.cmd('forceload remove ' + box); time.sleep(3); g = fa.gametime(s); fa.sprint(s, 24000); say('asleep for %d ticks' % (fa.gametime(s) - g))
s.cmd('forceload add ' + box); s.cmd('lab as Tester tp @s -1180.5 69 4862.5'); time.sleep(8); same('land asleep for a day, then somebody comes: everything goes on', ref, t.period(12000, 'awake again'))
# no fuel at all, then fuel again: does it start without a hand?
c = W((6, 1, -9)); s.cmd('data merge block %d %d %d {TankContent:{}}' % c); t.lever('biodiesel', 'bone meal'); fa.sprint(s, 3000); L = t.look(); say('without fuel: engines %s %s, cross shaft %s' % (L.speed((5, 4, -2)), L.speed((5, 4, 2)), L.speed((3, 4, 0))))
s.cmd('data merge block %d %d %d {TankContent:{Fluid:{id:"createdieselgenerators:biodiesel",amount:64000}}}' % c); fa.sprint(s, 1200); t.lever('biodiesel', 'bone meal'); same('tank ran dry, then fuel again: everything goes on by itself', ref, t.period(12000, 'after dry tank'))
L = t.look(); bad = t.compare(J, L); farm.check('all blocks still stand at the end', not bad, bad[:10])
s.cmd('forceload remove ' + box); time.sleep(2)
