#!/usr/bin/env python3
"""Rebuild the pack the server has NOW (the rollback source), into old/stage, before anything is deleted.

Reads current.txt (the server's .tfg-version marker, from `tfg_ftp.py current`):
  "<tag>"          plain TFG  -> PACK=tfg, the TFG serverpack of that tag
  "<tag>+cf<n>"    Crownfall  -> the TFG serverpack of that tag + the additions lock whose additions_version is n, taken
                   from this repo's git history (the newest commit holding it), with the overrides of that same commit
Anything else ("none", unknown cf<n>, a failed download) -> old/why.txt says why and old/stage is NOT made; the workflow's
backup step then reports "rollback not possible" and a SCHEDULED run refuses to install. Never exits non-zero for a
missing source (the gate decides); exits 1 only on a bug. Needs a full git history (checkout fetch-depth: 0).
Env: GH_TOKEN (release lookup), GITHUB_REPOSITORY. Writes old/version.txt, old/why.txt.
"""
import json
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = 'pack/crownfall/additions.json'
OVR = 'pack/crownfall/overrides'


def say(m):
    print(m, flush=True)


def why(text):
    os.makedirs('old', exist_ok=True)
    open('old/why.txt', 'w').write(text + '\n')
    say('rollback source NOT built: ' + text)
    shutil.rmtree('old/stage', ignore_errors=True)
    return 0


def parse_marker(m):
    """(tag, cf number or None) or None for a marker that names no pack."""
    m = (m or '').strip()
    r = re.fullmatch(r'v?([0-9]+(?:\.[0-9]+)+)(?:\+cf([0-9A-Za-z.]+))?', m)
    if not r:
        return None
    return r.group(1), r.group(2)


def lock_commit(cf, repo='.'):
    """Newest commit whose additions.json has additions_version == cf (string compare), or None."""
    out = subprocess.run(['git', '-C', repo, 'log', '--format=%H', '--', LOCK], capture_output=True, text=True).stdout
    for c in out.split():
        txt = subprocess.run(['git', '-C', repo, 'show', '%s:%s' % (c, LOCK)], capture_output=True, text=True)
        if txt.returncode != 0:
            continue
        try:
            if str(json.loads(txt.stdout).get('additions_version')) == str(cf):
                return c
        except ValueError:
            continue
    return None


def main():
    root = os.getcwd()
    marker = open('current.txt').read().strip() if os.path.exists('current.txt') else ''
    p = parse_marker(marker)
    if not p:
        return why('the server marker %r names no pack version' % marker)
    tag, cf = p
    shutil.rmtree('old', ignore_errors=True)
    os.makedirs('old')
    env = dict(os.environ, VMATCH=tag, PACK='tfg' if cf is None else 'crownfall', DRY_RUN='')
    if cf is not None:
        c = lock_commit(cf)
        if not c:
            return why('no commit in this repo has %s with additions_version %s' % (LOCK, cf))
        open('old/additions.json', 'w').write(
            subprocess.run(['git', 'show', '%s:%s' % (c, LOCK)], capture_output=True, text=True, check=True).stdout)
        os.makedirs('old/overrides', exist_ok=True)
        os.makedirs('old/ovr_tmp', exist_ok=True)
        ls = subprocess.run(['git', 'ls-tree', '-r', '--name-only', c, OVR], capture_output=True, text=True).stdout.split()
        if ls:
            ar = subprocess.run('git archive %s %s | tar -x -C old/ovr_tmp' % (c, OVR), shell=True,
                                capture_output=True, text=True)
            src = os.path.join('old/ovr_tmp', OVR)
            if ar.returncode != 0 or not os.path.isdir(src):
                return why('could not read the overrides of commit %s (%s)' % (c[:10], ar.stderr.strip()[-200:]))
            shutil.rmtree('old/overrides')
            shutil.move(src, 'old/overrides')
        env.update(ADDITIONS=os.path.join(root, 'old/additions.json'), OVERRIDES=os.path.join(root, 'old/overrides'))
        say('installed pack %s = TFG %s + lock additions_version %s from commit %s' % (marker, tag, cf, c[:10]))
    else:
        say('installed pack %s = plain TFG %s' % (marker, tag))
    for cmd in (['tfg_ftp.py', 'release'], ['build_pack.py', 'server']):
        r = subprocess.run([sys.executable, os.path.join(HERE, cmd[0]), cmd[1]], cwd='old', env=env,
                           capture_output=True, text=True)
        for l in (r.stdout + r.stderr).splitlines()[-25:]:
            say('  [old] ' + l)
        if r.returncode != 0:
            return why('%s %s failed for the installed pack %s (rc %d)' % (cmd[0], cmd[1], marker, r.returncode))
    if not os.path.isdir('old/stage'):
        return why('the build made no old/stage')
    open('old/version.txt', 'w').write(marker + '\n')
    n = sum(len(f) for _, _, f in os.walk('old/stage'))
    say('rollback source ready: old/stage, %d files (pack %s)' % (n, marker))
    return 0


if __name__ == '__main__':
    sys.exit(main())
