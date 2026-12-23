#!/usr/bin/env python3
"""Builds the server tree of the modpack "Create Ultimate Selection 2" (CUS2) into stage/.

Used by .github/workflows/cus2-install.yml. Never talks to the game server (no FTP): only GitHub (the release asset),
cdn.modrinth.com and the download hosts the .mrpack format allows. Stdlib only, Python 3.11+.
Tests: python3 scripts/test_build_cus2.py

SOURCE=serverpack (default)  the owner's ready-made server pack 13.9.0, a release asset of this repo (PACKS below pins its
                size + sha256). mods/ config/ kubejs/ defaultconfigs/ are taken; start scripts, installers, libraries/,
                server.properties, any world folder and switched-off mods (*.jar.disabled) are left out.
SOURCE=mrpack   the fall-back, 12.0.0 from Modrinth. A Modrinth version holds one .mrpack = modrinth.index.json (files
                to download, each with sha512 + size + env) + overrides/ (configs, kubejs and 84 more jars). Taken: index
                files with env.server != "unsupported", except resourcepacks/ and shaderpacks/; then overrides/ and
                server-overrides/.
Both: old *.bak copies of configs are dropped, and so is a jar whose own neoforge.mods.toml says it is for the client only
or whose mod id is in CLIENT_ONLY. Everything is checked BEFORE the workflow's first FTP step: wrong hash or size, unsafe
path, a mod that is there twice, a jar that is not for NeoForge, a missing required mod, a mod that needs another
NeoForge/Minecraft = refused, exit 1, all problems printed at once.

Environment: SOURCE, SERVERPACK / MRPACK (use this local copy; the hash is still checked), GITHUB_REPOSITORY + GH_TOKEN
(the release asset), CACHE (default cus2-cache), STAGE (default stage), WORKERS (default 8), SLEEP (seconds between
retries, default 5). Writes stage/ and cus2-build.json.
"""
import concurrent.futures
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tfg_ftp  # noqa: E402  (say/gha/summary helpers only)
from build_pack import NET_ERRORS, range_contains, sleep, version_key  # noqa: E402

# Read from https://api.modrinth.com/v2/project/utInyO11/version on 2026-12-23. A new pack version = new pins, on purpose.
PROJECT_ID = 'utInyO11'
VERSION_ID = 'KoJnR6KZ'
VERSION = '12.0.0'
MRPACK_URL = ('https://cdn.modrinth.com/data/utInyO11/versions/KoJnR6KZ/'
              'Create%20Ultimate%20Selection%202%2012.0.0.mrpack')
MRPACK_SIZE = 235283775
MRPACK_SHA512 = ('cb09e831023b373ac745a69c800a7f78f3e860e8bc37a72d23f8493871a0a565'
                 '710a1c3ccad14d1a6a32fb5bea9378e6d1a5cc3508ab8e0594c9539d109b4b04')
MINECRAFT = '1.21.1'
ASSET_ID = 930510212            # release cus2-serverpack, Create-Ultimate-Selection-2-Serverpack-13.9.0.zip
ASSET_SIZE = 826941552
ASSET_SHA256 = '45caf701ef3d003bfd29da1c3d9f4df80b2af207ec3774c9c65acd1515ffa861'
# neoforge = the build the pack names; neoforge_min = the lowest build all its mods accept (read from the jars; the build
# refuses when the jars say something else). 12.0.0 names 21.1.234 but its own JEI needs 21.1.238: on 21.1.234 it does not
# start ("Mod jei requires neoforge 21.1.238 or above", local boot 2026-12-23).
PACKS = {
    'serverpack': {'version': '13.9.0', 'neoforge': '21.1.268', 'neoforge_min': '21.1.248'},
    'mrpack': {'version': VERSION, 'neoforge': '21.1.234', 'neoforge_min': '21.1.238'},
}
BASELINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'pack', 'cus2', 'server-mods-12.0.0.json')

