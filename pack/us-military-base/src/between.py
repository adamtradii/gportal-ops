"""Half-built states: what stands there while a hired builder puts the next level over the old one, layer by layer, in the mod's order of work.
Two things stop him for good although both finished levels are fine (rule 14 in CLAUDE.md):
  HEAD  a new bed, slab, stair or seat in a cell where he may stand, and beside it a lamp, chain or rod of the OLD level two blocks above the floor. The game
        lifts him onto the new block, on the way off his head meets the lamp, his feet stay on the edge, and the mod takes him for standing next door
  STEP  a slab or another low thing in front of a block that is one block higher, old or new: 1.5 up, and a body jumps 1.25. The search takes every step
        down by one for a way back up as well, so it sends him there again and again
A step that lasts one or two layers is left out: by the time he gets there it is gone.
And one thing that sets the house on fire where the mod Amendments is installed, as in the owner's pack (rule 15):
  FIRE  a hanging lamp of the old level loses its hold: the old rest is cleared from the top down, and a ceiling block that is swapped for another kind is
        gone for a moment. The lamp falls, and from more than 2.4 blocks it burns
usage: python src/between.py [filter ...]      about a minute for all upgrades"""
import collections, os, re, sys
from multiprocessing import Pool
import numpy as np
import modwalk
from check import S, ROOT
from paths import files
# order of work: solid blocks from the bottom up, then what falls or withers, then the old rest is cleared from the top down, then everything that needs a hold
LATE = re.compile(r'(\w+_door|\w*carpet|torch|wall_torch|lantern|soul_lantern|ladder|(?!potted_)\w+_sapling|\w+_sign|\w+_button|\w*rail|\w+_banner|lever|repeater|comparator|'
                  r'tripwire_hook|sugar_cane|bamboo|cactus|nether_wart|dandelion|poppy|azure_bluet|oxeye_daisy|cornflower|\w+_tulip|(?!potted_)fern|short_grass|vine|snow|farmland|'
                  r'dirt_path|bell|cocoa|sweet_berry_bush|(red|brown)_mushroom|kelp|sea_pickle|redstone_wire|scaffolding|candle|campfire|soul_campfire|cake|gate_iron|gate_wood|'
                  r'\w+_coral_block|\w+_pressure_plate|decorationcontroller|barrel_block|blockhutfield|blockminecoloniesnamedgrave|blockfluidsubstitution)')
WEAK = re.compile(r'(sand|red_sand|gravel|\w+_concrete_powder|anvil|\w+_leaves)')
KEEP = ('blocksubstitution', 'blocktagsubstitution', 'blocksolidsubstitution', 'water')
AIR, STAY, SOLID, SOFT, DECO = range(5)
def stage(name):
    k = name.split(':')[1]
    return AIR if k == 'air' else STAY if k in KEEP else DECO if LATE.fullmatch(k) else SOFT if WEAK.fullmatch(k) else SOLID
class Mix(S):
    """level A on its way to level B"""
    def __init__(s, A, B):
        s.w, s.h, s.d, s.path, s.a, s.g, s.tags, s.te = B.w, B.h, B.d, B.path, B.a, B.g, B.tags, {}
        s.pal = A.pal+B.pal; s.b = A.b.astype(np.int32); s.B = B.b.astype(np.int32)+len(A.pal)
        s.stage = np.array([stage(q[0]) for q in B.pal])[B.b]; s.air = np.array([q[0] == 'minecraft:air' for q in s.pal])
    def states(s):
        yield 'start', s
        for want, name, ys in ((SOLID, 'solid', range(s.h)), (SOFT, 'soft', range(s.h)), (AIR, 'clear', range(s.h-1, -1, -1)), (DECO, 'late', range(s.h))):
            for y in ys:
                k = s.stage[y] == want
                if (~s.air[s.b[y][k]]).any() if want == AIR else (s.b[y][k] != s.B[y][k]).any(): s.b[y][k] = s.B[y][k]; yield f'{name} {y}', s
class Walk(modwalk.W):
    def go(s, before):
        """every place people get to: from outside, and from where they stood a layer ago"""
        b = s.s; Q = collections.deque(); seen = set(); steps = set(); rung = lambda c: s.q(*c)[0] == 'ladder'
        for x in range(-1, b.w+1):
            for z in range(-1, b.d+1):
                if x in (-1, b.w) or z in (-1, b.d): Q.append((x, b.g+1, z))
        for x, y, z in before:
            if not (s.passable(x, y, z) and s.passable(x, y+1, z, True)): continue
            if rung((x, y, z)): Q.append((x, y, z)); continue
            for i in range(1, 30):                                                   # floor gone: down to the next one
                t = s.surf(x, y-i, z)
                if t != 'D': Q.extend([(x, y-i+1, z)]*(t == 'W')); break
        seen.update(Q)
        while Q:
            P = Q.popleft(); x, y, z = P; L = rung(P)
            for dx, dy, dz in ([(0, 1, 0), (0, -1, 0)] if L else [(0, -1, 0)]*s.passable(x, y-1, z))+[(0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0)]:
                a, c = x+dx, z+dz
                if not (-1 <= a <= b.w and -1 <= c <= b.d): continue
                h = s.ground(P, a, y+dy, c)
                if h is None: continue
                t = (a, h, c); e = (x, h, z) if h > y+dy else (a, y+dy, c)
                if h != y+dy and (dx or dz) and rung(e) and e not in seen: seen.add(e); Q.append(e)
                if (dx or dz) and abs(h-y) == 1 and not (L or rung(t) or rung((x, y-1, z)) or rung((a, h-1, c))): steps.add((P, t) if h > y else (t, P))
                if t not in seen: seen.add(t); Q.append(t)
        return seen, steps
