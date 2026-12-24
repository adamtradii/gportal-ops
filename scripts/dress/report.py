#!/usr/bin/env python3
"""report.py <n>: report-<n>.md from facts.json (the driver) and checks.json (the looks at the world)"""
import json, os, sys, time
H = '/tmp/claude-0/s/964308353904/scratchpad/dress'; n = sys.argv[1]; R = '%s/runs/%s' % (H, n); F = json.load(open(R + '/facts.json')); C = json.load(open(R + '/checks.json')) if os.path.exists(R + '/checks.json') else []
A = list({c[0]: c for c in F.get('checks', []) + C}.values())
X = json.load(open(R + '/explained.json')) if os.path.exists(R + '/explained.json') else {}          # a failure that was looked into and is harmless: shown as information, with the reason
A = [[c[0], 'INFO', 'FAILED, LOOKED INTO: ' + X[c[0]] + ' (the check said: ' + c[2] + ')'] if c[1] == 'FAIL' and c[0] in X else c for c in A]
E = {k: t for k, t in F.get('events', [])}; o = ['# Dress rehearsal %s (%s UTC)' % (n, time.strftime('%F %H:%M', time.gmtime())), '', '%d checks: %d PASS, %d FAIL, %d for information.' % (len(A), sum(c[1] == 'PASS' for c in A), sum(c[1] == 'FAIL' for c in A), sum(c[1] == 'INFO' for c in A)), '']
if os.path.exists(R + '/notes.json'): F['notes'] = json.load(open(R + '/notes.json'))
if F.get('notes'): o += ['## Read this first'] + ['- ' + q for q in F['notes']] + ['']
o += ['## Files used'] + ['- %s: `%s` sha256 %s' % (k, v['file'], v['sha256']) for k, v in F.get('parts', {}).items()] + ['- world: `%s`' % F.get('world')]
if F.get('manifest'): o += ['- kit made from them with `base_kit.py add` on main: manifest sha256 `%s`. The kit that goes up must show the same number; then it is byte for byte what was rehearsed.' % F['manifest']]
o += ['', '## Times and load', '| step | seconds | longest tick | ticks over 250 ms | memory (java) | heap |', '|---|---|---|---|---|---|', '| uploads and checks (local disk) | %s | | | | |' % F.get('upload_s'), '| first start | %s | | | | |' % F.get('boot1_s')]
for k in ('terra', 'hill', 'colony'):
    f = F.get(k)
    if f: o.append('| `%s` | %s | %s ms | %s | %s MB | %s MB |' % (f['command'], f['seconds'], f['longest_tick_ms'], f['over_250_ms'], f['rss_max_mb'], f['heap_max_mb']))
if 'stop' in E and 'stopped' in E: o.append('| clean stop | %.0f | | | | |' % (E['stopped'] - E['stop']))
o += ['| second start | %s | | | | |' % F.get('boot2_s'), '', 'Colony after the restart: %s' % (F.get('colony_watch') or ['not watched yet'])[-1], '', '%s' % F.get('colony_tick', ''), '', '## Checks']
o += ['- **%s** %s: %s' % (c[1], c[0], c[2]) for c in sorted(A, key=lambda c: {'FAIL': 0, 'PASS': 1, 'INFO': 2}[c[1]])]
open('%s/report-%s.md' % (H, n), 'w').write('\n'.join(o) + '\n'); print('\n'.join(o)[:6000])