UA = 'cus2-server-pack'
CLIENT_DIRS = {'resourcepacks', 'shaderpacks'}
SERVER_DIRS = {'mods', 'config', 'kubejs', 'defaultconfigs'}        # anything else in the pack is refused, not guessed at
# A server pack's other top-level folders that are known and left out (plus world*); an unknown folder is refused.
LEAVE_OUT_DIRS = {'libraries', 'logs', 'crash-reports', 'versions', 'local', '.fabric'} | CLIENT_DIRS
MAX_UNPACKED = 4 << 30
HOSTS = {'cdn.modrinth.com', 'github.com', 'raw.githubusercontent.com', 'gitlab.com'}      # the .mrpack format's list
# Mod ids that are client-only although their neoforge.mods.toml does not say so. id -> the evidence.
CLIENT_ONLY = {
    'neo_auth': 'its README says "client-side only mod"; its jar has no server mixins and its constructor does nothing '
                'on a dedicated server (it adds a login button to the client\'s multiplayer screen)',
}
# NeoForge on 1.21.1 also loads a mod whose range only covers these (FancyModLoader 4.0.42, class VersionSupportMatrix).
ALSO_ACCEPTED = {'minecraft': '1.21', 'neoforge': '21.0.166'}


class BuildError(Exception):
    pass


def safe_path(p):
    """A relative path with no way out of the stage folder and nothing FTP/lftp could misread."""
    return (isinstance(p, str) and bool(p) and '\\' not in p and ':' not in p.split('/')[0]
            and not re.search(r'[\x00-\x1f\x7f"]', p) and not p.startswith('/')
            and all(s not in ('', '.', '..') for s in p.split('/')))


def digest(path, algo='sha512'):
    with open(path, 'rb') as f:
        return hashlib.file_digest(f, algo).hexdigest()


def download(url, dest, size, sha512, tries=4):
    """url -> dest, size + sha512 checked. A cached dest that already matches is used. Raises BuildError."""
    if os.path.exists(dest) and os.path.getsize(dest) == size and digest(dest) == sha512:
        return
    os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
    part, last = dest + '.part', ''
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r, open(part, 'wb') as f:
                shutil.copyfileobj(r, f, 1 << 20)
        except NET_ERRORS as e:
            last = 'download failed (%s)' % e
        else:
            if os.path.getsize(part) == size and digest(part) == sha512:
                os.replace(part, dest)
                return
            # tried again: a cut-off transfer looks the same as a changed file; after the last try it is refused
            last = 'REFUSED: got %d bytes sha512 %s..., expected %d bytes %s...' % (
                os.path.getsize(part), digest(part)[:16], size, sha512[:16])
        if i < tries - 1:
            sleep()
    if os.path.exists(part):
        os.remove(part)
    raise BuildError(last)


# ---------------------------------------------------------------- the index
def read_index(z):
    try:
        idx = json.loads(z.read('modrinth.index.json'))
    except (KeyError, ValueError) as e:
        raise BuildError('modrinth.index.json is missing or unreadable (%s)' % e)
    errs = []
    if idx.get('formatVersion') != 1 or idx.get('game') != 'minecraft':
        errs.append('unknown .mrpack format %r' % idx.get('formatVersion'))
    if idx.get('versionId') != VERSION:
        errs.append('the index says version %r, pinned is %s' % (idx.get('versionId'), VERSION))
    want = {'minecraft': MINECRAFT, 'neoforge': PACKS['mrpack']['neoforge']}
    if idx.get('dependencies') != want:
        errs.append('the index needs %r, this installer is for %r' % (idx.get('dependencies'), want))
    if errs:
        raise BuildError('; '.join(errs))
    return idx


