"""Voxel canvas for generating Minecraft structures.

- every block state is validated against a block registry (no guessed ids or properties) and stored
  in canonical form with ALL properties filled in;
- positions are (x, y, z): +x east, +z south, +y up;
- rotate() turns the whole canvas clockwise seen from above (north -> east);
- connect() computes the neighbour-dependent properties the game would compute on placement
  (fences, iron bars, panes, walls, fence gates, stair corners), so a blueprint carries final states.
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))

DIRS = {'north': (0, 0, -1), 'south': (0, 0, 1), 'west': (-1, 0, 0), 'east': (1, 0, 0),
        'up': (0, 1, 0), 'down': (0, -1, 0)}
HORIZ = ('north', 'east', 'south', 'west')
CW = {'north': 'east', 'east': 'south', 'south': 'west', 'west': 'north'}
CCW = {v: k for k, v in CW.items()}
OPP = {'north': 'south', 'south': 'north', 'east': 'west', 'west': 'east', 'up': 'down', 'down': 'up'}
AXIS = {'north': 'z', 'south': 'z', 'east': 'x', 'west': 'x', 'up': 'y', 'down': 'y'}

AIR = 'minecraft:air'
KEEP = 'structurize:blocksubstitution'        # leave whatever is in the world
SOLID = 'structurize:blocksolidsubstitution'  # make solid ground here if there is none
FLUID = 'structurize:blockfluidsubstitution'


def parse(state):
    """'oak_stairs[facing=east]' -> ('minecraft:oak_stairs', {'facing': 'east'})."""
    state = state.strip()
    props = {}
    if '[' in state:
        name, rest = state.split('[', 1)
        if not rest.endswith(']'):
            raise ValueError('bad block state %r' % state)
        for part in rest[:-1].split(','):
            part = part.strip()
            if part:
                k, v = part.split('=', 1)
                props[k.strip()] = v.strip()
    else:
        name = state
    if ':' not in name:
        name = 'minecraft:' + name
    return name, props


def fmt(name, props):
    if not props:
        return name
    return '%s[%s]' % (name, ','.join('%s=%s' % (k, props[k]) for k in sorted(props)))


class Registry:
    """Known blocks: {id: {'p': {prop: [allowed values]}, 'd': {prop: default}}} + set of full solid cubes."""

    def __init__(self):
        self.blocks = {}
        self.full = set()
        self.has_be = set()
        self._cache = {}

    def load(self, path):
        with open(path) as f:
            d = json.load(f)
        for k, v in d.get('blocks', d).items():
            self.blocks[k] = {'p': v.get('p', v.get('properties', {})), 'd': v.get('d', v.get('default', {}))}
            if v.get('full') or v.get('solid_default'):
                self.full.add(k)
            if v.get('be') or v.get('has_block_entity'):
                self.has_be.add(k)
        self._cache.clear()
        return self

    def norm(self, state):
        """Validated canonical state string with every property present."""
        r = self._cache.get(state)
        if r is not None:
            return r
        name, props = parse(state)
        b = self.blocks.get(name)
        if b is None:
            raise KeyError('unknown block id %r (not in the registry: never guess ids)' % name)
        full = dict(b['d'])
        for k, v in props.items():
            if k not in b['p']:
                raise KeyError('block %s has no property %r (has: %s)' % (name, k, ', '.join(sorted(b['p'])) or 'none'))
            if v not in b['p'][k]:
                raise KeyError('block %s property %s cannot be %r (allowed: %s)' % (name, k, v, ', '.join(b['p'][k])))
            full[k] = v
        r = fmt(name, full)
        self._cache[state] = r
        self._cache[r] = r
        return r

    def is_full(self, state):
        return parse(state)[0] in self.full


REG = Registry()
for _f in ('vanilla_blocks_1.21.1.json', 'mod_blocks.json', 'full_cubes.json'):
    _p = os.path.join(HERE, 'data', _f)
    if os.path.exists(_p):
        if _f == 'full_cubes.json':
            with open(_p) as _fh:
                REG.full.update(json.load(_fh))
        else:
            REG.load(_p)


def _rot_props(name, props, turns):
    """Rotate a block's properties clockwise by `turns` quarter turns."""
    turns %= 4
    if turns == 0:
        return props
    p = dict(props)
    if name.endswith('rail') and 'shape' in p:
        raise NotImplementedError('rails cannot be rotated by this tool')
    if 'orientation' in p:
        raise NotImplementedError('orientation property (%s) cannot be rotated by this tool' % name)
    for _ in range(turns):
        if p.get('facing') in CW:
            p['facing'] = CW[p['facing']]
        if 'axis' in p and p['axis'] in ('x', 'z'):
            p['axis'] = 'z' if p['axis'] == 'x' else 'x'
        if all(k in p for k in HORIZ):
            old = {k: p[k] for k in HORIZ}
            for k in HORIZ:
                p[CW[k]] = old[k]
        if 'rotation' in p:
            p['rotation'] = str((int(p['rotation']) + 4) % 16)
    return p


