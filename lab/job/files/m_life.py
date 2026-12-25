"""m_life.py (farm driver): light and monsters at midnight, animals and people put everywhere, who dies, who is stuck; fire"""
import os, sys, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']; W, P = fa.W, fa.P
box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2])
s.cmd('forceload add ' + box); time.sleep(4); L = t.build(J); air = lambda p: L.name(p) in ('minecraft:air', 'minecraft:lever', 'minecraft:spruce_wall_sign', 'minecraft:wheat', 'minecraft:potatoes', 'createdeco:industrial_iron_catwalk_railing', 'createdeco:industrial_iron_ladder', 'createdeco:yellow_industrial_iron_lamp')
cells = [p for p, b in L.B.items() if 0 <= p[0] <= 61 and 0 <= p[1] <= 13 and air(p) and not air((p[0], p[1] - 1, p[2])) and L.name((p[0], p[1] - 1, p[2])) not in ('minecraft:lava', 'minecraft:water')]
q, a = t.p('spawn-in.txt'), t.p('spawn-out.txt'); open(q, 'w').write('\n'.join('%d %d %d' % W(p) for p in cells))
s.cmd('gamerule doDaylightCycle false', 'time set 18000', 'gamerule doMobSpawning true'); time.sleep(3)
s.ask('dress spawn %s %s' % (q, a), 'DRESS spawn|failed', 300); l = open(a).read().split('\n'); real = [x for x in l if 'SPAWN' in x]; stopped = [x for x in l if x.endswith('stopped')]
farm.check('no monster can appear inside at midnight', not real, '%d places asked, a monster could appear at %d, dark enough but stopped by a torch rule at %d: %s %s' % (len(cells), len(real), len(stopped), [P(tuple(map(int, x.split('\t')[0].split()))) for x in real][:12], [P(tuple(map(int, x.split('\t')[0].split()))) for x in stopped][:12]))
s.cmd('gamerule doDaylightCycle true'); t.lever(*ALL); t.period(12000, 'a night with everything on, 10'); t.period(12000, '20')
inside = lambda E: [e for e in E if 0.5 < e[1][0] < 61 and 0 < e[1][1] < 14 and abs(e[1][2] - .5) < 12]
mobs = [e for e in inside(t.ents()) if e[0] not in ('minecraft:item', 'create:stationary_contraption', 'minecraft:player')]; farm.check('nobody has come in during the night', not mobs, [(e[0], tuple(round(v, 1) for v in e[1])) for e in mobs][:10])
# animals and people put everywhere a body can stand
s.cmd('gamerule doMobSpawning false'); spots = {'engine room': (2, 1, 3), 'engine room east': (6, 1, 5), 'corridor': (10, 1, 0), 'corridor end': (35, 1, 0), 'deck iron west': (10, 3, 6), 'deck iron east': (14, 3, 6), 'deck gravel': (17, 3, -6), 'deck alloy': (10, 3, -6), 'pour steps iron': (9, 6, 5), 'hall north': (41, 1, -9), 'hall south': (50, 1, 7), 'hall middle': (40, 1, 0), 'kitchen': (49, 1, 2), 'bone meal roof': (50, 6, -4), 'walkway vault': (52, 5, -3), 'walkway east': (54, 5, 1), 'walkway kitchen': (50, 5, 5), 'tank top': (43, 5, -4), 'pour steps gold': (30, 6, 6), 'farm door': (38, 10, -4), 'ring west': (38, 10, 2), 'ring north': (47, 10, -11), 'ring east': (60, 10, 1), 'ring south': (50, 10, 11), 'field edge': (39, 10, 9), 'ring corner': (59, 10, -9)}
who = ['minecraft:cow', 'minecraft:villager', 'minecraft:chicken']
for n, p in spots.items():
    for k in who: w = W(p); s.cmd('summon %s %.1f %d %.1f {Tags:["mtest"],CustomName:\'"%s"\',PersistenceRequired:1b}' % (k, w[0] + .5, w[1], w[2] + .5, n.replace(' ', '_') + '_' + k[10:]), gap=0.02)
time.sleep(2); m0 = s.size(); start = {e[2]: e[1] for e in t.ents() if e[0] in who}; t.period(12000, 'with %d animals and people inside, 10' % len(start)); t.period(12000, '20')
end = {e[2]: e[1] for e in t.ents() if e[0] in who}; dead = sorted(set(start) - set(end)); lines = [x.strip()[-160:] for x in s.text(m0).split('\n') if any(d in x for d in dead)][:20]
farm.check('nobody dies in the factory (cow, villager, chicken at %d places, 20 minutes)' % len(spots), not dead, 'missing: %s; lines %s' % (dead, lines))
open(t.p('animals.txt'), 'w').write('\n'.join('%s %s -> %s' % (n, tuple(round(v, 1) for v in start[n]), n in end and tuple(round(v, 1) for v in end[n])) for n in sorted(start)))
s.cmd('kill @e[tag=mtest]'); time.sleep(1); L = t.look(); bad = t.compare(J, L); fire = [p for p, b in L.B.items() if 'fire' in b.split('[')[0] and 'camp' not in b]
farm.check('no fire, and every block still stands', not bad and not fire, 'fire %s, wrong %s' % (fire[:5], bad[:12]))
s.cmd('forceload remove ' + box); time.sleep(2)
