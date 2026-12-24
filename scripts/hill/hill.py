#!/usr/bin/env python3
"""hill.py - the base inside the hill as ONE datapack.
    python3 hill.py --plan <plan.json> [--phase 1] [--before <region dir>] [--out <dir>] [--no-replay]
writes <out>/hill_pack.zip (command /function hill:start), report.json, target.npz (the finished world of the work volume and the mask of changed cells).
design.py draws the finished world, packer.py turns the difference into commands, replay.py plays them back and must find 0 differences."""
import argparse, resource, time
from design import *
import packer, replay


def work_boxes(d, ch):
    """boxes where people and animals must not be while the work runs: every space of the plan, and outside the changed cells themselves, in pieces of 8 x 8 columns with their exact extent"""
    v = d.v; out = []; rest = ch.copy(); n = 8
    for s in d.sp: b = s.box; out.append([b[0], b[1] - 1, b[2], b[3], b[4] + 1, b[5]])
    for b in out: v.box(rest, [b[0] - 2, b[1] - 3, b[2] - 2, b[3] + 2, b[4] + 6, b[5] + 2], False)
    for i in range(v.nz // n + 1):
        run = None
        for j in range(v.nx // n + 1):
            q = rest[:, i * n:i * n + n, j * n:j * n + n]
            if not q.any(): run = None; continue
            yy, zz, xx = np.nonzero(q); b = [j * n + int(xx.min()) + v.x0, int(yy.min()) + v.y0, i * n + int(zz.min()) + v.z0, j * n + int(xx.max()) + v.x0, int(yy.max()) + v.y0 + 1, i * n + int(zz.max()) + v.z0]
            if run and run[3] + 1 == b[0] and run[2] == b[2] and run[5] == b[5] and abs(run[1] - b[1]) <= 6: run[3] = b[3]; run[1] = min(run[1], b[1]); run[4] = max(run[4], b[4])
            else: run = b; out.append(b)
    return out


def standing_things(region, boxes):
    """what the guard of the pack would find in the before world: entities of the kinds in packer.KEEP whose place lies in a work box, and animals that belong to somebody"""
    import zlib, glob
    out = []; keep = set(packer.KEEP); ani = set(packer.ANIMALS)
    for p in glob.glob(region.rstrip('/').replace('/region', '/entities') + '/r.-3.*.mca'):
        raw = open(p, 'rb').read()
        for i in range(1024):
            o = int.from_bytes(raw[4 * i:4 * i + 3], 'big') * 4096
            if not o: continue
            m = int.from_bytes(raw[o:o + 4], 'big')
            for e in RS.read_nbt(zlib.decompress(raw[o + 5:o + 4 + m]), ('Entities',)).get('Entities', ()):
                q = [math.floor(float(c)) for c in e['Pos']]
                if not any(b[0] <= q[0] <= b[3] and b[1] <= q[1] <= b[4] and b[2] <= q[2] <= b[5] for b in boxes): continue
                own = e['id'] in keep or e['id'] in ani and ('Owner' in e or e.get('Tame') == 1 and e['id'] != 'minecraft:camel' or 'CustomName' in e or 'leash' in e)
                out.append([e['id'], q, 'stops the run' if own else 'moved or left'])
    return out


def vehicle_zones(d):
    """where the middle of a parked vehicle (Sable, a body of 12 x 7 in any direction) must not be when the work runs, because new solid blocks would come into its space: rectangles x0, z0, x1, z1.
    Left out: the opening of the main gate, where the owner's Humvee stood in the copy of 04:22; the release tester ran the work round it and it was not touched."""
    v = d.v; k = v.cls(); soft = [C_AIR, C_WATER, C_LAVA, C_PLANT, C_OTHERFLUID]; a, b = 69 - v.y0, 76 - v.y0; sT, sB = ~np.isin(k[v.T[a:b]], soft), ~np.isin(k[v.B[a:b]], soft); new = (sT & ~sB).any(0); free = (~sB[:5]).all(0)
    bad, fit = np.zeros_like(new), free.copy()
    for dz in range(-8, 9):
        for dx in range(-8, 9):
            if math.hypot(max(0, abs(dx) - .5), max(0, abs(dz) - .5)) <= 7.0: bad |= sh(new[None], 0, dz, dx)[0]
            if abs(dz) <= 3 and abs(dx) <= 3: fit &= sh(free[None], 0, dz, dx)[0]
    g = LAY.GATE_PARK; bad &= ~((d.xx >= g[0]) & (d.xx <= g[2]) & (d.zz >= g[1]) & (d.zz <= g[3])); need = bad & fit; may = bad | ~fit; may &= ~((d.xx >= g[0]) & (d.xx <= g[2]) & (d.zz >= g[1]) & (d.zz <= g[3])); out = []
    for q in packer.boxes_for(need[None], may[None]): out.append([q[2] + v.x0, q[1] + v.z0, q[5] + v.x0, q[4] + v.z0])
    return [[int(c) for c in q] for q in out]


def record_probes(d, C):
    """a few blocks that say whether a finished hill is really there: one high up in every hall and in both gates, never where a house, a vehicle or a hand comes"""
    v = d.v; T = v.T; out = [((-1237, 68, 4691), 'minecraft:polished_deepslate')]; names = [base(q) for q in v.states]; roof = np.isin(T, [i for i, n in enumerate(names) if n in ('minecraft:deepslate_tiles', 'minecraft:polished_deepslate', 'minecraft:gray_concrete', 'minecraft:yellow_concrete')]) & C.changed & ~d.PROT; roof &= d.YW >= 77
    for q in d.lots: r = q['rect']; roof[:q['y1'] + 1 - v.y0, r[1] - v.z0:r[3] - v.z0 + 1, r[0] - v.x0:r[2] - v.x0 + 1] = False
    for s in d.sp:
        b = s.box; m = np.zeros_like(roof); sl = v.sl(b[0] - 1, b[3] + 1, 77, b[4] + 4, b[2] - 1, b[5] + 1); m[sl] = roof[sl]
        if not m.any(): continue
        p = np.argwhere(m); c = p[np.argmin(np.abs(p - [b[4] + 1 - v.y0, (b[2] + b[5]) // 2 - v.z0, (b[0] + b[3]) // 2 - v.x0]).sum(1))]; q = ((int(c[2]) + v.x0, int(c[0]) + v.y0, int(c[1]) + v.z0), names[T[tuple(c)]])
        if q not in out: out.append(q)
    return out


def safe_spots(d, boxes, n=12):
    """level grass in the open, outside every work box, for animals that stand in the way"""
    v = d.v; out = []; k = v.cls(); B = v.B; g = v.id('minecraft:grass_block[snowy=false]')
    inb = np.zeros((v.nz, v.nx), bool)
    for b in boxes: inb[max(0, b[2] - v.z0 - 3):b[5] - v.z0 + 4, max(0, b[0] - v.x0 - 3):b[3] - v.x0 + 4] = True
    inb |= grow2(d.F0 | d.ROAD0, 2)                                 # not behind the fence of the airbase, not on a road
    cz, cx = 4872 - v.z0, -1190 - v.x0; order = sorted(((abs(z - cz) + abs(x - cx), z, x) for z in range(3, v.nz - 3, 2) for x in range(3, v.nx - 3, 2)))
    for _, z, x in order:
        y = int(d.gh[z, x])
        if inb[z, x] or not 0 < y < v.ny - 6 or B[y, z, x] != g or d.NOGO[y, z, x]: continue
        if (np.abs(d.gh[z - 1:z + 2, x - 1:x + 2] - y) > 0).any() or not (k[B[y + 1:y + 4, z - 1:z + 2, x - 1:x + 2]] == C_AIR).all(): continue
        if any((z + v.z0 - q[2]) ** 2 + (x + v.x0 - q[0]) ** 2 < 36 for q in out): continue
        out.append((x + v.x0, y + 1 + v.y0, z + v.z0))
        if len(out) >= n: break
    return out


def probes_for(d, C, n=150):
    """cells for the self-check: spread over the whole work and over every kind of finished block"""
    v = d.v; T = v.T; ch = C.changed; rng = np.random.default_rng(11); out = []; names = [base(q) for q in v.states]
    sts, cnt = np.unique(T[ch], return_counts=True); words = {'minecraft:air': 'free space'}
    for st, c in sorted(zip(sts.tolist(), cnt.tolist()), key=lambda q: -q[1]):
        if klass(v.states[st]) == C_PLANT: continue                   # a sheep may eat it before the check
        m = min(14 if c > 3000 else 8 if c > 500 else 3 if c > 20 else 1, c); a = np.argwhere(ch & (T == st)); a = a[rng.permutation(len(a))]; got = []
        for y, z, x in a.tolist():
            if all((y - q[0]) ** 2 + (z - q[1]) ** 2 + (x - q[2]) ** 2 > 100 for q in got) or len(got) < 1: got.append((y, z, x))
            if len(got) >= m: break
        out += [((x + v.x0, y + v.y0, z + v.z0), names[st], words.get(names[st], names[st].split(':')[1].replace('_', ' '))) for y, z, x in got]
    have = {((k[0]) >> 4, (k[2]) >> 4) for k, _, _ in out}; kl = v.cls()             # and at least one in every chunk that is changed: a whole block if there is one
    yy, zz, xx = np.nonzero(ch); cx, cz = (xx + v.x0) >> 4, (zz + v.z0) >> 4
    for c in sorted(set(zip(cx.tolist(), cz.tolist())) - have):
        i = np.nonzero((cx == c[0]) & (cz == c[1]))[0]; k = kl[T[yy[i], zz[i], xx[i]]]; i = i[np.isin(k, [C_BUILT, C_GROUND])] if np.isin(k, [C_BUILT, C_GROUND]).any() else i[k != C_PLANT] if (k != C_PLANT).any() else i; j = i[len(i) // 2]
        nm = names[T[yy[j], zz[j], xx[j]]]; out.append(((int(xx[j]) + v.x0, int(yy[j]) + v.y0, int(zz[j]) + v.z0), nm, words.get(nm, nm.split(':')[1].replace('_', ' '))))
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--plan', required=True); ap.add_argument('--phase', type=float, default=1); ap.add_argument('--before', default=S + 'runs/6/world/region'); ap.add_argument('--out', default=S + 'base/build/out'); ap.add_argument('--no-replay', action='store_true')
    a = ap.parse_args(); t = time.time(); os.makedirs(a.out, exist_ok=True)
    d = Design(a.plan, a.before, a.phase).build(); v = d.v; print('design %.1f s' % (time.time() - t)); [print('   note:', q) for q in d.notes]; print('   kept:', d.kept)
    ins = d.A | d.REC | d.RREC
    for q in d.HOLE: ins[q[1] - v.y0, q[2] - v.z0, q[0] - v.x0] = True
    C = packer.compile_commands(v, d.PLUG, inside=ins & ~d.PROT); print('commands %.1f s' % (time.time() - t))
    steps = packer.steps_of(C.cmds); boxes = work_boxes(d, C.changed); spots = safe_spots(d, boxes); probes = probes_for(d, C)
    assert len(spots) >= 4, spots
    things = standing_things(a.before, boxes); stop = [q for q in things if q[2] == 'stops the run']; print('entities in the work boxes (%d boxes): %s' % (len(boxes), things[:12]))
    if stop: print('WARNING: with the world as it is the pack would stop because of', stop)
    pre = [((-1150, 68, 4787), 'minecraft:polished_deepslate', 'the forecourt behind the hangars')]
    key = d.plan['key']; rep = packer.write_pack(a.out, v, steps, C, boxes, spots, probes, pre, key, dict(done='Done. Self-check passed: the tunnels, the drive, the doors and the building lots are finished.'), marks=d.MARK[::2], parked=vehicle_zones(d), may_park=LAY.GATE_PARK, record=record_probes(d, C))
    st = json.dumps(v.states).encode(); np.savez_compressed(os.path.join(a.out, 'target.npz'), T=v.T.astype(np.uint16), changed=C.changed, origin=np.array([v.x0, v.y0, v.z0]), states=np.frombuffer(st, np.uint8))
    n = {q: int(c) for q, c in zip(*np.unique(C.phase[C.changed], return_counts=True))}
    rep.update(plan=os.path.abspath(a.plan), phase=a.phase, before=a.before, volume=[v.x0, v.y0, v.z0, v.x1, v.y1, v.z1], changed_cells=int(C.changed.sum()), entities_in_the_area=things, by_phase={str(k): c for k, c in n.items()}, tags=dict(nat=C.nat, rub=C.rub), notes=d.notes, kept=d.kept, seals=d.seal_n, probes=[[list(k), n_, w] for k, n_, w in probes],
               floor_cells=[[int(x) + v.x0, int(d.fy[z, x]) + 1 + v.y0, int(z) + v.z0] for z, x in np.argwhere(d.fy >= 0)] + [list(q) for q in sorted(set(d.HOLE)) if q[1] == 69 and d.fy[q[2] - v.z0, q[0] - v.x0] < 0], signs=[[list(k), q] for k, q in sorted(d.signs.items())], checks=getattr(d, 'checks', {}), planted=getattr(d, 'planted', []), lots=[dict(id=q['e']['id'], name=q['e']['name_on_base'], hut=q['hut'], rect=q['rect'], floor=q['floor'], front=q['e']['front']) for q in d.lots])
    json.dump(rep, open(os.path.join(a.out, 'report.json'), 'w'), indent=1, default=str)
    if not a.no_replay:
        bad, writes = replay.run(rep['zip'], a.before, os.path.join(a.out, 'target.npz')); rep['replay'] = dict(different=bad, writes=writes); json.dump(rep, open(os.path.join(a.out, 'report.json'), 'w'), indent=1, default=str)
    print('done %.1f s, %d MB' % (time.time() - t, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024)); return 1 if not a.no_replay and bad else 0


if __name__ == '__main__': sys.exit(main())
