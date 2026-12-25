#!/usr/bin/env python3
"""The rides of the turbolift, played offline: a small model of the game runs the pack's own command files, with players who walk, click, sneak, leave and come back at any moment, animals, clean stops and power cuts.

    python3 scripts/turbolift/play_rides.py [file.zip] [plays, e.g. 1-40] [minutes of each play]      without a zip the pack is written fresh; 1-20 and 10 minutes when nothing is said (about 1 minute)
    python3 scripts/turbolift/play_rides.py [file.zip] broken                                       can the model see mistakes at all? Breaks the pack in 18 places, one after the other: which of them show a fault? (a quarter of an hour)

It finds mistakes in the order of things (who may ride when, who gets out). What a block, a client or a mod does is tested in the real game. The rules that must hold in every tick are in check(). No start and no undo runs
here, play_turbolift.py does those; but the factory under station 5 comes and goes (factory() says how), and then the steps of the pack run that take its cabin away. scripts/test_turbolift_pack.py runs a few short plays at every test."""
import collections, copy, json, math, os, pathlib, random, re, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import turbolift_pack as B  # noqa: E402
DOOR = B.DOOR; FILES, ADV, TAGS = {}, {}, {}
ST = {s.n: dict(n=s.n, name=s.name, at=list(s.at), t=s.t, col=s.col, row=s.row, door=[list(s.cell(px, 1 + py, -2)) for (px, py), part in sorted(B.C.PART.items(), key=lambda q: q[1] != 'bottom')], cells=[[*c, q] for c, q in sorted(s.new.items())]) for s in B.ALL}


def load(path):
    """the command files, the zones in which a player wakes a cabin, and the lists of kinds"""
    [q.clear() for q in (FILES, ADV, TAGS)]
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            m = re.match(r'data/turbolift/function/(.*)\.mcfunction$', n)
            if m: FILES['turbolift:' + m[1]] = [l for l in z.read(n).decode().split('\n') if l and not l.startswith('#')]
            m = re.match(r'data/turbolift/advancement/near/(\d+)\.json$', n)
            if m: q = json.loads(z.read(n))['criteria']['near']['conditions']['player'][0]['predicate']['location']['position']; ADV[int(m[1])] = [(q[k]['min'], q[k]['max']) for k in 'xyz']
            m = re.match(r'data/turbolift/tags/(block|entity_type)/(.*)\.json$', n)
            if m: TAGS[m[1], m[2]] = {v if isinstance(v, str) else v['id'] for v in json.loads(z.read(n))['values']}


class Return(Exception):
    def __init__(s, v): s.v = v
SIZE = {'player': (.6, 1.8), 'pig': (.9, .9), 'citizen': (.6, 1.8), 'interaction': (1.55, .27)}
class E:
    __slots__ = ('type', 'pos', 'yaw', 'tags', 'hp', 'name', 'mode', 'sneak', 'go', 'on', 'age', 'mem')
    def __init__(s, type, pos, name=''): s.type, s.pos, s.yaw, s.tags, s.hp, s.name, s.mode, s.sneak, s.go, s.on, s.age, s.mem = type, list(pos), 0., set(), 20, name, 'survival', False, None, True, 0, {}
    def box(s):
        w, h = SIZE.get(s.type, (0, 0)); x, y, z = s.pos; return x - w / 2, y, z - w / 2, x + w / 2, y + h, z + w / 2
def split(t):
    out, cur, d, q = [], '', 0, None
    for c in t:
        if q: cur += c; q = None if c == q else q; continue
        if c in '"\'': q = c
        if c in '{[': d += 1
        if c in '}]': d -= 1
        if c == ' ' and d == 0:
            if cur: out.append(cur)
            cur = ''
        else: cur += c
    return out + ([cur] if cur else [])
def rng(r):
    a, _, b = r.partition('..')
    if '..' not in r: return int(r), int(r)
    return int(a) if a else -10 ** 12, int(b) if b else 10 ** 12
class Ctx:
    __slots__ = ('me', 'pos', 'yaw')
    def __init__(s, me=None, pos=(0., 0., 0.), yaw=0.): s.me, s.pos, s.yaw = me, pos, yaw
