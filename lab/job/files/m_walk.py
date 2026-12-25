"""m_walk.py (driver): QA 13. Builds the version with the walkways, 30 minutes with everything on (the same numbers as before), then the test player walks to 30 parts. args: [minutes]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
m = int(args[0]) if args else 30; J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); W = fa.W; box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2]); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']
s.cmd('forceload add ' + box); time.sleep(4); t.build(J); t.lever(*ALL)
for i in range(m // 10): t.period(12000, 'everything on, %d' % (10 * i + 10))
r = t.table(); low = [x for x in r if x[3] < 0.85 * x[2]]; farm.check('QA 13 / QA 7 same numbers as the picture with the walkways in (at least 85 %)', not low, low or 'all'); farm.check('nothing piles up', all(not q['pile'] and q['lying'] < 40 for q in t.rows), [(q['label'], q['lying'], q['pile']) for q in t.rows]); L = t.look(); bad = t.compare(J, L); farm.check('all blocks still stand', not bad, bad[:10])
# the arm stands: the lever at the field, then the walk; the arm is anywhere
m0 = s.size(); s.cmd('gamemode survival Tester', 'effect give Tester minecraft:resistance infinite 4 true'); l = s.ask('lab use Tester %d %d %d' % W((38, 11, -1)), r'LAB .*uses|failed', 15); t.wait_ticks(40); L = t.look(); farm.check('the lever at the field stops the arm', L.speed((49, 9, 0)) == 0 and L.prop((42, 3, 10), 'powered') == 'true', (l or '')[-150:])
s.ask('fwalk', 'FWALK start', 15); e = s.wait(r'FWALK (done|FAILED)', 300, m0); lines = [q[q.index('FWALK'):] for q in s.text(m0).split('\n') if 'FWALK' in q]
for q in lines: say(q[:300])
farm.check('QA 13 the test player walks from the lift stop to every part of the list and touches it (no jump, no flight)', bool(e) and ' 0 bad' in e, (e or 'no answer')[-120:]); s.cmd('gamemode creative Tester'); s.ask('lab use Tester %d %d %d' % W((38, 11, -1)), r'LAB .*uses|failed', 15); t.wait_ticks(40); farm.check('lever back: the arm turns again', t.look().speed((49, 9, 0)) != 0, '')
s.cmd('forceload remove ' + box); time.sleep(2)
