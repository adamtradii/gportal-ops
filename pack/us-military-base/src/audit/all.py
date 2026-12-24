"""Run every file check on a built pack and print one PASS or FAIL line each. usage: python3 -I all.py [pack folder]"""
import subprocess, sys, os, glob
A = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, A)
sys.path.insert(0, os.path.dirname(A))
from tags_dump import info
from paths import OUT
from engine import STATES
O = (sys.argv[1] if len(sys.argv) > 1 else OUT).rstrip('/')
def run(s, *a):
    r = subprocess.run([sys.executable, '-I', f'{A}/{s}.py', *a], capture_output=True, text=True)
    return r.stdout.splitlines() if not r.returncode else ['SCRIPT ERROR '+r.stderr[-300:]]
def say(ok, name, detail=''): print('PASS' if ok else 'FAIL', name, detail)
q = run('roundtrip', O, '0', '-ours'); say(' 0 files with a problem' in q[0], 'read, unpack and re-encode as the mod does', q[0]); [print('    ', l.strip()) for l in q[1:] if 'NOTE' not in l]
q = run('levels', O); i = next((k for k, l in enumerate(q) if 'families' in l), 0); say(' 0 with a problem' in q[i], 'levels of a hut keep size, offset, hut spot and facing', q[i]); [print('    ', l) for l in q[:i]]
q = set()
bad = []
for p in sorted(glob.glob(O+'/**/*.blueprint', recursive=True)):
    n, s, g, pal, st, off, te, tags = info(p)
    for a, b in zip(pal, st): q |= {f'{a} {k}={v}' for k, v in (b or {'': ''}).items() if a not in STATES or k in STATES[a] and v not in map(str, STATES[a][k])}
    for (x, y, z), t in te.items():
        if 'type' in t:
            b = pal[g[y, z, x]].split(':')[1].replace('blockhut', ''); w = 'minecolonies:'+{'citizen': 'residence', 'blockstash': 'stash'}.get(b, b)
            if t['type'][1] != w: bad.append(f"{os.path.relpath(p, O)} {t['type'][1]} wants {w}")
say(not q, 'block names and states known to the game and the mods'); [print('    ', l) for l in sorted(q)[:20]]
say(not bad, 'building ids in hut data'); [print('    ', l) for l in bad[:12]]
q = run('rack_upgrade', O); say(len(q) == 1 and 'racks' in q[0], 'racks stay whole through all upgrades', q[0]); [print('    ', l[:200]) for l in q[1:]]
q = [l for l in run('towers', O) if 'tower at' in l or 'ERROR' in l]; b = [l for l in q if not l.rstrip().endswith('[]')]; say(q and not b, 'barracks towers line up with the barracks', f'{len(q)} placements'); [print('    ', l[:200]) for l in b]
q = [l for l in run('special', O)[1:] if 'lowest layer' not in l and 'single racks' not in l]; say(not q, 'no unsupported sand or gravel, no open water'); [print('    ', l[:200]) for l in q]
