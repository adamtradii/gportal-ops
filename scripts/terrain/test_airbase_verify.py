#!/usr/bin/env python3
"""Unit tests of airbase_verify.py with tiny synthetic worlds: a passing and a failing case for every check added for the
yard-road design.  Run: python3 test_airbase_verify.py   (no world data needed; two optional tests use lab files when they exist)"""
import gzip, json, os, sys, tempfile, unittest
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import airbase_verify as av

AIR = 'minecraft:air'
PD = 'minecraft:polished_deepslate'
SLAB = 'minecraft:polished_deepslate_slab[type=bottom,waterlogged=false]'
KERB = 'minecraft:smooth_stone'
WALL = 'minecraft:polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]'
LIGHT = 'minecraft:sea_lantern'
STONE = 'minecraft:stone'
GRASS = 'minecraft:grass_block[snowy=false]'
MT = 'torchmaster:megatorch[waterlogged=false]'
MTW = 'torchmaster:megatorch[waterlogged=true]'

def load(p):
    with open(p) as f: return json.load(f)
def save(p, d):
    with open(p, 'w') as f: json.dump(d, f)

def mkvol(cells, pad=3, box=None):
    """{(x, y, z): state} -> Vol over the bounding box of the cells (or box) plus pad, air elsewhere"""
    ks = list(cells)
    if box is None:
        box = (min(k[0] for k in ks), max(k[0] for k in ks), min(k[1] for k in ks), max(k[1] for k in ks), min(k[2] for k in ks), max(k[2] for k in ks))
    x0, x1, y0, y1, z0, z1 = box[0] - pad, box[1] + pad, box[2] - pad, box[3] + pad, box[4] - pad, box[5] + pad
    states = [AIR]; ix = {AIR: 0}
    a = np.zeros((y1 - y0 + 1, z1 - z0 + 1, x1 - x0 + 1), np.int16)
    for (x, y, z), s in cells.items():
        if s not in ix: ix[s] = len(states); states.append(s)
        a[y - y0, z - z0, x - x0] = ix[s]
    return av.Vol(a, x0, y0, z0, states)

def struct(blocks, palette, size):
    """a structure NBT as the reader returns it"""
    return {'size': list(size), 'palette': [{'Name': n, **({'Properties': p} if p else {})} for n, p in palette],
            'blocks': [{'pos': list(p), 'state': s} for p, s in blocks]}

# ---------------------------------------------------------------- small pieces
class Basics(unittest.TestCase):
    def test_megatorch_cells_are_the_twelve_of_the_design(self):
        c = av.megatorch_cells()
        self.assertEqual(len(c), 12); self.assertEqual(len(set(c)), 12)
        self.assertEqual([q for q in c if q[0] == -1028], [(-1028, 70, z) for z in (4632, 4688, 4744, 4800, 4856, 4912, 4968, 5024)])
        self.assertEqual([q for q in c if q[0] == -1127], [(-1127, 70, z) for z in (4744, 4800, 4856, 4912)])

    def test_state_helpers(self):
        self.assertEqual(av.parse_state('a:b[x=1,y=2]'), ('a:b', {'x': '1', 'y': '2'}))
        self.assertEqual(av.parse_state('a:b'), ('a:b', {}))
        self.assertEqual(av.state_diff(WALL, WALL), set())
        self.assertEqual(av.state_diff(WALL, WALL.replace('north=none', 'north=low')), {'north'})
        self.assertIsNone(av.state_diff(WALL, PD))
        self.assertEqual(av.state_diff('minecraft:polished_deepslate_wall', WALL), set())          # only listed properties are compared
        self.assertEqual(av.top_offset(SLAB), 0.5); self.assertEqual(av.top_offset(PD), 1.0)
        self.assertEqual(av.top_offset('minecraft:smooth_stone_slab[type=top,waterlogged=false]'), 1.0)
        self.assertTrue(av.is_support(STONE)); self.assertTrue(av.is_support('create:industrial_iron_block'))
        for s in (AIR, 'minecraft:water[level=0]', 'minecraft:short_grass', SLAB, WALL, 'minecraft:oak_leaves[distance=1,persistent=false,waterlogged=false]', 'biomesoplenty:sprout'):
            self.assertFalse(av.is_support(s), s)
        for n in ('biomesoplenty:sprout', 'biomesoplenty:reed', 'biomesoplenty:yellow_maple_leaf_pile', 'farmersdelight:wild_onions', 'minecraft:amethyst_block',
                  'minecraft:amethyst_cluster', 'molten_vents:dormant_molten_ochrum', 'mekanism:tin_ore', 'minecraft:grass_block', 'minecraft:water'):
            self.assertTrue(av.is_natural(n), n)
        for n in ('minecraft:cobblestone', 'create:industrial_iron_block', 'create:cut_crimsite', 'minecraft:carved_pumpkin', 'minecraft:spruce_stairs', 'torchmaster:megatorch',
                  'minecraft:polished_deepslate', 'minecraft:farmland', 'minecraft:stripped_oak_wood'):
            self.assertFalse(av.is_natural(n), n)
        self.assertTrue(av.is_passable('biomesoplenty:sprout')); self.assertFalse(av.is_passable('minecraft:pumpkin')); self.assertFalse(av.is_passable('minecraft:grass_block'))

    def test_vol(self):
        v = mkvol({(5, 10, 7): STONE, (6, 10, 7): MT})
        self.assertEqual(v.state(5, 10, 7), STONE); self.assertEqual(v.state(5, 11, 7), AIR)
        self.assertIsNone(v.state(500, 10, 7))
        self.assertEqual(v.idx([5, 500], [10, 10], [7, 7]).tolist()[1], -1)
        self.assertEqual(v.find((0, 20, 0, 20, 0, 20), lambda s: s.startswith('torchmaster:')), [(6, 10, 7, MT)])

    def test_pack_commands_behind_execute_are_read(self):
        place, sets = av.pack_commands(['execute unless score tplok terra matches 1 run place template terra:military_airbase_rot -1132 69 4600 none',
                                        'place template terra:military_airbase_rot -1132 69 4600 none', 'place template terra:military_airbase -969 69 4600 clockwise_90',
                                        'execute if block -1028 70 4632 minecraft:air run setblock -1028 70 4632 torchmaster:megatorch[waterlogged=false]',
                                        'setblock 1 2 3 minecraft:stone', 'execute if block 1 2 3 minecraft:stone run say setblock here', 'say place template later'])
        self.assertEqual(place, [('place', 'template', 'terra:military_airbase', '-969', '69', '4600', 'clockwise_90'),
                                 ('place', 'template', 'terra:military_airbase_rot', '-1132', '69', '4600', 'none')])
        self.assertEqual(sets, {(-1028, 70, 4632): 'torchmaster:megatorch[waterlogged=false]', (1, 2, 3): 'minecraft:stone'})
        self.assertEqual(av.pack_commands(['place template a:b 1 2 3'])[0], [('place', 'template', 'a:b', '1', '2', '3')])

    def test_boxes_from_the_json_files(self):
        t = av.tunnel_boxes({'tunnels': [{'id': 'T9', 'boxes_x0_x1_z0_z1': [[-10, 9, 0, 50], [-11, 8, 51, 60]], 'floor_block_y': 68, 'roof_block_y': 79}]})
        self.assertEqual(t, [('T9', (-10, 9, 68, 79, 0, 50)), ('T9', (-11, 8, 68, 79, 51, 60))])
        p = av.protected_boxes([{'x0': 1, 'y0': 2, 'z0': 3, 'x1': 4, 'y1': 5, 'z1': 6, 'what': '48 x offroad:borehead_contraption_entity (entity)', 'kind': 'owner'},
                                {'x0': 1, 'y0': 2, 'z0': 3, 'x1': 4, 'y1': 5, 'z1': 6, 'what': 'megatorch', 'kind': 'owner'}])
        self.assertEqual(p[0]['box'], (1, 4, 2, 5, 3, 6)); self.assertEqual(p[0]['entity'], av.WHEEL); self.assertIsNone(p[1]['entity'])

    @unittest.skipUnless(os.path.exists(av.S_DEFAULT + '/tunnels/tunnels.json') and os.path.exists('/home/user/wt-audit/docs/airbase/protected.json'), 'lab files not here')
    def test_real_json_files_parse(self):
        t = av.tunnel_boxes(load(av.S_DEFAULT + '/tunnels/tunnels.json'))
        self.assertEqual({n for n, _ in t}, {'T1', 'T2', 'T3'})
        self.assertIn(('T3', (-1302, -1197, 68, 79, 4850, 4869)), t)
        p = av.protected_boxes(load('/home/user/wt-audit/docs/airbase/protected.json'))
        self.assertEqual(sum(1 for q in p if q['entity'] == av.WHEEL), 2)

