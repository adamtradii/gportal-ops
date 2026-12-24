"""Second opinion on walking: the colonist path rules from the mod source (AbstractPathJob, SurfaceType) applied to a finished file.
usage: python src/modwalk.py fundamentals/cook3 ... (or prefixes)"""
import sys, collections, re
from paths import files as blueprint_files
from check import S, ROOT, solid
FULL = (0, 1, 0, 1, 0, 1)
def box(q):
    """collision box (x0,x1,y0,y1,z0,z1) or None"""
    n, p = q; k = n.split(':')[1]; f = p.get('facing')
    if k in ('air', 'blocksubstitution', 'blocktagsubstitution', 'water', 'decorationcontroller', 'lever', 'torch', 'wall_torch', 'rail', 'tripwire_hook', 'short_grass', 'fern', 'dandelion', 'poppy', 'azure_bluet', 'oxeye_daisy', 'cornflower') or k.endswith(('_sapling', '_wall_sign', '_sign', '_button', '_banner')) and not k.startswith('potted'): return None
    if k.endswith('_slab'): t = p.get('type'); return (0, 1, .5 if t == 'top' else 0, .5 if t == 'bottom' else 1, 0, 1)
    if k.endswith('_stairs'): return FULL
    if k.endswith('_fence') or k.endswith('_wall') and 'north' in p: return (.375, .625, 0, 1.5, .375, .625)
    if k.endswith('_fence_gate'): return (0, 1, 0, 1.5, .375, .625) if p.get('open') != 'true' else None
    if k.endswith('_pane') or k == 'iron_bars':
        c = {d: p.get(d) == 'true' for d in ('north', 'south', 'east', 'west')}
        return (0 if c['west'] else .4375, 1 if c['east'] else .5625, 0, 1, 0 if c['north'] else .4375, 1 if c['south'] else .5625)
    if k.endswith('_carpet'): return (0, 1, 0, .0625, 0, 1)
    if k.endswith('_door'): return (0, 1, 0, 1, 0, .1875) if f in ('north', 'south') else (0, .1875, 0, 1, 0, 1)
    if k.endswith('trapdoor'):
        if p.get('open') == 'true': return (0, 1, 0, 1, 0, .1875) if f in ('north', 'south') else (0, .1875, 0, 1, 0, 1)
        return (0, 1, 0, .1875, 0, 1) if p.get('half') == 'bottom' else (0, 1, .8125, 1, 0, 1)
    if k == 'ladder': return (0, 1, 0, 1, 0, .1875) if f in ('north', 'south') else (0, .1875, 0, 1, 0, 1)
    if k.endswith('_bed'): return (0, 1, 0, .5625, 0, 1)
    if k == 'lantern': return (.3125, .6875, 0, .6, .3125, .6875)
    if k in ('chain', 'lightning_rod'): return (.40, .60, 0, 1, .40, .60)
    if k.startswith('blockhut') and k != 'blockhutfield': return (.1, .9, .1, .9, .1, .9)
    if k == 'flower_pot' or k.startswith('potted'): return (.3125, .6875, 0, .375, .3125, .6875)
    if k.endswith('candle'): return (.4375, .5625, 0, .375, .4375, .5625)
    if k == 'anvil': return (.125, .875, 0, 1, 0, 1) if f in ('north', 'south') else (0, 1, 0, 1, .125, .875)
    if k == 'brewing_stand': return (.0625, .9375, 0, .875, .0625, .9375)
    if k in ('stonecutter',): return (0, 1, 0, .5625, 0, 1)
    if k == 'lectern': return (0, 1, 0, .9375, 0, 1)
    if k == 'campfire': return (0, 1, 0, .4375, 0, 1)
    if k == 'grindstone': return (.125, .875, 0, 1, .125, .875)
    if k == 'cake': return (.0625, .9375, 0, .5, .0625, .9375)
    if k in ('chest', 'ender_chest'): return (.0625, .9375, 0, .875, .0625, .9375)
    if k == 'bell': return (.25, .75, .25, 1, .25, .75)
    if k in ('farmland', 'dirt_path'): return (0, 1, 0, .9375, 0, 1)
    if k in ('comparator', 'repeater'): return (0, 1, 0, .125, 0, 1)
    if k == 'daylight_detector': return (0, 1, 0, .375, 0, 1)
    if k.endswith('_head') or k.endswith('_skull'): return (.25, .75, 0, .5, .25, .75)
    if k.endswith('stairs'): return FULL
    return FULL
