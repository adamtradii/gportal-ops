"""Checks the working machines of a finished .blueprint without the game: python src/machinecheck.py [filter] [-v]
- shafts: every wheel, crank and pump turns, and no wheel is driven two ways round at once (the game breaks such a block)
- pipes: every pump finds a tank on both sides within 16 pipes, no pipe has an open end (it would spill)
- switches look at a tank and touch a clutch; the pumpjack holds together, touches nothing else and hangs right above its well
- people: every door is walked through from both sides, every lever, sign, filling plate and the big bearing of the pumpjack is seen from a place that is reached on foot, within a player's arm (4.5 blocks)"""
import collections, sys
from paths import OUT, files
from bp import load
from engine import MACH
C, G, T = 'create:', 'createdieselgenerators:', 'tfmg:'
SIX = {'north': (0, 0, -1), 'south': (0, 0, 1), 'east': (1, 0, 0), 'west': (-1, 0, 0), 'up': (0, 1, 0), 'down': (0, -1, 0)}
BACK = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east', 'up': 'down', 'down': 'up'}
AXIS = {'north': 'z', 'south': 'z', 'east': 'x', 'west': 'x', 'up': 'y', 'down': 'y'}; PLUS = {'south', 'east', 'up'}
step = lambda c, d: tuple(c[i]+SIX[d][i] for i in range(3))
MEK = 'mekanism:basic_mechanical_pipe'
REACH, SMALL = 16, (C+'cogwheel', C+'mechanical_pump')
class F:
    def __init__(s, p):
        n, (s.w, s.h, s.d), b = load(p); pal = [(str(x['Name']), {k: str(v) for k, v in x.get('Properties', {}).items()}) for x in n['palette']]
        s.b = {(x, y, z): pal[int(b[y, z, x])] for y in range(s.h) for z in range(s.d) for x in range(s.w) if pal[int(b[y, z, x])][0] not in ('minecraft:air', 'structurize:blocksubstitution')}
        s.te = {(int(t['x']), int(t['y']), int(t['z'])): t for t in n['tile_entities']}
    def n(s, c): return s.b.get(c, ('', {}))[0]
    def p(s, c): return s.b.get(c, ('', {}))[1]
    def all(s, *names): return sorted(c for c, (n, p) in s.b.items() if n in names)
    def axis(s, c): return s.p(c).get('axis') or AXIS[s.p(c)['facing']]
    def shaft(s, c, d):
        """does the block at c have a shaft on its side d?"""
        n = s.n(c)
        if n in (C+'shaft', C+'cogwheel', C+'large_cogwheel', C+'clutch'): return s.axis(c) == AXIS[d]
        if n == C+'gearbox': return s.axis(c) != AXIS[d]
        return n in (G+'large_diesel_engine', G+'pumpjack_crank') and AXIS[s.p(c)['facing']] == AXIS[d]
    def takes(s, c, d):
        """does the block at c take or give fluid on its side d?"""
        n, p = s.b.get(c, ('', {}))
        if n.endswith('fluid_tank') or n in (G+'distillation_tank', T+'flarestack'): return True          # not a Mekanism pipe: a Create pump or pipe gives it nothing
        return n == G+'pumpjack_hole' and AXIS[d] != 'y' and p[d] == 'true' or n == G+'large_diesel_engine' and d == 'up' and p['pipe'] == 'true' or n == C+'spout' and d != 'down'
    def pipe(s, c): return 'pipe' in s.n(c) and 'down' in s.p(c) and s.n(c) in MACH
def turning(s, closed):
    """speed of every kinetic block (sign = way round), the rules of Create's RotationPropagator. closed: clutches pass"""
    out = []; V = {}; src = {}; Q = collections.deque()
    for c in s.all(G+'large_diesel_engine'): V[c] = 1; Q.append(c)
    def mod(c, d):                                                        # a gearbox turns some of its sides the other way round
        if s.n(c) != C+'gearbox' or c not in src: return 1
        q = src[c]; return (1 if d == q else -1) if AXIS[d] == AXIS[q] else (-1 if (d in PLUS) == (q in PLUS) else 1)
    while Q:
        c = Q.popleft()
        if s.n(c) == C+'clutch' and not closed: continue
        for d in SIX:
            q = step(c, d); m = 0
            if s.shaft(c, d) and s.shaft(q, BACK[d]): m = mod(c, d)*(mod(q, BACK[d]) if q in V else 1)
            elif s.n(c) in SMALL and s.n(q) in SMALL and s.axis(c) == s.axis(q) != AXIS[d]: m = -1
            if not m: continue
            if q not in V: V[q] = V[c]*m; src[q] = BACK[d]; Q.append(q)
            elif V[q] != V[c]*m and src.get(c) != d: out.append(f'gears fight at {q}: {s.n(q)} is driven the other way round by {c}')
    return V, out
