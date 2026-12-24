"""Offline checks of generated blueprints. Every check is built from facts read out of the game
(block registry + shape/light data dumped by the lab server) or out of the mods' code (docs/MINECOLONIES-PACK.md).

Usage: python3 validate.py <pack dir> [--only substring] [--json out.json]
Exit code 1 when any ERROR is found.
"""
import json
import os
import re
import sys
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpio  # noqa: E402
from canvas import Canvas, REG, AIR, KEEP, SOLID, FLUID, DIRS, HORIZ, OPP, CW, parse, fmt  # noqa: E402

HUT_TE_ID = {'minecolonies:blockhutwarehouse': 'minecolonies:warehouse', 'minecolonies:blockhutenchanter': 'minecolonies:enchanter',
             'minecolonies:blockhutplantationfield': 'minecolonies:plantationfield', 'minecolonies:blockhutfield': 'minecolonies:scarecrow'}

HERE = os.path.dirname(os.path.abspath(__file__))
PLACEHOLDER = {KEEP, SOLID, FLUID, 'structurize:blocktagsubstitution'}

with open(os.path.join(HERE, 'data', 'blockinfo.json')) as _f:
    INFO = json.load(_f)
try:
    with open(os.path.join(HERE, 'data', 'requirements.json')) as _f:
        REQ = json.load(_f)
except FileNotFoundError:
    REQ = {}


# max building level per hut block (docs/minecolonies/R1-mechanics.md A8); every level file 1..max must exist
MAX_LEVEL = {'minecolonies:blockhuttavern': 3, 'minecolonies:blockhutgatehouse': 3,
             'minecolonies:simplequarry': 1, 'minecolonies:mediumquarry': 1}


def info(name):
    return INFO.get(name) or {}


class V:
    """One blueprint under test."""

    def __init__(self, path, rel):
        self.path, self.rel = path, rel
        with open(path, 'rb') as f:
            self.bp = bpio.read(f.read())
        b = self.bp
        self.size = (b.sx, b.sy, b.sz)
        self.states = [(n, p) for n, p in b.palette]
        self.msgs = []
        self.te = {(int(t['x']), int(t['y']), int(t['z'])): t for t in b.tes}

    def err(self, code, msg, pos=None):
        self.msgs.append(('ERROR', code, msg, pos))

    def warn(self, code, msg, pos=None):
        self.msgs.append(('WARN', code, msg, pos))

    def inside(self, x, y, z):
        return 0 <= x < self.size[0] and 0 <= y < self.size[1] and 0 <= z < self.size[2]

    def st(self, x, y, z):
        """(name, props) or (None, None) outside the box."""
        if not self.inside(x, y, z):
            return None, None
        return self.states[self.bp.flat[(y * self.size[2] + z) * self.size[0] + x]]

    def name(self, x, y, z):
        return self.st(x, y, z)[0]

    def cells(self):
        sx, sy, sz = self.size
        i = 0
        flat = self.bp.flat
        for y in range(sy):
            for z in range(sz):
                for x in range(sx):
                    yield (x, y, z), self.states[flat[i]]
                    i += 1

    # ---- physical classification (blueprint view: placeholders count as unknown terrain) ----------------
    def collision(self, x, y, z):
        """'full' | 'empty' | 'partial' | 'unknown' (placeholder or outside the box)."""
        n, p = self.st(x, y, z)
        if n is None or n == KEEP or n == 'structurize:blocktagsubstitution':
            return 'unknown'
        if n == SOLID:
            return 'full'
        if n == FLUID:
            return 'empty'
        # citizens open wooden doors and gates themselves: a door cell is a way through, whatever its shape says
        if n.endswith('_door') or n.endswith('_fence_gate') or n in ('minecolonies:gate_wood', 'minecolonies:gate_iron'):
            return 'door'
        if n.endswith('_trapdoor'):
            return 'empty' if p.get('open') == 'true' else 'partial'
        i = info(n)
        c = i.get('collision', 'full')
        if c == 'varies':
            c = i.get('collision_default', 'partial')
            ps = i.get('ps', {}).get('collision')
            if ps:
                c = ps.get(','.join('%s=%s' % (k, p[k]) for k in sorted(p)), c)
        return c


