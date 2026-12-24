"""layout_phase1.py - what the plan file cannot say about phase 1 (base/joint/plan_phase1.json): where the roads run inside the hill, where the ribs stand, what the gates look like,
where the small things stand. Positions are world blocks."""
ROADS = [  # name, centre line, width, look. Order: later ones win at crossings only where they are listed as 'over'
    dict(name='Main drive', path=[[-1188.6, 69, 4858], [-1206, 69, 4858], [-1206, 69, 4786], [-1162.6, 69, 4786]], width=11, look='drive'),
    dict(name='Tunnel 3 street', path=[[-1278.4, 69, 4859.5], [-1197, 69, 4859.5]], width=8, look='street', stop0=True),
    dict(name='North street', path=[[-1206.5, 69, 4792], [-1206.5, 69, 4772.5], [-1236.4, 69, 4772.5]], width=8, look='street', barrier1=True),
    dict(name='Quarters lane', path=[[-1218.5, 69, 4770], [-1218.5, 69, 4692.6]], width=4, look='lane'),
]
T1_FIRST_ROW = 4693                                      # tunnel 1 is finished from this row south; the closed north gate stands in rows 4691 and 4692
RIB_Z, RIB_X = 5, 2                                      # ribs stand where z % 8 == 5 (tunnels 1 and 2, main street) and x % 8 == 2 (tunnel 3, depot hall)
RIBWALL = dict(x=-1217, z0=4831, z1=4849, arches=[(4833, 4839), (4841, 4847)], top=76)
YARD_X, TERRACE_X, YARD_Z1 = -1195, -1195, 4872          # nothing is touched at x >= these beside the yard (rows 4843..4872, as in the audit's protected box) and the terrace (rows 4812..4830, y 75 and up)
GATES = [  # span = rows of the concrete front, top = its highest block (the cap lies on it), man = row of the small steel door beside the gate
    dict(door='D1', name='EAST', sign=['EAST GATE', 'to the airbase', 'and the gate road'], span=(4774, 4798), post=2, top=86, man=4795),
    dict(door='D2', name='MAIN', sign=['MAIN GATE', 'to the yard and', 'the headquarters'], span=(4846, 4873), post=2, top=86, man=4849),
]
OUT_ROADS = [  # outside, in the owner's pack style. h = height of the wheels along the road as (distance from the start, height)
    dict(name='Headquarters road', path=[[-1157.5, 69, 4860], [-1157.5, 70, 4875.4]], width=8, look='street', outside=True, steps=[(0, 69.0), (11.6, 69.5), (13.6, 70.0)]),
    dict(name='Headquarters street', path=[[-1201, 70, 4879.5], [-1143, 70, 4879.5]], width=8, look='street', outside=True, steps=[(0, 70.0)], barrier0=True, barrier1=True),
]
PADS = {'L1': 'grass', 'L2': 'grass', 'L3': 'stone', 'L4': 'stone'}
LAMP_POSTS = [(-1162, 4866), (-1162, 4874), (-1153, 4873), (-1194, 4875), (-1182, 4875), (-1168, 4875), (-1149, 4875), (-1155, 4811), (-1155, 4824)]     # beside the new roads, like the ones on the yard road
FLUSH_LAMPS = [(-1156, 69, 4815), (-1156, 69, 4820)]           # in the rim of the stone place of the east tower, on both sides of its door
APRON_WALLS = [(4777, 4776, -1162, -1150), (4798, 4799, -1162, -1150)]    # row of the wall, row of the bank behind it, columns
TREES = [(-1204, 4905), (-1205, 4914), (-1197, 4921), (-1186, 4922), (-1175, 4921), (-1164, 4916), (-1152, 4915), (-1144, 4919)]
HEDGES = [(-1168, 4886, -1167, 4909), (-1201, 4901, -1201, 4915), (-1199, 4917, -1171, 4917), (-1165, 4911, -1144, 4911)]
LIFE = [  # things against the walls: (kind, x, z of the north-west corner, side they look to). Never on a road, never on a lot
    ('truck', -1236, 4833, 'e'), ('jeep', -1236, 4840, 'e'), ('crates', -1272, 4850, 's'), ('bench', -1256, 4850, 's'), ('barrels', -1240, 4850, 's'),
    ('crates', -1204, 4765, 's'), ('barrels', -1214, 4765, 's'), ('bench', -1236, 4758, 'e'), ('crates', -1231, 4757, 's'), ('sandbags', -1235, 4694, 's'), ('barrels', -1224, 4700, 'w'),
    ('barrels', -1198, 4806, 'w'), ('barrels', -1198, 4830, 'w'), ('barrels', -1224, 4867, 'n'), ('bench', -1216, 4867, 'n')]
