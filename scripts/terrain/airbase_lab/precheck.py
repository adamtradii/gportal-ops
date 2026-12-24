#!/usr/bin/env python3
"""LAST CHECK BEFORE THE UPLOAD: is everything the airbase pack will touch still as it was in the copy the pack was built and tested on?

  python3 -I precheck.py --old <copy the pack was tested on> --new <copy just made, server STOPPED> --pack <airbase_terrain.zip>
                         --sha256 <hash of the tested zip> --out <dir>

A copy is a folder with region/, entities/, level.dat (or level.dat_old) and the Sable files (sublevels/ anywhere below it).
Read-only.  The write volume is read from the pack itself (every fill / setblock box and every cell of the airbase structure), not from
the generator's plan.  Compared are ALL block names, so a shulker box, a beacon or a dirt hut counts as much as a chest.
Section L proves from the zip alone that the new build keeps the limits: nothing at x <= -1169, in the strip only the listed road cells and up to 3 blocks
under them, nothing outside the work area, nothing within 8 blocks of the tunnels, and no command this check cannot read.
Result lines: FAIL = do not upload; LOOK = a person must look at the place and say what it is; ok = fine.  Exit code 0 only without FAIL and LOOK.
Tried on 2026-12-24: 23:14 -> 23:52 PT (38 minutes of real play): no FAIL, 7 LOOK; 23:52 -> 04:21 PT: FAIL for the 37 blocks dug beside the road;
synthetic copies with a shulker box, beacon, gold block, dirt hut, hole, water, rails, tunnel, boat, chest cart, pets, display, new drill wheel, printing
Schematicannon, vehicle on the slab, player asleep in the area, cut-off and missing region files: every one found.  6 s, 0.7 GB.
"""
import argparse, collections, gzip, hashlib, json, os, re, struct, sys, zipfile, zlib
import numpy as np

X0, X1, Z0, Z1 = -1232, -913, 4544, 5119                 # window (chunk aligned; region files r.-3.8 -3.9 -2.8 -2.9)
YMIN, YMAX = -64, 319
NX, NZ, NY = X1 - X0 + 1, Z1 - Z0 + 1, YMAX - YMIN + 1
MASK = (-1162, -938, 4570, 5104)                         # work area
STRIP = (-1168, -1163, 4850, 4860)                       # road into the yard
PAD = (-1196, -1163, 4843, 4874)                         # the owner's iron pad
WHEEL = 'offroad:borehead_contraption_entity'
KILL = ((-1197, 70, 4843, -1194, 103, 4873), (-1161, 70, 4843, -1158, 103, 4873))      # the two kill boxes of the pack
RING = 16
LISTS = '/tmp/claude-0/s/964308353904/scratchpad'
def _list(name, there):                               # the copy of the list beside this script (in git: airbase_lab/data/), else the one in the scratchpad
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data', name); return here if os.path.exists(here) else LISTS + there


# ------------------------------------------------------------------ NBT / region files
def nbt(b):
    p = 0; up = struct.unpack_from

    def s():
        nonlocal p
        n = up('>H', b, p)[0]; p += 2 + n
        return b[p - n:p].decode('utf8', 'replace')

    def t(k):
        nonlocal p
        if k == 1: p += 1; return up('>b', b, p - 1)[0]
        if k == 2: p += 2; return up('>h', b, p - 2)[0]
        if k == 3: p += 4; return up('>i', b, p - 4)[0]
        if k == 4: p += 8; return up('>q', b, p - 8)[0]
        if k == 5: p += 4; return up('>f', b, p - 4)[0]
        if k == 6: p += 8; return up('>d', b, p - 8)[0]
        if k == 8: return s()
        if k == 10:
            o = {}
            while True:
                e = b[p]; p += 1
                if e == 0: return o
                nm = s(); o[nm] = t(e)
        if k == 9:
            e = b[p]; p += 1; n = up('>i', b, p)[0]; p += 4
            return [t(e) for _ in range(n)]
        if k in (7, 11, 12):
            n = up('>i', b, p)[0]; p += 4
            dt, w = {7: ('>i1', 1), 11: ('>i4', 4), 12: ('>u8', 8)}[k]
            a = np.frombuffer(b, dt, n, p); p += n * w
            return a
        raise ValueError('bad tag %d' % k)
    k = b[p]; p += 1
    if k == 0: return {}
    s(); return t(k)


