#!/usr/bin/env python3
"""land.py: the whole land before and after a farm run, cell by cell, against the lists of everything we build.
A list (<name>_cells.json) = {"new": [[x,y,z,"block[state]"(, "{data}")], ...], "touched": [[x,y,z], ...], "moving": [[x,y,z], ...]}
  new = what stands there when the work is done; touched = cells that the pack may change on the way or around it; moving = things that turn, grow or flow: not compared.
rounds/<round>/stand holds the lists of what stands on the real server already (stand.py); a list with the same name in rounds/<round>/lists replaces it.

    python3 scripts/release_round/land.py <test> <round> [pack that was taken away again ...]        (round.py judge does it by itself)"""
import collections, glob, json, os, re, sys
import numpy as np
import places, stand, world as L
NAT = re.compile(r'(air|cave_air|grass_block|dirt|short_grass|tall_grass|fern|large_fern|dandelion|poppy|azure_bluet|oxeye_daisy|cornflower|clover|huge_clover_petal|sprout|bush|high_grass(_plant)?|tundra_shrub|toadstool|pumpkin(_stem)?|attached_pumpkin_stem|snow|water|kelp(_plant)?|seagrass|bubble_column|vine|sugar_cane|farmland|\w*crop\w*|wheat|carrots|potatoes|beetroots|melon(_stem)?|attached_melon_stem|bamboo(_sapling)?|\w*_leaves|\w*_sapling|leaf_litter|\w*flower\w*|\w*petal\w*|\w*amethyst\w*|stone|\w*mushroom\w*|moss\w*|\w*vines\w*|dirt_path|sweet_berry_bush|cactus|lily_pad|pointed_dripstone|glow_lichen|fire|cobweb)$')
ROCK = re.compile(r'_ore$|:(stone|granite|diorite|andesite|tuff|deepslate|gravel|dirt|clay|sand|calcite|magnetite_block|veridium|asurine|crimsite|ochrum|limestone|smooth_basalt|air|cave_air|water|lava)$|grass|fern|leaves|_log$|flower|petal')
bid = lambda q: q.split('[')[0]; short = lambda q: bid(q).split(':')[-1]; air = lambda q: bid(q).endswith('air')
SAME = {'create:powered_shaft': 'create:shaft', 'createdieselgenerators:powered_engine_shaft': 'create:shaft'}; one = lambda q: SAME.get(bid(q), bid(q))
def load(rnd):
    """name -> new {cell: block}, data {cell: text}, touched, moving"""
    out = {}
    if not os.path.isdir(places.round_(rnd, 'stand')): stand.write(places.round_(rnd, 'stand'))
    for f in sorted(glob.glob(places.round_(rnd, 'stand', '*_cells.json')))+sorted(glob.glob(places.round_(rnd, 'lists', '*_cells.json'))):
        d = json.load(open(f)); n = os.path.basename(f)[:-len('_cells.json')]
        new = list(d.get('new', []))+[q for k, v in d.items() if k not in ('new', 'touched', 'moving') and isinstance(v, list) for q in v if isinstance(q, list) and len(q) > 3 and isinstance(q[3], str)]          # other lists of blocks beside `new`: the line from the factory to the white towers
        out[n] = dict(new={tuple(q[:3]): q[3] for q in new}, data={tuple(q[:3]): q[4] for q in new if len(q) > 4 and q[4]}, moving={tuple(q[:3]) for q in d.get('moving', [])}, touched={tuple(q[:3]) for q in d.get('touched', [])})
    return out
def life(c, a, b):
    """work of the living colony and of nature that is no plant: says what it is, or None"""
    x, y, z = c; a_, b_ = short(a), short(b); same = a_ == b_
    if -1301 <= x <= -1297 and y == 68 and 4896 <= z <= 4900 and all('concrete' in q or q in ('air', 'water') for q in (a_, b_)): return 'pool of the Concrete Mixer'
    if a_.endswith('_log') and re.search(r'air|_log|_sapling|_leaves', b_) or b_.endswith('_log') and re.search(r'air|_sapling|_leaves|_log', a_): return 'trees of the lumberjack'
    if y < 64 and b_ in ('ladder', 'air', 'cobblestone', 'cobblestone_wall', 'oak_planks', 'spruce_planks', 'torch', 'wall_torch', 'oak_fence', 'spruce_fence', 'stone', 'gravel') or 'guano' in a_+b_: return 'under the ground: miner, bats, gravel'
    if same and '_ore' in a_: return 'redstone ore that glows'
    if same and re.search(r'rack|furnace|door|^gate_|barrel|smoker|lantern|campfire|fence_gate|trapdoor|lever|button|bed$|compost|pressure_plate|observer|hopper|chest|enchant|brewing|lectern|target', a_) or 'rack' in a_ and 'rack' in b_: return 'racks, doors, furnaces in use'
    return None
