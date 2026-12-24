"""Group files as the game does (last character of the name = level) and compare size, offset, anchor block and rotation inside each family.
usage: levels.py <pack folder>"""
import sys, glob, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags_dump import info
root = sys.argv[1].rstrip('/'); fam = collections.defaultdict(dict); single = []
for p in sorted(glob.glob(root+'/**/*.blueprint', recursive=True)):
    n, s, g, pal, st, off, te, tags = info(p); rel = os.path.relpath(p, root)[:-10]; i = g[off[1], off[2], off[0]]; an = pal[i].split(':')[1]
    leveled = an.startswith('blockhut') or an in ('decorationcontroller', 'blockstash')
    rec = (s, off, an, st[i].get('facing'), sorted(tags.get('groundlevel', [])))
    if leveled and rel[-1].isdigit(): fam[rel[:-1]][int(rel[-1])] = rec
    else: single.append((rel, rec))
bad = 0; cnt = collections.Counter(); part = []
for k, v in sorted(fam.items()):
    r = set(map(repr, v.values())); cnt[len(v)] += 1
    if sorted(v) != list(range(1, len(v)+1)): bad += 1; print('GAP in levels', k, sorted(v))
    if len(r) != 1:
        bad += 1; print('DIFFERENT', k)
        for l, x in sorted(v.items()): print('   ', l, x)
    if len(v) != 5: part.append((k, len(v), v[1][2]))
print(len(fam), 'families, levels per family', dict(cnt), ',', bad, 'with a problem')
print('not 5 levels:', part)
print(len(single), 'single files:')
for q in single: print('   ', q)
