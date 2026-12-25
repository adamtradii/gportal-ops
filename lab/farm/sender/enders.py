import sys, os, struct, zlib, gzip, io
# reads entity region files, prints endermen and what they carry; plain NBT reader, no other library
def rd(b, p, t):
    if t == 1: return struct.unpack_from('>b', b, p)[0], p + 1
    if t == 2: return struct.unpack_from('>h', b, p)[0], p + 2
    if t == 3: return struct.unpack_from('>i', b, p)[0], p + 4
    if t == 4: return struct.unpack_from('>q', b, p)[0], p + 8
    if t == 5: return struct.unpack_from('>f', b, p)[0], p + 4
    if t == 6: return struct.unpack_from('>d', b, p)[0], p + 8
    if t == 7:
        n = struct.unpack_from('>i', b, p)[0]; return b[p+4:p+4+n], p + 4 + n
    if t == 8:
        n = struct.unpack_from('>H', b, p)[0]; return b[p+2:p+2+n].decode('utf-8', 'replace'), p + 2 + n
    if t == 9:
        et = b[p]; n = struct.unpack_from('>i', b, p+1)[0]; p += 5; out = []
        for _ in range(max(n, 0)):
            v, p = rd(b, p, et); out.append(v)
        return out, p
    if t == 10:
        out = {}
        while b[p] != 0:
            tt = b[p]; n = struct.unpack_from('>H', b, p+1)[0]; k = b[p+3:p+3+n].decode('utf-8', 'replace'); p += 3 + n
            out[k], p = rd(b, p, tt)
        return out, p + 1
    if t == 11:
        n = struct.unpack_from('>i', b, p)[0]; return list(struct.unpack_from('>%di' % n, b, p+4)), p + 4 + 4*n
    if t == 12:
        n = struct.unpack_from('>i', b, p)[0]; return list(struct.unpack_from('>%dq' % n, b, p+4)), p + 4 + 8*n
    raise ValueError(t)
from collections import Counter
for d in sys.argv[1:]:
    c = Counter(); found = []
    for f in sorted(os.listdir(d)):
        b = open(d + '/' + f, 'rb').read()
        if len(b) < 8192: continue
        for i in range(1024):
            o = int.from_bytes(b[i*4:i*4+3], 'big')
            if not o: continue
            n = struct.unpack_from('>I', b, o*4096)[0]; k = b[o*4096+4]; raw = b[o*4096+5:o*4096+4+n]
            try:
                raw = zlib.decompress(raw) if k == 2 else gzip.decompress(raw) if k == 1 else raw
                nl = struct.unpack_from('>H', raw, 1)[0]; root, _ = rd(raw, 3 + nl, 10)
            except Exception as e:
                print('chunk', f, i, k, repr(e)[:80]); continue
            for e in root.get('Entities', []):
                c[e.get('id')] += 1
                if 'enderman' in str(e.get('id')).lower() or 'carriedBlockState' in e:
                    found.append((e.get('id'), [round(x, 1) for x in e.get('Pos', [])], e.get('carriedBlockState')))
    print(d.split('/results/')[1] if '/results/' in d else d, dict(c.most_common(14)))
    for x in found: print('   ', x)
