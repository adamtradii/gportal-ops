"""Door road: an apron in front of the future base door and a road from it south to the yard road, with the junction.

DESIGN ONLY. Reads routes.json (option "yard", which is left exactly as it is), the world copy and the airbase schematic;
adds options.door and options.combined to routes.json. Touches no world, no server.

Facts given by the lead (the owner digs the bore later; nothing at x <= -1163 is changed by anyone but the owner):
  future bore  x -1196..-1164, z 4778..4797, floor block y 68 (you walk at 69.0), opening y 69..78; it comes out at x -1163/-1162.
Layout (index coordinates: a point (x, z) is the centre of block column (x, z)):
  apron        x -1162..-1141, z 4778..4797, top block y 68 (69.0): level with the tunnel floor, 22 deep for the Humvee to come out
               and turn (it needs about 12).
  road         9 to drive on + a kerb column each side (11, as the yard road), centre column x -1149, south from the apron.
  gate branch  a left bend of radius 14 from (-1149, 4828) to (-1135, 4842), merging into the yard road just outside the gate.
  yard branch  straight on south from (-1149, 4828) into the yard road's slab section (its ramp).
Heights (surface = top face): 69.0 on the apron and the road down to row 4819; 69.5 (bottom slabs at y 69 on a solid block) from row
4820 through the junction, the height of the yard road's own slab section there; 70.0 on the gate branch past a step line that lies
square across the bend, the height of the yard road's top section by the gate. So the heights match at both joins.
"""
import hashlib, json, math, pickle, sys
import numpy as np

S = '/tmp/claude-0/s/964308353904/scratchpad/'
R = S + 'road/'
sys.path.insert(0, R)
import yard_road as Y

DOOR_ROWS = (4778, 4797); DOOR_X = -1162; DOOR_TOP = 78; Y_FLOOR = 68
FENCE_X = -1133; X_EAST_MAX = FENCE_X - 5          # new cells keep 5 clear of the fence line x -1133..-1130: x <= -1138
APRON_X1 = -1141                                   # east border column of the apron
XR = -1149                                         # centre column of the north-south road
R_APRON = 13.0                                     # the bend a vehicle makes on the apron (door -> road)
R_GATE = 14.0                                      # the bend of the gate branch
R_YARD = 13.0                                      # the bend a vehicle makes from the yard branch onto the yard road (no new cells: drive line only)
Z_DOOR_C = (DOOR_ROWS[0] + DOOR_ROWS[1]) / 2       # 4787.5, the middle of the door
Z_EXIT = Z_DOOR_C + R_APRON                        # 4800.5: a vehicle leaving the middle of the door is heading south here
Z_ROAD0 = DOOR_ROWS[1] + 1                         # 4798, first road row south of the apron
Z_TURN = 4828.0                                    # the gate branch starts to bend here
TURN_C = (XR + R_GATE, Z_TURN)                     # (-1135, 4828), centre of that bend; it ends at (-1135, 4842), one row north of the yard road's centre row
Z_YARD_END = 4845.0                                # the yard branch's line ends here, inside the yard road
Z_YARD_TURN = 4842.0                               # a vehicle for the yard starts to bend right here and is heading west on row 4855 at x -1162
ZS = 4820                                          # rows z >= ZS are half a block up
THETA_S = 43.0                                     # step line of the gate branch: angle round TURN_C (90 = start of the bend, 0 = its end)
FLARE_ROWS = 12                                    # the east side is up to 3 wider just south of the apron (the swing of the front corner)
YARD_KERB_KEEP_X = -1138                           # yard kerb cells at x >= this stay kerb (the gate end)
LAMP_ROWS = (4803, 4811, 4819)                     # three posts on the open (east) side of the straight
VERSION = '3 (2026-12-24): yard road + door road; door rows 4778..4797 kept after the roof scan'
# Three of the yard road's four lamp posts stand where the corner of a turning 12 x 7 vehicle swings once there is a junction
# (0.2 to 0.8 of a block from its body on the drive lines). In the combined list they move a little; option yard itself is untouched.
LAMP_MOVES = {(-1137, 4837): (-1137, 4836),         # inside of the gate bend: one block north, still beside a kerb block (the new inner kerb)
              (-1137, 4849): (-1141, 4850),         # outside of the gate bend: 4 west along the same kerb, out of the swing
              (-1152, 4859): (-1152, 4860)}         # outside of the bend onto the yard road: one block further from the kerb
