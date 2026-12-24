"""Route tools for the airbase drive-up road: smooth, sample, profile, raster, statistics and constraint checks.

Conventions are the generator's (gen2.py):
  * P = control points [(x, z), ...]; smooth() = 3 Chaikin passes with fixed end points; samples every 0.5 block.
  * surface = every column whose (x, z) is within HALF = 3.6 of a centre-line sample; shoulder to HALF + 1.2.
  * surface height RH = profile rounded to half blocks (full block + bottom slab), rb = floor(RH).
  * side slopes: terrain H is clipped into [rb - over*1.0, rb + over*1.15] with over = max(dr - HALF - 1.2, 0), out to 16 blocks.
  * profile "linear" = y0 for the first 10 blocks, straight line to y1, y1 for the last 10 blocks;
    profile [[distance, y], ...] = piecewise linear along the smoothed centre line (distance in blocks from the gate).

Nothing here writes to a world. Typical use:
    site = load_site(folder)            # cached arrays made by terrain.py / planbase.py from a world copy
    r = evaluate(route, site)           # route = {"name":..., "P":[[x,z],...], "profile":"linear"|[[d,y],...]}
    print(report(r))
Run as a script:  python3 route_tools.py routes.json [site_folder]
"""
import json, math, sys
import numpy as np

HALF = 3.6          # half width of the paved surface
SHOULDER = 1.2      # gravel shoulder outside the surface
REACH = 16          # side slopes are shaped up to this far outside the shoulder
CUT_SLOPE = 1.0     # the generator's clip: terrain may fall  1.0  per block towards the road (fill side)
FILL_SLOPE = 1.15   # ... and rise 1.15 per block away from it (cut side)
Y_GATE = 69
BOX_X = -1162       # columns x >= BOX_X are the cleared slab that the datapack rebuilds


# ---------------------------------------------------------------- geometry
def smooth(P, k=3):
    """Chaikin corner cutting, end points kept (identical to gen2.smooth)."""
    p = np.array(P, float)
    for _ in range(k):
        q = [p[0]]
        for a, b in zip(p[:-1], p[1:]):
            q += [a * .75 + b * .25, a * .25 + b * .75]
        q.append(p[-1]); p = np.array(q)
    return p


def arc(cx, cz, R, a0, a1, step_deg=22.5):
    """Control points whose Chaikin curve follows a circle of centre-line radius R round (cx, cz).
    Angles in degrees, 0 = east (+x), 90 = north (-z); a0 -> a1 may run either way.
    The points are the corners of the tangent polygon, so the smoothed curve touches the circle at each side's middle."""
    n = max(1, int(math.ceil(abs(a1 - a0) / step_deg))); d = (a1 - a0) / n
    rr = R / math.cos(math.radians(abs(d) / 2))
    return [(cx + rr * math.cos(math.radians(a0 + d * (i + .5))), cz - rr * math.sin(math.radians(a0 + d * (i + .5)))) for i in range(n)]


def sample(P, step=0.5):
    """-> t (distance along the road), x, z, total length L."""
    C = smooth(P); seg = np.hypot(*np.diff(C, axis=0).T); L = float(seg.sum()); cs = np.r_[0, seg.cumsum()]
    t = np.arange(0, L, step)
    return t, np.interp(t, cs, C[:, 0]), np.interp(t, cs, C[:, 1]), L


def profile(spec, t, L, y0=Y_GATE, y1=None):
    """Surface height along the road (not yet rounded to half blocks)."""
    if isinstance(spec, str):
        assert spec == 'linear' and y1 is not None
        return y0 + (y1 - y0) * np.clip((t - 10) / (L - 20), 0, 1)
    d = np.array([p[0] for p in spec], float); y = np.array([p[1] for p in spec], float)
    return np.interp(t, d, y)


