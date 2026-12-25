"""m_v3.py (driver): FIRST build of version 3 on the complete server: every block and every sign right, half an hour with everything on, lamps with low fuel, clean restart, a little more"""
import os, sys, time, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import mlib, fa
H = os.path.dirname(os.path.abspath(__file__)); J = H + '/factory3.json'; s = farm.srv; from server import say
t = mlib.T(s, farm.r, say, farm.check); ALL = ['iron', 'copper', 'zinc', 'gold', 'alloy', 'gravel', 'sand', 'glass', 'farm arm', 'food', 'biodiesel', 'bone meal']; P = fa.P
def signs(L):
    j = json.load(open(J)); bad = []
    for x, y, z, k in j['cells']:
        q = j['palette'][k]
        if 'wall_sign' in q['state']:
            p = P((x, y, z)); f = L.T.get(p, {}).get('front_text', {}); w = fa.snbt(q['nbt'])['front_text']
            if (f.get('color'), f.get('has_glowing_text'), f.get('messages')) != ('white', 1, w['messages']): bad.append((p, f))
    return bad
L = t.build(J); b = signs(L); farm.check('56 signs white and glowing, words right', not b, b[:3]); t.lever(*ALL); t.period(6000, 'first 5')
for i in range(3): t.period(12000, 'minute %d' % (15 + 10 * i))
st = t.rows[-1]; made = {n: round(sum(q.values())) for n, q in st['made'].items()}; want = {'iron': 52, 'copper': 106, 'zinc': 40, 'alloy': 52, 'gravel': 66, 'sand': 66, 'glass': 66}
farm.check('version 3 makes the goods of the picture, load as before', all(made.get(n, 0) >= .85 * v for n, v in want.items()) and st['arm'] == 1 and not st['off'] and st['stress'] == 19660, '%s, load %s of %s, longest tick %s ms' % (made, st['stress'], st['capacity'], st['longest']))
lit = lambda L: [L.prop(p, 'lit') for p in ((8, 6, -4), (8, 6, -2), (7, 6, -3))]
def at(mb): t.fuel(mb, 0); t.wait_ticks(60); L = t.look(); return lit(L), t.guard(L)['bays_off']
a, b, c = at(120000), at(39000), at(120000); farm.check('low fuel: the two big lamps burn with the red one', a == (['false'] * 3, 0) and b == (['true'] * 3, 8) and c == (['false'] * 3, 0), '%s %s %s' % (a, b, c))
farm.again('stop'); s = farm.srv; t.s = s; time.sleep(5); r = t.period(12000, 'after a restart, 10'); L = t.look(); bad = t.compare(J, L); farm.check('after a clean restart everything goes on, all blocks and signs right', not bad and not signs(L) and r['arm'] == 1 and not r['off'], '%s %s' % (bad[:4], signs(L)[:2]))