class World:
    def __init__(s, seed):
        s.r = random.Random(seed); s.time = 1000; s.score = {}; s.sched = {}; s.forced = set(); s.store = {}; s.ents = []; s.players = {}; s.block = {}; s.log = []; s.fn = {}; s.fault = []; s.jumps = 0; s.loadt = {}; s.n = collections.Counter(); s.up = set()
        for n, S in ST.items():
            for x, y, z, b in S['cells']: s.block[x, y, z] = b
        s.flag = {'turbolift:base run': 0, 'factory:base done': 1, 'factory:base run': 0}; s.fac = dict(st='there', t=s.r.choice((200, 1500, 6000, 10 ** 9)), rock=False)
    # ---- land that is loaded: near a player who is in the game, or held
    def loaded(s, x, z):
        c = (math.floor(x) >> 4, math.floor(z) >> 4)
        if c in s.forced: return s.time >= s.loadt.get(c, 0)
        return any(p.on and abs((math.floor(p.pos[0]) >> 4) - c[0]) <= 5 and abs((math.floor(p.pos[2]) >> 4) - c[1]) <= 5 for p in s.players.values())
    def known(s, x, z):
        """blocks can be asked for two chunks round a chunk that is awake (the game loads them before it wakes the middle one)"""
        return any(s.loaded(x + 16 * a, z + 16 * b) for a in (0, -1, 1, -2, 2) for b in (0, -1, 1, -2, 2))
    # ---- compile once, run often
    def func(s, name):
        if name not in s.fn: s.fn[name] = [s.comp(l) for l in FILES[name]]
        return s.fn[name]
    def call(s, name, c, macro=None):
        s.n['functions'] += 1
        for f in s.func(name) if macro is None else [s.comp(re.sub(r'\$\((\w+)\)', lambda m: str(macro[m[1]]), l.lstrip('$'))) for l in FILES[name]]:
            s.n['commands'] += 1
            try: f(c)
            except Return as r: return r.v
        return 1
    def sel(s, t):
        m = re.match(r'@([aesp])(?:\[(.*)\])?$', t); kind, args = m[1], m[2] or ''; o = [q.split('=', 1) for q in split_comma(args)]; d = collections.defaultdict(list); [d[k].append(v) for k, v in o]
        vol = None
        if any(k in d for k in ('dx', 'dy', 'dz')): vol = [float(d[k][0]) if k in d else None for k in 'xyz'], [float(d.get('d' + k, ['0'])[0]) for k in 'xyz']
        types = d.get('type', []); tags = d.get('tag', []); mode = d.get('gamemode', []); lim = int(d['limit'][0]) if 'limit' in d else None; pred = d.get('predicate', []); known = {'dx', 'dy', 'dz', 'x', 'y', 'z', 'type', 'tag', 'gamemode', 'limit', 'predicate'}; assert set(d) <= known, (t, set(d) - known)
        def typ(e, q):
            neg = q.startswith('!'); q = q.lstrip('!'); full = {'pig': 'minecraft:pig', 'citizen': 'minecolonies:citizen'}.get(e.type, 'minecraft:' + e.type); v = full in TAGS['entity_type', q.split(':')[1]] if q.startswith('#') else full == q; return v != neg
        def ok(e, c):
            if kind == 'a' and e.type != 'player': return False
            if types and not all(typ(e, q) for q in types): return False
            for q in tags:
                if (q.lstrip('!') in e.tags) == q.startswith('!'): return False
            for q in mode:
                if (e.mode == q.lstrip('!')) == q.startswith('!'): return False
            for q in pred: assert q.lstrip('!') == 'turbolift:sneak'; 
            for q in pred:
                if e.sneak == q.startswith('!'): return False
            if vol:
                lo = [c.pos[i] if vol[0][i] is None else vol[0][i] for i in range(3)]; hi = [lo[i] + vol[1][i] + 1 for i in range(3)]; b = e.box()
                if not all(b[i] < hi[i] and b[i + 3] > lo[i] for i in range(3)): return False
            return True
        def pick(c):
            pool = [c.me] if kind == 's' else [p for p in s.players.values() if p.on] if kind == 'a' else s.ents + [p for p in s.players.values() if p.on]
            out = [e for e in pool if e is not None and ok(e, c) and (e.type == 'player' or s.loaded(e.pos[0], e.pos[2]))]; return out[:lim] if lim else out
        return pick
    def coord(s, w):
        def one(v, i): 
            if v.startswith('~'): k = float(v[1:] or 0); return lambda c: c.pos[i] + k
            k = float(v) + (.5 if i != 1 and '.' not in v else 0); return lambda c: k
        if w[0].startswith('^'):
            assert w[0] == '^' and w[1] == '^'; k = float(w[2][1:] or 0)
            def f(c): a = math.radians(c.yaw); return (c.pos[0] - math.sin(a) * k, c.pos[1], c.pos[2] + math.cos(a) * k)          # looks level: enough for the rows? the pitch is in mem
            def g(c):
                a, b = math.radians(c.yaw), math.radians(c.me.mem.get('pitch', 0) if c.me else 0); return (c.pos[0] - math.sin(a) * math.cos(b) * k, c.pos[1] - math.sin(b) * k, c.pos[2] + math.cos(a) * math.cos(b) * k)
            return g
        f = [one(v, i) for i, v in enumerate(w[:3])]; return lambda c: tuple(q(c) for q in f)
    def at(s, x, y, z):
        """the rooms of the factory (x -1249 and more) are rock as long as it is not there"""
        return s.block.get((x, y, z)) or ('minecraft:andesite' if s.fac['rock'] and -1249 <= x <= -1220 and 42 <= y <= 57 and 4900 <= z <= 4945 else 'minecraft:air')
    def solid(s, c): return s.at(*c).split('[')[0] not in ('minecraft:air', DOOR, 'minecraft:spruce_wall_sign')
    def isblock(s, pos, want):
        x, y, z = (math.floor(v) for v in pos)
        if not s.known(x, z): return False
        b = s.at(x, y, z); i = b.split('[')[0]
        if want.startswith('#'):
            q = want.split(':')[1]
            if q == 'hole': return i in ('minecraft:air', 'minecraft:water', 'minecraft:lava')
            return i in TAGS['block', q]
        w = want.split('[')[0]
        if w != i: return False
        return '[' not in want or all(q in b.split('[')[1].rstrip(']').split(',') for q in want.split('[')[1].rstrip(']').split(','))
    def comp(s, line):
        w = split(line); h = w[0]
        if h == 'execute': return s.execute(w[1:])
        if h == 'function':
            if len(w) > 2 and w[2].startswith('{'): return lambda c: s.bad('called: ' + line)                    # i/miss, i/foreign: a block is not as it should be
            if len(w) > 2: assert w[2:4] == ['with', 'storage'], line; return lambda c: s.call(w[1], c, s.store.get(w[4], {}))
            return lambda c: s.call(w[1], c)
        if h == 'return':
            if w[1] == 'run':
                f = s.comp(' '.join(w[2:]))
                def r(c): raise Return(f(c))
                return r
            v = 0 if w[1] == 'fail' else int(w[1])
            def r(c): raise Return(v)
            return r
        if h == 'scoreboard':
            if w[1] == 'objectives': return lambda c: 1
            k = w[3]
            if w[2] == 'set': v = int(w[5]); return lambda c: s.score.__setitem__(k, v) or 1
            if w[2] in ('add', 'remove'): v = int(w[5]) * (1 if w[2] == 'add' else -1); return lambda c: s.score.__setitem__(k, s.score.get(k, 0) + v) or 1
            if w[2] == 'get': return lambda c: s.score[k]
            assert w[2] == 'operation', line; o, b = w[5], w[6]
            def f(c):
                x, y = s.score.setdefault(k, 0), s.score.setdefault(b, 0); s.score[k] = {'=': y, '+=': x + y, '-=': x - y, '*=': x * y}.get(o) if o != '%=' else x % y; return s.score[k]
            return f
        if h == 'schedule':
            if w[1] == 'clear': return lambda c: s.sched.pop(w[2], None) and 1 or 0
            assert w[1] == 'function' and w[4] == 'replace'; d = int(w[3][:-1]) * (20 if w[3].endswith('s') else 1); return lambda c: s.sched.__setitem__(w[2], s.time + d) or 1
        if h == 'setblock':
            pos = tuple(int(v) for v in w[1:4]); st = w[4]
            def f(c):
                if not s.loaded(pos[0], pos[2]) or s.at(*pos) == st: return 0
                s.block[pos] = st; return 1
            return f
        if h == 'forceload':
            q = (int(w[2]) >> 4, int(w[3]) >> 4)
            def f(c):
                if w[1] == 'add':
                    if q in s.forced: return 0
                    was = s.loaded(q[0] * 16, q[1] * 16); s.forced.add(q); s.loadt[q] = s.time + (0 if was else s.r.choice((0, 1, 2, 5, 20, 60, 90))); return 1
                if q in s.forced: s.forced.discard(q); return 1
                return 0
            return f
        if h == 'tag':
            p = s.sel(w[1]); return lambda c: [e.tags.add(w[3]) if w[2] == 'add' else e.tags.discard(w[3]) for e in p(c)] and 1
        if h == 'kill': p = s.sel(w[1]); return lambda c: [s.ents.remove(e) for e in p(c)] and 1
        if h == 'summon':
            pos = s.coord(w[2:5]); tags = re.search(r'Tags:\[([^\]]*)\]', line); tg = set(re.findall(r'"([^"]+)"', tags[1])) if tags else set(); ty = w[1].split(':')[1]
            def f(c):
                q = pos(c)
                if not s.loaded(q[0], q[2]): return 0
                e = E(ty, q); e.tags = set(tg); s.ents.append(e); return 1
            return f
        if h == 'tp':
            p = s.sel(w[1]); pos = s.coord(w[2:5]); yaw = float(w[5][1:]) if len(w) > 5 else None
            def f(c):
                for e in p(c):
                    q = pos(c); d = abs(q[0] - e.pos[0]) + abs(q[2] - e.pos[2]); e.pos = list(q)
                    if yaw is not None: e.yaw = (e.yaw + yaw) % 360
                    s.moved(e, d)
                return 1
            return f
        if h == 'data':
            if w[1] == 'get' and w[2] == 'entity': i = int(w[4][4:-1]); return lambda c: math.floor(c.me.pos[i] * float(w[5]))
            if w[1] == 'merge': p = s.sel(w[3]); return lambda c: 1
            if w[1] == 'remove' or w[1] == 'modify': return lambda c: 1
        if h == 'ride': return lambda c: 0
        if h == 'time': return lambda c: s.time
        if h in ('title', 'playsound', 'advancement', 'effect', 'say'):
            if h == 'title': p = s.sel(w[1]); return lambda c: s.n.update({json.loads(w[3])['text'] if p(c) else '-': 1})
            return lambda c: 1
        raise SystemExit('the model does not know: ' + line[:200])
    def execute(s, w):
        steps = []; i = 0
        while w[i] != 'run':
            k = w[i]
            if k in ('if', 'unless'):
                want = k == 'if'; q = w[i + 1]
                if q == 'score' and w[i + 4] == 'matches': a, (lo, hi) = w[i + 2], rng(w[i + 5]); t = (lambda a, lo, hi: lambda c: a in s.score and lo <= s.score[a] <= hi)(a, lo, hi); i += 6
                elif q == 'score': a, b = w[i + 2], w[i + 5]; assert w[i + 4] == '='; t = (lambda a, b: lambda c: a in s.score and b in s.score and s.score[a] == s.score[b])(a, b); i += 7
                elif q == 'entity': p = s.sel(w[i + 2]); t = (lambda p: lambda c: bool(p(c)))(p); i += 3
                elif q == 'block': pos = s.coord(w[i + 2:i + 5]); t = (lambda pos, b: lambda c: s.isblock(pos(c), b))(pos, w[i + 5]); i += 6
                elif q == 'loaded': pos = s.coord(w[i + 2:i + 5]); t = (lambda pos: lambda c: s.loaded(pos(c)[0], pos(c)[2]))(pos); i += 5
                elif q == 'data' and w[i + 2] == 'storage':
                    k = w[i + 3] + ' ' + w[i + 4].strip('{}').split(':')[0]; t = (lambda k: lambda c: bool(s.flag.get(k, 0)))(k); i += 5                                   # no start or undo runs in the model but the steps of s.factory()
                elif q == 'data' and w[i + 2] == 'entity': assert w[i + 4] == 'Health'; t = lambda c: c.me.type in ('pig', 'citizen', 'player'); i += 5
                else: raise SystemExit('the model does not know the question: ' + ' '.join(w))
                steps.append((lambda t, want: lambda c: [c] if t(c) == want else [])(t, want))
            elif k == 'as': p = s.sel(w[i + 1]); steps.append((lambda p: lambda c: [Ctx(e, c.pos, c.yaw) for e in p(c)])(p)); i += 2
            elif k == 'at': assert w[i + 1] == '@s'; steps.append(lambda c: [Ctx(c.me, tuple(c.me.pos), c.me.yaw)]); i += 2
            elif k == 'positioned': pos = s.coord(w[i + 1:i + 4]); steps.append((lambda pos: lambda c: [Ctx(c.me, pos(c), c.yaw)])(pos)); i += 4
            elif k == 'store':
                if w[i + 2] == 'score': steps.append(('score', w[i + 1], w[i + 3])); i += 5
                else: steps.append(('storage', w[i + 3], w[i + 4], float(w[i + 6]))); i += 7
            else: raise SystemExit('the model does not know: execute ' + ' '.join(w))
        f = s.comp(' '.join(w[i + 1:])); ret = w[i + 1] == 'return'
        def go(c):
            l = [c]; st = []
            for q in steps:
                if isinstance(q, tuple): st.append(q); continue
                l = [n for v in l for n in q(v)]
                if not l: return 0
            r = 0
            for v in l:
                r = f(v)
                for q in st:
                    if q[0] == 'score': s.score[q[2]] = int(r or 0) if q[1] == 'result' else (1 if r else 0)
                    else: s.store.setdefault(q[1], {})[q[2]] = round((r or 0) * q[3], 4)
            return r
        return go
    # ================================================================ the play
    def moved(s, e, d):
        if d < 8: return
        if e.type == 'player':
            s.jumps += 1; n, l = s.where(e)
            if max(abs(a - b) for a, b in zip(e.pos, s.world(1, 0, .05, -3.6))) < .01:                    # brought up to the Great Hall: only from the place of the factory's cabin, and only when it has no way out
                s.jumps -= 1; s.n['brought up'] += 1; e.go = None
                if not s.fac['rock']: s.bad('%s was brought up although the way out is free' % e.name)
                return
            if n == 5 and not s.flag['factory:base done']: s.bad('%s was sent to the factory, which is not there' % e.name)
            if n is None or not (abs(l[0]) < 1.31 and -2.6 < l[2] < 1.31 and abs(l[1]) < .2): s.bad('%s landed at %s' % (e.name, [round(v, 2) for v in e.pos]))
            e.mem['rode'] = s.time
        elif e.type in ('pig', 'citizen') and s.time not in s.up: s.bad('a %s travelled' % e.type)
    def bad(s, t): s.fault.append('tick %d: %s' % (s.time, t)); s.log.append((s.time, 'FAULT ' + t))
    def where(s, e):
        for n, S in ST.items():
            x, y, z = e.pos[0] - S['at'][0] - .5, e.pos[1] - S['at'][1] - 1, e.pos[2] - S['at'][2] - .5
            for _ in range((4 - S['t']) % 4): x, z = -z, x
            if abs(x) < 12 and -20 < z < 12 and abs(y) < 9: return n, (x, y, z)
        return None, None
    def world(s, n, x, y, z):
        S = ST[n]
        for _ in range(S['t']): x, z = -z, x
        return [S['at'][0] + .5 + x, S['at'][1] + 1 + y, S['at'][2] + .5 + z]
    def door(s, n): return s.block.get(tuple(ST[n]['door'][0]), '')
    def isopen(s, n): return 'open=true' in s.door(n)
    def tick(s):
        s.time += 1; c0 = Ctx(); s.factory()
        for f in sorted((f for f, t in s.sched.items() if t <= s.time), key=lambda f: s.sched[f]):
            if s.sched.pop(f, None) is not None: s.call(f, c0)
        for p in list(s.players.values()):
            if p.on: s.live(p)
            elif s.time >= p.mem['back']: p.on = True; p.age = 0; p.mem['in'] = None; s.log.append((s.time, p.name + ' comes back at %s' % (s.where(p),)))
        for p in s.players.values():
            if not p.on: continue
            p.age += 1
            if p.age % 20 == 0:
                for n, b in ADV.items():
                    if all(b[i][0] <= p.pos[i] <= b[i][1] for i in range(3)): s.call('turbolift:near/%d' % n, Ctx(p, tuple(p.pos), p.yaw))
        for e in s.ents:
            if e.type in ('pig', 'citizen') and s.loaded(e.pos[0], e.pos[2]) and s.r.random() < .02: s.wander(e)
        s.check()
    def wander(s, e):
        """animals and people of the colony walk about; into an open cabin too (worse than in the real colony)"""
        n, l = s.where(e)
        if n is None or s.r.random() < .3: n = s.r.choice([q for q in ST if q != 5 or not s.fac['rock']]); e.pos = s.world(n, s.r.uniform(-1, 1), 0, s.r.uniform(-7, -4)); return
        x, z = l[0], l[2]; inside = z > -2.4
        if inside and s.isopen(n): e.pos = s.world(n, x, 0, -4.) if s.r.random() < .5 and not (n == 5 and s.fac['rock']) else e.pos
        elif not inside and s.isopen(n): e.pos = s.world(n, s.r.uniform(-.9, .9), 0, s.r.uniform(-2.6, 1))
    def live(s, p):
        """one tick of a player who follows a plan and may leave the game at any moment"""
        r, m = s.r, p.mem
        if r.random() < m['quit'] / 1200: p.on = False; m['back'] = s.time + r.choice((20, 60, 100, 300, 1200, 6000)); s.log.append((s.time, p.name + ' leaves the game at %s' % (s.where(p),))); return
        n, l = s.where(p)
        if m.get('wait', 0) > s.time: return
        inside = n is not None and abs(l[0]) < 1.5 and -2.45 < l[2] < 1.5 and abs(l[1]) < 1
        plan = p.go
        if plan is None:
            if inside: p.go = plan = r.choice(('ride', 'ride', 'ride', 'out', 'afk'))
            else:
                p.go = plan = 'come'; m['n'] = r.choice([q for q in m['fav'] if q != 5 or not s.fac['rock']] or [1]); p.pos = s.world(m['n'], r.uniform(-.9, .9), 0, r.uniform(-14, -5)); return
        if plan == 'come':
            if n is None: p.go = None; return
            tz = r.uniform(-1, 1); m.setdefault('tz', tz)
            if l[2] < m['tz'] - .05:
                z = min(l[2] + .2, m['tz'])
                if l[2] < -2.35 <= z + .3 and not s.isopen(n): z = min(l[2], -2.75)          # the shut door stops them
                p.pos = s.world(n, l[0] * .98, 0, z)
                if r.random() < .002: p.go = None; m.pop('tz'); p.pos = [0., 300., 0.]
            else: m.pop('tz'); p.go = r.choice(('ride',) * 5 + ('afk', 'out')); m['wait'] = s.time + r.choice((0, 3, 10, 30))
        elif plan == 'ride':
            if not inside: p.go = None; return
            to = r.choice([q for q in m['fav'] if q != n] or [q for q in ST if q != n]); m['to'] = to; field = [e for e in s.ents if 'tl_go%d' % to in e.tags and 'tl_s%d' % n in e.tags]
            if field and r.random() < .2:            # looks at the name and sneaks
                f = field[0]; S = ST[n]; q = s.world(n, .775 if ST[to]['col'] == 0 else -.775, [2.36, 2.08, 1.80, 1.52, 1.24][ST[to]['row']], 1.44); dx, dy, dz = q[0] - p.pos[0], q[1] - p.pos[1] - 1.62, q[2] - p.pos[2]
                p.yaw = math.degrees(math.atan2(-dx, dz)); m['pitch'] = -math.degrees(math.atan2(dy, math.hypot(dx, dz))); p.sneak = True; p.go = 'sneaks'; m['wait'] = s.time + r.choice((5, 9)); s.n['sneaked'] += 1; return
            if field: s.call('turbolift:go/%d' % to, Ctx(p, tuple(p.pos), p.yaw)); s.n['clicks'] += 1
            p.go = 'sit'; m['until'] = s.time + r.choice((100, 200, 400, 700)); m['from'] = n; m['sat'] = s.time
        elif plan == 'sneaks': p.sneak = False; p.go = 'sit'; m['until'] = s.time + 200; m['from'] = n; m['sat'] = s.time
        elif plan == 'sit':
            if m.get('rode', 0) > m['sat'] and inside and s.isopen(n): p.go = r.choice(('out', 'out', 'out', 'ride', 'afk'))
            elif s.time > m['until']: p.go = 'out' if s.isopen(n or 1) else None
            elif r.random() < .003 and inside and s.isopen(n): p.go = 'out'
        elif plan == 'out':
            if n is None: p.go = None; return
            if l[2] > -5:
                z = l[2] - .2
                if l[2] > -2.0 >= z - .3 and not s.isopen(n): z = max(l[2], -1.9) if l[2] < -1.9 else l[2]
                if n == 5 and s.fac['rock'] and l[2] >= -2.21 and z < -2.2: z = -2.2; p.go = r.choice(('ride', 'ride', None)); m['wait'] = s.time + r.choice((5, 40, 200))          # rock behind the door
                p.pos = s.world(n, l[0] * .98, 0, z)
            else: p.go = None; m['wait'] = s.time + r.choice((0, 0, 40, 200, 1000)); p.pos = p.pos if r.random() < .6 else [0., 300., 0.]
        elif plan == 'afk': m['wait'] = s.time + r.choice((40, 200, 900)); p.go = None
    def check(s):
        new = {}
        for p in s.players.values():
            if p.on and p.mem.get('rode') == s.time: new.setdefault(s.where(p)[0], []).append(p)
        for n in new:
            for p in s.players.values():
                if p.on and p.age > 1 and p.mem.get('rode') != s.time and s.where(p)[0] == n and s.where(p)[1][2] > -2.6 and abs(s.where(p)[1][0]) < 1.5 and abs(s.where(p)[1][1]) < 1: s.bad('%s stands in cabin %d while %s arrives' % (p.name, n, new[n][0].name))
        for p in s.players.values():
            if not p.on: continue
            n, l = s.where(p); inside = n is not None and abs(l[0]) < 1.5 and -2.3 < l[2] < 1.5 and abs(l[1]) < 1.2
            if s.solid(tuple(math.floor(v) for v in p.pos)) and p.age > 45: s.bad('%s is in a block at %s' % (p.name, p.pos))          # (who comes back into the game in a block is brought out within two seconds)
            if inside and not s.isopen(n): p.mem['shut'] = p.mem.get('shut', 0) + 1
            else: p.mem['shut'] = 0
            if p.mem['shut'] == 460: s.bad('%s is locked in at %d for 23 s: %s' % (p.name, n, {k: v for k, v in s.score.items() if re.fullmatch(r'#(d|r|a|p|t|u|to|w|e|ok)%d' % n, k)}))
        for e in s.ents:
            if e.type not in ('pig', 'citizen'): continue
            n, l = s.where(e); e.mem['shut'] = e.mem.get('shut', 0) + 1 if n and abs(l[0]) < 1.5 and -2.2 < l[2] < 1.5 and 'locked=true' in s.door(n) else 0
            if e.mem['shut'] == 40 and any(p.on and s.where(p)[0] == n and s.where(p)[1][2] > -2.3 for p in s.players.values()): s.bad('a %s rides along at %d' % (e.type, n))
    # ================================================================ the factory comes and goes
    def rooms(s, rock):
        s.fac['rock'] = rock; s.log.append((s.time, 'the rooms of the factory are %s' % ('rock' if rock else 'there')))
        for p in s.players.values():                                         # who left the game in there comes back somewhere else (that is the factory's own business)
            n, l = s.where(p)
            if n == 5 and l[2] < -2.4 and not p.on: p.pos = [0., 300., 0.]
    def factory(s):
        f, r = s.fac, s.r
        if f['t'] > s.time or 5 not in ST: return
        if f['st'] == 'gone' and not f.get('hold'):                          # the start loads the land first
            f['hold'] = [q for q in {(c[0] >> 4, c[2] >> 4) for n in (1, 5) for c in ST[n]['cells']} if q not in s.forced]; s.forced.update(f['hold']); s.loadt.update({q: s.time for q in f['hold']}); f['t'] = s.time + 20; return
        st = f['st']; go = lambda q, *t: f.update(st=q, t=s.time + r.choice(t)); run = lambda q: (s.up.add(s.time), s.flag.update({'turbolift:base run': 1}), s.call('turbolift:s/5/' + q, Ctx()), s.flag.update({'turbolift:base run': 0}))
        if st == 'there': s.flag['factory:base done'] = 0; s.n['factory goes'] += 1; s.log.append((s.time, 'factory:undo')); go('going', 1, 3, 40, 100, 300)
        elif st == 'going':
            if r.random() < .1: s.flag['factory:base done'] = 1; go('there', 40, 400)                      # its undo was stopped, its start typed again
            elif any(p.on and s.where(p)[0] == 5 and s.where(p)[1][2] < -1.2 for p in s.players.values()): go('going', 2)
            else: s.rooms(True); go('gone', 1, 20, 60, 100, 400, 3000)
        elif st == 'gone':
            if s.block[tuple(ST[5]['door'][0])].startswith(DOOR): s.score['#S5'] = 10; s.score['#foreign'] = s.score['#things'] = 0; s.log.append((s.time, 'turbolift:start takes the cabin away')); run('leave'); go('take', 2)                    # (the start holds all land it needs)
            else: go('empty', 1, 200); s.forced -= set(f.pop('hold', ()))
        elif st == 'take': run('take'); s.score['#later'] = 0; go('took', 2)
        elif st == 'took':
            run('took'); s.forced -= set(f.pop('hold', ())); s.n['cabin 5 taken away'] += 1; go('empty', 1, 100, 1000)
            bad = [c for c in ST[5]['cells'] if s.at(*c[:3]).split('[')[0] not in ('minecraft:andesite', 'mekanism:tin_ore')]
            if bad: s.bad('not rock: %s' % bad[:3])
        elif st == 'empty': s.rooms(False); s.flag['factory:base done'] = 1; go('new', 20, 200)
        elif st == 'new':                                                    # turbolift:start builds the cabin anew
            for x, y, z, b in ST[5]['cells']: s.block[x, y, z] = b
            s.score.update({'#ok5': 1}); s.log.append((s.time, 'the cabin of the factory is there again')); go('there', 400, 1500, 6000)
    # ================================================================ stops and power cuts
    def save(s): return copy.deepcopy((s.time, s.score, s.sched, s.forced, s.block, [(e.type, e.pos, e.tags) for e in s.ents if 'tl' in e.tags], {k: (list(p.pos), p.yaw) for k, p in s.players.items()}, s.flag, s.fac))
    def cut(s, how, old):
        now = s.save(); a = now if how == 'stop' else old
        s.time, s.score, s.sched, s.forced = copy.deepcopy(a[:4])
        if how == 'stop' and s.r.random() < .3 and old: s.time, s.sched = copy.deepcopy((old[0], old[2]))                     # a clean stop that did not write level.dat: clock and booked functions are old
        b = now if how == 'stop' or s.r.random() < .6 else old; s.block = dict(b[4]); s.flag, s.fac = dict(a[7]), dict(a[8]); s.fac['rock'] = b[8]['rock']; s.flag['turbolift:base run'] = 0; s.ents = [e for e in s.ents if 'tl' not in e.tags]; k = now if s.r.random() < .5 else a
        for t, pos, tg in k[5]: e = E(t, pos); e.tags = set(tg); s.ents.append(e)
        for q, p in s.players.items():
            if how != 'stop' and p.on: p.pos, p.yaw = list(a[6][q][0]), a[6][q][1]
            p.on = False; p.tags = set() if how == 'stop' or 1 else p.tags; p.mem['back'] = s.time + s.r.choice((60, 100, 200, 400)); p.go = None; p.sneak = False; p.mem = {k: v for k, v in p.mem.items() if k in ('back', 'quit', 'fav')}
        s.loadt = {}; s.log.append((s.time, how.upper())); s.call('turbolift:load', Ctx()); s.n[how] += 1