ROAD, ROAD_SLAB, LINE, KERB_FULL, KERB_SLAB, POST, LIGHT = Y.ROAD, Y.ROAD_SLAB, Y.LINE, Y.KERB_FULL, Y.KERB_SLAB, Y.POST, Y.LIGHT
HALF, KERB = Y.HALF, Y.KERB


def _arc(cx, cz, rad, a0, a1, step):
    """points on a circle; angle 0 = east of the centre, 90 = south of it (z grows south), from a0 to a1 degrees"""
    n = max(2, int(abs(math.radians(a1 - a0)) * rad / step) + 1); a = np.radians(np.linspace(a0, a1, n))
    return np.c_[cx + rad * np.cos(a), cz + rad * np.sin(a)]


def _seg(p, q, step):
    n = max(2, int(math.hypot(q[0] - p[0], q[1] - p[1]) / step) + 1)
    return np.c_[np.linspace(p[0], q[0], n), np.linspace(p[1], q[1], n)]


def _join(parts): return np.vstack([parts[0]] + [q[1:] for q in parts[1:]])


def lines(step=0.125):
    """-> gate branch samples [n, 2] from the door line, their distance t, yard branch samples. Exact lines and arcs."""
    ex = _arc(XR - R_APRON, Z_EXIT, R_APRON, -90, 0, step)                         # the bend on the apron: east -> south
    st = _seg((XR, Z_EXIT), (XR, Z_TURN), step)
    lt = _arc(TURN_C[0], TURN_C[1], R_GATE, 180, 90, step)                         # the bend to the gate: south -> east
    g = _join([ex, st, lt]); t = np.r_[0, np.hypot(*np.diff(g, axis=0).T).cumsum()]
    return g, t, _seg((XR, Z_TURN), (XR, Z_YARD_END), step)


def drive_lines(step=0.5):
    """The two ways through the junction as lines a vehicle's rear axle follows (for the self-check and the picture)."""
    g, _, _ = lines(step)
    dg = _join([_seg((-1182, Z_DOOR_C), (XR - R_APRON, Z_DOOR_C), step), g, _seg((TURN_C[0], TURN_C[1] + R_GATE), (-1116, TURN_C[1] + R_GATE), step)])
    dy = _join([_seg((-1182, Z_DOOR_C), (XR - R_APRON, Z_DOOR_C), step), _arc(XR - R_APRON, Z_EXIT, R_APRON, -90, 0, step), _seg((XR, Z_EXIT), (XR, Z_YARD_TURN), step),
                _arc(XR - R_YARD, Z_YARD_TURN, R_YARD, 0, 90, step), _seg((XR - R_YARD, Z_YARD_TURN + R_YARD), (-1184, Z_YARD_TURN + R_YARD), step)])
    rnd = lambda a: [[round(float(x), 2), round(float(z), 2)] for x, z in a]
    return dict(door_gate=rnd(dg), door_yard=rnd(dy))


def control_points():
    """Chaikin control points (the generator's convention) that reproduce the gate branch: tangent polygons of the two bends."""
    p = [(XR - R_APRON, Z_DOOR_C)] + Y.arc(XR - R_APRON, Z_EXIT, R_APRON, 90, 0) + Y.arc(TURN_C[0], TURN_C[1], R_GATE, 180, 270) + [(TURN_C[0], TURN_C[1] + R_GATE)]
    return [[round(float(a), 1), round(float(b), 1)] for a, b in p]