PARKING = dict(x0=-1236, x1=-1226, rows=(4832, 4838, 4845))      # white lines of the parking bays in the south bay of tunnel 1
SIGNS = [  # (x, y, z, side the sign looks to, lines): wall signs on the pillars
    (-1218, 71, 4848, 'west', ['MOTOR POOL', 'park here']), (-1207, 70, 4765, 'south', ['OLD RAILS', 'left as', 'they were']), (-1236, 71, 4777, 'east', ['OLD CELLAR', 'two chests', 'in the floor'])]
VERGES = [(-1195, 4873, -1162, 4875, 69), (-1162, 4866, -1162, 4872, 69), (-1195, 4867, -1193, 4872, 68)]     # the thin ridge of earth between the yard's plates and the headquarters street becomes a level green verge (x0, z0, x1, z1, y of the grass)
YARD_PATH = dict(x0=-1192, x1=-1190, z_step=4873, z=(4874, 4875), y=69)      # a short paved way across it, with a half step up from the yard
CORNER = (-1195, 4867, -1193, 4872)                              # in front of the south end of the main gate: a wild shrub on a step of earth goes, the ground becomes level with the paving (x0, z0, x1, z1)
HANGING = [(-1171, 71, 4872)]                                    # one block of natural grass that hangs in the air where the ridge was dug away: goes with the ridge
GATE_PARK = (-1201, 4857, -1199, 4859)                         # the middle of the Humvee that stands in the main gate opening (copy of 04:22: -1199.4, 4858.8) and one block round it: nothing is built into it there
NORTH_DOOR = dict(x=-1217, floor=(-1217, 68, 4690))             # a small steel door beside the leaves of the closed north gate, under the lamp, at the end of the quarters lane; the one cell of the ground in front of it is open to a small cave 4 deep: closed
NORTH_LADDER = (-1218, 69, 74, 4679)                           # x, y, y, z: the way up out of the cutting north of the gate (bare rock 6 to 20 high all round), on the rock of row 4678, up to the rim at 75
FILLS = [(-1226, 81, 4777, -1226, 98, 4777)]                     # a natural slit open to the sky ends right on the roof tiles of tunnel 2: filled with stone (only where air is)
# three natural crevices on top of the hill (and one single hole) that end in caves without a way out since the halls closed the old one (release tester, dress/trap-openings.json).
# NOT part of version 11: only with HILL_12=1 in the environment (x0, z0, x1, z1)
CREVICES = [(-1230, 4773, -1218, 4784), (-1247, 4762, -1236, 4772), (-1235, 4831, -1229, 4836), (-1180, 4773, -1178, 4775)] if __import__('os').environ.get('HILL_12') else []
BOARD_END = dict(door='D2', z=4873, y0=77, y1=86)                # the end of the MAIN board that is seen from the headquarters street: its back layer in the stone of the front
STRIP = dict(x0=-1195, x1=-1189, z0=4853, z1=4866)               # between the main gate and the plates of the yard: natural ground becomes paving as wide as the gate; placed blocks stay
