"""Where is a block used. usage: find_block.py <folder> <substring>"""
import sys, glob, os, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tags_dump import info
for p in sorted(glob.glob(sys.argv[1]+'/**/*.blueprint', recursive=True)):
    n, s, g, pal, st, off, te, tags = info(p)
    for i, nm in enumerate(pal):
        if sys.argv[2] in nm:
            c = np.argwhere(g == i)
            if len(c): print(p[len(sys.argv[1]):], nm, st[i], len(c), 'at file x,y,z', [(int(x), int(y), int(z)) for y, z, x in c[:4]])
