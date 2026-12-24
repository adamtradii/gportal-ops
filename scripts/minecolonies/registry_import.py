"""Turn the lab server's registry dump into the data files the generator and the validator read.

    python3 registry_import.py <registry.json from `lab registry <file>`>

The dump comes from a NeoForge 21.1.268 server with the colony mods of the target pack (minecolonies 1.1.1368,
structurize 1.0.832, domum_ornamentum 1.0.231, multipiston 1.2.58, blockui), so every id, property and value in the
data files is read out of the game, none is typed in by hand.

Writes into data/:
  blockinfo.json   per block: collision ('full' | 'partial' | 'empty' | 'varies'), collision_default, light,
                   light_default, light_max, opaque, gravity, sturdy_top, needs_support, replaceable, be;
                   blocks whose values depend on the state carry 'ps': {field: {state key: value}} for the states
                   that differ from the default state (state key = 'prop=value,...' sorted by property name)
  mod_blocks.json  {'blocks': {id: {'p': {property: [values]}, 'd': {property: default}, 'be': bool}}} for every
                   non-vanilla block (the canvas refuses ids and properties that are not in a registry file)
  full_cubes.json  ids whose collision shape is the full cube in every state (fences, panes and walls connect to them)
and prints how the vanilla file data/vanilla_blocks_1.21.1.json compares with the dump.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')
FIELDS = ('collision', 'light', 'opaque', 'sturdy_top', 'needs_support')


def main(path):
    with open(path) as f:
        reg = json.load(f)
    blocks = reg['blocks']
    info, mod, full = {}, {}, []
    for name in sorted(blocks):
        b = blocks[name]
        row = {'collision': b['collision'], 'collision_default': b['collision_default'], 'light': b['light_default'],
               'light_default': b['light_default'], 'light_max': b['light_max'], 'opaque': bool(b['opaque']),
               'gravity': bool(b.get('gravity') or b.get('fallable')), 'sturdy_top': bool(b['sturdy_top_default']),
               'needs_support': bool(b['needs_support_default']), 'replaceable': bool(b['replaceable']),
               'be': bool(b['has_block_entity'])}
        if b.get('fluid'):
            row['fluid'] = True
        ps = b.get('per_state')
        if ps:
            default_key = ','.join('%s=%s' % (k, b['default'][k]) for k in sorted(b['default']))
            base = ps.get(default_key)
            if base is None:
                raise SystemExit('%s: default state %r not in per_state' % (name, default_key))
            sparse = {}
            for key, vals in ps.items():
                for fld in FIELDS:
                    if fld in vals and vals[fld] != base.get(fld):
                        sparse.setdefault(fld, {})[key] = vals[fld]
            if sparse:
                row['ps'] = sparse
        info[name] = row
        if not name.startswith('minecraft:'):
            mod[name] = {'p': b['properties'], 'd': b['default'], 'be': bool(b['has_block_entity'])}
        if b['collision'] == 'full':
            full.append(name)

    def dump(fname, obj):
        p = os.path.join(DATA, fname)
        with open(p, 'w') as f:
            json.dump(obj, f, sort_keys=True, separators=(',', ':'))
            f.write('\n')
        print('%-18s %8d bytes' % (fname, os.path.getsize(p)))

    dump('blockinfo.json', info)
    dump('mod_blocks.json', {'source': 'lab registry dump, NeoForge 21.1.268 + minecolonies 1.1.1368 stack', 'blocks': mod})
    dump('full_cubes.json', sorted(full))
    # entity / item / block-entity ids for look-ups by the design helpers (never guess an id: grep this file)
    dump('ids.json', {'items': sorted(reg.get('items', [])), 'entity_types': sorted(reg.get('entity_types', [])),
                      'block_entity_types': sorted(reg.get('block_entity_types', [])),
                      'block_entity_of': {n: blocks[n]['block_entity_type'] for n in sorted(blocks)
                                          if blocks[n].get('block_entity_type')},
                      'block_tags': reg.get('block_tags', {})})

    # compare the vanilla registry file the canvas uses with what the server reports
    vp = os.path.join(DATA, 'vanilla_blocks_1.21.1.json')
    with open(vp) as f:
        van = json.load(f)
    van = van.get('blocks', van)
    diffs = 0
    for name, b in blocks.items():
        if not name.startswith('minecraft:'):
            continue
        v = van.get(name)
        if v is None:
            print('MISSING in vanilla file: %s' % name)
            diffs += 1
            continue
        vp_ = v.get('p', v.get('properties', {}))
        if {k: sorted(x) for k, x in vp_.items()} != {k: sorted(x) for k, x in b['properties'].items()}:
            print('PROPERTIES differ: %s  file %r  game %r' % (name, vp_, b['properties']))
            diffs += 1
        vd = v.get('d', v.get('default', {}))
        if vd != b['default']:
            print('DEFAULT differs: %s  file %r  game %r' % (name, vd, b['default']))
            diffs += 1
    extra = [n for n in van if n not in blocks]
    print('vanilla blocks in the game: %d, in the file: %d, differences: %d, only in the file: %d %s'
          % (sum(1 for n in blocks if n.startswith('minecraft:')), len(van), diffs, len(extra), extra[:5]))
    print('blocks: %d (%d full cubes, %d with state-dependent values), mod blocks: %d'
          % (len(info), len(full), sum(1 for r in info.values() if 'ps' in r), len(mod)))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    main(sys.argv[1])
