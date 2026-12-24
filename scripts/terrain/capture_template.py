#!/usr/bin/env python3
"""Capture a placed structure from a world's region files into a structure template (.nbt), and prove it.

NOT the way the airbase copy is made.  A captured file holds the states AFTER the game's neighbour updates, and
placing it again does not give the same result (7 wall sides came out `tall` instead of `low`; see
docs/airbase/template-notes.md).  The copy in use is made by rotate_template.py (pure rotation).  This script stays
as the reader of a placed structure (read_box, used by compare_template.py) and as proof A of the rotation.

Why: `place template <id> <pos> clockwise_90` first requires every chunk of pos .. pos + UNROTATED size to be
loaded (PlaceCommand.placeTemplate -> checkLoaded).  For the airbase that is a strip of far sea east of the base.
A pre-rotated copy, placed with rotation `none`, needs only its own area.  The rotation itself is done by the
game: the original is placed once with clockwise_90 in a lab world, and this script reads the result back from
the chunk files (block states with Properties from the section palettes, block entities from block_entities).

  capture_template.py --region <world/region> --origin X Y Z --size SX SY SZ \
      --original <original.nbt> --orig-pos X Y Z --out <new.nbt> [--report <json>] [--nbt original|world]

--origin is the lowest corner of the placed (rotated) box, --orig-pos the position the original was placed at
with clockwise_90, so original block (sx, sy, sz) stands at world (X - sz, Y + sy, Z + sx).

Proof A (data) is part of the run and the exit status: the number of non-air cells equals the original's block
count, every original block has the same block id at its rotated cell, the layout (tag names and tag types) equals
the original's.  The states whose Properties differ from the original's are listed, and compared with the standard
clockwise rule (facing n->e->s->w, axis x<->z, east=north', south=east', west=south', north=west') as a second
opinion; that rule is NOT what the file is made from.

--nbt original (default): a block gets an `nbt` entry only when the original's block at that cell has one, so the
game takes the same path as with the original (a block without nbt gets a fresh block entity from the game).
--nbt world: every block entity found in the world is written (without x, y, z, keepPacked).
"""
import argparse
import collections
import hashlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nbt_typed as N  # noqa: E402

AIR = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air')
BE_POS_KEYS = ('x', 'y', 'z', 'keepPacked')


def state_text(p):
    """A palette compound -> 'minecraft:name{a=b,c=d}' (properties sorted)."""
    props = p.get('Properties')
    if not props:
        return str(p['Name'])
    return str(p['Name']) + '{' + ','.join('%s=%s' % (k, v) for k, v in sorted(props.items())) + '}'


