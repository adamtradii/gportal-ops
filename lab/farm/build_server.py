#!/usr/bin/env python3
"""build_server.py <folder>: the test server of the lab farm, built on GitHub's machine exactly like the real one. No secret, no contact with the real server.

  pack      Create Ultimate Selection 2 13.9.0, the server pack (scripts/build_cus2.py: size and checksum pinned, client-only mods left out)
  loader    NeoForge 21.1.268 from maven.neoforged.net (checksum pinned), which fetches the game itself from Mojang
  fix       Loconautics without its broken cannon hook, as on the real server (scripts/patch_loconautics.py)
  add-ons   MineColonies Tweaks 3.33 and Compatibility 3.60 from CurseForge (scripts/colony_addons.py: size and checksum pinned) with their settings file

Everything of others is downloaded again by the machine that needs it (or comes out of its cache); nothing of it is ever kept in this repository.
What changes from test to test (world, data packs, scripts, building pack, test mods, server.properties) is not in this folder: run_job.py adds it."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'scripts'))
import build_cus2 as C       # noqa: E402
import colony_addons as A    # noqa: E402

NEOFORGE = '21.1.268'
INSTALLER = 'https://maven.neoforged.net/releases/net/neoforged/neoforge/%s/neoforge-%s-installer.jar' % (NEOFORGE, NEOFORGE)
INSTALLER_SHA256 = '6e9da1f350ab34b303ebdec2d446389bd176632d84b61f7ba52eb5a80086c8ff'
LOCONAUTICS = 'mods/loconautics-0.1.4BETA.jar'
STAMP = '.farm-server.json'


def say(*a): print(time.strftime('%H:%M:%S', time.gmtime()), *a, flush=True)


def java():
    """Java 21: the runner image has it beside older ones"""
    h = os.environ.get('JAVA_HOME_21_X64') or os.environ.get('JAVA_HOME', '')
    p = os.path.join(h, 'bin', 'java')
    return p if os.path.exists(p) else 'java'


def sha256(path):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def run(cmd, tries=1, **kw):
    for i in range(tries):
        t = time.time()
        r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors='replace', **kw)
        say('%s -> exit %d after %.0f s' % (' '.join(map(str, cmd))[:160], r.returncode, time.time() - t))
        if r.returncode == 0:
            return r.stdout
        print(r.stdout[-3000:], flush=True)
        time.sleep(10)
    raise SystemExit('failed %d time(s): %s' % (tries, ' '.join(map(str, cmd))[:200]))


def fetch(url, dest, want, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'lab-farm'}), timeout=120) as r, open(dest, 'wb') as f:
                shutil.copyfileobj(r, f, 1 << 20)
            if sha256(dest) == want:
                return
            say('%s: another checksum than expected (%d bytes)' % (os.path.basename(dest), os.path.getsize(dest)))
        except OSError as e:
            say('%s: try %d: %s' % (os.path.basename(dest), i + 1, e))
        time.sleep(5 * (i + 1))
    raise SystemExit('could not download ' + url)


def main():
    out = os.path.abspath(sys.argv[1])
    work = out + '.work'
    for p in (out, work):
        shutil.rmtree(p, ignore_errors=True)
        os.makedirs(p)
    env = dict(os.environ, STAGE=os.path.join(work, 'stage'), CACHE=os.path.join(work, 'cache'), SOURCE='serverpack')
    text = run([sys.executable, os.path.join(REPO, 'scripts', 'build_cus2.py')], 3, cwd=work, env=env)
    print('\n'.join(l for l in text.split('\n') if 'STAGED' in l or 'left out' in l or 'error' in l.lower())[:4000], flush=True)
    shutil.rmtree(os.path.join(work, 'cache'))                     # the zip: 0.8 GB of disk
    for q in os.listdir(os.path.join(work, 'stage')):
        shutil.move(os.path.join(work, 'stage', q), os.path.join(out, q))

    jar = os.path.join(work, 'installer.jar')
    fetch(INSTALLER, jar, INSTALLER_SHA256)
    run([java(), '-jar', jar, '--installServer', out], 3, cwd=work)

    loc = os.path.join(out, LOCONAUTICS)
    run([sys.executable, os.path.join(REPO, 'scripts', 'patch_loconautics.py'), loc, os.path.join(work, 'patched.jar')])
    os.replace(os.path.join(work, 'patched.jar'), loc)

    for e in A.FILES:
        C.download(A.CDN % (*divmod(e['id'], 1000), e['name']), os.path.join(out, 'mods', e['name']), e['size'], e['sha512'])
        say('%s: the tested file' % e['name'])
    os.makedirs(os.path.join(out, 'config'), exist_ok=True)
    with open(os.path.join(out, A.SETTINGS), 'wb') as f:
        f.write(A.OURS)
    with open(os.path.join(out, 'eula.txt'), 'w') as f:
        f.write('eula=true\n')

    jars = sorted(os.listdir(os.path.join(out, 'mods')))
    listing = ''.join('%s %d %s\n' % (j, os.path.getsize(os.path.join(out, 'mods', j)), sha256(os.path.join(out, 'mods', j))) for j in jars)
    size = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(out) for f in fs)
    stamp = {'jars': len(jars), 'mods_sha256': hashlib.sha256(listing.encode()).hexdigest(), 'bytes': size, 'neoforge': NEOFORGE, 'built': time.strftime('%Y-%m-%d %H:%M', time.gmtime())}
    json.dump(stamp, open(os.path.join(out, STAMP), 'w'))
    shutil.rmtree(work)
    say('server folder ready:', stamp)


if __name__ == '__main__':
    main()
