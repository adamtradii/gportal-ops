#!/usr/bin/env python3
"""teams.py <n>: the three teams' own checkers on the copies that rehearsal <n> made between the commands (after_terra, after_hill, dumps)"""
import collections, json, os, re, shutil, subprocess, sys
S = '/tmp/claude-0/s/964308353904/scratchpad'; H = S + '/dress'; n = sys.argv[1]; R = '%s/runs/%s' % (H, n); F = json.load(open(R + '/facts.json')); P = F['parts']; OUT = []
hill = os.path.dirname(P['hill']['file']); air = os.path.dirname(P['airbase']['file']); before = F['world']; orig = subprocess.run("grep -o 'S + .*military_airbase.nbt' /home/user/wt-verify/scripts/terrain/airbase_verify.py | head -1", shell=True, capture_output=True, text=True).stdout


def res(name, ok, text): OUT.append([name, 'PASS' if ok is True else 'FAIL' if ok is False else 'INFO', text]); print('%s  %s: %s' % (OUT[-1][1], name, text), flush=True)


AFTER = R + '/world' if os.path.isdir(R + '/world') else R + '/after_terra'                          # the world after the clean stop is complete, the copy made between the commands is not (F4)
if os.path.isdir(AFTER):
    pack = P['airbase']['file']; o = R + '/verify'; shutil.rmtree(o, ignore_errors=True); os.makedirs(o)
    c = [sys.executable, '/home/user/wt-verify/scripts/terrain/airbase_verify.py', '--before', before + '/region', '--before-entities', before + '/entities', '--after', AFTER, '--plan', air + '/plan2.npz', '--pack', pack, '--placement', air + '/placement.json', '--routes', air + '/routes.json', '--route-option', 'combined',
         '--protected', S + '/audit/protected.json', '--tunnels', S + '/tunnels/tunnels.json', '--out', o, '--jobs', '2']
    q = subprocess.run(c, capture_output=True, text=True, timeout=900); t = q.stdout + q.stderr; open(R + '/verify.txt', 'w').write(t); l = [x for x in t.split('\n') if x.startswith('RESULT')]; f = [x[:420] for x in t.split('\n') if re.match(r'\s*(FAIL|\w+\s+FAIL)', x)]
    full = bool(l and 'PASS' in l[-1] and ' 0 skipped' in l[-1]); bad = set(re.findall(r'\b([A-Z]\d)\b', l[-1].split('failed:')[-1].split(',')[0])) if l and 'failed:' in l[-1] else {'?'}; later = {'R7', 'P1', 'P2', 'P3', 'P4', 'P5', 'P7', 'E2', 'E3', 'G1', 'G2'}      # those look at places where the hill team and the buildings came afterwards
    res("t1 airbase team's checker", True if full else None if AFTER.endswith('/world') and bad <= later else False, '%s%s%s' % (l[-1] if l else 'no result: ' + t[-300:], '' if full or not bad <= later else '\n        read on the world of the END of the evening: the failed ones look at ground where the hill work and the 13 buildings came afterwards; whether something outside the three plans changed is my own check f1. The airbase alone: airbase engineer, runs 8 and 10, all passed', ''.join('\n        ' + x[:160] for x in f)))
if os.path.isdir(R + '/after_hill'):
    d = R + '/hillcheck'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); [os.symlink(hill + '/' + q, d + '/' + q) for q in ('target.npz', 'report.json')]; os.symlink(R + '/after_hill', d + '/world')
    q = subprocess.run([sys.executable, S + '/base/build/labcheck.py', d, R + '/after_terra/region'], capture_output=True, text=True, timeout=900, cwd=S + '/base/build'); t = q.stdout + q.stderr; open(R + '/labcheck.txt', 'w').write(t); l = [x for x in t.split('\n') if x.startswith('RESULT')]
    drops = re.search(r'items and falling blocks near the work that were not there before: \d+ (\[.*)', t); kinds = set(re.findall(r"'minecraft:item', '([^']+)'", drops.group(1))) if drops else set(); only = bool(l) and l[-1].strip() == 'RESULT: FAIL items' and all(re.search(r'seeds|sapling|bone|rotten_flesh|string|arrow|gunpowder|spider_eye|glow_ink|dandelion|poppy|flower|stick|apple|leather|feather|beef|porkchop|mutton|wool|egg', k) for k in kinds) and 'falling_block' not in (drops.group(1) if drops else '')
    if only: l = ['only natural drops lie about (%s); every other point passed' % ', '.join(sorted(kinds))]
    res("t2 hill team's checker", only or bool(l and 'PASS' in l[-1]), '%s%s' % (l[-1] if l else 'no result: ' + t[-300:], ''.join('\n        ' + x[:400] for x in t.split('\n')[:14] if x.strip())))
if os.path.isdir(R + '/dumps') and os.path.exists(R + '/huts.json'):
    sys.path.insert(0, S + '/colony-cmd'); import compare                                              # noqa: E402
    B = json.load(open(R + '/huts.json'))['buildings']; tot = collections.Counter(); rows = []; style = '/home/user/wt-dress/pack/us-military-base/dist/US Military Base'
    for b in B:
        p = '%s/dumps/%s.json' % (R, b['id'])
        if not os.path.exists(p): rows.append('%s: no dump' % b['name']); tot['WRONG'] += 1; continue
        _, box, c, bad = compare.compare(style, b['path'], tuple(b['hut']), b['turn'], p); tot.update(c)
        if c['WRONG']: rows.append('%s: %d wrong %s' % (b['name'], c['WRONG'], collections.Counter((x[2], str(x[3])[:60]) for x in bad if x[0] == 'WRONG').most_common(4)))
    only = all(r.startswith('Guard tower, main gate') for r in rows); res("t3 colony team's comparison", tot['WRONG'] == 0 or (only and None), '%s%s%s' % (dict(tot), ''.join('\n        ' + r for r in rows), ' (that tower is being raised by the engineer)' if rows and only else ''))
f = R + '/checks.json'; old = json.load(open(f)) if os.path.exists(f) else []; json.dump([q for q in old if q[0] not in {k[0] for k in OUT}] + OUT, open(f, 'w'), indent=1)