def boxes_from(cols):
    """cols {(x, z): (y0, y1)} -> merged boxes [x0, y0, z0, x1, y1, z1] (runs along x, then identical runs stacked along z)."""
    runs = {}
    for z in sorted({c[1] for c in cols}):
        xs = sorted(x for (x, zz) in cols if zz == z); i = 0
        while i < len(xs):
            j = i
            while j + 1 < len(xs) and xs[j + 1] == xs[j] + 1 and cols[(xs[j + 1], z)] == cols[(xs[i], z)]: j += 1
            runs.setdefault((xs[i], xs[j], cols[(xs[i], z)]), []).append(z); i = j + 1
    out = []
    for (x0, x1, (y0, y1)), zs in runs.items():
        zs.sort(); a = zs[0]; b = a
        for z in zs[1:] + [None]:
            if z is not None and z == b + 1: b = z; continue
            out.append([x0, y0, a, x1, y1, b]); a = b = z
    return sorted(out, key=lambda q: (q[2], q[0]))


def design():
    w = Y.World(); routes = json.load(open(R + 'routes.json')); yard = routes['options']['yard']
    ycell = {(c[0], c[1]): (c[2], c[3], c[4]) for c in yard['cells'] if c[4] != 'lamp'}
    ylamp = {(c[0], c[1]) for c in yard['cells'] if c[4] == 'lamp'}
    g, t, yb = lines()
    road_line = np.vstack([np.c_[np.full(8, float(XR)), np.arange(Z_ROAD0 - 8, Z_ROAD0)], g[g[:, 1] >= Z_ROAD0 - 1e-9][np.argmax(g[g[:, 1] >= Z_ROAD0 - 1e-9][:, 0] >= XR - 1e-9):], yb])

    def dmin(x, z): return float(np.hypot(road_line[:, 0] - x, road_line[:, 1] - z).min())

    def theta(x, z):
        """angle round the gate bend's centre: 90 at the start of the bend (due west of the centre), 0 at its end (due south)"""
        return math.degrees(math.atan2(-(x - TURN_C[0]), z - TURN_C[1]))

    def level(x, z):
        if z < ZS: return 'lo'
        return 'hi' if (z > TURN_C[1] and theta(x, z) < THETA_S) else 'mid'

    def flare(z): return max(0, math.ceil(3 * (Z_ROAD0 + FLARE_ROWS - z) / FLARE_ROWS)) if z >= Z_ROAD0 else 0

    part = {}                                             # (x, z) -> 'drive' | 'kerb'
    for x in range(DOOR_X, APRON_X1 + 1):                 # the apron: a level rectangle with a flush border
        for z in range(DOOR_ROWS[0], DOOR_ROWS[1] + 1):
            part[(x, z)] = 'kerb' if (z in DOOR_ROWS or x == APRON_X1) else 'drive'
    for x in range(DOOR_X, X_EAST_MAX + 1):
        for z in range(Z_ROAD0, int(Z_YARD_END) + 8):
            if (x, z) in ycell or (x, z) in ylamp: continue
            d = dmin(x, z); f = flare(z)
            if f and XR <= x <= XR + 4 + f: d = min(d, HALF)                       # widened drive surface
            elif f and x == XR + 5 + f: d = min(d, HALF + KERB)                    # its kerb
            elif f and XR + 5 + f < x: continue
            if d <= HALF + KERB: part[(x, z)] = 'drive' if d <= HALF else 'kerb'
    for x in range(XR - 4, XR + 4 + flare(Z_ROAD0) + 1): part[(x, DOOR_ROWS[1])] = 'drive'   # the road's mouth in the apron's south border
    # yard kerb cells that end up inside the junction become driving surface (same height)
    ykerb_in = {c for c, v in ycell.items() if v[2] == 'shoulder' and c[0] <= YARD_KERB_KEEP_X - 1 and dmin(*c) <= HALF}
    paved = lambda c: c in part or c in ycell
    nb4 = ((1, 0), (-1, 0), (0, 1), (0, -1))
    changed = True
    while changed:                                        # a kerb with paving on all four sides is no kerb
        changed = False
        for c in [c for c, p in part.items() if p == 'kerb']:
            if c[1] <= DOOR_ROWS[1] and (c[1] in DOOR_ROWS or c[0] == APRON_X1) and not (c[1] == DOOR_ROWS[1] and paved((c[0], c[1] + 1)) and part.get((c[0], c[1] + 1)) == 'drive'): continue
            if all(paved((c[0] + a, c[1] + b)) for a, b in nb4): part[c] = 'drive'; changed = True
        for c, v in ycell.items():
            if (v[2] == 'shoulder' and c not in ykerb_in and c[0] <= YARD_KERB_KEEP_X - 1 and all(paved((c[0] + a, c[1] + b)) for a, b in nb4)
                    and any((c[0] + a, c[1] + b) in part for a, b in nb4)):          # only where the new road touches it
                ykerb_in.add(c); changed = True
    cells = {}
    for (x, z), p in part.items():
        lv = level(x, z)
        if p == 'drive':
            if lv == 'mid': cells[(x, z)] = (69, ROAD_SLAB, 'slab_bottom')
            else:
                dash = x == XR and Z_ROAD0 < z < ZS and ((z - Z_ROAD0 - 1) % 6) < 3
                cells[(x, z)] = (68 if lv == 'lo' else 69, LINE if dash else ROAD, 'full')
        else:
            cells[(x, z)] = (69, KERB_SLAB, 'shoulder') if lv == 'mid' else (68 if lv == 'lo' else 69, KERB_FULL, 'shoulder')
    changes = []
    for c in sorted(ykerb_in, key=lambda q: (-q[0], q[1])):
        y, b, k = ycell[c]; nb_, nk = (ROAD_SLAB, 'slab_bottom') if b == KERB_SLAB else (ROAD, 'full')
        changes.append([c[0], c[1], y, nb_, nk, b, k])
    # lamp posts: on the open side, just outside a full-height kerb block
    lamps = []; posts = []
    for z in LAMP_ROWS:
        xk = max(x for (x, zz), v in cells.items() if zz == z and v[2] == 'shoulder'); assert cells[(xk, z)][1] == KERB_FULL and (xk + 1, z) not in cells
        base = cells[(xk, z)][0]; lx = xk + 1
        lamps += [[lx, z, base, ROAD, 'lamp']] + [[lx, z, base + k, POST, 'lamp'] for k in (1, 2, 3)] + [[lx, z, base + 4, LIGHT, 'lamp']]
        posts.append([lx, z, base, base + 4])
    # what stands there today
    support = []; cut = 0; odd = []
    for (x, z), (y, blk, kind) in list(cells.items()) + [((p[0], p[1]), (p[2], ROAD, 'lamp')) for p in posts]:
        ty, _ = w.top(x, z); cut += max(0, ty - y)
        lo = y - 1
        while lo >= w.Y0 and w.open_(w.nm(x, lo, z)): lo -= 1
        if lo < y - 1: support.append([x, z, lo + 1, y - 1])
        odd += [[x, yy, z, w.nm(x, yy, z)] for yy in range(y, y + 12) if 'pumpkin' in w.nm(x, yy, z) or 'jack_o' in w.nm(x, yy, z)]
    door = [[x, z, y, b, k] for (x, z), (y, b, k) in sorted(cells.items(), key=lambda q: (q[0][1], q[0][0]))] + lamps
    return dict(cells=cells, door=door, posts=posts, changes=changes, support=support, cut=cut, odd=odd, g=g, t=t, yb=yb, ycell=ycell, ylamp=ylamp,
                yard=yard, routes=routes, theta=theta, w=w)


