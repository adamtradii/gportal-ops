"""Blueprint writer: local coords x=west->east, z=front(north)->back, y=0 is the ground layer."""
import collections, gzip, io, json, os
import numpy as np, nbtlib
import connect
from nbtlib import Compound, List, Int, Short, Byte, String, IntArray, Double

PACK = 'US Military Base'
from paths import DATA as _S
STATES = json.load(open(_S+'vanilla_states.json')); STATES.update(json.load(open(_S+'mod_states.json')))
for _k in ('blockbarreldeco_onside', 'blockbarreldeco_standing', 'multiblock', 'caliper', 'sceptergold', 'sceptersteel'): STATES.pop('structurize:'+_k, None)      # listed in the assets, but no such block in the installed version
DEF = json.load(open(_S+'vanilla_defaults.json')); BE = json.load(open(_S+'be_ids.json'))
MACH = json.load(open(_S+'machine_blocks.json'))              # blocks of Create and its add-ons, read from the running game: s states, d defaults, e block entity, f full cube
STATES.update({k: v['s'] for k, v in MACH.items()}); DEF.update({k: v.get('d', {}) for k, v in MACH.items()})
MOD_DEF = {'facing': 'north', 'variant': 'blockrackemptysingle', 'hinge': 'left', 'open': 'false', 'mirror': 'false'}
AIR, SUB, SOLID, WATERSUB = 'minecraft:air', 'structurize:blocksubstitution', 'structurize:blocksolidsubstitution', 'structurize:blockfluidsubstitution'
DIRS = ['north', 'east', 'south', 'west']; STEP = {'north': (0, -1), 'east': (1, 0), 'south': (0, 1), 'west': (-1, 0)}
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east'}

_cache = {}
def norm(s):
    """'spruce_stairs[facing=south]' -> full valid state string"""
    if s in _cache: return _cache[s]
    n, _, p = s.partition('['); p = dict(i.split('=') for i in p.rstrip(']').split(',')) if p else {}
    if ':' not in n:
        n = 'minecraft:'+n if 'minecraft:'+n in STATES else 'minecolonies:'+n if 'minecolonies:'+n in STATES else 'structurize:'+n
    if n not in STATES: raise KeyError('unknown block '+s)
    ok = STATES[n]; out = {}
    for k, vals in ok.items():
        v = p.pop(k, None)
        if v is None: v = DEF[n][k] if n in DEF else (MOD_DEF.get(k) if n != 'minecolonies:barrel_block' or k != 'variant' else '0perc')
        if str(v) not in [str(q) for q in vals]: raise ValueError(f'{s}: {k}={v} not in {vals}')
        out[k] = str(v)
    if n == 'minecolonies:decorationcontroller': out['waterlogged'] = 'false'
    if p: raise ValueError(f'{s}: unknown property {p}')
    r = n + ('['+','.join(f'{k}={out[k]}' for k in sorted(out))+']' if out else '')
    _cache[s] = r; return r

def parse(b):
    if '[' not in b: return b, {}
    n, p = b[:-1].split('['); return n, dict(i.split('=') for i in p.split(','))
def mk(n, p): return n+('['+','.join(f'{k}={p[k]}' for k in sorted(p))+']' if p else '')

_rc = {}
def rot(b, r):
    r %= 4
    if not r or '[' not in b: return b
    k = (b, r)
    if k not in _rc:
        n, p = parse(b)
        if p.get('facing') in DIRS: p['facing'] = DIRS[(DIRS.index(p['facing'])+r) % 4]
        if 'axis' in p and r % 2: p['axis'] = {'x': 'z', 'z': 'x', 'y': 'y'}[p['axis']]
        if 'rotation' in p: p['rotation'] = str((int(p['rotation'])+4*r) % 16)
        if 'orientation' in p: raise ValueError('jigsaw')
        if n in MACH and 'north' in p: p.update({DIRS[(i+r) % 4]: v for i, v in enumerate([p[d] for d in DIRS])})       # pipes: their openings turn too
        _rc[k] = mk(n, p)
    return _rc[k]