def read_box(region_dir, x0, y0, z0, sx, sy, sz):
    """Read a world box from region files.

    Returns (ids, states, bes, info): ids = numpy int32 [sy][sz][sx] indexes into `states` (typed palette
    compounds; index 0 is air and means "no block"), bes = {(x, y, z) world: typed block-entity compound}."""
    import numpy as np
    ids = np.zeros((sy, sz, sx), np.int32)
    states = [N.Compound({N.String('Name'): N.String('minecraft:air')})]
    index = {}
    bes = {}
    info = {'chunks': 0, 'missing': [], 'status': collections.Counter(), 'data_version': collections.Counter(),
            'sections_read': 0}
    x1, y1, z1 = x0 + sx - 1, y0 + sy - 1, z0 + sz - 1
    for cx in range(x0 >> 4, (x1 >> 4) + 1):
        for cz in range(z0 >> 4, (z1 >> 4) + 1):
            path = os.path.join(region_dir, 'r.%d.%d.mca' % (cx >> 5, cz >> 5))
            blob = N.region_chunk(path, cx, cz) if os.path.exists(path) else None
            if blob is None:
                info['missing'].append((cx, cz))
                continue
            _, ch = N.load(blob)
            info['chunks'] += 1
            info['status'][str(ch.get('Status'))] += 1
            info['data_version'][int(ch['DataVersion'])] += 1
            if int(ch['xPos']) != cx or int(ch['zPos']) != cz:
                raise ValueError('chunk %d %d says it is %s %s' % (cx, cz, ch['xPos'], ch['zPos']))
            # overlap of this chunk with the box, in world x/z
            ax0, ax1 = max(x0, cx * 16), min(x1, cx * 16 + 15)
            az0, az1 = max(z0, cz * 16), min(z1, cz * 16 + 15)
            for s in ch['sections']:
                sy0 = int(s['Y']) * 16
                ay0, ay1 = max(y0, sy0), min(y1, sy0 + 15)
                if ay0 > ay1:
                    continue
                r = N.section_indices(s)
                if r is None:
                    continue
                pal, sec = r
                info['sections_read'] += 1
                m = np.zeros(len(pal), np.int32)
                for i, p in enumerate(pal):
                    if str(p['Name']) in AIR:
                        continue
                    key = N.canon(p)
                    g = index.get(key)
                    if g is None:
                        g = index[key] = len(states)
                        states.append(p)
                    m[i] = g
                part = sec[ay0 - sy0:ay1 - sy0 + 1, az0 - cz * 16:az1 - cz * 16 + 1, ax0 - cx * 16:ax1 - cx * 16 + 1]
                ids[ay0 - y0:ay1 - y0 + 1, az0 - z0:az1 - z0 + 1, ax0 - x0:ax1 - x0 + 1] = m[part]
            for e in ch.get('block_entities', ()):
                ex, ey, ez = int(e['x']), int(e['y']), int(e['z'])
                if x0 <= ex <= x1 and y0 <= ey <= y1 and z0 <= ez <= z1:
                    if (ex, ey, ez) in bes:
                        raise ValueError('two block entities at %d %d %d' % (ex, ey, ez))
                    bes[(ex, ey, ez)] = e
    # keep only the states that really occur inside the box (a section's palette also lists blocks outside it)
    used = np.unique(ids)
    if used[0] != 0:
        used = np.concatenate((np.zeros(1, used.dtype), used))
    renum = np.zeros(len(states), np.int32)
    renum[used] = np.arange(len(used), dtype=np.int32)
    ids = renum[ids]
    states = [states[int(i)] for i in used]
    return ids, states, bes, info


def be_payload(e):
    """A chunk block-entity compound -> what a template stores (no x, y, z, keepPacked; id kept)."""
    return N.Compound((k, v) for k, v in e.items() if k not in BE_POS_KEYS)


def signature(v, depth=0):
    """Tag layout of a structure file: names and types, list items merged."""
    t = v.tag
    if t == N.TAG_COMPOUND:
        return ('Compound', tuple(sorted((str(k), signature(x, depth + 1)) for k, x in v.items())))
    if t == N.TAG_LIST:
        return ('List', N.TAG_NAMES[v.elem], tuple(sorted(set(signature(x, depth + 1) for x in v))))
    return (N.TAG_NAMES[t],)


ROT_FACING = {'north': 'east', 'east': 'south', 'south': 'west', 'west': 'north'}
ROT_SIDE = {'east': 'north', 'south': 'east', 'west': 'south', 'north': 'west'}  # new side <- old side


