"""m_full.py (driver): QA 7: every chest full: every bay stands by itself, nothing on the floor, lamps burn; chests emptied: all go on. Then QA 15: food with a full hall tank and with the hall tank emptied all the time; every plant is planted again. args: [minutes per part]"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
from extras import OUTPUTS
m = int(args[0]) if args else 60; J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); W = fa.W; box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2]); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']
BAY = ('iron', 'copper', 'zinc', 'gold', 'glass', 'alloy', 'gravel', 'sand')
s.cmd('forceload add ' + box); time.sleep(4); t.build(J); t.lever(*ALL); t.period(12000, 'first 10'); ref = t.period(12000, '20')
def fill(n, frac=1.0):
    c, items = next((c, i) for b, c, i in OUTPUTS if b == n)
    for h in (0, 1): s.cmd('data merge block %d %d %d {Items:[%s]}' % (*W((c[0] + h, c[1], c[2])), ','.join('{Slot:%db,id:"%s",count:%d}' % (k, items[k % len(items)], 64) for k in range(27))), gap=0.02)
for n in BAY: fill(n)
t.wait_ticks(60); a = t.period(24000, 'every bay chest full', empty=False); L = t.look(); g = t.guard(L); made = {n: a['made'][n] for n in BAY}
farm.check('QA 7 chests full for 20 minutes: nothing is made, nothing on the floor', not any(made.values()) and not a['pile'] and a['lying'] < 40, 'made %s, lying %d %s, smelting bays stopped by their chest switch: %d of 5, lamps %d' % (made, a['lying'], a['pile'], sum(L.prop(mlib.CLUTCH[n], 'powered') == 'true' for n in BAY[:5]), g['bay_lamps']))
t.empty(); t.wait_ticks(200); b = t.period(12000, 'chests empty again'); low = {n: (sum(ref['made'][n].values()), sum(b['made'][n].values())) for n in BAY if sum(b['made'][n].values()) < 0.85 * sum(ref['made'][n].values())}
farm.check('QA 7 chests emptied: every bay goes on by itself', not low, low or {n: round(sum(b['made'][n].values()), 1) for n in BAY})
# QA 15
plants = lambda L: sum(L.name(p) in ('minecraft:wheat', 'minecraft:potatoes') for p in L.B); n0 = plants(t.look()); food = lambda k: [sum(r['made']['food'].values()) for r in t.rows[-k:]]; k = m // 10; mean = lambda v: sum(v) / len(v)
t.fuel(128000, 288000); [t.period(12000, 'hall tank full, %d' % (10 * i + 10)) for i in range(k)]; full = food(k)
for i in range(k): t.fuel(128000, 40000); t.period(12000, 'hall tank emptied, %d' % (10 * i + 10))
dr = food(k); L = t.look(); n1 = plants(L); bad = t.compare(J, L)
farm.check('QA 15 food (baked potatoes a minute)', mean(dr) > 0, 'hall tank full: %.1f a minute (%s), hall tank emptied to 40 buckets every 10 minutes: %.1f a minute (%s); biodiesel made while emptied: %s mB in the hall tank after each 10 minutes; vault %s' % (mean(full), full, mean(dr), dr, [r['hall'] - 40000 for r in t.rows[-k:]], t.rows[-1]['vault']))
farm.check('QA 15 every cut plant is planted again (wheat and potatoes standing)', n1 == n0 and not bad, 'before %d, after %d; blocks wrong %s' % (n0, n1, bad[:8]))
s.cmd('forceload remove ' + box); time.sleep(2)
