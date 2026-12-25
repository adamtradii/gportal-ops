"""fa.py: reads the factory in a running test server (works with my small lab and with the farm: `s` has cmd, ask, wait, size, text). Plan coordinates everywhere.
dump of colonylab = every cell with block state and block data; ents of dresslab = every entity."""
import json, os, re, time, collections
_C = tuple(int(v) for v in os.environ.get('CORNER', '-1257,42,4920').split(',')); OFF = (_C[0] + 7, _C[1] + 1, _C[2] + 12); LO = (-7, -1, -12); HI = (61, 24, 12)
W = lambda p: (p[0] + OFF[0], p[1] + OFF[1], p[2] + OFF[2])
P = lambda w: (w[0] - OFF[0], w[1] - OFF[1], w[2] - OFF[2])

# ---------------------------------------------------------------- SNBT
TOK = re.compile(r'\s*(?:([{}\[\],:;])|"((?:[^"\\]|\\.)*)"|\'((?:[^\'\\]|\\.)*)\'|([^\s{}\[\],:;"\']+))')
def snbt(t):
    toks = []; i = 0
    while i < len(t):
        m = TOK.match(t, i)
        if not m: break
        i = m.end()
        if m.group(1): toks.append(('p', m.group(1)))
        elif m.group(2) is not None: toks.append(('s', re.sub(r'\\(.)', r'\1', m.group(2))))
        elif m.group(3) is not None: toks.append(('s', re.sub(r'\\(.)', r'\1', m.group(3))))
        else: toks.append(('w', m.group(4)))
    k = [0]
    def num(w):
        q = re.fullmatch(r'([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)([bslfdBSLFD]?)', w)
        if q: return float(q.group(1)) if '.' in q.group(1) or 'e' in q.group(1).lower() or q.group(2) in 'fdFD' and q.group(2) else int(q.group(1))
        return {'true': 1, 'false': 0}.get(w, w)
    def val():
        a, b = toks[k[0]]; k[0] += 1
        if a == 's': return b
        if a == 'w': return num(b)
        if b == '{':
            o = {}
            while toks[k[0]] != ('p', '}'):
                key = toks[k[0]][1]; k[0] += 2; o[key] = val()
                if toks[k[0]] == ('p', ','): k[0] += 1
            k[0] += 1; return o
        if b == '[':
            o = []
            if k[0] + 1 < len(toks) and toks[k[0]][0] == 'w' and toks[k[0] + 1] == ('p', ';'): k[0] += 2
            while toks[k[0]] != ('p', ']'):
                o.append(val())
                if toks[k[0]] == ('p', ','): k[0] += 1
            k[0] += 1; return o
        raise ValueError((a, b, k[0]))
    return val()

# ---------------------------------------------------------------- one look at everything
class Look:
    def __init__(self, path):
        j = json.load(open(path)); x0, y0, z0, x1, y1, z1 = map(int, j['box'].split()); self.B = {}; self.T = {}; i = 0; pal = j['palette']
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1): self.B[P((x, y, z))] = pal[j['blocks'][i]]; i += 1
        for t in j['te']:
            p = P(tuple(map(int, t['at'].split())))
            try: self.T[p] = snbt(t['nbt'])
            except Exception as e: self.T[p] = {'?': str(e), 'raw': t['nbt'][:300]}
    def name(s, p): return s.B.get(p, '?').split('[')[0]
    def prop(s, p, k):
        m = re.search(r'[\[,]%s=([^,\]]+)' % k, s.B.get(p, '')); return m.group(1) if m else None
    def speed(s, p): return s.T.get(p, {}).get('Speed', 0)
    def items(s, p):
        """{item: count} of anything that holds items"""
        out = collections.Counter()
        def walk(v):
            if isinstance(v, dict):
                if 'id' in v and ('count' in v or 'Count' in v) and isinstance(v['id'], str): out[v['id']] += v.get('count', v.get('Count', 1)); return
                for k, q in v.items():
                    if k not in ('Filter', 'ForgeCaps', 'neoforge:attachments', 'components'): walk(q)
            elif isinstance(v, list):
                for q in v: walk(q)
        t = {k: v for k, v in s.T.get(p, {}).items() if k != 'id'}; walk(t); return out
    def fluid(s, p):
        """[(fluid, mB)]"""
        out = []
        def walk(v):
            if isinstance(v, dict):
                if 'id' in v and 'amount' in v: out.append((v['id'], v['amount'])); return
                for k, q in v.items():
                    if k != 'Filter': walk(q)
            elif isinstance(v, list):
                for q in v: walk(q)
        walk({k: v for k, v in s.T.get(p, {}).items() if k != 'id'}); return out
    def networks(s):
        n = {}
        for p, t in s.T.items():
            w = t.get('Network')
            if isinstance(w, dict): n.setdefault(w.get('Id'), []).append((p, t.get('Speed', 0), w.get('AddedStress', 0), w.get('AddedCapacity', 0), w.get('Stress', 0), w.get('Capacity', 0), w.get('Size', 0)))
        return n

def look(s, path, lo=LO, hi=HI):
    a, b = W(lo), W(hi)
    if os.path.exists(path): os.remove(path)
    l = s.ask('lab dump %d %d %d %d %d %d %s' % (*a, *b, path), r'LAB dump|LAB command failed|Unknown', 90)
    if not l or 'LAB dump' not in l: raise RuntimeError('dump: %s' % l)
    return Look(path)
def ents(s, path, lo=LO, hi=HI, pad=2):
    a, b = W(lo), W(hi)
    l = s.ask('dress ents %d %d %d %d %d %d %s' % (a[0] - pad, a[1] - pad, a[2] - pad, b[0] + 1 + pad, b[1] + 1 + pad, b[2] + 1 + pad, path), r'DRESS ents|DRESS .*failed', 60); out = []
    for q in open(path).read().split('\n'):
        w = q.split('\t')
        if len(w) > 5: out.append((w[0], (float(w[1]) - OFF[0], float(w[2]) - OFF[1], float(w[3]) - OFF[2]), w[-1]))
    return out
def gametime(s):
    l = s.ask('time query gametime', r'The time is \d+', 20); return int(re.search(r'The time is (\d+)', l).group(1))
def sprint(s, n, limit=600):
    m = s.size(); s.cmd('tick sprint %d' % n); l = s.wait(r'[Ss]print completed|not sprinting|Unknown', limit, m); return l
def ticks(s):
    q = re.search(r'ticks (\d+) in ([\d.]+) s, mean ([\d.]+) ms, max ([\d.]+) ms, over 50 ms (\d+), over 250 ms (\d+)', s.ask('lab tick', r'LAB ticks', 90) or '')
    return dict(ticks=int(q[1]), seconds=float(q[2]), mean=float(q[3]), max=float(q[4]), over50=int(q[5]), over250=int(q[6])) if q else {}