def radius(x, z, chord=4.0, step=0.5):
    """Centre-line radius at every sample from three points `chord` blocks apart (inf on straights)."""
    k = int(round(chord / step)); n = len(x); R = np.full(n, np.inf)
    a = np.c_[x[:-2 * k], z[:-2 * k]]; b = np.c_[x[k:-k], z[k:-k]]; c = np.c_[x[2 * k:], z[2 * k:]]
    ab = np.hypot(*(b - a).T); bc = np.hypot(*(c - b).T); ca = np.hypot(*(a - c).T)
    area = np.abs((b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])) / 2
    with np.errstate(divide='ignore', invalid='ignore'):
        r = ab * bc * ca / (4 * area)
    R[k:-k] = np.where(area > 1e-9, r, np.inf)
    return R


def steepest_window(t, y, window=8.0):
    """Largest rise over any `window` blocks of road -> (rise, distance where the window starts)."""
    step = t[1] - t[0]; k = int(round(window / step))
    if len(y) <= k: return 0.0, 0.0
    d = y[k:] - y[:-k]; i = int(np.argmax(np.abs(d)))
    return float(abs(d[i])), float(t[i])


# ---------------------------------------------------------------- raster on a grid
class Grid:
    def __init__(s, x0, x1, z0, z1):
        s.x0, s.x1, s.z0, s.z1 = x0, x1, z0, z1; s.nx, s.nz = x1 - x0 + 1, z1 - z0 + 1
        s.z, s.x = np.mgrid[z0:z1 + 1, x0:x1 + 1].astype(float)

    def cut(s, arr, ax0, az0):
        """Crop an array indexed [z-az0, x-ax0] to this grid."""
        return arr[s.z0 - az0:s.z1 - az0 + 1, s.x0 - ax0:s.x1 - ax0 + 1]


def raster(g, t, cx, cz, reach=HALF + SHOULDER + REACH + 2):
    """Distance of every column to the centre line (dr) and the road distance of the nearest sample (sr)."""
    dr = np.full((g.nz, g.nx), 1e6); sr = np.zeros((g.nz, g.nx)); r = int(math.ceil(reach))
    for a, b, s_ in zip(cx, cz, t):
        i0, i1 = max(0, int(a) - r - 1 - g.x0), min(g.nx, int(a) + r + 2 - g.x0); j0, j1 = max(0, int(b) - r - 1 - g.z0), min(g.nz, int(b) + r + 2 - g.z0)
        if i0 >= i1 or j0 >= j1: continue
        d = np.hypot(g.x[j0:j1, i0:i1] - a, g.z[j0:j1, i0:i1] - b); v = dr[j0:j1, i0:i1]; m = d < v
        v[m] = d[m]; sr[j0:j1, i0:i1][m] = s_
    return dr, sr


def shape(base, dr, sr, t, prof):
    """What the generator does to the terrain `base` round the road. -> dict of arrays."""
    RH = np.round(2 * np.interp(sr, t, prof)) / 2; rb = np.floor(RH)
    over = np.maximum(dr - HALF - SHOULDER, 0)
    lo, hi = rb - over * CUT_SLOPE, rb + over * FILL_SLOPE
    new = np.clip(base, lo, hi)
    surf = dr <= HALF; sh = (dr > HALF) & (dr <= HALF + SHOULDER)
    cor = ((over < REACH) & (np.abs(new - base) >= .5)) | (dr < HALF + SHOULDER)
    new = np.where(cor, np.rint(new), base)
    return dict(RH=RH, rb=rb, new=new, surf=surf, shoulder=sh, cor=cor, over=over)


