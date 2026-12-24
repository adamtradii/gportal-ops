"""Read .blueprint files (gzipped NBT, two block ids packed per int)."""
import nbtlib, numpy as np
def load(p):
    n = nbtlib.load(p); n = n.get('', n)
    sx, sy, sz = int(n['size_x']), int(n['size_y']), int(n['size_z'])
    a = np.array(n['blocks'], dtype=np.int64) & 0xffffffff
    s = np.empty(len(a)*2, dtype=np.int64); s[0::2] = a >> 16; s[1::2] = a & 0xffff
    return n, (sx, sy, sz), s[:sx*sy*sz].reshape(sy, sz, sx)
