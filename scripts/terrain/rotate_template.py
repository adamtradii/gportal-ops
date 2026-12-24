#!/usr/bin/env python3
"""Variant R: a pre-rotated copy of a structure template made by pure rotation, with no neighbour settling baked in.

Why: `place template <id> <pos> clockwise_90` requires every chunk of pos .. pos + UNROTATED size to be loaded
(PlaceCommand.placeTemplate -> checkLoaded).  A copy that is already turned is placed with rotation `none` and needs
only its own area.  The copy must make the game do exactly what it does with the original, so it holds for every
block the state the game itself computes BEFORE it touches the world: BlockState.rotate(CLOCKWISE_90), the call
StructureTemplate.placeInWorld makes for each block right before setBlock.  Those states are not computed here: they
are read from a table written by RotateStates.java, which runs the game's own rotate() on every palette entry.

  rotate_template.py --original <orig.nbt> --table <rotate_CLOCKWISE_90.tsv> --out <rot.nbt> [--report <json>]
      [--compare-region <world/region> --compare-origin X Y Z]

What is written (same tag layout, tag types and key order as the original):
  size      [size_z, size_y, size_x]
  palette   the same entries in the same order, every Properties value replaced by the game-rotated one
  blocks    the same entries in the same order; pos (x, y, z) -> (size_z - 1 - z, y, x); state index unchanged
  entities  empty (the script refuses an original with entities or with block nbt: it does not turn those)
The position rule is what clockwise_90 does at the pivot the place command uses: world = pos + (-z, y, x)
(StructureTemplate.transform), moved so that the lowest corner of the turned box is the new origin.

Note on the order of the block list: the game sorts it when it loads a template (StructureTemplate.buildInfoList:
by y, then x, then z, in three groups: full cubes, other shapes, blocks with nbt), so the order in the file has no
effect.  It is kept as in the original all the same.

--compare-region / --compare-origin: a world where the ORIGINAL was placed with clockwise_90 so that its turned box
starts at X Y Z.  Lists every cell where the world differs from this file: those are the blocks the game changed
after placing them (neighbour updates), and nothing else may show up.
"""
import argparse
import collections
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbt_typed as N  # noqa: E402
from capture_template import read_box, signature, state_text  # noqa: E402

STATE_RE = re.compile(r'^([a-z0-9_.-]+:[a-z0-9_/.-]+)(?:\{(.*)\})?$')


def parse_state(text):
    """'minecraft:name{a=b,c=d}' -> (name, {a: b, c: d})."""
    m = STATE_RE.match(text)
    if not m:
        raise ValueError('cannot read the state %r' % text)
    props = {}
    if m.group(2):
        for kv in m.group(2).split(','):
            k, _, v = kv.partition('=')
            if not k or not v or k in props:
                raise ValueError('cannot read the properties of %r' % text)
            props[k] = v
    return m.group(1), props


