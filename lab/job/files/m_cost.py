"""m_cost.py (farm driver): QA 10: ms per tick before the factory, with every lever off, with everything on, and what each line costs. args: [ticks per look]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
n = int(args[0]) if args else 6000; J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json')
s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']; W = fa.W
s.cmd('forceload add %d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])); time.sleep(4)
def cost(label, n=n):
    if label.startswith('on'): t.empty()
    fa.ticks(s); fa.sprint(s, n); k = fa.ticks(s); say('COST %-40s %6.2f ms per tick (%d ticks, longest %.0f)' % (label, k['mean'], k['ticks'], k['max'])); return k['mean']
cost('warming up', 2000); c0 = [cost('before the factory'), cost('before the factory')]; t.build(J); time.sleep(5); off, on = [cost('off')], []
for i in range(3):
    t.lever(*ALL); on.append(cost('on, everything')); t.lever(*ALL); off.append(cost('off'))
m = lambda v: sum(v) / len(v)
farm.check('QA 10 ms per tick', m(on) - m(c0) < 3, 'before %s, built and off %s, everything on %s: the factory costs %.2f ms standing, %.2f ms running' % (['%.2f' % v for v in c0], ['%.2f' % v for v in off], ['%.2f' % v for v in on], m(off) - m(c0), m(on) - m(c0)))
s.cmd('forceload remove %d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])); time.sleep(2)
