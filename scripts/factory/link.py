#!/usr/bin/env python3
"""The factory's storage line as two block lists: link = the storage parts of the factory, their limits, the buried cable to the owner's storage controller and a small power source beside it; towers = the line on to the
four white fuel towers. factory_pack.py builds both; docs/airbase/FACTORY.md, "What stands where", says how it works.

    python3 scripts/factory/link.py <folder>                                  writes link.json and towers.json: palette, cells [x, y, z, number in the palette, number in `before`], limits, check
    OLD_LAND=<copy of the world> python3 scripts/factory/link.py --search      looks for the three buried ways anew (solid natural rock only, no pipe beside it) and prints their corners: put them into STORAGE_WAY,
                                                                              POWER_WAY and TOWERS_WAY below, then factory_pack.py --record
Places inside the factory are written in the plan's own numbers: world = plan + OFF."""
import collections, hashlib, heapq, json, os, pathlib, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'groundpack'), os.path.join(HERE, '..', 'fuel')]
import fuel_towers as FUEL_PACK  # noqa: E402
import oldland  # noqa: E402

CORNER = (-1257, 42, 4920); OFF = (CORNER[0] + 7, CORNER[1] + 1, CORNER[2] + 12); W = lambda p: (p[0] + OFF[0], p[1] + OFF[1], p[2] + OFF[2])
RS = 'refinedstorage:'; CABLE, ECABLE, STONE = RS + 'cable[waterlogged=false]', 'mekanism:basic_universal_cable', 'minecraft:stone'
NEXT = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; beside = lambda p: [(p[0] + a, p[1] + b, p[2] + c) for a, b, c in NEXT]

# ======================================================================================================================== what comes out where
#  name, chest (importer below it), item that is counted, limit = the storage never holds more than this through the factory, plan x of the bay, side of the bay (+1 south, -1 north), by-product with a higher limit of its own
BAYS = [('iron', (12, 1, 2), 'minecraft:iron_ingot', 4096, 12, 1, 'minecraft:iron_nugget'), ('copper', (19, 1, 2), 'minecraft:copper_ingot', 4096, 19, 1, 'create:copper_nugget'),
        ('zinc', (26, 1, 2), 'create:zinc_ingot', 2048, 26, 1, 'create:zinc_nugget'), ('gold', (33, 1, 2), 'minecraft:gold_ingot', 2048, 33, 1, 'minecraft:gold_nugget'),
        ('andesite alloy', (12, 1, -3), 'create:andesite_alloy', 4096, 12, -1, 'create:crushed_raw_iron'), ('gravel', (19, 1, -2), 'minecraft:gravel', 4096, 19, -1, None),
        ('sand', (26, 1, -2), 'minecraft:sand', 4096, 26, -1, None), ('glass', (33, 1, -2), 'minecraft:glass', 4096, 33, -1, None)]
GUARD = 16384                                                                  # by-products come 1:1 with the goods and hardly anybody uses them: at 8192 a bay would stand still after 4096 used ingots
HALL = [('wheat', (47, 1, 0), 'minecraft:wheat', 2048), ('food', (49, 1, 0), 'minecraft:baked_potato', 2048), ('cardboard', (46, 1, 5), 'create:cardboard', 2048)]
RESERVE = (48000, 40000)                                                       # mB in the hall tank: from 48 buckets on the grid may take, under 40 it stops: the rest belongs to the engines
WEST = 2                                                                       # plan x where the cable leaves the factory to the north, under the floor
def item(i): return '{resource:{type:"refinedstorage:item",item:"%s",components:{}},amount:1L}' % i
def detector(d, i, n): return RS + 'detector[direction=%s,powered=false,waterlogged=false]' % d, '{amount:%.1fd,mode:2,fm:0b,rf:{s0:%s}}' % (n, item(i))          # gives a signal while the storage holds more than n
IMPORTER = RS + 'importer[direction=up,waterlogged=false]', '{fim:0,fm:0b,rm:2}'          # works only without a signal


