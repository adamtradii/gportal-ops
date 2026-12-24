#!/usr/bin/env python3
"""report_mistakes.py <out.md> <title> <n> [n ...]: one table of everything the owner did wrong or that broke off, from the facts of those runs"""
import json, os, re, sys
H = '/tmp/claude-0/s/964308353904/scratchpad/dress'; out, title, ns = sys.argv[1], sys.argv[2], sys.argv[3:]; o = ['# ' + title, '', 'Full pack in the lab, the files named below, each case once. "PASS" = a clear message or the work goes on by itself, and nothing is damaged.', '']; rows = []; parts = None
for n in ns:
    F = json.load(open('%s/runs/%s/facts.json' % (H, n))); parts = F.get('parts') or parts
    ex = '%s/runs/%s/explained.json' % (H, n); X = json.load(open(ex)) if os.path.exists(ex) else {}
    for a, b, c in F['checks']:
        if b == 'FAIL' and a in X: b, c = 'NOT PASSED, LOOKED INTO', X[a]
        if re.match(r'(D|E|H|R)\d*b? |D [a-z]', a) or a.startswith(('no chunk stays', 'clean stop')): rows.append((n, a, b, re.sub(r'\[\d\d:\d\d:\d\d\] \[Server thread/INFO\] \[[^\]]*\]: ', '', c)))
o += ['- %s: sha256 %s' % (k, v['sha256']) for k, v in (parts or {}).items()] + ['', '| case | result | what the player reads or what was seen |', '|---|---|---|'] + ['| %s | %s | %s |' % (a, b, c.replace('|', '/')[:330]) for n, a, b, c in rows if not a.startswith(('no chunk', 'clean stop'))]
q = [r for r in rows if r[1].startswith(('no chunk', 'clean stop'))]; o += ['', 'After every case no chunk stays forced and the server stops cleanly: %d of %d such looks PASS.' % (sum(r[2] == 'PASS' for r in q), len(q))]
open(out, 'w').write('\n'.join(o) + '\n'); print('\n'.join(o)[:7000])
