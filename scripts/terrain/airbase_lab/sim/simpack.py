#!/usr/bin/env python3
"""What would the pack do?  A small interpreter of its commands on a copy of the world, for failure cases that a lab run cannot stage (own scenarios, interpreter after the one of the
failure review).  No block physics.      python3 simpack.py <pack zip> <region dir> [scenario ...]"""
import sys, re, json, copy, collections, zipfile, gzip, os
import numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad/'
sys.path.insert(0, S + 'terra/sim')
from load import load, X0, X1, Z0, Z1, YA, YB
from nbtlib_ import nbt
ZF = zipfile.ZipFile(sys.argv[1]); REG = sys.argv[2]
def jtag(f): return set(e['id'] if isinstance(e, dict) else e for e in json.loads(ZF.read(f))['values'])
ET = {'#terra:' + os.path.basename(f)[:-5]: jtag(f) for f in ZF.namelist() if '/tags/entity_type/' in f}
BT = {'#terra:' + os.path.basename(f)[:-5]: jtag(f) for f in ZF.namelist() if '/tags/block/' in f}
FN = {f[len('data/terra/function/'):-11]: [l for l in ZF.read(f).decode().split('\n') if l] for f in ZF.namelist() if f.endswith('.mcfunction')}
_st = nbt(gzip.decompress(ZF.read([f for f in ZF.namelist() if f.endswith('.nbt')][0])))
def stname(q): return q['Name'] + ('[' + ','.join('%s=%s' % kv for kv in sorted(q['Properties'].items())) + ']' if q.get('Properties') else '')
TPL = ([stname(q) for q in _st['palette']], np.array([b['pos'] + [b['state']] for b in _st['blocks']]))
B0, NB0 = load(REG)
class Ret(Exception):
    def __init__(s, v): s.v = v
class Err(Exception): pass
class World:
    def __init__(s, A=None, names=None): s.A = np.array(B0 if A is None else A); s.names = list(NB0 if names is None else names); s.ix = {n: i for i, n in enumerate(s.names)}; s._l = {}
    def nid(s, st):
        b = st.split('[')[0]
        if b == 'minecraft:water' and '[' not in st: st = 'minecraft:water[level=0]'
        elif b == 'minecraft:grass_block' and '[' not in st: st = 'minecraft:grass_block[snowy=false]'
        elif '[' in st: st = b + '[' + ','.join(sorted(st[st.index('[') + 1:-1].split(','))) + ']'
        if st not in s.ix: s.ix[st] = len(s.names); s.names.append(st)
        return s.ix[st]
    def lut(s, flt):
        k = (flt, len(s.names))
        if k not in s._l:
            if flt[0] == '#': t = BT[flt]; s._l[k] = np.array([n.split('[')[0] in t for n in s.names] + [False], bool)
            else:
                b = flt.split('[')[0]; want = set(flt[flt.index('[') + 1:-1].split(',')) if '[' in flt else set()
                s._l[k] = np.array([n.split('[')[0] == b and want <= set(n[n.index('[') + 1:-1].split(',') if '[' in n else []) for n in s.names] + [False], bool)
        return s._l[k]
    def fill(s, w):
        x1, y1, z1, x2, y2, z2 = map(int, w[1:7]); b = s.nid(w[7]); lt = s.lut(w[9]); sub = s.A[y1 - YA:y2 - YA + 1, z1 - Z0:z2 - Z0 + 1, x1 - X0:x2 - X0 + 1]
        m = lt[sub] & (sub != b); n = int(m.sum())
        if n: sub[m] = b
        return n
