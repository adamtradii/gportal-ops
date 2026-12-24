"""Assemble the finished style pack: blueprints + pack.json + icons -> dist/military_base and a zip."""
import json, os, shutil, sys, zipfile
from paths import HOME, OUT, ASSETS, DIST
SRC = OUT; DST = DIST+'/US Military Base'; VERSION = '1'      # raise VERSION for every release, players only download again when it changes
META = {'icon': 'military_base.png', 'name': 'US Military Base', 'authors': ['Selion'],
        'desc': 'A working airbase: green arched hangars, barracks huts, dark deepslate trim, concrete pads and floodlights. Every lot is a multiple of 8 blocks, so huts, roads and fences line up.',
        'mods': ['structurize', 'minecolonies'], 'version': VERSION, 'pack-format': '1'}
def main():
    import icons, packicon
    if not os.path.isdir(SRC): sys.exit('nothing built yet, run: python src/build.py')
    shutil.rmtree(DST, ignore_errors=True); os.makedirs(DST, exist_ok=True)
    n = 0
    for r, _, fs in os.walk(SRC):
        for f in fs:
            if not f.endswith('.blueprint'): continue
            rel = os.path.relpath(os.path.join(r, f), SRC); d = os.path.join(DST, rel); os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copyfile(os.path.join(SRC, rel), d); n += 1
    icons.make(ASSETS); packicon.main()
    for c in sorted(os.listdir(DST)):
        if os.path.isdir(f'{DST}/{c}'):
            for i in ('icon.png', 'icon_disabled.png'): shutil.copyfile(f'{ASSETS}/{c}/{i}', f'{DST}/{c}/{i}')
    shutil.copyfile(ASSETS+'/military_base.png', DST+'/military_base.png')
    json.dump(META, open(DST+'/pack.json', 'w'), indent=2)
    z = DIST+'/US Military Base.zip'
    with zipfile.ZipFile(z, 'w', zipfile.ZIP_DEFLATED) as o:
        for r, ds, fs in sorted(os.walk(DST)):
            ds.sort()
            for f in sorted(fs): p = os.path.join(r, f); o.write(p, os.path.relpath(p, DST))
    print(n, 'blueprints', os.path.getsize(z)//1024, 'KB zip', sorted(os.listdir(DST)))
if __name__ == '__main__': main()