def step(A, B):
    """{(from, to): [states]}: steps up of more than 1.25 blocks that the search plans"""
    out = collections.defaultdict(list); seen = ()
    for name, m in Mix(A, B).states():
        w = Walk(m); seen, up = w.go(seen)
        for p, t in up:
            if modwalk.height(w, t)-modwalk.height(w, p) > 1.25: out[(p, t)].append(name)
    return {k: v for k, v in out.items() if len(v) > 2}
def head(A, B):
    """[(new low block, cell beside it, what hangs there)]"""
    a, b = modwalk.W(A), modwalk.W(B); out = []; turn = {'east': (1, 0), 'west': (-1, 0), 'south': (0, 1), 'north': (0, -1)}
    top = lambda q: 0 if q[2] is None else .5 if q[0].endswith('_stairs') and q[1]['half'] == 'bottom' else q[2][3]
    def now(x, y, z, layer):                                                         # solid blocks up to this layer are new, the rest is old
        n = b.q(x, y, z); return n if y <= layer and stage(B.at(x, y, z)[0]) == SOLID else a.q(x, y, z)
    for x, y, z in B.find(lambda k, p: k not in ('air',)+KEEP and stage('m:'+k) in (SOLID, SOFT)):
        n = b.q(x, y, z); t = top(n)
        if not .27 <= t < 1 or a.q(x, y, z)[:2] == n[:2] or top(a.q(x, y, z)) > .1 or y < 1 or top(now(x, y+1, z, y)) > .1 or top(now(x, y-1, z, y)) < .4: continue
        for d in turn.values():
            if n[0].endswith('_stairs') and turn[n[1]['facing']] == d: continue       # the high side of a stair
            c = (x+d[0], z+d[1]); q = now(c[0], y+2, c[1], y); lamp = q[0].endswith('lantern')
            if not (lamp or q[0] in ('chain', 'end_rod', 'lightning_rod', 'iron_bars') or q[0].endswith(('_pane', '_fence'))): continue
            if 2+(.0625 if lamp and q[1].get('hanging') == 'true' else 0) < t+1.8 and top(now(c[0], y, c[1], y)) <= .1 and top(now(c[0], y+1, c[1], y)) <= .1 and top(now(c[0], y-1, c[1], y)) >= .4:
                out.append(((n[0], (x, y, z)), (c[0], y, c[1]), (q[0], (c[0], y+2, c[1]))))
    return out
def holds(q):
    """does a lamp hang on under this block: the middle of its lower face"""
    n, p, b = q
    if b is None: return n == 'chain'
    if n.endswith(('_slab', '_stairs', 'trapdoor')): return p.get('type') in ('bottom', 'double') or p.get('half') == 'bottom' and p.get('open') != 'true'
    return b[2] == 0 and b[0] < .44 and b[1] > .56 and b[4] < .44 and b[5] > .56
def fire(A, B):
    """[(state, lamp, blocks it falls, what it lands on)]"""
    out = []; gone = set(); M = Mix(A, B); kind = np.unique([q[0] for q in M.pal], return_inverse=True)[1]; old = M.b.copy()
    for name, m in M.states():
        w = modwalk.W(m); swap = kind[old] != kind[m.b]; old = m.b.copy()
        for x, y, z in m.find(lambda k, p: k in ('lantern', 'soul_lantern') and p.get('hanging') == 'true'):
            if (x, y, z) in gone or holds(w.q(x, y+1, z)) and (swap[y, z, x] or not swap[y+1, z, x]): continue
            gone.add((x, y, z)); g = y-1
            while g > 0 and not ((b := w.q(x, g, z)[2]) and b[0] < .69 and b[1] > .31 and b[4] < .69 and b[5] > .31): g -= 1
            b = w.q(x, g, z)[2]; d = y-g-(b[3] if b else 1)
            if d > 2.4: out.append((name, (x, y, z), d, w.q(x, g, z)[0]))
    return out
def look(job):
    r, p, q = job; A, B = S(p), S(q)
    out = [f'HEAD  {r}: new {n[0]} {n[1]}, and beside it at {c} a {h[0]} hangs at {h[1]}' for n, c, h in head(A, B)]
    out += [f'FIRE  {r}: lamp {c} loses its hold at {n} and falls {d:g} blocks onto {k}' for n, c, d, k in fire(A, B)]
    return out+[f'STEP  {r}: from {a} up to {b}, {v[0]} .. {v[-1]} ({len(v)} layers)' for (a, b), v in sorted(step(A, B).items())]
if __name__ == '__main__':
    F = {p[len(ROOT):-10]: p for p in files()}; J = []
    for r, p in F.items():
        m = re.fullmatch(r'(.*?)([2-9])', r); o = m and f'{m[1]}{int(m[2])-1}'
        if o in F and (len(sys.argv) < 2 or any(f in r for f in sys.argv[1:])): J.append((f'{o} -> {m[2]}', F[o], p))
    n = 0
    with Pool(min(4, os.cpu_count() or 1)) as pool:
        for out in pool.imap(look, sorted(J, key=lambda j: -os.path.getsize(j[2]))):
            for line in out: print(line, flush=True); n += 1
    print(f'{len(J)} upgrades checked, {n} places to change'); sys.exit(n > 0)