# ---------------------------------------------------------------- V1 template
class Template(unittest.TestCase):
    PAL = [('minecraft:gray_concrete', None), ('minecraft:ladder', {'facing': 'north', 'waterlogged': 'false'}),
           ('minecraft:polished_deepslate_wall', {'east': 'none', 'north': 'none', 'south': 'none', 'up': 'true', 'waterlogged': 'false', 'west': 'none'}),
           ('minecraft:barrel', {'facing': 'east', 'open': 'false'}), ('minecraft:grass_block', {'snowy': 'false'}),
           ('minecraft:iron_bars', {'east': 'true', 'north': 'false', 'south': 'false', 'waterlogged': 'false', 'west': 'true'}),
           ('minecraft:spruce_log', {'axis': 'x'})]
    T = struct([((0, 0, 0), 0), ((3, 0, 0), 4), ((3, 1, 0), 1), ((0, 1, 2), 2), ((1, 1, 1), 3), ((2, 1, 1), 5), ((2, 0, 1), 6)], PAL, (4, 2, 3))

    def world(self, pos=av.ORIG_POS, rot=av.ORIG_ROT, change=None, extra=None):
        wx, wy, wz, st, exp = av.template_world(self.T, pos, rot)
        cells = {(int(a), int(b), int(c)): av.fmt_state(*exp[i]) for a, b, c, i in zip(wx, wy, wz, st)}
        cells.update(change or {}); cells.update(extra or {})
        return mkvol(cells, box=av.template_box(self.T, pos, rot)), (wx, wy, wz, st, exp)

    def test_rotation_rule(self):
        r = av.rotate_props
        self.assertEqual(r('minecraft:ladder', {'facing': 'north'}, 1), {'facing': 'east'})
        self.assertEqual(r('minecraft:ladder', {'facing': 'west'}, 1), {'facing': 'north'})
        self.assertEqual(r('minecraft:ladder', {'facing': 'north'}, 2), {'facing': 'south'})
        self.assertEqual(r('minecraft:ladder', {'facing': 'north'}, 3), {'facing': 'west'})
        self.assertEqual(r('minecraft:barrel', {'facing': 'up'}, 1), {'facing': 'up'})
        self.assertEqual(r('minecraft:spruce_log', {'axis': 'x'}, 1), {'axis': 'z'})
        self.assertEqual(r('minecraft:spruce_log', {'axis': 'x'}, 2), {'axis': 'x'})
        self.assertEqual(r('minecraft:spruce_log', {'axis': 'y'}, 1), {'axis': 'y'})
        self.assertEqual(r('minecraft:iron_bars', {'east': 'true', 'north': 'false', 'south': 'false', 'west': 'true'}, 1),
                         {'east': 'false', 'north': 'true', 'south': 'true', 'west': 'false'})
        self.assertEqual(r('minecraft:x_wall', {'east': 'none', 'north': 'low', 'south': 'none', 'west': 'tall', 'up': 'true'}, 1),
                         {'east': 'low', 'north': 'tall', 'south': 'none', 'west': 'none', 'up': 'true'})
        self.assertEqual(r('minecraft:oak_sign', {'rotation': '14'}, 1), {'rotation': '2'})
        self.assertEqual(r('minecraft:rail', {'shape': 'north_south'}, 1), {'shape': 'east_west'})
        self.assertEqual(r('minecraft:rail', {'shape': 'south_east'}, 1), {'shape': 'south_west'})
        self.assertEqual(r('minecraft:rail', {'shape': 'ascending_east'}, 1), {'shape': 'ascending_south'})
        self.assertEqual(r('minecraft:ladder', {'facing': 'north'}, 0), {'facing': 'north'})

    @unittest.skipUnless(os.path.exists(av.S_DEFAULT + '/template/final/proof/rotate_CLOCKWISE_90.tsv'), 'the game\'s own rotation table is not here')
    def test_rotation_rule_equals_the_games_own_rotate_for_the_schematic(self):
        n = 0
        with open(av.S_DEFAULT + '/template/final/proof/rotate_CLOCKWISE_90.tsv') as fh: lines = fh.readlines()
        for line in lines:
            f = line.rstrip('\n').split('\t')
            if len(f) < 4 or not f[0].endswith('STATE'): continue
            a, b = (q.replace('{', '[').replace('}', ']') for q in f[2:4])
            name, props = av.parse_state(a)
            self.assertEqual(av.fmt_state(name, av.rotate_props(name, props, 1)), av.fmt_state(*av.parse_state(b)), a); n += 1
        self.assertGreaterEqual(n, 66)

    def test_mapping_of_both_placement_forms(self):
        wx, wy, wz, st, exp = av.template_world(self.T, (-969, 69, 4600), 'clockwise_90')         # (sx, sy, sz) -> (-969 - sz, 69 + sy, 4600 + sx)
        self.assertEqual(list(zip(wx.tolist(), wy.tolist(), wz.tolist()))[:4], [(-969, 69, 4600), (-969, 69, 4603), (-969, 70, 4603), (-971, 70, 4600)])
        self.assertEqual(exp[1], ('minecraft:ladder', {'facing': 'east', 'waterlogged': 'false'}))
        wx, wy, wz, st, exp = av.template_world(self.T, (-1132, 69, 4600), 'none')                 # (lx, ly, lz) -> (-1132 + lx, 69 + ly, 4600 + lz)
        self.assertEqual(list(zip(wx.tolist(), wy.tolist(), wz.tolist()))[3], (-1132, 70, 4602))
        self.assertEqual(exp[1][1]['facing'], 'north')
        self.assertEqual(av.template_box(self.T, (-969, 69, 4600), 'clockwise_90'), (-971, -969, 69, 70, 4600, 4603))
        self.assertEqual(av.template_box(self.T, (-1132, 69, 4600), 'none'), (-1132, -1129, 69, 70, 4600, 4602))
        self.assertEqual(av.template_box({'size': [457, 35, 164]}, (-969, 69, 4600), 'clockwise_90'), (-1132, -969, 69, 103, 4600, 5056))
        self.assertEqual(av.template_box({'size': [164, 35, 457]}, (-1132, 69, 4600), 'none'), (-1132, -969, 69, 103, 4600, 5056))

    def test_pre_rotated_copy_gives_the_same_world_as_the_original(self):
        """a copy rotated by hand and placed with rotation none must expect the same cells and states"""
        wx, wy, wz, st, exp = av.template_world(self.T, av.ORIG_POS, 'clockwise_90')
        x0, z0 = int(wx.min()), int(wz.min())
        T2 = struct([((int(a) - x0, int(b) - 69, int(c) - z0), int(i)) for a, b, c, i in zip(wx, wy, wz, st)], [(n, p or None) for n, p in exp], (3, 2, 4))
        w2 = av.template_world(T2, (x0, 69, z0), 'none')
        one = {(a, b, c): av.fmt_state(*exp[i]) for a, b, c, i in zip(wx.tolist(), wy.tolist(), wz.tolist(), st.tolist())}
        two = {(a, b, c): av.fmt_state(*w2[4][i]) for a, b, c, i in zip(w2[0].tolist(), w2[1].tolist(), w2[2].tolist(), w2[3].tolist())}
        self.assertEqual(one, two)

    def test_ids_pass_and_fail(self):
        v, w = self.world()
        r = av.check_template(v, *w)
        self.assertEqual((r['n'], r['id_bad'], r['outside'], r['st_other'], r['st_conn'], r['state_checked']), (7, 0, 0, 0, 0, 7))
        v, w = self.world(change={(-969, 69, 4600): 'minecraft:dirt'})               # concrete replaced
        r = av.check_template(v, *w)
        self.assertEqual(r['id_bad'], 1); self.assertEqual(r['id_pairs'][0], {'want': 'minecraft:gray_concrete', 'got': 'minecraft:dirt', 'n': 1})
        v, w = self.world(change={(-969, 69, 4603): 'minecraft:dirt'})               # grass under a block may turn to dirt: tolerated, counted
        r = av.check_template(v, *w)
        self.assertEqual((r['id_bad'], r['decayed']), (0, 1))
        v, w = self.world(); v2 = mkvol({(0, 0, 0): STONE})                          # a window that does not hold the structure
        self.assertEqual(av.check_template(v2, *w)['outside'], 7)

    def test_states_pass_and_fail(self):
        v, w = self.world(change={(-969, 70, 4603): 'minecraft:ladder[facing=north,waterlogged=false]'})     # not rotated
        r = av.check_template(v, *w)
        self.assertEqual((r['id_bad'], r['st_other'], r['st_conn']), (0, 1, 0))
        self.assertEqual(r['other_pairs'][0]['want'], 'minecraft:ladder[facing=east,waterlogged=false]')
        v, w = self.world(change={(-970, 70, 4602): 'minecraft:iron_bars[east=false,north=true,south=true,waterlogged=true,west=false]'})   # waterlogged is never a settled property
        self.assertEqual(av.check_template(v, *w)['st_other'], 1)
        v, w = self.world(change={(-970, 69, 4602): 'minecraft:spruce_log[axis=x]'})                          # axis must turn
        self.assertEqual(av.check_template(v, *w)['st_other'], 1)

    def test_connecting_blocks_are_reported_apart(self):
        wall_low = 'minecraft:polished_deepslate_wall[east=low,north=none,south=none,up=true,waterlogged=false,west=none]'
        v, w = self.world(change={(-971, 70, 4600): wall_low})
        r = av.check_template(v, *w)
        self.assertEqual((r['id_bad'], r['st_other'], r['st_conn']), (0, 0, 1))
        self.assertEqual(r['conn_cells'], [[-971, 70, 4600, wall_low]])
        self.assertEqual(r['conn_pairs'][0]['n'], 1)

    def test_settled_cells_against_the_reference(self):
        ref = {(1, 2, 3): 'w[north=low]', (4, 5, 6): 'b[east=true]'}
        same, miss, extra = av.compare_settled([[1, 2, 3, 'w[north=low]'], [4, 5, 6, 'b[east=true]']], ref)
        self.assertEqual((same, miss, extra), (2, [], []))
        same, miss, extra = av.compare_settled([[1, 2, 3, 'w[north=tall]'], [7, 7, 7, 'f[south=true]']], ref, lambda x, y, z: 'stored')
        self.assertEqual(same, 0)
        self.assertEqual(miss, [[[1, 2, 3], 'w[north=low]', 'w[north=tall]'], [[4, 5, 6], 'b[east=true]', 'stored']])
        self.assertEqual(extra, [[[7, 7, 7], 'f[south=true]']])
        self.assertEqual(len(av.SETTLED), 26)                                        # the game's own result for the owner's schematic
        self.assertEqual(sum(1 for s in av.SETTLED.values() if 'north=low' in s), 8)

    def test_block_entities_pass_and_fail(self):
        v, (wx, wy, wz, st, exp) = self.world()
        want = av.expected_block_entities(self.T, wx, wy, wz, st, exp)
        self.assertEqual(want, {(-970, 70, 4601): 'minecraft:barrel'})
        box = av.template_box(self.T, av.ORIG_POS, av.ORIG_ROT)
        r = av.check_block_entities(want, {(-970, 70, 4601): 'minecraft:barrel', (0, 0, 0): 'minecraft:chest'}, box)
        self.assertEqual((r['wrong'], r['extra'], r['found']), ([], [], {'minecraft:barrel': 1}))
        r = av.check_block_entities(want, {}, box)
        self.assertEqual(r['wrong'], [[[-970, 70, 4601], 'minecraft:barrel', None]])
        r = av.check_block_entities(want, {(-970, 70, 4601): 'minecraft:barrel', (-969, 70, 4600): 'minecraft:chest'}, box)
        self.assertEqual(r['extra'], [[[-969, 70, 4600], 'minecraft:chest']])
        self.assertEqual(av.block_entity_id('minecraft:green_bed'), 'minecraft:bed'); self.assertEqual(av.block_entity_id('minecraft:lectern'), 'minecraft:lectern')
        self.assertIsNone(av.block_entity_id('minecraft:anvil')); self.assertIsNone(av.block_entity_id('minecraft:stonecutter'))

    # a 4 x 3 footprint with a notch: columns (x 100..103, z 200..202) minus (103, 202); ground layer y 69, a mast at (101, 70..71, 201)
    FP = [(x, 69, z) for x in range(100, 104) for z in range(200, 203) if (x, z) != (103, 202)] + [(101, 70, 201), (101, 71, 201)]
    def fpworld(self, extra=None):
        c = {q: 'minecraft:gray_concrete' for q in self.FP}
        for x in range(96, 108):
            for z in range(196, 207):
                if (x, 69, z) not in c: c[(x, 69, z)] = GRASS                          # flat apron and land around, top block y 69
        c.update(extra or {})
        w = [np.array([q[i] for q in self.FP]) for i in range(3)]
        return mkvol(c, box=(96, 107, 69, 80, 196, 206), pad=0), w

    def test_footprint_columns_and_apron_pass(self):
        v, (wx, wy, wz) = self.fpworld()
        r = av.footprint_checks(v, wx, wy, wz, 69)
        self.assertEqual((r['cols'], r['box_cols'], r['outside']), (11, 12, False))
        self.assertEqual((r['foreign']['n'], r['apron']['n'], r['apron_no_ground']), (0, 0, 0))
        self.assertEqual(r['apron_cols'], 8 * 7 - 1 - 11)                             # the notch column is apron; the far corner behind the notch (105, 204) is 3 away
        self.assertEqual((r['edge_cols'], r['edge_above']), (9, 0))                   # (101, 201) and (102, 201) are inside; the mast stands on one of them

    def test_footprint_column_holding_something_else_fails(self):
        v, (wx, wy, wz) = self.fpworld({(100, 70, 200): GRASS, (102, 75, 201): 'minecraft:water[level=0]', (101, 72, 201): MT})
        r = av.footprint_checks(v, wx, wy, wz, 69)
        self.assertEqual(r['foreign']['n'], 3); self.assertEqual(r['foreign']['by_layer'], {70: 1, 72: 1, 75: 1})
        self.assertEqual(r['foreign']['by_id'], {'minecraft:grass_block': 1, 'minecraft:water': 1, 'torchmaster:megatorch': 1})
        self.assertEqual(av.footprint_checks(v, wx, wy, wz, 69, allow=[(101, 72, 201)])['foreign']['n'], 2)      # a design megatorch is excused
        self.assertEqual(r['apron']['n'], 0)

    def test_block_on_the_apron_fails_but_not_further_out(self):
        v, (wx, wy, wz) = self.fpworld({(103, 70, 202): GRASS, (105, 71, 200): 'minecraft:short_grass', (106, 70, 200): STONE, (98, 69, 198): AIR})
        r = av.footprint_checks(v, wx, wy, wz, 69)
        self.assertEqual(r['apron']['n'], 2)                                           # the notch column and 2 columns out; 3 columns out is ordinary land
        self.assertEqual(sorted(q[:3] for q in r['apron']['first']), [[103, 70, 202], [105, 71, 200]])
        self.assertEqual(r['foreign']['n'], 0); self.assertEqual(r['apron_no_ground'], 1)

    def test_structure_blocks_above_ground_at_the_edge_are_counted(self):
        v, (wx, wy, wz) = self.fpworld()
        wx, wy, wz = np.append(wx, 100), np.append(wy, 70), np.append(wz, 201)        # a fence on the outer row
        self.assertEqual(av.footprint_checks(v, wx, wy, wz, 69)['edge_above'], 1)
        self.assertTrue(av.footprint_checks(mkvol({(0, 0, 0): STONE}), wx, wy, wz, 69)['outside'])

