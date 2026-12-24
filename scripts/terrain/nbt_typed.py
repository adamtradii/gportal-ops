#!/usr/bin/env python3
"""Typed NBT reader and writer.

Every tag keeps its exact type (Byte is not Int, an empty List keeps its element type, a Float keeps its 4 raw
bytes, a String that is not plain ASCII keeps its raw modified-UTF-8 bytes, a Compound keeps its key order), so
`dump(load(b)) == b` byte for byte.  `python3 nbt_typed.py selftest <structure.nbt> <region.mca> [n]` proves it on
real files.

Values:  Byte/Short/Int/Long (int), Float/Double (float), String (str), ByteArray/IntArray/LongArray (raw big-endian
bytes, `.arr` gives a numpy view), List (list, `.elem` = element tag id), Compound (dict).  `x.tag` is the tag id.
`canon(x)` is a canonical byte string (compound keys sorted): two tags are typed-equal exactly when their canon is.

Also here because every user needs them: region file access (`region_chunk`, `region_chunks`) and the block-state
long-array decoder of a chunk section (`section_indices`).
"""
import gzip
import io
import struct
import sys
import zlib

(TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG, TAG_FLOAT, TAG_DOUBLE, TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST,
 TAG_COMPOUND, TAG_INT_ARRAY, TAG_LONG_ARRAY) = range(13)
TAG_NAMES = ['End', 'Byte', 'Short', 'Int', 'Long', 'Float', 'Double', 'ByteArray', 'String', 'List', 'Compound',
             'IntArray', 'LongArray']

_B = struct.Struct('>b')
_H = struct.Struct('>h')
_UH = struct.Struct('>H')
_I = struct.Struct('>i')
_Q = struct.Struct('>q')
_F = struct.Struct('>f')
_D = struct.Struct('>d')


class Byte(int):
    __slots__ = ()
    tag = TAG_BYTE


class Short(int):
    __slots__ = ()
    tag = TAG_SHORT


class Int(int):
    __slots__ = ()
    tag = TAG_INT


class Long(int):
    __slots__ = ()
    tag = TAG_LONG


class Float(float):
    """A float tag.  `raw` (4 bytes) is kept when it was read from a file, so NaN payloads survive."""
    tag = TAG_FLOAT
    raw = None


class Double(float):
    tag = TAG_DOUBLE
    raw = None


class String(str):
    """A string tag.  `raw` is set only when the bytes are not plain ASCII (modified UTF-8 kept as read)."""
    tag = TAG_STRING
    raw = None


class _Array:
    __slots__ = ('raw',)
    width = 1
    dtype = '>i1'

    def __init__(self, raw=b''):
        if not isinstance(raw, (bytes, bytearray)):
            import numpy as np
            raw = np.asarray(raw).astype(self.dtype).tobytes()
        raw = bytes(raw)
        if len(raw) % self.width:
            raise ValueError('array byte length %d is not a multiple of %d' % (len(raw), self.width))
        self.raw = raw

    def __len__(self):
        return len(self.raw) // self.width

    @property
    def arr(self):
        import numpy as np
        return np.frombuffer(self.raw, dtype=self.dtype)

    def __eq__(self, other):
        return type(other) is type(self) and other.raw == self.raw

    def __hash__(self):
        return hash((self.tag, self.raw))

    def __repr__(self):
        return '%s(%d)' % (type(self).__name__, len(self))


class ByteArray(_Array):
    __slots__ = ()
    tag = TAG_BYTE_ARRAY
    width = 1
    dtype = '>i1'


class IntArray(_Array):
    __slots__ = ()
    tag = TAG_INT_ARRAY
    width = 4
    dtype = '>i4'


class LongArray(_Array):
    __slots__ = ()
    tag = TAG_LONG_ARRAY
    width = 8
    dtype = '>i8'