if __name__ == '__main__':
    D = design(); cells = D['cells']; yard = D['yard']; g, t = D['g'], D['t']
    yard_sig = hashlib.sha256(json.dumps(yard, sort_keys=True).encode()).hexdigest()
    L_gate = float(t[-1]); L_exit = R_APRON * math.pi / 2
    surf = {c: Y.surface_of(v[0], v[1]) for c, v in cells.items()}
    clear_door = [DOOR_X, Y_FLOOR + 1, DOOR_ROWS[0], APRON_X1, DOOR_TOP, DOOR_ROWS[1]]
    cols = {c: (v[0] + 1, v[0] + 5) for c, v in cells.items() if not (c[1] <= DOOR_ROWS[1])}
    keep = [clear_door] + boxes_from(cols)
    ch = {(c[0], c[1]): c for c in D['changes']}
    comb = []; lamp_gone = []
    for c in yard['cells']:
        if c[4] == 'lamp':
            to = LAMP_MOVES.get((c[0], c[1]))
            if to: lamp_gone.append([c[0], c[1], c[2], 'minecraft:air', 'removed', c[3], 'lamp']); comb.append([to[0], to[1], c[2], c[3], 'lamp'])
            else: comb.append(list(c))
            continue
        q = ch.get((c[0], c[1]))
        comb.append([c[0], c[1], q[2], q[3], q[4]] if q else list(c))
    comb += D['door']
    taken = set(cells) | set(D['ycell']) | D['ylamp'] | {(q[0], q[1]) for q in D['posts']}
    assert all(to not in taken or to in LAMP_MOVES for to in LAMP_MOVES.values()) and all(k in D['ylamp'] for k in LAMP_MOVES)
    moved = [dict(frm=list(k), to=list(v)) for k, v in LAMP_MOVES.items()]
    all_changes = D['changes'] + lamp_gone
    ycols = {(c[0], c[1]): (c[2] + 1, c[2] + 5) for c in yard['cells'] if c[4] != 'lamp'}
    keep_all = [clear_door] + boxes_from({**ycols, **cols})
    west_room = [DOOR_X, Z_ROAD0, XR - 6, int(Z_YARD_END) + 1]          # x -1162..-1156, rows 4798..4846 (the yard road's lamp post stands at -1156, 4847)
    n_k = lambda k: sum(1 for v in cells.values() if v[2] == k)
    notes = (
        'Door road. An apron in front of the future door: x %d..%d, rows z %d..%d, top block y 68 (69.0, level with the tunnel floor), flush smooth-stone '
        'border, %d deep so a Humvee can come out and turn. From its south side a road like the yard road (9 to drive on + a kerb column each side, '
        'polished deepslate, smooth stone, yellow centre marks) runs south along centre column x %d. At z %d it splits: the GATE BRANCH bends left '
        '(radius %.0f) and merges into the yard road just outside the gate (x %d, one row north of the yard road\'s centre row, so a 12 x 7 vehicle '
        'on that line passes the gate posts with a block on each side); the YARD BRANCH runs straight on into the yard road\'s slab section. '
        'Heights: 69.0 (full blocks at y 68) on the apron and down to row %d; 69.5 (bottom slabs at y 69, each on a solid block at y 68) from row %d '
        'through the junction, the height of the yard road\'s own slabs where the yard branch meets them; 70.0 (full blocks at y 69) on the '
        'gate branch past a step line square across the bend (%.0f degrees before its end), the height of the yard road\'s top section where it '
        'merges. No step above 0.5 anywhere, also diagonally and against every yard-road cell. Door to gate = two half steps up; door to yard = '
        'half a step up, then the yard road\'s own half step down. changed_from_yard = [x, z, y_top, new block, new kind, old block, old kind]: %d yard kerb '
        'blocks inside the junction become driving surface at the same height, and three of the yard road\'s four lamp posts move 1 to 4 blocks '
        '(moved_from_yard; their old blocks are in changed_from_yard as "removed"), because they stood where the corner of a turning Humvee swings. '
        'Nothing else of the yard road changes. drive_lines = the lines the self-check moves a 12 x 7 body along. '
        'keep_clear = boxes [x0, y0, z0, x1, y1, z1] (inclusive) that must be air: the space in front of the door (the whole apron, y 69..78) and 5 blocks '
        'above every other cell. Left for the hillside: every column x %d..%d from row %d south (between the road\'s west kerb and the edge of the terrain '
        'work), everything north of row %d, and the ground right beside apron rows %d and %d from x %d to about %d, so the door sits in a notch of rock. '
        'Nothing at x <= -1163 is in any list; every new cell is at x <= %d, 5 or more from the fence line, and none is in the wheel-wall columns. '
        'Lamp posts: 3 on the open east side of the straight (base, 3 wall pieces, sea lantern). Surface height of a cell = y_top + 1, or y_top + 0.5 for a bottom slab.'
        % (DOOR_X, APRON_X1, DOOR_ROWS[0], DOOR_ROWS[1], APRON_X1 - DOOR_X + 1, XR, Z_TURN, R_GATE, TURN_C[0], ZS - 1, ZS, THETA_S, len(D['changes']), DOOR_X, XR - 6, Z_ROAD0, DOOR_ROWS[0],
           DOOR_ROWS[0], DOOR_ROWS[1], DOOR_X, XR - 6, X_EAST_MAX))
    door = dict(
        cells=D['door'], P=control_points(), P_yard_branch=[[XR, Z_TURN], [XR, Z_YARD_END]], width=9, width_with_kerbs=11,
        length=round(L_gate, 1), length_from_apron_edge=round(Z_TURN - Z_ROAD0 + 0.5 + L_exit, 1), height_change=1.0, max_step=0.5,
        keep_clear=keep, slope_room=dict(west_of_road=west_room, north_of_apron='every column north of row %d' % DOOR_ROWS[0],
                                         notch='ground beside apron rows %d and %d, x %d..%d' % (DOOR_ROWS[0], DOOR_ROWS[1], DOOR_X, XR - 6)),
        apron=dict(x=[DOOR_X, APRON_X1], rows=list(DOOR_ROWS), y_top=Y_FLOOR, surface=69.0, door='x -1163 / -1162, rows %d..%d, opening y 69..%d' % (DOOR_ROWS[0], DOOR_ROWS[1], DOOR_TOP)),
        junction=dict(gate_branch=dict(leaves_road_at=[XR, Z_TURN], merges_at=[TURN_C[0], TURN_C[1] + R_GATE], surface=70.0, radius=R_GATE, centre=list(TURN_C),
                                       yard_cells_met='the top section (70.0)'),
                      yard_branch=dict(leaves_road_at=[XR, Z_TURN], meets_yard_road='north side of its slab section', surface=69.5,
                                       yard_cells_met='the slab section (69.5)'),
                      step_lines=['rows %d / %d: 69.0 -> 69.5' % (ZS - 1, ZS), 'gate branch, %.0f degrees before its end, radial from (%d, %d): 69.5 -> 70.0' % (THETA_S, TURN_C[0], TURN_C[1])]),
        profile=[[0, 69.0], [round(L_exit + ZS - 0.5 - Z_EXIT, 1), 69.0], [round(L_exit + ZS - 0.5 - Z_EXIT, 1), 69.5],
                 [round(L_exit + Z_TURN - Z_EXIT + R_GATE * math.radians(90 - THETA_S), 1), 69.5], [round(L_exit + Z_TURN - Z_EXIT + R_GATE * math.radians(90 - THETA_S), 1), 70.0], [round(L_gate, 1), 70.0]],
        changed_from_yard=all_changes, moved_from_yard=moved, support_needed=D['support'], under_entities=[],
        lamp_posts=[dict(x=p[0], z=p[1], y_base=p[2], y_light=p[3]) for p in D['posts']],
        blocks_to_remove_first=D['odd'], drive_lines=drive_lines(),
        earthwork=dict(blocks_cut_above_surface=D['cut']),
        materials=yard['materials'], notes=notes)
    combined = dict(
        cells=comb, P=yard['P'], P_door=door['P'], P_yard_branch=door['P_yard_branch'], width=9, width_with_kerbs=11, max_step=0.5,
        changed_from_yard=all_changes, moved_from_yard=moved, keep_clear=keep_all, yard_strip_cells=yard['yard_strip_cells'], under_entities=yard['under_entities'],
        support_needed=yard['support_needed'] + D['support'], slope_room=door['slope_room'], blocks_to_remove_first=D['odd'],
        lamp_posts=[dict(q, x=LAMP_MOVES.get((q['x'], q['z']), (q['x'], q['z']))[0], z=LAMP_MOVES.get((q['x'], q['z']), (q['x'], q['z']))[1]) for q in yard['lamp_posts']] + door['lamp_posts'],
        notes='The complete cell list when the door is wanted: every cell of option yard (the %d kerb blocks in changed_from_yard already replaced, '
              'three lamp posts moved as in moved_from_yard) plus every cell of option door. One surface block per column. Use this list alone; '
              'do not add option yard to it.' % len(D['changes']))
    # the roof scan (door_rows_scan.py): is there a better place for the 20 rows of the door along the cliff?
    import door_rows_scan as RS
    here = next(r for r in RS.rows if r['z0'] == DOOR_ROWS[0]); best = max(RS.rows, key=lambda r: (r['rock_min'], -r['columns_under_3']))
    ridge = [z for z in range(4764, 4800) if min(RS.g(x, z) - RS.TOP for x in RS.X8) >= 3 and z >= 4776]
    door['door_rows'] = combined['door_rows'] = list(DOOR_ROWS)
    door['door_rows_note'] = (
        'Roof over the bore at the cliff, from NATURAL ground heights (the opening is y 69..78; rock = natural ground blocks above y 78; last 8 columns '
        'x -1171..-1164). Present rows %d..%d: least rock %d (rows 4796..4797 at x -1164: the ground top is y 78, no roof at all), %d of 160 columns have '
        'less than 3; at the face column x -1163 the least is %d. No 20-row window with its north edge between z 4766 and z 4786 has 3 blocks everywhere: '
        'the best reach 1 (north edges 4766..4776; e.g. rows %d..%d: least %d, %d columns under 3, face %d), so nothing is clearly better and the door '
        'stays where it was. Why: the hill\'s nose is 3 or more blocks thick over all 8 columns only on rows %d..%d (%d rows; least rock per row 4, 5, 6, 6, '
        '6, 6, 6, 6, 5, 4, 3); north of it the ground is y 79 (rows 4770..4776), south of it it falls below y 78 from row 4798. Best alternative if a '
        'sound roof matters more than the width: a door mouth of 10 or 11 rows on rows %d..%d, or the full 20 rows with the roof built up by hand over '
        'the last 1 to 5 columns of rows 4778..4780 and 4792..4797. Also in the hill on this line: a natural cave at y 72..78 crosses the bore\'s first 12 '
        'columns (%d air cells inside the opening, none built, floor y 68 solid everywhere); it rises above the opening only at 10 cells '
        '(x -1166..-1164, y 79..80, rows 4788..4791, 9 columns), with 2 to 6 blocks of rock above those.'
        % (DOOR_ROWS[0], DOOR_ROWS[1], here['rock_min'], here['columns_under_3'], here['face_rock_min'], best['z0'], best['z1'], best['rock_min'],
           best['columns_under_3'], best['face_rock_min'], ridge[0], ridge[-1], len(ridge), ridge[0], ridge[-1], here['cave_cells_in_bore']))
    door['door_rows_scan'] = [{k: r[k] for k in ('z0', 'z1', 'rock_min', 'rock_run_min', 'columns_under_3', 'face_rock_min', 'cave_cells_in_bore', 'floor_gaps', 'roof_holes', 'built')} for r in RS.rows]
    out = D['routes']; out['options']['door'] = door; out['options']['combined'] = combined
    out['version'] = VERSION; out['door_rows'] = list(DOOR_ROWS)
    assert hashlib.sha256(json.dumps(out['options']['yard'], sort_keys=True).encode()).hexdigest() == yard_sig
    json.dump(out, open(R + 'routes.json', 'w'), separators=(',', ':'))
    print('gate branch: %.1f from the door line to the merge (%d, %d); apron bend %.1f, straight %.1f, gate bend %.1f' % (L_gate, TURN_C[0], TURN_C[1] + R_GATE, L_exit, Z_TURN - Z_EXIT, R_GATE * math.pi / 2))
    print('door cells: %d surface (%d full, %d slab, %d kerb) + %d lamp blocks; apron %d' % (len(cells), n_k('full'), n_k('slab_bottom'), n_k('shoulder'), len(D['door']) - len(cells),
                                                                                         sum(1 for c in cells if c[1] <= DOOR_ROWS[1])))
    print('changed_from_yard %d; support %d; cut %d; keep_clear boxes %d (combined %d); odd blocks %s' % (len(D['changes']), len(D['support']), D['cut'], len(keep), len(keep_all), D['odd']))
    print('lamp posts', D['posts']); print('P', door['P']); print('yard option sha256', yard_sig[:16])
