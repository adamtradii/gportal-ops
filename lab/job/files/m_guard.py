"""m_guard.py (driver): QA 14. The fuel guard (40 / 80 buckets), start from an almost empty tank, a dry tank filled by a player's hand, then nobody near for two hours of game time and a restart with nobody near. args: [minutes with nobody near]"""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
far = int(args[0]) if args else 120; J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); W = fa.W; box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2]); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']
s.cmd('forceload add ' + box); time.sleep(4); L = t.build(J); say('guard after the build', t.guard()); t.lever(*ALL); time.sleep(2); say('guard, levers on', t.guard()); t.period(12000, 'first 10'); ref = t.period(12000, '20'); s.cmd('forceload remove ' + box); time.sleep(2)
def at(mb, n=60, hall=None): t.fuel(mb, hall); t.wait_ticks(n); g = t.guard(); say('tank set to %d:' % mb, g); return g
a = at(41000); b = at(39500); c = at(79000); d = at(81000)
farm.check('QA 14 fuel guard: over 40 buckets everything runs, under 40 the eight bays and the second engine stop and both red lamps burn, they stay off up to 80, then all start again', a['bays_off'] == 0 and not a['engine2_off'] and b['bays_off'] == 8 and b['engine2_off'] and all(b['lamps']) and b['cross'] != 0 and b['arm_speed'] != 0 and c['bays_off'] == 8 and d['bays_off'] == 0 and not d['engine2_off'] and not any(d['lamps']) and d['capacity'] > 24000, [a, b, c, d])
farm.check('one engine alone carries farm, fuel plant and both loaders', b['load'] < b['capacity'], 'load %d of %d' % (b['load'], b['capacity']))
# almost empty: one bucket, nothing in the hall
at(1000, 60, 0); up = []
for i in range(24):
    z = t.period(12000, 'from ONE bucket, %d min' % (10 * i + 10)); g = t.guard(); up.append((10 * i + 10, z['engine'], z['hall'], g['bays_off']))
    if g['bays_off'] == 0: break
farm.check('QA 14 almost empty tank (1 bucket): it comes back by itself, no hand', up[-1][3] == 0, 'minutes, engine tank, hall tank, bays off: %s' % up)
# dry
s.cmd('execute if loaded %d %d %d run say FIELD LOADED' % W((45, 9, 0))); t.fuel(0, 0); fa.sprint(s, 2400); g = t.guard(); say('dry tank:', g)
x, y, z = W((2, 1, -8)); s.cmd('gamemode survival Tester', 'tp Tester %.1f %d %.1f' % (x + .5, y, z + .5)); time.sleep(2)
for i in range(10): s.cmd('item replace entity Tester weapon.mainhand with createdieselgenerators:biodiesel_bucket'); time.sleep(.15); l = s.ask('lab use Tester %d %d %d' % W((5, 2, -8)), r'LAB .*uses|failed', 15); i or say(l and l[-260:])
time.sleep(1); g2 = t.guard(); say('after 10 buckets by hand (survival):', g2); fa.sprint(s, 1200); g3 = t.guard(); say('a minute later:', g3)
farm.check('QA 14 dry tank: a player in survival pours 10 buckets into the hatch, the engine starts by itself', g['cross'] == 0 and 9000 <= g2['tank'] <= 10100 and g3['cross'] != 0 and g3['arm_speed'] != 0, [g['cross'], g2['tank'], g3['tank'], g3['cross']]); s.cmd('gamemode creative Tester'); t.fuel(100000, 0); farm.srv.cmd('tp Tester -1230 71 4932'); time.sleep(2); t.period(12000, 'filled again')
# nobody near: only the two chunk loaders keep the land awake
s.cmd('tp Tester 3000 100 3000'); time.sleep(5); near = t.period(12000, 'warming up, player 4,000 blocks away'); rows = []
for i in range(far // 30): s.ask('execute if loaded %d %d %d run say FIELD LOADED' % W((45, 9, 0)), 'FIELD LOADED', 5) or say('FIELD NOT LOADED'); rows.append(t.period(36000, 'nobody near, %d min' % (30 * i + 30)))
farm.check('QA 14 nobody within 128 blocks for %d minutes: crops grow, are cut and planted again, biodiesel is made, the tank does not go down' % far, all(r['engine'] >= 99000 and sum(r['made']['food'].values()) + sum(r['made']['cardboard'].values()) > 0 and not r['off'] for r in rows) and rows[-1]['hall'] + rows[-1]['engine'] > near['hall'] + near['engine'], [(r['engine'], r['hall'], r['made']['food'], r['made']['cardboard'], r['off']) for r in rows])
say('stop', s.stop(120)) if False else None
farm.again('stop'); s = farm.srv; t.s = s; time.sleep(4); s.cmd('tp Tester 3000 100 3000'); time.sleep(5); s.ask('execute if loaded %d %d %d run say FIELD LOADED' % W((45, 9, 0)), 'FIELD LOADED', 5) or say('FIELD NOT LOADED'); r = t.period(36000, 'after a restart, nobody near')
farm.check('after a restart with nobody near it goes on', r['engine'] >= 99000 and not r['off'] and r['cross'] != 0 and sum(r['made']['food'].values()) > 0, r['made'])
L = t.look(); bad = t.compare(J, L); farm.check('all blocks still stand', not bad, bad[:10])