DANG = ('campfire', 'soul_campfire', 'fire', 'magma_block', 'lava', 'lava_cauldron', 'sweet_berry_bush')
class W:
    def __init__(s, bp): s.s = bp; s.c = {}
    def q(s, x, y, z):
        k = (x, y, z)
        if k not in s.c: t = s.s.at(x, y, z); n = t[0].split(':')[1]; s.c[k] = (n, t[1], box(t))
        return s.c[k]
    def door(s, n): return n.endswith('_door') and not n.startswith('iron') or n.endswith('_fence_gate') or n.startswith('gate_')
    def passable(s, x, y, z, head=False):
        n, p, b = s.q(x, y, z)
        if b is None or b[3] <= .1: return not head or not n.endswith('_carpet')
        if n in DANG: return False
        if n == 'ladder': return True
        if n.endswith('trapdoor'): return True                             # open or closed, for feet and head: see cramped() in check.py
        return s.door(n)
    def surf(s, x, y, z):
        n, p, b = s.q(x, y, z)
        if n in DANG: return 'N'
        if n.endswith('_fence') or n.endswith('_wall') and 'north' in p: return 'N'
        if s.door(n): return 'D'
        if b is None: return 'D'
        if b[3] < .5 and s.q(x, y-1, z)[0] in DANG: return 'N'
        if n.endswith('trapdoor') and p.get('open') != 'true': return 'W'
        if b[3] > 1: return 'N'
        if n.endswith('_carpet'): return 'W'
        return 'W' if b[1]-b[0] >= .85 and b[5]-b[4] >= .85 else 'D'
    def ends(s, x, y, z):
        b = s.q(x, y, z)[2]; return (b[2], b[3]) if b else (None, None)
    def jump(s, P, x, y, z):
        """step up onto the block at x,y,z from node P"""
        if s.q(*P)[0] == 'ladder' or s.surf(x, y, z) != 'W': return None
        top = s.ends(x, y, z)[1]
        if not s.passable(x, y+2, z, True):
            lo = s.ends(x, y+2, z)[0]
            if (y+2+(1 if lo is None else lo))-(y+(top or 0)) < 2: return None
        px, py, pz = P
        if not s.passable(px, py+2, pz, True):
            lo = s.ends(px, py+2, pz)[0]
            if (py+2+(1 if lo is None else lo))-(y+(top or 0)) < 2: return None
        pt = s.ends(px, py-1, pz)[1] or 0
        if y+(top or 0)-(pt+py-1) < 1.3: return y+1
        n, p, b = s.q(x, y, z)
        if n.endswith('_stairs') and p.get('half') == 'bottom' and pt-.5 < 1.3 and {(1, 0): 'east', (-1, 0): 'west', (0, 1): 'south', (0, -1): 'north'}.get((x-px, z-pz)) == p['facing']: return y+1
        return None
    def headblock(s, P, x, y, z):
        if s.passable(x, y+1, z, True): return False
        lo = s.ends(x, y+1, z)[0]; lo = 1 if lo is None else lo; e = s.ends(x, y-1, z)[1] or 0
        if (y+1+lo)-(y-1+e) < 2: return True
        e = s.ends(P[0], P[1]-1, P[2])[1] or 0
        return (y+1+lo)-(P[1]-1+e) < 1.75
    def ground(s, P, x, y, z):
        if s.headblock(P, x, y, z): return s.jump(P, x, y+1, z)
        if not s.passable(x, y, z): return s.jump(P, x, y, z)
        t = s.surf(x, y-1, z)
        if t == 'W': return y
        if t == 'N': return None
        if s.q(x, y-1, z)[0] == 'ladder': return y
        if s.q(*P)[0] == 'ladder': return None
        if (P[0], P[2]) != (x, z) and s.passable(P[0], P[1]-1, P[2]) and s.surf(P[0], P[1]-1, P[2]) == 'D': return None
        for i in range(2, 11):
            t = s.surf(x, y-i, z)
            if t == 'W': return y-i+1
            if s.q(x, y-i, z)[0] not in ('air', 'blocksubstitution'): return None
        return None
    def walk(s, maxdrop=3):
        """{cell: the cell before it} for every place people get to from outside"""
        b = s.s; g = b.g+1; Q = collections.deque(); seen = {}
        for x in range(-1, b.w+1):
            for z in range(-1, b.d+1):
                if x in (-1, b.w) or z in (-1, b.d): Q.append((x, g, z)); seen[(x, g, z)] = None
        s.falls = set()
        while Q:
            P = Q.popleft(); x, y, z = P; nx = []
            lad = s.q(x, y, z)[0] == 'ladder'
            if lad: nx.append((0, 1, 0)); nx.append((0, -1, 0))
            elif s.passable(x, y-1, z): nx.append((0, -1, 0))
            for d in ((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)): nx.append(d)
            for dx, dy, dz in nx:
                a, c = x+dx, z+dz
                if not (-1 <= a <= b.w and -1 <= c <= b.d): continue
                h = s.ground(P, a, y+dy, c)
                if h is None: continue
                e = (x, h, z) if h > y+dy else (a, y+dy, c)                # on a step up or down the search passes this cell as well. A rung there is a way onto the ladder
                if h != y+dy and (dx or dz) and s.q(*e)[0] == 'ladder' and e not in seen: seen[e] = P; Q.append(e)
                if y-h > maxdrop and not lad: s.falls.add((P, (a, h, c))); continue
                t = (a, h, c)
                if t not in seen: seen[t] = P; Q.append(t)
        return seen