def check(run, rnd, undone=()):
    """prints what is not as it should be; returns [faults], and the lists"""
    folder = places.result(run); d = np.load(folder+'/changes.npz'); T = [str(q) for q in d['table']]; X = [tuple(int(v) for v in q) for q in d['xyz']]
    b_ = json.load(open(folder+'/result.json'))['base']; base = b_['local'] if os.path.isdir(b_['local']) else places.farm('base', b_['name']); before = lambda c: L.block(base, *c); P = load(rnd); undone = set(undone); there = {n: p for n, p in P.items() if n not in undone}
    raw, fresh, seen, count, wrong, foreign, alive, natural, near, joins = {}, 0, set(), collections.Counter(), collections.defaultdict(list), collections.defaultdict(list), collections.Counter(), collections.Counter(), collections.defaultdict(list), collections.Counter()
    def unmade(x, z):                                                    # chunks that the start land holds only half made: the game finishes them when a player comes near
        k = (x >> 4, z >> 4)
        if k not in raw: q = L.chunk(base, *k); raw[k] = q is None or str(q.get('Status', '')).split(':')[-1] != 'full'
        return raw[k]
    zone = {(x//5+i, y//5+j, z//5+k) for n, p in P.items() for x, y, z in p['new'] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)}; every = set().union(*(set(p['new']) | p['touched'] | p['moving'] for p in P.values()))
    kept = {tuple(map(int, q)) for w in json.load(open(folder+'/result.json')).get('typed', []) for l in w.get('chat', []) if re.search(r'leave|holds things|yours', l[1]) for q in re.findall(r'(-?\d+) (-?\d+) (-?\d+)', l[1])}; spared = []          # places that an undo names and leaves on purpose
    for c, a, b in zip(X, (T[i] for i in d['old']), (T[i] for i in d['new'])):
        if unmade(c[0], c[2]) or c not in every and ROCK.search(bid(a)) and ROCK.search(bid(b)) and any(unmade(c[0]+i, c[2]+k) for i in (-16, 0, 16) for k in (-16, 0, 16)): fresh += 1; continue
        seen.add(c); who = [n for n, p in P.items() if c in p['new'] or c in p['touched'] or c in p['moving']]; up = [n for n in who if n in there]
        if who:
            count[' + '.join(who)] += 1; want = {one(P[n]['new'][c]) for n in up if c in P[n]['new']}
            if any(c in P[n]['moving'] for n in up): continue
            if want and one(b) not in want and not (air(b) and any(map(air, want))) and not (NAT.search(short(b)) and all(NAT.search(w.split(':')[-1]) for w in want)): wrong['%s: %s instead of %s' % ('/'.join(up), bid(b), '/'.join(want))].append(c)
            elif not up and c in kept: spared.append(c)
            elif not up and {short(a), short(b)} <= {'grass_block', 'dirt'}: natural['grass and dirt under what stood there'] += 1
            elif not up and bid(a) != bid(b) and not (NAT.search(short(a)) and NAT.search(short(b)) and not any(c in P[n]['new'] for n in who)): wrong['%s, not brought back: %s -> %s' % ('/'.join(who), bid(a), bid(b))].append(c)
        elif NAT.search(short(a)) and NAT.search(short(b)):
            natural['%s -> %s' % (short(a), short(b))] += 1
            if tuple(v//5 for v in c) in zone and {short(a), short(b)} & {'stone', 'water'}: near['%s -> %s' % (bid(a), bid(b))].append(c)
        elif life(c, a, b): alive[life(c, a, b)] += 1
        elif bid(a) == bid(b) and any((c[0]+i, c[1]+j, c[2]+k) in every for i, j, k in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0))): joins[bid(a)] += 1
        else: foreign['%s -> %s' % (a, b)].append(c)
    miss = collections.defaultdict(list); left = collections.defaultdict(list)
    def stood(n):                                                        # did it stand in the start land already
        q = [c for c, w in P[n]['new'].items() if not NAT.search(short(w)) and c not in P[n]['moving']][::37]; return sum(one(before(c)) == one(P[n]['new'][c]) for c in q) > len(q)/2
    was = {n for n in undone if n in P and stood(n)}
    for n, p in P.items():
        for c, w in p['new'].items():
            if c in seen or any(c in q['moving'] for q in P.values()): continue
            h = before(c)
            if n in there and one(h) != one(w) and not (air(h) and air(w)) and not (NAT.search(short(h)) and NAT.search(short(w))) and not any(one(h) == one(q['new'].get(c, '')) for q in there.values()): miss[n].append((c, bid(w), bid(h)))
            if n in was and one(h) == one(w) and not NAT.search(short(w)) and not ROCK.search(bid(w)) and not any(c in q['new'] for q in there.values()): left[n].append((c, bid(w)))
    fuel = [(c, T[i]) for c, i in zip(X, d['new']) if re.match(r'(createdieselgenerators|tfmg):(crude_oil|diesel|gasoline)\b', T[i])]; tot = lambda q: sum(map(len, q.values()))
    print('%s: %d cells differ from the start land (%s); in our lists %s; plants, water, stone %d (%s)' % (run, len(X), base.split('/')[-1], dict(count), sum(natural.values()), ', '.join('%s %d' % q for q in natural.most_common(5))))
    if fresh: print('  not counted: %d cells in or beside %d chunks at the edge of the copy that were only half made at the start' % (fresh, sum(raw.values())))
    print('  work of the living colony: %s; blocks of others that only joined ours: %s; stone or water that changed within 10 blocks of ours: %d %s' % (dict(alive), dict(joins), tot(near), {k: v[:2] for k, v in list(near.items())[:4]}))
    if spared: print('  left on purpose by the undo, each one named in the chat: %d %s' % (len(spared), spared[:4]))
    out = []
    for t, q in (('UNEXPLAINED: neither ours nor a plant nor the colony', foreign), ('in our cells, but another block', wrong), ('planned, but not there', miss), ('taken away again, but still there', left)):
        print('  %s: %d' % (t, tot(q))); [print('     %5d  %s  e.g. %s' % (len(v), k[:150], v[:3])) for k, v in sorted(q.items(), key=lambda w: -len(w[1]))[:12]]
        if tot(q): out.append('%s: %d, %s' % (t, tot(q), {k[:90]: v[:2] for k, v in list(q.items())[:3]}))
    print('  open fuel in the land: %s' % (fuel[:6] or 'none')); out += ['open fuel in the land: %s' % fuel[:4]] if fuel else []
    return out, P
if __name__ == '__main__': check(sys.argv[1], sys.argv[2], sys.argv[3:])