def _sturdy_top(self, x, y, z):
    """Does the block carry things that need a sturdy top face (doors, standing lanterns, rails)? From the game."""
    n, p = self.st(x, y, z)
    if n is None or n == AIR or n in PLACEHOLDER:
        return n == SOLID
    i = info(n)
    ps = i.get('ps', {}).get('sturdy_top')
    if ps:
        key = ','.join('%s=%s' % (k, p[k]) for k in sorted(p))
        if key in ps:
            return bool(ps[key])
    return bool(i.get('sturdy_top'))


V.sturdy_top = _sturdy_top


def check_structure(v):
    b = v.bp
    if b.version != 1:
        v.err('version', 'blueprint version %r' % b.version)
    if b.mcversion != 3955:
        v.warn('mcversion', 'mcversion %r (1.21.1 is 3955)' % b.mcversion)
    used_ns = set()
    for i, (n, p) in enumerate(v.states):
        try:
            REG.norm(fmt(n, p))
        except KeyError as e:
            v.err('palette', 'palette[%d]: %s' % (i, e))
        used_ns.add(n.split(':')[0])
    for ns, mod in (('minecolonies', 'minecolonies'), ('structurize', 'structurize'), ('domum_ornamentum', 'domum_ornamentum')):
        if ns in used_ns and mod not in b.required_mods and ns != 'structurize':
            v.err('required_mods', 'uses %s blocks but required_mods is %r' % (ns, b.required_mods))
    if b.anchor is None:
        v.err('anchor', 'no primary_offset')
    elif not v.inside(*b.anchor):
        v.err('anchor', 'anchor %r outside size %r' % (b.anchor, v.size))
    if len(v.te) != len(b.tes):
        v.err('tile_entities', 'two tile entities share a position')
    for pos, t in v.te.items():
        if not v.inside(*pos):
            v.err('tile_entities', 'tile entity outside the box', pos)
            continue
        n = v.name(*pos)
        if n in (AIR,) or (n in PLACEHOLDER and n != 'structurize:blocktagsubstitution'):
            v.err('tile_entities', 'tile entity %s on %s' % (t.get('id'), n), pos)
    name = os.path.basename(v.rel)[:-len('.blueprint')]
    if b.name and not (b.name == name or b.name.endswith('/' + v.rel)):      # the mod ignores this tag (R1), but it should not lie
        v.warn('name', 'name tag %r is neither the file name nor its path in the pack' % b.name)


def hut_tags(v):
    """{tag: [blueprint positions]} from the anchor's block entity."""
    out = {}
    if v.bp.anchor is None:
        return out
    te = v.te.get(tuple(v.bp.anchor))
    if not te or 'blueprintDataProvider' not in te:
        return out
    ax, ay, az = v.bp.anchor
    for e in te['blueprintDataProvider'].get('posTagMap', []):
        p = e['tagPos']
        pos = (ax + int(p['x']), ay + int(p['y']), az + int(p['z']))
        for t in e['tagNameList']:
            out.setdefault(str(t['tagName']), []).append(pos)
    return out


def check_hut(v, expect_hut=True):
    b = v.bp
    if b.anchor is None:
        return
    n, p = v.st(*b.anchor)
    is_hut = n.startswith('minecolonies:blockhut') or n in ('minecolonies:simplequarry', 'minecolonies:mediumquarry',
                                                           'minecolonies:largequarry')
    if expect_hut and not is_hut:
        v.err('hut', 'anchor block is %s, not a hut block' % n, b.anchor)
        return
    if not is_hut:
        return
    te = v.te.get(tuple(b.anchor))
    want_id = HUT_TE_ID.get(n, 'minecolonies:colonybuilding')
    if te is None or str(te.get('id')) != want_id:
        v.err('hut', 'hut block has no %s block entity (found %s)' % (want_id, te.get('id') if te else None), b.anchor)
        return
    dp = te.get('blueprintDataProvider')
    if dp is None:
        v.err('hut', 'hut block entity has no blueprintDataProvider', b.anchor)
        return
    ax, ay, az = b.anchor
    c1 = tuple(int(dp['corner1'][k]) for k in 'xyz')
    c2 = tuple(int(dp['corner2'][k]) for k in 'xyz')
    lo = tuple(min(c1[i], c2[i]) for i in range(3))
    hi = tuple(max(c1[i], c2[i]) for i in range(3))
    if lo != (-ax, -ay, -az) or hi != (v.size[0] - 1 - ax, v.size[1] - 1 - ay, v.size[2] - 1 - az):
        v.err('corners', 'corners %r %r do not match box %r with anchor %r' % (c1, c2, v.size, b.anchor))
    base = os.path.basename(v.rel)[:-len('.blueprint')]
    if str(dp.get('schematicName')) != base:
        v.err('schematicName', 'schematicName %r != %r' % (dp.get('schematicName'), base))
    for tag, poss in hut_tags(v).items():
        for pos in poss:
            if not v.inside(*pos):
                v.err('tag', 'tag %r at %r is outside the box' % (tag, pos), pos)
    hut_count = sum(1 for pos, (nn, pp) in v.cells() if nn.startswith('minecolonies:blockhut'))
    v.hut_count = hut_count