def inner():
    C = {}

    def put(p, s, t=None, why=''):
        if p in C and (C[p][0] != s and s != CABLE and C[p][0] != CABLE): raise ValueError((p, C[p], s))
        if not (p in C and s == CABLE and C[p][0] != CABLE): C[p] = (s, t, why)
    for n, c, it, lim in HALL: put((c[0], 0, c[2]), *IMPORTER, 'importer %s' % n); put((c[0], -1, c[2]), *detector('up', it, lim), 'limit %s' % n)
    for n, c, it, lim, ox, s, by in BAYS:
        # the importer has its own limit switch below it: when the storage line is cut (its chunks asleep while the chunk loaders keep the bays running, or no power) every switch lets go and the chests fill; without this one each
        # return would push eight full chests over the limits
        put((c[0], 0, c[2]), *IMPORTER, 'importer %s' % n); put((c[0], -1, c[2]), *detector('up', it, lim), 'limit at the chest %s' % n); put((ox + 1, 3, 9 * s), *detector('down', it, lim), 'limit %s' % n)
        put((ox, 3, 9 * s), *detector('down', it, lim), 'lamp %s' % n)              # the same limit right below the lamp ("Lamp = stopped") beside the clutch
        if by: put((ox + 2, 3, 9 * s), CABLE, None, 'to the guard'); put((ox + 2, 4, 9 * s), *detector('down', by, GUARD), 'guard %s' % by.split(':')[1])
    for x in range(WEST, 50): put((x, -1, 0), CABLE, None, 'main line under the corridor')
    for n, c, *_ in HALL + BAYS:
        for z in range(min(c[2], 0), max(c[2], 0) + 1): put((c[0], -1, z), CABLE, None, 'to the importer')
    for n, c, it, lim, ox, s, by in BAYS:
        for z in range(0, 10): put((ox + 1, -1, z * s), CABLE, None, 'to the limit switch')
        for y in (0, 1, 2): put((ox + 1, y, 9 * s), CABLE, None, 'to the limit switch')
    # the biodiesel of the hall tank shows up in the owner's grid (am 2 = take only, rm 1 = works with a signal); the switch beside it keeps the last buckets for the engines
    put((43, 0, -4), RS + 'external_storage[direction=up,waterlogged=false]', '{am:2,fim:0,fm:0b,pri:0,epri:0,ve:0b,rm:1}', 'biodiesel of the hall tank')
    put((44, 0, -4), 'create:stockpile_switch[facing=south,level=0,target=ceiling]', '{OnAboveAmount:%.1ff,OffBelowAmount:%.1ff,Inverted:0b}' % RESERVE, 'keeps the last buckets for the engines')
    for z in range(-4, 0): put((43, -1, z), CABLE, None, 'to the biodiesel')
    for z in range(-13, 0): put((WEST, -1, z), CABLE, None, 'out to the north')
    return {W(p): v for p, v in C.items()}


# ======================================================================================================================== the small power source: 6 heat generators in one closed pocket of lava, front (the only side that gives power) to the south
GEN, N = (-1277, 59, 4872), 6


def power():
    gx, gy, gz = GEN; C = {}; lava = ('minecraft:lava[level=0]', None, 'lava jacket')
    for i in range(N):
        x = gx + 2 * i; C[x, gy, gz] = ('mekanismgenerators:heat_generator[active=false,facing=south,fluid_logged=lava]', None, 'generator'); C[x, gy + 1, gz] = C[x, gy - 1, gz] = C[x, gy, gz - 1] = lava; C[x, gy, gz + 1] = (ECABLE, None, 'power cable')
    for i in range(N + 1): C[gx - 1 + 2 * i, gy, gz] = lava
    for x in range(gx, gx + 2 * N - 1): C[x, gy, gz + 2] = (ECABLE, None, 'power cable')
    return C