def rule_cw90(props):
    """The standard clockwise_90 rule on a Properties dict (second opinion only)."""
    out = dict(props)
    if 'facing' in props:
        out['facing'] = ROT_FACING.get(props['facing'], props['facing'])
    if 'axis' in props:
        out['axis'] = {'x': 'z', 'z': 'x'}.get(props['axis'], props['axis'])
    if all(k in props for k in ROT_SIDE):
        for new, old in ROT_SIDE.items():
            out[new] = props[old]
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--region', required=True)
    ap.add_argument('--origin', type=int, nargs=3, required=True, metavar=('X', 'Y', 'Z'))
    ap.add_argument('--size', type=int, nargs=3, required=True, metavar=('SX', 'SY', 'SZ'))
    ap.add_argument('--original', required=True)
    ap.add_argument('--orig-pos', type=int, nargs=3, required=True, metavar=('X', 'Y', 'Z'))
    ap.add_argument('--out', required=True)
    ap.add_argument('--report')
    ap.add_argument('--nbt', choices=('original', 'world'), default='original')
    a = ap.parse_args()
    import numpy as np

    x0, y0, z0 = a.origin
    sx, sy, sz = a.size
    px, py, pz = a.orig_pos
    oname, orig = N.load_file(a.original)
    osize = [int(v) for v in orig['size']]
    opal = orig['palette']
    oblocks = orig['blocks']
    fails = []
    rep = {'original': a.original, 'original_sha256': hashlib.sha256(open(a.original, 'rb').read()).hexdigest(),
           'original_size': osize, 'original_blocks': len(oblocks), 'original_palette': len(opal),
           'original_blocks_with_nbt': sum(1 for b in oblocks if 'nbt' in b),
           'original_entities': len(orig['entities']), 'original_data_version': int(orig['DataVersion']),
           'origin': [x0, y0, z0], 'size': [sx, sy, sz], 'orig_pos': [px, py, pz], 'nbt_mode': a.nbt}
    if [sx, sy, sz] != [osize[2], osize[1], osize[0]]:
        fails.append('size %s is not the original size %s turned a quarter' % ([sx, sy, sz], osize))
    if (x0, y0, z0) != (px - (osize[2] - 1), py, pz):
        fails.append('origin %s is not where clockwise_90 at %s puts the box' % ([x0, y0, z0], [px, py, pz]))

    ids, states, bes, info = read_box(a.region, x0, y0, z0, sx, sy, sz)
    rep.update(chunks=info['chunks'], chunks_missing=len(info['missing']), sections_read=info['sections_read'],
               chunk_status=dict(info['status']), chunk_data_version={str(k): v for k, v in info['data_version'].items()})
    if info['missing']:
        fails.append('%d chunks of the box are not in the region files, e.g. %s' % (len(info['missing']), info['missing'][:3]))
    if set(info['status']) != {'minecraft:full'}:
        fails.append('chunk status is not minecraft:full everywhere: %s' % dict(info['status']))
    if len(info['data_version']) != 1:
        fails.append('chunks carry several DataVersions: %s' % dict(info['data_version']))
    dv = max(info['data_version']) if info['data_version'] else int(orig['DataVersion'])

    filled = ids > 0
    n_filled = int(filled.sum())
    rep['captured_blocks'] = n_filled
    rep['captured_states'] = len(states) - 1
    rep['world_block_entities'] = len(bes)

    # ---- proof A: every original block has the same id at its rotated cell
    names = [str(p['Name']) for p in states]
    texts = [state_text(p) for p in states]
    otexts = [state_text(p) for p in opal]
    seen = np.zeros(ids.shape, bool)
    id_mismatch = []
    trans = collections.Counter()
    rule_ok = rule_bad = 0
    rule_bad_list = collections.Counter()
    rule_bad_examples = {}
    orig_nbt = {}
    for b in oblocks:
        bx, by, bz = (int(v) for v in b['pos'])
        lx, ly, lz = (osize[2] - 1) - bz, by, bx
        if not (0 <= lx < sx and 0 <= ly < sy and 0 <= lz < sz):
            fails.append('original block %s falls outside the box' % [bx, by, bz])
            break
        if seen[ly, lz, lx]:
            fails.append('two original blocks map to one cell %s' % [lx, ly, lz])
            break
        seen[ly, lz, lx] = True
        o = opal[int(b['state'])]
        g = int(ids[ly, lz, lx])
        if 'nbt' in b:
            orig_nbt[(lx, ly, lz)] = b['nbt']
        if names[g] != str(o['Name']):
            if len(id_mismatch) < 40:
                id_mismatch.append({'original_pos': [bx, by, bz], 'local': [lx, ly, lz],
                                    'world': [x0 + lx, y0 + ly, z0 + lz], 'original': otexts[int(b['state'])],
                                    'captured': texts[g]})
            rep['id_mismatch_count'] = rep.get('id_mismatch_count', 0) + 1
            continue
        if not N.teq(o, states[g]):
            trans[(otexts[int(b['state'])], texts[g])] += 1
        oprops = {str(k): str(v) for k, v in (o.get('Properties') or {}).items()}
        cprops = {str(k): str(v) for k, v in (states[g].get('Properties') or {}).items()}
        if rule_cw90(oprops) == cprops:
            rule_ok += 1
        else:
            rule_bad += 1
            key = (otexts[int(b['state'])], texts[g])
            rule_bad_list[key] += 1
            rule_bad_examples.setdefault(key, [x0 + lx, y0 + ly, z0 + lz])
    rep.setdefault('id_mismatch_count', 0)
    rep['id_mismatch_examples'] = id_mismatch
    extra = int((filled & ~seen).sum())
    rep['cells_filled_but_not_in_original'] = extra
    rep['blocks_equal_original_count'] = n_filled == len(oblocks)
    if n_filled != len(oblocks):
        fails.append('captured %d blocks, the original has %d' % (n_filled, len(oblocks)))
    if rep['id_mismatch_count']:
        fails.append('%d original blocks have another block id at their rotated cell' % rep['id_mismatch_count'])
    if extra:
        fails.append('%d non-air cells of the box are not blocks of the original' % extra)
    rep['states_changed'] = [{'original': o, 'captured': c, 'blocks': n} for (o, c), n in
                             sorted(trans.items(), key=lambda kv: (kv[0][0], kv[0][1]))]
    rep['rule_agrees_blocks'] = rule_ok
    rep['rule_differs_blocks'] = rule_bad
    rep['rule_differs'] = [{'original': o, 'captured': c, 'blocks': n, 'example_world_pos': rule_bad_examples[(o, c)]}
                           for (o, c), n in sorted(rule_bad_list.items())]

    # ---- block entities of the world box
    be_kinds = collections.Counter()
    be_distinct = collections.Counter()
    be_off_block = 0
    for (ex, ey, ez), e in sorted(bes.items()):
        g = int(ids[ey - y0, ez - z0, ex - x0])
        be_kinds[str(e.get('id'))] += 1
        be_distinct[N.snbt(be_payload(e), 400)] += 1
        if g == 0:
            be_off_block += 1
    rep['world_block_entities_by_id'] = dict(be_kinds)
    rep['world_block_entity_payloads'] = [{'nbt': k, 'count': v} for k, v in sorted(be_distinct.items())]
    if be_off_block:
        fails.append('%d block entities stand in air cells' % be_off_block)

    # ---- write the structure, same layout as the original
    pal_out = N.List(N.TAG_COMPOUND)
    remap = {}
    blocks_out = N.List(N.TAG_COMPOUND)
    n_nbt = 0
    ys, zs, xs = np.nonzero(filled)                      # numpy order = y, z, x
    order = np.lexsort((zs, xs, ys))                     # sort by y, then x, then z, like the game's own lists
    okeys = [str(k) for k in oblocks[0].keys()] if len(oblocks) else ['pos', 'state']
    for i in order:
        ly, lz, lx = int(ys[i]), int(zs[i]), int(xs[i])
        g = int(ids[ly, lz, lx])
        if g not in remap:
            remap[g] = len(pal_out)
            src = states[g]
            ent = N.Compound()
            ent[N.String('Name')] = N.String(str(src['Name']))
            if src.get('Properties'):
                ent[N.String('Properties')] = N.Compound(
                    (N.String(str(k)), N.String(str(v))) for k, v in src['Properties'].items())
            if not N.teq(ent, src):
                fails.append('palette entry %s has tags a template cannot hold' % texts[g])
            pal_out.append(ent)
        blk = N.Compound()
        for k in okeys:
            if k == 'pos':
                blk[N.String('pos')] = N.List(N.TAG_INT, [N.Int(lx), N.Int(ly), N.Int(lz)])
            elif k == 'state':
                blk[N.String('state')] = N.Int(remap[g])
        if 'pos' not in blk or 'state' not in blk:
            fails.append('the original block entries have no pos/state keys')
            break
        w = (x0 + lx, y0 + ly, z0 + lz)
        if a.nbt == 'world' and w in bes:
            blk[N.String('nbt')] = be_payload(bes[w])
            n_nbt += 1
        elif a.nbt == 'original' and (lx, ly, lz) in orig_nbt:
            if w not in bes:
                fails.append('the original has nbt at %s but the world has no block entity there' % [lx, ly, lz])
            else:
                blk[N.String('nbt')] = be_payload(bes[w])
                n_nbt += 1
        blocks_out.append(blk)
    root = N.Compound()
    for k, v in orig.items():
        k = str(k)
        if k == 'size':
            root[N.String(k)] = N.List(N.TAG_INT, [N.Int(sx), N.Int(sy), N.Int(sz)])
        elif k == 'entities':
            root[N.String(k)] = N.List(v.elem)
        elif k == 'blocks':
            root[N.String(k)] = blocks_out
        elif k == 'palette':
            root[N.String(k)] = pal_out
        elif k == 'DataVersion':
            root[N.String(k)] = N.Int(dv)
        else:
            fails.append('the original has a root key this script does not know: %s' % k)
    if len(orig['entities']):
        fails.append('the original has %d entities; this script writes none' % len(orig['entities']))
    rep['written_blocks'] = len(blocks_out)
    rep['written_palette'] = len(pal_out)
    rep['written_blocks_with_nbt'] = n_nbt
    rep['written_data_version'] = dv
    sig_o, sig_n = signature(orig), signature(root)
    rep['layout_equal_original'] = sig_o == sig_n
    if sig_o != sig_n:
        fails.append('tag layout differs from the original: %r vs %r' % (sig_n, sig_o))
    if a.nbt == 'original' and n_nbt != rep['original_blocks_with_nbt']:
        fails.append('wrote %d nbt entries, the original has %d' % (n_nbt, rep['original_blocks_with_nbt']))

    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    N.write_gzip(a.out, oname, root)
    back_name, back = N.load_file(a.out)
    if N.dump(back_name, back) != N.dump(oname, root):
        fails.append('the written file does not read back identically')
    rep['out'] = a.out
    rep['out_bytes'] = os.path.getsize(a.out)
    rep['out_sha256'] = hashlib.sha256(open(a.out, 'rb').read()).hexdigest()
    rep['fails'] = fails
    rep['proof_a'] = 'PASS' if not fails else 'FAIL'

    print('original: size %s, %d blocks, %d palette states, %d blocks with nbt, %d entities, DataVersion %d' % (
        osize, len(oblocks), len(opal), rep['original_blocks_with_nbt'], len(orig['entities']), int(orig['DataVersion'])))
    print('world box %d %d %d size %d %d %d: %d chunks (%d missing), status %s, DataVersion %s' % (
        x0, y0, z0, sx, sy, sz, info['chunks'], len(info['missing']), dict(info['status']), dict(info['data_version'])))
    print('captured: %d blocks (original %d), %d states, %d block entities in the world box %s' % (
        n_filled, len(oblocks), len(states) - 1, len(bes), dict(be_kinds)))
    print('proof A: same block id at the rotated cell for %d of %d original blocks; %d other non-air cells' % (
        len(oblocks) - rep['id_mismatch_count'], len(oblocks), extra))
    print('states whose Properties differ from the original (%d kinds):' % len(trans))
    for (o, c), n in sorted(trans.items()):
        print('  %6d  %s  ->  %s' % (n, o, c))
    print('second opinion (standard clockwise rule): agrees for %d blocks, differs for %d' % (rule_ok, rule_bad))
    for (o, c), n in sorted(rule_bad_list.items()):
        print('  %6d  %s  ->  %s   e.g. world %s' % (n, o, c, rule_bad_examples[(o, c)]))
    print('block-entity payloads found in the world box (x, y, z, keepPacked left out):')
    for k, v in sorted(be_distinct.items()):
        print('  %4d  %s' % (v, k))
    print('written: %s  %d blocks, %d palette entries, %d with nbt, DataVersion %d, %d bytes, sha256 %s' % (
        a.out, len(blocks_out), len(pal_out), n_nbt, dv, rep['out_bytes'], rep['out_sha256']))
    print('layout equals the original: %s' % rep['layout_equal_original'])
    for f in fails:
        print('FAIL: ' + f)
    print('PROOF A: ' + rep['proof_a'])
    if a.report:
        json.dump(rep, open(a.report, 'w'), indent=1)
    return 0 if not fails else 1


if __name__ == '__main__':
    sys.exit(main())