def check_multiblock(v):
    for pos, (n, p) in v.cells():
        x, y, z = pos
        if n.endswith('_door') and 'half' in p:
            oy = y + 1 if p['half'] == 'lower' else y - 1
            on, op = v.st(x, oy, z)
            if on != n or op.get('half') == p['half'] or op.get('facing') != p['facing'] or op.get('hinge') != p['hinge']:
                v.err('door', 'door half without matching partner (%s)' % p['half'], pos)
            if p['half'] == 'lower' and v.collision(x, y - 1, z) not in ('full', 'unknown') and not v.sturdy_top(x, y - 1, z):
                v.err('door', 'door stands on %s' % v.name(x, y - 1, z), pos)
        elif n.endswith('_bed') and 'part' in p:
            dx, dy, dz = DIRS[p['facing']]
            if p['part'] == 'foot':
                on, op = v.st(x + dx, y, z + dz)
                want = 'head'
            else:
                on, op = v.st(x - dx, y, z - dz)
                want = 'foot'
            if on != n or op.get('part') != want or op.get('facing') != p['facing']:
                v.err('bed', 'bed %s without matching %s' % (p['part'], want), pos)
        elif p.get('half') in ('upper', 'lower') and (n.endswith('tall_grass') or n in (
                'minecraft:sunflower', 'minecraft:lilac', 'minecraft:rose_bush', 'minecraft:peony', 'minecraft:large_fern')):
            oy = y + 1 if p['half'] == 'lower' else y - 1
            on, op = v.st(x, oy, z)
            if on != n or op.get('half') == p['half']:
                v.err('plant', 'tall plant half without partner', pos)


ATTACH_BACK = ('ladder', 'wall_torch', 'wall_sign', 'wall_banner', 'tripwire_hook', 'wall_hanging_sign')


def check_support(v):
    for pos, (n, p) in v.cells():
        x, y, z = pos
        short = n.split(':', 1)[1]
        if n == AIR or n in PLACEHOLDER:
            continue
        below = v.collision(x, y - 1, z) if y > 0 else 'unknown'
        if short.endswith('_banner'):
            v.warn('banner', 'banners never count as built (the builder re-processes them on every pass): prefer wool '
                             'or concrete for flags', pos)
        elif any(short.endswith(s) for s in ATTACH_BACK) and 'facing' in p and p['facing'] in OPP:
            dx, dy, dz = DIRS[OPP[p['facing']]]
            c = v.collision(x + dx, y, z + dz)
            ok = ('full', 'partial', 'door', 'unknown') if short.endswith('_sign') else ('full', 'unknown')
            if c not in ok:
                v.err('support', '%s has no solid block behind it (%s)' % (short, v.name(x + dx, y, z + dz)), pos)
        elif short.endswith('_button') or short == 'lever':
            face = p.get('face', 'wall')
            d = {'wall': OPP[p['facing']], 'floor': 'down', 'ceiling': 'up'}[face]
            dx, dy, dz = DIRS[d]
            c = v.collision(x + dx, y + dy, z + dz)
            if c not in ('full', 'unknown'):
                v.err('support', '%s has no solid block to sit on' % short, pos)
        elif short in ('lantern', 'soul_lantern'):
            if p.get('hanging') == 'true':
                an = v.name(x, y + 1, z)
                if an is not None and v.collision(x, y + 1, z) == 'empty' and not (an or '').endswith('chain'):
                    v.err('support', 'hanging lantern under %s' % an, pos)
            elif below == 'empty':
                v.err('support', 'standing lantern on %s' % v.name(x, y - 1, z), pos)
        elif short in ('torch', 'soul_torch', 'redstone_torch') or short.endswith('_carpet') or short.endswith('pressure_plate') \
                or short in ('rail', 'powered_rail', 'flower_pot') or short.endswith('_sapling'):
            if below == 'empty':
                v.err('support', '%s on %s' % (short, v.name(x, y - 1, z)), pos)
        elif info(n).get('gravity'):
            if below == 'empty':
                v.err('support', 'falling block %s has nothing under it' % short, pos)


