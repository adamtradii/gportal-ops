"""mlib.py: test steps for the factory, the same on the small lab and on the farm. s = server (cmd, ask, wait, size, text), out = folder for files, tell(text), check(name, ok, text)"""
import collections, json, os, re, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fa
from extras import LEVERS, OUTPUTS
CH = {n: c for n, c, i in OUTPUTS}
CLUTCH = {'iron': (13, 4, 9), 'copper': (20, 4, 9), 'zinc': (27, 4, 9), 'gold': (34, 4, 9), 'glass': (34, 4, -9), 'alloy': (13, 4, -9), 'gravel': (20, 4, -9), 'sand': (27, 4, -9), 'biodiesel': (46, 4, -9), 'bone meal': (48, 4, -9), 'food': (46, 4, 9), 'farm arm': (42, 3, 10)}
PAPER = {'iron': {'iron_ingot': 26, 'iron_nugget': 26}, 'copper': {'copper_ingot': 53, 'copper_nugget': 53}, 'zinc': {'zinc_ingot': 20, 'zinc_nugget': 20}, 'gold': {'gold_ingot': 13, 'gold_nugget': 13, 'electrum_nugget': 13}, 'alloy': {'andesite_alloy': 26, 'crushed_raw_iron': 26},
         'gravel': {'gravel': 66}, 'sand': {'sand': 66}, 'glass': {'glass': 66}, 'cardboard': {'cardboard': 500 / 60}, 'food': {'baked_potato': 550 / 60}}