def back(seen, w):
    """cells from which the outside can be reached again (no one-way drops)"""
    rev = collections.defaultdict(list)
    for P in seen:
        x, y, z = P; lad = w.q(x, y, z)[0] == 'ladder'; nx = [(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)]
        if lad: nx += [(0, 1, 0), (0, -1, 0)]
        elif w.passable(x, y-1, z): nx += [(0, -1, 0)]
        for dx, dy, dz in nx:
            a, c = x+dx, z+dz
            if not (-1 <= a <= w.s.w and -1 <= c <= w.s.d): continue
            h = w.ground(P, a, y+dy, c)
            if h is not None and (a, h, c) in seen: rev[(a, h, c)].append(P)
    ok = {p for p in seen if p[0] in (-1, w.s.w) or p[2] in (-1, w.s.d)}; Q = collections.deque(ok)
    while Q:
        p = Q.popleft()
        for r in rev[p]:
            if r not in ok: ok.add(r); Q.append(r)
    return ok
def height(w, P):
    """real height of the feet of somebody standing in cell P"""
    x, y, z = P; n, p, b = w.q(x, y, z)
    if b is not None and b[3] <= .1: return y+b[3]
    b = w.q(x, y-1, z)[2]; return y-1+(b[3] if b else 0)
def traps(w, seen):
    """steps up the search plans although no body can make them. It takes every drop of one block for a way back up as well, and it counts
    a carpet or slab as a full block, so the real step can be nearly two blocks. Whoever is sent that way jumps at the wall for good"""
    out = []; ladder = lambda x, y, z: w.q(x, y, z)[0] == 'ladder'
    for x, y, z in seen:
        if ladder(x, y, z) or ladder(x, y-1, z): continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            L = (x+dx, y-1, z+dz)
            if w.ground((x, y, z), x+dx, y, z+dz) == y-1 and not ladder(*L) and not ladder(L[0], y-2, L[2]) and height(w, (x, y, z))-height(w, L) > 1.25: out.append((L, (x, y, z)))
    return out
