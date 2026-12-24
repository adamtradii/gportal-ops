"""What MineColonies needs from one building type, on one page: the compact-table row, the detail section and the
machine-checked rules. Sources: docs/minecolonies/R2-buildings.md and data/requirements.json.

  python3 facts.py <type> [<type> ...]      e.g. python3 facts.py cook baker     (residence = the citizen hut)
  python3 facts.py G6                       a general section of R2 (G1..G11)
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
R2 = os.path.join(HERE, '..', '..', 'docs', 'minecolonies', 'R2-buildings.md')
REQ = os.path.join(HERE, 'data', 'requirements.json')
ALIAS = {'citizen': 'residence', 'home': 'residence'}
HUT = {'residence': 'citizen'}


def section(lines, start_pred, level):
    """Lines from the first heading of this level matching start_pred to the next heading of the same or higher level."""
    out = []
    for i, line in enumerate(lines):
        if line.startswith('#' * level + ' ') and start_pred(line):
            for j in range(i, len(lines)):
                if j > i and re.match(r'#{1,%d} ' % level, lines[j]):
                    break
                out.append(lines[j])
            return ''.join(out)
    return ''


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    with open(R2, encoding='utf-8') as f:
        lines = f.readlines()
    with open(REQ, encoding='utf-8') as f:
        req = json.load(f)
    for raw in sys.argv[1:]:
        if re.match(r'^G\d+$', raw):
            print(section(lines, lambda l: re.search(r'### %s\b' % raw, l), 3) or 'no section %s' % raw)
            continue
        t = ALIAS.get(raw, raw)
        hut = HUT.get(t, t)
        print('=' * 110)
        print('%s  (hut block minecolonies:blockhut%s)' % (t, hut))
        row = [l for l in lines if l.startswith('| %s ' % t) or l.startswith('| %s |' % t) or '| `blockhut%s` |' % hut in l
               or l.startswith('| %s |' % hut)]
        if row:
            print('\nTABLE ROW (columns: type | hut | max level | registered blocks | tags | minimum):\n' + row[0].strip())
        detail = section(lines, lambda l: re.search(r'(?<![a-z])%s(?![a-z])' % re.escape(t), l), 4)
        print('\nDETAIL (R2):\n' + (detail or '(no section found)'))
        entry = None
        for key in ('minecolonies:blockhut%s' % hut, 'minecolonies:%s' % hut, 'minecolonies:block%s' % hut):
            entry = req.get(key) or entry
        print('MACHINE-CHECKED RULES (validate.py):')
        if entry:
            for r in entry['rules']:
                print('  %-5s %s' % (r['severity'].upper(), json.dumps({k: v for k, v in r.items() if k != 'severity'})))
            for n in entry.get('notes', []):
                print('  note  ' + n)
        else:
            print('  none (the structure decides nothing for this type)')


if __name__ == '__main__':
    main()