def chunks(path):
    d = open(path, 'rb').read()
    if len(d) < 8192: return
    q = os.path.basename(path).split('.'); rx, rz = int(q[1]), int(q[2])
    for i in range(1024):
        v = struct.unpack_from('>I', d, 4 * i)[0]
        if not v: continue
        cx, cz = rx * 32 + (i & 31), rz * 32 + (i >> 5)
        try:
            off = (v >> 8) * 4096; n = struct.unpack_from('>i', d, off)[0]; c = d[off + 4]
            if c & 128: raise ValueError('chunk stored in an extra .mcc file')
            raw = d[off + 5:off + 4 + n]
            if len(raw) != n - 1: raise ValueError('file is cut off')
            raw = zlib.decompress(raw) if c == 2 else gzip.decompress(raw) if c == 1 else raw
            yield cx, cz, nbt(raw)
        except Exception as e: yield cx, cz, 'UNREADABLE: %r' % (e,)


class Pal:
    def __init__(s): s.i = {'#absent': 0, 'minecraft:air': 1}; s.n = ['#absent', 'minecraft:air']

    def id(s, n):
        v = s.i.get(n)
        if v is None: v = s.i[n] = len(s.n); s.n.append(n)
        return v


def unpack(n, da):
    bits = max(4, (n - 1).bit_length()); per = 64 // bits
    w = da.astype(np.uint64)
    return ((w[:, None] >> (np.arange(per, dtype=np.uint64) * np.uint64(bits))) & np.uint64((1 << bits) - 1)).reshape(-1)[:4096].astype(np.int32)


class World:
    """block NAMES (no properties) of the window, block entities, bad chunks, newest save"""

    def __init__(s, d, pal):
        s.d = d; s.A = np.zeros((NY, NZ, NX), np.int16); s.be = {}; s.bad = []; s.seen = set(); s.last = 0; s.inh = {}
        for rx in range(X0 >> 9, (X1 >> 9) + 1):
            for rz in range(Z0 >> 9, (Z1 >> 9) + 1):
                p = os.path.join(d, 'region', 'r.%d.%d.mca' % (rx, rz))
                if not os.path.exists(p): s.bad.append('missing file ' + p); continue
                for cx, cz, o in chunks(p):
                    if isinstance(o, dict): s.last = max(s.last, int(o.get('LastUpdate', 0)))
                    if not (X0 >> 4 <= cx <= X1 >> 4 and Z0 >> 4 <= cz <= Z1 >> 4): continue
                    if isinstance(o, str): s.bad.append('chunk x %d z %d: %s' % (cx * 16, cz * 16, o)); continue
                    if o.get('Status') not in ('minecraft:full', 'full'): s.bad.append('chunk x %d z %d is not finished (%s)' % (cx * 16, cz * 16, o.get('Status'))); continue
                    s.seen.add((cx, cz)); s.inh[(cx, cz)] = int(o.get('InhabitedTime', 0)); xx, zz = cx * 16 - X0, cz * 16 - Z0
                    s.A[:, zz:zz + 16, xx:xx + 16] = 1
                    for b in o.get('block_entities', []): s.be[(int(b['x']), int(b['y']), int(b['z']))] = b
                    for sec in o.get('sections', []):
                        bs = sec.get('block_states'); y = sec['Y'] * 16
                        if not bs or y < YMIN or y > YMAX: continue
                        ids = np.array([pal.id(q['Name']) for q in bs['palette']], np.int16)
                        s.A[y - YMIN:y - YMIN + 16, zz:zz + 16, xx:xx + 16] = ids[0] if 'data' not in bs or len(ids) == 1 else ids[unpack(len(ids), bs['data'])].reshape(16, 16, 16)
        for cx in range(X0 >> 4, (X1 >> 4) + 1):
            for cz in range(Z0 >> 4, (Z1 >> 4) + 1):
                if (cx, cz) not in s.seen: s.bad.append('chunk x %d z %d is not in the copy' % (cx * 16, cz * 16))
        s.level = None; s.levelfile = None
        for f in ('level.dat', 'level.dat_old'):
            p = os.path.join(d, f)
            if os.path.exists(p) and os.path.getsize(p) > 0:
                try: s.level = nbt(gzip.decompress(open(p, 'rb').read()))['Data']; s.levelfile = f; break
                except Exception as e: s.bad.append('%s unreadable: %r' % (f, e))
        s.ents = []
        ed = os.path.join(d, 'entities')
        for f in sorted(os.listdir(ed)) if os.path.isdir(ed) else []:
            if f.endswith('.mca') and os.path.getsize(os.path.join(ed, f)) >= 8192:
                for cx, cz, o in chunks(os.path.join(ed, f)):
                    if isinstance(o, str): s.bad.append('entities %s x %d z %d: %s' % (f, cx * 16, cz * 16, o)); continue
                    st = list(o.get('Entities', []))
                    while st:
                        e = st.pop(); st += e.get('Passengers', []) or []
                        if 'Pos' in e: s.ents.append(e)