def climbs(w, seen):
    """[(top rung, height of the climb)] for every floor where people get on a ladder and off again above its top rung. Only odd climbs up to 7
    are safe there (rule 11 in CLAUDE.md). Not listed: ladders whose top rung is level with the upper floor, people walk off those sideways,
    and mine pieces, where the ladder goes on in the next piece"""
    N = ((1, 0), (-1, 0), (0, 1), (0, -1)); out = set(); furn = re.compile('shelf|rack|barrel|chest|table|composter|furnace')
    floors = lambda x, y, z: [w.q(x+dx, y-1, z+dz)[0] for dx, dz in N if (x+dx, y, z+dz) in seen and w.surf(x+dx, y-1, z+dz) == 'W']
    for x, y, z in w.s.find(lambda k, p: k == 'ladder'):
        if w.q(x, y+1, z)[0] == 'ladder' or y == w.s.b.shape[0]-1 or floors(x, y, z) or not floors(x, y+1, z): continue
        q = y-1
        while w.q(x, q, z)[0] == 'ladder':
            if any(not furn.search(k) for k in floors(x, q, z)): out.add(((x, y, z), y-q))
            q -= 1
    return sorted(out)
class Chains(W):
    """the same building with chains one can climb. The server pack has a mod that allows it, and after the vine research colonists do it (rule 17)"""
    def q(s, x, y, z): n, p, b = super().q(x, y, z); return ('ladder', {}, b) if n == 'chain' else (n, p, b)
class NoLadder(W):
    """the same building without one ladder"""
    def q(s, x, y, z): return ('air', {}, None) if (x, z) == s.col and super().q(x, y, z)[0] == 'ladder' else super().q(x, y, z)
def columns(bp):
    """{(x, z): [rungs from the lowest up]}"""
    out = collections.defaultdict(list); [out[(x, z)].append(y) for x, y, z in sorted(bp.find(lambda k, p: k == 'ladder'), key=lambda c: c[1])]; return out
def ladders(w, seen):
    """[(ladder, what is wrong)] (rule 11 in CLAUDE.md). While the builder sets the rungs he needs a place to stand within four blocks of the next one. Without
    it the mod sends him up over the rung that is still missing, and he hangs there. So people never climb more than four blocks from one floor or landing
    to the next. A ladder nobody needs has no lowest rung: the mod plans no way up there, and a player jumps on"""
    N = ((1, 0), (-1, 0), (0, 1), (0, -1)); out = []; furn = re.compile('shelf|rack|barrel|chest|table|composter|furnace')
    if 'mineshaft' in w.s.path: return out
    for (x, z), Y in columns(w.s).items():
        F = lambda sn, v: [y for y in range(Y[0]-1, Y[-1]+2) if any((x+i, y, z+j) in sn and v.surf(x+i, y-1, z+j) == 'W' and not furn.search(v.q(x+i, y-1, z+j)[0]) for i, j in N)]
        foot = (x, Y[0]-1, z) in seen and w.surf(x, Y[0]-2, z) == 'W'
        if not any((x, y, z) in seen for y in Y):
            if not foot: out.append(((x, Y[0], z), 'nobody gets on: the lowest rung has to be one block above a floor in the open'))
            continue
        if foot: out.append(((x, Y[0], z), 'without its lowest rung, but people get on all the same: from something one block high beside its foot, or from above'))
        v = NoLadder(w.s); v.col = (x, z); base = F(v.walk(), v); L = F(seen, w)
        out += [((x, z), f'{b-a} blocks from the floor at {a} up to the next one at {b}: at most 4, set a landing beside the ladder') for a, b in zip(L, L[1:]) if b-a > 4 and b not in base]
    return out