def select(files):
    """(server files, {reason: [paths left out]}, errors) of the index's "files"."""
    take, skip, errs, seen = [], {}, [], set()
    for f in files:
        p = f.get('path')
        if not safe_path(p):
            errs.append('unsafe path in the index: %r' % (p,))
            continue
        if p.lower() in seen:
            errs.append('%s is in the index twice' % p)
        seen.add(p.lower())
        top = p.split('/')[0]
        if (f.get('env') or {}).get('server') == 'unsupported':
            skip.setdefault('client-only (env.server=unsupported)', []).append(p)
            continue
        if top in CLIENT_DIRS:
            skip.setdefault(top, []).append(p)
            continue
        if top not in SERVER_DIRS or '/' not in p:
            errs.append('%s: this installer does not know whether %r belongs on a server' % (p, top))
            continue
        sha, size = str((f.get('hashes') or {}).get('sha512') or '').lower(), f.get('fileSize')
        if not re.fullmatch(r'[0-9a-f]{128}', sha) or not isinstance(size, int) or size <= 0:
            errs.append('%s: no sha512/size in the index' % p)
            continue
        urls = [u for u in f.get('downloads') or []
                if urllib.parse.urlsplit(u).scheme == 'https' and urllib.parse.urlsplit(u).hostname in HOSTS]
        if not urls:
            errs.append('%s: no download url on an allowed host' % p)
            continue
        take.append({'path': p, 'sha512': sha, 'size': size, 'urls': urls})
    return take, skip, errs


def fetch_all(take, cache, workers):
    errs = []

    def one(f):
        last = None
        for u in f['urls']:
            try:
                return download(u, os.path.join(cache, f['sha512'][:40]), f['size'], f['sha512'])
            except BuildError as e:
                last = e
        raise last
    with concurrent.futures.ThreadPoolExecutor(workers) as ex:
        jobs = {ex.submit(one, f): f for f in take}
        for n, j in enumerate(concurrent.futures.as_completed(jobs), 1):
            try:
                j.result()
            except BuildError as e:
                errs.append('%s: %s' % (jobs[j]['path'], e))
            if n % 50 == 0 or n == len(jobs):
                tfg_ftp.say('downloaded + checked %d/%d' % (n, len(jobs)))
    return errs


# ---------------------------------------------------------------- overrides
def extract_overrides(z, stage):
    """overrides/ then server-overrides/ over the stage. Returns (files written, .bak dropped, errors)."""
    n, bak, errs, from_overrides = 0, 0, [], set()
    for root in ('overrides/', 'server-overrides/'):
        for info in z.infolist():
            if not info.filename.startswith(root) or info.is_dir():
                continue
            rel = info.filename[len(root):]
            if not safe_path(rel) or (info.external_attr >> 16) & 0o170000 == 0o120000:         # a symlink
                errs.append('unsafe path in the pack: %r' % info.filename)
                continue
            top = rel.split('/')[0]
            if top in CLIENT_DIRS:
                continue
            if top not in SERVER_DIRS or '/' not in rel:
                errs.append('%s: this installer does not know whether it belongs on a server' % info.filename)
                continue
            if re.search(r'\.bak(\.\d+)?$', rel):
                bak += 1
                continue
            dst = os.path.join(stage, rel)
            if os.path.exists(dst) and rel not in from_overrides:
                errs.append('%s is both downloaded and in the overrides' % rel)
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with z.open(info) as src, open(dst, 'wb') as out:                # zipfile checks the CRC while reading
                shutil.copyfileobj(src, out, 1 << 20)
            n += rel not in from_overrides
            from_overrides.add(rel)
    return n, bak, errs


