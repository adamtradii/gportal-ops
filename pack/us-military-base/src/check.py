"""Independent checker. Reads finished .blueprint files from disk and tests them the way a colony would use them.
usage: python src/check.py [filter ...] [-v]   e.g. python src/check.py fundamentals/ military/barracks"""
import sys, collections, re, json, os
from paths import OUT, files as blueprint_files
from bp import load
from engine import STATES, BE, full, norm
ROOT = OUT+'/'
N4 = {'north': (0, -1), 'east': (1, 0), 'south': (0, 1), 'west': (-1, 0)}; OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}
PLANT = ('dandelion', 'poppy', 'azure_bluet', 'oxeye_daisy', 'cornflower', 'sapling', 'fern', 'short_grass', 'sugar_cane', 'nether_wart')
class S:
    """one loaded blueprint; coordinates relative to file (y includes foundation)"""
    def __init__(s, p):
        n, (s.w, s.h, s.d), b = load(p); s.n = n; s.path = p[len(ROOT):-10]
        s.pal = [(str(x['Name']), {k: str(v) for k, v in x.get('Properties', {}).items()}) for x in n['palette']]
        s.b = b; o = n['optional_data']['structurize']['primary_offset']; s.a = tuple(int(o[k]) for k in 'xyz')
        s.te = {(int(t['x']), int(t['y']), int(t['z'])): t for t in n['tile_entities']}; s.tags = collections.defaultdict(list)
        t = s.te.get(s.a)
        if t is not None and t.get('blueprintDataProvider') is not None:
            for q in t['blueprintDataProvider']['posTagMap']:
                for m in q['tagNameList']: s.tags[str(m['tagName'])].append(tuple(int(q['tagPos'][k])+s.a[i] for i, k in enumerate('xyz')))
        s.g = s.tags['groundlevel'][0][1] if s.tags.get('groundlevel') else 0
    def at(s, x, y, z):
        if 0 <= x < s.w and 0 <= y < s.h and 0 <= z < s.d:
            q = s.pal[int(s.b[y, z, x])]
            return ('structurize:blocksolidsubstitution', {}) if y <= s.g and q[0] == 'structurize:blocksubstitution' else q      # ground left as it is
        return ('structurize:blocksolidsubstitution', {}) if y <= s.g else ('minecraft:air', {})
    def k(s, c): return s.at(*c)[0].split(':')[1]
    def find(s, f):
        ids = [i for i, (n, p) in enumerate(s.pal) if f(n.split(':')[1], p)]
        import numpy as np
        ys, zs, xs = np.where(np.isin(s.b, ids)) if ids else ([], [], []); return [(int(x), int(y), int(z)) for x, y, z in zip(xs, ys, zs)]
def solid(q):
    n, p = q; k = n.split(':')[1]
    if k in ('blocksubstitution', 'blockfluidsubstitution', 'blocktagsubstitution', 'air', 'water'): return False
    if k in ('blocksolidsubstitution', 'blockminecoloniesrack', 'glass', 'glowstone', 'barrel', 'target'): return True
    if k.startswith('blockhut') and k not in ('blockhutfield',) or k.endswith('quarry'): return True
    return full(n+('['+','.join(f'{a}={b}' for a, b in p.items())+']' if p else ''))
def kind(q):
    """O open, L low step you can stand on inside the cell, H ladder, X blocked, F full"""
    n, p = q; k = n.split(':')[1]
    if solid(q): return 'F'
    if k in ('air', 'blocksubstitution', 'blocktagsubstitution', 'structure_void') or k in PLANT or k.endswith(('_sapling', '_sign', 'torch', '_button', '_carpet', 'carpet', 'lever', 'rail')) or k == 'decorationcontroller': return 'O'
    if k.endswith('_door') and not k.startswith('iron'): return 'O'
    if k.endswith('_fence_gate') or k.startswith('gate_'): return 'O'
    if k == 'ladder': return 'H'
    if k.endswith('_slab'): return 'L' if p.get('type') == 'bottom' else 'T'
    if k.endswith('_stairs'): return 'L' if p.get('half') == 'bottom' else 'T'
    if k in ('farmland', 'dirt_path'): return 'T'
    return 'X'