def check_connections(v):
    c = Canvas()
    for pos, (n, p) in v.cells():
        if n != AIR and n not in PLACEHOLDER:
            try:
                c.blocks[pos] = REG.norm(fmt(n, p))
            except KeyError:
                return
    before = dict(c.blocks)
    c.connect()
    bad = [(pos, before[pos], st) for pos, st in c.blocks.items() if st != before[pos]]
    for pos, was, want in bad[:12]:
        v.err('connect', 'state %s should be %s' % (was, want), pos)
    if len(bad) > 12:
        v.err('connect', '%d more connection mismatches' % (len(bad) - 12))


# ---- walking -------------------------------------------------------------------------------------------
def walk_graph(v):
    """Cells a citizen can stand in (feet position) and reachability from the edge of the box."""
    sx, sy, sz = v.size

    def passable(x, y, z):
        c = v.collision(x, y, z)
        if c in ('empty', 'door'):
            n = v.name(x, y, z)
            if n == 'minecraft:iron_door':
                return False
            return True
        if c == 'unknown':
            return True  # terrain we do not control: assume open air above ground
        n = v.name(x, y, z)
        return n is not None and (n.endswith('ladder') or n.endswith('_carpet') or n == 'minecraft:scaffolding')

    def floor_ok(x, y, z):
        """Can a citizen stand with feet in (x, y, z)? Needs something to stand on."""
        if y == 0:
            return True
        n, p = v.st(x, y - 1, z)
        if n is None:
            return False
        c = v.collision(x, y - 1, z)
        if c == 'full':
            return True
        if c == 'unknown':
            return n == KEEP and y <= v.ground_guess
        if c == 'partial':
            if n.endswith(('_fence', '_wall', '_pane')) or n == 'minecraft:iron_bars':
                return False
            return True
        fn = v.name(x, y, z) or ''
        return fn.endswith('ladder') or fn == 'minecraft:scaffolding'

    def standable(x, y, z):
        if not v.inside(x, y, z):
            return False
        if not passable(x, y, z):
            return False
        if v.inside(x, y + 1, z) and not passable(x, y + 1, z):
            return False
        return floor_ok(x, y, z)

    return passable, standable


def reach(v, starts, standable, passable):
    seen = set(starts)
    dq = deque(starts)
    while dq:
        x, y, z = dq.popleft()
        here = v.name(x, y, z) or ''
        nxt = []
        for d in HORIZ:
            dx, _, dz = DIRS[d]
            for dy in (0, 1, -1, -2, -3):
                q = (x + dx, y + dy, z + dz)
                if dy == 1 and v.inside(x, y + 2, z) and not passable(x, y + 2, z):
                    continue
                if dy < 0 and not all(passable(x + dx, y + k, z + dz) for k in range(dy, 2)):
                    continue
                if standable(*q):
                    nxt.append(q)
                    break
        if here.endswith('ladder') or here == 'minecraft:scaffolding' or (v.name(x, y - 1, z) or '').endswith('ladder') \
                or (v.name(x, y + 1, z) or '').endswith('ladder'):
            for dy in (1, -1):
                q = (x, y + dy, z)
                qn = v.name(*q) or ''
                if v.inside(*q) and passable(*q) and (qn.endswith('ladder') or qn == 'minecraft:scaffolding' or standable(*q)):
                    nxt.append(q)
        for q in nxt:
            if q not in seen:
                seen.add(q)
                dq.append(q)
    return seen


