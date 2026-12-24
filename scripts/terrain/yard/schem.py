"""Read the airbase schematic WITH block states. World mapping (from the lead): schematic (sx, sy, sz) -> world (-969 - sz, 69 + sy, 4600 + sx)."""
import sys, gzip, pickle, numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad/'; sys.path.insert(0, S)
from nbtlib_ import nbt
F = S + 'sch/schematics/uploaded/Selion/military_airbase.nbt'


def state_str(p):
    pr = p.get('Properties')
    if not pr: return p['Name']
    return p['Name'] + '[' + ','.join('%s=%s' % (k, pr[k]) for k in sorted(pr)) + ']'


def load():
    t = nbt(gzip.decompress(open(F, 'rb').read()))
    sx, sy, sz = t['size']; pal = [state_str(p) for p in t['palette']]
    A = np.full((sy, sz, sx), -1, np.int16)
    for b in t['blocks']:
        x, y, z = b['pos']; A[y, z, x] = b['state']
    return A, pal, t['size'], [(b['pos'], b['nbt'].get('id')) for b in t['blocks'] if 'nbt' in b], t.get('entities', [])


if __name__ == '__main__':
    A, pal, size, be, ents = load()
    print('size (sx, sy, sz)', size, 'palette', len(pal), 'block entities', len(be), 'entities', len(ents))
    pickle.dump((pal, size, be), open(S + 'road/yard/schem.pkl', 'wb')); np.save(S + 'road/yard/schem.npy', A)
    for i, p in enumerate(pal): print(i, p)