def walk(s):
    """every feet position a citizen can reach from outside the lot"""
    K = {}
    def kd(x, y, z):
        c = (x, y, z)
        if c not in K: K[c] = kind(s.at(x, y, z))
        return K[c]
    def head(x, y, z): return kd(x, y, z) in 'OH'
    def stand(x, y, z):
        f = kd(x, y, z)
        if not head(x, y+1, z): return False
        if f == 'L': return True
        if f == 'H': return True
        if f != 'O': return False
        return kd(x, y-1, z) in ('F', 'T', 'H') 
    g = s.g+1; Q = collections.deque(); seen = set()
    for x in range(-1, s.w+1):
        for z in range(-1, s.d+1):
            if x in (-1, s.w) or z in (-1, s.d): Q.append((x, g, z)); seen.add((x, g, z))
    while Q:
        x, y, z = Q.popleft(); nx = []
        if kd(x, y, z) == 'H' or kd(x, y-1, z) == 'H':
            if kd(x, y+1, z) in 'OH' and kd(x, y, z) == 'H': nx.append((x, y+1, z))
            if kd(x, y-1, z) == 'H': nx.append((x, y-1, z))
        for dx, dz in N4.values():
            a, c = x+dx, z+dz
            if not (-1 <= a <= s.w and -1 <= c <= s.d): continue
            if stand(a, y, c): nx.append((a, y, c))
            elif stand(a, y+1, c) and head(x, y+2, z): nx.append((a, y+1, c))
            else:
                for q in (1, 2, 3):
                    if not head(a, y-q+1, c) and kd(a, y-q+1, c) != 'L': break
                    if stand(a, y-q, c): nx.append((a, y-q, c)); break
        for c in nx:
            if c not in seen and stand(*c) and 0 <= c[1] < s.h: seen.add(c); Q.append(c)
    return seen
def near(seen, c, r=1, dy=(-2, 1)):
    return any((c[0]+dx, c[1]+q, c[2]+dz) in seen for dx in range(-r, r+1) for dz in range(-r, r+1) for q in range(dy[0], dy[1]+1))
def light(s):
    """block light; returns dark roofed cells people can walk in"""
    L = {}; Q = collections.deque()
    for c in s.find(lambda k, p: k in ('lantern', 'glowstone', 'torch', 'wall_torch', 'sea_lantern', 'jack_o_lantern', 'campfire') and p.get('lit') != 'false'):
        L[c] = 15; Q.append(c)
    while Q:
        x, y, z = c = Q.popleft(); v = L[c]-1
        if v <= 0: continue
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            q = (x+d[0], y+d[1], z+d[2])
            if not (0 <= q[0] < s.w and 0 <= q[1] < s.h and 0 <= q[2] < s.d): continue
            k = s.k(q)
            if kind(s.at(*q)) == 'F' and 'glass' not in k and k not in ('blockminecoloniesrack',) and not k.startswith('blockhut'): continue
            if L.get(q, 0) < v: L[q] = v; Q.append(q)
    return L
def cramped(s):
    """places the mod walks people to although a body (1.8 high) does not fit: its path search takes closed trapdoors for open space"""
    out = []; shut = lambda q: q[0].endswith('trapdoor') and q[1].get('open') != 'true'; open_ = lambda q: kind(q) in 'OH' or q[0].endswith('trapdoor')
    def top(q):
        """height of the floor a block gives, None if nobody stands on it"""
        if shut(q): return .1875 if q[1].get('half') == 'bottom' else 1
        k = kind(q); return None if k in 'OH' or k == 'X' and q[0].endswith(('fence', 'wall', 'bars', 'pane', 'chain', 'trapdoor')) else .5 if k == 'L' and q[0].endswith('slab') else 1
    def stand(x, y, z): return top(s.at(x, y-1, z)) is not None and open_(s.at(x, y, z)) and open_(s.at(x, y+1, z))
    def fits(x, y, z):
        lo, feet, head = top(s.at(x, y-1, z))-1, s.at(x, y, z), s.at(x, y+1, z)
        if shut(feet): lo = max(lo, top(feet))
        return (2 if not shut(head) else 1 if head[1].get('half') == 'bottom' else 1.8125)-lo >= 1.8
    for x, y, z in s.find(lambda k, p: k.endswith('trapdoor') and p.get('open') != 'true'):
        for c in ((x, y, z), (x, y-1, z)):
            if stand(*c) and not fits(*c) and any(stand(c[0]+dx, c[1]+dy, c[2]+dz) and fits(c[0]+dx, c[1]+dy, c[2]+dz) for dx, dz in N4.values() for dy in (0, 1, -1)): out.append(c)
    return out