def check_walk(v):
    b = v.bp
    if b.anchor is None:
        return
    tags = hut_tags(v)
    gl = tags.get('groundlevel')
    v.ground_guess = (gl[0][1] + 1) if gl else b.anchor[1]
    passable, standable = walk_graph(v)
    sx, sy, sz = v.size
    starts = []
    for y in range(max(0, v.ground_guess - 1), min(sy, v.ground_guess + 3)):
        for x in range(sx):
            for z in range(sz):
                if (x in (0, sx - 1) or z in (0, sz - 1)) and standable(x, y, z):
                    starts.append((x, y, z))
    if not starts:
        v.err('walk', 'no walkable cell on the edge of the box near ground level %d' % v.ground_guess)
        return
    seen = reach(v, starts, standable, passable)
    v.reachable = seen

    def near(pos, r=1):
        x, y, z = pos
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                for dy in (-1, 0, 1):
                    if (x + dx, y + dy, z + dz) in seen:
                        return True
        return False

    if not near(b.anchor):
        v.err('walk', 'the hut block cannot be reached on foot from the edge of the box', b.anchor)
    need = []
    for pos, (n, p) in v.cells():
        if n.endswith('_bed') and p.get('part') == 'head':
            need.append((pos, 'bed'))
        elif n in ('minecolonies:blockminecoloniesrack', 'minecraft:chest', 'minecraft:barrel', 'minecraft:furnace',
                   'minecraft:smoker', 'minecraft:blast_furnace', 'minecraft:brewing_stand', 'minecolonies:barrel_block') \
                or (n.startswith('minecolonies:blockhut') and pos != tuple(b.anchor)):
            need.append((pos, n.split(':')[1]))
    def in_reach(pos):
        """A citizen works a rack or furnace from a standing cell beside it: next to it, feet up to 3 below it (racks
        stacked to the ceiling are fine) or 1 above."""
        x, y, z = pos
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                for dy in (-3, -2, -1, 0, 1):
                    if (x + dx, y + dy, z + dz) in seen:
                        return True
        return False

    for pos, what in need:
        if what == 'bed':                               # from a cell beside either half, the mod is content with 12 blocks
            dx, dz = {'north': (0, 1), 'south': (0, -1), 'west': (1, 0), 'east': (-1, 0)}[bpio.at(b, *pos)[1]['facing']]
            if not near(pos) and not near((pos[0] + dx, pos[1], pos[2] + dz)):
                v.err('walk', 'bed cannot be reached on foot', pos)
        elif not in_reach(pos):
            (v.warn if what in ('barrel', 'chest') else v.err)('walk', '%s cannot be reached on foot' % what, pos)
    for tag, poss in tags.items():
        if tag in ('sit', 'sit_in', 'sit_out', 'stand_in', 'stand_out', 'work', 'leisure', 'knight', 'archer', 'gate'):
            for pos in poss:
                x, y, z = pos
                if not ((x, y, z) in seen or (x, y + 1, z) in seen or near(pos)):
                    v.err('walk', 'tag %r position cannot be reached on foot' % tag, pos)


