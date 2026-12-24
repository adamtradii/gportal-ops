"""Generate the whole style pack folder from the building modules.

Usage: python3 build_pack.py <out dir> [--only name,name] [--no-clean]
  <out dir>/usmilitarybase/ is (re)written: pack.json, pack image, category icons, every blueprint.

A building module (scripts/minecolonies/buildings/*.py) exposes
    BUILDINGS = [ {'name': 'residence', 'hut': 'citizen', 'dir': 'fundamentals', 'levels': 5,
                   'build': function(level) -> Canvas, ...}, ... ]
    DECORATIONS = [ {'name': 'flagpole', 'dir': 'decorations/base', 'build': function() -> Canvas}, ... ]
See docs/MINECOLONIES-PACK.md for the contract.
"""
import importlib
import json
import os
import pkgutil
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import export  # noqa: E402
import icons  # noqa: E402

PACK_FOLDER = 'usmilitarybase'
PACK_NAME = export.PACK_NAME      # 'US Military Base'
PACK_VERSION = 1
PACK_JSON = {
    'name': PACK_NAME,
    'icon': 'usmilitarybase.png',
    'authors': ['adamtradii', 'Claude'],
    'desc': 'A US military base in the look of the airbase: green terracotta walls on a cyan base course, '
            'green concrete roofs, polished deepslate trim, gray glass, hazard stripes and floodlights.',
    'mods': ['structurize', 'minecolonies'],
    'version': PACK_VERSION,
    'pack-format': 1,
}
# hut name (file base name) -> MineColonies building type id (block entity "type"); read from the mod, see docs.
CATEGORIES = ['fundamentals', 'agriculture', 'craftsmanship', 'education', 'military', 'mystic', 'infrastructure',
              'decorations', 'walls']


def load_modules(only=None):
    import buildings
    mods = []
    for m in sorted(pkgutil.iter_modules(buildings.__path__), key=lambda m: m.name):
        mods.append(importlib.import_module('buildings.' + m.name))
    blds, decos = [], []
    for mod in mods:
        for b in getattr(mod, 'BUILDINGS', []):
            b = dict(b)
            b['module'] = mod.__name__
            if only is None or b['name'] in only:
                blds.append(b)
        for d in getattr(mod, 'DECORATIONS', []):
            d = dict(d)
            d['module'] = mod.__name__
            if only is None or d['name'] in only:
                decos.append(d)
    return blds, decos


def build(out_dir, only=None, clean=True, quiet=False):
    pack_dir = os.path.join(out_dir, PACK_FOLDER)
    if clean and os.path.isdir(pack_dir):
        shutil.rmtree(pack_dir)
    os.makedirs(pack_dir, exist_ok=True)
    with open(os.path.join(pack_dir, 'pack.json'), 'w') as f:
        json.dump(PACK_JSON, f, indent=2)
        f.write('\n')
    icons.write_pack_icons(pack_dir, PACK_JSON['icon'], CATEGORIES)
    blds, decos = load_modules(only)
    manifest = {'pack': PACK_NAME, 'version': PACK_VERSION, 'buildings': [], 'decorations': []}
    seen = {}
    for b in blds:
        levels = {}
        for n in range(1, b['levels'] + 1):
            c = b['build'](n)
            c.connect()
            levels[n] = c
        infos = export.write_building(pack_dir, PACK_NAME, b['dir'], b['name'], levels,
                                      building_type=b.get('type') or ('minecolonies:' + b['hut']))
        for n, i in infos.items():
            base = os.path.basename(i['path'])
            if base in seen:
                raise ValueError('file name %s used twice (%s and %s)' % (base, seen[base], b['module']))
            seen[base] = b['module']
        manifest['buildings'].append({'name': b['name'], 'hut': b['hut'], 'dir': b['dir'], 'module': b['module'],
                                      'title': b.get('title', ''), 'box': list(infos[1]['size']), 'hut_at': list(infos[1]['anchor']), 'front': 'south',
                                      'layers_below_walk': infos[1]['ground_layers'],
                                      'levels': {str(n): {'path': i['path'], 'size': list(i['size']),
                                                          'anchor': list(i['anchor']), 'blocks': i['blocks'],
                                                          'used': [list(i['used'][0]), list(i['used'][1])]}
                                                 for n, i in infos.items()}})
        if not quiet:
            i1 = infos[1]
            print('%-16s %-28s box %s  blocks %s' % (b['name'], b['dir'], 'x'.join(map(str, i1['size'])),
                                                    '/'.join(str(infos[n]['blocks']) for n in sorted(infos))))
    for d in decos:
        c = d['build']()
        c.connect()
        i = export.write_decoration(pack_dir, d['dir'], d['name'], c, anchor=c.hut)
        base = os.path.basename(i['path'])
        if base in seen:
            raise ValueError('file name %s used twice' % base)
        seen[base] = d['module']
        manifest['decorations'].append({'name': d['name'], 'dir': d['dir'], 'module': d['module'], 'title': d.get('title', ''),
                                        'path': i['path'], 'size': list(i['size'])})
        if not quiet:
            print('%-16s %-28s box %s' % (d['name'], d['dir'], 'x'.join(map(str, i['size']))))
    with open(os.path.join(out_dir, 'manifest.json'), 'w') as f:
        json.dump(manifest, f, indent=1)
    return pack_dir, manifest


if __name__ == '__main__':
    a = sys.argv[1:]
    only = None
    if '--only' in a:
        only = set(a[a.index('--only') + 1].split(','))
    build(a[0], only, clean='--no-clean' not in a)
