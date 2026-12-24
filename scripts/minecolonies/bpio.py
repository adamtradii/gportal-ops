"""Structurize .blueprint reader/writer (format read from structurize-1.0.832-1.21.1 BlueprintUtil)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbtio
from nbtio import Byte, Short, Int, String, Compound, List, IntArray


def unpack_blocks(ints, sx, sy, sz):
    """int array -> flat list of palette indices in y, z, x order (x fastest)."""
    n = sx * sy * sz
    out = []
    for v in ints:
        out.append((v >> 16) & 0xFFFF)
        out.append(v & 0xFFFF)
    if len(out) < n:
        raise ValueError('blocks array too short: %d < %d' % (len(out), n))
    return out[:n]


def pack_blocks(flat):
    ints = []
    n = len(flat)
    for i in range(0, n - 1, 2):
        v = ((flat[i] & 0xFFFF) << 16) | (flat[i + 1] & 0xFFFF)
        if v >= 1 << 31:
            v -= 1 << 32
        ints.append(v)
    if n % 2 == 1:
        v = (flat[-1] & 0xFFFF) << 16
        if v >= 1 << 31:
            v -= 1 << 32
        ints.append(v)
    return IntArray(ints)


class BP:
    pass


def read(data):
    name, root = nbtio.loads(data)
    b = BP()
    b.root = root
    b.version = int(root['version'])
    b.sx, b.sy, b.sz = int(root['size_x']), int(root['size_y']), int(root['size_z'])
    b.palette = [(str(p['Name']), {k: str(v) for k, v in p.get('Properties', {}).items()}) for p in root['palette']]
    b.flat = unpack_blocks(root['blocks'], b.sx, b.sy, b.sz)
    b.tes = list(root['tile_entities'])
    b.entities = list(root['entities'])
    b.required_mods = [str(s) for s in root['required_mods']]
    b.name = str(root['name']) if 'name' in root else None
    b.mcversion = int(root['mcversion']) if 'mcversion' in root else None
    b.anchor = None
    od = root.get('optional_data')
    if od and 'structurize' in od and 'primary_offset' in od['structurize']:
        po = od['structurize']['primary_offset']
        b.anchor = (int(po['x']), int(po['y']), int(po['z']))
    return b


def at(b, x, y, z):
    return b.palette[b.flat[(y * b.sz + z) * b.sx + x]]


def te_at(b, x, y, z):
    for te in b.tes:
        if (int(te['x']), int(te['y']), int(te['z'])) == (x, y, z):
            return te
    return None


MCVERSION_1_21_1 = 3955
_STATE_RE = None


def parse_state(s):
    """'minecraft:oak_stairs[facing=east,half=bottom]' -> ('minecraft:oak_stairs', {'facing': 'east', 'half': 'bottom'})."""
    s = s.strip()
    if '[' in s:
        name, rest = s.split('[', 1)
        if not rest.endswith(']'):
            raise ValueError('bad block state %r' % s)
        props = {}
        for part in rest[:-1].split(','):
            if not part:
                continue
            k, v = part.split('=', 1)
            props[k.strip()] = v.strip()
    else:
        name, props = s, {}
    if ':' not in name:
        name = 'minecraft:' + name
    return name, props


def format_state(name, props):
    if not props:
        return name
    return '%s[%s]' % (name, ','.join('%s=%s' % (k, props[k]) for k in sorted(props)))


def state_nbt(name, props):
    c = Compound()
    if props:
        pc = Compound()
        for k in sorted(props):
            pc[k] = String(props[k])
        c['Properties'] = pc
    c['Name'] = String(name)
    return c


def build(size, blocks, tile_entities=(), anchor=None, name='', required_mods=(), architects=(), entities=(),
          fill='minecraft:air', mcversion=MCVERSION_1_21_1):
    """Make a blueprint root compound.

    size: (sx, sy, sz). blocks: dict {(x, y, z): 'ns:block[prop=val]'}; cells not in the dict get `fill`.
    tile_entities: iterable of ((x, y, z), Compound without x/y/z). anchor: (x, y, z) or None.
    Palette index 0 is always minecraft:air (as in the official files)."""
    sx, sy, sz = size
    if not (0 < sx <= 32767 and 0 < sy <= 32767 and 0 < sz <= 32767):
        raise ValueError('bad size %r' % (size,))
    pal_index = {}
    palette = List([], 10)

    def idx(state):
        i = pal_index.get(state)
        if i is None:
            n, p = parse_state(state)
            key = format_state(n, p)
            i = pal_index.get(key)
            if i is None:
                i = len(palette)
                palette.append(state_nbt(n, p))
                pal_index[key] = i
            pal_index[state] = i
        return i

    idx('minecraft:air')
    fi = idx(fill)
    flat = [fi] * (sx * sy * sz)
    for (x, y, z), st in blocks.items():
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
            raise ValueError('block %r at %r outside size %r' % (st, (x, y, z), size))
        flat[(y * sz + z) * sx + x] = idx(st)
    if len(palette) > 32767:
        raise ValueError('palette too large')
    tes = List([], 10)
    seen = set()
    for (x, y, z), te in tile_entities:
        if (x, y, z) in seen:
            raise ValueError('two tile entities at %r' % ((x, y, z),))
        seen.add((x, y, z))
        if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz):
            raise ValueError('tile entity outside size at %r' % ((x, y, z),))
        c = Compound(te)
        c['x'], c['y'], c['z'] = Short(x), Short(y), Short(z)
        tes.append(c)
    root = Compound()
    root['version'] = Byte(1)
    root['size_x'], root['size_y'], root['size_z'] = Short(sx), Short(sy), Short(sz)
    root['palette'] = palette
    root['blocks'] = pack_blocks(flat)
    root['tile_entities'] = tes
    root['entities'] = List(list(entities), 10)
    root['required_mods'] = List([String(m) for m in required_mods], 8)
    root['name'] = String(name)
    if architects:
        root['architects'] = List([String(a) for a in architects], 8)
    root['mcversion'] = Int(mcversion)
    if anchor is not None:
        ax, ay, az = anchor
        po = Compound()
        po['x'], po['y'], po['z'] = Int(ax), Int(ay), Int(az)
        st = Compound(); st['primary_offset'] = po
        od = Compound(); od['structurize'] = st
        root['optional_data'] = od
    return root


def write(path, root):
    with open(path, 'wb') as f:
        f.write(nbtio.dumps(root, '', True, 0))


def to_dict(b):
    """BP (from read) -> {(x,y,z): state string} for every cell (including air)."""
    out = {}
    states = [format_state(n, p) for n, p in b.palette]
    i = 0
    for y in range(b.sy):
        for z in range(b.sz):
            for x in range(b.sx):
                out[(x, y, z)] = states[b.flat[i]]
                i += 1
    return out
