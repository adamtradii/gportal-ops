"""Yard road: the short road from the airbase's rear gate to the east edge of the owner's iron pad, as explicit cells.

DESIGN ONLY. Reads copies of the world and of the airbase schematic; writes routes.json. Touches no world, no server.

Inputs (made by yard/statewin.py and yard/schem.py from the newest world copy and the airbase schematic):
  yard/win.npz + yard/win.pkl      block states of x -1216..-1105, z 4816..4895, y 48..111 (+ block entities)
  yard/schem.npy + yard/schem.pkl  the airbase schematic with block states
  ents.pkl                         entities of the copy (for the loose borer heads)

Conventions (the terrain generator's): a point (x, z) is the centre of block column (x, z); P = control points, smoothed by
3 Chaikin passes with fixed ends; cells are found by their distance to that centre line.
  drive surface   distance <= 4.5  (9 columns wide)
  kerb            4.5 < distance <= 5.5  (one column each side, level with the road: 11 wide in all, as wide as the gate)
Heights (surface = top face): 70.0 at the gate (full blocks at y 69) -> 69.5 (bottom slabs at y 69 on a solid block at y 68)
-> 69.0 at the pad (full blocks at y 68). Step lines lie across the road at distance S1 and S2 along the centre line.
"""
import json, math, pickle, sys
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
R = S + 'road/'

# ------------------------------------------------------------------ fixed facts (all re-checked against data in check_yard.py)
GATE_X = -1132                 # last column of the airbase schematic (gray concrete gate pad, y 69)
GATE_ROWS = (4838, 4848)       # the gate opening in the fence, 11 rows
PAD_X = -1169                  # east edge column of the iron pad (top y 68); nothing at x <= PAD_X is ever changed
BOX_X = -1162                  # columns x >= BOX_X: the cleared slab, regraded by the datapack
STRIP = (-1168, -1163)         # the owner's levelled yard strip between slab and pad (paving approved by the owner)
X_FIRST, X_LAST = GATE_X - 1, PAD_X + 1          # road columns -1133 .. -1168
Y_GATE, Y_PAD = 69, 68         # block y whose top is driven on, at the gate and on the pad

START = (X_FIRST, 4843)        # centre of the gate rows 4838..4848
END = (X_LAST, 4855)           # centre of the Humvee's bay on the pad (rows 4852..4858)
A_STRAIGHT, B_STRAIGHT = 3.0, 6.0   # straight at the gate; straight through the whole yard strip
HALF, KERB = 4.5, 1.0
S1, S2 = 11.0, 23.0            # distance along the centre line of the two half-block steps
DASH_PERIOD, DASH_ON = 6.0, 3.0     # the airbase's own road marking: 3 yellow, 3 plain

# every id below is an exact palette entry of the airbase schematic (yard/schem.pkl)
ROAD = 'minecraft:polished_deepslate'
ROAD_SLAB = 'minecraft:polished_deepslate_slab[type=bottom,waterlogged=false]'
LINE = 'minecraft:yellow_concrete'
KERB_FULL = 'minecraft:smooth_stone'
KERB_SLAB = 'minecraft:smooth_stone_slab[type=bottom,waterlogged=false]'
POST = 'minecraft:polished_deepslate_wall[east=none,north=none,south=none,up=true,waterlogged=false,west=none]'
LIGHT = 'minecraft:sea_lantern'
LAMP_STATIONS = (4.0, 24.5)    # one pair of posts near the gate, one pair where the road has reached pad level
LAMP_X = (-1156, -1136)        # posts only here: 3 or more blocks east of the borer-head plane (x -1159.2), off the yard strip, clear of the fence
LAMP_OFFSET = 6.4              # centre line -> post, just outside the kerb
POST_WALLS = 3                 # base block + 3 wall pieces + light


# ------------------------------------------------------------------ geometry
def smooth(P, k=3):
    """Chaikin corner cutting with fixed end points (identical to the generator's smooth())."""
    p = np.array(P, float)
    for _ in range(k):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]): q += [a * .75 + b * .25, a * .25 + b * .75]
        q.append(p[-1]); p = np.array(q)
    return p