def trace(s, start, d):
    """from a pump along the pipes: the tanks at the ends"""
    ends, bad = [], []; q = step(start, d)
    if s.takes(q, BACK[d]): return [(q, 0)], bad
    if not (s.pipe(q) and s.p(q)[BACK[d]] == 'true'): return ends, [f'nothing to pump at {q} ({s.n(q) or "air"})']
    D = {q: 1}; Q = collections.deque([q])
    while Q:
        c = Q.popleft()
        for e in SIX:
            if s.p(c)[e] != 'true': continue
            o = step(c, e)
            if o == start and BACK[e] == d or o in D: continue
            if s.pipe(o) and s.p(o)[BACK[e]] == 'true': D[o] = D[c]+1; Q.append(o)
            elif s.takes(o, BACK[e]): ends.append((o, D[c]))
            elif s.n(o) == C+'mechanical_pump' and AXIS[s.p(o)['facing']] == AXIS[e]: bad.append(f'two pumps on one pipe: {start} and {o}')
            else: bad.append(f'open end: pipe {c} towards {e} ({s.n(o) or "air"})')
    far = [c for c, k in D.items() if k > REACH]
    if far: bad.append(f'{len(far)} pipes further than {REACH} from the pump, e.g. {far[0]}')
    return ends, bad
def tank(s, c):
    """name of a tank: kind and all its blocks' lowest corner"""
    n = s.n(c); seen = {c}; Q = [c]
    while Q:
        q = Q.pop()
        for d in SIX:
            o = step(q, d)
            if o not in seen and s.n(o) == n and 'tank' in n and (n != G+'distillation_tank' or AXIS[d] != 'y'): seen.add(o); Q.append(o)
    lo = tuple(min(q[i] for q in seen) for i in range(3)); return n.split(':')[1], lo, len(seen)
def jack(s):
    out = []
    for piv in s.all(G+'pumpjack_bearing'):
        f = s.p(piv)['facing']; hub = step(piv, f); ax = AXIS[f]
        if s.n(hub) != C+'radial_chassis' or s.axis(hub) != ax: out.append(f'no radial chassis in front of the pivot {piv}'); continue
        i = {'x': 0, 'z': 2}[ax]; beam = {hub}; Q = [hub]
        while Q:
            c = Q.pop()
            for d in SIX:
                q = step(c, d)
                if AXIS[d] == ax or q in beam or q not in s.b: continue
                if sum((q[k]-hub[k])**2 for k in range(3)) > 8.5**2: out.append(f'{s.n(q)} at {q} touches the beam but is out of reach of the chassis'); continue
                beam.add(q); Q.append(q)
        for c in list(beam):
            if s.n(c) == C+'linear_chassis':
                for d in SIX:
                    if AXIS[d] == s.axis(c) and step(c, d) in s.b: beam.add(step(c, d))
        kinds = collections.Counter(s.n(c) for c in beam); heads = [c for c in beam if s.n(c) == G+'pumpjack_head']; rears = [c for c in beam if s.n(c) == G+'pumpjack_bearing_b']
        if len(heads) != 1: out.append(f'{len(heads)} heads on the beam')
        good = {q: [c for c in rears if AXIS[s.p(c)['facing']] == q] for q in 'xz'}
        if any(len(v) != 1 for v in good.values()): out.append(f'rear bearings: wants one along x and one along z, has {[(c, s.p(c)["facing"]) for c in rears]}')
        for c in rears:
            if s.n((c[0], c[1]-3, c[2])) != G+'pumpjack_crank': out.append(f'no crank three below {c}')
        if any(c[1] < 0 or c[1] <= 3 for c in beam): out.append('beam lower than head height')
        for c in heads:
            q = (c[0], c[1]-1, c[2])
            while q in beam: q = (q[0], q[1]-1, q[2])
            top = q
            while q not in s.b and q[1] >= 0: q = (q[0], q[1]-1, q[2])
            if s.n(q) != G+'pumpjack_hole': out.append(f'under the head {c} is {s.n(q)} instead of the well')
            if q == top: out.append('the head touches the well')
        out.append(('beam', len(beam), dict(kinds)))
    for c in s.all(G+'pumpjack_hole'):
        q = (c[0], c[1]-1, c[2]); k = 0
        while s.pipe(q) and s.p(q)['up'] == s.p(q)['down'] == 'true': q = (q[0], q[1]-1, q[2]); k += 1
        if not k or s.n(q) != 'minecraft:bedrock': out.append(f'well {c}: {k} pipes, then {s.n(q)} instead of bedrock')
    return out