# ---------------------------------------------------------------- V4 megatorches
class Megatorches(unittest.TestCase):
    CELLS = [(10, 70, 10), (10, 70, 20)]
    BOX = (0, 30, 60, 90, 0, 30)
    def world(self, **over):
        c = {}
        for x, y, z in self.CELLS: c[(x, y, z)] = MT; c[(x, y - 1, z)] = GRASS
        c.update(over.get('set', {}))
        return mkvol(c, box=self.BOX, pad=1), {c_: GRASS for c_ in self.CELLS}

    def test_pass(self):
        v, below = self.world()
        r = av.check_megatorches(v, self.CELLS, below, self.BOX)
        self.assertEqual([r[k] for k in ('missing', 'state_bad', 'water', 'below_bad', 'covered', 'extra')], [[]] * 6)
        self.assertEqual((r['present'], r['states_seen']), (2, 2))

    def test_waterlogged_default_state_fails(self):
        v, below = self.world(set={(10, 70, 10): MTW})
        r = av.check_megatorches(v, self.CELLS, below, self.BOX)
        self.assertEqual(r['state_bad'], [[[10, 70, 10], MTW]]); self.assertEqual(r['missing'], [])

    def test_torch_put_elsewhere_by_the_run_is_judged_too(self):
        v, below = self.world(set={(10, 70, 10): AIR, (12, 70, 12): MTW})
        r = av.check_megatorches(v, self.CELLS, below, self.BOX, placed=[(12, 70, 12, MTW)])
        self.assertEqual(r['missing'], [[[10, 70, 10], AIR]])
        self.assertEqual(r['state_bad'], [[[12, 70, 12], MTW]])
        self.assertEqual(r['extra'], [[12, 70, 12, MTW]])
        self.assertEqual(r['water'][0]['torch'], [10, 70, 10])                        # a waterlogged block 2 away counts as water near the design cell

    def test_water_within_two_blocks_fails(self):
        v, below = self.world(set={(12, 69, 10): 'minecraft:water[level=0]'})
        r = av.check_megatorches(v, self.CELLS, below, self.BOX)
        self.assertEqual(r['water'], [{'torch': [10, 70, 10], 'n': 1, 'first': [[12, 69, 10, 'minecraft:water[level=0]']]}])
        v, below = self.world(set={(13, 69, 10): 'minecraft:water[level=0]'})         # three away: fine
        self.assertEqual(av.check_megatorches(v, self.CELLS, below, self.BOX)['water'], [])

    def test_wrong_block_under_or_block_above_fails(self):
        v, below = self.world(set={(10, 69, 10): 'minecraft:dirt', (10, 71, 20): STONE})
        r = av.check_megatorches(v, self.CELLS, below, self.BOX)
        self.assertEqual(r['below_bad'], [[[10, 70, 10], GRASS, 'minecraft:dirt']]); self.assertEqual(r['covered'], [[[10, 70, 20], STONE]])
        v, below = self.world()
        self.assertEqual(len(av.check_megatorches(v, self.CELLS, {}, self.BOX)['below_bad']), 2)   # the structure has no block there

    def test_extra_torch_in_the_footprint_fails(self):
        v, below = self.world(set={(20, 75, 20): MT})
        self.assertEqual(av.check_megatorches(v, self.CELLS, below, self.BOX)['extra'], [[20, 75, 20, MT]])

