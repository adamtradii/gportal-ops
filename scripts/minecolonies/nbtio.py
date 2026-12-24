"""Minimal typed NBT reader/writer (Java edition, big endian). No dependencies.

Values keep their tag type: Byte/Short/Int/Long/Float/Double wrap numbers, String is str,
Compound is dict (insertion ordered), List carries .tagtype, ByteArray/IntArray/LongArray are typed lists.
"""
import gzip
import io
import struct

TAG_END, TAG_BYTE, TAG_SHORT, TAG_INT, TAG_LONG, TAG_FLOAT, TAG_DOUBLE = 0, 1, 2, 3, 4, 5, 6
TAG_BYTE_ARRAY, TAG_STRING, TAG_LIST, TAG_COMPOUND, TAG_INT_ARRAY, TAG_LONG_ARRAY = 7, 8, 9, 10, 11, 12


class Byte(int):
    tag = TAG_BYTE


class Short(int):
    tag = TAG_SHORT


class Int(int):
    tag = TAG_INT


class Long(int):
    tag = TAG_LONG


class Float(float):
    tag = TAG_FLOAT


class Double(float):
    tag = TAG_DOUBLE


class ByteArray(list):
    tag = TAG_BYTE_ARRAY


class IntArray(list):
    tag = TAG_INT_ARRAY


class LongArray(list):
    tag = TAG_LONG_ARRAY


class String(str):
    tag = TAG_STRING


class Compound(dict):
    tag = TAG_COMPOUND


class List(list):
    tag = TAG_LIST

    def __init__(self, items=(), tagtype=None):
        super().__init__(items)
        if tagtype is None:
            tagtype = tag_of(self[0]) if len(self) else TAG_END
        self.tagtype = tagtype


def tag_of(v):
    if isinstance(v, bool):
        return TAG_BYTE
    t = getattr(v, 'tag', None)
    if t is not None:
        return t
    if isinstance(v, str):
        return TAG_STRING
    if isinstance(v, dict):
        return TAG_COMPOUND
    raise TypeError('untyped value %r (wrap ints/floats in Byte/Short/Int/...)' % (v,))


def _mutf8_encode(s):
    out = bytearray()
    for ch in s:
        c = ord(ch)
        if c == 0:
            out += b'\xc0\x80'
        elif c < 0x80:
            out.append(c)
        elif c < 0x800:
            out += bytes((0xC0 | (c >> 6), 0x80 | (c & 0x3F)))
        elif c < 0x10000:
            out += bytes((0xE0 | (c >> 12), 0x80 | ((c >> 6) & 0x3F), 0x80 | (c & 0x3F)))
        else:
            c -= 0x10000
            for u in (0xD800 | (c >> 10), 0xDC00 | (c & 0x3FF)):
                out += bytes((0xE0 | (u >> 12), 0x80 | ((u >> 6) & 0x3F), 0x80 | (u & 0x3F)))
    return bytes(out)


def _mutf8_decode(b):
    try:
        s = b.decode('utf-8')
        if '\x00' not in s:
            return s
    except UnicodeDecodeError:
        pass
    out, i, n = [], 0, len(b)
    while i < n:
        c = b[i]
        if c < 0x80:
            out.append(c); i += 1
        elif c >> 5 == 0b110:
            out.append(((c & 0x1F) << 6) | (b[i + 1] & 0x3F)); i += 2
        else:
            out.append(((c & 0x0F) << 12) | ((b[i + 1] & 0x3F) << 6) | (b[i + 2] & 0x3F)); i += 3
    res, i = [], 0
    while i < len(out):
        u = out[i]
        if 0xD800 <= u < 0xDC00 and i + 1 < len(out) and 0xDC00 <= out[i + 1] < 0xE000:
            res.append(chr(0x10000 + ((u - 0xD800) << 10) + (out[i + 1] - 0xDC00))); i += 2
        else:
            res.append(chr(u)); i += 1
    return ''.join(res)


class _R:
    def __init__(self, data):
        self.b = data
        self.i = 0

    def take(self, n):
        v = self.b[self.i:self.i + n]
        if len(v) != n:
            raise EOFError('truncated NBT')
        self.i += n
        return v

    def u(self, fmt, n):
        return struct.unpack(fmt, self.take(n))[0]

    def string(self):
        return String(_mutf8_decode(self.take(self.u('>H', 2))))

    def payload(self, t):
        if t == TAG_BYTE:
            return Byte(self.u('>b', 1))
        if t == TAG_SHORT:
            return Short(self.u('>h', 2))
        if t == TAG_INT:
            return Int(self.u('>i', 4))
        if t == TAG_LONG:
            return Long(self.u('>q', 8))
        if t == TAG_FLOAT:
            return Float(self.u('>f', 4))
        if t == TAG_DOUBLE:
            return Double(self.u('>d', 8))
        if t == TAG_BYTE_ARRAY:
            n = self.u('>i', 4)
            return ByteArray(struct.unpack('>%db' % n, self.take(n)))
        if t == TAG_STRING:
            return self.string()
        if t == TAG_LIST:
            et = self.u('>b', 1)
            n = self.u('>i', 4)
            return List([self.payload(et) for _ in range(n)], et)
        if t == TAG_COMPOUND:
            c = Compound()
            while True:
                et = self.u('>b', 1)
                if et == TAG_END:
                    return c
                name = self.string()
                c[str(name)] = self.payload(et)
        if t == TAG_INT_ARRAY:
            n = self.u('>i', 4)
            return IntArray(struct.unpack('>%di' % n, self.take(4 * n)))
        if t == TAG_LONG_ARRAY:
            n = self.u('>i', 4)
            return LongArray(struct.unpack('>%dq' % n, self.take(8 * n)))
        raise ValueError('bad tag type %d at %d' % (t, self.i))


