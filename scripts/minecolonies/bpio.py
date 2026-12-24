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
