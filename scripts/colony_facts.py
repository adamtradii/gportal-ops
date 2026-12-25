#!/usr/bin/env python3
"""What the MineColonies colony on the server looks like, in facts without names.

Why: this repository is public, and the colony file holds the names and ids of the players and of everybody who lives
there. So the file is read on the runner, only the facts below are printed, and the copy is deleted. Nothing is written
to the server, nothing is kept.

  colony_facts.py --fetch   download the colony file over FTP into the runner's temp folder, print the report, delete it
  colony_facts.py FILE      the same report for a file on this machine

Printed: buildings (kind, place, level, stands or not, how many people belong to it, hired by hand or not), number of
people, children, jobs and beds, how full they are, open work orders, research, running events, graves, switches of the
headquarters. NEVER printed: names of any kind, ids of players, free texts (a name that somebody typed is only said to be
there). Every word goes through word(): lower-case identifiers of the game pass, all else is shown as (hidden).
Tests: python3 scripts/test_colony_facts.py
"""
import collections
import gzip
import os
import re
import shutil
import struct
import sys
import tempfile

PATH = 'world4/data/minecolonies_colony_manager.dat'
OURS = 'US Military Base'
WORD = re.compile(r'[a-z0-9_]+(?:[:./-][a-z0-9_]+)*')
ORDER_KEYS = ('type', 'workOrderType', 'path', 'structurePath', 'currentLevel', 'targetLevel', 'location', 'claimedBy', 'cleared',
              'requested', 'stage', 'priority', 'iteration')


def parse(data):
    """An NBT file (gzip or plain) -> dicts, lists, numbers, text."""
    if data[:2] == b'\x1f\x8b':
        data = gzip.decompress(data)
    at = 0

    def num(f):
        nonlocal at
        v = struct.unpack_from('>' + f, data, at)[0]
        at += struct.calcsize('>' + f)
        return v

    def text():
        nonlocal at
        n = num('H')
        at += n
        return data[at - n:at].decode('utf-8', 'replace')

    def value(t):
        nonlocal at
        if t in (1, 2, 3, 4, 5, 6):
            return num('_bhiqfd'[t])
        if t == 7:
            n = num('i')
            at += n
            return data[at - n:at]
        if t == 8:
            return text()
        if t == 9:
            k, n = num('b'), num('i')
            return [value(k) for _ in range(n)]
        if t == 10:
            d = {}
            while True:
                k = num('b')
                if k == 0:
                    return d
                name = text()
                d[name] = value(k)
        if t in (11, 12):
            return [num('iq'[t - 11]) for _ in range(num('i'))]
        raise ValueError('not an NBT file (tag %d at %d)' % (t, at))
    k = num('b')
    text()
    if k != 10:
        raise ValueError('not an NBT file')
    return value(k)


def word(v):
    v = str(v)
    return v if len(v) <= 90 and WORD.fullmatch(v) else '(hidden)'


def place(p):
    if isinstance(p, dict) and {'x', 'y', 'z'} <= set(p):
        return '%d %d %d' % (p['x'], p['y'], p['z'])
    if isinstance(p, list) and len(p) == 3 and all(isinstance(v, int) for v in p):
        return '%d %d %d' % tuple(p)
    return '?'


def value_of(v):
    if isinstance(v, (int, float)):
        return '%g' % v
    if isinstance(v, str):
        return word(v)
    if isinstance(v, dict) and {'x', 'y', 'z'} <= set(v):
        return place(v)
    return '%s of %d' % (type(v).__name__, len(v))


def people_of(building):
    """(how many belong to it, the modes of hiring) over all its modules."""
    n, modes = 0, set()
    for m in building.get('building_modules', {}).values():
        if not isinstance(m, dict):
            continue
        for k in ('residents', 'citizens', 'workers', 'assignedCitizen', 'assigned'):
            if isinstance(m.get(k), list):
                n += len(m[k])
        for k, v in m.items():
            if 'iringmode' in k.lower() and isinstance(v, int) and v:
                modes.add(v)
    return n, sorted(modes)