MEASURED = {'agriculture/husbandry/stable': {(3, 2, 4), (5, 2, 6)}}        # doors in reach of each other, at a right angle: nobody stuck in 3,702 walks on the
                                                                           # test server, 2,834 of them turned so that the second door stays in reach (R180, MIR_R90)
def waits(s):
    """rule 18: gates and doors with another one in reach of whoever waits in front of them. The mod opens one of them at a time, by chance; if the right one
    stays shut too long he is moved on and slides off beside it. His middle waits .425 from the middle of a gate's cell, where full blocks beside the gate hold
    him, but .8 from that of a door on the side its leaf hangs on, in front of the wall. Reach is 2.24 to one corner of the other cell; which one it is turns
    with the building, so the nearest counts"""
    P = {c: s.at(*c) for c in s.find(lambda k, p: k.endswith('_fence_gate') or k.endswith('_door') and not k.startswith('iron') and p['half'] == 'lower')}; out = []
    isgate = lambda c: P[c][0].endswith('gate'); fine = MEASURED.get(s.path.rstrip('12345'), ())
    for c, (n, p) in P.items():
        x, y, z = c; dx, dz = N4[p['facing']]; r = .425 if isgate(c) else .8; ends = [(x+dz, y, z+dx), (x-dz, y, z-dx)]
        pair = [q for q in ends if q in P and isgate(q) == isgate(c) and P[q][1]['facing'] in (p['facing'], OPP[p['facing']])]
        for o in P:
            if o == c or c in fine and o in fine or o in pair and not isgate(c): continue                       # the two leaves of a double door: 0 of 848 walks
            d = (-1,) if isgate(o) and not isgate(c) else (-1, 1)                                               # two doors: 3 free cells, whichever way they open
            if min((abs(x-o[0]+i*dx*r)-.5)**2+(abs(z-o[2]+i*dz*r)-.5)**2 for i in d)+(y-o[1])**2 > 5: continue
            if not isgate(c) or any(q not in pair and not solid(s.at(*q)) for q in ends): out.append((c, o)); break
    return out
