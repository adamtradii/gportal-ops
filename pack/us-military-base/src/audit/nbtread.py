"""Strict NBT reader written from the vanilla rules (NbtIo.readCompressed + *Tag.TYPE.load), keeps every tag type.
Independent of nbtlib and of engine.py so that both can be tested against it.
Returns python values: ('byte',v) ('short',v) ('int',v) ('long',v) ('float',v) ('double',v) ('ba',list) ('str',s) ('list',tid,[..]) ('cmp',{..}) ('ia',np.array) ('la',np.array)"""
import gzip, struct, numpy as np
NAMES = {1: 'byte', 2: 'short', 3: 'int', 4: 'long', 5: 'float', 6: 'double', 7: 'ba', 8: 'str', 9: 'list', 10: 'cmp', 11: 'ia', 12: 'la'}
class R:
    def __init__(s, b): s.b, s.i = b, 0
    def u(s, f, n): v = struct.unpack_from(f, s.b, s.i)[0]; s.i += n; return v
    def utf(s):
        n = s.u('>H', 2); v = s.b[s.i:s.i+n]; s.i += n
        assert len(v) == n, 'truncated string'
        return v.replace(b'\xc0\x80', b'\0').decode('utf-8', 'surrogatepass')
    def tag(s, t, depth=0):
        assert depth <= 512, 'too deep'                                  # NbtAccounter.pushDepth
        if t == 1: return ('byte', s.u('>b', 1))
        if t == 2: return ('short', s.u('>h', 2))
        if t == 3: return ('int', s.u('>i', 4))
        if t == 4: return ('long', s.u('>q', 8))
        if t == 5: return ('float', s.u('>f', 4))
        if t == 6: return ('double', s.u('>d', 8))
        if t == 7: n = s.u('>i', 4); v = s.b[s.i:s.i+n]; s.i += n; return ('ba', v)
        if t == 8: return ('str', s.utf())
        if t == 9:
            k = s.u('>b', 1); n = s.u('>i', 4)
            if k == 0 and n > 0: raise ValueError('Missing type on ListTag')     # ListTag.TYPE.loadList
            return ('list', k, [s.tag(k, depth+1) for _ in range(n)])
        if t == 10:
            d = {}
            while True:
                k = s.u('>b', 1)
                if k == 0: return ('cmp', d)
                nm = s.utf(); d[nm] = s.tag(k, depth+1)
        if t == 11: n = s.u('>i', 4); v = np.frombuffer(s.b, '>i4', n, s.i).astype(np.int64); s.i += 4*n; return ('ia', v)
        if t == 12: n = s.u('>i', 4); v = np.frombuffer(s.b, '>i8', n, s.i).astype(np.int64); s.i += 8*n; return ('la', v)
        raise ValueError('Invalid tag id: '+str(t))                       # InvalidTag, vanilla throws too
def load(p):
    raw = open(p, 'rb').read(); b = gzip.decompress(raw); r = R(b); t = r.u('>b', 1)
    if t != 10: raise ValueError('Root tag must be a named compound tag')         # NbtIo.read
    r.utf(); v = r.tag(10); assert r.i == len(b), f'{len(b)-r.i} bytes after the root tag'
    return v[1]