def colony(c):
    out = ['colony %s, center %s, building pack is ours: %s, colony name as at the founding: %s' % (
        value_of(c.get('id', '?')), place(c.get('center')), 'yes' if c.get('pack') == OURS else 'NO',
        'yes' if c.get('name') == OURS else 'no, somebody has given it another one')]
    out.append('  day %s, attacks allowed %s, abandoned %s, members %d, claimed chunks %d' % (
        value_of(c.get('colonyday', '?')), value_of(c.get('raidable', '?')), value_of(c.get('abandoned', '?')), len(c.get('owners', [])),
        len(c.get('colonyclaimdata', []))))
    b = c.get('buildingManager', {}).get('buildings', [])
    out.append('  %d buildings: kind, hut block, level, stands, people, hired by hand' % len(b))
    for q in sorted(b, key=lambda q: str(q.get('type'))):
        n, modes = people_of(q)
        out.append('    %-34s %-16s level %s %s people %d%s%s%s' % (
            word(q.get('type', '?')), place(q.get('location')), value_of(q.get('level', '?')), 'stands' if q.get('isBuilt') else 'NOT BUILT', n,
            ' hiring mode %s' % modes if modes else '', '' if q.get('pack') == OURS else ' OTHER BUILDING PACK',
            ' has a name of its own' if q.get('customName') else ''))
    p = c.get('citizenManager', {}).get('citizens', [])
    jobs = collections.Counter(word(q['job'].get('type', '?')) if isinstance(q.get('job'), dict) and q['job'] else 'no job' for q in p)
    full = sorted(float(q.get('saturation', 0)) for q in p) or [0.0]
    beds = sum(1 for q in p if place(q.get('beds')) not in ('?', '0 0 0'))
    out.append('  %d people, %d children, beds %d, food lowest %.0f middle %.0f, visitors %d, graves %d' % (
        len(p), sum(1 for q in p if q.get('child')), beds, full[0], full[len(full) // 2], len(c.get('visitManager', {}).get('visitors', [])),
        len(c.get('graveManager', {}).get('graves', []))))
    out.append('  jobs: ' + ', '.join('%s %d' % (k, v) for k, v in jobs.most_common()))
    w = c.get('work', {}).get('workOrders', [])
    out.append('  %d open work orders' % len(w))
    for q in w[:30]:
        out.append('    ' + ', '.join('%s %s' % (word(k.lower()), value_of(q[k])) for k in ORDER_KEYS if k in q)
                   + '   (all fields: %s)' % ' '.join(sorted(word(k.lower()) for k in q)))
    tree = [q.get('Data', q) for q in c.get('research', {}).get('researchTree', [])]
    out.append('  research: ' + (', '.join('%s state %s progress %s' % (word(q.get('id', '?')), value_of(q.get('state', '?')), value_of(q.get('progress', '?')))
                                           for q in tree) or 'none'))
    ev = c.get('event_manager', {}).get('events_list', [])
    out.append('  events running: ' + (', '.join(word(q.get('type', q.get('name', '?'))) for q in ev) or 'none'))
    s = c.get('townhall_settings', {}).get('settingslist', [])
    out.append('  switches: ' + ', '.join('%s=%s' % (word(q.get('key', '?')), value_of(q.get('value', {}).get('Data', {}).get('value', '?'))) for q in s))
    for k in sorted(c):
        if k.startswith('minecolonies_tweaks:') and isinstance(c[k], (dict, list)):
            m = c[k] if isinstance(c[k], dict) else {'entries': c[k]}
            out.append('  %s: %s' % (word(k), ', '.join('%s %s' % (word(a.lower()), value_of(v)) for a, v in m.items()) or 'empty'))
    return out


def report(data):
    d = parse(data)
    d = d.get('data', d)
    cap = d.get('minecolonies', d)
    c = cap.get('colonies', []) if isinstance(cap, dict) else []
    out = ['%d bytes, %d colony(s)' % (len(data), len(c))]
    for q in c:
        out += colony(q)
    return out


def fetch():
    import ftp_exact as X
    tmp = tempfile.mkdtemp(prefix='colony-', dir=os.environ.get('RUNNER_TEMP') or None)
    try:
        local = os.path.join(tmp, 'colony.dat')
        for _ in range(3):                                   # the game may write the file in the middle of our reading
            st, _why = X.get(PATH, local, tries=2)
            if st != 'ok':
                print('::error::the colony file %s' % ('is not on the server' if st == 'absent' else 'could not be read (network). Run it again'), flush=True)
                return 1
            with open(local, 'rb') as f:
                data = f.read()
            try:
                lines = report(data)
            except Exception as e:                                                # noqa: BLE001  only the kind of the error is told
                print('the copy was not whole (%s), once more' % type(e).__name__, flush=True)
                continue
            print('\n'.join(lines), flush=True)
            return 0
        print('::error::three copies in a row could not be read as a colony file', flush=True)
        return 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if len(argv) != 2 or argv[1] in ('-h', '--help'):
        print(__doc__)
        return 2
    if argv[1] == '--fetch':
        return fetch()
    with open(argv[1], 'rb') as f:
        print('\n'.join(report(f.read())))
    return 0


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv))