FAST = re.compile(r'ab_([abcvg]\d+|road|bio\d+)$')
class Sim:
    def __init__(s, world=None, ents=(), players=(), missing=(), veh=(), fn=None):
        s.w = world or World(); s.ents = [dict(e) for e in ents]; s.players = [dict(p) for p in players]; s.missing = set(missing); s.veh = list(veh); s.fn = fn or FN
        s.sc = {}; s.st = {}; s.sched = {}; s.forced = set(); s.t = 0; s.log = []; s.never = set(); s.place_ok = True; s.placed = 0; s.cut = None
    def loaded(s, x, z): c = (x >> 4, z >> 4); return c in s.forced and c not in s.never
    def sel(s, txt, me=None):
        m = re.match(r'@([aes])(?:\[(.*)\])?$', txt); k, a = m.group(1), m.group(2) or ''; q = {}; tags = []; nogm = set(); types = []
        for p in a.split(',') if a else []:
            kk, v = p.split('=', 1)
            if kk == 'gamemode': nogm.add(v.lstrip('!'))
            elif kk == 'type': types.append(v)
            elif kk == 'tag': tags.append(v)
            else: q[kk] = float(v)
        r = []
        for e in [me] if k == 's' else s.players if k == 'a' else s.ents + s.players:
            if e is None: continue
            x, y, z = e['pos']
            if 'x' in q and not (q['x'] - .3 <= x <= q['x'] + q.get('dx', 0) + 1.3 and q['y'] - 1.8 <= y <= q['y'] + q.get('dy', 0) + 1 and q['z'] - .3 <= z <= q['z'] + q.get('dz', 0) + 1.3): continue
            ok = all(((e['type'] in ET[t.lstrip('!')]) if '#' in t else e['type'] == t.lstrip('!')) != (t[0] == '!') for t in types) and all((t.lstrip('!') in e.get('tags', ())) != (t[0] == '!') for t in tags)
            if ok and not (nogm and e.get('gm') in nogm): r.append(e)
        return r[:int(q['limit'])] if 'limit' in q else r
    def call(s, name, me=None, macro=None, dim='overworld'):
        n = name.split(':')[1]; L = s.fn.get(n)
        if L is None or n in s.missing: raise Err('unknown function ' + n)
        if s.cut == n: s.cut = None; L = L[:len(L) // 2]                  # an error ends this function half way, once
        try:
            for l in L:
                if l.startswith('fill '):
                    w = l.split()
                    if s.loaded(int(w[1]), int(w[3])) and s.loaded(int(w[4]), int(w[6])): s.w.fill(w)
                    continue
                if l.startswith('fillbiome '): continue
                if l[0] == '$': l = re.sub(r'\$\((\w+)\)', lambda m: str(macro[m.group(1)]), l[1:])
                try: s.cmd(l, me, dim)
                except Err: pass
        except Ret as r: return r.v
    def cmd(s, l, me=None, dim='overworld'):
        w = l.split(' '); h = w[0]
        if h == 'execute': return s.exe(w[1:], me, dim)
        if h == 'return':
            if w[1] == 'fail': raise Ret(0)
            if w[1] == 'run':
                try: v = s.cmd(' '.join(w[2:]), me, dim)
                except Err: v = 0
                raise Ret(v)
            raise Ret(int(w[1]))
        if h == 'function': return s.call(w[1], me, s.st.get(w[5], {}) if len(w) > 2 else None, dim)
        if h == 'say': s.log.append((s.t, l[4:].replace('@s', (me or {}).get('name', (me or {}).get('type', '@s'))))); return 1
        if h == 'tellraw': return 1
        if h == 'scoreboard':
            if w[1] == 'objectives':
                if (w[2] == 'add') == (w[3] in s.sc): raise Err()
                if w[2] == 'add': s.sc[w[3]] = {}
                else: del s.sc[w[3]]
                return 1
            if w[4] not in s.sc: raise Err()
            v = int(w[5]); d = s.sc[w[4]]; d[w[3]] = v if w[2] == 'set' else d.get(w[3], 0) + (v if w[2] == 'add' else -v); return d[w[3]]
        if h == 'schedule':
            if w[1] == 'function': s.sched[w[2]] = s.t + int(w[3][:-1]); return 1
            if w[2] in s.sched: del s.sched[w[2]]; return 1
            raise Err()
        if h == 'data':
            if w[1] == 'remove':
                if w[4] in s.st: del s.st[w[4]]; return 1
                raise Err()
            if w[1] == 'modify': s.st[w[4]] = w[7]; return 1
            if w[1] == 'get': return int(np.floor(me['pos'][int(re.search(r'\[(\d)\]', w[4]).group(1))]))
        if h == 'forceload':
            c = (int(w[2]) >> 4, int(w[3]) >> 4)
            if (w[1] == 'add') == (c in s.forced): raise Err()
            s.forced.add(c) if w[1] == 'add' else s.forced.discard(c); return 1
        if h == 'setblock':
            x, y, z = map(int, w[1:4])
            if not s.loaded(x, z): raise Err()
            s.w.A[y - YA, z - Z0, x - X0] = s.w.nid(w[4]); return 1
        if h == 'place':
            x0, y0, z0 = map(int, w[3:6]); P, Q = TPL
            if not s.place_ok or not all(s.loaded(x, z) for x in range(x0, x0 + 165, 16) for z in range(z0, z0 + 458, 16)): raise Err()
            m = np.array([s.w.nid(n) for n in P]); s.w.A[Q[:, 1] + y0 - YA, Q[:, 2] + z0 - Z0, Q[:, 0] + x0 - X0] = m[Q[:, 3]]; s.placed += 1; return 1
        if h in ('kill', 'tp', 'effect'):
            g = s.sel(w[2] if h == 'effect' else w[1], me)
            if not g: raise Err()
            if h == 'tp':
                for e in g: e['pos'] = tuple(map(float, w[2:5]))
            if h == 'effect':
                for e in g: e['shield'] = s.t + 20 * int(w[4])
            if h == 'kill': ids = set(map(id, g)); s.ents = [e for e in s.ents if id(e) not in ids]
            return len(g)
        raise Exception('unhandled: ' + l)
    def exe(s, w, me, dim):
        i = 0; store = None
        while i < len(w):
            k = w[i]
            if k in ('if', 'unless'):
                neg = k == 'unless'; t = w[i + 1]; cnt = 1
                if t == 'score':
                    who, ob, rng = w[i + 2], w[i + 3], w[i + 5]; i += 6
                    if ob not in s.sc: raise Err()
                    v = s.sc[ob].get(who); a, b = rng.split('..') if '..' in rng else (rng, rng); r = v is not None and (a == '' or v >= int(a)) and (b == '' or v <= int(b))
                elif t == 'block':
                    x, y, z = map(int, w[i + 2:i + 5]); st = w[i + 5]; i += 6
                    if not s.loaded(x, z): raise Err()
                    r = bool(s.w.lut(st)[s.w.A[y - YA, z - Z0, x - X0]])
                elif t == 'blocks':                                          # compared with the sky at y 200, which is plain air in the copy
                    x1, y1, z1, x2, y2, z2, x3, y3, z3 = map(int, w[i + 2:i + 11]); assert w[i + 11] == 'all' and y3 == 200; i += 12
                    assert (x2 - x1 + 1) * (y2 - y1 + 1) * (z2 - z1 + 1) <= 32768
                    if not all(s.loaded(x, z) for x in (*range(x1, x2 + 1, 16), x2) for z in (*range(z1, z2 + 1, 16), z2)): raise Err()
                    r = bool((s.w.A[y1 - YA:y2 - YA + 1, z1 - Z0:z2 - Z0 + 1, x1 - X0:x2 - X0 + 1] == 0).all())
                elif t == 'loaded': r = s.loaded(int(w[i + 2]), int(w[i + 4])); i += 5
                elif t == 'dimension': r = w[i + 2] == 'minecraft:' + dim; i += 3
                elif t == 'entity': cnt = len(s.sel(w[i + 2], me)); i += 3; r = cnt > 0
                elif t == 'data':
                    p = w[i + 4]; i += 5
                    if w[i - 3] == 'storage': m = re.match(r'(\w*)\{(.*)\}$', p); base = s.st if not m.group(1) else s.st.get(m.group(1)); r = base is not None and all(str(base.get(kv.split(':')[0])) == kv.split(':')[1] for kv in m.group(2).split(','))
                    elif me is None: raise Err()
                    else: m = re.match(r'\{(\w+):(.*)\}$', p); d = me.get('data', {}); r = (str(d.get(m.group(1))) == m.group(2)) if m else d.get(p.split('[')[0]) not in ([], None)
                else: raise Exception(' '.join(w))
                if i >= len(w):
                    res = (cnt if not neg else 1) if r != neg else 0
                    if store: store(res)
                    return res
                if r == neg:
                    if store: store(0)
                    raise Err()
            elif k == 'centered_in_sub_level':
                q = dict(p.split('=') for p in w[i + 1][3:-1].split(',')); rg = {a: tuple(map(float, b.split('..'))) for a, b in q.items()}
                for x, z in s.veh:
                    if rg['x'][0] <= x <= rg['x'][1] and rg['z'][0] <= z <= rg['z'][1]: s.exe(w[i + 2:], me, dim)
                return 1
            elif k == 'as':
                for e in list(s.sel(w[i + 1], me)):
                    try: s.exe(w[i + 2:], e, dim)
                    except Err: pass
                return 1
            elif k == 'in': dim = w[i + 1].split(':')[1]; i += 2
            elif k == 'store':
                kind, where = w[i + 1], w[i + 2]
                if where == 'score':
                    who, ob = w[i + 3], w[i + 4]; i += 5
                    def store(v, who=who, ob=ob, kind=kind):
                        if ob in s.sc: s.sc[ob][who] = v if kind == 'result' else int(bool(v))
                else:
                    p = w[i + 4]; i += 7
                    def store(v, p=p): a, b = p.split('.'); s.st.setdefault(a, {})[b] = v
            elif k == 'run':
                try: v = s.cmd(' '.join(w[i + 1:]), me, dim)
                except Err:
                    if store: store(0)
                    raise
                if store: store(1 if v is None else v)
                return v
            else: raise Exception('execute ' + k)
    def one(s): f = min(s.sched, key=s.sched.get); s.t = max(s.t, s.sched[f]); del s.sched[f]; s.call(f)
    def tick(s, until=20000):
        end = s.t + until
        while s.sched and s.t < end:
            try: s.one()
            except Err: pass
        return s
    def start(s, **k):
        try: s.call('terra:start', **k)
        except Err: pass
        return s
    def to(s, step):
        while s.sched and s.sc.get('abt', {}).get('step', 0) < step: s.one()
        return s
    def snap(s): return copy.deepcopy((s.sc, s.st, dict(s.sched), set(s.forced), s.t))
    def restore(s, q): s.sc, s.st, s.sched, s.forced, s.t = copy.deepcopy(q); return s
    def last(s, n=100): return s.log[-1][1].replace('[Airbase] ', '')[:n] if s.log else '(nothing)'
STEP = {m.group(2): int(m.group(1)) for m in (re.match(r'execute if score step abt matches (\d+) run return run function terra:ab_(\w+)$', l) for l in FN['ab_tick']) if m}