class List(list):
    """A list tag.  `elem` is the element tag id (an empty list keeps whatever the file said, often 0)."""
    __slots__ = ('elem',)
    tag = TAG_LIST

    def __init__(self, elem=TAG_END, items=()):
        list.__init__(self, items)
        self.elem = elem


class Compound(dict):
    __slots__ = ()
    tag = TAG_COMPOUND


# ---------------------------------------------------------------- strings (Java modified UTF-8)

def mutf8_decode(raw):
    """Java modified UTF-8 -> str (surrogate pairs joined, lone surrogates kept, C0 80 = NUL)."""
    units = []
    i, n = 0, len(raw)
    while i < n:
        a = raw[i]
        if a < 0x80:
            units.append(a)
            i += 1
        elif (a & 0xE0) == 0xC0:
            units.append(((a & 0x1F) << 6) | (raw[i + 1] & 0x3F))
            i += 2
        elif (a & 0xF0) == 0xE0:
            units.append(((a & 0x0F) << 12) | ((raw[i + 1] & 0x3F) << 6) | (raw[i + 2] & 0x3F))
            i += 3
        else:
            raise ValueError('bad modified UTF-8 byte 0x%02x' % a)
    out = []
    i, n = 0, len(units)
    while i < n:
        u = units[i]
        if 0xD800 <= u < 0xDC00 and i + 1 < n and 0xDC00 <= units[i + 1] < 0xE000:
            out.append(chr(0x10000 + ((u - 0xD800) << 10) + (units[i + 1] - 0xDC00)))
            i += 2
        else:
            out.append(chr(u))
            i += 1
    return ''.join(out)


def mutf8_encode(s):
    if s.isascii() and '\x00' not in s:
        return s.encode('ascii')
    out = bytearray()
    for ch in s:
        c = ord(ch)
        units = [c] if c < 0x10000 else [0xD800 + ((c - 0x10000) >> 10), 0xDC00 + ((c - 0x10000) & 0x3FF)]
        for u in units:
            if 0 < u < 0x80:
                out.append(u)
            elif u < 0x800:
                out += bytes((0xC0 | (u >> 6), 0x80 | (u & 0x3F)))
            else:
                out += bytes((0xE0 | (u >> 12), 0x80 | ((u >> 6) & 0x3F), 0x80 | (u & 0x3F)))
    return bytes(out)


def _mkstr(raw):
    if raw.isascii() and 0 not in raw:
        return String(raw.decode('ascii'))
    s = String(mutf8_decode(raw))
    s.raw = bytes(raw)
    return s


def _strbytes(s):
    raw = getattr(s, 'raw', None)
    return raw if raw is not None else mutf8_encode(s)


# ---------------------------------------------------------------- reader

