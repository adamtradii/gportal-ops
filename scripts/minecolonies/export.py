"""Turn Canvases into Structurize blueprints (one file per building level) with the MineColonies hut data.

A building = {level: Canvas}. All levels of a building share ONE bounding box and ONE hut position, so an upgrade
drops exactly onto the previous level. Cells a level does not set become `structurize:blocksubstitution`
(the builder leaves the world alone there), except cells a LOWER level built: those are cleared to air so
nothing of the old level survives an upgrade by accident.
"""
import os

import bpio
import nbtio
from nbtio import Byte, Int, String, Compound, List
from canvas import Canvas, AIR, KEEP, SOLID, FLUID, parse

PLACEHOLDERS = (KEEP, SOLID, FLUID, 'structurize:blocktagsubstitution')
# Block-entity type per hut block (minecolonies TileEntityInitializer): every hut is "colonybuilding" except these two.
HUT_TE_ID = {'minecolonies:blockhutwarehouse': 'minecolonies:warehouse',
             'minecolonies:blockhutenchanter': 'minecolonies:enchanter'}


def hut_block_entity(building_type, pack_name, rel_path, schematic_name, corner1, corner2, tags,
                     te_id='minecolonies:colonybuilding'):
    """Block-entity NBT of the hut block at the anchor, as the official blueprints carry it.

    corner1/corner2: box corners relative to the anchor. tags: {(dx, dy, dz) relative to the anchor: [names]}."""
    te = Compound()
    te['id'] = String(te_id)
    te['type'] = String(building_type)
    te['pack'] = String(pack_name)
    te['path'] = String(rel_path)
    te['mirror'] = Byte(0)
    te['version'] = Int(0)
    dp = Compound()
    c1 = Compound(); c1['x'], c1['y'], c1['z'] = Int(corner1[0]), Int(corner1[1]), Int(corner1[2])
    c2 = Compound(); c2['x'], c2['y'], c2['z'] = Int(corner2[0]), Int(corner2[1]), Int(corner2[2])
    dp['corner1'], dp['corner2'] = c1, c2
    dp['schematicName'] = String(schematic_name)
    dp['pack'] = String(pack_name)
    dp['path'] = String(rel_path)
    ptm = List([], 10)
    for (dx, dy, dz) in sorted(tags):
        e = Compound()
        tp = Compound(); tp['x'], tp['y'], tp['z'] = Int(dx), Int(dy), Int(dz)
        e['tagPos'] = tp
        e['tagNameList'] = List([Compound({'tagName': String(n)}) for n in tags[(dx, dy, dz)]], 10)
        ptm.append(e)
    dp['posTagMap'] = ptm
    te['blueprintDataProvider'] = dp
    return te


def common_box(canvases, margin=0):
    lo = [10 ** 9] * 3
    hi = [-10 ** 9] * 3
    for c in canvases:
        a, b = c.bounds()
        for i in range(3):
            lo[i] = min(lo[i], a[i] - (margin if i != 1 else 0))
            hi[i] = max(hi[i], b[i] + (margin if i != 1 else 0))
    return tuple(lo), tuple(hi)


def real_block(state):
    return state is not None and state != AIR and state not in PLACEHOLDERS


def finalize_levels(levels):
    """levels: {n: Canvas}. Returns {n: {(x,y,z): state}} in box coordinates plus box info.
    Adds the upgrade clean-up (air where a lower level had real blocks) and fills the rest with KEEP."""
    order = sorted(levels)
    lo, hi = common_box([levels[n] for n in order])
    size = tuple(hi[i] - lo[i] + 1 for i in range(3))
    hut = levels[order[0]].hut
    for n in order:
        if levels[n].hut != hut:
            raise ValueError('hut block moves between levels: %r at level %d vs %r' % (levels[n].hut, n, hut))
    if hut is None:
        raise ValueError('no hut position set')
    out = {}
    lower_real = set()
    for n in order:
        c = levels[n]
        cells = {}
        for p, st in c.blocks.items():
            cells[(p[0] - lo[0], p[1] - lo[1], p[2] - lo[2])] = st
        for p in lower_real:
            if p not in cells:
                cells[p] = AIR
        out[n] = cells
        lower_real |= {p for p, st in cells.items() if real_block(st)}
    anchor = (hut[0] - lo[0], hut[1] - lo[1], hut[2] - lo[2])
    return out, size, anchor, lo


