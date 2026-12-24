"""material list per blueprint: python mats.py fundamentals/builder1 ..."""
import sys, collections; from paths import OUT
from bp import load
import numpy as np
O = OUT+'/'
FREE = {'air', 'blocksubstitution', 'blocksolidsubstitution', 'blockfluidsubstitution', 'blocktagsubstitution', 'water', 'decorationcontroller', 'blockminecoloniesnamedgrave'}
def mats(p):
    n, s, b = load(O+p+'.blueprint'); c = collections.Counter(); u, k = np.unique(b, return_counts=True)
    for i, q in zip(u, k):
        e = n['palette'][int(i)]; nm = str(e['Name']).split(':')[1]; pr = {a: str(v) for a, v in e.get('Properties', {}).items()}
        if nm in FREE or nm.startswith('blockhut') or nm.endswith('quarry') or pr.get('part') == 'foot' or pr.get('half') == 'upper': continue
        c[nm] += int(q)*(2 if pr.get('type') == 'double' else 1)
    return c
if __name__ == '__main__':
    for p in sys.argv[1:]:
        c = mats(p); print(p, sum(c.values()), 'blocks:', ', '.join(f'{v} {k}' for k, v in c.most_common(30)))