# ---- light ---------------------------------------------------------------------------------------------
def check_light(v):
    sx, sy, sz = v.size
    light = {}
    dq = deque()
    for pos, (n, p) in v.cells():
        i = info(n)
        l = i.get('light', 0)
        if l == 'varies':
            l = i.get('light_max', 0) if p.get('lit') == 'true' else i.get('light_default', 0)
            if n.endswith('froglight') or n == 'minecraft:sea_lantern':
                l = i.get('light_max', 15)
        if l:
            light[pos] = l
            dq.append(pos)

    def opaque(pos):
        n = v.name(*pos)
        if n is None:
            return True
        if n in PLACEHOLDER:
            return n == SOLID
        return bool(info(n).get('opaque'))

    while dq:
        pos = dq.popleft()
        l = light[pos] - 1
        if l <= 0:
            continue
        x, y, z = pos
        for dx, dy, dz in DIRS.values():
            q = (x + dx, y + dy, z + dz)
            if not v.inside(*q) or opaque(q):
                continue
            if light.get(q, 0) < l:
                light[q] = l
                dq.append(q)
    seen = getattr(v, 'reachable', None)
    if not seen:
        return

    def roofed(x, y, z):
        return any(v.name(x, yy, z) not in (None, AIR) and v.name(x, yy, z) not in PLACEHOLDER for yy in range(y + 2, sy))

    def under_eaves(x, y, z):
        """A roofed cell that touches (also diagonally) a walkable cell under the open sky: the strip under a roof
        overhang outside the walls. It is as dark as the apron beside it, not a dark room."""
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                q = (x + dx, y, z + dz)
                if (dx or dz) and (not v.inside(*q) or (q in seen and not roofed(*q))):
                    return True
        return False

    dark_in, dark_out = [], []
    for (x, y, z) in seen:
        n = v.name(x, y, z)
        bn = v.name(x, y - 1, z) if y > 0 else None
        if bn is None or bn in PLACEHOLDER or n in PLACEHOLDER:
            continue  # terrain we did not build
        if v.collision(x, y - 1, z) != 'full':
            continue  # mobs need a full top surface
        if light.get((x, y, z), 0) > 0:
            continue
        (dark_in if roofed(x, y, z) and not under_eaves(x, y, z) else dark_out).append((x, y, z))
    if dark_in:
        v.err('light', '%d indoor floor cells have block light 0 (mobs can spawn), e.g. %r' % (len(dark_in), sorted(dark_in)[:4]))
    if dark_out:
        v.warn('light', '%d outdoor paved cells have block light 0, e.g. %r' % (len(dark_out), sorted(dark_out)[:4]))


# ---- building requirements -------------------------------------------------------------------------------
def count_blocks(v, pred):
    return sum(1 for pos, (n, p) in v.cells() if pred(n, p))


def rule_count(v, rule, tags):
    """How many of what a requirement rule asks for this blueprint has (None = unknown kind of rule)."""
    kind = rule['kind']
    want = {k: set(vals) for k, vals in (rule.get('props') or {}).items()}

    def is_block(n, p):
        return n in ids and all(p.get(k) in vals for k, vals in want.items())

    ids = set(rule.get('ids', []))
    if kind == 'beds':
        return count_blocks(v, lambda n, p: n.endswith('_bed') and p.get('part') == 'head')
    if kind == 'block':
        return count_blocks(v, is_block)
    if kind == 'tag':
        return len(tags.get(rule['tag'], []))
    if kind == 'any':                                   # blocks + tag positions, a position counts once
        cells = {pos for pos, (n, p) in v.cells() if is_block(n, p)}
        for t in rule.get('tags', []):
            cells |= {tuple(q) for q in tags.get(t, [])}
        return len(cells)
    return None


def check_requirements(v):
    m = re.match(r'^(?:alt)?([a-z_]+?)(\d)\.blueprint$', os.path.basename(v.rel))
    if not m or v.bp.anchor is None:
        return
    hut = v.name(*v.bp.anchor)
    req = REQ.get(hut)
    if not req:
        return
    level = int(m.group(2))
    tags = hut_tags(v)
    for rule in req.get('rules', []):
        need = rule['per_level'][min(level, len(rule['per_level'])) - 1] if 'per_level' in rule else rule.get('min', 1)
        have = rule_count(v, rule, tags)
        if have is None:
            v.warn('requirement', 'data/requirements.json holds a rule of unknown kind %r for %s' % (rule.get('kind'), hut))
            continue
        if have < need:
            (v.err if rule.get('severity', 'error') == 'error' else v.warn)(
                'requirement', '%s level %d needs %d x %s, has %d (%s)' % (hut, level, need, rule.get('name') or rule.get('tag') or rule['kind'], have, rule.get('why', '')))
        if 'max_per_level' in rule and have > rule['max_per_level'][min(level, 5) - 1]:
            v.warn('requirement', '%s level %d has %d x %s, more than the level can use' % (hut, level, have, rule.get('name') or rule['kind']))


