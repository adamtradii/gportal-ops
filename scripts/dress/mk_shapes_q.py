"""all block ids that can stand in the area before or after the evening -> q_shapes.txt (question to the game: their collision shapes, light, spawn rules)"""
import sys, glob, json, zipfile, gzip, io
sys.path.insert(0, '/tmp/claude-0/s/964308353904/scratchpad/dress')
import anvil as A, numpy as np
S = '/tmp/claude-0/s/964308353904/scratchpad'; ids = set()
for w in (S + '/live/now0422/region', S + '/runs/6/world/region', S + '/runs_hill/5/world/region'):
    r = A.Regions(w)
    for cz in range(4544 >> 4, 5136 >> 4):
        for cx in range(-1344 >> 4, -928 >> 4):
            c = r.chunk(cx, cz)
            for s in (c or {}).get('sections', ()):
                for q in (s.get('block_states') or {}).get('palette', ()): ids.add(q['Name'])
print(len(ids))
for f in glob.glob('/home/user/wt-dress/pack/us-military-base/dist/US Military Base/**/*.blueprint', recursive=True): ids |= {A.base(q) for q in A.Blueprint(f).names}
t = np.load(S + '/runs_hill/5/target.npz'); ids |= {A.base(q) for q in json.loads(bytes(t['states']).decode())}
z = zipfile.ZipFile(S + '/runs/6/airbase_terrain.zip')
for n in z.namelist():
    if n.endswith('.nbt'): ids |= {q['Name'] for q in A.nbt(gzip.decompress(z.read(n)))['palette']}
ids |= {'minecraft:air', 'minecraft:cave_air', 'minecraft:void_air'}
open(S + '/dress/q_shapes.txt', 'w').write('\n'.join(sorted(ids)) + '\n'); print(len(ids), 'ids')
