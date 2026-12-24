#!/usr/bin/env python3
"""Compare two placed copies of a structure cell by cell (proof B), straight from region files.

  compare_template.py --region-a <world/region> --a X Y Z --region-b <world/region> --b X Y Z \
      --size SX SY SZ [--label-a ..] [--label-b ..] [--report <json>] [--template <file.nbt>] [--expect-blocks N]

Box A and box B have the same size; --a / --b are their lowest corners (same world or two snapshots).  For every
cell the block state must be the same: block id AND every Property (typed comparison of the palette compounds).
Block entities must stand at the same cells and carry the same NBT once x, y, z are left out (typed comparison,
key order ignored).  Air counts as "no block" on both sides.

--template <file>: also check that the structure file holds exactly the blocks of box B (same cells, same states),
i.e. that box B is what the game made of this file without adding, dropping or changing a block.

Exit status 0 only when everything is identical.
"""
import argparse
import collections
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbt_typed as N  # noqa: E402
from capture_template import read_box, state_text  # noqa: E402

POS_KEYS = ('x', 'y', 'z')


def strip_pos(e):
    return N.Compound((k, v) for k, v in e.items() if k not in POS_KEYS)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--region-a', required=True)
    ap.add_argument('--a', type=int, nargs=3, required=True, metavar=('X', 'Y', 'Z'))
    ap.add_argument('--region-b', required=True)
    ap.add_argument('--b', type=int, nargs=3, required=True, metavar=('X', 'Y', 'Z'))
    ap.add_argument('--size', type=int, nargs=3, required=True, metavar=('SX', 'SY', 'SZ'))
    ap.add_argument('--label-a', default='A')
    ap.add_argument('--label-b', default='B')
    ap.add_argument('--report')
    ap.add_argument('--template')
    ap.add_argument('--expect-blocks', type=int)
    a = ap.parse_args()
    import numpy as np

    sx, sy, sz = a.size
    ia, sa, ba, fa = read_box(a.region_a, a.a[0], a.a[1], a.a[2], sx, sy, sz)
    ib, sb, bb, fb = read_box(a.region_b, a.b[0], a.b[1], a.b[2], sx, sy, sz)
    fails = []
    rep = {'a': {'label': a.label_a, 'region': a.region_a, 'origin': a.a}, 'b': {'label': a.label_b, 'region': a.region_b, 'origin': a.b},
           'size': [sx, sy, sz], 'cells': sx * sy * sz}
    for lab, f in ((a.label_a, fa), (a.label_b, fb)):
        if f['missing']:
            fails.append('%s: %d chunks are not in the region files' % (lab, len(f['missing'])))
        if set(f['status']) != {'minecraft:full'}:
            fails.append('%s: chunk status %s' % (lab, dict(f['status'])))

    # one common state numbering: canon bytes of the palette compound
    canon_a = [N.canon(p) for p in sa]
    canon_b = [N.canon(p) for p in sb]
    common = {}
    for c in canon_a + canon_b:
        common.setdefault(c, len(common))
    ma = np.array([common[c] for c in canon_a], np.int32)
    mb = np.array([common[c] for c in canon_b], np.int32)
    ga, gb = ma[ia], mb[ib]
    air = common[canon_a[0]]
    na, nb = int((ga != air).sum()), int((gb != air).sum())
    diff = ga != gb
    nd = int(diff.sum())
    rep.update(blocks_a=na, blocks_b=nb, states_a=len(sa) - 1, states_b=len(sb) - 1, cells_with_different_state=nd)
    text = {}
    for p, c in list(zip(sa, canon_a)) + list(zip(sb, canon_b)):
        text[common[c]] = state_text(p)
    kinds = collections.Counter()
    examples = {}
    if nd:
        ys, zs, xs = np.nonzero(diff)
        for y, z, x in zip(ys.tolist(), zs.tolist(), xs.tolist()):
            k = (text[int(ga[y, z, x])], text[int(gb[y, z, x])])
            kinds[k] += 1
            examples.setdefault(k, [x, y, z])
        fails.append('%d cells hold different block states' % nd)
    rep['state_differences'] = [{'a': k[0], 'b': k[1], 'cells': n, 'example_local': examples[k]} for k, n in kinds.most_common()]
    if a.expect_blocks is not None and (na != a.expect_blocks or nb != a.expect_blocks):
        fails.append('expected %d blocks, found %d and %d' % (a.expect_blocks, na, nb))

    # block entities: same relative cells, same NBT without x, y, z
    ra = {(x - a.a[0], y - a.a[1], z - a.a[2]): e for (x, y, z), e in ba.items()}
    rb = {(x - a.b[0], y - a.b[1], z - a.b[2]): e for (x, y, z), e in bb.items()}
    only_a = sorted(set(ra) - set(rb))
    only_b = sorted(set(rb) - set(ra))
    be_diff = []
    same = 0
    ids = collections.Counter()
    for k in sorted(set(ra) & set(rb)):
        ids[str(ra[k].get('id'))] += 1
        if N.teq(strip_pos(ra[k]), strip_pos(rb[k])):
            same += 1
        else:
            be_diff.append({'local': list(k), 'a': N.snbt(strip_pos(ra[k]), 600), 'b': N.snbt(strip_pos(rb[k]), 600)})
    rep.update(block_entities_a=len(ra), block_entities_b=len(rb), block_entities_same_nbt=same,
               block_entities_by_id=dict(ids), block_entities_only_a=[list(k) for k in only_a[:20]],
               block_entities_only_b=[list(k) for k in only_b[:20]], block_entity_differences=be_diff[:40])
    if only_a or only_b:
        fails.append('block entities at different cells: %d only in %s, %d only in %s' % (len(only_a), a.label_a, len(only_b), a.label_b))
    if be_diff:
        fails.append('%d block entities differ in NBT' % len(be_diff))

    # optional: the structure file against box B
    if a.template:
        _, t = N.load_file(a.template)
        tp = [N.canon(p) for p in t['palette']]
        tsize = [int(v) for v in t['size']]
        tcells = {}
        for b in t['blocks']:
            x, y, z = (int(v) for v in b['pos'])
            tcells[(x, y, z)] = tp[int(b['state'])]
        bad = 0
        for (x, y, z), c in tcells.items():
            if not (0 <= x < sx and 0 <= y < sy and 0 <= z < sz) or canon_b[int(ib[y, z, x])] != c:
                bad += 1
        rep['template'] = {'file': a.template, 'sha256': hashlib.sha256(open(a.template, 'rb').read()).hexdigest(),
                           'size': tsize, 'blocks': len(tcells), 'blocks_with_nbt': sum(1 for b in t['blocks'] if 'nbt' in b),
                           'cells_where_world_differs_from_file': bad, 'world_blocks': nb}
        if tsize != [sx, sy, sz]:
            fails.append('template size %s is not the box size' % tsize)
        if bad:
            fails.append('%d blocks of the structure file are not what stands in %s' % (bad, a.label_b))
        if len(tcells) != nb:
            fails.append('the structure file has %d blocks, %s has %d' % (len(tcells), a.label_b, nb))

    rep['fails'] = fails
    rep['result'] = 'IDENTICAL' if not fails else 'DIFFERENT'
    print('%s: box %s in %s -> %d blocks, %d states, %d block entities' % (a.label_a, a.a, a.region_a, na, len(sa) - 1, len(ra)))
    print('%s: box %s in %s -> %d blocks, %d states, %d block entities' % (a.label_b, a.b, a.region_b, nb, len(sb) - 1, len(rb)))
    print('cells compared: %d; cells with a different block state (id or any Property): %d' % (sx * sy * sz, nd))
    for k, n in kinds.most_common(30):
        print('  %6d  %s  |  %s   e.g. local %s' % (n, k[0], k[1], examples[k]))
    print('block entities: %d and %d; same cells and same NBT (x, y, z ignored): %d; by id %s' % (len(ra), len(rb), same, dict(ids)))
    for d in be_diff[:10]:
        print('  differs at local %s:\n     %s\n     %s' % (d['local'], d['a'], d['b']))
    if a.template:
        print('structure file %s: %d blocks, %d cells where %s differs from the file' % (
            a.template, rep['template']['blocks'], rep['template']['cells_where_world_differs_from_file'], a.label_b))
    for f in fails:
        print('FAIL: ' + f)
    print('RESULT: ' + rep['result'])
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
