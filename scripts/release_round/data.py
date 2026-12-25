#!/usr/bin/env python3
"""The machines, signs, filters and limits in the saved world of a run, against what their makers wrote down (block states and block data).
  factory       the lists that came with the round (rounds/<round>/lists/factory_lists), else rounds/<round>/stand/factory_data.json
  oil station   rounds/<round>/stand/oil_data.json, out of its building file
  any other     its own list of blocks: every block with its settings, and entries with a fifth part "{data}"

    python3 scripts/release_round/data.py <test> <round> [pack that was taken away again ...]        (round.py judge does it by itself)"""
import collections, json, os, re, sys
import places, world as L
import land, mcf
def plain(v):
    if isinstance(v, dict): return {str(k): plain(w) for k, w in v.items()}
    if hasattr(v, 'tolist') and not isinstance(v, (str, int, float)): return [plain(w) for w in v.tolist()]
    if isinstance(v, (list, tuple)): return [plain(w) for w in v]
    if isinstance(v, bool): return int(v)
    return round(float(v), 3) if isinstance(v, float) else int(v) if isinstance(v, int) else str(v)
def text(v):
    """a line of a sign in both ways of writing: {"text": "X"} and "X" """
    try: q = json.loads(v)
    except Exception: return v
    return q.get('text', '') if isinstance(q, dict) else q
LIVE = {'Items', 'TankContent', 'amount', 'Fluid', 'Uninitialized', 'Window', 'Speed', 'Angle', 'Powered', 'PoweredAfterDelay', 'CurrentAmount', 'Running', 'keepPacked', 'x', 'y', 'z'}          # what a running machine changes by itself
PROP = {'powered', 'level', 'lit', 'calling', 'powering', 'moisture', 'age', 'stage', 'leaves', 'shape', 'open', 'bottom', 'top', 'active', 'distance', 'persistent', 'waterlogged', 'running', 'snowy', 'occupied', 'extending', 'locked', 'blaze', 'enabled'}
ALSO = {}                                                                # cell -> blocks that another standing list wants there (the turbolift's cabin in the wall of the factory)
def cut(s): m = re.match(r'([^\[]*)(?:\[(.*)\])?$', s); return m[1], dict(q.split('=') for q in m[2].split(',')) if m[2] else {}
def sub(want, have, path='', live=LIVE):
    out = []
    for k, v in want.items():
        if k in live and not (path == '' and k == 'amount'): continue
        h = have.get(k) if isinstance(have, dict) else None
        if h is None: out.append((path+k, v, 'missing'))
        elif k in ('front_text', 'back_text'):
            a, b = ([text(q) for q in w.get('messages', [])] for w in (v, h if isinstance(h, dict) else {}))
            if a != b and any(a): out.append((path+k, a, b))
        elif isinstance(v, dict): out += sub(v, h, path+k+'.', live)
        elif v != h and not (isinstance(v, (int, float)) and isinstance(h, (int, float)) and abs(v-h) < 0.01): out.append((path+k, v, h))
    return out
def compare(world, want, moving, others, title):
    """want {cell: (state, data or None)}"""
    if not want: return []
    xs, ys, zs = zip(*want); te = {(t['x'], t['y'], t['z']): t for t in L.tiles(world, min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))}; bad, n = collections.defaultdict(list), 0
    for c, (st, nb) in sorted(want.items()):
        a, pa = cut(st); b, pb = cut(L.block(world, *c))
        if land.one(a) != land.one(b):
            if {a, b} <= {'minecraft:grass_block', 'minecraft:dirt', 'minecraft:farmland'}: continue          # grass comes and goes by itself
            if c in moving or a.endswith('air') and (b.endswith('air') or c in others and cut(others[c])[0] == b): continue
            if b in ALSO.get(c, ()): continue
            bad['%s should stand there, there is %s' % (a, b)].append(c); continue
        for k, v in pa.items():
            if k not in PROP and pb.get(k) != v: bad['%s: %s should be %s but is %s' % (a, k, v, pb.get(k))].append(c)
        if nb:
            n += 1; t = te.get(c); w = nb if isinstance(nb, dict) else plain(mcf.snbt(nb))
            if t is None:
                if c not in moving: bad['no machine data at all: '+a].append(c)
                continue
            tank = 'tank' in a
            for k, v, h in sub(w, plain(t)):
                if tank and k.split('.')[0] in ('Size', 'Height', 'Width', 'Controller', 'LastKnownPos'): continue          # tanks join after the work
                bad['%s: %s should be %s but is %s' % (a, k, str(v)[:80], str(h)[:80])].append(c)
    print('%s: %d places looked at, %d machines and signs with data; %d kinds of difference' % (title, len(want), n, len(bad))); [print('     %4d  %s  %s' % (len(v), k, v[:3])) for k, v in sorted(bad.items(), key=lambda q: -len(q[1]))[:20]]
    return ['%s: %s' % (title, {k[:120]: v[:2] for k, v in list(bad.items())[:4]})] if bad else []
def check(run, rnd, P, undone=()):
    world, out = places.result(run, 'world'), []; rows = lambda n: json.load(open(places.round_(rnd, 'stand', n)))
    if not os.path.exists(os.path.join(world, 'region', 'r.-3.9.mca')): print('machine data: the farm has already cleared the saved world of this run'); return out
    ALSO.clear(); [ALSO.setdefault(c, set()).add(cut(w)[0]) for n, p in P.items() if n not in undone for c, w in p['new'].items()]; [ALSO.pop(c) for c in [c for c, w in ALSO.items() if len(w) < 2]]
    f = places.round_(rnd, 'lists', 'factory_lists'); shaft = lambda c: -1254 <= c[0] <= -1252 and 43 <= c[1] <= 74 and 4927 <= c[2] <= 4929          # in there the cabin rides
    if 'factory' not in undone:
        want = {}
        for n in [] if not os.path.isdir(f) else ['factory', 'link', 'lift']+sorted(q[:-5] for q in os.listdir(f) if q.endswith('.json') and q[:-5] not in ('factory', 'link', 'lift')):
            d = json.load(open('%s/%s.json' % (f, n)))
            for c in d['cells']: q = d['palette'][c[3]]; want[tuple(c[:3])] = (q['state'], q.get('nbt'))
            for q in d.get('liquids', []): want[tuple(q['at'])] = ('minecraft:'+q['kind'], None)
            for q in d.get('cabin', []): want.pop(tuple(q[:3]), None)
            g = d.get('glass_roof') or {}
            for q in g.get('cells', []): want[tuple(q[:3])] = (g['state'], None)
        if not os.path.isdir(f): want = {tuple(q[:3]): (q[3], q[4]) for q in rows('factory_data.json')}
        want = {c: v for c, v in want.items() if not shaft(c)}
        out += compare(world, want, P['factory']['moving'], P['factory']['new'], 'factory, lists of its makers')
    if 'oil' not in undone: out += compare(world, {tuple(q[:3]): (q[3], plain(q[4])) for q in rows('oil_data.json')}, P['oil']['moving'], {}, 'oil station, its building file')
    for n, p in P.items():
        if n not in undone and n not in ('oil', 'factory') and (p['data'] or any('[' in v for v in p['new'].values())): out += compare(world, {c: (v, p['data'].get(c)) for c, v in p['new'].items() if c not in p['moving']}, p['moving'], {}, n+', the list of its maker')
    return out
if __name__ == '__main__': check(sys.argv[1], sys.argv[2], land.load(sys.argv[2]), sys.argv[3:])