# ---------------------------------------------------------------- V2 road
def road_world():
    """a straight 3-wide test road from the gate column x -1133 to x -1168 at z 4844..4846 (inside both the gate rows and the pad rows):
    full y 69 (x >= -1144), bottom slabs y 69 (x -1156..-1145), full y 68 (x <= -1157); kerbs at z 4843 and 4847; one lamp post"""
    cells = []; world = {}
    for x in range(-1168, -1132):
        y, st, kind = (69, PD, 'full') if x >= -1144 else (69, SLAB, 'slab_bottom') if x >= -1156 else (68, PD, 'full')
        for z in (4844, 4845, 4846): cells.append((x, z, y, st, kind))
        for z in (4843, 4847): cells.append((x, z, y, KERB if kind == 'full' else 'minecraft:smooth_stone_slab[type=bottom,waterlogged=false]', 'shoulder'))
        for z in range(4842, 4849):
            for yy in range(64, y): world[(x, yy, z)] = STONE
    for q in cells: world[(q[0], q[2], q[1])] = q[3]
    post = [(-1140, 4842, 69, PD, 'lamp')] + [(-1140, 4842, y, WALL, 'lamp') for y in (70, 71, 72)] + [(-1140, 4842, 73, LIGHT, 'lamp')]
    for q in post: world[(q[0], q[2], q[1])] = q[3]
    cells += post
    for z in range(4840, 4850):
        for yy in range(64, 70): world[(-1132, yy, z)] = 'minecraft:gray_concrete'      # gate pad, top y 69
        for yy in range(64, 69): world[(-1169, yy, z)] = 'create:industrial_iron_block'  # owner's pad, top y 68
    strip = [[x, z] for x in range(-1168, -1162) for z in range(4843, 4848)]
    return cells, world, strip