# ---------------------------------------------------------------- site data
def load_site(folder='/tmp/claude-0/s/964308353904/scratchpad/road/', x0=-1300, x1=-1100, z0=4640, z1=4900):
    """Arrays cut to the working grid. Needs terr.npz + W.npy/W.pkl (terrain.py) and planbase.npz (planbase.py)."""
    import pickle
    g = Grid(x0, x1, z0, z1); AX, AZ = -1440, 4512
    T = np.load(folder + 'terr.npz'); names = list(pickle.load(open(folder + 'W.pkl', 'rb'))[0])
    G = g.cut(T['G'], AX, AZ).astype(float); tree = g.cut(T['treecol'], AX, AZ); log = g.cut(T['logcol'], AX, AZ)
    PB = np.load(folder + 'planbase.npz'); GX, GZ = int(PB['GX']), int(PB['GZ'])
    box = g.x >= BOX_X
    base = G.copy(); F = np.zeros(G.shape, bool); pz0, px0 = max(z0, GZ), max(x0, GX)
    hp = PB['Hpre']; fz = PB['F']
    js, is_ = slice(pz0 - z0, min(z1, GZ + hp.shape[0] - 1) - z0 + 1), slice(px0 - x0, min(x1, GX + hp.shape[1] - 1) - x0 + 1)
    hs = hp[pz0 - GZ:pz0 - GZ + (js.stop - js.start), px0 - GX:px0 - GX + (is_.stop - is_.start)]
    b2 = base[js, is_]; m = box[js, is_]; b2[m] = np.rint(hs)[m]
    F[js, is_] = fz[pz0 - GZ:pz0 - GZ + (js.stop - js.start), px0 - GX:px0 - GX + (is_.stop - is_.start)]
    for f in FREEZE:                       # frozen columns keep today's ground, whatever the plan says
        a, b, c, d = f['box']; m = (g.x >= a) & (g.x <= c) & (g.z >= b) & (g.z <= d); base[m] = G[m]
    # built blocks: everything 'built' (classify.py) except the pumpkin-patch pumpkins; surface = at most 6 below natural ground
    by, bz, bx, bi = [T[k].astype(int) for k in ('by', 'bz', 'bx', 'bi')]
    pump = np.array([('carved_pumpkin' in n or 'jack_o_lantern' in n) for n in names])[bi]
    wx, wz = bx + AX, bz + AZ; ok = (wx >= x0 - 20) & (wx <= x1 + 20) & (wz >= z0 - 20) & (wz <= z1 + 20) & ~pump
    # 'surface' built = at most 6 below the natural ground of its own column AND not far down an open pit
    # (the cobblestone dungeon 35 blocks down the natural pit at -1226, 4777 is world-generated and buried)
    Gall = T['G'].astype(float); med = Gall.copy()
    from numpy.lib.stride_tricks import sliding_window_view as _sw
    med[4:-4, 4:-4] = np.median(_sw(Gall, (9, 9)), axis=(2, 3))
    surf = ok & (by >= T['G'][bz, bx] - 6) & (by >= med[bz, bx] - 12)
    built = np.c_[wx[ok], by[ok], wz[ok]]; built_surface = np.c_[wx[surf], by[surf], wz[surf]]
    from numpy.lib.stride_tricks import sliding_window_view
    Gp = np.pad(G, 4, mode='edge'); pit = G <= np.median(sliding_window_view(Gp, (9, 9)), axis=(2, 3)) - 6
    pit &= ~box
    bcol = np.zeros(G.shape, bool); m = (built_surface[:, 0] >= x0) & (built_surface[:, 0] <= x1) & (built_surface[:, 2] >= z0) & (built_surface[:, 2] <= z1)
    bcol[built_surface[m, 2] - z0, built_surface[m, 0] - x0] = True
    W = np.load(folder + 'W.npy', mmap_mode='r')
    return dict(g=g, G=G, base=base, box=box, F=F, tree=tree, log=log, built=built, built_surface=built_surface, built_col=bcol, pit=pit, W=W, names=names, AX=AX, AZ=AZ)