class Canvas:
    def __init__(self, reg=None):
        self.reg = reg or REG
        self.blocks = {}   # (x, y, z) -> canonical state
        self.tes = {}      # (x, y, z) -> dict of extra block-entity NBT (typed nbtio values)
        self.tags = {}     # (x, y, z) -> [tag names]
        self.hut = None    # (x, y, z) of the building's hut block (the blueprint anchor)
        self.ground_y = None  # y of the walking surface outside (the layer that replaces the terrain's top block)

    # ---- single cells -------------------------------------------------------------------------
    def set(self, x, y, z, state, over=True):
        if not over and (x, y, z) in self.blocks:
            return False
        self.blocks[(x, y, z)] = self.reg.norm(state)
        return True

    def get(self, x, y, z, default=None):
        return self.blocks.get((x, y, z), default)

    def name_at(self, x, y, z):
        s = self.blocks.get((x, y, z))
        return None if s is None else s.split('[', 1)[0]

    def remove(self, x, y, z):
        self.blocks.pop((x, y, z), None)
        self.tes.pop((x, y, z), None)
        self.tags.pop((x, y, z), None)

    def tag(self, x, y, z, *names):
        lst = self.tags.setdefault((x, y, z), [])
        for n in names:
            if n not in lst:
                lst.append(n)

    def te(self, x, y, z, nbt):
        self.tes[(x, y, z)] = nbt

    # ---- volumes ------------------------------------------------------------------------------
    @staticmethod
    def _rng(a, b):
        return range(min(a, b), max(a, b) + 1)

    def fill(self, a, b, state, over=True, only=None):
        """Fill the inclusive box a..b. only: set of block names (without properties) that may be replaced."""
        st = self.reg.norm(state)
        n = 0
        for y in self._rng(a[1], b[1]):
            for z in self._rng(a[2], b[2]):
                for x in self._rng(a[0], b[0]):
                    k = (x, y, z)
                    cur = self.blocks.get(k)
                    if cur is not None:
                        if not over:
                            continue
                        if only is not None and cur.split('[', 1)[0] not in only:
                            continue
                    elif only is not None and None not in only:
                        continue
                    self.blocks[k] = st
                    n += 1
        return n

    def air(self, a, b, over=True):
        return self.fill(a, b, AIR, over=over)

    def walls(self, a, b, state, over=True):
        """The four vertical faces of the box a..b (a hollow tube, no floor or ceiling)."""
        x0, x1 = min(a[0], b[0]), max(a[0], b[0])
        z0, z1 = min(a[2], b[2]), max(a[2], b[2])
        y0, y1 = min(a[1], b[1]), max(a[1], b[1])
        self.fill((x0, y0, z0), (x1, y1, z0), state, over)
        self.fill((x0, y0, z1), (x1, y1, z1), state, over)
        self.fill((x0, y0, z0), (x0, y1, z1), state, over)
        self.fill((x1, y0, z0), (x1, y1, z1), state, over)

    def shell(self, a, b, state, over=True):
        """All six faces of the box a..b."""
        x0, x1 = min(a[0], b[0]), max(a[0], b[0])
        z0, z1 = min(a[2], b[2]), max(a[2], b[2])
        y0, y1 = min(a[1], b[1]), max(a[1], b[1])
        self.walls(a, b, state, over)
        self.fill((x0, y0, z0), (x1, y0, z1), state, over)
        self.fill((x0, y1, z0), (x1, y1, z1), state, over)

    def replace(self, a, b, old_names, state):
        return self.fill(a, b, state, only=set(old_names))

    # ---- whole canvas -------------------------------------------------------------------------
    def bounds(self):
        if not self.blocks:
            raise ValueError('empty canvas')
        xs = [k[0] for k in self.blocks]
        ys = [k[1] for k in self.blocks]
        zs = [k[2] for k in self.blocks]
        return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))

    def copy(self):
        c = Canvas(self.reg)
        c.blocks = dict(self.blocks)
        c.tes = dict(self.tes)
        c.tags = {k: list(v) for k, v in self.tags.items()}
        c.hut = self.hut
        c.ground_y = self.ground_y
        return c

    def rotated(self, turns):
        """New canvas turned clockwise (seen from above) by `turns` quarter turns around the origin."""
        turns %= 4

        def rp(p):
            x, y, z = p
            for _ in range(turns):
                x, z = -z, x
            return (x, y, z)

        c = Canvas(self.reg)
        for p, st in self.blocks.items():
            name, props = parse(st)
            c.blocks[rp(p)] = fmt(name, _rot_props(name, props, turns))
        c.tes = {rp(p): v for p, v in self.tes.items()}
        c.tags = {rp(p): list(v) for p, v in self.tags.items()}
        c.hut = rp(self.hut) if self.hut else None
        c.ground_y = self.ground_y
        return c

    def paste(self, other, dx=0, dy=0, dz=0, turns=0, over=True, skip_air=False):
        """Copy another canvas into this one (rotated first, then shifted)."""
        if turns % 4:
            other = other.rotated(turns)
        for (x, y, z), st in other.blocks.items():
            if skip_air and st == AIR:
                continue
            k = (x + dx, y + dy, z + dz)
            if not over and k in self.blocks:
                continue
            self.blocks[k] = st
        for (x, y, z), v in other.tes.items():
            self.tes[(x + dx, y + dy, z + dz)] = v
        for (x, y, z), v in other.tags.items():
            self.tag(x + dx, y + dy, z + dz, *v)
        if other.hut and self.hut is None:
            self.hut = (other.hut[0] + dx, other.hut[1] + dy, other.hut[2] + dz)

    def shifted(self, dx, dy, dz):
        c = Canvas(self.reg)
        c.paste(self, dx, dy, dz)
        c.ground_y = None if self.ground_y is None else self.ground_y + dy
        return c

    def count(self):
        out = {}
        for st in self.blocks.values():
            n = st.split('[', 1)[0]
            out[n] = out.get(n, 0) + 1
        return out

    # ---- neighbour-dependent states -----------------------------------------------------------
    def _props(self, p):
        st = self.blocks.get(p)
        if st is None:
            return None, None
        return parse(st)

    def connect(self):
        """Set connection properties of fences, bars, panes, walls, fence gates and stair shapes
        the way the game computes them from the neighbours."""
        reg = self.reg
        full = reg.full
        EXC = ('leaves', 'barrier', 'pumpkin', 'melon', 'shulker_box')

        def kind(name):
            if name is None:
                return None
            b = reg.blocks.get(name)
            if b is None:
                return None
            pr = b['p']
            if name.endswith('_fence_gate'):
                return 'gate'
            if 'up' in pr and 'north' in pr and pr['north'] == ['none', 'low', 'tall']:
                return 'wall'
            if all(k in pr for k in HORIZ) and 'up' not in pr and pr['north'] == ['true', 'false']:
                if name.endswith('_fence'):
                    return 'nfence' if name == 'minecraft:nether_brick_fence' else 'fence'
                if name == 'minecraft:iron_bars' or name.endswith('glass_pane'):
                    return 'pane'
            if name.endswith('_stairs') and 'shape' in pr:
                return 'stairs'
            return None

        def sturdy(name):
            return name in full and not any(e in name for e in EXC)

        kinds = {}
        for p, st in self.blocks.items():
            k = kind(st.split('[', 1)[0])
            if k:
                kinds[p] = k

        def gate_ok(p, d):
            name, props = self._props(p)
            return AXIS[props['facing']] == AXIS[CW[d]]

        # stairs corner shapes
        def stair(q):
            if kinds.get(q) != 'stairs':
                return None
            return self._props(q)[1]

        def can_take(p, props, face):
            dx, dy, dz = DIRS[face]
            o = stair((p[0] + dx, p[1], p[2] + dz))
            return o is None or o['facing'] != props['facing'] or o['half'] != props['half']

        new = {}
        for p, k in kinds.items():
            if k != 'stairs':
                continue
            name, props = self._props(p)
            f = props['facing']
            shape = 'straight'
            dx, dy, dz = DIRS[f]
            front = stair((p[0] + dx, p[1], p[2] + dz))
            done = False
            if front is not None and front['half'] == props['half']:
                f1 = front['facing']
                if AXIS[f1] != AXIS[f] and can_take(p, props, OPP[f1]):
                    shape = 'outer_left' if f1 == CCW[f] else 'outer_right'
                    done = True
            if not done:
                dx, dy, dz = DIRS[OPP[f]]
                back = stair((p[0] + dx, p[1], p[2] + dz))
                if back is not None and back['half'] == props['half']:
                    f2 = back['facing']
                    if AXIS[f2] != AXIS[f] and can_take(p, props, f2):
                        shape = 'inner_left' if f2 == CCW[f] else 'inner_right'
            props['shape'] = shape
            new[p] = fmt(name, props)
        self.blocks.update(new)

        def high(q, d):
            """Stairs at q: is their side towards d a full face? straight: the high side; inner corner: two; outer corner: none."""
            if kinds.get(q) != 'stairs':
                return False
            pr = self._props(q)[1]
            f = pr['facing']
            return d in {'straight': (f,), 'inner_left': (f, CCW[f]), 'inner_right': (f, CW[f])}.get(pr['shape'], ())

        conn = {}
        for p, k in kinds.items():
            if k not in ('fence', 'nfence', 'pane', 'wall'):
                continue
            c = {}
            for d in HORIZ:
                dx, dy, dz = DIRS[d]
                q = (p[0] + dx, p[1], p[2] + dz)
                qn = self.name_at(*q)
                qk = kinds.get(q)
                if k in ('fence', 'nfence'):
                    ok = qk == k or (qk == 'gate' and gate_ok(q, d)) or sturdy(qn) or high(q, OPP[d])
                elif k == 'pane':
                    ok = qk in ('pane', 'wall') or sturdy(qn) or high(q, OPP[d])
                else:
                    ok = qk in ('wall', 'pane') or (qk == 'gate' and gate_ok(q, d)) or sturdy(qn) or high(q, OPP[d])
                c[d] = bool(ok)
            conn[p] = c

        # fences, panes
        for p, k in kinds.items():
            if k in ('fence', 'nfence', 'pane'):
                name, props = self._props(p)
                for d in HORIZ:
                    props[d] = 'true' if conn[p][d] else 'false'
                self.blocks[p] = fmt(name, props)

        # walls: top-down so `up` of the wall above is known
        POSTY = ('lantern', 'torch', 'chain', 'end_rod', 'lightning_rod', 'pressure_plate', '_sign', 'banner')
        for p in sorted((q for q, k in kinds.items() if k == 'wall'), key=lambda q: -q[1]):
            name, props = self._props(p)
            above = (p[0], p[1] + 1, p[2])
            an, ap = self._props(above)
            ak = kinds.get(above)
            sides = {}
            for d in HORIZ:
                if not conn[p][d]:
                    sides[d] = 'none'
                    continue
                tall = False
                if an is not None and an != AIR:
                    if sturdy(an) or (an.endswith('_slab') and ap.get('type') in ('bottom', 'double')):
                        tall = True
                    elif ak == 'wall' and ap.get(d) != 'none':
                        tall = True
                    elif ak in ('pane', 'fence', 'nfence') and ap.get(d) == 'true':
                        tall = True
                sides[d] = 'tall' if tall else 'low'
            n_, s_, e_, w_ = sides['north'], sides['south'], sides['east'], sides['west']
            if ak == 'wall' and ap.get('up') == 'true':
                up = True
            else:
                fn, fs, fe, fw = n_ == 'none', s_ == 'none', e_ == 'none', w_ == 'none'
                if (fn and fs and fe and fw) or fn != fs or fe != fw:
                    up = True
                elif (n_ == 'tall' and s_ == 'tall') or (e_ == 'tall' and w_ == 'tall'):
                    up = False
                else:
                    up = False
                    if an is not None and an != AIR:
                        if sturdy(an) or ak in ('pane', 'fence', 'nfence') or any(t in an for t in POSTY) \
                                or (an.endswith('_slab') and ap.get('type') in ('bottom', 'double')):
                            up = True
            props.update(sides)
            props['up'] = 'true' if up else 'false'
            self.blocks[p] = fmt(name, props)

        # fence gates: in_wall when a wall is on either side
        for p, k in kinds.items():
            if k == 'gate':
                name, props = self._props(p)
                ax = AXIS[props['facing']]
                sides_d = ('east', 'west') if ax == 'z' else ('north', 'south')
                inw = False
                for d in sides_d:
                    dx, dy, dz = DIRS[d]
                    if kinds.get((p[0] + dx, p[1], p[2] + dz)) == 'wall':
                        inw = True
                props['in_wall'] = 'true' if inw else 'false'
                self.blocks[p] = fmt(name, props)

        return self