def _read(b, p, t):
    if t == TAG_BYTE:
        return Byte(_B.unpack_from(b, p)[0]), p + 1
    if t == TAG_SHORT:
        return Short(_H.unpack_from(b, p)[0]), p + 2
    if t == TAG_INT:
        return Int(_I.unpack_from(b, p)[0]), p + 4
    if t == TAG_LONG:
        return Long(_Q.unpack_from(b, p)[0]), p + 8
    if t == TAG_FLOAT:
        v = Float(_F.unpack_from(b, p)[0])
        v.raw = bytes(b[p:p + 4])
        return v, p + 4
    if t == TAG_DOUBLE:
        v = Double(_D.unpack_from(b, p)[0])
        v.raw = bytes(b[p:p + 8])
        return v, p + 8
    if t == TAG_STRING:
        n = _UH.unpack_from(b, p)[0]
        p += 2
        return _mkstr(bytes(b[p:p + n])), p + n
    if t == TAG_COMPOUND:
        d = Compound()
        while True:
            k = b[p]
            p += 1
            if k == TAG_END:
                return d, p
            n = _UH.unpack_from(b, p)[0]
            p += 2
            key = _mkstr(bytes(b[p:p + n]))
            p += n
            if key in d:
                raise ValueError('duplicate compound key %r' % key)
            d[key], p = _read(b, p, k)
    if t == TAG_LIST:
        e = b[p]
        n = _I.unpack_from(b, p + 1)[0]
        p += 5
        if n < 0:
            raise ValueError('negative list length')
        lst = List(e)
        if n == 0:
            return lst, p
        if e == TAG_END:
            raise ValueError('non-empty list of End tags')
        if e == TAG_INT:
            lst.extend(map(Int, struct.unpack_from('>%di' % n, b, p)))
            return lst, p + 4 * n
        if e == TAG_BYTE:
            lst.extend(map(Byte, struct.unpack_from('>%db' % n, b, p)))
            return lst, p + n
        if e == TAG_SHORT:
            lst.extend(map(Short, struct.unpack_from('>%dh' % n, b, p)))
            return lst, p + 2 * n
        if e == TAG_LONG:
            lst.extend(map(Long, struct.unpack_from('>%dq' % n, b, p)))
            return lst, p + 8 * n
        app = lst.append
        for _ in range(n):
            v, p = _read(b, p, e)
            app(v)
        return lst, p
    if t in (TAG_BYTE_ARRAY, TAG_INT_ARRAY, TAG_LONG_ARRAY):
        cls = ByteArray if t == TAG_BYTE_ARRAY else IntArray if t == TAG_INT_ARRAY else LongArray
        n = _I.unpack_from(b, p)[0]
        p += 4
        if n < 0:
            raise ValueError('negative array length')
        size = n * cls.width
        if p + size > len(b):
            raise ValueError('array runs past the end of the data')
        return cls(bytes(b[p:p + size])), p + size
    raise ValueError('unknown tag id %d at offset %d' % (t, p))


def load(b):
    """bytes of an uncompressed NBT file -> (root name, root tag).  Refuses trailing bytes."""
    b = bytes(b)
    t = b[0]
    if t == TAG_END:
        if len(b) != 1:
            raise ValueError('trailing bytes after an End root')
        return String(''), None
    n = _UH.unpack_from(b, 1)[0]
    name = _mkstr(b[3:3 + n])
    v, p = _read(b, 3 + n, t)
    if p != len(b):
        raise ValueError('%d trailing bytes after the root tag' % (len(b) - p))
    return name, v


# ---------------------------------------------------------------- writer

def _write(out, v, sort=False):
    t = v.tag
    if t == TAG_BYTE:
        out.append(_B.pack(v))
    elif t == TAG_SHORT:
        out.append(_H.pack(v))
    elif t == TAG_INT:
        out.append(_I.pack(v))
    elif t == TAG_LONG:
        out.append(_Q.pack(v))
    elif t == TAG_FLOAT:
        out.append(v.raw if v.raw is not None else _F.pack(v))
    elif t == TAG_DOUBLE:
        out.append(v.raw if v.raw is not None else _D.pack(v))
    elif t == TAG_STRING:
        raw = _strbytes(v)
        out.append(_UH.pack(len(raw)))
        out.append(raw)
    elif t == TAG_COMPOUND:
        items = v.items()
        if sort:
            items = sorted(items, key=lambda kv: _strbytes(kv[0]))
        for k, x in items:
            raw = _strbytes(k)
            out.append(bytes((x.tag,)))
            out.append(_UH.pack(len(raw)))
            out.append(raw)
            _write(out, x, sort)
        out.append(b'\x00')
    elif t == TAG_LIST:
        e = v.elem
        if v and e == TAG_END:
            raise ValueError('non-empty list without an element type')
        out.append(bytes((e,)))
        out.append(_I.pack(len(v)))
        if e == TAG_INT:
            for x in v:
                if x.tag != e:
                    raise TypeError('list of Int holds a %s' % TAG_NAMES[x.tag])
            out.append(struct.pack('>%di' % len(v), *v))
        else:
            for x in v:
                if x.tag != e:
                    raise TypeError('list of %s holds a %s' % (TAG_NAMES[e], TAG_NAMES[x.tag]))
                _write(out, x, sort)
    elif t in (TAG_BYTE_ARRAY, TAG_INT_ARRAY, TAG_LONG_ARRAY):
        out.append(_I.pack(len(v)))
        out.append(v.raw)
    else:
        raise TypeError('cannot write %r' % (v,))


