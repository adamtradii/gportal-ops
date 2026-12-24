#!/usr/bin/env python3
"""replay.py - plays the finished datapack on the before world, in the order the game will do it, and compares with the target. Independent of the generator: reads only the zip,
the region files and target.npz.   python3 replay.py --zip hill_pack.zip --before <region dir> --target target.npz
Exit code 0 only when every cell of the work volume equals the target."""
import argparse, json, re, sys, zipfile
import numpy as np
from hilllib import R, RS, AIR


def parse(q):
    """'fill x y z x y z state[nbt] replace #tag' -> (box, state, tag)"""
    w = q.split(' ', 7); assert w[0] == 'fill', q
    rest = w[7]; m = re.match(r'^([a-z0-9_:/]+(?:\[[^\]]*\])?)(\{.*\})? replace #([a-z0-9_:]+)$', rest); assert m, q
    return [int(p) for p in w[1:7]], RS.norm_state(m.group(1)), m.group(3)


def run(zp, region, target, log=print):
    z = zipfile.ZipFile(zp); ns = 'hill'; fn = lambda n: z.read('data/%s/function/%s.mcfunction' % (ns, n)).decode().split('\n')[:-1]
    tags = {}
    t = np.load(target); states = json.loads(bytes(t['states']).decode()); x0, y0, z0 = (int(q) for q in t['origin']); T = t['T']; t_ch = t['changed']; ny, nz, nx = T.shape
    s = R.load_world(region, x0, x0 + nx - 1, y0, y0 + ny - 1, z0, z0 + nz - 1); W = s.ids
    seq = [re.search(r'run return run function hill:(\S+)$', q).group(1) for q in fn('tick') if re.search(r'matches \d+ run return run function', q)]
    n = 0; writes = 0; outside = 0; t_air = states.index('minecraft:air')          # the broom may only go over cells that are free in the finished world
    for nm in seq:
        if not nm.startswith('s_'): continue
        for q in fn(nm):
            if not q.startswith('fill'): assert q.startswith(('execute unless loaded', 'execute unless data storage hill:base {run:1b} run return fail', 'scoreboard players set m_')), q; continue
            b, st, tag = parse(q); n += 1
            if tag not in tags: tags[tag] = {e['id'] for e in json.loads(z.read('data/%s/tags/block/%s.json' % tuple(tag.split(':'))))['values']}
            assert x0 <= b[0] <= b[3] < x0 + nx and y0 <= b[1] <= b[4] < y0 + ny and z0 <= b[2] <= b[5] < z0 + nz, q
            sl = (slice(b[1] - y0, b[4] - y0 + 1), slice(b[2] - z0, b[5] - z0 + 1), slice(b[0] - x0, b[3] - x0 + 1)); i = s.id(st); a = W[sl]
            outside += int((~t_ch[sl]).sum()) if tag != 'hill:loo' else int((T[sl] != t_air).sum()); ok = np.array([p.split('[')[0] in tags[tag] for p in s.states]); m = ok[a] & (a != i); writes += int(m.sum()); a[m] = i
            vol = (b[3] - b[0] + 1) * (b[4] - b[1] + 1) * (b[5] - b[2] + 1); assert vol <= 32768, q
    tr = np.array([s.id(p) for p in states]); d = W != tr[T]
    log('replayed %d fills in %d steps, %d block writes; different from the target: %d cells; cells covered by a fill but not in the mask: %d' % (n, len(seq), writes, int(d.sum()), outside))
    for y, zz, x in np.argwhere(d)[:12]: log('   ', x + x0, y + y0, zz + z0, 'is', s.states[W[y, zz, x]], 'should be', states[T[y, zz, x]])
    return int(d.sum()) + outside, writes


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--zip', required=True); ap.add_argument('--before', required=True); ap.add_argument('--target', required=True); a = ap.parse_args()
    sys.exit(1 if run(a.zip, a.before, a.target)[0] else 0)