class Road(unittest.TestCase):
    BOX = (-1170, -1131, 62, 76, 4840, 4850)
    def run_(self, change=None, cells=None, strip=None):
        c, w, s = road_world()
        w.update(change or {})
        return av.check_road(mkvol(w, box=self.BOX, pad=1), cells if cells is not None else c, s if strip is None else strip)

    def test_pass(self):
        r = self.run_()
        for k in ('cells_bad', 'unsupported', 'blocked', 'steps', 'holes', 'surface_not_as_listed', 'gate_bad', 'pad_bad', 'posts_bad', 'strip_only_in_cells', 'strip_only_in_list'):
            self.assertEqual(r[k], [], k)
        self.assertEqual((r['n'], r['drive'], r['posts']), (36 * 5 + 5, 36 * 3, 1))
        self.assertEqual(r['max_step'], 0.5)
        self.assertEqual((r['gate_pairs'], r['gate_drive_pairs'], r['pad_pairs'], r['pad_drive_pairs']), (5, 3, 5, 3))
        self.assertEqual((r['gate_max'], r['pad_max']), (0.0, 0.0))
        self.assertEqual((r['strip_cells'], r['strip_listed']), (30, 30))

    def test_r1_wrong_block_or_state(self):
        r = self.run_({(-1150, 69, 4845): PD})                                         # full block where a slab is listed
        self.assertEqual(r['cells_bad'], [[[-1150, 69, 4845], SLAB, PD]])
        r = self.run_({(-1150, 69, 4845): SLAB.replace('waterlogged=false', 'waterlogged=true')})
        self.assertEqual(len(r['cells_bad']), 1)
        r = self.run_({(-1160, 68, 4845): AIR})                                        # cell never placed
        self.assertEqual(r['cells_bad'], [[[-1160, 68, 4845], PD, AIR]])

    def test_r1_lamp_wall_joining_a_neighbour_is_listed_not_failed(self):
        low = WALL.replace('north=none', 'north=low')
        r = self.run_({(-1140, 70, 4842): low})
        self.assertEqual(r['cells_bad'], []); self.assertEqual(r['cells_conn'], [{'want': WALL, 'got': low, 'n': 1}]); self.assertEqual(r['posts_bad'], [])

    def test_r2_support(self):
        r = self.run_({(-1150, 68, 4845): AIR})                                        # slab hanging in the air
        self.assertEqual(r['unsupported'], [[[-1150, 69, 4845], 'slab_bottom', AIR]])
        r = self.run_({(-1160, 67, 4843): 'minecraft:water[level=0]'})                 # kerb over water
        self.assertEqual(r['unsupported'][0][0], [-1160, 68, 4843])

    def test_r3_clear_air_above_drive_cells(self):
        r = self.run_({(-1150, 74, 4845): 'minecraft:oak_leaves[distance=1,persistent=false,waterlogged=false]'})   # 5 above a slab at y 69
        self.assertEqual(r['blocked'][0][0], [-1150, 74, 4845])
        self.assertEqual(self.run_({(-1150, 75, 4845): STONE})['blocked'], [])         # 6 above: allowed
        self.assertEqual(self.run_({(-1150, 71, 4843): STONE})['blocked'], [])         # above a kerb: not a drive cell
        r = self.run_({(-1160, 70, 4845): 'minecraft:short_grass'})                    # a plant is not air
        self.assertEqual(r['blocked'], [[[-1160, 70, 4845], 'minecraft:short_grass']])

    def test_r4_steps(self):
        c, w, s = road_world()
        c2 = [(x, z, y, (PD if (x, z) == (-1157, 4845) else st), ('full' if (x, z) == (-1157, 4845) else k)) if (x, z) != (-1157, 4845) else (x, z, 69, PD, 'full') for x, z, y, st, k in c]
        r = self.run_({(-1157, 69, 4845): PD}, cells=c2)                               # a full block at y 69 beside full blocks at y 68: one block up
        self.assertTrue(any(abs(q[2] - q[3]) == 1.0 for q in r['steps'])); self.assertEqual(r['max_step'], 1.0)
        r = self.run_({(-1160, 69, 4845): STONE})                                      # a block left standing on a road cell: seen as a step and as a blocked cell
        self.assertTrue(r['steps']); self.assertTrue(r['blocked']); self.assertTrue(r['surface_not_as_listed'])
        r = self.run_({(-1160, y, 4845): AIR for y in range(64, 69)})                  # a hole where a road cell should be
        self.assertEqual(r['holes'], [[-1160, 68, 4845]])

    def test_r5_flush_at_gate_and_pad(self):
        r = self.run_({(-1132, 70, 4845): 'minecraft:gray_concrete'})                  # gate pad one block higher in one row
        self.assertEqual(len(r['gate_bad']), 1); self.assertEqual(r['gate_max'], 1.0); self.assertEqual(r['pad_bad'], [])
        r = self.run_({(-1169, 68, z): AIR for z in range(4840, 4850)})                # pad one block lower
        self.assertEqual(len(r['pad_bad']), 5); self.assertEqual(r['pad_max'], 1.0)
        c, w, s = road_world()
        short = [q for q in c if q[0] != -1168]                                        # road stops one block short of the pad
        r = self.run_(cells=short, strip=[q for q in s if q[0] != -1168])
        self.assertEqual((r['pad_pairs'], r['pad_drive_pairs']), (0, 0))
        r = self.run_({(-1132, 69, 4845): 'minecraft:smooth_stone_slab[type=bottom,waterlogged=false]'})   # half a block: still flush enough
        self.assertEqual(r['gate_bad'], []); self.assertEqual(r['gate_max'], 0.5)

    def test_r6_strip_list(self):
        c, w, s = road_world()
        r = self.run_(strip=s[:-1])
        self.assertEqual(r['strip_only_in_cells'], [(-1163, 4847)])
        r = self.run_(strip=s + [[-1163, 4860], [-1150, 4845]])
        self.assertEqual(r['strip_only_in_list'], [(-1163, 4860), (-1150, 4845)]); self.assertEqual(r['strip_list_outside_strip'], [(-1150, 4845)])
        self.assertIsNone(av.check_road(mkvol(w, box=self.BOX, pad=1), c, None)['strip_listed'])

    def test_r8_lamp_posts(self):
        r = self.run_({(-1140, 73, 4842): AIR})                                        # the light is missing
        self.assertEqual(len(r['posts_bad']), 1); self.assertIn('y 73', r['posts_bad'][0][1][0])
        r = self.run_({(-1140, 68, 4842): AIR})                                        # the foot stands on nothing
        self.assertEqual(r['posts_bad'][0][1], ['stands on minecraft:air'])
        c, w, s = road_world()
        gap = [q for q in c if not (q[4] == 'lamp' and q[2] == 71)]
        self.assertIn('gap in the listed pieces', self.run_(cells=gap)['posts_bad'][0][1])

    def test_route_file(self):
        self.assertIsNone(av.load_route('/nonexistent/routes.json')[0])
        o = {'yard': {'cells': [1]}, 'hilltop_dropped': {'P': []}}
        self.assertEqual(av.pick_option(o), ('yard', 'default'))
        self.assertEqual(av.pick_option(dict(o, combined={'cells': [1]}))[0], 'combined')                       # the default once it exists
        self.assertEqual(av.pick_option(dict(o, combined={'cells': [1]}), placement={'route': {'source': '/x/routes.json option "yard"'}}), ('yard', 'placement.json'))
        self.assertEqual(av.pick_option(dict(o, combined={'cells': [1]}), placement={'route': {'option': 'combined'}})[0], 'combined')
        self.assertEqual(av.pick_option(dict(o, combined={'cells': [1]}), 'yard', {'route_option': 'combined'}), ('yard', 'flag'))
        self.assertEqual(av.pick_option(o, placement={'route': 'none (no road)'}), ('yard', 'default'))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, 'routes.json')
            save(p, {'options': {'hilltop_dropped': {'P': []}}})
            r, why, name, src = av.load_route(p); self.assertIsNone(r); self.assertIn('yard', why)
            save(p, {'options': {'yard': {'cells': [[1, 2, 3, PD, 'full'], [1, 2, 3, PD, 'full'], [4, 5, 6, PD, 'bridge'], [7, 8, 9, PD, 'slab_bottom_strip']]}}})
            r, why, name, src = av.load_route(p); self.assertIsNone(why); self.assertEqual(name, 'yard')
            cells, bad = av.route_cells(r)
            self.assertEqual(cells[3][4], 'slab_bottom'); self.assertEqual(len(bad), 2)        # an unknown kind and a cell listed twice

    def test_keep_clear_boxes(self):
        want = (-1165, -1162, 69, 73, 4778, 4797)
        for q in ({'x0': -1165, 'y0': 69, 'z0': 4778, 'x1': -1162, 'y1': 73, 'z1': 4797}, {'x': [-1165, -1162], 'y': [69, 73], 'z': [4778, 4797]},
                  {'from': [-1165, 69, 4778], 'to': [-1162, 73, 4797]}, [[-1162, 73, 4797], [-1165, 69, 4778]], [-1165, 69, 4778, -1162, 73, 4797],
                  [-1165, -1162, 69, 73, 4778, 4797], [-1165, 4778, -1162, 4797, 69, 73], {'box': [-1165, 69, 4778, -1162, 73, 4797]}):
            self.assertEqual(av.parse_box6(q), want, q)
        for q in ([1, 2, 3], 'x', {'x0': 1}, [-1165, -1162, -1100, 73, 4778, 4797]): self.assertIsNone(av.parse_box6(q), q)
        v = mkvol({(-1164, 68, 4780): STONE}, box=want, pad=1)
        r = av.check_keep_clear(v, [want])
        self.assertEqual((r['n'], r['cells'], r['outside']), (0, 4 * 5 * 20, 0))
        v = mkvol({(-1164, 70, 4780): STONE, (-1163, 69, 4790): 'minecraft:short_grass'}, box=want, pad=1)
        r = av.check_keep_clear(v, [want])
        self.assertEqual(r['n'], 2); self.assertEqual(r['by_id'], {'minecraft:stone': 1, 'minecraft:short_grass': 1})
        self.assertEqual(av.check_keep_clear(mkvol({(0, 0, 0): STONE}), [want])['outside'], 400)

    def test_stray_road_blocks(self):
        t, f = True, False
        #                      id changed       road material    structure cell   listed road cell
        m = av.stray_road([t, t, t, t, f], [t, t, t, f, t], [f, t, f, f, f], [f, f, t, f, f])
        self.assertEqual(m.tolist(), [True, False, False, False, False])