def people(p):
    """what somebody on foot gets to: -> problems, info, {kind: [(cell, place to stand)]} (cells of the file)"""
    from check import S, walk, kind
    s = S(p); seen = walk(s); K = {}; out, info, spots = [], [], collections.defaultdict(list); inside = [c for c in seen if 0 <= c[0] < s.w and 0 <= c[2] < s.d]
    def free(c):
        if c not in K: K[c] = kind(s.at(*c)) in ('O', 'H')
        return K[c]
    def sees(f, c, reach, front):
        """from the eyes of somebody who stands at f to any point of the block c, nothing solid between; front: only from the side it looks to"""
        for ex, ez in ((.5, .5), (.3, .5), (.7, .5), (.5, .3), (.5, .7)):
            e = (f[0]+ex, f[1]+1.62, f[2]+ez)
            if front and sum((e[i]-c[i]-.5)*SIX[front][i] for i in range(3)) < .3: continue
            for u in (.1, .5, .9):
                for v in (.1, .5, .9):
                    for w in (.1, .5, .9):
                        if .5 not in (u, v, w) and (u, v, w).count(.1)+(u, v, w).count(.9) == 3: continue
                        t = (c[0]+u, c[1]+v, c[2]+w); d = [t[i]-e[i] for i in range(3)]; l = sum(q*q for q in d)**.5
                        if l > reach: continue
                        n = int(l*12)+1; ok = True
                        for i in range(n+1):
                            q = tuple(int((e[k]+d[k]*i/n)//1) for k in range(3))
                            if q == c: break
                            if not free(q): ok = False; break
                        if ok: return True
        return False
    def want(name, c, reach, front=None):
        near = sorted((sum((f[i]-c[i])**2 for i in range(3)), f) for f in seen if abs(f[0]-c[0]) <= 5 and abs(f[2]-c[2]) <= 5 and -6 <= f[1]-c[1] <= 2)
        f = next((f for _, f in near if sees(f, c, reach, front)), None)
        if f is None: out.append(f'{name} {c}: nobody on foot gets near enough')
        else: spots[name].append((c, f))
    for c in s.find(lambda k, q: k == 'lever' or k.endswith('_button')): want('lever', c, 4.5)
    for c in s.find(lambda k, q: k == 'depot'): want('filling plate', c, 4.5)
    for c in s.find(lambda k, q: k.endswith('_sign')): want('sign', c, 4.5, s.at(*c)[1].get('facing'))
    for c in s.find(lambda k, q: k == 'pumpjack_bearing'): want('start bearing', c, 4.5)
    for c in s.find(lambda k, q: k.endswith('_door') and q['half'] == 'lower' or k.endswith('_fence_gate')):
        q = s.at(*c)[1]; d = SIX[q['facing']]; a, b = (c[0]+d[0], c[1], c[2]+d[2]), (c[0]-d[0], c[1], c[2]-d[2]); bad = [e for e in (a, c, b) if e not in seen]
        if bad: out.append(f'{s.k(c)} {c}: nobody gets to {bad}')
        else: spots['door or gate'] += [(c, a), (c, b)]
    stand = {(x, s.g+1, z) for x in range(s.w) for z in range(s.d) if free((x, s.g+1, z)) and free((x, s.g+2, z)) and not free((x, s.g, z))}; lost = sorted((x, z) for x, _, z in stand-set(seen))
    info.append(f'on foot: {len(inside)} places; '+', '.join(f'{len(v)} x {k}' for k, v in spots.items())+(f'; closed to everybody (ground floor): {lost}' if lost else '')); return out, info, spots
def check(p):
    s = F(p); out, info = [], []
    if not any(n.startswith((C, G)) for n, _ in s.b.values()): return None, None
    for closed in (True, False):
        V, bad = turning(s, closed); out += bad
    V, _ = turning(s, True)
    for c in s.all(C+'shaft', C+'cogwheel', C+'gearbox', C+'clutch', C+'mechanical_pump', G+'pumpjack_crank'):
        if c not in V: out.append(f'{s.n(c)} {c} stands still')
    info.append(f'{len(V)} turning blocks')
    for c in s.all(C+'mechanical_pump'):
        f = s.p(c)['facing']; a, b1 = trace(s, c, BACK[f]); z, b2 = trace(s, c, f); out += [f'pump {c}: {m}' for m in b1+b2]
        if not b1+b2: info.append(f'pump {c} {f}: '+', '.join(f'{tank(s, q)[0]} {tank(s, q)[1]}' for q, _ in a)+'  ->  '+', '.join(f'{tank(s, q)[0]} {tank(s, q)[1]} after {k} pipes' for q, k in z))
        if {tank(s, q)[:2] for q, _ in a} & {tank(s, q)[:2] for q, _ in z}: out.append(f'pump {c} pumps in a circle')
    for c in s.all(C+'stockpile_switch'):
        q = step(c, {'floor': 'down', 'ceiling': 'up', 'wall': s.p(c)['facing']}[s.p(c)['target']]); near = [d for d in SIX if s.n(step(c, d)) == C+'clutch']
        if 'tank' not in s.n(q): out.append(f'switch {c} looks at {s.n(q)}')
        if not near: out.append(f'switch {c} touches no clutch')
        t = s.te.get(c); cap = tank(s, q)[2]*8000
        if t is None or not 0 < float(t['OffBelowAmount']) < float(t['OnAboveAmount']) <= cap: out.append(f'switch {c}: amounts do not fit the tank of {cap} mB')
        else: info.append(f'switch {c} at {tank(s, q)[1]}: on {float(t["OnAboveAmount"])/cap:.0%}, off {float(t["OffBelowAmount"])/cap:.0%}, inverted {int(t["Inverted"])}')
    seen = set()
    for c in s.all(G+'large_diesel_engine'):                                  # an engine drinks through one pulling pipe out of a tank above it, never through a pump that it has to turn itself
        q = step(c, 'up'); t = step(q, 'up'); con = [int(i) for i in s.te[q].get('connection', [])] if q in s.te else []
        if s.n(q) != MEK or con != [0, 2, 0, 0, 0, 0] or 'tank' not in s.n(t): out.append(f'engine {c}: wants a pulling pipe and a tank above it, has {s.n(q)} {con} and {s.n(t)}')
        else: info.append(f'engine {c} drinks out of {tank(s, t)}, start stock {sum(int(v["TankContent"]["Fluid"]["amount"]) for k, v in s.te.items() if "TankContent" in v and tank(s, k) == tank(s, t))} mB'); seen.add(q)
    #                                                                           pipelines: one product each, out of a small tank that one pump fills, up to the edge of the lot
    for c in s.all(MEK):
        if c in seen: continue
        line = {c}; Q = [c]
        while Q:
            q = Q.pop()
            for d in SIX:
                o = step(q, d)
                if o not in line and s.n(o) == MEK: line.add(o); Q.append(o)
        seen |= line; pull = [q for q in sorted(line) if q in s.te and [int(i) for i in s.te[q].get('connection', [])] == [2]*6]; heads = {tank(s, step(q, d)) for q in line for d in SIX if 'tank' in s.n(step(q, d))}
        feed = [q for q in s.all(C+'mechanical_pump') for o, _ in trace(s, q, s.p(q)['facing'])[0] if tank(s, o) in heads]; drawn = {tank(s, step(q, d)) for q in pull for d in SIX if 'tank' in s.n(step(q, d))}
        if len(heads) != 1 or drawn != heads or len(pull) != 1: out.append(f'pipeline at {c}: wants one pipe that pulls out of one tank, has {pull} at {sorted(heads)}')
        if len(feed) != 1: out.append(f'the head tank of the pipeline at {c} is filled by {len(feed)} pumps')
        end = [q for q in sorted(line) if q[0] in (0, s.w-1) or q[2] in (0, s.d-1)]
        if not end: out.append(f'pipeline at {c} does not reach the edge of the lot')
        info.append(f'pipeline of {len(line)} blocks out of the head tank {sorted(heads)}, filled by the pump {feed}, ends at {end}')
    for m in jack(s): (info if isinstance(m, tuple) else out).append(m if isinstance(m, str) else str(m))
    b, i, _ = people(p); out += b; info += i
    return sorted(set(out)), info
if __name__ == '__main__':
    flt = [a for a in sys.argv[1:] if a != '-v']; n = bad = 0
    for p in files():
        if flt and not any(f in p for f in flt): continue
        o, i = check(p)
        if o is None: continue
        n += 1; bad += bool(o); print('FAIL' if o else 'ok  ', p[len(OUT)+1:-10]); [print('     -', m) for m in o]
        if '-v' in sys.argv: [print('      ', m) for m in i]
    print(n, 'buildings with machines checked,', bad, 'with problems')