def check(s):
    out = []; bad = lambda m: out.append(m); hut = s.at(*s.a)[0]; hk = hut.split(':')[1]; m = re.match(r'(.*?)(\d)?$', s.path); l = int(m.group(2) or 0)
    for n, p in s.pal:
        if n not in STATES: bad('unknown block '+n); continue
        for k, v in p.items():
            if k in STATES[n] and v not in [str(q) for q in STATES[n][k]]: bad(f'bad state {n} {k}={v}')
    isanchor = hk.startswith('blockhut') or hk.endswith('quarry') or hk in ('decorationcontroller', 'blocktagsubstitution')
    if not isanchor and 'mineshafts' not in s.path and 'fields/field' not in s.path: bad('anchor is '+hut)
    if isanchor and not s.tags.get('groundlevel') and 'quarryshaft' not in s.path: bad('no groundlevel tag')
    for c in s.find(lambda k, p: ('minecolonies:'+k in BE or 'minecraft:'+k in BE and k not in ('spruce_planks', 'air')) and not (k == 'blockhutfield' and p.get('half') == 'upper')):
        k = s.k(c)
        if k in ('blockminecoloniesrack', 'barrel', 'furnace', 'chest', 'lectern', 'decorationcontroller') or k.startswith('blockhut') or k.endswith(('_bed', 'quarry')):
            if c not in s.te: bad(f'{k} at {c} has no data')
    for c in s.te:
        if s.k(c) == 'air': bad(f'data on air at {c}')
    # --- physical support
    for c in s.find(lambda k, p: True if k in ('lantern', 'ladder', 'chain', 'wall_torch', 'torch', 'campfire', 'sand', 'gravel', 'anvil', 'brewing_stand') or k.endswith(('_door', '_bed', '_wall_sign', '_sapling')) or k in PLANT or k == 'decorationcontroller' else False):
        n, p = s.at(*c); k = n.split(':')[1]; x, y, z = c; up, dn = s.at(x, y+1, z), s.at(x, y-1, z)
        if k == 'lantern':
            if p['hanging'] == 'true' and not (solid(up) or kind(up) == 'T' or up[0].endswith(('chain', 'fence', 'slab', 'bars', 'wall'))): bad(f'hanging lantern without support {c}')
            if p['hanging'] == 'false' and not (solid(dn) or kind(dn) == 'T' or dn[0].endswith(('fence', 'wall', 'bars'))): bad(f'standing lantern without support {c} on {dn[0]}')
        elif k == 'ladder' or k.endswith('_wall_sign') or k == 'wall_torch':
            dx, dz = N4[OPP[p['facing']]]; q = s.at(x+dx, y, z+dz)
            if not solid(q): bad(f'{k} not attached {c} -> {q[0]}')
        elif k.endswith('_door'):
            o = s.at(x, y+1, z) if p['half'] == 'lower' else s.at(x, y-1, z)
            if o[0] != n or o[1]['half'] == p['half']: bad(f'half door {c}')
            if p['half'] == 'lower' and not solid(dn): bad(f'door without floor {c}')
        elif k.endswith('_bed'):
            dx, dz = N4[p['facing']]; q = s.at(x+dx, y, z+dz) if p['part'] == 'foot' else s.at(x-dx, y, z-dz)
            if q[0] != n or q[1]['part'] == p['part'] or q[1]['facing'] != p['facing']: bad(f'broken bed {c}')
        elif k == 'decorationcontroller':
            d = p['facing']; q = dn if d == 'down' else up if d == 'up' else s.at(x+N4[d][0], y, z+N4[d][1])
            if not solid(q) and kind(q) != 'T': bad(f'plaque not attached {c} {d}')
        elif k in PLANT or k.endswith('_sapling'):
            if dn[0].split(':')[1] not in ('grass_block', 'dirt', 'coarse_dirt', 'podzol', 'moss_block', 'farmland', 'blocksolidsubstitution', 'mud', 'sand', 'soul_sand'): bad(f'{k} on {dn[0]} {c}')
        elif k in ('sand', 'gravel', 'campfire', 'anvil', 'brewing_stand'):
            if not (solid(dn) or kind(dn) == 'T'): bad(f'{k} unsupported {c} on {dn[0]}')
    c = cramped(s)
    if c: bad(f'{len(c)} spots under a closed trapdoor where people get stuck e.g. {c[:3]}')
    c = [q for t in ('sit_in', 'sit_out') for q in s.tags.get(t, ()) for dx, dz in N4.values() if s.at(q[0]+dx, q[1]+2, q[2]+dz)[0].endswith('lantern') and kind(s.at(q[0]+dx, q[1], q[2]+dz)) in 'OH']
    if c: bad(f'{len(c)} seats with a lamp in front of them at head height, whoever climbs on hits it e.g. {c[:3]}')
    # places the mod's path search sends people to although they cannot get there (rules 11 and 13 in CLAUDE.md)
    import modwalk
    w = modwalk.W(s); paths = w.walk()
    for top, n in modwalk.climbs(w, paths):
        if n % 2 == 0 or n > 7: bad(f'top rung {top} is {n} above the floor: people miss the top and hang there. Odd and at most 7, or one more rung level with the upper floor')
    for c, m2 in modwalk.ladders(w, paths): bad(f'ladder {c}: {m2}')
    c = [(x, y, z) for x, y, z in s.find(lambda k, p: k in ('gate_iron', 'gate_wood') and p.get('open') != 'true') if s.k((x, y+1, z)) == s.k((x, y, z)) != s.k((x, y-2, z))]
    if c: bad(f'gate shut in the blueprint at {c[0]}: the two lowest rows have to be raised (open=true), or the builder shuts himself out while he sets it')
    if any(q[0] == 'minecraft:chain' for q in s.pal):
        c = sorted(set(modwalk.Chains(s).walk())-set(paths))
        if c: bad(f'{len(c)} places people only get into where chains can be climbed, as on the server, e.g. {c[:3]} (rule 17): they get caught there')
    c = modwalk.traps(w, paths)
    if c: bad(f'{len(c)} steps too high for a body that the mod takes for a way, e.g. from {c[0][0]} on {s.k((c[0][0][0], c[0][0][1]-1, c[0][0][2]))} up to {c[0][1]}')
    for c, o in waits(s):
        if s.k(c).endswith('gate'): bad(f'gate {c} with {s.k(o)} {o} in reach of whoever waits at it: he slides off beside it, so it needs a full block at both ends (rule 18)')
        else: bad(f'door {c} with {s.k(o)} {o} in reach of whoever waits at it (rule 18): move one of them, 3 free cells between two doors in one line')
    # floating pieces: every block must connect to the ground through neighbours
    solidset = {c for c in s.find(lambda k, p: k not in ('air', 'blocksubstitution', 'blockfluidsubstitution', 'water', 'blocktagsubstitution'))}
    Q = collections.deque(c for c in solidset if c[1] <= s.g); seen = set(Q)
    while Q:
        x, y, z = Q.popleft()
        for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            q = (x+d[0], y+d[1], z+d[2])
            if q in solidset and q not in seen: seen.add(q); Q.append(q)
    fl = solidset-seen
    if fl and 'bridge' not in s.path and ('mineshaft' not in s.path or hk.endswith('quarry')): bad(f'{len(fl)} floating blocks e.g. {sorted(fl)[:3]} {s.k(sorted(fl)[0])}')
    if not (hk.startswith('blockhut') or hk.endswith('quarry')) or hk in ('blockhutplantationfield', 'blockhutfield') or l == 0: return out, {}
    # --- use
    seen = walk(s); F = lambda *ks: s.find(lambda k, p: k in ks)
    beds = s.find(lambda k, p: k.endswith('_bed') and p.get('part') == 'head'); racks = F('blockminecoloniesrack'); name = hk[8:]
    stats = dict(racks=len(racks), beds=len(beds), furnace=len(F('furnace')), shelf=len(F('bookshelf')), sit=len(s.tags.get('sit', []))+len(s.tags.get('sit_in', []))+len(s.tags.get('sit_out', [])), walk=len(seen))
    if not near(seen, s.a): bad('hut block cannot be reached')
    elif not any((s.a[0]+dx, s.a[1], s.a[2]+dz) in seen for dx, dz in N4.values()): bad('no free spot right beside the hut block, the worker searches for one without end')
    for what, L, r in (('rack', racks, 1), ('bed', beds, 1), ('furnace', F('furnace'), 1), ('crafting table', F('crafting_table'), 1), ('brewing stand', F('brewing_stand'), 1), ('compost barrel', F('barrel_block'), 1), ('soul sand', F('soul_sand'), 2), ('compost soil', F('composted_dirt'), 2), ('beehive', F('beehive'), 2), ('grave', F('blockminecoloniesnamedgrave'), 1), ('dummy', F('carved_pumpkin'), 1)):
        miss = [c for c in L if not near(seen, c, r, (-3, 2) if what in ('soul sand', 'compost soil') else (-2, 1))]
        if miss: bad(f'{len(miss)} of {len(L)} {what}(s) out of reach e.g. {miss[:3]}')
    for t, L in s.tags.items():
        if t in ('groundlevel', 'building_sign', 'portal', 'cobble', 'gate', 'invisible'): continue
        miss = [c for c in L if not near(seen, c, 1, (-1, 1))]
        if miss: bad(f'tag {t}: {len(miss)} of {len(L)} spots out of reach e.g. {miss[:3]}')
    need = {'citizen': dict(beds=l), 'hospital': dict(beds=l), 'tavern': dict(beds=4), 'barrackstower': dict(beds=l), 'archery': dict(beds=l), 'combatacademy': dict(beds=l), 'guardtower': dict(beds=1), 'stable': dict(beds=l),
            'baker': dict(furnace=l), 'cook': dict(furnace=l, sit=4*l), 'kitchen': dict(furnace=l), 'smeltery': dict(furnace=l), 'stonesmeltery': dict(furnace=l), 'glassblower': dict(furnace=l), 'dyer': dict(furnace=1),
            'warehouse': dict(racks=(24, 36, 72, 92, 120)[l-1]), 'builder': dict(racks=(1, 3, 4, 6, 8)[l-1]), 'school': dict(sit=2*l), 'library': dict(shelf=(10, 17, 36, 53, 90)[l-1], sit=2*l), 'university': dict(shelf=(3, 7, 23, 35, 40)[l-1])}.get(name, {})
    for k, v in need.items():
        if stats[k] < v: bad(f'needs {v} {k}, has {stats[k]}')
    cnt = {'alchemist': [('brewing_stand', l), ('soul_sand', 2*l), ('spruce_leaves', l)], 'archery': [('target', l)], 'combatacademy': [('carved_pumpkin', l)], 'composter': [('barrel_block', l)], 'florist': [('composted_dirt', 4*l)], 'beekeeper': [('beehive', l)], 'graveyard': [('blockminecoloniesnamedgrave', 8*l)], 'barracks': [('blockhutbarrackstower', min(l, 4))]}.get(name, [])
    for k, v in cnt:
        if len(F(k)) < v: bad(f'needs {v} {k}, has {len(F(k))}')
    tg = {'archery': [('work', l)], 'gatehouse': [('knight', 2), ('archer', 2), ('gate', 1)], 'stable': [('stall', l)], 'miner': [('ladder', 1), ('cobble', 1)], 'netherworker': [('portal', 1)], 'plantation': [('sugar', 4), ('cactus', 2), ('bamboo', 2)], 'tavern': [('sit', 4), ('work', 1)]}.get(name, [])
    for k, v in tg:
        if len(s.tags.get(k, [])) < v: bad(f'needs {v} {k} tags, has {len(s.tags.get(k, []))}')
    if name == 'alchemist' and s.tags.get('work'): bad('work tags: this worker walks to the hut block and to the tag in turns and never finishes a potion')
    for c in F('carved_pumpkin'):
        if s.k((c[0], c[1]-1, c[2])) != 'hay_block': bad('dummy head not on hay')
    if name == 'concretemixer' and len(s.find(lambda k, p: k == 'water' and p['level'] in '34567')) < 5: bad('too few setting spots')
    if name == 'netherworker':
        x, y, z = s.tags['portal'][0]
        if any(s.k((x+i, y+j, z)) != 'air' for i in (0, 1) for j in (1, 2, 3)) or any(s.k(c) != 'obsidian' for c in [(x+i, y, z) for i in (0, 1)]+[(x+i, y+4, z) for i in (0, 1)]+[(x+i, y+j, z) for i in (-1, 2) for j in (1, 2, 3)]): bad('portal frame broken')
    # dark corners indoors
    L = light(s); roof = lambda x, y, z: any(kind(s.at(x, q, z)) in 'FT' for q in range(y+2, s.h))
    rc = {}
    def inside(x, y, z):                                                  # roofed on all sides, so eaves and porches do not count
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = (x+dx, y, z+dz)
                if q not in rc: rc[q] = 0 <= q[0] < s.w and 0 <= q[2] < s.d and roof(*q)
                if not rc[q]: return False
        return True
    dark = [c for c in seen if 0 <= c[0] < s.w and 0 <= c[2] < s.d and L.get(c, 0) == 0 and inside(*c)]
    if dark: bad(f'{len(dark)} dark indoor spots (mobs) e.g. {sorted(dark)[:3]}')
    return out, stats
