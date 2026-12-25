"""m_colony.py (driver, complete server, colony of 25): what do the two chunk loaders do to the colony while nobody is there? args: [loader|control] [minutes far] [minutes offline]
owner near 10 min > owner online but 4,000 blocks away > nobody online > owner back 10 min. Before and after each part: every colonist (health, food, place, what he does), every creature in the held chunks, what is loaded, ms per tick."""
import os, sys, time, json, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
kind = args[0] if args else 'loader'; far, off = int(args[1]) if len(args) > 1 else 120, int(args[2]) if len(args) > 2 else 60
J = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'factory.json'); s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); W = fa.W; box = '%d %d %d %d' % (W((-8, 0, 0))[0], W((0, 0, -14))[2], W((62, 0, 0))[0], W((0, 0, 14))[2]); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']
if kind == 'loader': s.cmd('forceload add ' + box); time.sleep(4); t.build(J); t.lever(*ALL); s.cmd('forceload remove ' + box); time.sleep(2)
HELD = (-1264, 4912, -1185, 4959); inside = lambda x, z: HELD[0] <= x <= HELD[2] and HELD[1] <= z <= HELD[3]
SPOT = {'field': (-1201, 52, 4920), 'engine room': (-1247, 43, 4932), 'one chunk west of the held land': (-1280, 60, 4930), 'middle of the colony': None}
def loaded(p):
    m = s.size(); s.cmd('execute if loaded %d %d %d run say YES LOADED' % p); time.sleep(.6); return 'YES LOADED' in s.text(m)
def snap(n):
    f = t.p('people-%s.json' % n); s.ask('lab list ' + f, r'LAB list|failed', 60); j = json.load(open(f))[0]; P = {c['id']: c for c in j['citizens']}; q = t.p('land-%s.txt' % n)
    s.ask('dress ents -1290 -60 4886 -1160 200 4985 ' + q, r'DRESS ents|failed', 60); E = collections.Counter(); hurt = []
    for l in open(q).read().split('\n'):
        w = l.split('\t')
        if len(w) > 3 and inside(float(w[1]), float(w[3])): E[w[0]] += 1
    pos = lambda c: tuple(map(int, c['at'].split())) if c.get('at') else None; there = [c for c in P.values() if pos(c)]; held = [c for c in there if inside(pos(c)[0], pos(c)[2])]
    if SPOT['middle of the colony'] is None: SPOT['middle of the colony'] = tuple(map(int, j['center'].split()))
    say('SNAP %s: colony %s, %d people, %d with a body in loaded land, %d of them in the held chunks; health %.1f..%.1f, food %.1f..%.1f mean %.2f, happiness %s; loaded: %s' % (n, j['state'], len(P), len(there), len(held), min([c['health'] for c in there] or [0]), max([c['health'] for c in there] or [0]), min(c['saturation'] for c in P.values()), max(c['saturation'] for c in P.values()), sum(c['saturation'] for c in P.values()) / len(P), j.get('happiness'), {k: loaded(v) for k, v in SPOT.items()}))
    say('      creatures in the held chunks: %s' % dict(E.most_common(14))); return P, E
def run(label, minutes):
    out = []
    for i in range(max(1, minutes // 30)):
        n = min(30, minutes) * 1200; fa.ticks(s); fa.sprint(s, n, 1500); k = fa.ticks(s); out.append(k['mean']); say('%s, %d minutes: %.2f ms per tick, longest %.0f' % (label, (i + 1) * min(30, minutes), k['mean'], k['max']))
    return out
m0 = s.size(); say(kind, 'difficulty and rules:', [s.ask(c, p, 10) for c, p in (('difficulty', 'difficulty is'), ('gamerule doMobSpawning', 'doMobSpawning'), ('gamerule doDaylightCycle', 'doDaylightCycle'))])
near = run('owner in his base', 10); a, ea = snap('1-near'); s.cmd('lab as Tester tp @s 3000 100 3000'); time.sleep(5); fr = run('owner online, 4,000 blocks away', 30); snap('2-away'); fr = run('owner far, colony asleep', far); b, eb = snap('3-far')
s.cmd('lab leave Tester'); time.sleep(3); of = run('nobody online', off); c, ec = snap('4-offline'); L = t.look() if kind == 'loader' else None
if L: g = t.guard(L); farm.check('QA 14 nobody online: the factory goes on', g['cross'] != 0 and g['tank'] > 99000 and all(abs(v) == 120 for v in g['loaders']), g)
s.cmd('lab join Tester survival', 'op Tester'); time.sleep(1); s.cmd('effect give Tester minecraft:resistance infinite 4 true', 'lab as Tester tp @s -1180.5 69 4862.5'); time.sleep(8); bk = run('owner back', 10); d, ed = snap('5-back'); log = s.text(m0)
died = [l.strip()[-200:] for l in log.split('\n') if ' died' in l or 'was slain' in l or 'starved' in l or 'raid' in l.lower() and 'colony' in l.lower()][:12]
low = [(q['name'].split()[0], a[i].get('health'), q.get('health'), a[i]['saturation'], q['saturation']) for i, q in d.items() if i in a and (q.get('health', 20) or 20) < (a[i].get('health', 20) or 20) - 4]
farm.check('the colony is unharmed after %d minutes without its owner (%d far, %d nobody online), %s' % (30 + far + off, 30 + far, off, kind), len(d) == len(a) and not low, 'people %d -> %d -> %d -> %d; food mean near %.1f, far %.1f, offline %.1f, back %.1f; worse health: %s; lines: %s' % (len(a), len(b), len(c), len(d), *[sum(q['saturation'] for q in z.values()) / len(z) for z in (a, b, c, d)], low, died))
MON = lambda E: {k: v for k, v in E.items() if k.split(':')[1] in ('zombie', 'skeleton', 'creeper', 'spider', 'enderman', 'witch', 'husk', 'drowned', 'slime', 'phantom', 'zombie_villager', 'cave_spider', 'silverfish')}
farm.check('monsters in the held chunks', True, 'near %s, far %s, offline %s, back %s' % tuple(MON(E) for E in (ea, eb, ec, ed)))
farm.check('ms per tick, %s' % kind, True, 'owner near %s, far %s, nobody online %s, back %s' % tuple(['%.2f' % v for v in z] for z in (near, fr, of, bk)))