# ------------------------------------------------------------------ what the pack can write
def write_volume(zf):
    W = np.zeros((NY, NZ, NX), bool); n = 0
    for f in zf.namelist():
        if not f.endswith('.mcfunction'): continue
        for l in zf.read(f).decode().split('\n'):
            m = re.search(r'(?:^| )(fill|setblock) (-?\d+) (-?\d+) (-?\d+)(?: (-?\d+) (-?\d+) (-?\d+))?', l)
            if not m: continue
            a = [int(q) if q is not None else None for q in m.groups()[1:]]
            if a[3] is None: a[3:] = a[:3]
            x0, x1 = sorted((a[0], a[3])); y0, y1 = sorted((a[1], a[4])); z0, z1 = sorted((a[2], a[5])); n += 1
            if x0 < X0 or x1 > X1 or z0 < Z0 or z1 > Z1: raise SystemExit('the pack writes outside the window: ' + l)
            W[y0 - YMIN:y1 - YMIN + 1, z0 - Z0:z1 - Z0 + 1, x0 - X0:x1 - X0 + 1] = True
    tpl = np.zeros_like(W); nt = 0
    for f in zf.namelist():
        if not f.endswith('.mcfunction'): continue
        for m in re.finditer(r'place template (\w+):(\S+) (-?\d+) (-?\d+) (-?\d+) none', zf.read(f).decode()):
            o = nbt(gzip.decompress(zf.read('data/%s/structure/%s.nbt' % m.groups()[:2]))); X, Y, Z = map(int, m.groups()[2:])
            pal = [q['Name'] for q in o['palette']]
            for b in o['blocks']:
                if pal[b['state']] == 'minecraft:structure_void': continue
                x, y, z = b['pos']; tpl[y + Y - YMIN, z + Z - Z0, x + X - X0] = True; nt += 1
    return W, tpl, n, nt


# ------------------------------------------------------------------ what the pack is allowed to do
def commands(zf):
    """(function, line, final command) of every line: execute ... run / return run are taken off the front."""
    for f in sorted(zf.namelist()):
        if not f.endswith('.mcfunction'): continue
        for l in zf.read(f).decode().split('\n'):
            l = l.strip()
            if not l or l[0] == '#': continue
            c = l[1:].strip() if l[0] == '$' else l
            while True:
                if c.startswith('execute '):
                    i = c.find(' run ')
                    if i < 0: c = ''; break                      # only a test or a stored result
                    c = c[i + 5:]
                elif c.startswith('return run '): c = c[11:]
                else: break
            yield f.rsplit('/', 1)[-1][:-11], l, c


