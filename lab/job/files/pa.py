"""pa.py: reads the power station in a running test server; world coordinates. s = farm.srv (cmd, ask, wait, size, text)"""
import collections, json, os, re, time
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
        if q: return float(q.group(1)) if '.' in q.group(1) or 'e' in q.group(1).lower() or (q.group(2) and q.group(2) in 'fdFD') else int(q.group(1))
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
class Look:
    def __init__(L, path):
        j = json.load(open(path)); x0, y0, z0, x1, y1, z1 = map(int, j['box'].split()); L.B = {}; L.T = {}; L.R = {}; i = 0; pal = j['palette']
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for x in range(x0, x1 + 1): L.B[x, y, z] = pal[j['blocks'][i]]; i += 1
        for t in j['te']:
            p = tuple(map(int, t['at'].split())); L.R[p] = t['nbt']
            try: L.T[p] = snbt(t['nbt'])
            except Exception as e: L.T[p] = {'?': str(e)}
    def name(L, p): return L.B.get(p, '?').split('[')[0]
    def prop(L, p, k): m = re.search(r'[\[,]%s=([^,\]]+)' % k, L.B.get(p, '')); return m.group(1) if m else None
    def joule(L, p):
        e = L.T.get(p, {}).get('energy_containers') or [{}]; return sum(float(q.get('stored', 0)) for q in e)
    def items(L, p):
        out = collections.Counter()
        def walk(v):
            if isinstance(v, dict):
                if isinstance(v.get('id'), str) and ('count' in v or 'Count' in v): out[v['id']] += v.get('count', v.get('Count', 1)); return
                for k, q in v.items():
                    if k not in ('components', 'component_upgrade', 'Upgrades'): walk(q)
            elif isinstance(v, list): [walk(q) for q in v]
        walk({k: v for k, v in L.T.get(p, {}).items() if k != 'id'}); return out
    def amounts(L, p):
        """[(liquid or gas, mB)]"""
        out = []
        def walk(v):
            if isinstance(v, dict):
                if isinstance(v.get('id'), str) and 'amount' in v: out.append((v['id'], v['amount'])); return
                [walk(q) for q in v.values()]
            elif isinstance(v, list): [walk(q) for q in v]
        walk({k: v for k, v in L.T.get(p, {}).items() if k != 'id'}); return out
def look(s, path, a, b):
    if os.path.exists(path): os.remove(path)
    l = s.ask('execute in minecraft:overworld run lab dump %d %d %d %d %d %d %s' % (*a, *b, path), r'LAB dump|LAB command failed|Unknown', 120)
    if not l or 'LAB dump' not in l: raise RuntimeError('dump: %s' % l)
    return Look(path)
def ents(s, path, a, b):
    s.ask('dress ents %d %d %d %d %d %d %s' % (*a, b[0] + 1, b[1] + 1, b[2] + 1, path), r'DRESS ents|DRESS .*failed', 60); out = []
    for q in open(path).read().split('\n'):
        w = q.split('\t')
        if len(w) > 5: out.append((w[0], (float(w[1]), float(w[2]), float(w[3])), w[-1]))
    return out
def gametime(s): return int(re.search(r'The time is (\d+)', s.ask('time query gametime', r'The time is \d+', 30)).group(1))
def sprint(s, n, limit=900): m = s.size(); s.cmd('tick sprint %d' % n); return s.wait(r'[Ss]print completed|not sprinting|Unknown', limit, m)
def ticks(s):
    q = re.search(r'ticks (\d+) in ([\d.]+) s, mean ([\d.]+) ms, max ([\d.]+) ms, over 50 ms (\d+), over 250 ms (\d+)', s.ask('lab tick', r'LAB ticks', 90) or '')
    return dict(ticks=int(q[1]), mean=float(q[3]), max=float(q[4]), over50=int(q[5]), over250=int(q[6])) if q else {}