# ======================================================================================================================== the buried ways, corner by corner, found by --search in the copy of the world of 2026-12-24, 10:12 PM Pacific
STORAGE_WAY = [(-1273, 67, 4878), (-1277, 67, 4878), (-1277, 62, 4878), (-1277, 62, 4918), (-1277, 42, 4918), (-1248, 42, 4918)]
POWER_WAY = [(-1277, 59, 4874), (-1277, 59, 4875), (-1277, 62, 4875), (-1277, 62, 4877), (-1277, 67, 4877), (-1277, 67, 4876), (-1274, 67, 4876)]
TOWERS_WAY = [(-1091, 67, 4895), (-1093, 67, 4895), (-1093, 67, 4927), (-1187, 67, 4927), (-1187, 42, 4927), (-1187, 42, 4932), (-1188, 42, 4932)]
CUBE = (-1274, 67, 4876)                                                       # the place right below the owner's energy cube; open to the cable passage: whoever puts a cable at -1274 66 4876 has joined
ENDS = [(-1273, 68, 4876), (-1273, 68, 4877), (-1273, 67, 4877), (-1273, 67, 4878)]          # storage cable: holes under controller and colonists' grid (air today) and two places below the depot's floor
OPEN = {(-1273, 67, 4876), (-1274, 66, 4876), (-1273, 66, 4876), (-1273, 67, 4879)}          # places that stay as they are: the passage, and the small pocket under the free spot of the depot's floor
POCKET = (-1273, 66, 4879)                                                     # closes that pocket against the cave below
ROOMS = [((-1250, 42, 4920), (-1189, 57, 4944)), ((-1256, 36, 4925), (-1250, 90, 4931))]          # the factory, its lift
line = FUEL_PACK.line                                                          # all places of a line through its corners
within = lambda p, b, m=0: all(b[0][i] - m <= p[i] <= b[1][i] + m for i in (0, 1, 2))
NATURAL = set('stone dirt gravel diorite granite andesite tuff deepslate clay sand calcite smooth_basalt dripstone_block coarse_dirt sandstone rooted_dirt'.split())


def kind(s):
    """0 solid natural rock or earth, 1 air, 2 liquid, 3 built, 4 loose (sand, gravel)"""
    m, n = s.split('[')[0].split(':')
    if m == 'minecraft' and n in ('air', 'cave_air'): return 1
    if n in ('water', 'lava'): return 2
    if m == 'minecraft' and n in ('sand', 'gravel', 'red_sand'): return 4
    return 0 if m == 'minecraft' and n in NATURAL or n.endswith('_ore') or s.startswith('create_new_age:magnetite_block') else 3


def search(L, start, goal, extra=(), free=()):
    """the cheapest closed way through solid natural rock: never through or beside a liquid, never through anything built; caves beside it cost more (they have to be closed), and so does every corner"""
    extra, memo = set(extra), {}; k = lambda p: memo.setdefault(p, kind(L.read(*p)) if L.has(*p) else 2)

    def cost(p):
        if p in extra or k(p) in (2, 3) or any(within(p, r, 1) for r in ROOMS): return None
        near = [k(q) for q in beside(p)]; return None if 2 in near else {0: 1., 4: 1.5, 1: 4.}[k(p)] + sum({0: 0, 1: 2, 3: 6, 4: 1}[q] for q in near)
    todo, done = [(0, start, None)], {}
    while todo:
        c, p, frm = heapq.heappop(todo)
        if p in done: continue
        done[p] = frm
        if p == goal: break
        for a, o in zip(NEXT, beside(p)):
            q = None if o in done else 1. if o in free or o == goal else cost(o)
            if q is not None: heapq.heappush(todo, (c + q + (0 if frm is None or tuple(p[i] - frm[i] for i in (0, 1, 2)) == a else .05), o, p))
    if goal not in done: return None
    out = [goal]
    while done[out[-1]] is not None: out.append(done[out[-1]])
    out = out[::-1]; return [out[0]] + [b for a, b, c in zip(out, out[1:], out[2:]) if tuple(b[i] - a[i] for i in (0, 1, 2)) != tuple(c[i] - b[i] for i in (0, 1, 2))] + [goal]