# ---------------------------------------------------------------- V3 protection
class Protection(unittest.TestCase):
    def test_zones(self):
        x = [-1180, -1169, -1168, -1165, -1165, -1300, -1205, -1205, -1150]
        y = [  -40,    68,    68,    68,    68,    70,    87,    88,    70]
        z = [ 4850,  4843,  4850,  4874,  4842,  5000,  4849,  4849,  4850]
        tb = [('T2', (-1216, -1197, 68, 79, 4765, 4849))]
        pb = [{'box': (-1164, -1156, 68, 103, 4841, 4871), 'entity': av.WHEEL}, {'box': (-1151, -1149, 69, 71, 4849, 4851), 'entity': None}]
        m = av.zone_masks(x, y, z, tb, pb, released={0})
        self.assertEqual(m['pad'].tolist(), [True, True, False, False, False, False, False, False, False])        # any y; the box ends at x -1169
        self.assertEqual(m['west'].tolist(), [True, True, False, False, False, True, True, True, False])
        self.assertEqual(m['strip'].tolist(), [False, False, True, True, False, False, False, False, False])     # only beside the pad (z 4843..4874)
        self.assertEqual(m['strip_all_z'].tolist(), [False, False, True, True, True, False, False, False, False])
        self.assertEqual(m['tunnel'].tolist(), [False, False, False, False, False, False, True, False, False])   # 8 above the roof counts, 9 does not
        self.assertEqual(m['pbox'].tolist(), [False] * 8 + [True]); self.assertEqual(m['pbox_n'], [0, 1])
        m = av.zone_masks([-1160, -1160], [70, 67], [4850, 4850], [], pb, released=set())
        self.assertEqual(m['pbox'].tolist(), [True, False])                                                      # wheel box still counts while not released
        m = av.zone_masks([-1160], [70], [4850], [], pb, released={0})
        self.assertEqual((m['pbox'].tolist(), m['pbox_released'].tolist()), ([False], [True]))
        self.assertEqual(av.zone_masks([-1189], [79 + 8], [4849 + 8], tb)['tunnel'].tolist(), [True])            # corner of the grown box
        self.assertEqual(av.zone_masks([-1188], [70], [4800], tb)['tunnel'].tolist(), [False])                   # 9 east of the tunnel wall

    def test_changes_explained_by_listed_road_cells(self):
        cells = [(-1165, 4850, 68, PD, 'full'), (-1140, 4842, 69, PD, 'lamp'), (-1140, 4842, 70, WALL, 'lamp')]
        #          the cell   support   too deep   air above  block above  other col  not natural  post cell  under post  above post
        x = [-1165, -1165, -1165, -1165, -1165, -1166, -1165, -1140, -1140, -1140]
        y = [   68,    67,    61,    72,    72,    68,    67,    70,    68,    71]
        z = [ 4850,  4850,  4850,  4850,  4850,  4850,  4850,  4842,  4842,  4842]
        nat   = [1, 1, 1, 1, 1, 1, 0, 1, 1, 1]
        solid = [1, 1, 1, 0, 1, 1, 1, 0, 1, 0]
        air   = [0, 0, 0, 1, 0, 0, 0, 0, 0, 1]
        m = av.road_allowed(x, y, z, nat, solid, air, cells)
        self.assertEqual(m.tolist(), [True, True, False, True, False, False, False, True, True, True])
        self.assertEqual(av.road_allowed(x, y, z, nat, solid, air, []).tolist(), [False] * 10)                   # no route: nothing is excused
        self.assertEqual(av.road_allowed([-1165], [68 - av.SUPPORT_MAX], [4850], [1], [1], [0], cells).tolist(), [True])

    def test_wheel_boxes_are_released_only_when_the_wheels_are_seen_gone(self):
        pb = [{'box': (-1164, -1156, 68, 103, 4841, 4871), 'entity': av.WHEEL}, {'box': (0, 9, 0, 9, 0, 9), 'entity': 'create:super_glue'}]
        w = lambda i, x: ((i,), (av.WHEEL, (x, 80.0, 4850.5), None, 0))
        eb = dict([w(1, -1159.2), w(2, -1159.1)])
        ch = (-73, 303)
        self.assertEqual(av.wheel_release(pb, eb, {}, {ch})[0], {0})                                   # killed: record cleared, time stamp kept
        self.assertEqual(av.wheel_release(pb, eb, dict([w(1, -1159.2)]), {ch})[0], set())              # one wheel left
        self.assertEqual(av.wheel_release(pb, eb, {}, set())[0], set())                                # entities never copied into the lab world
        self.assertEqual(av.wheel_release(pb, eb, None, set())[0], set())                              # no entity data at all
        self.assertEqual(av.wheel_release(pb, {}, {}, set())[0], {0})                                  # the owner removed them before the copy was taken
        self.assertEqual([q[0] for q in av.wheel_release(pb, eb, {}, {ch})[1]], [0])                   # the glue box is never released