# ---------------------------------------------------------------- jars
def jar_info(data, depth=0):
    """What one jar brings: {'ids': own mod ids, 'provided': own + jar-in-jar ids, 'client': True when its toml makes it
    client-only, 'deps': [(owner, modId, versionRange)] required on a server, 'error': why it cannot be used}."""
    out = {'ids': [], 'provided': set(), 'client': False, 'deps': [], 'error': None}
    try:
        z = zipfile.ZipFile(data)
        names = set(z.namelist())
        manifest = z.read('META-INF/MANIFEST.MF').decode('utf-8', 'replace') if 'META-INF/MANIFEST.MF' in names else ''
        toml = (z.read('META-INF/neoforge.mods.toml').decode('utf-8', 'replace')
                if 'META-INF/neoforge.mods.toml' in names else None)
        meta = json.loads(z.read('META-INF/jarjar/metadata.json')) if 'META-INF/jarjar/metadata.json' in names else {}
        paths = {j.get('path') for j in meta.get('jars', [])}               # not always inside META-INF/jarjar/
        nested = [z.read(n) for n in sorted(names & paths)]
    except (zipfile.BadZipFile, OSError, ValueError, AttributeError) as e:
        out['error'] = 'not a readable jar (%s)' % e
        return out
    if toml is not None:
        try:
            t = tomllib.loads(toml)
        except tomllib.TOMLDecodeError as e:
            out['error'] = 'neoforge.mods.toml cannot be parsed (%s)' % e
            return out
        out['ids'] = [m['modId'] for m in t.get('mods', []) if isinstance(m, dict) and isinstance(m.get('modId'), str)]
        deps = t.get('dependencies') if isinstance(t.get('dependencies'), dict) else {}
        client = []
        for i in out['ids']:
            loader_sides = set()
            for d in deps.get(i) or []:
                side = str(d.get('side', 'BOTH')).upper()
                if d.get('modId') in ('minecraft', 'neoforge'):
                    loader_sides.add(side)
                if str(d.get('type', 'required')).lower() == 'required' and side != 'CLIENT':
                    out['deps'].append((i, d.get('modId'), d.get('versionRange', '')))
            client.append(loader_sides == {'CLIENT'})
        out['client'] = bool(client) and all(client)
    elif depth == 0 and 'FMLModType' not in manifest:
        out['error'] = 'no META-INF/neoforge.mods.toml%s' % (
            ' (an old Forge mod)' if 'META-INF/mods.toml' in names else
            ' (a Fabric mod)' if 'fabric.mod.json' in names else '')
        return out
    out['provided'] = set(out['ids'])
    if depth < 3:
        for b in nested:
            inner = jar_info(io.BytesIO(b), depth + 1)
            out['provided'] |= inner['provided']
            # a jar-in-jar mod is loaded like any other; its needs count too, except when it is client-only
            out['deps'] += [] if inner['client'] else inner['deps']
    return out


def check_mods(mods_dir, neoforge):
    """Removes client-only jars from mods_dir, checks the rest. Returns (left out [(jar, why)], lowest NeoForge build that
    satisfies every mod, {mod id: jar}, errors)."""
    left, errs, infos, owner, lowest = [], [], {}, {}, (0,)
    for fn in sorted(os.listdir(mods_dir)):
        p = os.path.join(mods_dir, fn)
        if not (os.path.isfile(p) and fn.endswith('.jar')):
            errs.append('mods/%s is not a jar' % fn)
            continue
        i = jar_info(p)
        if i['error']:
            errs.append('mods/%s: %s' % (fn, i['error']))
            continue
        why = 'its neoforge.mods.toml: side CLIENT' if i['client'] else next(
            (CLIENT_ONLY[m] for m in i['ids'] if m in CLIENT_ONLY), None)
        if why:
            left.append((fn, why))
            os.remove(p)
            continue
        infos[fn] = i
        for m in i['ids']:
            if m in owner:
                errs.append('mod %r is there twice: %s and %s' % (m, owner[m], fn))
            owner[m] = fn
    for i in infos.values():
        for _, need, rng in i['deps']:
            m = re.match(r'\s*[\[(]\s*(\d[\d.]*)', rng or '') if need == 'neoforge' else None
            if m:
                lowest = max(lowest, version_key(m.group(1)))
    lowest = '.'.join(str(x) for x in lowest[:3])
    neoforge = max(neoforge, lowest, key=version_key)
    provided = set().union(*(i['provided'] for i in infos.values())) if infos else set()
    for fn, i in infos.items():
        for who, need, rng in sorted(set(i['deps']), key=str):
            have = {'neoforge': neoforge, 'minecraft': MINECRAFT}.get(need)
            if have:
                rng = re.sub(r'(\d)z\b', r'\1.0.1', rng or '')      # "1.21z" (towntalk): just above 1.21 to the loader
                if not any(range_contains(rng, v) for v in (have, ALSO_ACCEPTED[need])):
                    errs.append('mods/%s: %s needs %s %s, the pack runs on %s' % (fn, who, need, rng, have))
            elif need not in provided:
                errs.append('mods/%s: %s needs the mod %r, which is not in the server set' % (fn, who, need))
    ids = {}
    for fn, i in infos.items():
        for m in i['ids'] or [re.match(r'[A-Za-z_]*', fn).group(0).lower()]:
            ids[m] = fn
    return left, lowest, ids, errs


