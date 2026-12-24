#!/usr/bin/env python3
"""Input check of .github/workflows/grassland-datapack.yml ("World datapack"). It never contacts the server.

The workflow runs it before lftp is even installed, and scripts/datapack_ftp.py calls validate() again before its
first FTP command, so a refused request cannot reach the server.

Rules (tests: python3 scripts/test_datapack_guard.py):
  * mode: check | upload | remove. check is read-only. upload and remove write, and both need the typed confirm word
    STOPPED (the same word as loconautics-fix.yml: the server is stopped first). GitHub's "Re-run jobs" repeats the old
    inputs, the typed word among them, so a second attempt of a run may only check.
  * zip: one of ALLOWED_ZIPS, the exact file names of pack/datapacks/. No other name can be uploaded or deleted.
  * upload: the repo file must exist and be a readable zip (every member passes its checksum) with pack.mcmeta at its
    root holding pack.pack_format and pack.description. Minecraft 1.21.1 offers no pack without them (server jar,
    PackMetadataSection: fields "description" and "pack_format" are required; Pack.readPackMetadata logs
    "Missing metadata in pack {}" and returns no pack).
    airbase_terrain.zip must also hold data/terra/function/start.mcfunction, and its sha256 must equal the
    expected_sha256 input, so a wrong or stale build cannot go up. For natural_terrain.zip a sha256 is checked only
    when one is given. airport_to_grassland.zip is not uploaded any more (RETIRED).
    A pack must do nothing until its /function command is typed, so it may hold only functions, structures and tags,
    all in its own namespace. Everything else is refused, because the game uses it without a command: the tags
    minecraft:load and minecraft:tick (server jar: ServerFunctionManager runs them at every start and every tick),
    advancements (AdvancementRewards can name a function), recipes, worldgen, and files that replace those of the game
    or of a mod. Overlay folders named in pack.mcmeta are refused too: the game reads them as part of the pack
    (Pack.readPackMetadata, sections "overlays" and "neoforge:overlays"), and the checks here do not look into them.
  * also_remove: none, or one of the two OLD zips; only together with mode=upload; never the zip being uploaded.

Environment (CLI): MODE ZIP CONFIRM EXPECTED_SHA256 ALSO_REMOVE, GITHUB_RUN_ATTEMPT (set by GitHub), REPO (default:
current folder).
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
OWN = {'airbase_terrain.zip': 'terra', 'airport_to_grassland.zip': 'grassland', 'natural_terrain.zip': 'terra'}
QUIET = ('function', 'structure', 'tags')   # what does nothing until a command names it
OVERLAYS = ('overlays', 'neoforge:overlays')
RETIRED = {'airport_to_grassland.zip': 'it did its work on Dec 23, and its command /function grassland:start would clear '
                                       'the airbase area again'}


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


def acts_by_itself(names, own):
    """The files of a pack that the game would use without a typed command (or that this check does not know)."""
    out = []
    for n in names:
        parts = n.split('/')
        if parts[0] == 'data' and not n.endswith('/') and not (len(parts) > 3 and parts[1] == own and parts[2] in QUIET):
            out.append(n)
    return out


def cannot_load(z):
    """What in a pack stops the game from loading it, as sentences. Every rule here was paid for with a failed server start or run
    on a test server of the complete mod pack (24 December 2026).
      * A block of the Diagonal mods (diagonalwalls:..., diagonalfences:..., diagonalwindows:...) in a tag: the server does not
        start at all ("Target block tags for ResourceKey[...] not empty", then "Failed to load datapacks, can't proceed with
        server load"). Those mods put such blocks into the world by themselves; copied from there they end up in a tag.
      * A JSON file that is no JSON: the game leaves the file out.
      * A range that goes backwards (matches 5..3, x=4..2): the game leaves the whole function out."""
    bad = []
    for n in z.namelist():
        if n.endswith('.json'):
            text = z.read(n).decode('utf-8', 'replace')
            try:
                json.loads(text)
            except ValueError as e:
                bad.append('%s is no valid JSON (%s)' % (n, e))
            found = sorted(set(re.findall(r'"#?(diagonal[a-z]*:[^"]+)"', text))) if '/tags/' in n else []
            if found:
                bad.append('%s names %s: with a block of the Diagonal mods in a tag THE SERVER DOES NOT START' % (n, ', '.join(found[:3])))
        elif n.endswith('.mcfunction'):
            for i, line in enumerate(z.read(n).decode('utf-8', 'replace').split('\n'), 1):
                for a, b in re.findall(r'(?:matches |=)(-?[0-9]+(?:\.[0-9]+)?)\.\.(-?[0-9]+(?:\.[0-9]+)?)(?![0-9.])', line):
                    if float(a) > float(b):
                        bad.append('%s line %d: the range %s..%s goes backwards, the game does not load this function' % (n, i, a, b))
    return bad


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
            broken = cannot_load(z) if bad is None else []
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, RuntimeError, NotImplementedError, ValueError,
            EOFError) as e:
        raise Refused('%s is not a readable zip file (%s).' % (label, e))
    if bad is not None:
        raise Refused('%s is damaged: the member %r fails its checksum.' % (label, bad))
    if broken:
        raise Refused('%s: %s%s.' % (label, '; '.join(broken[:4]), ' (and %d more)' % (len(broken) - 4) if len(broken) > 4 else ''))
    if meta_raw is None:
        nested = sorted(n for n in names if n.replace('\\', '/').endswith('/pack.mcmeta'))
        hint = (' It holds %r: the files sit inside a folder (or use back-slashes), the game would not see the pack.'
                % nested[0]) if nested else ''
        raise Refused('%s has no pack.mcmeta at its top level.%s' % (label, hint))
    try:
        meta = json.loads(meta_raw.decode('utf-8'))
        pack = meta.get('pack')
    except (ValueError, AttributeError) as e:
        raise Refused('%s: pack.mcmeta is not valid JSON (%s).' % (label, e))
    if (not isinstance(pack, dict) or 'description' not in pack or isinstance(pack.get('pack_format'), bool)
            or not isinstance(pack.get('pack_format'), int)):
        raise Refused('%s: pack.mcmeta needs "pack": {"pack_format": <number>, "description": ...}; the game skips '
                      'a pack without them.' % label)
    extra = [k for k in OVERLAYS if k in meta]
    if extra:
        raise Refused('%s: pack.mcmeta names overlay folders (%s). The game would load them, and this check does not '
                      'look into them.' % (label, ', '.join(extra)))
    return {'size': size, 'sha256': sha256(path), 'names': names, 'functions': function_ids(names),
            'pack_format': pack['pack_format'], 'kinds': kinds(names)}


def clean_sha(text):
    """'' when nothing was given, the lower-case 64 hex digits otherwise; Refused for anything else."""
    s = (text or '').strip().lower()
    if s and not re.fullmatch(r'[0-9a-f]{64}', s):
        raise Refused('expected_sha256 must be the 64 letters and digits of a sha256 (got %d characters).' % len(s))
    return s


def validate(mode, zip_name, confirm='', expected_sha256='', also_remove='none', repo='.', attempt=''):
    """Check one request. Returns the plan (a dict) or raises Refused. Reads only files of this repo. `attempt` =
    GITHUB_RUN_ATTEMPT: 1 for a new run, higher after "Re-run jobs"."""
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
    if mode in WRITE_MODES and (attempt or '1').strip() != '1':
        raise Refused('this is a re-run (attempt %s) of an old run. It repeats the old inputs, so nobody has said now '
                      'that the server is stopped. Start a NEW run of this workflow and type %s again.'
                      % (attempt.strip(), CONFIRM_WORD))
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
    if zip_name in RETIRED:
        raise Refused('%s is not uploaded any more: %s. It can only be checked or removed.'
                      % (zip_name, RETIRED[zip_name]))
    want = clean_sha(expected_sha256)
    local = os.path.join(repo, PACK_DIR, zip_name)
    info = inspect_zip(local, '%s/%s' % (PACK_DIR, zip_name))
    missing = [n for n in REQUIRED.get(zip_name, ()) if n not in info['names']]
    if missing:
        raise Refused('%s does not hold %s: it is not the expected pack.' % (zip_name, ', '.join(missing)))
    loud = acts_by_itself(info['names'], OWN[zip_name])
    if loud:
        raise Refused('%s could act by itself (%s%s): only files of the kinds %s in data/%s/ do nothing until a '
                      '/function command is typed, and only such a pack is uploaded here.'
                      % (zip_name, ', '.join(loud[:3]), ' and %d more' % (len(loud) - 3) if len(loud) > 3 else '',
                         ', '.join(QUIET), OWN[zip_name]))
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
                        env.get('EXPECTED_SHA256', ''), env.get('ALSO_REMOVE', 'none'), repo,
                        env.get('GITHUB_RUN_ATTEMPT', ''))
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