# zones where neither the surface nor its side slopes may be (x0, z0, x1, z1 inclusive columns, already WITH their margin)
FREEZE = [
    dict(name='rock-cutting wheels at x -1159 (coordinator: columns x -1172..-1148, z 4833..4879)', box=(-1172, 4833, -1148, 4879)),
    dict(name='factory / pumpjack x -1194..-1165, z 4845..4872 (+8)', box=(-1202, 4837, -1157, 4880)),
    dict(name='rock-cutting wheels at x -1195.6 (+8)', box=(-1204, 4839, -1187, 4878)),
    dict(name='Humvee blocks x -1184..-1172, z 4852..4858 (+8)', box=(-1192, 4844, -1164, 4866)),
    dict(name='megatorch spot -1167, 4830 (+8; the block is gone in the newest copy)', box=(-1175, 4822, -1159, 4838)),
]
BUILT_CLEAR = 8      # every other built block: the surface and the side slopes stay this far away (horizontally)
ARRIVE_CLEAR = 6     # ... except the hilltop building at the arrival: 6
BUILDING = (-1257, 4791, -1232, 4816)     # hilltop building, surface part (newest copy)
FOOT_CLEAR = 5       # from the airbase footprint, except at the gate
GATE = (-1133, 4838, -1132, 4848)


def _mindist(cells_x, cells_z, pts):
    """Smallest horizontal distance between two point sets (brute force in chunks) -> (distance, index into pts)."""
    best, arg = 1e9, -1
    if len(cells_x) == 0 or len(pts) == 0: return best, arg
    px, pz = pts[:, 0].astype(float), pts[:, 2].astype(float)
    for i in range(0, len(cells_x), 4000):
        d = np.hypot(cells_x[i:i + 4000, None] - px[None], cells_z[i:i + 4000, None] - pz[None]); j = int(d.min(0).argmin()); v = float(d[:, j].min())
        if v < best: best, arg = v, j
    return best, arg


