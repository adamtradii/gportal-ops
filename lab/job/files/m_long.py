"""m_long.py (farm driver): everything on, two hours of game time, a restart in the middle; args: [minutes per half]"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
half = int(args[0]) if args else 60; J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json')
s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']
W = fa.W; a = W((20, 0, 0)); s.cmd('forceload add %d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])); time.sleep(4)
t.build(J); time.sleep(5); t.lever(*ALL)
for i in range(half // 10): t.period(12000, 'half 1, %d' % (10 * i + 10))
farm.again('stop'); s = farm.srv; t.s = s; time.sleep(5)
for i in range(half // 10): t.period(12000, 'half 2, %d' % (10 * i + 10))
r = t.table(); ok = [x for x in r if x[3] < 0.85 * x[2]]
farm.check('QA 7 every line makes what the picture says (at least 85 %)', not ok, ok or 'all')
z = t.rows[-1]; farm.check('QA 8 engines feed themselves', z['engine'] > 100000 and z['cross'] != 0, 'engine tank %d mB at the end, hall tank %d mB, load %d of %d' % (z['engine'], z['hall'], z['stress'], z['capacity']))
farm.check('nothing stops', not any(q['off'] for q in t.rows), [q['off'] for q in t.rows if q['off']])
farm.check('nothing piles up', all(not q['pile'] and q['lying'] < 40 for q in t.rows), [(q['label'], q['lying'], q['pile']) for q in t.rows])
farm.check('the farm arm is there', all(q['arm'] == 1 for q in t.rows), [q['arm'] for q in t.rows])
s.cmd('forceload remove %d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])); time.sleep(2)