def arc(cx, cz, rad, a0, a1, step_deg=22.5):
    """Corners of the tangent polygon of a circle (angles in degrees, 0 = east, 90 = north): Chaikin follows the circle."""
    n = max(1, int(math.ceil(abs(a1 - a0) / step_deg))); d = (a1 - a0) / n
    rr = rad / math.cos(math.radians(abs(d) / 2))
    return [(cx + rr * math.cos(math.radians(a0 + d * (i + .5))), cz - rr * math.sin(math.radians(a0 + d * (i + .5)))) for i in range(n)]


def control_points():
    """An S-bend of two equal arcs between the two straights. -> P, radius, turn angle (degrees)."""
    xa, xb = START[0] - A_STRAIGHT, END[0] + B_STRAIGHT            # the bend lies between these x
    run, shift = xa - xb, END[1] - START[1]
    th = 2 * math.atan2(shift, run); rad = run / (2 * math.sin(th)); deg = math.degrees(th)
    P = [START] + arc(xa, START[1] + rad, rad, 90, 90 + deg) + arc(xb, END[1] - rad, rad, 270 + deg, 270) + [END]
    return [[round(float(a), 1), round(float(b), 1)] for a, b in P], rad, deg


def centre_line(P, step=0.125):
    """-> t (distance from the gate), x, z, length. Extended straight beyond both ends so that the ends are square."""
    C = smooth(P); seg = np.hypot(*np.diff(C, axis=0).T); L = float(seg.sum()); cs = np.r_[0, seg.cumsum()]
    t = np.arange(0, L + step / 2, step); x = np.interp(t, cs, C[:, 0]); z = np.interp(t, cs, C[:, 1])
    d0 = (C[1] - C[0]) / np.hypot(*(C[1] - C[0])); d1 = (C[-1] - C[-2]) / np.hypot(*(C[-1] - C[-2]))
    e = np.arange(step, 10, step)
    xe = np.r_[(C[0][0] - d0[0] * e)[::-1], x, C[-1][0] + d1[0] * e]; ze = np.r_[(C[0][1] - d0[1] * e)[::-1], z, C[-1][1] + d1[1] * e]
    te = np.r_[(-e)[::-1], t, L + e]
    return te, xe, ze, L


def radius_min(t, x, z, L, chord=4.0):
    """Smallest centre-line radius (three points `chord` apart)."""
    m = (t >= 0) & (t <= L); x, z = x[m], z[m]; k = int(round(chord / (t[1] - t[0])))
    a = np.c_[x[:-2 * k], z[:-2 * k]]; b = np.c_[x[k:-k], z[k:-k]]; c = np.c_[x[2 * k:], z[2 * k:]]
    ab = np.hypot(*(b - a).T); bc = np.hypot(*(c - b).T); ca = np.hypot(*(a - c).T)
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2
    with np.errstate(divide='ignore', invalid='ignore'): r = np.where(area > 1e-9, ab * bc * ca / (4 * area), np.inf)
    return float(r.min())


# ------------------------------------------------------------------ data
class World:
    """The state-aware window of the newest world copy."""
    AIRY = ('minecraft:air', 'minecraft:cave_air', 'minecraft:void_air', 'minecraft:water', 'minecraft:lava')
    PLANT = ('short_grass', 'tall_grass', 'fern', 'leaves', '_log', 'dandelion', 'poppy', 'pumpkin', 'leaf_pile', 'sprout', 'bush', 'flower',
             'mushroom', 'daisy', 'cornflower', 'allium', 'azalea', 'sapling', 'vine', 'tulip', 'orchid', 'bluet', 'lilac', 'peony', 'rose',
             'sugar_cane', 'moss_carpet', 'snow')

    def __init__(s, folder=R + 'yard/'):
        d = np.load(folder + 'win.npz'); s.W = d['W']; s.X0, s.X1, s.Z0, s.Z1, s.Y0, s.Y1 = [int(v) for v in d['win']]
        s.states, s.BE = pickle.load(open(folder + 'win.pkl', 'rb')); s.names = [q.split('[')[0] for q in s.states]

    def st(s, x, y, z): return s.states[s.W[y - s.Y0, z - s.Z0, x - s.X0]]

    def nm(s, x, y, z): return s.names[s.W[y - s.Y0, z - s.Z0, x - s.X0]]

    def open_(s, n):
        """air, fluid or a plant: nothing a wheel stands on"""
        return n in s.AIRY or (any(q in n for q in s.PLANT) and not any(q in n for q in ('stripped', 'planks', 'carved', 'jack_o')))

    def top(s, x, z):
        """(y, state) of the highest block that is not air, fluid or a plant"""
        for y in range(s.Y1, s.Y0 - 1, -1):
            if not s.open_(s.nm(x, y, z)): return y, s.st(x, y, z)
        return None, None


