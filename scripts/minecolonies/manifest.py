#!/usr/bin/env python3
"""Site list of a pack: how much room every building needs, where its hut block and front door are.

python3 manifest.py <blueprints folder> [--md out.md] [--json out.json]

All levels of one building share one box (lot), one hut position and one facing (checked by the pack's own audit), so a
plot is planned once, for the top level. Coordinates: x west -> east, z front (NORTH, road side) -> back, y up."""
import argparse
import collections
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpio  # noqa: E402

AIR = ('minecraft:air', 'structurize:blocksubstitution', 'minecraft:structure_void')
SOFT = ('structurize:blocksolidsubstitution', 'minecraft:grass_block', 'minecraft:dirt', 'minecraft:coarse_dirt', 'minecraft:podzol')
SELF = re.compile(r'^(miner(mainshaft|x)|.*quarryshaft)')           # placed by the mod itself, nobody plans a plot for them
LABEL = {'agriculture': 'Farms and animals', 'craftsmanship': 'Workshops and storage', 'education': 'School, library, research',
         'fundamentals': 'Core buildings', 'infrastructure': 'Roads, fences, mine tunnels, quarries', 'military': 'Guards',
         'mystic': 'Enchanter, graveyard, nether', 'decorations': 'Decorations'}


def ground_of(b):
    """y of the layer that replaces the terrain's top block: the `groundlevel` tag, else the layer under the anchor."""
    te = bpio.te_at(b, *b.anchor)
    for e in (te or {}).get('blueprintDataProvider', {}).get('posTagMap', []):
        if any(str(n['tagName']) == 'groundlevel' for n in e['tagNameList']):
            return b.anchor[1] + int(e['tagPos']['y'])
    return b.anchor[1] - 1


def footprint(b, y0):
    """(x0, x1, z0, z1, top) of the cells that really hold blocks above the ground layer."""
    solid = [i for i, (n, _) in enumerate(b.palette) if n not in AIR and n != 'structurize:blocksolidsubstitution']
    s = set(solid)
    xs, zs, top = set(), set(), y0
    for y in range(y0, b.sy):
        base = y * b.sz * b.sx
        for i in range(b.sz * b.sx):
            if b.flat[base + i] in s:
                xs.add(i % b.sx)
                zs.add(i // b.sx)
                top = y
    return (min(xs), max(xs), min(zs), max(zs), top) if xs else None


def drive(b, g):
    """(first, last) x of the paved cells on the front edge of the ground layer, or None (plain ground there)."""
    xs = [x for x in range(b.sx) if bpio.at(b, x, g, 0)[0] not in AIR + SOFT]
    return (xs[0], xs[-1]) if xs else None


def scan(root):
    fam = collections.OrderedDict()
    many = collections.Counter()
    for r, _, fs in os.walk(root):
        for f in fs:
            m = re.match(r'^(.*?)\d\.blueprint$', f)
            if m:
                many[(r, m.group(1))] += 1
    for r, _, fs in sorted(os.walk(root)):
        for f in sorted(fs):
            if not f.endswith('.blueprint'):
                continue
            b = bpio.read(open(os.path.join(r, f), 'rb').read())
            m = re.match(r'^(.*?)(\d*)\.blueprint$', f)
            hut = bpio.at(b, *b.anchor)
            is_hut = hut[0].startswith('minecolonies:blockhut') or hut[0].endswith('quarry')
            levels = m.group(2) and (is_hut or many[(r, m.group(1))] > 1)
            base, lvl = (m.group(1), int(m.group(2))) if levels else (f[:-10], 0)
            fam.setdefault((os.path.relpath(r, root), base), {})[lvl] = (b, hut)
    out = []
    for (d, base), lv in fam.items():
        b, hut = lv[max(lv)]
        g = ground_of(b)
        fp = footprint(b, g)
        ax, ay, az = b.anchor
        out.append({
            'category': d.split('/')[0], 'folder': d, 'name': base, 'levels': sorted(lv), 'hut_block': hut[0] if 'minecolonies' in hut[0] else None,
            'lot': [b.sx, b.sz], 'height_above_ground': b.sy - 1 - g, 'built_height': fp[4] - g if fp else 0,
            'layers_below_ground_surface': g, 'hut_from_west': ax, 'hut_from_front': az, 'hut_above_ground': ay - g,
            'hut_facing': hut[1].get('facing'), 'path_on_front_edge': drive(b, g)})
    return out


def table(rows):
    o = []
    w = o.append
    w('<!-- made by scripts/minecolonies/manifest.py from the built pack; do not edit by hand -->')
    w('# Site list: room and hut position of every building')
    w('')
    w('- **Front = north side of the box** (the road side) before you turn the building. All levels of a building use the same box, so plan each')
    w('  plot once. Lots are multiples of 8 so buildings line up; the standard roads are 8 wide.')
    w('- **Wide x deep** = blocks west-east x front-back. **High** = blocks above the ground layer at the top level (keep that much air free).')
    w('- **Below** = layers under the ground layer. The ground layer itself replaces the top block of the terrain; you walk on top of it.')
    w('- **Hut block** = distance from the west edge / from the front edge of the box (0 = the edge row), standing on the ground layer.')
    w('- **Path meets the road at** = the cells of the front edge (counted from the west, 0 = first) where the paving of the lot reaches the road.')
    w('- The mine tunnels (`miner...`) and the pits (`...quarryshaft1`) are missing here on purpose: the miner and the quarry place them')
    w('  themselves. Pits hang below their quarry yard with the same footprint: simple 32 deep, medium 64 deep.')
    w('')
    for c in LABEL:
        rs = [r for r in rows if r['category'] == c and not SELF.match(r['name'])]
        if not rs:
            continue
        w('## %s (`%s/`)' % (LABEL[c], c))
        w('')
        w('| building | levels | wide x deep | high | below | hut block (west, front) | path meets the road at |')
        w('|---|---|---|---|---|---|---|')
        for r in sorted(rs, key=lambda r: (not (r['hut_block'] or '').startswith('minecolonies:blockhut') or 'field' in r['hut_block'], r['folder'], r['name'])):
            lv = r['levels']
            hut = '%d, %d' % (r['hut_from_west'], r['hut_from_front']) if r['hut_block'] else '-'
            pd = r['path_on_front_edge']
            w('| %s | %s | %d x %d | %d | %d | %s | %s |' % (r['name'], '-' if lv == [0] else '%d-%d' % (lv[0], lv[-1]) if len(lv) > 1 else lv[0],
                                                         r['lot'][0], r['lot'][1], r['height_above_ground'], r['layers_below_ground_surface'], hut,
                                                              '-' if not pd else 'all along' if pd == (0, r['lot'][0] - 1) else '%d-%d' % pd))
        w('')
    return '\n'.join(o)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('root')
    ap.add_argument('--md')
    ap.add_argument('--json')
    a = ap.parse_args()
    rows = scan(a.root)
    md = table(rows)
    if a.md:
        open(a.md, 'w').write(md + '\n')
    if a.json:
        json.dump(rows, open(a.json, 'w'), indent=1)
    if not a.md and not a.json:
        print(md)
    print(len(rows), 'buildings and pieces', file=sys.stderr)


if __name__ == '__main__':
    main()