# ---------------------------------------------------------------- the ready-made server pack
def fetch_asset(dest, tries=4):
    """The release asset through `gh api` (the workflow's own token; gh does not pass the token on to the storage host)."""
    if os.path.exists(dest) and os.path.getsize(dest) == ASSET_SIZE:
        return
    os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
    err = ''
    for i in range(tries):
        with open(dest, 'wb') as f:
            p = subprocess.run(['gh', 'api', '-H', 'Accept: application/octet-stream', 'repos/%s/releases/assets/%d' % (
                os.environ.get('GITHUB_REPOSITORY', 'adamtradii/gportal-ops'), ASSET_ID)], stdout=f, stderr=subprocess.PIPE)
        if p.returncode == 0 and os.path.getsize(dest) == ASSET_SIZE:
            return
        err = p.stderr.decode('utf-8', 'replace').strip()[-300:] or 'got %d bytes' % os.path.getsize(dest)
        tfg_ftp.say('release asset, try %d/%d: %s' % (i + 1, tries, err))
        if i < tries - 1:
            sleep()
    raise BuildError('could not download release asset %d (%s)' % (ASSET_ID, err))


def unpack_serverpack(z, stage):
    """Copies mods/ config/ kubejs/ defaultconfigs/ of the zip into the stage. Returns (info, errors)."""
    infos = [i for i in z.infolist() if not i.is_dir()]
    errs = ['unsafe path in the zip: %r' % i.filename for i in z.infolist()
            if not safe_path(i.filename.rstrip('/')) or (i.external_attr >> 16) & 0o170000 == 0o120000]
    if sum(i.file_size for i in infos) > MAX_UNPACKED:
        errs.append('the zip unpacks to more than %d GB' % (MAX_UNPACKED >> 30))
    if errs:
        return {}, errs
    tops = {i.filename.split('/')[0] for i in infos}
    root = ''
    if not tops & SERVER_DIRS and len(tops) == 1 and all('/' in i.filename for i in infos):
        root = tops.pop() + '/'
    info, out, seen, manifest = {'root': root, 'variables': {}}, {}, set(), {}
    shutil.rmtree(stage, ignore_errors=True)
    for i in infos:
        rel = i.filename[len(root):]
        top = rel.split('/')[0]
        if rel == 'variables.txt':
            info['variables'] = dict(l.split('=', 1) for l in z.read(i).decode('utf-8', 'replace').splitlines()
                                     if '=' in l and not l.startswith('#'))
        elif rel == 'manifest.json':
            try:
                manifest = json.loads(z.read(i))
            except ValueError:
                pass
        why = None
        if '/' not in rel:
            why = 'top-level files (start scripts, installers, server.properties, ...): '
        elif top.lower().startswith('world') or top in LEAVE_OUT_DIRS:
            why = top + '/'
        elif top not in SERVER_DIRS:
            errs.append('%s: this installer does not know whether %r belongs on a server' % (i.filename, top))
            continue
        elif rel.endswith('.disabled'):
            why = 'switched-off mods (*.disabled)'
        elif re.search(r'\.bak(\.\d+)?$', rel):
            why = 'old .bak copies'
        if why:
            out.setdefault(why, []).append(rel)
            continue
        if rel.lower() in seen:
            errs.append('%s is in the zip twice' % rel)
            continue
        seen.add(rel.lower())
        dst = os.path.join(stage, rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with z.open(i) as src, open(dst, 'wb') as f:                         # zipfile checks the CRC while reading
            shutil.copyfileobj(src, f, 1 << 20)
    for why, rels in sorted(out.items()):
        tfg_ftp.say('left out: %3d %s%s' % (len(rels), why, ', '.join(sorted(rels)) if '/' not in rels[0] else ''))
    v = info['variables']
    info['minecraft'] = v.get('MINECRAFT_VERSION') or manifest.get('minecraftVersion')
    info['loader'] = v.get('MODLOADER') or manifest.get('modloader')
    info['neoforge'] = v.get('MODLOADER_VERSION') or manifest.get('modloaderVersion')
    return info, errs


def compare_mods(ids, base):
    """Lines that say how {mod id: jar} differs from the 12.0.0 set."""
    new, gone = sorted(set(ids) - set(base)), sorted(set(base) - set(ids))
    changed = sorted(m for m in ids if m in base and ids[m] != base[m])
    out = ['mods compared with the 12.0.0 server set: %d new, %d gone, %d other version, %d the same' % (
        len(new), len(gone), len(changed), len(ids) - len(new) - len(changed))]
    out += ['  new      %s (%s)' % (m, ids[m]) for m in new]
    out += ['  gone     %s (%s)' % (m, base[m]) for m in gone]
    out += ['  changed  %s: %s -> %s' % (m, base[m], ids[m]) for m in changed]
    return out


# ---------------------------------------------------------------- main
def build_mrpack(path, stage, cache, workers=8):
    with zipfile.ZipFile(path) as z:
        idx = read_index(z)
        take, skip, errs = select(idx['files'])
        for why, paths in sorted(skip.items()):
            tfg_ftp.say('left out: %3d %s' % (len(paths), why))
        errs += [] if errs else fetch_all(take, cache, workers)
        if errs:
            raise BuildError('\n'.join(errs))
        shutil.rmtree(stage, ignore_errors=True)
        for f in take:
            dst = os.path.join(stage, f['path'])
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(cache, f['sha512'][:40]), dst)
        n, bak, errs = extract_overrides(z, stage)
    tfg_ftp.say('from the index: %d files; from the overrides: %d files (%d old .bak copies dropped)' % (len(take), n, bak))
    return errs


