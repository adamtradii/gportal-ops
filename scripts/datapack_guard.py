#!/usr/bin/env python3
"""Input check of .github/workflows/grassland-datapack.yml ("World datapack"). It never contacts the server.

The workflow runs it before lftp is even installed, and scripts/datapack_ftp.py calls validate() again before its
first FTP command, so a refused request cannot reach the server.

Rules (tests: python3 scripts/test_datapack_guard.py):
  * mode: check | upload | remove. check is read-only. upload and remove write, and both need the typed confirm word
    STOPPED (the same word as loconautics-fix.yml: the server is stopped first).
  * zip: one of ALLOWED_ZIPS, the exact file names of pack/datapacks/. No other name can be uploaded or deleted.
  * upload: the repo file must exist and be a readable zip (every member passes its checksum) with pack.mcmeta at its
    root holding pack.pack_format and pack.description. Minecraft 1.21.1 offers no pack without them (server jar,
    PackMetadataSection: fields "description" and "pack_format" are required; Pack.readPackMetadata logs
    "Missing metadata in pack {}" and returns no pack).
    airbase_terrain.zip must also hold data/terra/function/start.mcfunction, and its sha256 must equal the
    expected_sha256 input, so a wrong or stale build cannot go up. For the two older zips a sha256 is checked only
    when one is given.
    A pack that would start by itself is refused: data/minecraft/tags/function/load.json or tick.json make the game
    run functions at server start or every tick (server jar: ServerFunctionManager tags "load" and "tick", read from
    Registries.tagsDirPath = tags/function). These packs must wait for one typed /function command.
  * also_remove: none, or one of the two OLD zips; only together with mode=upload; never the zip being uploaded.

Environment (CLI): MODE ZIP CONFIRM EXPECTED_SHA256 ALSO_REMOVE, REPO (default: current folder).
"""
import hashlib
import json
import os
import re
import sys
import zipfile

MODES = ('check', 'upload', 'remove')
WRITE_MODES = ('upload', 'remove')
ALLOWED_ZIPS = ('airbase_terrain.zip', 'airport_to_grassland.zip', 'natural_terrain.zip')
ALSO_REMOVE = ('none', 'airport_to_grassland.zip', 'natural_terrain.zip')
CONFIRM_WORD = 'STOPPED'
PACK_DIR = 'pack/datapacks'                 # in this repo
REMOTE_DIR = 'world4/datapacks'             # on the server (level-name world4)
REQUIRED = {'airbase_terrain.zip': ('data/terra/function/start.mcfunction',)}
SHA_REQUIRED = ('airbase_terrain.zip',)
FUNCTION_RE = re.compile(r'^data/([^/]+)/function/(.+)\.mcfunction$')   # 1.21.1: folder "function" (ServerFunctionLibrary)
AUTO_RUN = ('data/minecraft/tags/function/load.json', 'data/minecraft/tags/function/tick.json')


class Refused(Exception):
    """The request is not carried out. Raised before anything touches the server."""


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def function_ids(names):
    """Function names a pack defines ('terra:start', ...), from its file names."""
    out = set()
    for n in names:
        m = FUNCTION_RE.match(n)
        if m:
            out.add('%s:%s' % (m.group(1), m.group(2)))
    return sorted(out)


def kinds(names):
    """What a pack holds, counted by kind: {'function': 52, 'tags/block': 5, 'structure': 1}."""
    out = {}
    for n in names:
        parts = n.split('/')
        if len(parts) < 4 or parts[0] != 'data' or n.endswith('/'):
            continue
        kind = '/'.join(parts[2:4]) if parts[2] == 'tags' and len(parts) > 4 else parts[2]
        out[kind] = out.get(kind, 0) + 1
    return out


