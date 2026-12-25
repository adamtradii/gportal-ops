"""Blocks and machine data out of a saved world: folder = a world with region/r.X.Z.mca. The game's data format is read by ../groundpack/oldland.py."""
import gzip, os, struct, zlib
import places  # noqa: F401
import oldland
CHUNKS, SECTIONS = {}, {}


def chunk(folder, cx, cz):
    """everything the game has written down about a chunk, or None"""
    k = folder, cx, cz
    if k not in CHUNKS:
        p = os.path.join(folder, 'region', 'r.%d.%d.mca' % (cx >> 5, cz >> 5)); r = None
        if os.path.exists(p):
            with open(p, 'rb') as f:
                f.seek(4 * ((cx & 31) + 32 * (cz & 31))); at = int.from_bytes(f.read(3), 'big')
                if at: f.seek(4096 * at); n, kind = struct.unpack('>IB', f.read(5)); d = f.read(n - 1); r = oldland.nbt({1: gzip.decompress, 2: zlib.decompress, 3: bytes}[kind](d))
        CHUNKS[k] = r
    return CHUNKS[k]


def section(folder, cx, cy, cz):
    k = folder, cx, cy, cz
    if k not in SECTIONS:
        out = None
        for s in (chunk(folder, cx, cz) or {}).get('sections', []):
            if s['Y'] == cy and 'block_states' in s: q = s['block_states']; pal = [oldland.full(p) for p in q['palette']]; out = pal, q.get('data'), max(4, (len(pal) - 1).bit_length())
        SECTIONS[k] = out
    return SECTIONS[k]


def block(folder, x, y, z):
    s = section(folder, x >> 4, y >> 4, z >> 4)
    if s is None: return 'minecraft:air'
    pal, data, b = s
    if data is None: return pal[0]
    i = (y & 15) * 256 + (z & 15) * 16 + (x & 15); n = 64 // b; return pal[(data[i // n] >> ((i % n) * b)) & ((1 << b) - 1)]


def tiles(folder, x0, x1, y0, y1, z0, z1):
    """the data of all machines, chests, signs in a box"""
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            for t in (chunk(folder, cx, cz) or {}).get('block_entities', []):
                if x0 <= t['x'] <= x1 and y0 <= t['y'] <= y1 and z0 <= t['z'] <= z1: yield t
