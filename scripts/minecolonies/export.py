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

PACK_NAME = 'US Military Base'            # the pack's key in the game; never rename it once players use the pack
PLACEHOLDERS = (KEEP, SOLID, FLUID, 'structurize:blocktagsubstitution')
# Block-entity type per hut block (minecolonies TileEntityInitializer): every hut is "colonybuilding" except these two.
HUT_TE_ID = {'minecolonies:blockhutwarehouse': 'minecolonies:warehouse',
             'minecolonies:blockhutenchanter': 'minecolonies:enchanter'}


def _pos(x, y, z):
    c = Compound()
    c['x'], c['y'], c['z'] = Int(x), Int(y), Int(z)
    return c


def hut_block_entity(schematic_name, corner1, corner2, tags, te_id='minecolonies:colonybuilding', pack=PACK_NAME):
    """Block-entity NBT of the hut block at the anchor: the minimal form the mods need
    (docs/minecolonies/R1-mechanics.md B2/B5): id + blueprintDataProvider {schematicName, corner1, corner2, posTagMap}
    + the pack name (without it a tag on the hut block itself would be read as an old-style pack name until the
    builder overwrites it, R2-buildings.md G11).
    The building level is read from the LAST character of schematicName, which must equal the file base name.
    corner1/corner2: box corners relative to the anchor. tags: {(dx, dy, dz) relative to the anchor: [names]}."""
    te = Compound()
    te['id'] = String(te_id)
    te['pack'] = String(pack)
    dp = Compound()
    dp['schematicName'] = String(schematic_name)
    dp['corner1'], dp['corner2'] = _pos(*corner1), _pos(*corner2)
    ptm = List([], 10)
    for (dx, dy, dz) in sorted(tags):
        e = Compound()
        e['tagPos'] = _pos(dx, dy, dz)
        e['tagNameList'] = List([Compound({'tagName': String(n)}) for n in tags[(dx, dy, dz)]], 10)
        ptm.append(e)
    dp['posTagMap'] = ptm
    te['blueprintDataProvider'] = dp
    return te


def child_hut_te(schematic_name, te_id='minecolonies:colonybuilding', pack=PACK_NAME):
    """Block entity for a hut block INSIDE another building's blueprint (e.g. the barracks towers of a barracks).
    schematic_name '<base>0' = an unbuilt child: the builder later builds <parent folder>/<base>1.blueprint there,
    turned by the difference between this hut's facing and the facing of the hut in <base>1.blueprint
    (R1-mechanics.md B6). Use with canvas.te(x, y, z, child_hut_te('barrackstower0'))."""
    return hut_block_entity(schematic_name, (0, 0, 0), (0, 0, 0), {}, te_id, pack)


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
        # Upgrade clean-up. Above the ground a block of a lower level that this level no longer draws is removed (air).
        # In the ground layer and below it, air would dig a trench where a lower level had paving: there the cell
        # becomes the solid placeholder, which keeps a sound floor block (the old paving) and fills anything else.
        gy = (getattr(c, 'ground_y', 0) or 0) - lo[1]
        for p in lower_real:
            if p not in cells:
                cells[p] = AIR if p[1] > gy else SOLID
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
        # Build-tool height: without a 'groundlevel' tag the layer directly under the hut block is taken as the ground
        # surface (R1-mechanics.md C2). A hut block that does not stand on the ground floor needs the tag on our
        # ground layer, or the whole building would be offered sunk into / floating over the terrain.
        g = getattr(c, 'ground_y', 0) or 0
        hut_y = anchor[1] + lo[1]
        if hut_y - 1 != g and not any('groundlevel' in names for names in tags.values()):
            tags.setdefault((0, g - hut_y, 0), []).append('groundlevel')
        tes = []
        for p, nbt in c.tes.items():
            q = (p[0] - lo[0], p[1] - lo[1], p[2] - lo[2])
            if q != anchor:
                tes.append((q, nbt))
        hut_name = cells[anchor].split('[', 1)[0]
        if not (hut_name.startswith('minecolonies:blockhut') or hut_name.endswith('quarry')):
            raise ValueError('%s: the hut position holds %s, not a hut block' % (fname, hut_name))
        tes.append((anchor, hut_block_entity('%s%d' % (base_name, n), corner1, corner2, tags,
                                             HUT_TE_ID.get(hut_name, 'minecolonies:colonybuilding'), pack_name)))
        # the name tag is the base name without extension, as in every official blueprint (SchemFixerUtil keeps
        # it equal to the hut's schematicName)
        root = bpio.build(size, cells, tes, anchor, fname[:-len('.blueprint')], required_mods, architects, fill=KEEP)
        path = os.path.join(pack_dir, rel_dir, fname)
        bpio.write(path, root)
        solid = [p for p, st in cells.items() if real_block(st)]
        infos[n] = {'path': rel_path, 'size': size, 'anchor': anchor, 'tags': tags, 'blocks': len(solid),
                    # layers of the box at and below the walking surface's ground blocks (what goes into the ground)
                    'ground_layers': g - lo[1] + 1,
                    # the part of the box this level really builds in, box coordinates (min corner, max corner)
                    'used': (tuple(min(p[i] for p in solid) for i in range(3)),
                             tuple(max(p[i] for p in solid) for i in range(3)))}
    return infos


def write_decoration(pack_dir, rel_dir, name, canvas, anchor=None, architects=('adamtradii', 'Claude'),
                     required_mods=('structurize',)):
    """A plain blueprint without a hut block. anchor: canvas position used as the placement point
    (default: centre of the bottom layer)."""
    if anchor is not None and tuple(anchor) not in canvas.blocks:
        canvas.blocks[tuple(anchor)] = AIR           # the anchor must lie inside the box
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
    root = bpio.build(size, cells, tes, anc, fname[:-len('.blueprint')], required_mods, architects, fill=KEEP)
    bpio.write(os.path.join(pack_dir, rel_dir, fname), root)
    return {'path': (rel_dir + '/' if rel_dir else '') + fname, 'size': size, 'anchor': anc}
