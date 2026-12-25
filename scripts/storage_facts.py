#!/usr/bin/env python3
"""How full the storage of the base is (Refined Storage), and how much of the factory's goods it already holds.

Why: the underground factory puts its goods into the owner's storage and stops at a limit. Nobody can see from outside how
full the disks are. If there is no room, or if the storage already holds more than a limit, it is better to know that
before the first lever is pulled. This repository is public, so the file is read on the runner, only the numbers below are
printed, and the copy is deleted. Nothing is written to the server, nothing is kept.

  storage_facts.py --fetch   download the file over FTP into the runner's temp folder, print the report, delete it
  storage_facts.py FILE      the same report for a file on this machine

Printed: the number of storages, places used and free (items, fluids), and the amounts of the goods in GOODS. NEVER printed:
what else lies in the storage, ids of storages, what is written on an item (data components), who put something in (the
file holds names of players).
The file is data/refinedstorage_storages.dat: one entry for each disk or storage block, {type, capacity, resources:
[{resource: {item | fluid, components}, amount, changed?}]}   (StorageRepositoryImpl, StorageCodecs, ResourceCodecs of
Refined Storage 2.0.9). It counts every storage in the world, also one that hangs on another network.
Tests: python3 scripts/test_storage_facts.py
"""
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colony_facts import parse  # noqa: E402  the one reader of NBT files

PATH = 'world4/data/refinedstorage_storages.dat'
MC, CR = 'minecraft:', 'create:'
GOODS = [                                                    # what the factory makes, and the amount at which it stops
    (MC + 'iron_ingot', 4096), (MC + 'copper_ingot', 4096), (CR + 'zinc_ingot', 2048), (MC + 'gold_ingot', 2048),
    (CR + 'andesite_alloy', 4096), (MC + 'gravel', 4096), (MC + 'sand', 4096), (MC + 'glass', 4096),
    (MC + 'wheat', 2048), (MC + 'baked_potato', 2048), (CR + 'cardboard', 2048),
    (MC + 'iron_nugget', 16384), (CR + 'copper_nugget', 16384), (CR + 'zinc_nugget', 16384), (MC + 'gold_nugget', 16384),
    (CR + 'crushed_raw_iron', 16384)]
KINDS = {'refinedstorage:item': 'items', 'refinedstorage:fluid': 'fluids'}


def report(data):
    d = parse(data)
    d = d.get('data', d)
    kinds = {k: {'n': 0, 'places': 0, 'used': 0, 'full': 0} for k in ('items', 'fluids', 'other')}
    have = dict.fromkeys((g for g, _ in GOODS), 0)
    for e in d.values():
        if not isinstance(e, dict) or not isinstance(e.get('resources'), list):
            continue
        k = kinds[KINDS.get(e.get('type'), 'other')]
        used = sum(int(r['amount']) for r in e['resources'])
        k['n'] += 1
        k['places'] += int(e.get('capacity', 0))
        k['used'] += used
        k['full'] += bool(e.get('capacity')) and used >= int(e['capacity'])
        for r in e['resources']:
            q = r['resource']
            if q.get('item') in have and not q.get('components'):      # the limit switches count the plain item only
                have[q['item']] += int(r['amount'])
    out = ['%d storages (disks and storage blocks)' % sum(k['n'] for k in kinds.values())]
    for name, unit in (('items', 1), ('fluids', 1000)):
        k = kinds[name]
        out.append('  %-7s %d storages, %s places%s, used %s, free %s, full ones %d' % (
            name, k['n'], format(k['places'] // unit, ','), '' if unit == 1 else ' (buckets)', format(k['used'] // unit, ','),
            format((k['places'] - k['used']) // unit, ','), k['full']))
    if kinds['other']['n']:
        out.append('  %d storages of another kind' % kinds['other']['n'])
    need = 0
    out.append('goods of the factory: stored, limit')
    for g, limit in GOODS:
        need += max(0, limit - have[g])
        out.append('  %-26s %9s %7s%s' % (g, format(have[g], ','), format(limit, ','), '   over the limit: this line stands still from the start' if have[g] > limit else ''))
    free = kinds['items']['places'] - kinds['items']['used']
    out.append('the factory can add at most %s items, then %s places are left%s' % (
        format(need, ','), format(max(0, free - need), ','), '' if free >= need else ': TOO LITTLE ROOM, %s are missing' % format(need - free, ',')))
    return out


def fetch():
    import ftp_exact as X
    tmp = tempfile.mkdtemp(prefix='storage-', dir=os.environ.get('RUNNER_TEMP') or None)
    try:
        local = os.path.join(tmp, 'storages.dat')
        for _ in range(3):                                   # the game may write the file in the middle of our reading
            st, _why = X.get(PATH, local, tries=2)
            if st != 'ok':
                print('::error::the storage file %s' % ('is not on the server' if st == 'absent' else 'could not be read (network). Run it again'), flush=True)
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
        print('::error::three copies in a row could not be read as a storage file', flush=True)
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
    sys.exit(main(sys.argv))
