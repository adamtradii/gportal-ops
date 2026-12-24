"""Neighbour-dependent block states exactly as the game computes them: fences, bars, panes, walls (low / tall, post up),
fence gates in a wall, stair corners, leaves counting to their log, note blocks. A blueprint whose states differ from what the game makes of them still works, but
the builder finds a "wrong" block at every upgrade. Checked against the real server (bench/, shape check)."""
DIRS = ['north', 'east', 'south', 'west']; STEP = {'north': (0, -1), 'east': (1, 0), 'south': (0, 1), 'west': (-1, 0)}
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}; CCW = {'north': 'west', 'west': 'south', 'south': 'east', 'east': 'north'}; CW = {v: k for k, v in CCW.items()}
AXIS = {'north': 'z', 'south': 'z', 'east': 'x', 'west': 'x'}
NO_JOIN = ('leaves', 'barrier', 'pumpkin', 'melon', 'shulker_box')                  # full cubes that nothing connects to (Block.isExceptionForConnection)
POSTS = ('lantern', 'torch', 'chain', 'end_rod', 'lightning_rod', 'pressure_plate', '_sign', 'banner')      # things on top that make a wall keep its post

SOUND = {'bass': ('planks', '_log', '_wood', 'bookshelf', 'barrel', 'crafting_table'), 'guitar': ('wool',), 'snare': ('sand', 'gravel', 'concrete_powder'),
         'basedrum': ('stone', 'andesite', 'diorite', 'granite', 'deepslate', 'concrete', 'terracotta', 'bricks', 'quartz', 'basalt', 'tuff')}      # only what the pack can stand a note block on

def _parse(b):
    if '[' not in b: return b, {}
    n, p = b[:-1].split('['); return n, dict(i.split('=') for i in p.split(','))
def _mk(n, p): return n+('['+','.join(f'{k}={p[k]}' for k in sorted(p))+']' if p else '')
def _kind(n, p):
    if n.endswith('_fence_gate'): return 'gate'
    if n.endswith('_wall') and p.get('north') in ('none', 'low', 'tall'): return 'wall'
    if n.endswith('_fence') and 'north' in p: return 'nfence' if n == 'minecraft:nether_brick_fence' else 'fence'
    if (n == 'minecraft:iron_bars' or n.endswith('glass_pane')) and 'north' in p: return 'pane'
    if n.endswith('_stairs') and 'shape' in p: return 'stairs'
    return None

def apply(cells, full):
    """cells: {(x, y, z): state}, changed in place. full(state): does the block have a full side face?"""
    P = {q: _parse(b) for q, b in cells.items()}; K = {q: k for q, (n, p) in P.items() if (k := _kind(n, p))}
    solid = lambda q: q in cells and full(cells[q]) and not any(e in P[q][0] for e in NO_JOIN)
    side = lambda q, d: (q[0]+STEP[d][0], q[1], q[2]+STEP[d][1])
    gate = lambda q, d: K.get(q) == 'gate' and AXIS[P[q][1]['facing']] != AXIS[d]          # a gate joins the fence on its two ends only
    st = lambda q: P[q][1] if K.get(q) == 'stairs' else None
    shapes = {}
    for q, k in K.items():
        if k != 'stairs': continue
        p = P[q][1]; f = p['facing']; shape = 'straight'
        free = lambda d: (o := st(side(q, d))) is None or o['facing'] != f or o['half'] != p['half']
        a, b = st(side(q, f)), st(side(q, OPP[f]))
        if a and a['half'] == p['half'] and AXIS[a['facing']] != AXIS[f] and free(OPP[a['facing']]): shape = 'outer_left' if a['facing'] == CCW[f] else 'outer_right'
        elif b and b['half'] == p['half'] and AXIS[b['facing']] != AXIS[f] and free(b['facing']): shape = 'inner_left' if b['facing'] == CCW[f] else 'inner_right'
        shapes[q] = shape
    for q, s in shapes.items(): P[q][1]['shape'] = s
    def back(q, d):
        """stairs at q: is their side towards d a full face? straight: the high side; inner corner: two high sides; outer corner: none"""
        if K.get(q) != 'stairs': return False
        p = P[q][1]; f = p['facing']
        return d in {'straight': (f,), 'inner_left': (f, CCW[f]), 'inner_right': (f, CW[f])}.get(p['shape'], ())
    joined = {}
    for q, k in K.items():
        if k in ('gate', 'stairs'): continue
        joined[q] = {}
        for d in DIRS:
            o = side(q, d); ok = K.get(o)
            joined[q][d] = solid(o) or back(o, OPP[d]) or (ok in ('pane', 'wall') if k in ('pane', 'wall') else ok == k) or (k != 'pane' and gate(o, d))
    for q, k in K.items():
        if k in ('fence', 'nfence', 'pane'): P[q][1].update({d: 'true' if joined[q][d] else 'false' for d in DIRS})
    for q in sorted((q for q, k in K.items() if k == 'wall'), key=lambda q: -q[1]):        # top down: the wall above decides
        p = P[q][1]; u = (q[0], q[1]+1, q[2]); an, ap = P.get(u, (None, {})); ak = K.get(u)
        cover = solid(u) or bool(an and an.endswith('_slab') and ap.get('type') in ('bottom', 'double'))
        for d in DIRS:
            tall = cover or (ak == 'wall' and ap.get(d) != 'none') or (ak in ('pane', 'fence', 'nfence') and ap.get(d) == 'true')
            p[d] = 'none' if not joined[q][d] else 'tall' if tall else 'low'
        n, s, e, w = (p[d] for d in ('north', 'south', 'east', 'west'))
        if ak == 'wall' and ap.get('up') == 'true': up = True
        elif (n == s == e == w == 'none') or (n == 'none') != (s == 'none') or (e == 'none') != (w == 'none'): up = True
        elif n == s == 'tall' or e == w == 'tall': up = False
        else: up = cover or ak in ('pane', 'fence', 'nfence') or bool(an and any(t in an for t in POSTS))
        p['up'] = 'true' if up else 'false'
    for q, k in K.items():
        if k == 'gate':
            p = P[q][1]; ends = ('east', 'west') if AXIS[p['facing']] == 'z' else ('north', 'south')
            p['in_wall'] = 'true' if any(K.get(side(q, d)) == 'wall' for d in ends) else 'false'
    done = set(K)
    # leaves: steps to the nearest log through other leaves, 7 = none near
    ring = [q for q, (n, p) in P.items() if n.endswith(('_log', '_wood', '_stem', '_hyphae')) and n.startswith('minecraft:')]; far = {q for q, (n, p) in P.items() if 'distance' in p and 'persistent' in p}
    done |= far; left = set(far)
    for k in range(1, 8):
        nxt = []
        for x, y, z in ring:
            for q in ((x+1, y, z), (x-1, y, z), (x, y+1, z), (x, y-1, z), (x, y, z+1), (x, y, z-1)):
                if q in left: left.discard(q); P[q][1]['distance'] = str(k); nxt.append(q)
        ring = nxt
    for q in left: P[q][1]['distance'] = '7'
    for q, (n, p) in P.items():                                                            # note block: sound of the block below
        if n == 'minecraft:note_block':
            u = P.get((q[0], q[1]-1, q[2]), ('minecraft:air', {}))[0].split(':')[1]; done.add(q)
            p['instrument'] = next((v for v, ks in SOUND.items() if any(k in u for k in ks)), 'harp')
    for q in done: cells[q] = _mk(*P[q])