def inspect_zip(path, label=None):
    """Facts about a datapack zip: size, sha256, entry names, function ids. Refused when it is not a loadable pack."""
    label = label or os.path.basename(path)
    if not os.path.isfile(path):
        raise Refused('%s is not in this repo (%s). Commit the lab-proven build first.' % (label, path))
    size = os.path.getsize(path)
    if size == 0:
        raise Refused('%s is an empty file.' % label)
    try:
        with zipfile.ZipFile(path) as z:
            names = z.namelist()
            bad = z.testzip()
            meta_raw = z.read('pack.mcmeta') if 'pack.mcmeta' in names else None
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, RuntimeError, NotImplementedError, ValueError,
            EOFError) as e:
        raise Refused('%s is not a readable zip file (%s).' % (label, e))
    if bad is not None:
        raise Refused('%s is damaged: the member %r fails its checksum.' % (label, bad))
    if meta_raw is None:
        nested = sorted(n for n in names if n.replace('\\', '/').endswith('/pack.mcmeta'))
        hint = (' It holds %r: the files sit inside a folder (or use back-slashes), the game would not see the pack.'
                % nested[0]) if nested else ''
        raise Refused('%s has no pack.mcmeta at its top level.%s' % (label, hint))
    try:
        pack = json.loads(meta_raw.decode('utf-8')).get('pack')
    except (ValueError, AttributeError) as e:
        raise Refused('%s: pack.mcmeta is not valid JSON (%s).' % (label, e))
    if (not isinstance(pack, dict) or 'description' not in pack or isinstance(pack.get('pack_format'), bool)
            or not isinstance(pack.get('pack_format'), int)):
        raise Refused('%s: pack.mcmeta needs "pack": {"pack_format": <number>, "description": ...}; the game skips '
                      'a pack without them.' % label)
    return {'size': size, 'sha256': sha256(path), 'names': names, 'functions': function_ids(names),
            'pack_format': pack['pack_format'], 'kinds': kinds(names)}


def clean_sha(text):
    """'' when nothing was given, the lower-case 64 hex digits otherwise; Refused for anything else."""
    s = (text or '').strip().lower()
    if s and not re.fullmatch(r'[0-9a-f]{64}', s):
        raise Refused('expected_sha256 must be the 64 letters and digits of a sha256 (got %d characters).' % len(s))
    return s


def validate(mode, zip_name, confirm='', expected_sha256='', also_remove='none', repo='.'):
    """Check one request. Returns the plan (a dict) or raises Refused. Reads only files of this repo."""
    mode = (mode or '').strip()
    zip_name = (zip_name or '').strip()
    also = (also_remove or '').strip() or 'none'
    if mode not in MODES:
        raise Refused('mode must be one of %s (got %r).' % (', '.join(MODES), mode))
    if zip_name not in ALLOWED_ZIPS:
        raise Refused('zip must be one of %s (got %r).' % (', '.join(ALLOWED_ZIPS), zip_name))
    if also not in ALSO_REMOVE:
        raise Refused('also_remove must be one of %s (got %r).' % (', '.join(ALSO_REMOVE), also))
    notes = []
    plan = {'mode': mode, 'zip': zip_name, 'dir': REMOTE_DIR, 'remote': '%s/%s' % (REMOTE_DIR, zip_name),
            'also_remove': None, 'local': None, 'notes': notes}
    if mode in WRITE_MODES and (confirm or '').strip() != CONFIRM_WORD:
        raise Refused('mode=%s changes files on the server. Stop the server in the G-Portal panel, then type %s '
                      '(capital letters) in the confirm box.' % (mode, CONFIRM_WORD))
    if also != 'none':
        if mode == 'check':
            notes.append('also_remove=%s is ignored: mode=check changes nothing.' % also)
        elif mode != 'upload':
            raise Refused('also_remove only works together with mode=upload. To delete %s alone, run mode=remove '
                          'with zip=%s.' % (also, also))
        elif also == zip_name:
            raise Refused('also_remove names the zip that is being uploaded (%s). Nothing was done.' % zip_name)
        else:
            plan['also_remove'] = also
    if mode != 'upload':
        if (expected_sha256 or '').strip():
            notes.append('expected_sha256 is not used by mode=%s.' % mode)
        return plan
    want = clean_sha(expected_sha256)
    local = os.path.join(repo, PACK_DIR, zip_name)
    info = inspect_zip(local, '%s/%s' % (PACK_DIR, zip_name))
    missing = [n for n in REQUIRED.get(zip_name, ()) if n not in info['names']]
    if missing:
        raise Refused('%s does not hold %s: it is not the expected pack.' % (zip_name, ', '.join(missing)))
    auto = [n for n in AUTO_RUN if n in info['names']]
    if auto:
        raise Refused('%s would start by itself (%s): the game runs such functions at server start or every tick. '
                      'Only a pack that waits for a typed /function command is uploaded here.'
                      % (zip_name, ', '.join(auto)))
    if zip_name in SHA_REQUIRED and not want:
        raise Refused('expected_sha256 is empty. For %s it must be the sha256 of the build that passed the lab; '
                      'this file has %s.' % (zip_name, info['sha256']))
    if want and want != info['sha256']:
        raise Refused('%s in this repo is not the expected build: its sha256 is %s, expected_sha256 says %s.'
                      % (zip_name, info['sha256'], want))
    if not want:
        notes.append('no expected_sha256 given for %s: the file of this commit is taken as it is.' % zip_name)
    plan.update(local=local, size=info['size'], sha256=info['sha256'], functions=info['functions'],
                pack_format=info['pack_format'], kinds=info['kinds'], sha_checked=bool(want))
    return plan