class T:
    def __init__(self, s, out, tell=print, check=None):
        self.s, self.out, self.tell = s, out, tell; self.check = check or (lambda n, ok, t: tell('%s %s: %s' % ({True: 'PASS', False: 'FAIL', None: 'INFO'}[ok], n, t))); self.n = 0; self.total = collections.defaultdict(collections.Counter); self.tk = 0; self.rows = []
    def p(self, n): return os.path.join(self.out, n)
    def look(self, name=None):
        self.n += 1; f = self.p('dump.json'); L = fa.look(self.s, f)
        if name: os.replace(f, self.p('dump-%s.json' % name))
        else: os.remove(f)
        return L
    def ents(self, *a, **k): return fa.ents(self.s, self.p('ents.txt'), *a, **k)
    def wait_ticks(self, n):
        t = fa.gametime(self.s)
        while fa.gametime(self.s) < t + n: time.sleep(0.1)
    # ---- build with the plain pack
    def build(self, folder, gap=None):
        s, W = self.s, fa.W; a, b = W((-8, 0, -14)), W((62, 0, 14)); s.cmd('forceload add %d %d %d %d' % (a[0], a[2], b[0], b[2])); time.sleep(3); fa.ticks(s)
        for f, w in (('dig', 5), ('solid', 5), ('loose', 5), ('machine', 5), ('small', 5), ('liquid', 45), ('plant', 5), ('engine', 5)):
            s.cmd('function flab:' + f); self.wait_ticks(w)
        for l in json.load(open(folder))['optional_liquids']: s.cmd('setblock %d %d %d %s' % (*l['at'], l['kind']))
        time.sleep(4); k = fa.ticks(s); L = self.look('built'); bad = self.compare(folder, L)
        self.check('built with plain setblock lines', not bad, '%d cells wrong %s; longest tick %s ms (whole steps in one tick)' % (len(bad), bad[:6], k.get('max'))); return L
    def compare(self, folder, L):
        j = json.load(open(folder)); bad = []; liq = {tuple(l['at']): 'minecraft:' + l['kind'] if ':' not in l['kind'] else l['kind'] for l in j['liquids'] + j['optional_liquids']}
        par = lambda s: (s.split('[')[0], dict(q.split('=') for q in s[s.index('[') + 1:-1].split(',')) if '[' in s else {}); SOFT = {'moisture', 'age', 'leaves', 'stage', 'level', 'powered', 'lit', 'open', 'transmitting'}
        ok = {('minecraft:air', 'create:crushing_wheel_controller'), ('minecraft:air', 'minecraft:water'), ('create:shaft', 'createdieselgenerators:powered_engine_shaft'), ('minecraft:air', 'minecraft:bamboo'), ('minecraft:bamboo', 'minecraft:bamboo_sapling')}
        gone = {tuple(c) for c in j.get('moving', [])} if L.T.get((49, 9, 0), {}).get('Running') else set()          # the arm turns: its cells are an entity now
        for x, y, z, k in j['cells']:
            if (x, y, z) in gone: continue
            p = fa.P((x, y, z)); n, q = par(liq.get((x, y, z)) or j['palette'][k]['state']); m, r = par(L.B.get(p, '?'))
            if (n, m) in ok: continue
            if n != m or any(r.get(a) != b for a, b in q.items() if a not in SOFT): bad.append((p, n, L.B.get(p)))
        return bad
    # ---- levers with a player's hand
    def lever(self, *names, who='Tester'):
        for n in names:
            p = next(c for c, t in LEVERS if t.startswith(n)); l = self.s.ask('lab use %s %d %d %d' % (who, *fa.W(p)), r'LAB .*uses|failed', 15) or ''
            m = re.search(r'powered=(true|false)', l); self.tell('lever %s: now %s' % (n, {'true': 'OFF', 'false': 'ON'}.get(m and m.group(1), l[-120:])))
    # ---- fuel guard
    BAYS = ('iron', 'copper', 'zinc', 'gold', 'glass', 'alloy', 'gravel', 'sand')
    def fuel(self, mb, hall=None):
        """sets the engine tank (and the hall tank) to so many mB of biodiesel"""
        for c, v in (((6, 1, -9), mb), ((42, 1, -5), hall)):
            if v is not None: self.s.cmd('data merge block %d %d %d {TankContent:{Fluid:{id:"createdieselgenerators:biodiesel",amount:%d}}}' % (*fa.W(c), v) if v else 'data remove block %d %d %d TankContent' % fa.W(c))          # merging an empty compound would change nothing
    def guard(self, L=None):
        L = L or self.look(); net = L.networks(); return dict(tank=sum(a for _, a in L.fluid((6, 1, -9))), hall=sum(a for _, a in L.fluid((42, 1, -5))), bays_off=sum(L.prop(CLUTCH[n], 'powered') == 'true' for n in self.BAYS), engine2_off=L.prop((7, 4, 2), 'powered') == 'true', lamps=[L.prop(p, 'lit') == 'true' for p in ((4, 3, -9), (7, 6, -3))], bay_lamps=sum(L.prop((x, 4, z), 'lit') == 'true' for x in (12, 19, 26, 33) for z in (9, -9)), cross=L.speed((3, 4, 0)), load=max([q[4] for v in net.values() for q in v] or [0]), capacity=max([q[5] for v in net.values() for q in v] or [0]), loaders=[L.speed((5, 5, 10)), L.speed((39, 5, 10))], arm_speed=L.speed((49, 9, 0)))
    # ---- numbers
    def chests(self, L):
        out = {}
        for n, p in CH.items(): out[n] = L.items(p) + L.items((p[0] + 1, p[1], p[2]))
        return out
    def empty(self):
        for n, p in CH.items():
            for h in (0, 1): self.s.cmd('data merge block %d %d %d {Items:[]}' % fa.W((p[0] + h, p[1], p[2])), gap=0.01)
    def vault(self, L):
        v = collections.Counter()
        for x in range(46, 52):
            for y in (6, 7):
                for z in (-1, 0): v += L.items((x, y, z))
        return v
    def state(self, L):
        E = self.ents(); lie = collections.Counter((e[2], tuple(int(v // 1) for v in e[1])) for e in E if e[0] == 'minecraft:item'); net = L.networks()
        return dict(engine=sum(a for _, a in L.fluid((6, 1, -9))), hall=sum(a for _, a in L.fluid((42, 1, -5))), engines=[L.speed((5, 4, -2)), L.speed((5, 4, 2))], cross=L.speed((3, 4, 0)), stress=max([q[4] for v in net.values() for q in v] or [0]), capacity=max([q[5] for v in net.values() for q in v] or [0]),
                    off=[n for n, p in CLUTCH.items() if L.prop(p, 'powered') == 'true'], lying=sum(lie.values()), pile=[k for k, v in lie.items() if v >= 6], vault=dict(self.vault(L)), arm=sum('contraption' in e[0] for e in E), who=sorted({e[0] for e in E if e[0] not in ('minecraft:item', 'create:stationary_contraption', 'minecraft:player')}))
    def period(self, ticks, label='', empty=True, limit=900):
        """lets `ticks` go by as fast as it goes; chests are read and emptied before and after"""
        s = self.s
        if empty: self.empty()
        A = self.look(); a = self.chests(A); t0 = fa.gametime(s); fa.ticks(s); l = fa.sprint(s, ticks, limit); k = fa.ticks(s); t1 = fa.gametime(s); B = self.look(); b = self.chests(B); m = (t1 - t0) / 1200.0; r = {}
        for n in CH:
            d = {i: b[n].get(i, 0) - a[n].get(i, 0) for i in set(a[n]) | set(b[n])}; self.total[n].update({i: v for i, v in d.items() if v}); r[n] = {i.split(':')[1]: round(v / m, 1) for i, v in sorted(d.items()) if v}
        self.tk += t1 - t0; st = self.state(B); row = dict(label=label, ticks=t1 - t0, ms=k.get('mean'), longest=k.get('max'), made=r, **st); self.rows.append(row)
        self.tell('%s %5.1f min %5.2f ms (longest %4.0f) | %s' % (label, m, k.get('mean', 0), k.get('max', 0), ' | '.join('%s %s' % (n, '+'.join('%g' % v for v in q.values())) for n, q in r.items() if q)))
        self.tell('      engine tank %d, hall tank %d mB, engines %s, cross %s, load %d of %d, off: %s, lying %d %s, vault %s, arm %d, others %s' % (st['engine'], st['hall'], st['engines'], st['cross'], st['stress'], st['capacity'], st['off'] or 'none', st['lying'], st['pile'], st['vault'], st['arm'], st['who']))
        json.dump(self.rows, open(self.p('rows.json'), 'w')); return row
    def table(self):
        m = self.tk / 1200.0; out = []
        for n, w in PAPER.items():
            for i, v in w.items():
                have = sum(q for k, q in self.total[n].items() if k.split(':')[1] == i) / m; out.append((n, i, round(v, 1), round(have, 1)))
        self.tell('over %.0f minutes: line, goods, picture, measured per minute' % m)
        for r in out: self.tell('   %-10s %-18s %6s %6s' % r)
        return out