def dump(name, v):
    """(root name, root tag) -> bytes of an uncompressed NBT file."""
    if v is None:
        return b'\x00'
    raw = _strbytes(name)
    out = [bytes((v.tag,)), _UH.pack(len(raw)), raw]
    _write(out, v)
    return b''.join(out)


def canon(v):
    """Canonical bytes of one tag: its type id + payload, compound keys sorted.  Typed equality = canon equality."""
    out = [bytes((v.tag,))]
    _write(out, v, True)
    return b''.join(out)


def teq(a, b):
    return canon(a) == canon(b)


def snbt(v, limit=0):
    """Readable text of a tag (for reports, not for parsing back)."""
    t = v.tag
    if t == TAG_BYTE:
        s = '%db' % v
    elif t == TAG_SHORT:
        s = '%ds' % v
    elif t == TAG_INT:
        s = '%d' % v
    elif t == TAG_LONG:
        s = '%dL' % v
    elif t == TAG_FLOAT:
        s = '%rf' % float(v)
    elif t == TAG_DOUBLE:
        s = '%rd' % float(v)
    elif t == TAG_STRING:
        s = '"%s"' % str(v).replace('\\', '\\\\').replace('"', '\\"')
    elif t == TAG_COMPOUND:
        s = '{' + ','.join('%s:%s' % (k, snbt(x)) for k, x in sorted(v.items())) + '}'
    elif t == TAG_LIST:
        s = '[' + ','.join(snbt(x) for x in v) + ']'
    elif t == TAG_BYTE_ARRAY:
        s = '[B;' + ','.join('%db' % x for x in v.arr.tolist()) + ']'
    elif t == TAG_INT_ARRAY:
        s = '[I;' + ','.join('%d' % x for x in v.arr.tolist()) + ']'
    else:
        s = '[L;' + ','.join('%dL' % x for x in v.arr.tolist()) + ']'
    if limit and len(s) > limit:
        s = s[:limit] + '...(%d chars)' % len(s)
    return s


# ---------------------------------------------------------------- files

def read_file(path):
    """A .nbt/.dat file (gzip, zlib or plain) -> (was_gzip, uncompressed bytes)."""
    data = open(path, 'rb').read()
    if data[:2] == b'\x1f\x8b':
        return True, gzip.decompress(data)
    return False, data


def load_file(path):
    return load(read_file(path)[1])


def write_gzip(path, name, v):
    """Reproducible gzip (no file name, mtime 0), like NbtIo.writeCompressed's content."""
    buf = io.BytesIO()
    with gzip.GzipFile(filename='', mode='wb', fileobj=buf, mtime=0, compresslevel=9) as g:
        g.write(dump(name, v))
    open(path, 'wb').write(buf.getvalue())
    return len(buf.getvalue())


# ---------------------------------------------------------------- region files

def region_chunk(path, cx, cz):
    """One chunk's uncompressed NBT bytes from an Anvil region file, or None when it is not there.
    cx, cz are absolute chunk coordinates.  Raises on a compression this reader does not know (4 = LZ4)."""
    with open(path, 'rb') as f:
        f.seek(4 * ((cx & 31) + (cz & 31) * 32))
        e = f.read(4)
        off = int.from_bytes(e[:3], 'big')
        if off == 0:
            return None
        f.seek(off * 4096)
        n = int.from_bytes(f.read(4), 'big')
        c = f.read(1)[0]
        raw = f.read(n - 1)
    if c & 0x80:
        raise ValueError('chunk %d %d is stored in an external .mcc file' % (cx, cz))
    if c == 2:
        return zlib.decompress(raw)
    if c == 1:
        return gzip.decompress(raw)
    if c == 3:
        return raw
    raise ValueError('chunk %d %d uses compression type %d' % (cx, cz, c))