def loads(data):
    """bytes (gzip or raw) -> (root name, Compound)."""
    if data[:2] == b'\x1f\x8b':
        data = gzip.decompress(data)
    r = _R(data)
    t = r.u('>b', 1)
    if t != TAG_COMPOUND:
        raise ValueError('root is not a compound')
    name = r.string()
    root = r.payload(TAG_COMPOUND)
    if r.i != len(data):
        raise ValueError('%d trailing bytes' % (len(data) - r.i))
    return str(name), root


def load(path):
    with open(path, 'rb') as f:
        return loads(f.read())[1]


def _w(out, t, v):
    if t == TAG_BYTE:
        out.write(struct.pack('>b', int(v)))
    elif t == TAG_SHORT:
        out.write(struct.pack('>h', int(v)))
    elif t == TAG_INT:
        out.write(struct.pack('>i', int(v)))
    elif t == TAG_LONG:
        out.write(struct.pack('>q', int(v)))
    elif t == TAG_FLOAT:
        out.write(struct.pack('>f', float(v)))
    elif t == TAG_DOUBLE:
        out.write(struct.pack('>d', float(v)))
    elif t == TAG_BYTE_ARRAY:
        out.write(struct.pack('>i', len(v)))
        out.write(struct.pack('>%db' % len(v), *v))
    elif t == TAG_STRING:
        b = _mutf8_encode(str(v))
        out.write(struct.pack('>H', len(b)))
        out.write(b)
    elif t == TAG_LIST:
        et = getattr(v, 'tagtype', None)
        if et is None:
            et = tag_of(v[0]) if len(v) else TAG_END
        if len(v) and et == TAG_END:
            et = tag_of(v[0])
        out.write(struct.pack('>bi', et, len(v)))
        for e in v:
            if tag_of(e) != et:
                raise TypeError('mixed list: %r in list of %d' % (e, et))
            _w(out, et, e)
    elif t == TAG_COMPOUND:
        for k, e in v.items():
            et = tag_of(e)
            out.write(struct.pack('>b', et))
            _w(out, TAG_STRING, k)
            _w(out, et, e)
        out.write(b'\x00')
    elif t == TAG_INT_ARRAY:
        out.write(struct.pack('>i', len(v)))
        out.write(struct.pack('>%di' % len(v), *v))
    elif t == TAG_LONG_ARRAY:
        out.write(struct.pack('>i', len(v)))
        out.write(struct.pack('>%dq' % len(v), *v))
    else:
        raise ValueError('bad tag %r' % t)


def dumps(root, name='', compress=True, mtime=0):
    out = io.BytesIO()
    out.write(struct.pack('>b', TAG_COMPOUND))
    _w(out, TAG_STRING, name)
    _w(out, TAG_COMPOUND, root)
    raw = out.getvalue()
    if not compress:
        return raw
    buf = io.BytesIO()
    with gzip.GzipFile(fileobj=buf, mode='wb', mtime=mtime, filename='') as g:
        g.write(raw)
    return buf.getvalue()


def dump(root, path, name='', compress=True):
    with open(path, 'wb') as f:
        f.write(dumps(root, name, compress))


def describe(v, depth=0, maxdepth=3, maxitems=6):
    """Short structural description for inspection."""
    pad = '  ' * depth
    t = tag_of(v)
    if t == TAG_COMPOUND:
        lines = []
        for k, e in v.items():
            et = tag_of(e)
            if et in (TAG_COMPOUND, TAG_LIST) and depth < maxdepth:
                head = '%s%s: %s' % (pad, k, 'Compound(%d)' % len(e) if et == TAG_COMPOUND else 'List[%d] x%d' % (e.tagtype, len(e)))
                lines.append(head)
                if et == TAG_COMPOUND:
                    lines.append(describe(e, depth + 1, maxdepth, maxitems))
                else:
                    for x in list(e)[:maxitems]:
                        if tag_of(x) == TAG_COMPOUND:
                            lines.append(describe(x, depth + 1, maxdepth, maxitems) + '\n' + pad + '  --')
                        else:
                            lines.append('%s  %r' % (pad, x))
            elif et in (TAG_BYTE_ARRAY, TAG_INT_ARRAY, TAG_LONG_ARRAY):
                lines.append('%s%s: array(tag %d) len %d %r' % (pad, k, et, len(e), list(e)[:8]))
            else:
                lines.append('%s%s: (%d) %r' % (pad, k, et, e if et != TAG_COMPOUND else '{...}'))
        return '\n'.join(l for l in lines if l)
    return pad + repr(v)
