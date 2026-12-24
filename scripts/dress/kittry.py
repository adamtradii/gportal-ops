#!/usr/bin/env python3
"""kittry.py: can the airbase zip travel in the base kit, and does the old airport_to_grassland.zip go? Real tools of main, small FTP server, a folder that looks like the server's root. No game."""
import json, os, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit as K
S = K.S; R = S + '/dress/runs/kit1'; ROOT = R + '/root'; lf = open(R + '/log.txt', 'w')
log = lambda t: (print(t[:3500], flush=True), lf.write(t + '\n'), lf.flush())
AIR, HILL, COL, JS = sys.argv[1:5]


def root():
    shutil.rmtree(ROOT, ignore_errors=True); [os.makedirs(ROOT + '/' + d) for d in ('world4/datapacks', 'config', 'kubejs/server_scripts', 'logs')]
    shutil.copy(S + '/live/now0422/level.dat', ROOT + '/world4/'); shutil.copy(K.WT + '/pack/datapacks/airport_to_grassland.zip', ROOT + '/world4/datapacks/')
    for n in ('structurize-server.toml', 'minecolonies-server.toml'): shutil.copy('%s/labsrv/config/%s' % (S, n), ROOT + '/config/')
    shutil.copy(S + '/lab-dress/kubejs/server_scripts/main.js', ROOT + '/kubejs/server_scripts/') if os.path.exists(S + '/lab-dress/kubejs/server_scripts/main.js') else None
    shutil.copy(S + '/lab-dress/server.properties', ROOT + '/'); open(ROOT + '/logs/latest.log', 'w').write('[13:00:00] [Server thread/INFO] [minecraft/MinecraftServer]: Stopping server\n')


def there(): return sorted(os.listdir(ROOT + '/world4/datapacks'))


root(); k = K.Kit(R + '/repo', log); shutil.rmtree(k.repo, ignore_errors=True); shutil.copytree(K.WT, k.repo, ignore=shutil.ignore_patterns('.git', '__pycache__')); k.airbase = AIR
print('\n=== A: all four files with one `base_kit.py add`, exactly as in BASE-KIT.md section 2')
r = subprocess.run([sys.executable, 'scripts/base_kit.py', 'add', AIR, HILL, COL, JS], cwd=k.repo, capture_output=True, text=True); log('add: exit %d\n%s' % (r.returncode, r.stdout + r.stderr))
if r.returncode == 0:
    k.sha = K.sha(k.repo + '/pack/basekit/manifest.json'); k.ftp(ROOT)
    for m, c in (('check', ''), ('upload', 'STOPPED'), ('check', '')): log('%s -> exit %d' % (m, k.base_kit(m, c)[0]))
    print('A result: world4/datapacks holds', there()); k.close()
print('\n=== B: the airbase zip takes the place and the name of the old one ("replace": true)')
kj = k.repo + '/pack/basekit/kit.json'; j = json.load(open(kj))
for e in j['entries']:
    if e['destination'].endswith('airbase_terrain.zip'): e['destination'] = 'world4/datapacks/airport_to_grassland.zip'; e['replace'] = True
json.dump(j, open(kj, 'w'), indent=1); r = subprocess.run([sys.executable, 'scripts/base_kit.py', 'manifest'], cwd=k.repo, capture_output=True, text=True); log('manifest: exit %d\n%s' % (r.returncode, r.stdout + r.stderr))
print('\n=== C: only the old zip away, with "World datapack"')
r = subprocess.run("grep -nE \"MODE|remove\" scripts/datapack_guard.py | head -20", shell=True, cwd=k.repo, capture_output=True, text=True); print(r.stdout)