def repo_table(repo='.'):
    """One line per allowed zip: what this commit of the repo holds."""
    lines = []
    for n in ALLOWED_ZIPS:
        p = os.path.join(repo, PACK_DIR, n)
        if os.path.isfile(p):
            lines.append('%-26s %9d bytes  sha256 %s' % (n, os.path.getsize(p), sha256(p)))
        else:
            lines.append('%-26s not in this repo' % n)
    return lines


def start_command(functions):
    """'/function terra:start' when the pack has exactly one start function, else None."""
    starts = [f for f in functions or () if f.split(':', 1)[1] == 'start']
    return '/function %s' % starts[0] if len(starts) == 1 else None


def summary(text):
    p = os.environ.get('GITHUB_STEP_SUMMARY')
    if p:
        with open(p, 'a') as f:
            f.write(text + '\n')


def refuse(e):
    """Print one refusal the same way everywhere. Returns the exit code."""
    print('::error::REFUSED: %s Nothing on the server was touched.' % e, flush=True)
    summary('## Refused, nothing on the server was touched\n%s\n' % e)
    return 1


def main():
    env = os.environ
    repo = env.get('REPO', '.')
    print('This repo holds:')
    for l in repo_table(repo):
        print('  ' + l)
    try:
        plan = validate(env.get('MODE', ''), env.get('ZIP', ''), env.get('CONFIRM', ''),
                        env.get('EXPECTED_SHA256', ''), env.get('ALSO_REMOVE', 'none'), repo)
    except Refused as e:
        return refuse(e)
    for n in plan['notes']:
        print('note: ' + n)
    if plan['mode'] == 'upload':
        print('upload: %s, %d bytes, sha256 %s (%s), pack_format %s, %d function(s)' % (
            plan['zip'], plan['size'], plan['sha256'],
            'equals expected_sha256' if plan['sha_checked'] else 'no expected_sha256 given',
            plan['pack_format'], len(plan['functions'])))
        print('it holds: %s' % (', '.join('%d %s' % (v, k) for k, v in sorted(plan['kinds'].items())) or 'no data'))
        print('it starts with: %s (nothing runs by itself)' % (start_command(plan['functions']) or 'no single start function'))
        print('then delete: %s' % (plan['also_remove'] or 'nothing'))
    print('inputs OK: mode=%s zip=%s -> %s' % (plan['mode'], plan['zip'], plan['remote']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