def read_table(path):
    """The RotateStates output -> (header dict, {index: (state as read, state after rotate, group)})."""
    head, rows = None, {}
    for line in open(path, encoding='utf-8', errors='replace'):
        line = line.rstrip('\r\n')
        i = line.find('ROTATION\t')
        if i >= 0:
            f = line[i:].split('\t')
            head = {'rotation': f[1], 'palette': int(f[3]), 'data_version': int(f[5]), 'game': f[7],
                    'game_data_version': int(f[8])}
            continue
        i = line.find('STATE\t')
        if i >= 0:
            f = line[i:].split('\t')
            idx = int(f[1])
            if idx in rows:
                raise ValueError('state %d is twice in the table' % idx)
            rows[idx] = (f[2], f[3], f[4] if len(f) > 4 else '')
    if head is None:
        raise ValueError('the table has no ROTATION line')
    return head, rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--original', required=True)
    ap.add_argument('--table', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--report')
    ap.add_argument('--compare-region')
    ap.add_argument('--compare-origin', type=int, nargs=3, metavar=('X', 'Y', 'Z'))
    a = ap.parse_args()

    fails = []
    oname, orig = N.load_file(a.original)
    osize = [int(v) for v in orig['size']]
    opal, oblocks = orig['palette'], orig['blocks']
    head, rows = read_table(a.table)
    rep = {'original': a.original, 'original_sha256': hashlib.sha256(open(a.original, 'rb').read()).hexdigest(),
           'original_size': osize, 'original_blocks': len(oblocks), 'original_palette': len(opal),
           'table': a.table, 'table_sha256': hashlib.sha256(open(a.table, 'rb').read()).hexdigest(), 'table_head': head}
    if head['rotation'] != 'CLOCKWISE_90':
        fails.append('the table is for %s; this script only does CLOCKWISE_90' % head['rotation'])
    if head['palette'] != len(opal) or sorted(rows) != list(range(len(opal))):
        fails.append('the table has %d states, the palette has %d' % (len(rows), len(opal)))
    if head['data_version'] != int(orig['DataVersion']):
        fails.append('the table was made from a file with DataVersion %d, this file has %d' % (
            head['data_version'], int(orig['DataVersion'])))
    if head['game_data_version'] != int(orig['DataVersion']):
        fails.append('the game that made the table has data version %d, the file has %d (a data fixer would run)' % (
            head['game_data_version'], int(orig['DataVersion'])))
    if len(orig['entities']):
        fails.append('the original has %d entities; this script does not turn entities' % len(orig['entities']))
    unknown = [str(k) for k in orig if str(k) not in ('size', 'entities', 'blocks', 'palette', 'DataVersion')]
    if unknown:
        fails.append('the original has root keys this script does not know: %s' % unknown)
    if fails:
        for f in fails:
            print('FAIL: ' + f)
        return 1

    # ---- palette: same entries, same order, same keys; values from the game's rotate()
    pal_out = N.List(N.TAG_COMPOUND)
    changed = []
    groups = collections.Counter()
    for i, p in enumerate(opal):
        as_read, rotated, group = rows[i]
        if as_read != state_text(p):
            fails.append('palette %d is %s, the table read it as %s' % (i, state_text(p), as_read))
            continue
        name, props = parse_state(rotated)
        oprops = p.get('Properties')
        okeys = [str(k) for k in oprops] if oprops is not None else []
        if name != str(p['Name']) or sorted(props) != sorted(okeys):
            fails.append('palette %d: rotate() changed the block or its property names: %s -> %s' % (i, as_read, rotated))
            continue
        ent = N.Compound()
        for k, v in p.items():
            k = str(k)
            if k == 'Name':
                ent[N.String('Name')] = N.String(name)
            elif k == 'Properties':
                ent[N.String('Properties')] = N.Compound((N.String(pk), N.String(props[pk])) for pk in okeys)
            else:
                fails.append('palette %d has a key this script does not know: %s' % (i, k))
        if state_text(ent) != rotated:
            fails.append('palette %d was not written as the table says' % i)
        pal_out.append(ent)
        groups[group] += 1
        if rotated != as_read:
            changed.append({'index': i, 'original': as_read, 'rotated': rotated, 'group': group})
    if len(set(N.canon(p) for p in pal_out)) != len(pal_out):
        fails.append('two palette entries became the same state')

    # ---- blocks: same entries, same order; only pos is turned
    blocks_out = N.List(N.TAG_COMPOUND)
    nsize = [osize[2], osize[1], osize[0]]
    seen = set()
    used = collections.Counter()
    for n, b in enumerate(oblocks):
        if 'nbt' in b:
            fails.append('block %d has nbt; this script does not turn block entities' % n)
            break
        x, y, z = (int(v) for v in b['pos'])
        if not (0 <= x < osize[0] and 0 <= y < osize[1] and 0 <= z < osize[2]):
            fails.append('block %d lies outside the size of the original' % n)
            break
        new = (osize[2] - 1 - z, y, x)
        if new in seen:
            fails.append('two blocks at one cell %s' % (new,))
            break
        seen.add(new)
        blk = N.Compound()
        for k, v in b.items():
            k = str(k)
            if k == 'pos':
                if v.elem != N.TAG_INT or len(v) != 3:
                    fails.append('block %d has an odd pos tag' % n)
                blk[N.String('pos')] = N.List(N.TAG_INT, [N.Int(new[0]), N.Int(new[1]), N.Int(new[2])])
            elif k == 'state':
                if v.tag != N.TAG_INT or not (0 <= int(v) < len(opal)):
                    fails.append('block %d has an odd state tag' % n)
                blk[N.String('state')] = N.Int(int(v))
                used[int(v)] += 1
            else:
                fails.append('block %d has a key this script does not know: %s' % (n, k))
        blocks_out.append(blk)

    root = N.Compound()
    for k, v in orig.items():
        k = str(k)
        if k == 'size':
            root[N.String(k)] = N.List(N.TAG_INT, [N.Int(s) for s in nsize])
        elif k == 'entities':
            root[N.String(k)] = N.List(v.elem)
        elif k == 'blocks':
            root[N.String(k)] = blocks_out
        elif k == 'palette':
            root[N.String(k)] = pal_out
        elif k == 'DataVersion':
            root[N.String(k)] = N.Int(int(v))
    if signature(root) != signature(orig):
        fails.append('tag layout differs from the original')
    if [str(k) for k in root] != [str(k) for k in orig]:
        fails.append('root key order differs from the original')

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    N.write_gzip(a.out, oname, root)
    back_name, back = N.load_file(a.out)
    if N.dump(back_name, back) != N.dump(oname, root):
        fails.append('the written file does not read back identically')
    rep.update(out=a.out, out_bytes=os.path.getsize(a.out), out_sha256=hashlib.sha256(open(a.out, 'rb').read()).hexdigest(),
               size=nsize, blocks=len(blocks_out), palette=len(pal_out), data_version=int(orig['DataVersion']),
               palette_states_changed_by_rotate=changed, palette_groups=dict(groups),
               blocks_in_changed_states=sum(used[c['index']] for c in changed),
               layout_equal_original=signature(root) == signature(orig))
    print('original: size %s, %d blocks, %d palette states, DataVersion %d' % (osize, len(oblocks), len(opal), int(orig['DataVersion'])))
    print('table: %s by game %s (data version %d), %d states; %d states change under rotate(), %d blocks use them' % (
        head['rotation'], head['game'], head['game_data_version'], len(rows), len(changed), rep['blocks_in_changed_states']))
    print('written: %s  size %s, %d blocks, %d palette entries, %d bytes, sha256 %s' % (
        a.out, nsize, len(blocks_out), len(pal_out), rep['out_bytes'], rep['out_sha256']))

    # ---- optional: against a world where the game itself turned the original
    if a.compare_region and not fails:
        x0, y0, z0 = a.compare_origin
        ids, states, bes, info = read_box(a.compare_region, x0, y0, z0, nsize[0], nsize[1], nsize[2])
        wtext = [state_text(p) for p in states]
        ftext = [state_text(p) for p in pal_out]
        import numpy as np
        mine = np.zeros(ids.shape, bool)
        kinds = collections.Counter()
        cells = []
        for b in blocks_out:
            lx, ly, lz = (int(v) for v in b['pos'])
            mine[ly, lz, lx] = True
            w = wtext[int(ids[ly, lz, lx])]
            f = ftext[int(b['state'])]
            if w != f:
                kinds[(f, w)] += 1
                cells.append({'local': [lx, ly, lz], 'file': f, 'world': w})
        extra = int(((ids > 0) & ~mine).sum())
        names_differ = sum(n for (f, w), n in kinds.items() if f.split('{')[0] != w.split('{')[0])
        rep['compare'] = {'region': a.compare_region, 'origin': [x0, y0, z0], 'chunks_missing': len(info['missing']),
                          'cells_where_world_differs_from_file': len(cells), 'world_cells_not_in_file': extra,
                          'cells_with_another_block_id': names_differ,
                          'by_kind': [{'file': f, 'world': w, 'cells': n} for (f, w), n in sorted(kinds.items())],
                          'cells': cells}
        print('against the game-rotated original at %s in %s:' % ([x0, y0, z0], a.compare_region))
        print('  %d of %d blocks have exactly the state of this file; %d differ (changed by the game after placing); '
              '%d world cells are not in the file' % (len(blocks_out) - len(cells), len(blocks_out), len(cells), extra))
        for (f, w), n in sorted(kinds.items()):
            print('  %6d  file %s  ->  world %s' % (n, f, w))
        if info['missing'] or extra or names_differ:
            fails.append('the world box is not a placement of this structure')

    rep['fails'] = fails
    rep['result'] = 'OK' if not fails else 'FAIL'
    for f in fails:
        print('FAIL: ' + f)
    print('RESULT: ' + rep['result'])
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