def build_serverpack(path, stage):
    pack = PACKS['serverpack']
    with zipfile.ZipFile(path) as z:
        info, errs = unpack_serverpack(z, stage)
    if errs:
        return errs
    tfg_ftp.say('inside the zip: Minecraft %s, %s %s, Java %s, start script memory %s%s' % (
        info['minecraft'], info['loader'], info['neoforge'], info['variables'].get('RECOMMENDED_JAVA_VERSION', '?'),
        info['variables'].get('JAVA_ARGS', '?'), ', wrapped in the folder ' + info['root'] if info['root'] else ''))
    tfg_ftp.say('pack version %s: from the zip file name; the zip itself states none' % pack['version'])
    have = (info['minecraft'], str(info['loader']).lower(), info['neoforge'])
    if have != (MINECRAFT, 'neoforge', pack['neoforge']):
        errs.append('the zip says Minecraft %s, %s %s; this installer is for %s, neoforge %s' % (
            have + (MINECRAFT, pack['neoforge'])))
    return errs


def finish(source, stage, errs):
    """Mod checks + report on a filled stage. Returns the cus2-build.json dict; raises BuildError."""
    pack = PACKS[source]
    if not os.path.isdir(os.path.join(stage, 'mods')):
        raise BuildError('\n'.join(errs + ['no mods/ folder in the pack']))
    left, lowest, ids, e2 = check_mods(os.path.join(stage, 'mods'), pack['neoforge'])
    for fn, why in left:
        tfg_ftp.say('left out: mods/%s: client-only (%s)' % (fn, why))
    if lowest != pack['neoforge_min']:
        e2.append('the mods need NeoForge %s or newer, this script says %s: correct PACKS' % (lowest, pack['neoforge_min']))
    if errs + e2:
        raise BuildError('\n'.join(errs + e2))
    sizes = [os.path.getsize(os.path.join(dp, f)) for dp, _, fns in os.walk(stage) for f in fns]
    return {'source': source, 'version': pack['version'], 'minecraft': MINECRAFT, 'neoforge': pack['neoforge'],
            'neoforge_min': lowest, 'files': len(sizes), 'bytes': sum(sizes),
            'jars': len(os.listdir(os.path.join(stage, 'mods'))), 'left_out_jars': [fn for fn, _ in left], 'mods': ids}