def limits(zf, V, say, a):
    box = r'(-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+) (-?\d+)'; n = collections.Counter(); odd = []; strange = []
    for f, l, c in commands(zf):
        v = c.split(' ', 1)[0]
        if not c or v in ('say', 'tellraw', 'title', 'scoreboard', 'function', 'schedule', 'forceload', 'return') or c.startswith('data get '): continue
        ok = v == 'fill' and re.match('fill ' + box + ' ', c) or v == 'setblock' and re.match(r'setblock (-?\d+) (-?\d+) (-?\d+) ', c) \
            or v == 'place' and re.match(r'place template \w+:\S+ -?\d+ -?\d+ -?\d+ none$', c) or v == 'data' and re.match(r'data (modify|remove|merge) storage ', c) \
            or v == 'effect' and re.match(r'effect give @a\[.*\] minecraft:resistance ', c)
        if v == 'kill': ok = re.match(r'kill @e\[type=%s,x=-?\d+,y=-?\d+,z=-?\d+,dx=\d+,dy=\d+,dz=\d+\]$' % WHEEL, c)
        if v == 'fillbiome':
            m = re.match('fillbiome ' + box + ' ', c); ok = m and min(int(m.group(1)), int(m.group(4))) >= STRIP[0]
        if v == 'tp':
            m = re.match(r'tp @e\[type=#terra:ab_(?:animals|fish),.*\] (-?[\d.]+) (-?[\d.]+) (-?[\d.]+)$', c); ok = m and float(m.group(1)) >= STRIP[0]
        if l[0] == '$': ok = None
        n[v] += 1
        if not ok: (strange if v in ('playsound', 'stopsound', 'particle', 'bossbar', 'tag', 'team', 'trigger', 'list', 'seed', 'locate') else odd).append('%s: %s' % (f, l[:150]))
    for t in odd[:15]: say('FAIL', 'L a command this check cannot read or that reaches too far west: ' + t)
    if len(odd) > 15: say('FAIL', 'L ... and %d more of them' % (len(odd) - 15))
    for t in strange[:15]: say('LOOK', 'L a command this check does not know (it cannot change blocks): ' + t)
    if not odd: say('ok', 'L every command of the pack that changes something was read: ' + ', '.join('%s %d' % q for q in sorted(n.items())))
    xg = np.arange(X0, X1 + 1)[None]; zg = np.arange(Z0, Z1 + 1)[:, None]
    main_ = (xg >= MASK[0]) & (xg <= MASK[1]) & (zg >= MASK[2]) & (zg <= MASK[3]); strip = (xg >= STRIP[0]) & (xg <= STRIP[1])
    def where(M): y, z, x = np.nonzero(M); return '%d cells, x %d..%d y %d..%d z %d..%d' % (len(x), x.min() + X0, x.max() + X0, y.min() + YMIN, y.max() + YMIN, z.min() + Z0, z.max() + Z0)
    M = V & (xg <= STRIP[0] - 1)[None]
    say('FAIL' if M.any() else 'ok', 'L blocks west of x %d (the owner\'s side): %s' % (STRIP[0], where(M) if M.any() else 'the pack writes none'))
    M = V & ~(main_ | strip)[None] & (xg >= STRIP[0])[None]
    say('FAIL' if M.any() else 'ok', 'L blocks outside the work area: %s' % (where(M) if M.any() else 'the pack writes none'))
    M = V & strip[None]
    try:
        r = json.load(open(a.routes))['options']['combined']; road = {(c[0], c[1]): int(np.floor(c[2])) for c in r['cells']}
        cells = [(int(x) + X0, int(y) + YMIN, int(z) + Z0) for y, z, x in np.argwhere(M)]
        bad = [q for q in cells if (q[0], q[2]) not in road or not road[q[0], q[2]] - 3 <= q[1] <= road[q[0], q[2]]]
        top = sum(1 for q in cells if (q[0], q[2]) in road and q[1] == road[q[0], q[2]])
        say('FAIL' if bad else 'ok', 'L strip x %d..%d: %d road cells of the list and %d under them%s' % (STRIP[0], STRIP[1], top, len(cells) - top - len([q for q in bad if (q[0], q[2]) not in road or q[1] > road[q[0], q[2]]]), '; NOT on the list: %d, e.g. %s' % (len(bad), bad[:4]) if bad else ''))
    except (OSError, KeyError, ValueError) as e: say('FAIL', 'L strip x %d..%d NOT CHECKED, the road list could not be read: %r' % (STRIP[0], STRIP[1], e))
    try:
        near = []
        for t in json.load(open(a.tunnels))['tunnels']:
            for x0, x1, z0, z1 in t['boxes_x0_x1_z0_z1']:
                q = [max(0, x0 - 8 - X0), min(NX, x1 + 9 - X0), max(0, z0 - 8 - Z0), min(NZ, z1 + 9 - Z0), t['floor_block_y'] - 8 - YMIN, t['roof_block_y'] + 9 - YMIN]
                if q[0] < q[1] and q[2] < q[3] and V[q[4]:q[5], q[2]:q[3], q[0]:q[1]].any(): near.append(t['id'])
        say('FAIL' if near else 'ok', 'L tunnels: %s' % ('the pack writes within 8 blocks of ' + ', '.join(sorted(set(near))) if near else 'nothing within 8 blocks of them'))
    except (OSError, KeyError, ValueError) as e: say('FAIL', 'L tunnels NOT CHECKED, the list could not be read: %r' % (e,))


# ------------------------------------------------------------------ what nature does by itself between two copies
PLANT = re.compile(r'(short_grass|tall_grass|fern|sprout|toadstool|barley|kelp|kelp_plant|seagrass|sea_grass|leaf_pile|lichen|vine|poppy|dandelion|allium|tulip|daisy|cornflower|lily_of_the_valley|wild_\w+|mushroom|reed|bubble_column|roots|bush|petals|glow_lichen|sapling|pumpkin_stem)$')
AIR = {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}


def drift(a, b):
    """a change nature makes: grass to dirt and back, leaves that decay, plants that come or go, crystals, bat droppings, a lootr conversion"""
    pa, pb = bool(PLANT.search(a.split(':')[1])), bool(PLANT.search(b.split(':')[1]))
    if {a, b} <= {'minecraft:grass_block', 'minecraft:dirt'}: return True
    if a == 'minecraft:farmland' and b == 'minecraft:dirt': return True
    if a.endswith('_leaves') and b in AIR: return True
    if (a in AIR or pa) and (b in AIR or pb): return True
    if (a == 'minecraft:water' or pa) and (b == 'minecraft:water' or pb) and not (a in AIR or b in AIR): return True
    if 'amethyst' in a + b and (a in AIR or 'amethyst' in a) and 'amethyst' in b: return True
    if b in ('cgs:guano_block', 'minecraft:pointed_dripstone') and a in AIR: return True
    if b.startswith('lootr:') and a.startswith('minecraft:'): return True
    return False


LOOSE = re.compile(r'^minecraft:(dirt|grass_block|coarse_dirt|rooted_dirt|podzol|mycelium|moss_block|mud|clay|sand|red_sand|gravel|pumpkin|carved_pumpkin)$')