class Schem:
    """The airbase schematic; world (x, y, z) = (-969 - sz, 69 + sy, 4600 + sx)."""

    def __init__(s, folder=R + 'yard/'):
        s.A = np.load(folder + 'schem.npy'); s.pal, s.size, _ = pickle.load(open(folder + 'schem.pkl', 'rb'))

    def st(s, x, y, z):
        sx, sy, sz = z - 4600, y - 69, -969 - x
        if not (0 <= sx < s.A.shape[2] and 0 <= sy < s.A.shape[0] and 0 <= sz < s.A.shape[1]): return None
        i = s.A[sy, sz, sx]; return None if i < 0 else s.pal[i]


def surface_of(y_top, block):
    """Height of the top face of a block placed at y_top."""
    return y_top + (0.5 if '_slab[' in block and 'type=bottom' in block else 1.0)


# ------------------------------------------------------------------ the design
def design():
    w = World(); P, rad, deg = control_points(); t, cx, cz, L = centre_line(P)

    def near(x, z):
        d = np.hypot(cx - x, cz - z); i = int(d.argmin()); return float(d[i]), float(min(max(t[i], 0.0), L)), i

    def level(s_):
        return 'hi' if s_ < S1 else ('ramp' if s_ < S2 else 'lo')

    raw = {}
    for x in range(X_LAST, X_FIRST + 1):
        for z in range(START[1] - 12, END[1] + 13):
            d, s_, _ = near(x, z)
            if d <= HALF + KERB: raw[(x, z)] = (d, s_, 'drive' if d <= HALF else 'kerb')
    yard_top = lambda x, z: w.top(x, z)[0]
    dash_off = (L / 2 + DASH_ON / 2) % DASH_PERIOD            # a gap, not a dash, in the middle of the road: the pattern is symmetric
    mid = {}                                                  # the centre cell of every column: one cell wide, never doubled
    for (x, z), (d, s_, part) in raw.items():
        if x not in mid or d < mid[x][0]: mid[x] = (d, z)
    cells = {}
    for (x, z), (d, s_, part) in sorted(raw.items(), key=lambda q: (-q[0][0], q[0][1])):
        lv = level(s_)
        if part == 'drive':
            if lv == 'ramp': cells[(x, z)] = (69, ROAD_SLAB, 'slab_bottom')
            else:
                dash = mid[x][1] == z and ((s_ - dash_off) % DASH_PERIOD) < DASH_ON
                cells[(x, z)] = (69 if lv == 'hi' else 68, LINE if dash else ROAD, 'full')
        else:
            if lv == 'ramp': cells[(x, z)] = (69, KERB_SLAB, 'shoulder')
            else:
                y = 69 if lv == 'hi' else 68; blk = KERB_FULL
                if STRIP[0] <= x <= STRIP[1]:
                    # in the yard strip the kerb is the step between the road (69.0) and the yard beside it: half height wherever
                    # the untouched yard next to it is half a block or more below the road
                    out = [yard_top(x + dx, z + dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                           if (x + dx, z + dz) not in raw and STRIP[0] <= x + dx <= STRIP[1]]
                    if out and min(out) + 1.0 < y + 1.0 - 0.25: blk = KERB_SLAB
                cells[(x, z)] = (y, blk, 'shoulder')

    # lamp posts: two pairs, each post just outside a full-height kerb block, never on the yard strip, 3 or more from the borer-head plane
    lamps = []; posts = []
    full_kerb = {c for c, v in cells.items() if v[2] == 'shoulder' and v[1] == KERB_FULL}
    for s_l in LAMP_STATIONS:
        i = int(np.argmin(np.abs(t - s_l))); dx, dz = cx[i + 8] - cx[i - 8], cz[i + 8] - cz[i - 8]; q = math.hypot(dx, dz)
        for side in (1, -1):
            px, pz = cx[i] - dz / q * LAMP_OFFSET * side, cz[i] + dx / q * LAMP_OFFSET * side
            cand = sorted((math.hypot(x - px, z - pz), x, z) for x in range(int(px) - 3, int(px) + 4) for z in range(int(pz) - 3, int(pz) + 4)
                          if (x, z) not in cells and LAMP_X[0] <= x <= LAMP_X[1]
                          and any((x + a, z + b) in full_kerb for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))))
            _, lx, lz = cand[0]
            base = max(cells[(lx + a, lz + b)][0] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (lx + a, lz + b) in full_kerb)
            post = [[lx, lz, base, ROAD, 'lamp']] + [[lx, lz, base + k, POST, 'lamp'] for k in range(1, POST_WALLS + 1)] + [[lx, lz, base + POST_WALLS + 1, LIGHT, 'lamp']]
            lamps += post; posts.append([lx, lz, base, base + POST_WALLS + 1])

    # what stands there today
    support = []; cut = fill = 0; now = {}
    for (x, z), (y, blk, kind) in list(cells.items()) + [((p[0], p[1]), (p[2], ROAD, 'lamp')) for p in posts]:
        ty, _ = w.top(x, z); now[(x, z)] = ty
        if ty > y: cut += ty - y
        lo = y - 1
        while lo >= w.Y0 and w.open_(w.nm(x, lo, z)): lo -= 1
        if lo < y - 1: support.append([x, z, lo + 1, y - 1]); fill += y - 1 - lo
    ents = [q for q in pickle.load(open(R + 'ents.pkl', 'rb')) if 'borehead' in q[0] and q[1][0] > -1170]
    ecols = {(math.floor(q[1][0] + a), math.floor(q[1][2] + b)) for q in ents for a in (-.5, 0, .5) for b in (-.5, 0, .5)}
    under = sorted([list(c) for c in cells if c in ecols], key=lambda c: (-c[0], c[1]))
    strip = sorted([list(c) for c in cells if STRIP[0] <= c[0] <= STRIP[1]], key=lambda c: (-c[0], c[1]))
    out_cells = [[x, z, y, blk, kind] for (x, z), (y, blk, kind) in cells.items()] + lamps
    info = dict(P=P, L=L, rad=rad, deg=deg, rmin=radius_min(t, cx, cz, L), cut=cut, fill=fill, posts=posts, now=now,
                ents=(len(ents), min(q[1][0] for q in ents), max(q[1][0] for q in ents), min(q[1][2] for q in ents), max(q[1][2] for q in ents),
                      min(q[1][1] for q in ents), max(q[1][1] for q in ents)), t=t, cx=cx, cz=cz)
    return out_cells, strip, under, support, info