def pipes():
    """the fuel pipes that lie in the ground since the oil station and the towers: never touched, and never right beside our cable"""
    p = set(FUEL_PACK.feed()) | set(FUEL_PACK.way()) | {c for y in (65, 67) for c in line([(-1119, y, 4733), (-1119, y, 4895), (-1100, y, 4895)])}; return p, {q for c in p for q in beside(c)}


# ======================================================================================================================== the two lists
class Rows:
    """palette, before and cells of a list"""
    def __init__(s, L): s.L, s.pal, s.ix, s.before, s.bx, s.cells = L, [], {}, [], {}, []

    def add(s, p, state, data, why, step, group):
        k = (state, data, group, why); b = s.L.at(*p)
        if k not in s.ix: s.ix[k] = len(s.pal); s.pal.append({'state': state, **({'nbt': data} if data else {}), 'step': step, 'group': group, 'what': why})
        if b not in s.bx: s.bx[b] = len(s.before); s.before.append(b)
        s.cells.append([*p, s.ix[k], s.bx[b]])

    def box(s): return [[min(c[i] for c in s.cells) for i in (0, 1, 2)], [max(c[i] for c in s.cells) for i in (0, 1, 2)]]


def link_list(L):
    I, P = inner(), power(); RT = {p: (CABLE, None, 'storage cable') for p in line(STORAGE_WAY)}; RT.update({p: (CABLE, None, 'storage cable, end under the controller') for p in ENDS[:3]})
    for p in line(POWER_WAY): P.setdefault(p, (ECABLE, None, 'power cable'))
    every = {**I, **RT, **P}; assert len(every) == len(I) + len(RT) + len(P), 'the groups overlap'; S = {}
    for p in [*RT, *P]:
        for q in beside(p):
            if not (q in every or q in OPEN or within(q, ROOMS[0]) or q == (-1274, 68, 4876) or q[1] >= 68) and kind(L.at(*q)) in (1, 2, 4): S[q] = (STONE, None, 'closes a cave')
    if kind(L.at(*POCKET)) == 1: S[POCKET] = (STONE, None, 'closes a cave')
    groups = [('inner', I), ('route', RT), ('power', P), ('seal', S)]; R = Rows(L)
    for g, G in groups:                                                        # nothing but natural ground, the open holes and the pocket under the depot may be in the way
        for p in sorted(G, key=lambda p: (p[1], p[2], p[0])): s, t, why = G[p]; assert g == 'inner' or kind(L.at(*p)) in (0, 1, 4), (g, p, L.at(*p)); R.add(p, s, t, why, 'solid' if s == STONE else 'liquid' if s.startswith('minecraft:lava') else 'machine', g)
    return {'about': 'LINK: storage parts, limits, buried cable and small power source of the factory. World coordinates. cells = [x, y, z, number in palette, number in before]. A cell that factory.json names too: this list wins (all refinedstorage blocks come from here).',
            'corner': CORNER, 'box': R.box(), 'steps': ['solid', 'machine', 'liquid'],
            'why': {'solid': 'closes cave cells beside the lines: first', 'machine': 'cables, importers, limit switches, generators: no order among them', 'liquid': 'the lava jacket: last, when the generators and the cables stand'},
            'palette': R.pal, 'before': R.before, 'cells': R.cells,
            'limits': [{'item': it, 'limit': lim, 'switch': W((ox + 1, 3, 9 * s)), 'lamp_switch': W((ox, 3, 9 * s)), 'chest_switch': W((c[0], -1, c[2])), 'chest': W(c), 'stops': 'the bay (clutch above the switch)'} for n, c, it, lim, ox, s, by in BAYS]
                    + [{'item': it, 'limit': lim, 'switch': W((c[0], -1, c[2])), 'chest': W(c), 'stops': 'the importer above it, then the chest fills and the line backs up'} for n, c, it, lim in HALL]
                    + [{'item': by, 'limit': GUARD, 'switch': W((ox + 2, 4, 9 * s)), 'chest': W(c), 'stops': 'the bay (clutch beside the switch)'} for n, c, it, lim, ox, s, by in BAYS if by],
            'check': [[*p, t] for g, G in groups for p, (s, t, why) in sorted(G.items()) if t],
            'join_power': {'at': [-1274, 66, 4876], 'how': 'any Mekanism universal cable set there (from the cable passage) joins the line to the cube'},
            'undo': 'lava cells first (back to their `before`), then everything else back to `before`; nothing in these blocks holds goods of the owner'}