def split_comma(t):
    out, cur, d, q = [], '', 0, None
    for c in t:
        if q: cur += c; q = None if c == q else q; continue
        if c in '"\'': q = c
        d += (c in '{[') - (c in '}]')
        if c == ',' and d == 0: out.append(cur); cur = ''
        else: cur += c
    return out + ([cur] if cur else [])
def play(seed, minutes):
    s = World(seed); r = s.r; s.call('turbolift:load', Ctx()); [s.score.__setitem__('#ok%d' % n, 1) for n in ST]; fav = r.sample(list(ST), r.choice((2, 3, 9)))
    if r.random() < .7 and 5 in ST and 5 not in fav: fav[0] = 5
    for i in range(r.choice((1, 2, 3, 5))): p = E('player', [0., 300., 0.], 'P%d' % i); p.mem = dict(quit=r.choice((0, .1, .5)), fav=fav); s.players[p.name] = p
    for i in range(r.choice((0, 3, 8))): s.ents.append(E(r.choice(('pig', 'citizen')), s.world(r.choice(fav), 0, 0, -5)))
    old = s.save(); end = minutes * 1200; cuts = r.choice((0, 0, 2, 6, 20)) / 6000; every = r.choice((6000, 6000, 300))                                    # every = how often the game saves everything (it is 6000; 300 finds more)
    for t in range(end):
        s.tick()
        if s.fault: break
        if t % every == every - 1: old = s.save()
        if r.random() < cuts: s.cut(r.choice(('stop', 'crash', 'crash')), old)
    # everybody goes away: everything has to fall asleep
    if not s.fault:
        for p in s.players.values(): p.on = False; p.mem['back'] = 10 ** 12
        for t in range(700): s.tick()
        left = {k: v for k, v in s.score.items() if re.fullmatch(r'#(d|r|a|p|u|run|watch)\d*', k) and v}
        if left or s.forced or s.sched: s.bad('not asleep in the end: %s %s %s' % (left, s.forced, s.sched))
    return s