def upgrade(A, B):
    """[(ladder, what is wrong)] while level A becomes level B. The builder takes a wall block of another kind away first and the rung on it drops, from the
    lowest up. If they all drop, nobody gets on until the new ladder stands. A piece that stays, or a new floor one step above the old ladder, is a trap"""
    w = W(A); seen = w.walk(); out = []; N = ((1, 0), (-1, 0), (0, 1), (0, -1)); D = {'north': (0, 1), 'south': (0, -1), 'west': (1, 0), 'east': (-1, 0)}
    v = W(B)
    for (x, z), Y in columns(A).items():
        if not any((x, y, z) in seen for y in Y): continue
        dx, dz = D[A.at(x, Y[0], z)[1]['facing']]; ch = [y for y in Y if A.at(x+dx, y, z+dz) != B.at(x+dx, y, z+dz)]; t = Y[-1]
        if 0 < len(ch) < len(Y): out.append(((x, z), f'the wall changes behind {len(ch)} of its {len(Y)} rungs, so a piece of it stays and ends in the air. Change the block behind every rung or behind none'))
        if not ch and v.q(x, t+1, z)[0] != 'ladder' and any(v.surf(x+i, t+1, z+j) == 'W' and v.passable(x+i, t+2, z+j) for i, j in N): out.append(((x, z), f'the new floor is one step above the old ladder that ends at {t}'))
    return out
def beside(seen, c, dy=(0, -1, 1)):
    x, y, z = c; return any((x+dx, y+d, z+dz) in seen for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)) for d in dy) or (x, y+1, z) in seen
def run(path, verbose=True):
    b = S(path); w = W(b); seen = w.walk(); ok = back(seen, w); out = []
    trap = [p for p in seen if p not in ok]
    if trap: out.append(f'{len(trap)} spots with no way back out e.g. {sorted(trap)[:4]}')
    t = traps(w, seen)
    if t: out.append(f'{len(t)} steps up that are too high for a body e.g. from {t[0][0]} to {t[0][1]}')
    t = [c for c in climbs(w, seen) if c[1] % 2 == 0 or c[1] > 7]
    if t: out.append(f'{len(t)} ladders people do not get off e.g. top rung {t[0][0]}, {t[0][1]} above the floor')
    if w.falls: out.append(f'{len(w.falls)} possible long falls e.g. {sorted(w.falls)[:2]}')
    F = lambda *ks: b.find(lambda k, p: k in ks)
    T = [('hut', [b.a])]+[(k, F(k)) for k in ('blockminecoloniesrack', 'furnace', 'crafting_table', 'brewing_stand', 'smoker', 'bookshelf', 'barrel', 'chest')]+[('bed', b.find(lambda k, p: k.endswith('_bed') and p['part'] == 'foot'))]
    for k, L in T:
        miss = [c for c in L if not beside(ok, c, (0, -1, 1, -2) if k in ('bookshelf', 'barrel') else (0, -1, 1))]
        if miss: out.append(f'{k}: {len(miss)} of {len(L)} without standing room beside, e.g. {miss[:4]}')
    for c in b.find(lambda k, p: k.endswith('_door') and p['half'] == 'lower'):                       # both sides of every door must be usable
        f = b.at(*c)[1]['facing']; dx, dz = {'north': (0, -1), 'south': (0, 1), 'east': (1, 0), 'west': (-1, 0)}[f]
        for s in (1, -1):
            q = (c[0]+s*dx, c[1], c[2]+s*dz)
            if q not in ok: out.append(f'door side blocked: door {c}, cell {q} is {b.at(*q)[0]}')
    for t, L in b.tags.items():
        if t in ('groundlevel', 'building_sign', 'cobble', 'invisible'): continue
        miss = [c for c in L if c not in ok and not beside(ok, c)]
        if miss: out.append(f'tag {t}: {miss[:4]} not reached')
    return b, w, seen, ok, out
if __name__ == '__main__':
    n = 0
    for p in blueprint_files():
        r = p[len(ROOT):-10]
        if not any(a in r for a in sys.argv[1:]) or not re.search(r'\d$', r): continue
        b, w, seen, ok, out = run(p); n += 1
        if not b.at(*b.a)[0].split(':')[1].startswith('blockhut'): continue
        print(('FAIL ' if out else 'ok   ')+r, len(ok)); [print('     -', o) for o in out]
    print(n, 'files')