FULL = set(json.load(open(_S+'full_cubes.json')))            # blocks with full side faces, dumped from the running game (hut blocks are not, racks are)
FULL |= {k for k, v in MACH.items() if 'f' in v or k.endswith(('fluid_tank', 'pumpjack_crank'))}                                       # bars and walls join a tank as well (FluidTankBlock.getBlockSupportShape), and the crank of a pumpjack (seen on the server)
def full(b):
    n, p = parse(b)
    return p.get('type') == 'double' if n.endswith('_slab') else n in FULL

class BP:
    def __init__(s, path, w, d, h, f=1):
        s.path, s.w, s.d, s.h, s.f = path, w, d, h, f
        s.b, s.tags, s.txt, s.nbt, s.ents = {}, collections.defaultdict(list), {}, {}, []
        s.keep = False; s.anchor = None; s.ox = s.oz = s.r = 0; s.rw = w; s.rd = d; s.clip = 0; s.lit = set(); s.stack = []; s.oy = 0
    # -- local frames: a w x d patch placed at ox,oz and turned r quarter turns clockwise
    def frame(s, ox, oz, r, w, d, oy=0): s.stack.append((s.ox, s.oz, s.r, s.rw, s.rd, s.oy)); s.ox, s.oz, s.r, s.rw, s.rd, s.oy = ox, oz, r, w, d, oy; return s
    def pop(s): s.ox, s.oz, s.r, s.rw, s.rd, s.oy = s.stack.pop()
    def g(s, x, y, z):
        w, d = s.rw, s.rd
        for _ in range(s.r): x, z, w, d = d-1-z, x, d, w
        return x+s.ox, y+s.oy, z+s.oz
    def put(s, x, y, z, b):
        X, Y, Z = s.g(x, y, z)
        if not (0 <= X < s.w and -s.f <= Y < s.h and 0 <= Z < s.d): s.clip += 1; return
        if b is None: s.b.pop((X, Y, Z), None)
        else: s.b[(X, Y, Z)] = rot(norm(b), s.r)
    def get(s, x, y, z): return s.b.get(s.g(x, y, z))
    def tag(s, x, y, z, t): s.tags[s.g(x, y, z)].append(t)
    def data(s, x, y, z, **d): s.nbt[s.g(x, y, z)] = Compound(d)             # what a machine holds or is set to; nothing in it may name a direction or a place: it does not turn with the building
    def marker(s, x, y, z, tag):
        """invisible, does nothing by itself (entity minecraft:marker). A script on the server can wait for its tag"""
        X, Y, Z = s.g(x, y, z); s.ents.append(Compound({'id': String('minecraft:marker'), 'Pos': List[Double]([Double(X+.5), Double(Y+s.f+.5), Double(Z+.5)]), 'Tags': List[String]([String(tag)])}))
    def box(s, x0, x1, y0, y1, z0, z1, b):
        for x in range(min(x0, x1), max(x0, x1)+1):
            for y in range(y0, y1+1):
                for z in range(min(z0, z1), max(z0, z1)+1): s.put(x, y, z, b)
    def shell(s, x0, x1, y0, y1, z0, z1, b):
        for x in range(x0, x1+1):
            for z in range(z0, z1+1):
                if x in (x0, x1) or z in (z0, z1):
                    for y in range(y0, y1+1): s.put(x, y, z, b)
    def pad(s, x0, x1, z0, z1, b): s.box(x0, x1, 0, 0, z0, z1, b)
    def hut(s, x, z, name, facing='north', y=1):
        s.anchor = s.g(x, y, z); s.hutname = name; s.put(x, y, z, f'minecolonies:{name if name.endswith("quarry") else "blockhut"+name}[facing={facing}]'); s.tag(x, y-1, z, 'groundlevel')
    def deco(s, x, y, z, facing='north'):
        """decoration anchor: a small plaque on the block it faces"""
        s.anchor = s.g(x, y, z); s.hutname = None; s.put(x, y, z, f'minecolonies:decorationcontroller[facing={facing}]'); s.tags[(s.anchor[0], 0, s.anchor[2])].append('groundlevel')
    def camp(s, x, y, z, ground=0):
        """starter supplies: hidden marker block as anchor"""
        s.anchor = s.g(x, y, z); s.put(x, y, z, 'structurize:blocktagsubstitution'); s.tag(x, y, z, 'invisible'); s.tag(x, ground, z, 'groundlevel')
    # -- finishing
    def connect(s): connect.apply(s.b, full)
    def grid(s, default_ground=SOLID):
        """palette + index array (y,z,x) including foundation layers"""
        H = s.h+s.f; pal = [AIR]; idx = {AIR: 0}; a = np.zeros((H, s.d, s.w), dtype=np.int64)
        def i(b):
            if b not in idx: idx[b] = len(pal); pal.append(b)
            return idx[b]
        if s.keep:                                                       # decoration: leave everything it does not name alone
            a[:] = i(SUB)
            for (x, y, z) in s.b:
                if y == 0 and s.f: a[:s.f, z, x] = i(SOLID)
        else: a[:s.f+1] = i(default_ground)
        for (x, y, z), b in s.b.items(): a[y+s.f, z, x] = i(b)
        return pal, a
    def save(s, root):
        lost = [(c, s.b.get(c)) for c in s.nbt if s.b.get(c, 'air').split('[')[0] not in MACH]; assert not lost, f'{s.path}: something was built over these machines: {lost[:5]}'
        s.connect(); pal, a = s.grid(); H = s.h+s.f; file = s.path+'.blueprint'; name = s.path.split('/')[-1]
        flat = a.ravel(); n = len(flat); q = np.zeros(n+(n & 1), dtype=np.int64); q[:n] = flat
        packed = ((q[0::2] << 16) | q[1::2]); packed = np.where(packed >= 2**31, packed-2**32, packed).astype('>i4')
        ax, ay, az = s.anchor; tes = []; empty = lambda k: List[Compound]([Compound({'empty': Byte(1)}) for _ in range(k)])
        P = lambda x, y, z: Compound({'x': Int(x), 'y': Int(y), 'z': Int(z)})
        def provider(path, nm, c1, c2, tags):
            return Compound({'corner1': P(*c1), 'corner2': P(*c2), 'path': String(path), 'schematicName': String(nm), 'pack': String(PACK),
                             'posTagMap': List[Compound]([Compound({'tagPos': P(*t), 'tagNameList': List[Compound]([Compound({'tagName': String(i)}) for i in v])}) for t, v in tags])})
        me = provider(file, name, (-ax, -(ay+s.f), -az), (s.w-1-ax, s.h-1-ay, s.d-1-az), [((x-ax, y-ay, z-az), v) for (x, y, z), v in sorted(s.tags.items())])
        for (x, y, z), b in sorted(s.b.items(), key=lambda t: (t[0][1], t[0][2], t[0][0])):
            nm, p = parse(b); k = nm.split(':')[1]; t = None
            if k == 'blockminecoloniesrack': t = {'id': String('minecolonies:rack'), 'inventory': empty(27), 'tagSIze': Int(0), 'inWarehouse': Byte(0), 'pos': P(0, 0, 0), 'version': Byte(0)}
            elif k == 'blockhutfield':
                if p.get('half') == 'lower': t = {'id': String('minecolonies:scarecrow')}      # the upper half has none
            elif k == 'blockhutplantationfield' or k == 'decorationcontroller':
                t = {'id': String(BE[nm]), 'path': String(file), 'pack': String(PACK), 'name': String(name), 'rotation': Int(0), 'mirror': Byte(0)}
                if (x, y, z) == s.anchor: t['blueprintDataProvider'] = me
            elif k.startswith('blockhut') or k == 'blockstash' or k.endswith('quarry'):
                main = (x, y, z) == s.anchor; hn = k if k.endswith('quarry') else {'citizen': 'residence'}.get(k[8:], k[8:]) if k != 'blockstash' else 'stash'
                pth = file if main else '/'.join(s.path.split('/')[:-1]+[hn+'0.blueprint'])
                t = {'id': String(BE.get(nm, 'minecolonies:colonybuilding')), 'type': String('minecolonies:'+hn), 'inventory': empty(27), 'colony': Int(0), 'mirror': Byte(0),
                     'inWarehouse': Byte(0), 'version': Int(0), 'tagSIze': Int(0), 'pack': String(PACK), 'path': String(pth), 'pos': P(0, 0, 0),
                     'blueprintDataProvider': me if main else provider(pth, pth.split('/')[-1][:-10], (0, 0, 0), (0, 0, 0), [])}
            elif k == 'blocktagsubstitution':
                pr = Compound(me); pr['path'] = String(''); pr['pack'] = String(''); t = {'id': String('structurize:tagsubstitution'), 'blueprintDataProvider': pr}
            elif k == 'barrel_block': t = {'id': String('minecolonies:barrel'), 'timer': Int(0), 'items': Int(0), 'done': Byte(0)}
            elif k == 'composted_dirt': t = {'id': String('minecolonies:composteddirt')}
            elif k == 'blockminecoloniesnamedgrave': t = {'id': String('minecolonies:namedgrave'), 'content': List[String]([String('Unknown Citizen')])}
            elif k.endswith('_sign'):
                l = (list(s.txt.get((x, y, z), [])) + ['']*4)[:4]
                side = lambda: Compound({'messages': List[String]([String(json.dumps({'text': i})) for i in l]), 'color': String('black'), 'has_glowing_text': Byte(0)})
                t = {'id': String('minecraft:hanging_sign' if 'hanging' in k else 'minecraft:sign'), 'front_text': side(), 'back_text': side(), 'is_waxed': Byte(0)}
            elif k.endswith('_bed'): t = {'id': String('minecraft:bed')}
            elif nm in BE and BE[nm].startswith('minecraft:'): t = {'id': String(BE[nm])}
            elif k in ('campfire', 'soul_campfire'): t = {'id': String('minecraft:campfire')}
            elif (x, y, z) in s.nbt: t = {'id': String(MACH[nm]['e']), **s.nbt[(x, y, z)]}
            if t is None: continue
            t.setdefault('Item', String('')) if nm.startswith('minecolonies') else None
            t.update(x=Short(x), y=Short(y+s.f), z=Short(z))
            if k == 'barrel' and (x, y, z) in s.txt: t['Items'] = s.txt[(x, y, z)]
            tes.append(Compound(t))
        palette = List[Compound]([Compound({'Name': String(nm), **({'Properties': Compound({k: String(v) for k, v in p.items()})} if p else {})}) for nm, p in map(parse, pal)])
        mods = ['minecolonies']+sorted({nm.split(':')[0] for nm in {b.split('[')[0] for b in pal} if nm in MACH})
        root_tag = Compound({'version': Byte(1), 'size_x': Short(s.w), 'size_y': Short(H), 'size_z': Short(s.d), 'palette': palette, 'blocks': IntArray(packed),
            'tile_entities': List[Compound](tes), 'entities': List[Compound](s.ents), 'required_mods': List[String]([String(i) for i in mods]), 'name': String(PACK+'/'+file),
            'mcversion': Int(3955), 'optional_data': Compound({'structurize': Compound({'primary_offset': P(ax, ay+s.f, az)})})})
        p = os.path.join(root, file); os.makedirs(os.path.dirname(p), exist_ok=True); o = io.BytesIO(); nbtlib.File(root_tag).write(o)
        with open(p, 'wb') as g: g.write(gzip.compress(o.getvalue(), 9, mtime=0))          # no time stamp: the same scripts always make the same files
        return p