UNDER = {(-1094, 69, 4891): 'diesel, tower 1', (-1088, 69, 4891): 'gasoline, tower 2', (-1094, 69, 4899): 'diesel, tower 3', (-1088, 69, 4899): 'gasoline, tower 4'}          # right below the four tanks


def towers_list(L):
    pipe, near = pipes(); C = {p: (RS + 'external_storage[direction=up,waterlogged=false]', '{am:2,fim:0,fm:0b,pri:0,epri:0,ve:0b,rm:0}', w) for p, w in UNDER.items()}          # am 2 = take only; rm 0 = always
    for p in [(-1094, 68, z) for z in range(4891, 4900)] + [(-1088, 68, z) for z in range(4891, 4900)] + [(x, 68, 4895) for x in range(-1093, -1088)]: assert p not in pipe and kind(L.at(*p)) == 0, (p, L.at(*p)); C[p] = (CABLE, None, 'under the towers')
    way = line(TOWERS_WAY); assert not set(way) & pipe and not set(way[1:]) & near, 'the way touches a fuel pipe'
    for p in way: assert kind(L.at(*p)) == 0 and all(q in way or kind(L.at(*q)) not in (1, 2, 4) for q in beside(p)), ('the way is not closed at', p); C[p] = (CABLE, None, 'buried way')
    for x in range(-1200, -1188): C[x, 42, 4932] = (CABLE, None, 'under the floor of the farm hall')          # joins the last switch of the first list at -1201 42 4932
    R = Rows(L); [R.add(p, *C[p], 'machine', 'towers') for p in sorted(C, key=lambda p: (p[1], p[2], p[0]))]
    return {'about': 'LINK, upload 2: the four white fuel towers on the storage network, take only. Comes after link.json (joins it at -1201 42 4932) and after the fuel pack.', 'box': R.box(), 'steps': ['machine'], 'palette': R.pal, 'before': R.before, 'cells': R.cells,
            'check': [[*p, t] for p, (s, t, w) in sorted(C.items()) if t], 'undo': 'every cell back to `before`; holds no goods'}


def main(args):
    L = oldland.load(HERE + '/oldland.json')
    if '--search' in args:
        if not isinstance(L, oldland.World): sys.exit('this needs a copy of the world: OLD_LAND=<folder>')
        P, a = power(), W((WEST, -1, -13)); st = search(L, STORAGE_WAY[0], (a[0], a[1], a[2] - 1), P, ENDS); print('STORAGE_WAY =', st); first = (GEN[0], GEN[1], GEN[2] + 2)
        print('POWER_WAY =', search(L, first, CUBE, set(line(st)) | set(ENDS) | set(P) - {first}, {CUBE, (-1275, 67, 4876)})); p, near = pipes(); print('TOWERS_WAY =', search(L, TOWERS_WAY[0], TOWERS_WAY[-1], p | near)); return
    for n, j in (('link', link_list(L)), ('towers', towers_list(L))):
        b = json.dumps(j, separators=(',', ':')).encode(); print('%s: %d places, box %s, sha256 %s; what lies there: %s' % (n, len(j['cells']), j['box'], hashlib.sha256(b).hexdigest(), dict(collections.Counter(j['before'][c[4]].split('[')[0] for c in j['cells']))))
        if args: os.makedirs(args[0], exist_ok=True); pathlib.Path(args[0], n + '.json').write_bytes(b)


if __name__ == '__main__': main(sys.argv[1:])