def pinned(path, size, algo, want):
    got = digest(path, algo)
    tfg_ftp.say('%s: %d bytes, %s %s' % (os.path.basename(path), os.path.getsize(path), algo, got))
    if got != want or os.path.getsize(path) != size:
        raise BuildError('REFUSED: %s is not the pinned file (expected %d bytes, %s %s)' % (path, size, algo, want))


def main():
    stage, cache = os.environ.get('STAGE', 'stage'), os.environ.get('CACHE', 'cus2-cache')
    source = os.environ.get('SOURCE') or 'serverpack'
    try:
        if source not in PACKS:
            raise BuildError('SOURCE must be serverpack or mrpack, not %r' % source)
        if source == 'serverpack':
            path = os.environ.get('SERVERPACK') or os.path.join(cache, 'serverpack.zip')
            if not os.environ.get('SERVERPACK'):
                fetch_asset(path)
            pinned(path, ASSET_SIZE, 'sha256', ASSET_SHA256)
            errs = build_serverpack(path, stage)
        else:
            path = os.environ.get('MRPACK') or os.path.join(cache, 'cus2.mrpack')
            if not os.environ.get('MRPACK'):
                download(MRPACK_URL, path, MRPACK_SIZE, MRPACK_SHA512)
            pinned(path, MRPACK_SIZE, 'sha512', MRPACK_SHA512)
            tfg_ftp.say('Modrinth project %s version %s (%s)' % (PROJECT_ID, VERSION, VERSION_ID))
            errs = build_mrpack(path, stage, cache, int(os.environ.get('WORKERS', '8')))
        r = finish(source, stage, errs)
    except (BuildError, zipfile.BadZipFile) as e:
        for l in str(e).splitlines():
            tfg_ftp.gha('error', l)
        tfg_ftp.say('NEXT STEP: nothing on the server was touched. If only downloads failed, run it again; a hash, path or '
                    'mod error means the pack changed or this script is wrong: do not install.')
        return 1
    json.dump(r, open('cus2-build.json', 'w'), indent=1, sort_keys=True)
    tfg_ftp.say('--- mod jars'), [tfg_ftp.say('  ' + f) for f in sorted(os.listdir(os.path.join(stage, 'mods')))]
    diff = []
    if source == 'serverpack' and os.path.exists(BASELINE):
        diff = compare_mods(r['mods'], json.load(open(BASELINE)))
        tfg_ftp.say('\n'.join(diff))
    msg = 'STAGED %d files, %d mod jars, %.1f MB (%d bytes); NeoForge %s (the mods accept %s or newer)' % (
        r['files'], r['jars'], r['bytes'] / 1e6, r['bytes'], r['neoforge'], r['neoforge_min'])
    tfg_ftp.say(msg)
    tfg_ftp.summary('### Create Ultimate Selection 2 %s (%s): payload built\n%s\n\n%s' % (
        r['version'], source, msg, diff[0] if diff else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