HILLTOP_P = [[-1123.0, 4842.5], [-1130.2, 4842.5], [-1136.1, 4840.1], [-1140.6, 4835.6], [-1143.0, 4829.7], [-1143.0, 4820.1], [-1143.0, 4812.0],
             [-1145.0, 4796.0], [-1149.0, 4774.0], [-1152.0, 4752.0], [-1157.0, 4738.0], [-1165.0, 4729.0], [-1175.0, 4720.0], [-1184.0, 4712.0],
             [-1192.0, 4706.5], [-1198.0, 4705.0], [-1206.0, 4705.0], [-1211.5, 4707.3], [-1215.7, 4711.5], [-1218.0, 4717.0], [-1218.0, 4727.0],
             [-1217.0, 4739.0], [-1213.0, 4753.0], [-1209.0, 4766.0], [-1208.5, 4779.0], [-1212.5, 4792.0], [-1218.0, 4802.0], [-1221.0, 4812.0]]

if __name__ == '__main__':
    cells, strip, under, support, info = design()
    surf = [c for c in cells if c[4] != 'lamp']
    kinds = {}
    for c in surf: kinds[(c[4], c[3].split('[')[0].replace('minecraft:', ''))] = kinds.get((c[4], c[3].split('[')[0].replace('minecraft:', '')), 0) + 1
    L = info['L']; e = info['ents']
    notes = (
        'Yard road, FINAL. Gate (x -1132, rows z 4838..4848, gray concrete, top 70.0) -> pad edge (x -1169, rows z 4850..4860, top 69.0). '
        'Drive surface 9 wide (polished deepslate, yellow concrete centre dashes 3 on / 3 off as on the airbase roads) plus one kerb column '
        'each side level with the road (smooth stone): 11 wide in all, exactly the gate opening. S-bend of two arcs, centre radius %.1f '
        '(smallest measured on the smoothed line %.1f), straight for the first %d and the last %d blocks, so the whole yard strip is straight. '
        'Heights: full blocks at y 69 for the first %d blocks of road, then bottom slabs at y 69 (each on a solid block at y 68), then from '
        '%d blocks on full blocks at y 68: two half-block steps, both lying square across the road. '
        'Surface height of a cell = y_top + 1, or y_top + 0.5 when its block is a bottom slab (kerbs are kind "shoulder"; their id says full or slab). '
        'Arrival: centre row z 4855 = the middle of the bay where the Humvee stands (rows 4852..4858), so it drives straight on and off; '
        'the pad edge there (x -1169, z 4850..4860) is floor only (a gearbox and encased shafts set in the floor at y 68, nothing above); '
        'rows north of z 4850 are not pad at x -1169 (a slot one block lower), rows south of z 4864 are within 3 of the gearbox, crate and '
        'cannon at z 4867..4868. In the yard strip the south kerb (row 4860) is a half-height slab at y 68, the step down to the yard '
        '(68.0) beside it; the north kerb (row 4850) is level with the grass causeway that stays (rows 4848..4849, top 69.0). '
        'Everything above the surface must be air (the slab east of x -1163 is cut 1 to 2 blocks; in the strip the road is laid ON the '
        'yard ground, 1 block up, 2 where support_needed says). support_needed = [x, z, from_y, to_y] that must be made solid under a cell. '
        'Lamp posts: 4 (two pairs), each polished deepslate base + 3 deepslate wall pieces + sea lantern, the airbase mast in small; '
        'none on the yard strip. Loose borer heads: %d at x %.2f..%.2f, z %.1f..%.1f, y %.1f..%.1f (copy); under_entities = road cells '
        'in or beside their columns. Nothing at x <= -1169 is in the list.'
        % (info['rad'], info['rmin'], A_STRAIGHT, B_STRAIGHT, S1, S2, e[0], e[1], e[2], e[3], e[4], e[5], e[6]))
    yard = dict(
        cells=cells, P=info['P'], width=9, width_with_kerbs=11, length=round(L + 1, 1), centre_line_length=round(L, 1), columns=X_FIRST - X_LAST + 1,
        height_change=-1.0, max_step=0.5, yard_strip_cells=strip, under_entities=under, support_needed=support,
        profile=[[0, 70.0], [S1, 70.0], [S1, 69.5], [S2, 69.5], [S2, 69.0], [round(L, 1), 69.0]],
        start=dict(x=X_FIRST, rows=[GATE_ROWS[0], GATE_ROWS[1]], centre=list(START), surface=70.0, joins='gray concrete gate pad at x %d, y 69' % GATE_X),
        arrival=dict(x=X_LAST, rows=[END[1] - 5, END[1] + 5], drive_rows=[END[1] - 4, END[1] + 4], centre=list(END), surface=69.0,
                     joins='pad edge x %d, y 68 (six-way gearbox at z 4850, heavy-casing encased shafts z 4851..4860)' % PAD_X),
        materials=dict(road=ROAD, road_slab=ROAD_SLAB, line=LINE, kerb=KERB_FULL, kerb_slab=KERB_SLAB, lamp_post=POST, lamp_light=LIGHT,
                       source='exact palette entries of the airbase schematic'),
        lamp_posts=[dict(x=p[0], z=p[1], y_base=p[2], y_light=p[3]) for p in info['posts']],
        earthwork=dict(blocks_cut_above_surface=info['cut'], blocks_filled_under_surface=info['fill']),
        notes=notes)
    out = dict(options=dict(yard=yard, hilltop_dropped=dict(
        P=HILLTOP_P, notes='For the record only: the dropped road up the hill (north-shoulder line, about 296 blocks long, 1 in 8.2). '
                           'The owner chose "Road to my yard"; the hilltop building is world-generated, not theirs. Not designed further, not checked.')))
    json.dump(out, open(R + 'routes.json', 'w'), separators=(',', ':'))
    print('centre line %.1f long (road %.1f with the half block at each end), radius %.1f, turn %.1f deg, smallest radius on the line %.1f' % (L, L + 1, info['rad'], info['deg'], info['rmin']))
    print('cells %d surface + %d lamp blocks; by kind/block:' % (len(surf), len(cells) - len(surf)))
    for k, v in sorted(kinds.items()): print('   %-12s %-28s %d' % (k[0], k[1], v))
    print('yard strip cells %d, under entities %d, support cells %d, cut %d, fill %d' % (len(strip), len(under), len(support), info['cut'], info['fill']))
    print('lamp posts', info['posts'])
    print('P', info['P'])