# ---------------------------------------------------------------- V5 entities
class Entities(unittest.TestCase):
    BOXES = [(-1200, -1160, 60, 110, 4840, 4875)]
    def ent(self, i, kind, pos, flags=0, item=None): return ((i,), (kind, pos, item, flags))
    def base(self):
        return dict([self.ent(1, av.WHEEL, (-1195.6, 80.0, 4850.0)), self.ent(2, 'create:super_glue', (-1188.5, 68.0, 4866.5)),
                     self.ent(3, 'minecraft:minecart', (-1185.5, 76.1, 4850.4)), self.ent(4, 'minecraft:creeper', (-1180.5, 61.0, 4850.5), av.LIVING),
                     self.ent(5, 'ars_nouveau:starbuncle', (-1170.5, 70.0, 4860.5), av.LIVING | av.KEPT), self.ent(6, 'lootr:item_frame', (-1107.0, 66.0, 4889.0)),
                     self.ent(7, 'minecraft:item', (-1190.0, 69.0, 4850.0), 0, 'minecraft:stick')])
    SEEN = {(-75, 303), (-74, 304), (-75, 304), (-74, 303), (-70, 305)}

    def test_pass_with_wheels_gone(self):
        eb = self.base(); ea = {k: v for k, v in eb.items() if v[0] != av.WHEEL}
        ea[(5,)] = ('ars_nouveau:starbuncle', (-1172.0, 70.0, 4858.0), None, av.LIVING | av.KEPT)        # a pet walks: not a failure
        del ea[(4,)]                                                                                      # a wild mob left: information
        r = av.check_entities(eb, ea, self.SEEN, self.BOXES)
        self.assertEqual((r['wheels_before'], r['wheels_after']), (1, 0))
        self.assertEqual((r['lost'], r['moved'], r['new'], r['not_comparable']), ([], [], [], []))
        self.assertEqual((r['compared'], r['mobs_before'], r['mobs_gone'], r['mobs_moved']), (3, 1, 1, 1))

    def test_lost_moved_new(self):
        eb = self.base(); ea = dict(eb)
        del ea[(2,)]; ea[(3,)] = ('minecraft:minecart', (-1183.5, 76.1, 4850.4), None, 0)
        ea[(9,)] = ('minecraft:armor_stand', (-1175.0, 69.0, 4850.0), None, 0); del ea[(5,)]; del ea[(6,)]
        r = av.check_entities(eb, ea, self.SEEN, self.BOXES)
        self.assertEqual([q[0] for q in r['lost']], ['create:super_glue', 'ars_nouveau:starbuncle'])
        self.assertEqual(r['moved'][0][0], 'minecraft:minecart'); self.assertEqual(r['new'], [['minecraft:armor_stand', [-1175.0, 69.0, 4850.0]]])
        self.assertEqual(r['lost_elsewhere'], [['lootr:item_frame', [-1107.0, 66.0, 4889.0]]])            # outside the boxes: information only

    def test_not_comparable_without_entity_records(self):
        eb = self.base()
        r = av.check_entities(eb, {}, set(), self.BOXES)
        self.assertEqual(len(r['not_comparable']), 4); self.assertEqual(r['lost'], [])
        r = av.check_entities(eb, None, set(), self.BOXES)
        self.assertIsNone(r['wheels_after']); self.assertEqual(r['compared'], 0)

    def test_items_count_only_near_a_changed_cell(self):
        cubes = av.changed_cubes([-950, -950], [60, 61], [4910, 4910])
        self.assertTrue(av.near_cubes((-948.3, 62.0, 4912.5), cubes))                # kelp dropped beside the change
        self.assertTrue(av.near_cubes((-960.0, 70.0, 4900.0), cubes))                # the cube next door
        self.assertFalse(av.near_cubes((-950.0, -45.0, 4910.0), cubes))              # a squid that died 100 blocks below
        self.assertFalse(av.near_cubes((-1150.0, 60.0, 4910.0), cubes))
        self.assertEqual(av.changed_cubes([], [], []), set())

    def test_new_items_are_classified(self):
        L = av.LIVING
        eb = {(1,): ('minecraft:pig', (-1127.8, 67.0, 5060.5), None, L, 2.0),            # weak pig, buried earlier
              (2,): ('minecraft:pig', (-1000.0, 70.0, 4900.0), None, L, 10.0),           # healthy pig in the open
              (3,): ('minecraft:cow', (-990.0, 66.0, 4800.0), None, L, 10.0),            # healthy cow inside a solid block
              (4,): ('minecraft:pig', (-980.0, 70.0, 4700.0), None, L, 1.0),             # weak pig that is still alive after the run
              (5,): ('minecraft:glow_squid', (-1155.4, -46.0, 4844.6), None, L, 8.0)}
        ea = {(4,): eb[(4,)]}
        near = lambda pos: 300.0 if pos[1] < 0 else 2.0                                   # the deep cave is far from every change
        solid = lambda x, y, z: (x, y, z) == (-990, 66, 4800)
        items = [('minecraft:porkchop', (-1126.2, 70.0, 5060.4)),       # 3.4 from the weak pig -> explained
                 ('minecraft:porkchop', (-1000.5, 70.0, 4900.5)),       # healthy pig -> counts
                 ('minecraft:beef', (-990.5, 67.0, 4800.5)),            # cow inside a block -> explained
                 ('minecraft:porkchop', (-980.5, 70.0, 4700.5)),        # that pig is still alive -> counts
                 ('minecraft:kelp', (-1127.0, 68.0, 5060.0)),           # a pig does not drop kelp -> counts
                 ('minecraft:porkchop', (-1127.8, 67.0, 5066.5)),       # 6 blocks from the weak pig -> counts
                 ('minecraft:glow_ink_sac', (-1155.1, -46.0, 4845.3)),  # nothing changed within 16 blocks -> explained
                 ('minecraft:gravel', (-950.0, 60.0, 4910.0))]          # fell beside a change -> counts
        counted, explained = av.classify_items(items, eb, ea, near, solid)
        self.assertEqual([q[1] for q in counted], [[-1000.5, 70.0, 4900.5], [-980.5, 70.0, 4700.5], [-1127.0, 68.0, 5060.0], [-1127.8, 67.0, 5066.5], [-950.0, 60.0, 4910.0]])
        self.assertEqual([q[0] for q in explained], ['minecraft:porkchop', 'minecraft:beef', 'minecraft:glow_ink_sac'])
        self.assertIn('health 2.0', explained[0][2]); self.assertIn('inside a solid block', explained[1][2]); self.assertIn('no changed cell within 16', explained[2][2])
        self.assertEqual(av.classify_items(items[:1], {}, {}, near, solid)[0][0][0], 'minecraft:porkchop')     # no before data: nothing explains it
        self.assertEqual(av.drops_of('minecraft:pig'), {'minecraft:porkchop'}); self.assertEqual(av.drops_of('minecraft:glow_squid'), {'minecraft:glow_ink_sac'})
        self.assertEqual(av.drops_of('livingthings:crab'), {'livingthings:crab', 'livingthings:crab_shell'}); self.assertEqual(av.drops_of('minecraft:bat'), set())

    def test_new_item_or_wild_mob_in_a_box_is_not_this_checks_business(self):
        eb = self.base(); ea = dict(eb)
        ea[(10,)] = ('minecraft:item', (-1180.0, 69.0, 4850.0), 'minecraft:wheat_seeds', 0); ea[(11,)] = ('minecraft:zombie', (-1180.0, 69.0, 4851.0), None, av.LIVING)
        self.assertEqual(av.check_entities(eb, ea, self.SEEN, self.BOXES)['new'], [])

if __name__ == '__main__':
    unittest.main(verbosity=1)