def write_building(pack_dir, pack_name, rel_dir, base_name, levels, building_type, architects=('adamtradii', 'Claude'),
                   required_mods=('minecolonies', 'structurize'), extra_tags=None):
    """Write <pack_dir>/<rel_dir>/<base_name><level>.blueprint for every level. Returns info per level."""
    cells_by_level, size, anchor, lo = finalize_levels(levels)
    corner1 = (-anchor[0], -anchor[1], -anchor[2])
    corner2 = (size[0] - 1 - anchor[0], size[1] - 1 - anchor[1], size[2] - 1 - anchor[2])
    infos = {}
    os.makedirs(os.path.join(pack_dir, rel_dir), exist_ok=True)
    for n, cells in sorted(cells_by_level.items()):
        c = levels[n]
        fname = '%s%d.blueprint' % (base_name, n)
        rel_path = (rel_dir + '/' if rel_dir else '') + fname
        tags = {}
        for p, names in c.tags.items():
            rel = (p[0] - lo[0] - anchor[0], p[1] - lo[1] - anchor[1], p[2] - lo[2] - anchor[2])
            tags[rel] = list(names)
        if extra_tags:
            for rel, names in extra_tags.items():
                tags.setdefault(rel, []).extend(names)
        tes = []
        for p, nbt in c.tes.items():
            q = (p[0] - lo[0], p[1] - lo[1], p[2] - lo[2])
            if q != anchor:
                tes.append((q, nbt))
        hut_name = cells[anchor].split('[', 1)[0]
        if not (hut_name.startswith('minecolonies:blockhut') or hut_name.endswith('quarry')):
            raise ValueError('%s: the hut position holds %s, not a hut block' % (fname, hut_name))
        tes.append((anchor, hut_block_entity(building_type, pack_name, rel_path, '%s%d' % (base_name, n), corner1, corner2,
                                             tags, HUT_TE_ID.get(hut_name, 'minecolonies:colonybuilding'))))
        root = bpio.build(size, cells, tes, anchor, fname, required_mods, architects, fill=KEEP)
        path = os.path.join(pack_dir, rel_dir, fname)
        bpio.write(path, root)
        infos[n] = {'path': rel_path, 'size': size, 'anchor': anchor, 'tags': tags,
                    'blocks': sum(1 for st in cells.values() if real_block(st))}
    return infos


def write_decoration(pack_dir, rel_dir, name, canvas, anchor=None, architects=('adamtradii', 'Claude'),
                     required_mods=('structurize',)):
    """A plain blueprint without a hut block. anchor: canvas position used as the placement point
    (default: centre of the bottom layer)."""
    lo, hi = canvas.bounds()
    size = tuple(hi[i] - lo[i] + 1 for i in range(3))
    cells = {(p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]): st for p, st in canvas.blocks.items()}
    if anchor is None:
        anc = (size[0] // 2, 0, size[2] // 2)
    else:
        anc = (anchor[0] - lo[0], anchor[1] - lo[1], anchor[2] - lo[2])
    tes = [((p[0] - lo[0], p[1] - lo[1], p[2] - lo[2]), nbt) for p, nbt in canvas.tes.items()]
    os.makedirs(os.path.join(pack_dir, rel_dir), exist_ok=True)
    fname = name + '.blueprint'
    root = bpio.build(size, cells, tes, anc, fname, required_mods, architects, fill=KEEP)
    bpio.write(os.path.join(pack_dir, rel_dir, fname), root)
    return {'path': (rel_dir + '/' if rel_dir else '') + fname, 'size': size, 'anchor': anc}
