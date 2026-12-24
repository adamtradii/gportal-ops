#!/usr/bin/env python3
"""sim.py - runs the colony data pack without a server: a small interpreter for the commands it uses, on the real blocks of a saved world (region files).
Loaded chunks, dimensions, return values, schedule and the helper script (as answers) are modelled; the game's own paste is replaced by writing the blueprint into the world."""
import json, os, re, sys, zipfile
S = os.environ.get('LABROOT', '.'); C = S + '/colony-cmd' # the lab folder of this session: world copies, style pack, build output
sys.path[:0] = [S + '/base/v2', C]
import numpy as np
import render3d as R
import huts as H
PACK = C + '/pack3/US Military Base'
TAG = {'minecraft:replaceable': set('minecraft:' + q for q in 'air water lava short_grass fern dead_bush seagrass tall_seagrass fire soul_fire snow vine glow_lichen light tall_grass large_fern structure_void void_air cave_air bubble_column warped_roots nether_sprouts crimson_roots hanging_roots'.split()),
       'minecraft:air': {'minecraft:air', 'minecraft:void_air', 'minecraft:cave_air'}}
BOX = (-1312, -1121, 60, 112, 4672, 4927)


class Blocks:
    """the blocks of one saved world (only names)"""
    def __init__(s, region):
        w = R.load_world(region, *BOX); s.ids = w.ids; s.names = [q.split('[')[0] for q in w.states]; s.over = {}
    def get(s, p):
        if p in s.over: return s.over[p]
        x, y, z = p
        if not (BOX[0] <= x <= BOX[1] and BOX[2] <= y <= BOX[3] and BOX[4] <= z <= BOX[5]): return 'minecraft:stone'
        return s.names[s.ids[y - BOX[2], z - BOX[4], x - BOX[0]]]
    def copy(s): t = object.__new__(Blocks); t.ids = s.ids.copy(); t.names = list(s.names); t.over = dict(s.over); return t
    def chunk_from(s, o, cx, cz):
        """put one chunk back to what it is in another world (a chunk that a crash lost)"""
        ix = {n: i for i, n in enumerate(s.names)}
        for n in o.names:
            if n not in ix: ix[n] = len(s.names); s.names.append(n)
        lut = np.array([ix[n] for n in o.names]); a = slice(max(0, cx * 16 - BOX[0]), cx * 16 + 16 - BOX[0]); b = slice(max(0, cz * 16 - BOX[4]), cz * 16 + 16 - BOX[4]); s.ids[:, b, a] = lut[o.ids[:, b, a]]
        s.over = {p: v for p, v in s.over.items() if (p[0] >> 4, p[2] >> 4) != (cx, cz)}