def plays(first, last, minutes, quiet=False):
    """returns how many plays showed a fault"""
    tot = collections.Counter(); jumps = bad = 0
    for q in range(first, last + 1):
        s = play(q, minutes); jumps += s.jumps; tot.update(s.n)
        if s.fault: bad += 1; print('play %d FAULT %s' % (q, s.fault[0])); [print('    ', v) for v in s.log[-14:]]
    if not quiet:
        print('%d plays of %d minutes: %d with a fault; %d jumps of players, %d clean stops, %d power cuts, %d clicks, %d chosen by a look; %d commands' % (last - first + 1, minutes, bad, jumps, tot['stop'], tot['crash'], tot['clicks'], tot['sneaked'], tot['commands']))
        print({k: v for k, v in tot.items() if ' ' in k})
    return bad


def broken():
    """each line breaks the pack in one place; a play that shows a fault proves that the model can see such a mistake. The others are seen by play_turbolift.py or in the real game, or they do no harm"""
    def drop(name, what):
        def f():
            n = 0
            for k in FILES:
                if re.fullmatch('turbolift:' + name, k): a = len(FILES[k]); FILES[k] = [l for l in FILES[k] if not re.search(what, l)]; n += a - len(FILES[k])
            return n
        return f
    whole = {k: list(v) for k, v in FILES.items()}
    for name, f in {'nothing broken': lambda: 0, 'no look whether the door is really open': drop(r'here/\d+', r'open=true,locked=false'), 'no heartbeat': drop(r'near/\d+', r'alive'), 'the other cabin is not asked for people before the ride': drop(r'free/\d+', r'if entity @a'),
                    'nor before the jump': drop(r'clear/\d+', r'if entity @a'), 'animals are not put out': drop(r'(close|ready)/\d+', r'turbolift:out'), 'nobody is told to go when the group left the game': drop(r'gate/\d+_\d+', r'turbolift:empty'), 'land is not let go': drop(r'arrive/\d+', r'turbolift:let'),
                    'the door stays locked after the jump': drop(r'left/\d+', r'_shut'), 'a cabin that sleeps is not woken by a player': drop(r'near/\d+', r'turbolift:up'), 'a ride does not give up': drop(r'gate/\d+_\d+', r'turbolift:back'), 'no swap': drop(r'free/\d+', r'set #free turbolift 2'),
                    'the factory goes: a ride to it goes on': drop(r'trip/\d+_5', r'factory:base'), 'the factory goes: a choice of it is not refused, and the ride goes on': drop(r'(ask/\d+|trip/\d+_5)', r'factory:base'), 'the factory goes, all is switched off: nobody is brought up': drop(r'out_of/5', r'front/5'),
                    'the cabin is taken away: whoever is inside is not brought up': drop(r's/5/(leave|take)', r'front/5'), 'in front of the door, also when that is rock': drop(r'front/5', r'unless block'), 'the cabin is taken away: a ride does not end': drop(r's/5/take', r'turbolift:reset'),
                    'the cabin is taken away, but not switched off': drop(r's/5/take', r'set #ok5')}.items():
        FILES.clear(); FILES.update({k: list(v) for k, v in whole.items()}); n = f(); found = next(((q, s.fault[0]) for q in range(1, 31) for s in [play(q, 10)] if s.fault), None); print('%-75s %3d lines gone: %s' % (name, n, 'play %d shows it: %s' % (found[0], found[1][:150]) if found else 'no fault in 30 plays'), flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]; f = a.pop(0) if a and a[0].endswith('.zip') else None
    with tempfile.TemporaryDirectory() as d:
        if not f: f = os.path.join(d, 'turbolift_pack.zip'); pathlib.Path(f).write_bytes(B.make()[0])
        load(f)
    if a[:1] == ['broken']: broken(); sys.exit(0)
    one, _, two = (a[0] if a else '1-20').partition('-'); sys.exit(1 if plays(int(one), int(two or one), int(a[1]) if len(a) > 1 else 10) else 0)