def region_chunks(path):
    """Yield (local index 0..1023, uncompressed NBT bytes) for every chunk present in a region file."""
    with open(path, 'rb') as f:
        head = f.read(4096)
        for i in range(1024):
            off = int.from_bytes(head[4 * i:4 * i + 3], 'big')
            if off == 0:
                continue
            f.seek(off * 4096)
            n = int.from_bytes(f.read(4), 'big')
            c = f.read(1)[0]
            raw = f.read(n - 1)
            if c == 2:
                yield i, zlib.decompress(raw)
            elif c == 1:
                yield i, gzip.decompress(raw)
            elif c == 3:
                yield i, raw
            else:
                raise ValueError('chunk index %d uses compression type %d' % (i, c))


def section_indices(section):
    """A chunk section compound -> (palette List, numpy int32 [16][16][16] palette indexes, order [y][z][x]),
    or None when the section has no block_states.  1.16+ packing: entries never span two longs."""
    import numpy as np
    bs = section.get('block_states')
    if bs is None:
        return None
    pal = bs['palette']
    data = bs.get('data')
    if data is None:
        if len(pal) != 1:
            raise ValueError('section without data but with %d palette entries' % len(pal))
        return pal, np.zeros((16, 16, 16), np.int32)
    bits = max(4, (len(pal) - 1).bit_length())
    per = 64 // bits
    need = -(-4096 // per)
    if len(data) != need:
        raise ValueError('section data has %d longs, expected %d for %d bits' % (len(data), need, bits))
    w = np.frombuffer(data.raw, dtype='>u8').astype(np.uint64)
    mask = np.uint64((1 << bits) - 1)
    ids = np.stack([(w >> np.uint64(k * bits)) & mask for k in range(per)], 1).reshape(-1)[:4096].astype(np.int32)
    if int(ids.max()) >= len(pal):
        raise ValueError('section index %d outside its palette of %d' % (int(ids.max()), len(pal)))
    return pal, ids.reshape(16, 16, 16)


# ---------------------------------------------------------------- self test

def selftest(structure, region, want=20):
    ok = True
    gz, raw = read_file(structure)
    name, root = load(raw)
    again = dump(name, root)
    same = again == raw
    ok &= same
    print('structure %s: gzip=%s, %d bytes uncompressed, round trip byte-identical: %s' % (
        structure, gz, len(raw), same))
    n = good = total = 0
    kinds = {}
    for i, blob in region_chunks(region):
        name, root = load(blob)
        again = dump(name, root)
        n += 1
        total += len(blob)
        good += again == blob

        def walk(v):
            kinds[v.tag] = kinds.get(v.tag, 0) + 1
            if v.tag == TAG_COMPOUND:
                for x in v.values():
                    walk(x)
            elif v.tag == TAG_LIST:
                for x in v:
                    walk(x)
        walk(root)
        if want and n >= want:
            break
    ok &= n >= min(want, 20) and good == n
    print('region %s: %d chunk blobs (%d bytes), byte-identical after parse + re-serialize: %d of %d' % (
        region, n, total, good, n))
    print('tag kinds seen in those chunks: ' + ', '.join(
        '%s %d' % (TAG_NAMES[k], kinds[k]) for k in sorted(kinds)))
    # the modified UTF-8 path, which real files rarely exercise
    for s in ['', 'abc', 'caf\u00e9', '\x00nul', '\U0001F600 face', '\ud83d lone']:
        enc = mutf8_encode(s)
        if mutf8_decode(enc) != s:
            ok = False
            print('modified UTF-8 FAILED for %r' % s)
    print('RESULT: %s' % ('PASS' if ok else 'FAIL'))
    return ok


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'selftest':
        sys.exit(0 if selftest(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 20) else 1)
    print(__doc__)
