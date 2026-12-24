"""Build the blueprints. python src/build.py [h_module] [path filter]   no arguments = everything, from scratch"""
import sys, os, shutil, importlib
from paths import SRC, OUT
from shapes import *
def make(mods, only=None):
    n = 0; made = []
    for name in mods:
        mod = importlib.import_module(name)
        for path, w, d, h, levels, f, fn in mod.REG:
            if only and not any(o in path for o in only): continue
            for l in range(1, levels+1) if levels else [0]:
                b = BP(path+(str(l) if levels else ''), w, d, h, f)
                fn(b, l, M(l)) if levels else fn(b)
                assert b.anchor, path
                if b.clip: print('CLIP', b.path, b.clip)
                b.save(OUT); made.append(b); n += 1
    return made
if __name__ == '__main__':
    if len(sys.argv) == 1: shutil.rmtree(OUT, ignore_errors=True)
    a = [x for x in sys.argv[1:] if x.startswith('h_')]; o = [x for x in sys.argv[1:] if not x.startswith('h_')]
    print(len(make(a or [x[:-3] for x in sorted(os.listdir(SRC)) if x.startswith('h_')], o)), 'blueprints')