def carried(a, b):
    """one block an enderman took or set down, or that slid (sand, gravel)"""
    return (a in AIR or a == 'minecraft:water') and bool(LOOSE.match(b)) or (b in AIR or b == 'minecraft:water') and bool(LOOSE.match(a))


def clusters(P, g=4):
    cell = collections.defaultdict(list)
    for i, p in enumerate(P): cell[(p[0] // g, p[1] // g, p[2] // g)].append(i)
    seen, out = set(), []
    for k in cell:
        if k in seen: continue
        st = [k]; seen.add(k); mem = []
        while st:
            q = st.pop(); mem += cell[q]
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    for c in (-1, 0, 1):
                        r = (q[0] + a, q[1] + b, q[2] + c)
                        if r in cell and r not in seen: seen.add(r); st.append(r)
        out.append(mem)
    return sorted(out, key=len, reverse=True)


def dil(m, r):
    for ax in (0, 1):
        c = np.cumsum(np.pad(m, [(r + 1, r) if a == ax else (0, 0) for a in (0, 1)]).astype(np.int32), axis=ax); n = c.shape[ax]
        m = (c.take(range(2 * r + 1, n), axis=ax) - c.take(range(0, n - 2 * r - 1), axis=ax)) > 0
    return m


WILD = re.compile(r'^(minecraft:(allay|armadillo|axolotl|bat|bee|camel|cat|cave_spider|chicken|cod|cow|creeper|dolphin|donkey|drowned|enderman|endermite|fox|frog|glow_squid|goat|horse|husk|llama|mooshroom|mule|ocelot|panda|parrot|phantom|pig|pillager|polar_bear|pufferfish|rabbit|salmon|sheep|silverfish|skeleton|slime|sniffer|spider|squid|stray|tadpole|trader_llama|tropical_fish|turtle|vex|wandering_trader|witch|wolf|zombie|zombie_villager|item|experience_orb|falling_block|arrow)'
                  r'|livingthings:\w+|aquaculture:(?!\w*fish_mount)\w+|artifacts:mimic|zombie_variants:\w+|creeperoverhaul:\w+|variantsandventures:\w+|goblintraders:\w+|waddles:\w+|create_bic_bit:herring'
                  r'|ars_nouveau:(starbuncle|drygmy|whirlisprig|alakarkinos|gift_starby|\w+weald_walker|wilden_\w+)|minecraft:potion)$')


PLACED = re.compile(r'(boat|raft|cart|frame|painting|fish_mount|glue|contraption|seat|stand|display|interaction|marker|diagram|package|crystal|corpse|grave|leash_knot|blueprint|villager|citizen|visitor|guard|golem|conductor|dummy|robit|sentry|drone|balloon|plane|copter|gyrodyne|airship|warship|ship|rover|rocket|lander|carriage|camera|vehicle|familiar)', re.I)


def uuid(e): return ''.join('%08x' % (int(v) & 0xffffffff) for v in e['UUID']) if 'UUID' in e else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ('old', 'new', 'pack', 'sha256', 'out'): ap.add_argument('--' + k, required=True)
    ap.add_argument('--routes', default=_list('routes.json', '/road/routes.json'), help='the list of the road cells allowed in the strip x -1168..-1163')
    ap.add_argument('--tunnels', default=_list('tunnels.json', '/tunnels/tunnels.json'), help='the boxes of the owner\'s tunnels')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    R = {'FAIL': 0, 'LOOK': 0}; lines = []

    def say(k, t):
        if k in R: R[k] += 1
        lines.append('%-5s %s' % (k, t)); print(lines[-1], flush=True)
    h = hashlib.sha256(open(a.pack, 'rb').read()).hexdigest()
    say('ok' if h == a.sha256 else 'FAIL', 'A pack: sha256 %s %s' % (h, 'is the tested zip' if h == a.sha256 else 'is NOT the tested zip (%s)' % a.sha256))
    zf = zipfile.ZipFile(a.pack); W, TP, nf, nt = write_volume(zf)
    limits(zf, W | TP, say, a)
    pal = Pal(); O = World(a.old, pal); N_ = World(a.new, pal); nm = pal.n
    # ---- B the copy itself
    for b in N_.bad[:20]: say('FAIL', 'B new copy: ' + b)
    if not N_.bad: say('ok', 'B new copy: all %d chunks of the window are there and finished' % len(N_.seen))
    if O.bad: say('FAIL', 'B old copy incomplete: %s' % O.bad[:3])
    if N_.level is None: say('FAIL', 'B neither level.dat nor level.dat_old is in the new copy')
    else:
        import datetime
        f = lambda L: datetime.datetime.fromtimestamp(int(L['LastPlayed']) / 1000, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        t0, t1 = int(O.level['Time']), int(N_.level['Time'])
        if N_.levelfile != 'level.dat': say('LOOK', 'B level.dat is missing in the new copy, %s was used: the stop cut off the last write. The game starts from level.dat_old too; times below can be up to 5 minutes old' % N_.levelfile)
        say('ok' if t1 > t0 else 'FAIL', 'B game time old %d -> new %d (%.1f hours of play between the copies); new copy saved %s' % (t0, t1, (t1 - t0) / 72000, f(N_.level)))
        lag = N_.last - t1
        say('ok' if lag <= 0 else 'LOOK', 'B newest chunk save is %d ticks %s the saved world time: %s' % (abs(lag), 'after' if lag > 0 else 'before', 'fits a stopped server' if lag <= 0 else
            'the server was running when the copy was made, or the stop lost its last level.dat (both happen). Allowed only if the server log ends with "All dimensions are saved" and the copy was started after that line'))
        gr = N_.level.get('GameRules', {}); v = int(gr.get('commandModificationBlockLimit', '0'))
        say('ok' if v >= 32768 else 'FAIL', 'B gamerule commandModificationBlockLimit = %d (the pack needs 32768)' % v)
        dp = [q for q in N_.level.get('DataPacks', {}).get('Enabled', []) if str(q).startswith('file/')]
        say('ok' if set(dp) <= {'file/airport_to_grassland.zip'} else 'FAIL', 'B world datapacks switched on: %s' % (dp or 'none'))
        ev = [str(e.get('Name')) for e in N_.level.get('ScheduledEvents', [])]
        say('ok' if not [e for e in ev if e.startswith(('terra:', 'grassland:'))] else 'FAIL', 'B waiting functions: %s' % (ev or 'none'))
        sp = tuple(int(N_.level[k]) for k in ('SpawnX', 'SpawnY', 'SpawnZ')); say('ok' if sp == (-1159, 68, 4861) else 'LOOK', 'B world spawn %s' % (sp,))
    inc = sorted(((N_.inh[k] - O.inh.get(k, 0), k) for k in N_.inh if k in O.inh), reverse=True)[:6]
    if inc and inc[0][0] > 0: say('ok', 'I players were longest near (x z minutes since the old copy): ' + ', '.join('%d %d %d' % (k[0] * 16 + 8, k[1] * 16 + 8, v / 1200) for v, k in inc))
    # ---- C blocks
    xg = np.arange(X0, X1 + 1)[None]; zg = np.arange(Z0, Z1 + 1)[:, None]
    mask = (xg >= MASK[0]) & (xg <= MASK[1]) & (zg >= MASK[2]) & (zg <= MASK[3]) | (xg >= STRIP[0]) & (xg <= STRIP[1]) & (zg >= STRIP[2]) & (zg <= STRIP[3])
    ring = dil(mask, RING)
    V = W | TP
    say('ok', 'C the pack can write %d cells: %d boxes (x %d..%d) and %d airbase cells' % (int(V.sum()), nf, *(np.nonzero(V.any((0, 1)))[0][[0, -1]] + X0), nt))
    d = (O.A != N_.A) & (O.A != 0) & (N_.A != 0) & ring[None]
    pts = np.argwhere(d); pr = collections.Counter(); bad = []
    for y, z, x in pts:
        p, q = nm[O.A[y, z, x]], nm[N_.A[y, z, x]]
        if drift(p, q): pr[(p, q)] += 1
        else: bad.append((int(y), int(z), int(x)))
    say('ok', 'C natural changes since the old copy, work area + %d blocks: %d (%s)' % (RING, sum(pr.values()), ', '.join('%s > %s %d' % (k[0].split(':')[1], k[1].split(':')[1], v) for k, v in pr.most_common(6))))
    near = V.copy()                                       # written cells and their direct neighbourhood (3 blocks)
    for ax in (0, 1, 2):
        for _ in range(3):
            s1 = [slice(None)] * 3; s2 = [slice(None)] * 3; s1[ax] = slice(1, None); s2[ax] = slice(None, -1)
            m = near.copy(); m[tuple(s1)] |= near[tuple(s2)]; m[tuple(s2)] |= near[tuple(s1)]; near = m
    nfail = nlook = 0
    for mem in clusters(bad):
        P = np.array([bad[i] for i in mem]); y, z, x = P.T
        c = collections.Counter((nm[O.A[tuple(p)]].split(':')[1], nm[N_.A[tuple(p)]].split(':')[1]) for p in P.tolist() for p in [tuple(p)])
        hit = int(V[y, z, x].sum()); tp = int(TP[y, z, x].sum()); inm = int(mask[z, x].sum()); nr = bool(near[y, z, x].any())
        deep = y.max() + YMIN < 20
        small = len(P) <= 4 and not hit and not nr and all(carried(nm[O.A[tuple(p)]], nm[N_.A[tuple(p)]]) for p in P.tolist())
        k = 'FAIL' if hit or (inm and not deep and not small) else 'LOOK'
        where = 'IN the work area' if hit or inm else 'beside the work area' if nr else 'within %d blocks of the work area' % RING
        if k == 'LOOK': nlook += 1
        else: nfail += 1
        if (nfail if k == 'FAIL' else nlook) <= 40:
            say(k, 'C %s: %d blocks changed at x %d..%d y %d..%d z %d..%d (%d in its columns, %d in cells the pack writes, %d where the airbase goes): %s' % (
                where, len(P), x.min() + X0, x.max() + X0, y.min() + YMIN, y.max() + YMIN, z.min() + Z0, z.max() + Z0, inm, hit, tp, ', '.join('%s > %s %d' % (*q, v) for q, v in c.most_common(5))))
    if nfail > 40 or nlook > 40: say('FAIL', 'C ... and more: %d places in or at the work area, %d further places' % (nfail, nlook))
    if not bad: say('ok', 'C nothing else changed in the work area or within %d blocks of it' % RING)
    # ---- D block entities
    newbe = [(p, b) for p, b in N_.be.items() if X0 <= p[0] <= X1 and Z0 <= p[2] <= Z1 and mask[p[2] - Z0, p[0] - X0] and (p not in O.be or O.be[p]['id'] != b['id']) and not b['id'].startswith('lootr:')]
    for p, b in newbe[:20]: say('FAIL', 'D new %s in the work area at %d %d %d' % (b['id'], *p))
    if not newbe: say('ok', 'D no new chest, machine or other block with contents in the work area')
    over = sorted((b['id'], p) for p, b in N_.be.items() if X0 <= p[0] <= X1 and Z0 <= p[2] <= Z1 and V[p[1] - YMIN, p[2] - Z0, p[0] - X0] and nm[N_.A[p[1] - YMIN, p[2] - Z0, p[0] - X0]] not in AIR)
    say('ok' if not over else 'LOOK', 'D blocks with contents standing in cells the pack can write: %s' % (over[:12] or 'none'))
    for p, b in N_.be.items():
        if b['id'] == 'create:schematicannon':
            idle = b.get('State') == 'STOPPED' and not (b.get('Inventory') or {}).get('Items')
            say('ok' if idle else 'FAIL', 'D schematicannon at %d %d %d: state %s, %s' % (*p, b.get('State'), 'empty' if idle else 'NOT idle or not empty: a print would run into the build'))
    # ---- E entities
    def inside(p, r=0): return MASK[0] - r <= p[0] < MASK[1] + 1 + r and MASK[2] - r <= p[2] < MASK[3] + 1 + r or STRIP[0] - r <= p[0] < STRIP[1] + 1 + r and STRIP[2] - r <= p[2] < STRIP[3] + 1 + r
    old = {uuid(e) for e in O.ents}; known = {uuid(e) for e in O.ents if e['id'] == WHEEL}
    odd = collections.Counter(); n = 0
    for e in N_.ents:
        p = e['Pos']
        if e['id'] == WHEEL: continue
        if not inside(p, 2) or p[1] < 20: continue
        n += 1; why = None; kk = 'FAIL'
        if e['id'] == 'lootr:item_frame' and tuple(round(q) for q in p) == (-1106, 66, 4890): continue       # in the buried ruin; the pack leaves it alone
        if PLACED.search(e['id'].split(':')[1]) and not WILD.match(e['id']): why = 'a placed thing, a vehicle or a person'
        elif not WILD.match(e['id']) and ('Health' not in e or int(e.get('PersistenceRequired', 0) or 0)): why = 'a kind this check does not know'; kk = 'LOOK'
        else:
            tame = [k for k in ('Owner', 'SaddleItem', 'leash') if k in e and e[k] is not None] + [k for k in ('Saddle', 'Tame', 'tamed') if int(e.get(k, 0) or 0) and e['id'] != 'minecraft:camel']
            if e.get('CustomName') and 'villagernames.named' not in [str(q) for q in e.get('Tags', [])] and e['id'] != 'ars_nouveau:starbuncle': tame.append('name ' + str(e['CustomName'])[:40])
            if tame and e['id'] not in ('minecraft:trader_llama', 'minecraft:item'): why = 'somebody owns it: ' + ', '.join(tame)
        if why: say(kk, 'E %s at %.1f %.1f %.1f: %s' % (e['id'], *p, why))
        elif e['id'] == 'minecraft:item' and uuid(e) not in old: odd[str((e.get('Item') or {}).get('id'))] += 1
    say('ok', 'E %d animals, monsters and items in the work area (y 20 and up) looked at; new items on the ground: %s' % (n, dict(odd) or 'none'))
    wh = [e for e in N_.ents if e['id'] == WHEEL]
    strange = [e for e in wh if uuid(e) not in known]
    for e in strange[:10]: say('FAIL', 'E a rock-cutting wheel that was not there before at %.1f %.1f %.1f: a working drill? The pack kills every wheel in its two boxes' % tuple(e['Pos']))
    if not strange: say('ok', 'E rock-cutting wheels: %d, all of them among the %d of the old copy' % (len(wh), len(known)))
    # ---- F vehicles that are Sable sub-levels
    nz = 0; got = 0
    for root, _, fs in os.walk(a.new, followlinks=True):
        for f in sorted(fs):
            if not f.endswith(('.slvls', '.slvlr')): continue
            got += 1; b = open(os.path.join(root, f), 'rb').read()
            if not any(b) or f.endswith('.slvlr'): continue
            ok = 0; live = [v >> 8 for v in struct.unpack_from('>1024I', b.ljust(4096, b'\0')) if v]            # the file's own index: records it does not name are old leftovers
            for at in live:
                g = b.find(b'\x1f\x8b\x08', at * 4096, at * 4096 + 64)
                if g < 0: continue
                try: t = nbt(zlib.decompressobj(31).decompress(b[g:]))
                except Exception: continue
                if 'plot' not in t: continue
                ok += 1; w = t.get('world_bounds') or {}; q = (t.get('pose') or {}).get('position') or {}
                bx = [w.get(k) for k in ('minX', 'maxX', 'minZ', 'maxZ')]
                hit = None in bx or not (bx[1] < MASK[0] - 8 or bx[0] > MASK[1] + 8 or bx[3] < MASK[2] - 8 or bx[2] > MASK[3] + 8) or (not None in bx and not (bx[1] < STRIP[0] - 3 or bx[0] > STRIP[1] + 3 or bx[3] < STRIP[2] - 3 or bx[2] > STRIP[3] + 3))
                say('FAIL' if hit else 'ok', 'F a vehicle at %.1f %.1f %.1f (x %s..%s z %s..%s)%s' % (q.get('x', 0), q.get('y', 0), q.get('z', 0), *('%.0f' % v if v is not None else '?' for v in bx), ' IN or at the work area: the pack does not see vehicles; move it' if hit else ' (outside the work area)'))
            if ok != len(live): say('FAIL', 'F %s: %d of %d vehicle records could not be read: a vehicle may be anywhere' % (f, len(live) - ok, len(live)))
            nz += ok
    say('ok' if got else 'FAIL', 'F %d vehicle files read, %d assembled vehicles' % (got, nz) if got else 'F no Sable files in the new copy (sable = true was not set)')
    # ---- G stored players (only when the copy has playerdata/: private data, never publish it; names and ids are not printed)
    pd = os.path.join(a.new, 'playerdata'); pl = [f for f in sorted(os.listdir(pd)) if f.endswith('.dat')] if os.path.isdir(pd) else []
    if not pl: say('--', 'G NOT CHECKED: no playerdata/ in the copy. Ask the owner whether anybody else ever was on this world: the world spawn lies inside the work area')
    for i, f in enumerate(pl):
        try: q = nbt(gzip.decompress(open(os.path.join(pd, f), 'rb').read()))
        except Exception as e: say('LOOK', 'G player file %d unreadable: %r' % (i + 1, e)); continue
        P = q.get('Pos') or [0, 0, 0]; ow = str(q.get('Dimension', 'minecraft:overworld')) == 'minecraft:overworld'
        if ow and inside(P, 1) and P[1] > 20: say('FAIL', 'G player %d of %d was last seen INSIDE the work area at %.0f %.0f %.0f: he would wake up in the ground' % (i + 1, len(pl), *P))
        if 'SpawnX' in q and str(q.get('SpawnDimension', 'minecraft:overworld')) == 'minecraft:overworld' and inside((int(q['SpawnX']), 0, int(q['SpawnZ'])), 1): say('FAIL', 'G player %d of %d has his bed / respawn point inside the work area at %d %d %d' % (i + 1, len(pl), int(q['SpawnX']), int(q['SpawnY']), int(q['SpawnZ'])))
    if pl: say('ok', 'G %d stored players looked at' % len(pl))
    say('FAIL' if R['FAIL'] else 'LOOK' if R['LOOK'] else 'ok', 'RESULT: %s' % ('DO NOT UPLOAD: %d FAIL, %d LOOK' % (R['FAIL'], R['LOOK']) if R['FAIL'] else 'look at %d places first, then decide' % R['LOOK'] if R['LOOK'] else 'PASS, nothing the pack touches has changed'))
    open(os.path.join(a.out, 'precheck.txt'), 'w').write('\n'.join(lines) + '\n')
    return 1 if R['FAIL'] else 2 if R['LOOK'] else 0


if __name__ == '__main__': sys.exit(main())