def main(flt):
    import modwalk
    files = blueprint_files(); fam = collections.defaultdict(dict); nbad = 0
    for p in files:
        s = S(p)
        if flt and not any(f in s.path for f in flt): continue
        o, st = check(s); m = re.match(r'(.*?)(\d)?$', s.path); fam[m.group(1)][int(m.group(2) or 0)] = s
        if o: nbad += 1; print('FAIL', s.path, st); [print('     -', x) for x in o[:14]]
        elif '-v' in sys.argv: print('ok  ', s.path, st)
    for f, d in fam.items():                                              # levels must line up so upgrades work in place
        L = sorted(d)
        for a, b in zip(L, L[1:]):
            if a == 0: continue
            A, B = d[a], d[b]
            if (A.w, A.h, A.d) != (B.w, B.h, B.d): print('FAIL', f, a, '->', b, 'size changes', (A.w, A.h, A.d), (B.w, B.h, B.d)); nbad += 1
            if A.a != B.a or A.at(*A.a) != B.at(*B.a): print('FAIL', f, a, '->', b, 'hut block moves', A.a, B.a); nbad += 1
            r = {c for c in A.find(lambda k, p: k == 'blockminecoloniesrack')}-{c for c in B.find(lambda k, p: k == 'blockminecoloniesrack')}
            if r: print('FAIL', f, a, '->', b, f'{len(r)} racks vanish (players would lose the slot) e.g. {sorted(r)[:3]}'); nbad += 1
            g = [{c: X.k(c) for c in X.find(lambda k, p: k in ('gate_iron', 'gate_wood'))} for X in (A, B)]; g = [c for c in g[0] if g[1].get(c, g[0][c]) != g[0][c]]
            if g: print('FAIL', f, a, '->', b, f'gate of another kind at {sorted(g)[0]}: while it is swapped the gate stays shut and the builder waits in front of it for good'); nbad += 1
            for c, m2 in modwalk.upgrade(A, B): print('FAIL', f, a, '->', b, f'ladder {c}: {m2}'); nbad += 1
            if b > 1 and A.b.shape == B.b.shape and A.pal == B.pal and (A.b == B.b).all(): print('FAIL', f, a, '->', b, 'levels identical'); nbad += 1
    print(sum(len(d) for d in fam.values()), 'files checked,', nbad, 'with problems')
if __name__ == '__main__': main([a for a in sys.argv[1:] if not a.startswith('-')])