def evaluate(route, site, y1=None):
    """All numbers for one route. route = {"name", "P", "profile"}; y1 = end height for a linear profile (default: ground at the end)."""
    g = site['g']; P = [tuple(p) for p in route['P']]
    t, cx, cz, L = sample(P)
    gi = lambda x, z: (int(round(z)) - g.z0, int(round(x)) - g.x0)
    if y1 is None: y1 = float(site['base'][gi(*P[-1])])
    prof = profile(route.get('profile', 'linear'), t, L, Y_GATE, y1)
    dr, sr = raster(g, t, cx, cz); s = shape(site['base'], dr, sr, t, prof)
    # columns the generator must not edit and whose 'ground' reading means nothing: built columns and open pits / shafts
    skip = (site['built_col'] | site['pit']) & ~s['surf']
    pits_in_reach = site['pit'] & s['cor']; built_in_reach = site['built_col'] & s['cor']
    s['cor'] = s['cor'] & ~skip; s['new'] = np.where(skip, site['base'], s['new'])
    base, new, box = site['base'], s['new'], site['box']; out = ~box
    R = radius(cx, cz); k8, at8 = steepest_window(t, prof)
    # steepest 8 blocks and the half-block steps actually built on the centre line
    yq = np.round(2 * prof) / 2
    flat0 = float(t[np.argmax(np.abs(prof - prof[0]) > 1e-6)]) if (np.abs(prof - prof[0]) > 1e-6).any() else L
    flat1 = L - float(t[len(t) - 1 - np.argmax(np.abs(prof[::-1] - prof[-1]) > 1e-6)]) if (np.abs(prof - prof[-1]) > 1e-6).any() else L
    climb = float(prof[-1] - prof[0]); ramp = L - flat0 - flat1
    # cut / fill
    ci = (np.clip(np.rint(cz).astype(int) - g.z0, 0, g.nz - 1), np.clip(np.rint(cx).astype(int) - g.x0, 0, g.nx - 1))
    cdiff = base[ci] - np.floor(yq); cout = cx < BOX_X - .5
    edge = s['surf'] & (dr > HALF - 1.0); ediff = base - s['rb']
    def mm(a, m): return (float(a[m].max()) if m.any() else 0.0)
    cut_c_out, fill_c_out = max(0, mm(cdiff, cout)), max(0, mm(-cdiff, cout)); cut_c_in, fill_c_in = max(0, mm(cdiff, ~cout)), max(0, mm(-cdiff, ~cout))
    cut_e_out, fill_e_out = max(0, mm(ediff, edge & out)), max(0, mm(-ediff, edge & out)); cut_e_in, fill_e_in = max(0, mm(ediff, edge & box)), max(0, mm(-ediff, edge & box))
    cor_out = s['cor'] & out; dh = new - base
    res = dict(name=route.get('name', ''), length=round(L, 1), climb=round(climb, 1), y_start=float(prof[0]), y_end=float(prof[-1]),
               flat_start=round(flat0, 1), flat_end=round(flat1, 1),
               average_grade_1_in=round(ramp / climb, 2) if climb else None, overall_1_in=round(L / climb, 2) if climb else None,
               steepest_8_block_window_rise=round(k8, 2), steepest_8_block_window_1_in=round(8 / k8, 2) if k8 else None, steepest_window_at=round(at8, 1),
               min_centre_radius=round(float(R.min()), 1), min_inside_radius=round(float(R.min()) - HALF, 1), min_radius_at=round(float(t[int(R.argmin())]), 1),
               centre_line=dict(max_cut_outside_box=cut_c_out, max_fill_outside_box=fill_c_out, max_cut_in_box=cut_c_in, max_fill_in_box=fill_c_in),
               surface_edge=dict(max_cut_outside_box=cut_e_out, max_fill_outside_box=fill_e_out, max_cut_in_box=cut_e_in, max_fill_in_box=fill_e_in),
               outside_box=dict(columns_touched=int(cor_out.sum()), surface_columns=int((s['surf'] & out).sum()), tree_columns=int((cor_out & site['tree']).sum()),
                                tree_trunks=int((cor_out & site['log']).sum()), blocks_cut=int(-dh[cor_out & (dh < 0)].sum()), blocks_filled=int(dh[cor_out & (dh > 0)].sum()),
                                deepest_cut_any_column=float(-dh[cor_out].min()) if cor_out.any() else 0.0, highest_fill_any_column=float(dh[cor_out].max()) if cor_out.any() else 0.0,
                                road_length=round(float((cx < BOX_X - .5).sum() * (t[1] - t[0])), 1)),
               end_point=[round(float(cx[-1]), 1), round(float(cz[-1]), 1)])
    # ---- constraints
    prob = []
    zc, xc = np.nonzero(s['cor'] | s['surf']); wx, wz = xc + g.x0, zc + g.z0
    for f in FREEZE:
        a, b, c, d = f['box']; m = (wx >= a) & (wx <= c) & (wz >= b) & (wz <= d)
        if m.any(): prob.append('%d columns inside the keep-out of %s, e.g. (%d, %d)' % (int(m.sum()), f['name'], wx[m][0], wz[m][0]))
    bs = site['built_surface']
    inb = (bs[:, 0] >= BUILDING[0]) & (bs[:, 0] <= BUILDING[2]) & (bs[:, 2] >= BUILDING[1]) & (bs[:, 2] <= BUILDING[3])
    infoot = (bs[:, 0] >= -1132)        # the airbase side: nothing of the owner's there is near the road, the footprint rule covers it
    zs, xs = np.nonzero(s['surf']); zo, xo = np.nonzero(s['cor'])
    d_b, _ = _mindist((xs + g.x0).astype(float), (zs + g.z0).astype(float), bs[inb]); d_bc, _ = _mindist((xo + g.x0).astype(float), (zo + g.z0).astype(float), bs[inb])
    oth = bs[~inb & ~infoot]
    d_o, j = _mindist((xs + g.x0).astype(float), (zs + g.z0).astype(float), oth); d_oc, jc = _mindist((xo + g.x0).astype(float), (zo + g.z0).astype(float), oth)
    res['closest_built'] = dict(hilltop_building_to_surface=round(d_b, 1), hilltop_building_to_side_slopes=round(d_bc, 1),
                                other_built_to_surface=round(d_o, 1), other_built_to_side_slopes=round(d_oc, 1),
                                other_built_block=[int(v) for v in oth[j]] if j >= 0 else None)
    if d_bc < ARRIVE_CLEAR: prob.append('side slopes %.1f blocks from the hilltop building (min %d)' % (d_bc, ARRIVE_CLEAR))
    if d_oc < BUILT_CLEAR: prob.append('side slopes %.1f blocks from a built block at %s (min %d)' % (d_oc, [int(v) for v in oth[jc]], BUILT_CLEAR))
    # airbase footprint
    F = site['F']
    if F.any():
        fz, fx = np.nonzero(F); pts = np.c_[fx + g.x0, np.zeros(len(fx)), fz + g.z0]
        notgate = ~((wz >= GATE[1] - 4) & (wz <= GATE[3] + 4) & (wx >= GATE[0] - 6))
        ms = s['surf'][zc, xc] & notgate
        d_f, _ = _mindist(wx[ms].astype(float), wz[ms].astype(float), pts[(pts[:, 0] <= -1100)])
        res['closest_airbase_footprint_outside_gate'] = round(d_f, 1)
        if d_f < FOOT_CLEAR: prob.append('surface %.1f blocks from the airbase footprint away from the gate (min %d)' % (d_f, FOOT_CLEAR))
    # underground: air pockets (caves, tunnels) and built blocks under the corridor
    W = site['W']; AX, AZ = site['AX'], site['AZ']; G = site['G']; worst = (99, None)
    zc2, xc2 = np.nonzero(s['cor'] & out)
    if len(zc2):
        col = np.asarray(W[:, zc2 + g.z0 - AZ, xc2 + g.x0 - AX])            # [y, n]
        yy = np.arange(col.shape[0])[:, None]; top = np.minimum(G[zc2, xc2], new[zc2, xc2])[None]
        air = (col == 0) & (yy < top - 0.5)                                      # air below both the old and the new surface
        has = air.any(0); ytop = col.shape[0] - 1 - np.argmax(air[::-1], 0)
        cover = np.where(has, new[zc2, xc2] - ytop, 99)
        i = int(cover.argmin()); worst = (float(cover[i]), [int(xc2[i] + g.x0), int(ytop[i]), int(zc2[i] + g.z0)])
        res['underground'] = dict(least_cover_over_an_air_pocket=worst[0], air_pocket_at=worst[1], columns_with_cover_6_or_less=int((cover <= 6).sum()))
        b = site['built']; ub = b[(b[:, 0] < BOX_X)]
        if len(ub):
            gi2 = (np.clip(ub[:, 2] - g.z0, 0, g.nz - 1), np.clip(ub[:, 0] - g.x0, 0, g.nx - 1)); ins = (ub[:, 0] >= g.x0) & (ub[:, 0] <= g.x1) & (ub[:, 2] >= g.z0) & (ub[:, 2] <= g.z1)
            under = ins & (ub[:, 1] < G[gi2] - 6)
            # nearest corridor column within 6 blocks horizontally
            gap = []
            for x_, y_, z_ in ub[under]:
                j0, j1, i0, i1 = max(0, z_ - 6 - g.z0), min(g.nz, z_ + 7 - g.z0), max(0, x_ - 6 - g.x0), min(g.nx, x_ + 7 - g.x0)
                m = s['cor'][j0:j1, i0:i1]
                if m.any(): gap.append((float(new[j0:j1, i0:i1][m].min() - y_), [int(x_), int(y_), int(z_)]))
            if gap:
                gmin = min(gap); res['underground']['least_cover_over_a_buried_built_block'] = gmin[0]; res['underground']['buried_block_at'] = gmin[1]
                if gmin[0] <= 6: prob.append('only %.0f blocks of cover over a buried built block at %s' % gmin)
    # design targets
    tg = []
    if res['average_grade_1_in'] and res['average_grade_1_in'] < 8: tg.append('average grade 1 in %.1f (target 1 in 8 or gentler)' % res['average_grade_1_in'])
    if res['steepest_8_block_window_1_in'] and res['steepest_8_block_window_1_in'] < 6: tg.append('steepest 8 blocks 1 in %.1f (target 1 in 6 or gentler)' % res['steepest_8_block_window_1_in'])
    if res['min_inside_radius'] < 10: tg.append('inside radius %.1f at distance %.0f (target 10)' % (res['min_inside_radius'], res['min_radius_at']))
    if res['flat_start'] < 10 - 1e-6: tg.append('only %.1f flat blocks at the gate' % res['flat_start'])
    if res['flat_end'] < 10 - 1e-6: tg.append('only %.1f flat blocks at the top' % res['flat_end'])
    pz, px = np.nonzero(pits_in_reach)
    res['open_pits_inside_side_slope_reach'] = dict(columns=int(len(pz)), box=[int(px.min() + g.x0), int(pz.min() + g.z0), int(px.max() + g.x0), int(pz.max() + g.z0)] if len(pz) else None,
                                                    note='the generator would fill these unless it masks them; they are left out of the numbers here')
    if (site['pit'] & s['surf']).any(): prob.append('the surface runs over an open pit')
    res['constraint_problems'] = prob; res['targets_missed'] = tg
    res['_arrays'] = dict(t=t, cx=cx, cz=cz, prof=prof, dr=dr, sr=sr, R=R, **s)
    return res