def validate_file(path, rel, expect_hut=None):
    v = V(path, rel)
    if expect_hut is None:
        expect_hut = not rel.startswith(('decorations/', 'walls/', 'infrastructure/'))
    check_structure(v)
    if any(m[0] == 'ERROR' and m[1] in ('palette', 'anchor') for m in v.msgs):
        return v
    check_hut(v, expect_hut)
    check_multiblock(v)
    check_support(v)
    check_connections(v)
    if expect_hut and not any(m[0] == 'ERROR' and m[1] == 'hut' for m in v.msgs):
        check_walk(v)
        check_light(v)
        check_requirements(v)
    return v


def validate_levels(pack_dir, rels):
    """Cross-level checks for one building: same box, same anchor."""
    msgs = []
    groups = {}
    for rel in rels:
        m = re.match(r'^(.*?)(\d)\.blueprint$', rel)
        if m:
            groups.setdefault(m.group(1), []).append((int(m.group(2)), rel))
    for base, lst in groups.items():
        lst.sort()
        ref = None
        hut_levels = []
        for lvl, rel in lst:
            with open(os.path.join(pack_dir, rel), 'rb') as f:
                b = bpio.read(f.read())
            hut_state = bpio.at(b, *b.anchor) if b.anchor else None
            if hut_state is None or not (hut_state[0].startswith('minecolonies:blockhut') or hut_state[0].endswith('quarry')):
                continue            # not a hut building (decoration with a digit in its name)
            key = ((b.sx, b.sy, b.sz), b.anchor, hut_state)
            if ref is None:
                ref = key
            elif key != ref:
                msgs.append(('ERROR', 'levels', '%s: size/anchor/hut state %r differs from level %d %r (the hut block must '
                             'not move or turn between levels)' % (rel, key, lst[0][0], ref), None))
            hut_levels.append(lvl)
        if not hut_levels:
            continue
        name = os.path.basename(base)
        if any(ch.isdigit() for ch in name):
            msgs.append(('ERROR', 'name', '%s: a hut blueprint name may hold no digit except the final level digit' % base, None))
        if 'null' in base:
            msgs.append(('ERROR', 'name', '%s: "null" inside a hut path is replaced by the mod with a default path' % base, None))
        if hut_levels != list(range(1, len(hut_levels) + 1)):
            msgs.append(('ERROR', 'levels', '%s: levels present %r are not 1..n' % (base, hut_levels), None))
        want = MAX_LEVEL.get(ref[2][0], 5)
        if len(hut_levels) != want:
            msgs.append(('ERROR', 'levels', '%s: %d level files, %s needs %d (a missing level hides the build button)'
                         % (base, len(hut_levels), ref[2][0], want), None))
    return msgs


def main(argv):
    pack_dir = argv[1]
    only = None
    out_json = None
    if '--only' in argv:
        only = argv[argv.index('--only') + 1]
    if '--json' in argv:
        out_json = argv[argv.index('--json') + 1]
    rels = []
    for root, dirs, files in os.walk(pack_dir):
        dirs.sort()
        for fn in sorted(files):
            if fn.endswith('.blueprint'):
                rel = os.path.relpath(os.path.join(root, fn), pack_dir).replace(os.sep, '/')
                if only is None or only in rel:
                    rels.append(rel)
    n_err = n_warn = 0
    report = {}
    names = {}
    for rel in rels:
        v = validate_file(os.path.join(pack_dir, rel), rel)
        report[rel] = [list(m[:3]) + [list(m[3]) if m[3] else None] for m in v.msgs]
        names.setdefault(os.path.basename(rel), []).append(rel)
        for sev, code, msg, pos in v.msgs:
            if sev == 'ERROR':
                n_err += 1
            else:
                n_warn += 1
            print('%-5s %-12s %s %s%s' % (sev, code, rel, msg, (' @ %r' % (pos,)) if pos else ''))
    for sev, code, msg, pos in validate_levels(pack_dir, rels):
        n_err += 1
        print('%-5s %-12s %s' % (sev, code, msg))
    for base, lst in names.items():
        if len(lst) > 1:
            n_err += 1
            print('ERROR unique       file name %s appears %d times in the pack: %s' % (base, len(lst), ', '.join(lst)))
    print('%d blueprints checked: %d errors, %d warnings' % (len(rels), n_err, n_warn))
    if out_json:
        with open(out_json, 'w') as f:
            json.dump(report, f, indent=1)
    return 1 if n_err else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