GRID = {}
def grid(path):
    if path not in GRID:
        n = H.nbt(open('%s/%s.blueprint' % (PACK, path), 'rb').read()); q = n['blocks']; pal = [t['Name'] for t in n['palette']]; w, h, d = int(n['size_x']), int(n['size_y']), int(n['size_z'])
        GRID[path] = (w, h, d, [pal[((q[i // 2] & 0xffffffff) >> 16) if i % 2 == 0 else (q[i // 2] & 0xffff)] for i in range(w * h * d)])
    return GRID[path]


class Error(Exception): pass
class Ret(Exception):
    def __init__(s, v): s.v = v


class Game:
    def __init__(s, zipname, blocks, huts, hill=True, script=True, lazy=False):
        z = zipfile.ZipFile(zipname); s.F = {n[len('data/colony/function/'):-11]: z.read(n).decode().split('\n') for n in z.namelist() if n.endswith('.mcfunction')}
        if not script: s.F = {k: v for k, v in s.F.items() if not any(re.search(r'(^|run )colony ', l) for l in v if not l.startswith('#') and 'tellraw' not in l)}
        s.b = blocks; s.huts = huts; s.hill = hill; s.score = {}; s.obj = False; s.players = []; s.forced = {'minecraft:overworld': set(), 'minecraft:the_nether': set()}; s.sched = {}; s.t = 0; s.chat = []; s.pastes = []; s.te = {}; s.reg = set(); s.colony = False
        s.look = 1; s.may = 1; s.alien = '-'; s.looked = []; s.saves = []; s.lazy = lazy; s.fresh = {}; s.accept = True; s.errors = []; s.first = 0; s.cmds = 0; s.setblocks = []
    # ---- helpers
    def player(s, name, pos=(-1180, 69, 4862), dim='minecraft:overworld'): p = dict(name=name, pos=pos, dim=dim, tags=set(), on=True); s.players.append(p); return p
    def loaded(s, p, dim):
        c = (p[0] >> 4, p[2] >> 4)
        if c in s.forced[dim] and not (s.lazy and s.fresh.get((dim, c)) == s.t): return True
        return any(q['on'] and q['dim'] == dim and abs((int(q['pos'][0]) >> 4) - c[0]) <= 9 and abs((int(q['pos'][2]) >> 4) - c[1]) <= 9 for q in s.players)
    def block(s, p, dim):
        if not s.loaded(p, dim): raise Error('position not loaded')
        return s.b.get(p) if dim == 'minecraft:overworld' else 'minecraft:netherrack'
    def select(s, sel, me, dim):
        m = re.match(r'^@([as])(?:\[(.*)\])?$', sel); on = [q for q in s.players if q['on']]; L = ([me] if me else []) if m.group(1) == 's' else on; lim = None; a = {}
        for k, v in (q.split('=', 1) for q in (m.group(2) or '').split(',') if q):
            if k == 'tag': L = [q for q in L if v in q['tags']]
            elif k == 'limit': lim = int(v)
            elif k == 'type': assert v == 'minecraft:player'
            else: a[k] = int(v)
        if a: L = [q for q in L if q['dim'] == dim and all(a[k] - .3 <= q['pos'][i] <= a[k] + a['d' + k] + 1.3 for i, k in enumerate('xyz'))]
        return L[:lim] if lim else L
    # ---- commands
    def call(s, f, me, dim):
        if f not in s.F: raise Error('unknown function ' + f)
        try:
            for l in s.F[f]:
                l = l.strip()
                if not l or l[0] == '#': continue
                try: s.run(l, me, dim)
                except Error as e: s.errors.append((s.t, f, l[:90], str(e)))
        except Ret as r: return r.v
        return None
    def run(s, l, me, dim):
        """returns a number; None = nothing to store"""
        s.cmds += 1; w = l.split(' ')
        if w[0] == 'return':
            if w[1] == 'run':
                try: v = s.run(l[11:], me, dim)
                except Error: v = 0
                raise Ret(v)
            raise Ret(int(w[1]))
        if w[0] == 'execute': return s.execute(l[8:], me, dim)
        if w[0] == 'scoreboard':
            if w[1] == 'objectives':
                if w[2] == 'add':
                    if s.obj: raise Error('exists')
                    s.obj = True; return 1
                s.obj = False; s.score = {}; return 1
            if not s.obj: raise Error('no objective')
            assert w[4] == 'colony', l
            s.score[w[3]] = int(w[5]) + (s.score.get(w[3], 0) if w[2] == 'add' else 0); return s.score[w[3]]
        if w[0] == 'function': assert w[1].startswith('colony:'); return s.call(w[1][7:], me, dim)
        if w[0] == 'schedule':
            if w[1] == 'clear':
                if w[2] not in s.sched: raise Error('no schedule')
                del s.sched[w[2]]; return 1
            t = int(w[3][:-1]) * (20 if w[3][-1] == 's' else 1); assert w[4] == 'replace' and w[2][7:] in s.F or not s.script_missing(w[2][7:]), l; s.sched[w[2]] = s.t + t; return s.t + t
        if w[0] == 'tag':
            L = s.select(w[1], me, dim)
            if not L: raise Error('no entity')
            for q in L: (q['tags'].add if w[2] == 'add' else q['tags'].discard)(w[3])
            return len(L)
        if w[0] == 'tellraw':
            L = s.select(w[1], me, dim); t = ''.join(q['text'] for q in json.loads(l.split(' ', 2)[2]))
            for q in L: s.chat.append((s.t, q['name'], t))
            return len(L)
        if w[0] == 'say': s.chat.append((s.t, '*', l[4:])); return 1
        if w[0] == 'forceload':
            a = [int(q) for q in w[2:]]; a = a if len(a) == 4 else a * 2; ch = {(x, z) for x in range(min(a[0], a[2]) >> 4, (max(a[0], a[2]) >> 4) + 1) for z in range(min(a[1], a[3]) >> 4, (max(a[1], a[3]) >> 4) + 1)}; assert len(ch) <= 256
            if w[1] == 'add':
                for c in ch - s.forced[dim]: s.fresh[(dim, c)] = s.t
                s.forced[dim] |= ch
            else: s.forced[dim] -= ch
            return len(ch)
        if w[0] == 'setblock': p = tuple(int(q) for q in w[1:4]); s.block(p, dim); s.b.over[p] = w[4]; s.te.pop(p, None); s.setblocks.append((p, w[4])); return 1
        if w[0] == 'playsound': return 1
        if w[0] == 'structurize': return s.paste(l, me)
        if w[0] == 'colony': return s.script(w[1:], me)
        raise SystemExit('the interpreter does not know: ' + l)
    def script_missing(s, f): return f in s.F
    def execute(s, l, me, dim):
        ctx = [(me, dim)]; store = None
        while True:
            w = l.split(' ', 1); k = w[0]; r = w[1] if len(w) > 1 else ''
            if k == 'run':
                out = None
                for m, d in ctx:
                    v = s.run(r, m, d)
                    if v is not None: out = v
                if not ctx: out = 0
                if store and out is not None: s.score[store] = out
                return out if out is not None else 0
            if k == 'in': d, l = r.split(' ', 1); ctx = [(m, d) for m, _ in ctx]; continue
            if k == 'as':
                m = re.match(r'(@\w(?:\[[^\]]*\])?) (.*)$', r); ctx = [(q, d) for m0, d in ctx for q in s.select(m.group(1), m0, d)]; l = m.group(2); continue
            if k == 'at': l = r.split(' ', 1)[1]; ctx = [(m, m['dim'] if m else d) for m, d in ctx]; continue
            if k == 'store': m = re.match(r'result score (\S+) colony (.*)$', r); store = m.group(1); l = m.group(2); continue
            if k in ('if', 'unless'):
                yes = k == 'if'; c, r = r.split(' ', 1); keep = []
                if c == 'score': m = re.match(r'(\S+) colony matches (\S+) (.*)$', r); lo, hi = (m.group(2).split('..') + [m.group(2)])[:2] if '..' in m.group(2) else (m.group(2), m.group(2)); v = s.score.get(m.group(1)); ok = v is not None and (not lo or v >= int(lo)) and (not hi or v <= int(hi)); test = lambda m_, d: ok; l = m.group(3)
                elif c == 'entity': m = re.match(r'(@\w(?:\[[^\]]*\])?) (.*)$', r); test = lambda m_, d, q=m.group(1): bool(s.select(q, m_, d)); l = m.group(2)
                elif c == 'dimension': a, l = r.split(' ', 1); test = lambda m_, d, a=a: d == a
                elif c == 'loaded': m = re.match(r'(-?\d+) (-?\d+) (-?\d+) (.*)$', r); p = tuple(int(q) for q in m.groups()[:3]); test = lambda m_, d, p=p: s.loaded(p, d); l = m.group(4)
                elif c == 'block':
                    m = re.match(r'(-?\d+) (-?\d+) (-?\d+) (\S+) (.*)$', r); p = tuple(int(q) for q in m.groups()[:3]); want = m.group(4); l = m.group(5)
                    def test(m_, d, p=p, want=want):
                        b = s.block(p, d); return b in TAG[want[1:]] if want[0] == '#' else b == want
                elif c == 'data':
                    m = re.match(r'storage hill:state \{done:1b\} (.*)$', r)
                    if m: test = lambda m_, d: s.hill; l = m.group(1)
                    else:
                        m = re.match(r'block (-?\d+) (-?\d+) (-?\d+) \{colony:0\} (.*)$', r); p = tuple(int(q) for q in m.groups()[:3]); l = m.group(4)
                        def test(m_, d, p=p):
                            s.block(p, d)
                            if p not in s.te: raise Error('no block entity')
                            return s.te[p] == 0
                else: raise SystemExit('execute if ' + c)
                for m_, d in ctx:
                    if test(m_, d) == yes: keep.append((m_, d))
                ctx = keep
                if not ctx: return 0
                continue
            raise SystemExit('execute ' + k)
    # ---- the game and the script
    def paste(s, l, me):
        m = re.match(r'structurize paste (-?\d+) (-?\d+) (-?\d+) "US Military Base" "([^"]+)" (NONE|R90|R180|R270) true (\S+)$', l); p = tuple(int(q) for q in m.groups()[:3]); path = m.group(4); r = ['NONE', 'R90', 'R180', 'R270'].index(m.group(5)); own = s.select(m.group(6), me, 'minecraft:overworld'); assert own and own[0]['dim'] == 'minecraft:overworld'
        if me: return 0 # PasteCommand.execute: a player who is not in creative mode gets "no permission" (seen on the lab server 24 Dec 16:05)
        hq = 'townhall' in path
        if not s.accept or (not hq and not s.colony): return 0
        w, h, d, g = grid(path); f = H.File(PACK, path); hx, hz = H.turn(f.anchor[0], f.anchor[2], w, d, r); x0, y0, z0 = p[0] - hx, p[1] - f.anchor[1], p[2] - hz; rock = 0
        for i, n in enumerate(g):
            if n.startswith('structurize:'): continue
            y, z, x = i // (w * d), i // w % d, i % w; X, Z = H.turn(x, z, w, d, r); q = (x0 + X, y0 + y, z0 + Z)
            if q[1] >= p[1] and n == 'minecraft:air' and s.b.get(q) in ('minecraft:stone', 'minecraft:deepslate', 'minecraft:andesite', 'minecraft:diorite', 'minecraft:granite', 'minecraft:dirt'): rock += 1
            s.b.over[q] = n
        s.te[p] = 1 if s.colony and s.alien not in path else 0
        if s.te[p]: s.reg.add(p)
        s.pastes.append((s.t, path, p, rock)); return 1
    def script(s, w, me):
        if not me: raise Error('no player')
        n = tuple(int(q) for q in w[1:4]) if len(w) > 3 and re.match(r'^-?\d+$', w[1]) else None
        if w[0] == 'found':
            if n in s.reg: return 1
            if not s.b.get(n).endswith('blockhuttownhall'): return 0
            s.colony = True; s.te[n] = 1; s.reg.add(n); s.chat.append((s.t, me['name'], '(script) founded')); return 1
        if w[0] == 'look': s.looked.append((s.t, ' '.join(w[7:]))); return s.look(tuple(int(q) for q in w[1:7])) if callable(s.look) else s.look
        if w[0] == 'may':
            if s.may == 2: s.chat.append((s.t, me['name'], '(script) Nothing was built. You already own a colony'))
            return s.may
        if w[0] == 'known': return (1 if n in s.reg else 2) if 'blockhut' in s.b.get(n) else 0
        if w[0] == 'save': s.saves.append((s.t, ' '.join(w[1:]))); return 1
        if w[0] == 'firstday': s.first += 1; return 1
        if w[0] == 'round': return 1
        raise SystemExit('script ' + w[0])
    def type(s, name, cmd):
        me = next(q for q in s.players if q['name'] == name)
        try: s.run(cmd, me, me['dim'])
        except Error as e: s.chat.append((s.t, name, 'ERROR ' + str(e)))
        except Ret: pass
    def ticks(s, n):
        for _ in range(n):
            s.t += 1
            for f in [f for f, t in s.sched.items() if t <= s.t]:
                del s.sched[f]
                if f[7:] in s.F:
                    try: s.call(f[7:], None, 'minecraft:overworld')
                    except Ret: pass
    def lines(s, name=None, since=0): return [t for a, n, t in s.chat if a >= since and (name is None or n == name)]