def report(r):
    o = r['outside_box']; c = r['centre_line']; e = r['surface_edge']; b = r['closest_built']
    lines = ['%s: length %.0f, climb %.0f (y %.0f -> %.0f), average 1 in %.1f on the ramp, steepest 8 blocks 1 in %.1f, tightest inside radius %.1f (at %.0f)' % (
        r['name'], r['length'], r['climb'], r['y_start'], r['y_end'], r['average_grade_1_in'], r['steepest_8_block_window_1_in'], r['min_inside_radius'], r['min_radius_at']),
        '  owner side: %.0f blocks of road, %d columns touched (%d paved), %d with trees (%d trunks); cut %d / fill %d blocks' % (o['road_length'], o['columns_touched'], o['surface_columns'], o['tree_columns'], o['tree_trunks'], o['blocks_cut'], o['blocks_filled']),
        '  centre line max cut %.1f / fill %.1f outside the box (in box %.1f / %.1f); surface edge max cut %.1f / fill %.1f outside (in box %.1f / %.1f)' % (
            c['max_cut_outside_box'], c['max_fill_outside_box'], c['max_cut_in_box'], c['max_fill_in_box'], e['max_cut_outside_box'], e['max_fill_outside_box'], e['max_cut_in_box'], e['max_fill_in_box']),
        '  built: hilltop building %.1f from the surface; nearest other built block %.1f from the surface, %.1f from the side slopes %s' % (b['hilltop_building_to_surface'], b['other_built_to_surface'], b['other_built_to_side_slopes'], b['other_built_block'])]
    if 'underground' in r: lines.append('  underground: ' + json.dumps(r['underground']))
    for p in r['constraint_problems']: lines.append('  PROBLEM: ' + p)
    for p in r['targets_missed']: lines.append('  target missed: ' + p)
    return '\n'.join(lines)


if __name__ == '__main__':
    J = json.load(open(sys.argv[1])); site = load_site(*sys.argv[2:3])
    for o in J['options']:
        print(report(evaluate(o, site, o.get('y_end'))))
