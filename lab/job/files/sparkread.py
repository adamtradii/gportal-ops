"""sparkread.py <file.sparkprofile> [ms per tick of the thread] : reads a profile that spark saved on THIS machine and gives sums only (method names and shares). Pure Python, no library.
Fields as in spark 1.10.124 (javap of SparkSamplerProtos): SamplerData threads=2; ThreadNode name=1 children=3 times=4 refs=5; StackTraceNode class=3 method=4 desc=7 times=8 refs=9"""
import collections, struct, sys
sys.setrecursionlimit(20000)


def varint(b, i):
    r = s = 0
    while True:
        c = b[i]; i += 1; r |= (c & 127) << s; s += 7
        if c < 128: return r, i


def fields(b):
    i, n = 0, len(b)
    while i < n:
        k, i = varint(b, i); f, w = k >> 3, k & 7
        if w == 0: v, i = varint(b, i)
        elif w == 1: v = b[i:i + 8]; i += 8
        elif w == 2: l, i = varint(b, i); v = b[i:i + l]; i += l
        elif w == 5: v = b[i:i + 4]; i += 4
        else: raise ValueError('wire type %d' % w)
        yield f, w, v


def doubles(w, v): return list(struct.unpack('<%dd' % (len(v) // 8), bytes(v)))


def refs(w, v):
    if w == 0: return [v]
    o, i = [], 0
    while i < len(v): r, i = varint(v, i); o.append(r)
    return o


class Node:
    __slots__ = ('name', 'time', 'kids', 'refs')
    def __init__(self, name, time, r): self.name, self.time, self.refs, self.kids = name, time, r, []


def stack(b):
    c = m = ''; t = 0.0; r = []
    for f, w, v in fields(b):
        if f == 3: c = bytes(v).decode()
        elif f == 4: m = bytes(v).decode()
        elif f == 8: t += sum(doubles(w, v))
        elif f == 9: r += refs(w, v)
    return Node((c + '.' + m) if c else m, t, r)


def load(path):
    """{thread name: root node}"""
    out = {}
    for f, w, v in fields(memoryview(open(path, 'rb').read())):
        if f != 2: continue
        name, t, r, arr = '', 0.0, [], []
        for g, x, q in fields(v):
            if g == 1: name = bytes(q).decode()
            elif g == 3: arr.append(stack(q))
            elif g == 4: t += sum(doubles(x, q))
            elif g == 5: r += refs(x, q)
        for n in arr: n.kids = [arr[i] for i in n.refs]
        root = Node(name, t, r); root.kids = [arr[i] for i in r]; out[name] = root
    return out


def short(n):
    p = n.rsplit('.', 2)
    return '.'.join(p[-2:]) if len(p) > 1 else n


def tree(node, scale, least, depth=0, maxd=60, out=None, chain=''):
    """calls from the top, everything above `least` (in ms per tick); single children are written in one line"""
    out = [] if out is None else out
    kids = sorted((k for k in node.kids), key=lambda k: -k.time)
    big = [k for k in kids if k.time * scale >= least]
    if chain == '' and depth: chain = short(node.name)
    if len(big) == 1 and big[0].time > 0.97 * node.time and depth < maxd: return tree(big[0], scale, least, depth, maxd, out, (chain + ' > ' if chain else '') + short(big[0].name))
    out.append('%s%7.2f  %s' % ('  ' * depth, node.time * scale, chain or node.name))
    if depth < maxd:
        for k in big: tree(k, scale, least, depth + 1, maxd, out, '')
    return out


def self_times(node, acc=None):
    acc = collections.Counter() if acc is None else acc
    st = [node]
    while st:
        n = st.pop(); acc[n.name] += n.time - sum(k.time for k in n.kids); st += n.kids
    return acc


def first(node, test, acc=None):
    """inclusive time of every method that passes the test, only the first one on each path (nothing counted twice)"""
    acc = collections.Counter() if acc is None else acc; st = [node]
    while st:
        n = st.pop(); k = test(n.name)
        if k: acc[k] += n.time
        else: st += n.kids
    return acc


def find(node, end):
    """inclusive time of a method (first on each path)"""
    return sum(first(node, lambda x: 'x' if x.endswith(end) else None).values())


if __name__ == '__main__':
    T = load(sys.argv[1]); per = float(sys.argv[2]) if len(sys.argv) > 2 else 100.0
    for n, r in sorted(T.items(), key=lambda q: -q[1].time)[:12]: print('%10.0f %s' % (r.time, n))
    r = T.get('Server thread') or max(T.values(), key=lambda q: q.time); print('\n'.join(tree(r, per / r.time, per * 0.004)))
