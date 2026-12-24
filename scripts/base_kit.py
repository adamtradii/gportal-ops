#!/usr/bin/env python3
"""The base kit (.github/workflows/base-kit.yml): one run puts everything that one stop of the server needs on the G-Portal
server and proves it by reading it back; another run takes exactly that away again. How to use it: docs/airbase/BASE-KIT.md

  base_kit.py add WHAT ...   at the desk: put finished files into the kit and write the manifest. WHAT is a zip, a .js file or the
                             folder of a style pack: a path on this machine, or <commit or branch>:<path in it>.
                             add --replace WHAT ... : an older build of these files is on the server and may be overwritten
  base_kit.py manifest       at the desk: write pack/basekit/manifest.json again, after kit.json was changed by hand
  base_kit.py guard          look at the request and at the files of this repo: no server contact, no secrets needed
  base_kit.py run            look again, then do it.   MODE=check (read-only) | upload | undo

What a kit may hold (closed lists, KINDS below):
  blueprint  the files of ONE MineColonies style pack   -> blueprints/<its folder>/...
  datapack   at most ten zips                          -> world4/datapacks/<name>.zip
  script     at most one KubeJS server script           -> kubejs/server_scripts/<name>.js
  setting    at most five values in TOML files          -> config/<file>.toml       (that one value changes, no other byte)
  property   the resource pack offer, three keys        -> server.properties        (those lines change, no other byte)
kit.json is short: `add` writes the lines for the files, the values are written by hand. manifest.json lists every single
file with source, destination, size and sha256; a run obeys it and nothing else, and it is refused when it is not exactly what
kit.json and the files of this commit give.

How it stays safe (tests: python3 scripts/test_base_kit.py):
  * upload and undo need the typed word STOPPED and the sha256 of the reviewed manifest. "Re-run jobs" is refused. What the
    server's own log says about a stop is told as well, but it decides nothing.
  * Everything is read before the first write. One doubt, one file that cannot be read, one file of another content under a
    name of the kit (unless the kit says "replace"), one setting with another value than the kit expects, another world than
    world4: the run stops and nothing was changed.
  * Nothing is believed but reading: every file is read back and compared after it was written, and "not on the server" is
    said for this server's own words about that path only (scripts/ftp_exact.py). A listing alone never decides a write.
  * Order: style pack (its pack.json last: without it the game does not see the folder), data packs, script, settings,
    server.properties. The undo goes the other way round.
  * A run that is cut off is started again with the same inputs and ends in the same state. From the first write of an upload
    to its end the file MARK lies in the server's root and names the manifest: whatever then stands under a name of the kit
    was left by that upload and is written again. An existing file (TOML, server.properties) is changed only while a copy of
    it lies beside it (SAFE), and that copy repairs it in the next run if this one dies.
  * The program ends by itself: no FTP session outlives LIMIT_S (13 minutes), and it says what it knows.
  * The job log is public. server.properties is never printed, nor is its size or its sha256: with those a short password
    could be guessed. Whatever is printed goes through clean() first.
Environment: MODE CONFIRM MANIFEST_SHA256 GITHUB_RUN_ATTEMPT, HOST PORT FUSER FPASS (secrets, `run` only), LIMIT_S, and those
of ftp_exact.py.
"""
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
import traceback
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datapack_guard as G  # noqa: E402  a data pack zip: can the game load it, what does it hold, which functions
import ftp_exact as X       # noqa: E402  one file by its exact name; "absent" and "error" are never mixed up
import props_keys as P      # noqa: E402  reads server.properties the way the game does
import server_log as L      # noqa: E402  hides network addresses
import tfg_ftp as F         # noqa: E402  quoting, printing, the step summary

KIT = 'pack/basekit/kit.json'
MANIFEST = 'pack/basekit/manifest.json'
WORLD = G.REMOTE_DIR.split('/')[0]          # world4, the world the datapack tools are fixed to as well
SCRIPTS = 'kubejs/server_scripts'
PROPS = 'server.properties'
SAFE = '.before-base-kit'                   # the copy that lies beside an existing file while that file is being changed
MARK = 'base-kit-not-finished.txt'          # in the server's root while an upload runs: the sha256 of its manifest
LOG = 'logs/latest.log'
MODES, WRITE_MODES, CONFIRM_WORD = ('check', 'upload', 'undo'), ('upload', 'undo'), 'STOPPED'
LIMIT_S = float(os.environ.get('LIMIT_S') or 780)       # the hard end of all FTP sessions, counted from the start
STEP_S = float(os.environ.get('STEP_S') or 100)         # with less time left than this no further step is begun
CHUNK = 60                                  # files in one FTP session (G-Portal drops long ones)
COPY, KEPT = 'server-copy', 'replaced'      # what was downloaded in this run; replaced server files for the artifact
NAME = r'[A-Za-z0-9_][A-Za-z0-9_-]*(?:[ .][A-Za-z0-9_-]+)*'     # one file or folder name; no leading dot, no "..", no quote
KINDS = {                                   # in the order of the upload: where it may go, the same in words, how many, its name
    'blueprint': (r'blueprints/(?!clients/)%s/(?:%s/)*%s\.(?:blueprint|json|png)' % ((NAME,) * 3),
                  'blueprints/<folder>/..., names of plain letters, ending in .blueprint, .json or .png', 1000, 'style pack'),
    'datapack': (r'%s/[a-z0-9_-]+\.zip' % G.REMOTE_DIR, G.REMOTE_DIR + '/<small letters>.zip', 10, 'data packs'),
    'script': (r'%s/[a-z0-9_-]+\.js' % SCRIPTS, SCRIPTS + '/<small letters>.js', 1, 'server script'),
    'setting': (r'(?:config|%s/serverconfig)/(?:%s/)*%s\.toml' % (WORLD, NAME, NAME), 'config/<file>.toml', 5, 'settings'),
    'property': (re.escape(PROPS), PROPS, 3, 'resource pack offer')}
FILES, VALUES = ('blueprint', 'datapack', 'script'), ('setting', 'property')
FIELDS = {**{k: {'kind', 'source', 'destination', 'replace'} for k in FILES}, 'setting': {'kind', 'destination', 'section',
          'key', 'old', 'new'}, 'property': {'kind', 'destination', 'key', 'new'}}
FIELDS['datapack'].add('reviewed')
PROPERTY = {                                # key: (the game's default = what it must be before the kit, what the kit may set)
    'resource-pack': ('', re.compile(r'https://[A-Za-z0-9.-]+/[A-Za-z0-9._~/?=&%+-]+')),
    'resource-pack-sha1': ('', re.compile(r'[0-9a-f]{40}')), 'require-resource-pack': ('false', re.compile(r'true'))}
MAX_BYTES = 64 << 20
STARTS = {'.blueprint': b'\x1f\x8b', '.png': b'\x89PNG', '.zip': b'PK'}      # the first bytes: gzip, PNG, zip
Refused = G.Refused
q, summary, HIDE = F.q, F.summary, set()    # HIDE: words read from the server that must never be printed


# ---------------------------------------------------------------- a public job log
def clean(text):
    """What may be printed: no login data, no network address, no password that was read from the server."""
    for s in [os.environ.get(k) or '' for k in ('FPASS', 'FUSER', 'HOST')] + sorted(HIDE, key=len, reverse=True):
        if len(s) > 3:
            text = text.replace(s, '***')
    return L.mask(text)


class PublicLog:
    """stdout and stderr: everything any module prints goes through clean()."""
    def __init__(self, out):
        self.out = out

    def write(self, text):
        return self.out.write(clean(text))

    def flush(self):
        self.out.flush()


def say(text=''):
    print(text, flush=True)


def tell(text):
    """One paragraph for the step summary."""
    summary(clean(text))


# ---------------------------------------------------------------- the kit in this repo (no server contact)
def read(path):
    with open(path, 'rb') as f:
        return f.read()


def dump(entries):
    """The text of manifest.json: one line for every entry, so that a change can be read in a diff."""
    return ('{\n "about": "written by: python3 scripts/base_kit.py manifest. Do not edit it; change %s and write it again.",\n'
            ' "entries": [\n' % KIT + ',\n'.join('  ' + json.dumps(e) for e in entries) + '\n ]\n}\n')


def files_below(folder):
    """Relative names of all files in a folder of this repo. Refused for anything that is not a plain file."""
    out = []
    for dp, dns, fns in os.walk(folder):
        dns.sort()
        for n in sorted(fns) + [d for d in dns if os.path.islink(os.path.join(dp, d))]:
            p = os.path.join(dp, n)
            if os.path.islink(p) or not os.path.isfile(p):
                raise Refused('%s is not a plain file.' % p)
            out.append(os.path.relpath(p, folder).replace(os.sep, '/'))
    return out


def items_of(kit):
    """The list of entries in kit.json."""
    items = kit.get('entries') if isinstance(kit, dict) else None
    if not isinstance(items, list) or not all(isinstance(i, dict) for i in items):
        raise Refused('%s needs "entries": [ {...}, ... ].' % KIT)
    return items


def expand(kit, repo='.'):
    """kit.json -> the entries of the manifest in the order of the upload: folders become files, every file gets its size and
    sha256, a property gets the game's default as its old value."""
    out = []
    if not items_of(kit):
        raise Refused('%s has no entry: there is no kit yet.' % KIT)
    for i in items_of(kit):
        kind, what = i.get('kind'), json.dumps(i)
        if not isinstance(kind, str) or kind not in KINDS:
            raise Refused('%s: the kind must be one of %s: %s' % (KIT, ', '.join(KINDS), what))
        need = FIELDS[kind] - {'replace', 'reviewed'} - ({'destination'} if kind == 'property' else set())
        if set(i) - FIELDS[kind] or need - set(i):
            raise Refused('%s: a %s needs %s and may have nothing but %s: %s'
                          % (KIT, kind, ', '.join(sorted(need)), ', '.join(sorted(FIELDS[kind])), what))
        if kind in VALUES:
            e = {'kind': kind, 'destination': i.get('destination', PROPS)}
            if kind == 'setting':
                e['section'] = str(i['section'])
            e['key'] = str(i['key'])
            e['old'] = i['old'] if kind == 'setting' else PROPERTY.get(e['key'], ('',))[0]
            out.append(dict(e, new=i['new']))
            continue
        src, dst = str(i['source']).rstrip('/'), str(i['destination']).rstrip('/')
        if not re.fullmatch(r'pack/(?:%s/)*%s' % (NAME, NAME), src):
            raise Refused('%s: the source must be a file or folder below pack/: %s' % (KIT, what))
        top = os.path.join(repo, src)
        if not os.path.exists(top):
            raise Refused('%s is not in this repo.' % src)
        for rel in files_below(top) if os.path.isdir(top) else ['']:
            p = os.path.join(top, rel) if rel else top
            e = {'kind': kind, 'source': src + ('/' + rel if rel else ''), 'destination': dst + ('/' + rel if rel else ''),
                 'size': os.path.getsize(p), 'sha256': G.sha256(p)}
            out.append(dict(e, **{k: i[k] for k in ('replace', 'reviewed') if k in i}))
    order = list(KINDS)
    return sorted(out, key=lambda e: (order.index(e['kind']), e['destination'].count('/') == 2 and
                                      e['destination'].endswith('/pack.json')))     # stable: else as in kit.json


def plain(v):
    return isinstance(v, (bool, int, float)) or isinstance(v, str) and re.fullmatch(r'[ !#-\[\]-~]{0,200}', v) is not None


def check_entries(entries, repo='.'):
    """Is every entry one that this tool may carry out? Returns facts for the reports. Refused otherwise."""
    seen, facts = {}, {'packs': {}, 'folder': None, 'style': None}
    for kind, (_, _, most, name) in KINDS.items():
        if sum(e['kind'] == kind for e in entries) > most:
            raise Refused('more than %d entries of the kind %s (%s).' % (most, kind, name))
    for e in entries:
        kind, dst = e['kind'], e['destination']
        if not isinstance(dst, str) or not re.fullmatch(KINDS[kind][0], dst):
            raise Refused('a %s may not go to %r (allowed: %s).' % (kind, dst, KINDS[kind][1]))
        slot = (dst if kind in FILES else '%s [%s] %s' % (dst, e.get('section'), e['key'])).lower()
        if slot in seen:
            raise Refused('two entries for %s.' % slot)
        seen[slot] = e
        if kind in FILES:
            if not 0 < e['size'] <= MAX_BYTES:
                raise Refused('%s has %d bytes.' % (e['source'], e['size']))
            with open(os.path.join(repo, e['source']), 'rb') as f:
                first = STARTS.get(os.path.splitext(dst)[1], b'')
                if f.read(len(first)) != first:
                    raise Refused('%s is not what its name says: it does not begin like a %s file.' % (
                        e['source'], os.path.splitext(dst)[1]))
            if e.get('replace', True) is not True or not isinstance(e.get('reviewed', []), list):
                raise Refused('%s: "replace" may only be true, "reviewed" only a list of file names.' % dst)
        elif kind == 'setting':
            if not re.fullmatch(r'(?:[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*)?', e['section']) or not re.fullmatch(
                    r'[A-Za-z0-9_-]+', e['key']):
                raise Refused('%s: section and key must be plain names: %s' % (dst, json.dumps(e)))
            if not plain(e['old']) or not plain(e['new']) or type(e['old']) is not type(e['new']) or e['old'] == e['new']:
                raise Refused('%s %s: old and new must be two different values of one kind (number, true/false or a plain '
                              'text): %s' % (dst, e['key'], json.dumps(e)))
        elif e['key'] not in PROPERTY or not isinstance(e['new'], str) or not PROPERTY[e['key']][1].fullmatch(e['new']):
            raise Refused('%s: only resource-pack (a https address), resource-pack-sha1 (40 small hex digits) and '
                          'require-resource-pack ("true"; "false" is what the game does without it) can be set: %s'
                          % (PROPS, json.dumps(e)))
    offer = {e['key'] for e in entries if e['kind'] == 'property'}
    if offer and not {'resource-pack', 'resource-pack-sha1'} <= offer:
        raise Refused('a resource pack offer needs both resource-pack and resource-pack-sha1.')
    if sum(e['size'] for e in entries if e['kind'] in FILES) > MAX_BYTES:
        raise Refused('the kit is larger than %d MB; it would not fit into the time of a run.' % (MAX_BYTES >> 20))
    folders = {'/'.join(e['destination'].split('/')[:2]) for e in entries if e['kind'] == 'blueprint'}
    if len(folders) > 1:
        raise Refused('one style pack at most, but the kit holds %s.' % ', '.join(sorted(folders)))
    if folders:
        facts['folder'] = folders.pop()
        facts['style'] = style_pack(seen.get((facts['folder'] + '/pack.json').lower()), repo)
    for e in entries:
        if e['kind'] == 'datapack':
            facts['packs'][e['destination']] = data_pack(e, repo, facts['packs'])
        if e['kind'] == 'script':
            try:
                if '\0' in read(os.path.join(repo, e['source'])).decode('utf-8'):
                    raise ValueError
            except ValueError:
                raise Refused('%s is not a text file.' % e['source'])
    return facts


def style_pack(entry, repo):
    """name and version from pack.json. The server's own rules (structurize-1.0.832, StructurePacks.discoverPackAtPath): the
    folder needs a pack.json directly inside, pack-format 1, and every mod it names; the name, not the folder, identifies it."""
    if entry is None:
        raise Refused('the style pack has no pack.json directly in its folder: the game would not see it.')
    try:
        doc = json.loads(read(os.path.join(repo, entry['source'])).decode('utf-8'))
        name, version, form = doc['name'], str(doc['version']), int(doc['pack-format'])
    except (ValueError, KeyError, TypeError) as err:
        raise Refused('%s cannot be read as the pack.json of a style pack (%s).' % (entry['source'], err.__class__.__name__))
    if form != 1 or not isinstance(name, str) or not re.fullmatch(NAME, name):
        raise Refused('%s: pack-format must be 1 and the name a plain one.' % entry['source'])
    return {'name': name, 'version': version[:20]}


def data_pack(e, repo, others):
    """Facts about one zip. Refused when the game cannot load it, when it would act without a typed command, or when it defines
    a function that another zip of the kit defines too."""
    name = os.path.basename(e['destination'])
    if name in G.RETIRED:
        raise Refused('%s is not uploaded any more: %s.' % (name, G.RETIRED[name]))
    info = G.inspect_zip(os.path.join(repo, e['source']), e['source'])
    spaces = sorted({f.split(':')[0] for f in info['functions']})
    if len(spaces) != 1 or spaces[0] in ('minecraft', 'c', 'neoforge'):       # there `load` and `tick` would pass as its own
        raise Refused('%s must hold functions of one name space of its own (it has: %s).' % (name, ', '.join(spaces) or 'none'))
    acts = G.acts_by_itself(info['names'], spaces[0])
    loud = [n for n in acts if n not in e.get('reviewed', [])]
    if loud:
        line = {**{k: e[k] for k in ('kind', 'source', 'destination', 'replace') if k in e}, 'reviewed': acts}
        raise Refused('%s could act without a typed command: %s. When that is wanted and reviewed, write its line in %s like this '
                      'and run the same command again: %s' % (name, few(loud), KIT, json.dumps(line)))
    for other, o in others.items():
        shared = sorted(set(o['functions']) & set(info['functions']))
        if shared:
            raise Refused('%s and %s both define %s.' % (name, os.path.basename(other), ', '.join(shared[:4])))
    return {'functions': info['functions'], 'start': G.start_command(info['functions']), 'reviewed': acts}


def load_kit(repo='.'):
    """The reviewed kit of this commit: {'entries', 'sha256', 'packs', 'folder', 'style'}. Refused when manifest.json is not,
    byte for byte, what kit.json and the files of this commit give: then a file changed, is missing or is not listed."""
    try:
        have = read(os.path.join(repo, MANIFEST))
        kit = json.loads(read(os.path.join(repo, KIT)).decode('utf-8'))
        listed = json.loads(have.decode('utf-8'))['entries']
    except FileNotFoundError as e:
        raise Refused('%s is not in this repo: there is no kit yet.' % os.path.relpath(e.filename, repo))
    except (ValueError, KeyError, TypeError) as e:
        raise Refused('%s or %s cannot be read (%s).' % (KIT, MANIFEST, e))
    entries = expand(kit, repo)
    if have != dump(entries).encode('utf-8'):
        a, b = ({json.dumps(e) for e in (listed if isinstance(listed, list) else [])}, {json.dumps(e) for e in entries})
        name = [e for e in (json.loads(t) for t in a ^ b) if isinstance(e, dict)]
        name = sorted({'%s %s' % (e.get('destination'), e.get('key', '')) for e in name})
        raise Refused('%s does not fit the files of this commit: %s. Look at what changed, then write it again: python3 '
                      'scripts/base_kit.py manifest' % (MANIFEST, ', '.join(name[:6]) + (
                          ' and %d more' % (len(name) - 6) if name[6:] else '') or 'its form or order'))
    return dict(check_entries(entries, repo), entries=entries, sha256=hashlib.sha256(have).hexdigest())


def git(*args):
    p = subprocess.run(('git',) + args, capture_output=True)
    if p.returncode:
        raise Refused('git %s: %s' % (' '.join(args[:2]), p.stderr.decode('utf-8', 'replace').strip()))
    return p.stdout


def take(what):
    """The files behind one WHAT of `add`: ({relative name: bytes}, its last name, its place in this repo or None, a sentence).
    From a commit every file is compared with the id git has for it: what is taken is exactly what was committed."""
    if os.path.exists(what):
        path = os.path.normpath(what)
        data = {rel: read(os.path.join(path, rel)) for rel in files_below(path)} if os.path.isdir(path) else {'': read(path)}
        here = os.path.relpath(path).replace(os.sep, '/')
        return data, os.path.basename(path), here if here.startswith('pack/') else None, path
    ref, _, path = what.partition(':')
    if not path.strip('/'):
        raise Refused('there is no file or folder %r here; from another branch take it with <branch>:<path>.' % what)
    path, commit = path.strip('/'), git('rev-parse', '--verify', ref + '^{commit}').decode().strip()
    at = '%s:%s' % (commit, path)
    if git('cat-file', '-t', at).strip() == b'blob':
        data, ids = {'': git('cat-file', 'blob', at)}, {'': git('rev-parse', at).decode().strip()}
    else:
        with tarfile.open(fileobj=io.BytesIO(git('archive', '--format=tar', at))) as t:
            data = {m.name: t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
        ids = {}
        for line in git('ls-tree', '-r', '-z', at).decode('utf-8').split('\0')[:-1]:      # "100644 blob <id>\t<name>"
            ids[line.split('\t', 1)[1]] = line.split('\t', 1)[0].split(' ')[2]
    if {n: hashlib.sha1(b'blob %d\0' % len(d) + d).hexdigest() for n, d in data.items()} != ids:
        raise Refused('%s could not be taken from git exactly as it was committed.' % what)
    return data, os.path.basename(path), path if path.startswith('pack/') else None, 'commit %s, %s' % (commit, path)


def entry_for(what, data, name, here):
    """The kit.json entry for the files that `take` has found."""
    if 'pack.json' in data:
        try:
            style = str(json.loads(data['pack.json'].decode('utf-8'))['name'])
        except (ValueError, KeyError, TypeError):
            raise Refused('the pack.json of %s cannot be read.' % what)
        return {'kind': 'blueprint', 'source': here or 'pack/basekit/' + name,
                'destination': 'blueprints/' + re.sub(r'[^a-z0-9]+', '-', style.lower()).strip('-')}
    if set(data) == {''} and name.endswith('.zip'):
        return {'kind': 'datapack', 'source': here or 'pack/datapacks/' + name, 'destination': G.REMOTE_DIR + '/' + name}
    if set(data) == {''} and name.endswith('.js'):
        return {'kind': 'script', 'source': here or 'pack/basekit/' + name, 'destination': SCRIPTS + '/' + name}
    raise Refused('%s is neither a zip, nor a .js file, nor a folder with a pack.json directly in it.' % what)


def put_in_place(source, data, root):
    """Write the files of one entry below `root`; what the new version does not have goes."""
    top = os.path.join(root, source)
    if os.path.isdir(top):
        if '' in data or not os.path.isfile(os.path.join(top, 'pack.json')):
            raise Refused('%s is a folder in this repo and no style pack: it is not overwritten.' % source)
        shutil.rmtree(top)
    for rel, content in data.items():
        path = os.path.join(top, rel) if rel else top
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(content)


def add(names):
    """Put finished files into the kit: a zip goes to pack/datapacks/, a script to pack/basekit/, what lies below pack/ in its own
    commit to the same place; their entries go into kit.json (one with the same destination is replaced, all others stay). All of
    it is tried on a copy of pack/ first: when something is refused, nothing in this repo has changed. --replace among the names:
    all of them may overwrite another content on the server."""
    kit, taken, lines = json.loads(read(KIT).decode('utf-8')) if os.path.exists(KIT) else {'entries': []}, {}, []
    entries, may = items_of(kit), {'replace': True} if '--replace' in names else {}
    for what in [n for n in names if n != '--replace']:
        data, name, here, origin = take(what)
        e = {**entry_for(what, data, name, here), **may}
        taken[e['source']] = data
        lines.append('%s: %d file(s) from %s' % (e['source'], len(data), origin))
        there = [n for n, i in enumerate(entries) if i.get('destination') == e['destination']]
        if there:
            entries[there[0]] = {**e, **{k: v for k, v in entries[there[0]].items() if k in ('replace', 'reviewed')}}
        else:
            entries.append(e)
    entries.sort(key=lambda i: list(KINDS).index(i['kind']) if i.get('kind') in KINDS else 9)
    text = '{\n%s "entries": [\n%s\n ]\n}\n' % (''.join(' %s: %s,\n' % (json.dumps(k), json.dumps(v)) for k, v in kit.items() if k !=
                                                    'entries'), ',\n'.join('  ' + json.dumps(i) for i in entries))
    with tempfile.TemporaryDirectory() as trial:
        shutil.copytree('pack', os.path.join(trial, 'pack'))
        for root in (trial, '.'):
            for source, data in taken.items():
                put_in_place(source, data, root)
            with open(os.path.join(root, KIT), 'w', newline='\n') as f:
                f.write(text)
            said = write_manifest(root)
    say('\n'.join(lines + said))
    return 0


def label(e):
    if e['kind'] == 'setting':
        return '%s [%s] %s' % (e['destination'], e['section'], e['key'])
    return '%s %s' % (PROPS, e['key']) if e['kind'] == 'property' else e['destination']


def review(kit):
    """What the kit holds, in a few lines."""
    out = ['manifest %s: sha256 %s' % (MANIFEST, kit['sha256'])]
    pack = [e for e in kit['entries'] if e['kind'] == 'blueprint']
    if pack:
        out.append('style pack "%s", version %s: %d files, %d bytes -> %s%s' % (
            kit['style']['name'], kit['style']['version'], len(pack), sum(e['size'] for e in pack), kit['folder'],
            ' (may replace other content)' if any(e.get('replace') for e in pack) else ''))
    for e in kit['entries']:
        if e['kind'] in ('datapack', 'script'):
            f = kit['packs'].get(e['destination'])
            out.append('%s: %d bytes, sha256 %s%s%s' % (e['destination'], e['size'], e['sha256'], ', %d functions, starts with '
                       '%s, %s' % (len(f['functions']), f['start'] or 'no single start command', 'acts by itself with: ' +
                                   ', '.join(f['reviewed']) if f['reviewed'] else 'does nothing by itself') if f else '',
                                                      ' (may replace other content)' if e.get('replace') else ''))
        if e['kind'] in VALUES:
            out.append('%s: %s -> %s' % (label(e), json.dumps(e['old']), json.dumps(e['new'])))
    return out


def try_offer(kit):
    """The offered resource pack must be there for everybody, with the sha1 the server will name: the game does not load one
    that differs, and with require-resource-pack nobody could join."""
    offer = {e['key']: e['new'] for e in kit['entries'] if e['kind'] == 'property'}
    if not offer:
        return ''
    h, n = hashlib.sha1(), 0
    try:
        with urllib.request.urlopen(offer['resource-pack'], timeout=60) as r:
            for b in iter(lambda: r.read(1 << 20), b''):
                h.update(b)
                n += len(b)
                if n > 250 << 20:
                    raise ValueError('it is larger than 250 MB')
    except (OSError, ValueError) as e:
        raise Refused('the offered resource pack cannot be downloaded without a login (%s).' % e)
    if h.hexdigest() != offer['resource-pack-sha1']:
        raise Refused('the resource pack at the offered address has the sha1 %s, the kit names %s.'
                      % (h.hexdigest(), offer['resource-pack-sha1']))
    return 'the offered resource pack was downloaded: %d bytes, its sha1 is the one the kit names' % n


def near_restart():
    """'' or why no write may begin now. The server restarts by itself at 4:00 AM and probably at 4:00 PM Pacific (its log of
    2026-12-24). Nobody knows whether that also starts a server that was stopped; at a start the panel writes server.properties."""
    now = datetime.datetime.now(datetime.timezone.utc)
    if os.environ.get('NOW_UTC'):                             # tests only
        now = datetime.datetime.fromisoformat(os.environ['NOW_UTC']).replace(tzinfo=datetime.timezone.utc)
    for r in F.restarts_around(now):
        if -20 * 60 < (now - r).total_seconds() < 10 * 60:
            return ('the server restarts by itself at %s UTC (4:00 Pacific), and that must not fall into a run that writes. Start it '
                    'again 10 minutes after that time, with the server stopped.' % r.strftime('%H:%M'))
    return ''


def request(env, repo='.'):
    """Check one request: {'mode', and what load_kit gives}. Refused before anything touches the server."""
    mode, attempt = env.get('MODE', '').strip(), (env.get('GITHUB_RUN_ATTEMPT') or '1').strip()
    if mode not in MODES:
        raise Refused('mode must be one of %s (got %r).' % (', '.join(MODES), mode))
    if mode in WRITE_MODES and env.get('CONFIRM', '').strip() != CONFIRM_WORD:
        raise Refused('mode=%s changes files on the server. Stop the server in the G-Portal panel, then type %s (capital '
                      'letters) in the confirm box.' % (mode, CONFIRM_WORD))
    if mode in WRITE_MODES and attempt != '1':
        raise Refused('this is a re-run (attempt %s) of an old run. It repeats the old inputs, so nobody has said now that the '
                      'server is stopped. Start a NEW run and type %s again.' % (attempt, CONFIRM_WORD))
    if mode in WRITE_MODES and near_restart():
        raise Refused(near_restart())
    kit, typed = load_kit(repo), env.get('MANIFEST_SHA256', '').strip().lower()
    if mode in WRITE_MODES and not typed:
        raise Refused('manifest_sha256 is empty. Type the sha256 that was written down when this manifest was reviewed.')
    if typed and typed != kit['sha256']:
        raise Refused('the manifest of this commit is not the one you mean: its sha256 is %s, you typed %s. Either the branch '
                      'has moved on since the review, or the wrong line was copied.' % (kit['sha256'], typed[:80]))
    return dict(kit, mode=mode)


# ---------------------------------------------------------------- one value in a file, every other byte as it was
def raw_toml(v):
    return ('true' if v else 'false') if isinstance(v, bool) else '"%s"' % v if isinstance(v, str) else repr(v)


def toml_table(data, e):
    """(the whole document, the table that holds the key). Refused when the file cannot be read or the key is not there."""
    try:
        doc = tomllib.loads(data.decode('utf-8'))
    except (ValueError, RecursionError) as err:         # also when a key is there twice
        raise Refused('%s is not a readable TOML file (%s).' % (e['destination'], err.__class__.__name__))
    table = doc
    for part in [p for p in e['section'].split('.') if p]:
        table = table.get(part) if isinstance(table, dict) else None
    if not isinstance(table, dict) or e['key'] not in table or isinstance(table[e['key']], (dict, list)):
        raise Refused('%s has no single value %s in the section [%s].' % (e['destination'], e['key'], e['section']))
    return doc, table


def set_toml(data, e, value):
    """The same bytes with this one value changed. Proven by reading both: the new file must hold exactly the old document with
    this one difference, and exactly one line may lead to that."""
    want, table = toml_table(data, e)
    if type(table[e['key']]) is type(value) and table[e['key']] == value:
        return data
    if type(table[e['key']]) is not type(value):
        raise Refused('%s is of another kind in the file than %s.' % (label(e), json.dumps(value)))
    table[e['key']] = value
    line = re.compile(rb'^([ \t]*"?%s"?[ \t]*=[ \t]*)("(?:[^"\\\r\n]|\\.)*"|\'[^\'\r\n]*\'|[^\s#,"\'\[\]{}]+)'
                      rb'(?=[ \t]*(?:#[^\r\n]*)?\r?$)' % re.escape(e['key'].encode()), re.M)
    hits = []
    for m in line.finditer(data):
        new = data[:m.start(2)] + raw_toml(value).encode() + data[m.end(2):]
        try:
            if repr(tomllib.loads(new.decode('utf-8'))) == repr(want):      # repr: 1 and true are equal, but not the same
                hits.append(new)
        except ValueError:
            pass
    if len(hits) != 1:
        raise Refused('%s: not exactly one line of the file sets this value (%d do).' % (label(e), len(hits)))
    return hits[0]


def prop_lines(data, key):
    """(all lines with their line ends, numbers of the lines that set `key`), read as the game reads them. Refused for a key that
    is set more than once or runs over several lines."""
    lines, hits, goes_on = re.findall(r'[^\r\n]*(?:\r\n|\r|\n)|[^\r\n]+$', data.decode('latin-1')), [], False
    for n, line in enumerate(lines):
        text, was = line.rstrip('\r\n').lstrip(P.WS), goes_on
        comment = not was and text[:1] in ('#', '!')
        goes_on = not comment and P._continues(text)
        if was or comment or not text:
            continue
        try:
            found = P.unescape(P.split_line(text)[0]) == key
        except ValueError:
            continue
        if found and goes_on:
            raise Refused('%s: %s runs over several lines.' % (PROPS, key))
        hits += [n] if found else []
    if len(hits) > 1:
        raise Refused('%s sets %s more than once.' % (PROPS, key))
    return lines, hits


def prop_value(data, key):
    """The value as the game sees it; the game's default when the key is missing or empty."""
    prop_lines(data, key)
    values = [v for k, v, _ in P.entries(P.decode(data))[0] if k == key]
    return (values[-1] if values else '') or PROPERTY[key][0]


def set_prop(data, e, value):
    """The same bytes with this one line changed, or added at the end. Proven by reading both as the game does."""
    key = e['key']
    if prop_value(data, key) == value:
        return data
    lines, hits = prop_lines(data, key)
    end = next((l[len(l.rstrip('\r\n')):] for l in lines if l[-1:] in '\r\n'), '\n')
    if hits:
        old = lines[hits[0]]
        lines[hits[0]] = '%s=%s%s' % (key, value, old[len(old.rstrip('\r\n')):])
    else:
        if lines and lines[-1][-1] not in '\r\n':
            lines[-1] += end
        lines.append('%s=%s%s' % (key, value, end))
    new = ''.join(lines).encode('latin-1')
    before, after = (P.entries(P.decode(d))[0] for d in (data, new))
    want = [(k, value if k == key else v, j) for k, v, j in before] + ([] if hits else [(key, value, False)])
    if after != want:
        raise Refused('%s: changing %s would change something else too.' % (PROPS, key))
    return new


def value_in(data, e):
    return prop_value(data, e['key']) if e['kind'] == 'property' else toml_table(data, e)[1][e['key']]


def changed(data, items, to):
    """The bytes of an existing file with the kit's values in it. to: 'new' (upload) or 'old' (undo)."""
    for e in items:
        data = (set_prop if e['kind'] == 'property' else set_toml)(data, e, e[to])
    return data


# ---------------------------------------------------------------- FTP: short sessions, always an end, nothing believed
def left():
    return LIMIT_S - (time.monotonic() - X.STARTED)


def ending_session(commands, limit=None, session=X.session):
    """ftp_exact.session, but none outlives the time of this run. Every FTP command of this run goes through here."""
    t = min(limit or X.SESSION_S, left())
    return session(commands, t) if t >= 1 else (125, ['the time of this run is used up'])


X.session = ending_session


def read_many(want, stage, quiet=False):
    """Download files by their exact names, CHUNK in one session. want = {path: the sha256 we hope for, or None}.
    {path: ('ok', local copy) | ('absent', None) | ('unknown', None)}. The rules are those of ftp_exact.get: a file is read
    only when lftp itself went on after it, or when the copy has the wanted sha256; it is absent only in the server's own
    words, and only when the session went well to its end. quiet: lftp's words are not printed, they name the paths."""
    out, todo, why = {}, list(want), ''
    for size in (CHUNK, CHUNK // 4, 1):                       # a slow or dropping server gets smaller portions
        for part in [todo[n:n + size] for n in range(0, len(todo), size)]:
            local = {p: os.path.join(COPY, stage, p) for p in part}
            for p in part:
                X.forget(local[p])
                os.makedirs(os.path.dirname(local[p]), exist_ok=True)
            rc, lines = X.session(''.join('get %s -o %s && echo %s-%d\n' % (q(p), q(local[p]), X.GOT, n)
                                          for n, p in enumerate(part)) + 'cd %s\n' % q(WORLD))
            sound = rc == 0 and not any(F.FATAL.search(l) for l in lines)
            gone = {m.group(2).strip('/') for m in (X.NO_SUCH.fullmatch(l.strip()) for l in lines) if m and m.group(1) == 'get'}
            for n, p in enumerate(part):
                there = os.path.exists(local[p])
                if there and ('%s-%d' % (X.GOT, n) in lines or want[p] == X.sha256(local[p])):
                    out[p] = ('ok', local[p])
                    continue
                X.forget(local[p])
                out[p] = ('absent', None) if sound and p in gone and not there else ('unknown', None)
                why = X.tail(lines, rc) if out[p][0] == 'unknown' else why
        todo = [p for p in todo if out[p][0] == 'unknown']
        if not todo:
            break
        say('%d of %d file(s) could not be read yet%s' % (len(todo), len(want), '' if quiet else ' (%s)' % why))
        if X.over() or left() < 1:
            break
        F.nap()
    return out


def state_of(e, got, ours):
    """What the server holds under the name of one file of the kit. ours: an upload of this kit is not finished, so another
    content is what it has left there ('cut off'), and not a file of somebody else ('different')."""
    how, local = got
    if how != 'ok':
        return 'missing' if how == 'absent' else 'unknown'
    return 'same' if X.same(e['source'], local) else 'cut off' if ours else 'different'


def send(entries):
    """PLAIN put of many files (never `put -c`), the exact name removed first, folders made level by level: as the pack updater
    has done it on this server since October (CLAUDE.md). Only a style pack may make folders. The caller reads everything back."""
    for part in [entries[n:n + CHUNK] for n in range(0, len(entries), CHUNK)]:
        dirs = []
        for e in part:
            steps = os.path.dirname(e['destination']).split('/') if e['kind'] == 'blueprint' else []
            dirs += [d for d in ('/'.join(steps[:n + 1]) for n in range(len(steps))) if d not in dirs]
        rc, lines = X.session(''.join('mkdir -pf %s\n' % q(d) for d in dirs) + ''.join(
            'rm -f %s\nput %s -o %s\n' % (q(e['destination']), q(e['source']), q(e['destination'])) for e in part))
        if rc != 0 or any(l.startswith('put: ') or F.FATAL.search(l) for l in lines):
            say('sending %d file(s): lftp says %s' % (len(part), X.tail(lines, rc)))


def transfer(entries, now):
    """Upload what is not there yet, and read every one of it back. `now` {path: state} is kept up to date. True when all are the same."""
    todo = [e for e in entries if now[e['destination']] != 'same']
    for i in range(3):
        if not todo:
            break
        if i:
            say('%d file(s) are not identical yet, sending them again' % len(todo))
            F.nap()
        send(todo)
        got = read_many({e['destination']: e['sha256'] for e in todo}, 'readback')
        now.update({e['destination']: state_of(e, got[e['destination']], True) for e in todo})
        todo = [e for e in todo if now[e['destination']] != 'same']
        if X.over():
            break
    return not todo


def delete(paths, now):
    """Delete files by their exact names. `now` gets 'missing' only for what the server then says does not exist, in its own
    words. True when all are gone."""
    todo = list(paths)
    for i in range(3):
        if i:
            F.nap()
        for part in [todo[n:n + CHUNK] for n in range(0, len(todo), CHUNK)]:
            X.session(''.join('rm %s\n' % q(p) for p in part))
        got = read_many({p: None for p in todo}, 'gone-check')
        now.update({p: 'missing' if got[p][0] == 'absent' else 'unknown' for p in todo})
        todo = [p for p in todo if now[p] != 'missing']
        if not todo or X.over():
            break
    return not todo


def inside(folder, tries=3):
    """[(kind, name, size)] of a folder on the server, or None when there is no answer that is understood to the last line. `ls`
    is LIST; this server knows no NLST."""
    for i in range(tries):
        got = X.listing(folder)
        if got is not None and not got[1]:
            return got[0]
        if i + 1 == tries or X.over():
            break
        F.nap()
    return None


def root_folders():
    """The names of the folders in the server's root, or None. They are compared, never printed."""
    for i in range(3):
        rc, lines = X.session('set cmd:fail-exit yes\nset cache:enable no\nls\n')
        if rc == 0:
            return [n for kind, n, _ in X.parse_listing(lines)[0] if kind == 'dir']
        F.nap()
    return None


def edit(path, base, after, copy_there, secret, work):
    """Change an existing file so that a cut at any moment can be repaired: a copy of its bytes first, read back; then the new
    bytes over it (it is never away), read back; then the copy goes. 'done' | 'not begun' | 'put back' | 'damaged'."""
    old, new, back = (os.path.join(work, n) for n in ('old', 'new', 'back'))
    loud = X.say
    if secret:
        X.say = lambda *a: None                              # it would print the size and the sha256 of the file
    try:
        for name, data in ((old, base), (new, after)):
            with open(name, 'wb') as f:
                f.write(data)
        if copy_there != base and not X.put(old, path + SAFE, back, folder=WORLD):
            X.remove(path + SAFE, back, folder=WORLD)
            return 'not begun'
        result = 'done'
        if not X.put(new, path, back, folder=WORLD, remove_first=False):
            if not X.put(old, path, back, folder=WORLD, remove_first=False):
                return 'damaged'
            result = 'put back'
        drop(path + SAFE, work)
        return result
    finally:
        X.say = loud
        for name in (old, new, back):
            X.forget(name)


def drop(path, work):
    """Remove one of this tool's own helpers (a SAFE copy, the MARK). True when it is proven gone. The game reads neither."""
    if X.remove(path, os.path.join(work, 'back'), folder=WORLD) == 'removed':
        return True
    F.gha('warning', '%s may still be on the server. The game does not read it; the next run removes it.' % path)
    return False


# ---------------------------------------------------------------- what is on the server
def by_file(kit):
    """The value entries of the kit, grouped by the file they are in."""
    out = {}
    for e in kit['entries']:
        if e['kind'] in VALUES:
            out.setdefault(e['destination'], []).append(e)
    return out


def keys_in(path, data):
    """All keys that a file sets; None when it cannot be read as what it should be."""
    if path == PROPS:
        return {k for k, _, _ in P.entries(P.decode(data))[0]}
    try:
        out, todo = set(), [('', tomllib.loads(data.decode('utf-8')))]
    except (ValueError, RecursionError):
        return None
    while todo:
        at, table = todo.pop()
        out |= {at + '.' + k for k in table}
        todo += [(at + '.' + k, v) for k, v in table.items() if isinstance(v, dict)]
    return out


def damaged(path, data, whole):
    """Is this what a run that died in the middle of a write has left? whole = every content the file could rightly have. When
    somebody has changed the file since then (the game, the panel), it is neither the first part of one of them nor short of a key."""
    if data in whole:
        return False
    return not data or any(w.startswith(data) for w in whole) or not (keys_in(path, whole[0]) or set()) <= (keys_in(path, data) or set())


def existing(path, items, data, copy_there):
    """One existing file whose values the kit changes: 'raw' and 'copy' (the bytes of the file and of the copy a run that died
    has left, None = not on the server), 'base' (the bytes to start from), 'cut' (did that run damage it?), 'now' (the present
    values), 'why' ('' or what is wrong with the file)."""
    out = {'raw': data, 'copy': copy_there, 'base': data, 'now': [], 'cut': False, 'why': ''}
    if copy_there is not None:
        try:
            if damaged(path, data, [copy_there] + [changed(copy_there, items, to) for to in ('new', 'old')]):
                out.update(base=copy_there, cut=True)
        except Refused:                                       # the copy is not whole: then the file was not touched yet
            pass
    if out['base'] is None:
        return dict(out, why='%s is not on the server' % path)
    try:
        for to in ('new', 'old'):                             # the change and its undo must both be possible
            changed(out['base'], items, to)
        out['now'] = [value_in(out['base'], e) for e in items]
    except Refused as e:
        out['why'] = str(e).rstrip('.')
    return out


def is_value(a, b):
    return type(a) is type(b) and a == b


def shown(e, value):
    """A value for the public log: numbers and switches as they are, a text only when the kit names it anyway."""
    if isinstance(value, (bool, int, float)) or value in (e['old'], e['new']):
        return json.dumps(value)
    return 'another text (not shown)'


def look_props(items, work):
    """server.properties: (which world does the game load, the line to print, existing(...) or None when it cannot be read). The
    file is never in COPY, never printed, and the downloaded bytes are deleted at once."""
    got, local = {}, os.path.join(work, 'props')
    for name in (PROPS, PROPS + SAFE):
        how, _ = X.get(name, local, folder=WORLD)
        if how == 'error':
            return None, '%s could not be read (network), so nobody knows which world the game loads' % PROPS, None
        got[name] = read(local) if how == 'ok' else None
        X.forget(local)
        HIDE.update(P.passwords(P.decode(got[name] or b'')))
    file = existing(PROPS, items, got[PROPS], got[PROPS + SAFE])
    if file['base'] is None:
        return None, '%s is not on the server' % PROPS, file
    if file['copy'] is not None and not items:                # another kit was cut off there; this one would not repair it
        file['why'] = ('%s%s is on the server: a run was cut off while it changed %s. Run that kit again first'
                       % (PROPS, SAFE, PROPS))
    return P.level_name(file['base']) + (file,)


def look(kit, work):
    """Everything this run wants to know, read-only: st['level'] (world, line), st['mark'] (is an upload not finished: of 'this'
    manifest, of an 'other' one, None = no; 'cut' = it died before it wrote anything else), st['files'] {path: state}, st['info']
    {path: size and sha256 of what is there instead}, st['edits'] {path: existing(...), None when it could not be read}, what
    look_around finds, and what seen_stop says."""
    groups, files = by_file(kit), [e for e in kit['entries'] if e['kind'] in FILES]
    world, line, props = look_props(groups.get(PROPS, []), work)
    st = {'level': (world, line), 'edits': {PROPS: props}}
    want, over = {MARK: None, **{e['destination']: e['sha256'] for e in files}}, {}
    for p in groups:
        if p != PROPS:
            over[p] = WORLD + '/serverconfig/' + p[len('config/'):] if p.startswith('config/') else None
            want.update({n: None for n in (p, p + SAFE, over[p]) if n})
    got = read_many(want, 'before')
    st['mark'] = {'ok': 'other', 'absent': None}.get(got[MARK][0], 'unknown')
    if st['mark'] == 'other':
        text = read(got[MARK][1]).decode('latin-1')
        st['mark'] = 'this' if text == mark_text(kit) else 'cut' if mark_text(kit).startswith(text) else 'other'
    st['files'] = {e['destination']: state_of(e, got[e['destination']], st['mark'] == 'this') for e in files}
    st['info'] = {d: '%d bytes, sha256 %s' % (os.path.getsize(got[d][1]), X.sha256(got[d][1])) for d, s in st['files'].items()
                  if s in ('different', 'cut off')}
    for p, o in over.items():
        parts = [got[n] for n in (p, p + SAFE, o) if n]
        st['edits'][p] = None if any(how == 'unknown' for how, _ in parts) else existing(
            p, groups[p], *(read(local) if how == 'ok' else None for how, local in parts[:2]))
        if st['edits'][p] and o and got[o][0] == 'ok':
            st['edits'][p]['over'] = o
    look_around(kit, st)
    st['stopped'], st['log'] = seen_stop(work)
    return st


def seen_stop(work):
    """(does the server's log show a stop, a sentence about it). For information only. Every start begins a new log, so a stop in it
    means that the server has not run since: the owner's stop was there (run 51443373345), the end after a crash too (run
    51519225338). A process that was killed writes nothing."""
    local = os.path.join(work, 'log')
    how, _ = X.get(LOG, local, tries=1, folder=WORLD, limit=60)
    if how != 'ok':
        return False, '%s %s' % (LOG, 'is not on the server' if how == 'absent' else 'could not be read')
    with open(local, 'rb') as f:
        f.seek(max(0, os.path.getsize(local) - (1 << 20)))
        lines = [m for m in map(L.LINE.match, f.read().decode('utf-8', 'replace').splitlines()) if m]
    X.forget(local)
    stops = [m.group('time') for m in lines if re.fullmatch(r'Stopping (?:the )?server\s*', m.group('text'))]
    if stops:
        return True, 'the server\'s log shows that it was stopped at %s (server time)' % stops[-1]
    return False, 'the server\'s log shows no stop%s' % (
        '; its last line is from %s (server time)' % lines[-1].group('time') if lines else '')


def look_around(kit, st):
    """What else lies in the folders the kit goes to. st['around'] {folder: entries | 'absent'}, st['own'] = the folders of the
    style pack that exist, st['strangers'] = files in them that are not part of the kit, st['twins'] = folders with another style
    pack of the same name, st['clash'] = other data packs with the same functions, st['unread'] = what could not be read."""
    st.update(around={}, own=[], strangers=[], twins=[], clash=[], unread=[])
    kinds, mine, root = {e['kind'] for e in kit['entries']}, {e['destination'] for e in kit['entries']}, root_folders()
    for folder, kind in (('blueprints', 'blueprint'), (G.REMOTE_DIR, 'datapack'), (SCRIPTS, 'script')):
        if kind in kinds:
            there = 'absent' if root is not None and folder.split('/')[0] not in root else inside(folder)
            if there is None:
                st['unread'].append('the folder %s could not be listed' % folder)
            else:
                st['around'][folder] = there
    lists = {f: there for f, there in st['around'].items() if there != 'absent'}
    others, zips = {}, {}
    todo = []
    for kind, n, _ in lists.get('blueprints', []):
        if kind == 'dir' and 'blueprints/' + n == kit['folder']:
            todo.append(kit['folder'])
        elif kind == 'dir' and n != 'clients':                # clients/ holds the packs of single players
            others['blueprints/%s/pack.json' % n] = n
    while todo:
        d = todo.pop(0)
        there = inside(d)
        if there is None:
            st['unread'].append('the folder %s could not be listed' % d)
            continue
        st['own'].append(d)
        todo += [d + '/' + n for kind, n, _ in there if kind == 'dir']
        st['strangers'] += [d + '/' + n for kind, n, _ in there if kind != 'dir' and d + '/' + n not in mine]
    for kind, n, _ in lists.get(G.REMOTE_DIR, []):
        if kind != 'dir' and n.endswith('.zip') and G.REMOTE_DIR + '/' + n not in mine:
            zips[G.REMOTE_DIR + '/' + n] = n
    got = read_many(dict.fromkeys([*others, *zips]), 'around', quiet=True)
    for p, n in others.items():
        if got[p][0] == 'unknown':
            st['unread'].append('the pack.json of another folder in blueprints/ could not be read')
        elif got[p][0] == 'ok':
            try:
                same = json.loads(read(got[p][1]).decode('utf-8'))['name'] == kit['style']['name']
            except (ValueError, KeyError, TypeError):
                same = False
            st['twins'] += [folder_name(n)] if same else []
    for p, n in zips.items():
        if got[p][0] != 'ok':
            st['unread'].append('%s could not be read' % p)
            continue
        try:
            with zipfile.ZipFile(got[p][1]) as z:
                theirs = set(G.function_ids(z.namelist()))
        except (zipfile.BadZipFile, OSError, ValueError):
            theirs = set()                                    # the game cannot load it either
        for d, f in kit['packs'].items():
            if theirs & set(f['functions']):
                st['clash'].append('%s and %s both define %s' % (n[:80], os.path.basename(d), few(theirs & set(f['functions']), 3)))


def folder_name(n):
    """A folder name for the public log. Structurize names folders after players too, so what could be a player's name or id is
    not printed (their names: 3 to 16 letters, digits and _)."""
    return 'a folder whose name could be a player\'s (not shown)' if re.fullmatch(r'\w{1,16}', n) and n != 'clients' or re.search(
        r'[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}', n) else n[:80]


def also_there(kit, st):
    """What else lies in the target folders, for information."""
    out, mine = [], {e['destination'] for e in kit['entries']} | {kit['folder']}
    for folder, there in st['around'].items():
        if there == 'absent':
            out.append('%s: this folder is not on the server%s' % (folder, ' yet, the upload makes it' if folder == 'blueprints' else ''))
            continue
        rest = [((folder_name(n) if folder == 'blueprints' else n[:80]) + (' (a folder)' if k == 'dir' else ' (%d bytes)' % size))
                for k, n, size in there if folder + '/' + n not in mine]
        out.append('%s: %s' % (folder, 'besides the kit there is ' + few(rest, 20) if rest else 'nothing besides the kit'))
    return out


def doubts(kit, st):
    """Everything that speaks against writing now, in plain words. Empty = go. An undo asks less: what is not the kit's is left
    alone by it, not refused."""
    out, undo = [], kit['mode'] == 'undo'
    world, line = st['level']
    if world is None:
        out.append(line)
    elif world != WORLD:
        out.append('the game loads another world than %s (%s)' % (WORLD, line))
    unknown = [d for d, s in {MARK: st['mark'], **st['files']}.items() if s == 'unknown']
    if unknown:
        out.append('%d file(s) could not be read (network): %s' % (len(unknown), few(unknown)))
    groups = by_file(kit)
    for path in groups:
        if st['edits'][path] is None and path != PROPS:
            out.append('%s could not be read (network)' % path)
    if st['edits'][PROPS] and st['edits'][PROPS]['why'] and PROPS not in groups:
        out.append(st['edits'][PROPS]['why'])
    if undo:
        return out
    may = {e['destination'] for e in kit['entries'] if e.get('replace')}
    other = [d for d, s in st['files'].items() if s == 'different' and d not in may]
    if other:
        out.append('%d name(s) of the kit are taken by files of another content: %s. If they may be replaced, say "replace": true '
                   'in %s, or take the new files into the kit with `add --replace`' % (len(other), few(other), KIT))
    if st['strangers'] and kit['folder'] + '/pack.json' not in may:
        out.append('%d file(s) in %s are not part of the kit, and the game would send them to every player with the style pack: %s. '
                   'If they may be deleted, say "replace": true in %s' % (len(st['strangers']), kit['folder'], few(st['strangers']), KIT))
    out += ['the folder %s is not on the server, and this tool does not make it' % f for f in (G.REMOTE_DIR, SCRIPTS)
            if st['around'].get(f) == 'absent'] + st['unread']
    if st['twins']:
        out.append('another style pack with the name "%s" is in blueprints/ (%s): the game would take either of the two'
                   % (kit['style']['name'], ', '.join(st['twins'])))
    out += st['clash']
    for path, items in groups.items():
        got = st['edits'][path]
        if got and got['why']:
            out.append(got['why'])
        if got and got.get('over'):                           # NeoForge: "Any server configs put in this folder will override ..."
            out.append('%s is on the server, and the game takes the values of that file instead of those in %s: the change would '
                       'have no effect' % (got['over'], path))
        for e, now in zip(items, got['now'] if got else []):
            if not is_value(now, e['new']) and not is_value(now, e['old']):
                out.append('%s is %s now, but the kit knows only %s (before) and %s (after)%s' % (
                    label(e), shown(e, now), json.dumps(e['old']), json.dumps(e['new']),
                    '. If that is right, write "old": %s into %s' % (shown(e, now), KIT) if e['kind'] == 'setting' else ''))
    return out


def few(names, n=6):
    names = sorted(names)
    return ', '.join(names[:n]) + (' and %d more' % (len(names) - n) if names[n:] else '')


# ---------------------------------------------------------------- saying it
def rows(kit, st):
    """[(state, text)] for every entry of the manifest, as last read in this run."""
    out, at = [], {p: 0 for p in st['edits']}
    for e in kit['entries']:
        d = e['destination']
        if e['kind'] in FILES:
            s = st['files'].get(d, 'unknown')
            out.append((s, d + (' (%s)' % st['info'][d] if s in ('different', 'cut off') and d in st.get('info', {}) else '')))
            continue
        got = st['edits'].get(d) or {'now': []}
        now = got['now'][at[d]] if len(got['now']) > at.get(d, 0) else None
        at[d] = at.get(d, 0) + 1
        s = 'unknown' if now is None else 'set' if is_value(now, e['new']) else 'as before' if is_value(now, e['old']) else 'different'
        out.append((s, '%s: %s (the kit: %s -> %s)' % (label(e), 'not known' if now is None else shown(e, now),
                                                       json.dumps(e['old']), json.dumps(e['new']))))
    return out


def finish(kit, st, title, happened, nxt, rc):
    """Every entry with its state, then the outcome in plain words (last in the log, first in the step summary)."""
    table = rows(kit, st)
    say('=== every entry of the manifest, as last read in this run')
    for s, text in table:
        say('%-9s %s' % (s, text))
    count = {}
    for (s, _), e in zip(table, kit['entries']):
        part = count.setdefault(KINDS[e['kind']][3], {})
        part[s] = part.get(s, 0) + 1
    lines = happened + ['ON THE SERVER NOW: ' + '; '.join(
        '%s: %s' % (k, ', '.join('%d %s' % (n, s) for s, n in sorted(v.items()))) for k, v in count.items())]
    say('=== ' + title)
    for l in lines:
        say('  ' + l)
    say('=== What happens next')
    say(nxt)
    tell('## %s\n%s\n\n### What happens next\n%s\n\n<details><summary>every entry of the manifest</summary>\n\n```\n%s\n```\n'
         '</details>\n' % (title, '\n'.join('- ' + l for l in lines), nxt, '\n'.join('%-9s %s' % t for t in table)))
    return rc


NEXT_NOTHING = 'Nothing. This run only looked.'
AGAIN = 'start a NEW run of this workflow with the same inputs (it goes on where this one ended; "Re-run jobs" is refused)'
NEXT_CLEAN = 'Owner: nothing to do yet. Lead: the server is as it was before this run. Read the reason above, then %s.' % AGAIN
NEXT_UNSURE = ('Owner: do NOT start the server yet. Lead: %s. If it fails again, run mode=undo; it takes away what is there.' % AGAIN)
CUT_OFF = ('Writing to the server has begun. The result follows below. If NO result follows (the run was cancelled or timed out), '
           'the kit is on the server in part. ' + NEXT_UNSURE)


def about_to_write(kit):
    """Before the first write, once: a run that is cut off still tells what to do."""
    if not kit.get('writing'):
        kit['writing'] = True
        say('=== ' + CUT_OFF)
        tell(CUT_OFF + '\n')


def next_after_upload(kit):
    """The proof that the game took everything: its own log lines, as the lab servers of 2026-12-24 wrote them."""
    see = ['`Registered structure pack: %s`' % kit['style']['name']] if kit['style'] else []
    see += ['`Found new data pack file/%s, loading it automatically` (only at the first start with a new name)' % os.path.basename(d)
            for d in kit['packs']]
    see += ['`Loaded script server_scripts:%s` and `KubeJS server scripts ... with 0 errors`' % os.path.basename(e['destination'])
            for e in kit['entries'] if e['kind'] == 'script']
    starts = ['`%s`' % f['start'] for f in kit['packs'].values() if f['start']]
    return ('1. Owner: start the server in the G-Portal panel and wait until you can join. Do not type any command yet.\n'
            '2. Lead: read the log (workflow "Server log (safe read)"). It must show %s. It must not show `Failed to load` or '
            '`Couldn\'t load` with a name from the kit. Then tell the owner.\n'
            '3. Owner: only after that the commands the lead names%s.' % (
                ', '.join(see + ['`Done (`']), ' (the kit has %s)' % ', '.join(starts) if starts else ''))


# ---------------------------------------------------------------- the three modes
def do_check(kit, st):
    against, around = doubts(kit, st), also_there(kit, st)
    on = [s for s, _ in rows(kit, st)]
    happened = ['Only looked. Nothing was changed.', 'manifest sha256 %s, %d entries' % (kit['sha256'], len(on)), st['level'][1],
                st['log']]
    happened += ['also there: ' + a for a in around]
    if st['mark'] == 'this' and all(s in ('same', 'set') for s in on):
        happened.append(MARK_STAYS)
    elif st['mark'] in ('this', 'other'):
        happened.append('an upload of %s manifest was begun and is NOT finished (%s)' % (st['mark'], MARK))
    left_over = [p + SAFE for p, g in st['edits'].items() if g and g['copy'] is not None]
    if left_over:
        happened.append('a run that was cut off left %s: the next upload or undo uses it and removes it' % few(left_over))
    for a in against:
        F.gha('error', 'would stop an upload: %s' % a)
    happened += ['WOULD STOP AN UPLOAD: ' + a for a in against]
    if against:
        return finish(kit, st, 'Check: an upload would be refused', happened, 'Lead: clear the point(s) above, then check again.', 1)
    if all(s in ('same', 'set') for s in on):
        return finish(kit, st, 'Check: the whole kit is on the server, identical', happened, NEXT_NOTHING, 0)
    if all(s in ('missing', 'as before') for s in on):
        return finish(kit, st, 'Check: nothing of the kit is on the server, and it could go up', happened, NEXT_NOTHING, 0)
    return finish(kit, st, 'Check: a part of the kit is on the server; an upload would complete it', happened, NEXT_NOTHING, 0)


def stopped(kit, st, against):
    for a in against:
        F.gha('error', 'nothing was changed: %s' % a)
    return finish(kit, st, '%s refused, nothing was changed' % kit['mode'].capitalize(), against, NEXT_CLEAN, 1)


def begun(kit, st):
    """The first lines of the report of a run that writes: which kit, and whether the server's log agrees that it is stopped."""
    text = st['log']
    if not st['stopped']:
        text = ('STOPPED was typed, but %s. If the server is running, stop it and start it again after this run: only a start '
                'reads the files' % text)
        F.gha('warning', text)
    return ['manifest sha256 ' + kit['sha256'], text]


def keep(kit, st):
    """Save the server files that are about to be replaced or deleted; the workflow keeps them as an artifact. A script could hold
    a password: of it only size and sha256 are told. Returns sentences, or None when a file cannot be read."""
    out, going = [], {e['destination']: e['kind'] for e in kit['entries'] if st['files'].get(e['destination']) in (
        'different', 'cut off')}
    got = read_many(dict.fromkeys(st['strangers']), 'before')
    if any(how != 'ok' for how, _ in got.values()):
        return None
    for d, kind in {**going, **dict.fromkeys(st['strangers'], 'stranger')}.items():
        local = os.path.join(COPY, 'before', d)
        if kind != 'script':
            os.makedirs(os.path.dirname(os.path.join(KEPT, d)), exist_ok=True)
            shutil.copyfile(local, os.path.join(KEPT, d))
        out.append('%s %s (it had %d bytes, sha256 %s)%s' % (
            d, 'is not part of the kit and goes' if kind == 'stranger' else 'is replaced', os.path.getsize(local), X.sha256(local),
            '' if kind == 'script' else '; a copy is in the artifact of this run'))
    return out


def change_values(kit, st, path, to, work):
    """Bring the values of the kit into one existing file. (did it work, a sentence)."""
    items, got = by_file(kit)[path], st['edits'][path]
    after = changed(got['base'], items, to)
    if got['raw'] == after:
        if got['copy'] is not None:
            about_to_write(kit)
            drop(path + SAFE, work)
        return True, '%s: nothing to change, the values are right already' % path
    about_to_write(kit)
    how = edit(path, got['base'], after, got['copy'], path == PROPS, work)
    if how == 'done':
        got.update(raw=after, base=after, now=[value_in(after, e) for e in items])
        return True, '%s: %s; read back, no other byte is changed%s' % (
            path, ', '.join('%s = %s' % (e['key'], json.dumps(e[to])) for e in items),
            '. A run that was cut off had damaged this file; it is whole again' if got['cut'] else '')
    if how == 'damaged':
        got['now'] = []
        return False, ('%s could neither be written nor put back: it may be DAMAGED. A good copy lies beside it (%s%s), and the next '
                       'run repairs it with that' % (path, path, SAFE))
    return False, '%s could not be changed; it is as it was before' % path


NO_TIME = 'the time of this run was used up; the steps that were not begun yet are missing'
MARK_STAYS = ('%s could not be removed from the server\'s root. That does no harm: everything is in place, the game does not read it, '
              'and the next upload or undo removes it' % MARK)


def mark_text(kit):
    return kit['sha256'] + '\n'


def set_mark(kit, st, work):
    """Before anything else is written: from now on everybody can see that an upload is not finished."""
    if st['mark'] != 'this':
        with open(os.path.join(work, 'mark'), 'w') as f:
            f.write(mark_text(kit))
        if not X.put(os.path.join(work, 'mark'), MARK, os.path.join(work, 'back'), folder=WORLD):
            return False
        st['mark'] = 'this'
    return True


def file_steps(kit):
    """[(name, entries)] in the order of an upload. pack.json goes on its own after the rest of the style pack: without it the game
    does not see the folder, so half a style pack is never used."""
    head = kit['folder'] + '/pack.json' if kit['folder'] else None
    parts = [(KINDS[k][3], [e for e in kit['entries'] if e['kind'] == k and e['destination'] != head]) for k in FILES]
    parts.insert(1, ('pack.json of the style pack', [e for e in kit['entries'] if e['destination'] == head]))
    return [(name, entries) for name, entries in parts if entries]


def do_upload(kit, st, work):
    against = doubts(kit, st)
    kept = [] if against else keep(kit, st)
    if against or kept is None:
        return stopped(kit, st, against or ['a file that would be replaced or deleted could not be read (network)'])
    now, happened, bad = st['files'], begun(kit, st) + kept, ''
    if not all(s in ('same', 'set') for s, _ in rows(kit, st)) or st['strangers']:
        about_to_write(kit)
        if not set_mark(kit, st, work):
            bad = '%s could not be written, so nothing else was' % MARK
        elif st['strangers'] and not delete(st['strangers'], {}):
            bad = 'files in %s that are not part of the kit are not proven gone' % kit['folder']
    for name, entries in [] if bad else file_steps(kit):
        todo = [e['destination'] for e in entries if now[e['destination']] != 'same']
        st['info'] = {d: t for d, t in st['info'].items() if d not in todo}
        if not todo:
            happened.append('%s: %d file(s) were on the server already, identical' % (name, len(entries)))
        elif left() < STEP_S:
            bad = NO_TIME
        elif transfer(entries, now):
            happened.append('%s: %d file(s) uploaded, every one read back and identical' % (name, len(todo)))
        else:
            bad = '%s: %d of %d file(s) could not be proven' % (name, sum(now[d] != 'same' for d in todo), len(todo))
        say('%s: %s' % (name, bad or 'on the server and identical'))
        if bad:
            break
    for path in sorted(by_file(kit), key=lambda p: p == PROPS):                   # server.properties last of all
        if not bad and left() < STEP_S:
            bad = NO_TIME
        if not bad:
            worked, text = change_values(kit, st, path, 'new', work)
            happened, bad = happened + ([text] if worked else []), '' if worked else text
    table = [s for s, _ in rows(kit, st)]
    if bad or not all(s in ('same', 'set') for s in table):
        F.gha('error', 'the upload is NOT complete: %s' % bad)
        return finish(kit, st, 'Upload NOT complete', happened + ['STOPPED: %s' % bad], NEXT_UNSURE, 1)
    happened.append('ALL %d entries of the manifest are on the server and identical, each read back in this run' % len(table))
    if st['mark'] and not drop(MARK, work):                   # everything is proven: this file alone must not keep anybody waiting
        happened.append(MARK_STAYS)
    return finish(kit, st, 'Upload done and verified', happened, next_after_upload(kit), 0)


def do_undo(kit, st, work):
    against = doubts(kit, st)
    if against:
        return stopped(kit, st, against)
    now, happened, stay, bad, groups = st['files'], begun(kit, st), [], '', by_file(kit)
    for path in sorted(groups, key=lambda p: p != PROPS):                         # server.properties first
        got = st['edits'][path]
        if got['why'] or not all(is_value(v, e['new']) or is_value(v, e['old']) for v, e in zip(got['now'], groups[path])):
            stay.append('%s: %s' % (path, got['why'] or 'a value is neither the one from before the kit nor the one of the kit'))
        elif not bad and left() < STEP_S:
            bad = NO_TIME
        elif not bad:
            worked, text = change_values(kit, st, path, 'old', work)
            happened, bad = happened + ([text] if worked else []), '' if worked else text
    for name, entries in reversed(file_steps(kit)):                               # pack.json before the rest of the style pack
        other = [e['destination'] for e in entries if now[e['destination']] == 'different']
        todo = [e['destination'] for e in entries if now[e['destination']] in ('same', 'cut off')]
        stay += ['%s: another content than the kit\'s: %s' % (name, few(other))] if other else []
        if bad or not todo:
            continue
        if left() < STEP_S:
            bad = NO_TIME
            continue
        about_to_write(kit)
        if delete(todo, now):
            happened.append('%s: %d file(s) deleted; the server now says that they do not exist' % (name, len(todo)))
        else:
            bad = '%s: %d file(s) are not proven gone' % (name, sum(now[d] != 'missing' for d in todo))
        say('%s: %s' % (name, bad or 'gone'))
    if st['mark'] == 'other':
        stay.append('%s: the upload of another manifest is not finished' % MARK)
    elif not bad and st['mark']:
        about_to_write(kit)
        bad = '' if drop(MARK, work) else '%s is not proven gone' % MARK
    if not bad and st['own']:
        about_to_write(kit)
        rest = remove_empty(st, kit)
        happened.append('folders of the style pack that are still there: %s (without pack.json the game ignores them)' % few(rest)
                        if rest else 'the empty folders of the style pack were removed')
    happened += ['LEFT ALONE: ' + s for s in stay]
    if bad:
        F.gha('error', 'the undo is NOT complete: %s' % bad)
        return finish(kit, st, 'Undo NOT complete', happened + ['STOPPED: %s' % bad], NEXT_UNSURE, 1)
    if stay:
        F.gha('error', 'left alone: %s' % '; '.join(stay))
        return finish(kit, st, 'Undo done, but something was left alone', happened,
                      'Lead: look at what was left alone. It is not what this kit has put there.', 1)
    return finish(kit, st, 'Undo done and verified', happened, 'Owner: the server can be started. What commands of the kit have built '
                  'in the world stays: only the backup takes that back. Lead: the first start after this logs `Missing data pack '
                  'file/...` once for each data pack that the server knew; that is expected.', 0)


def remove_empty(st, kit):
    """Remove the folders of the style pack, the deepest first, each only when nothing foreign was in it and the server lists
    nothing in it now: nobody knows what this server does with an `rmdir` of a folder that is not empty. Returns those that are
    still there."""
    for d in sorted(st['own'], key=lambda d: -d.count('/')):
        if not any(s.startswith(d + '/') for s in st['strangers']) and inside(d, 1) == []:
            X.session('rmdir %s\n' % q(d))
    top = inside('blueprints')
    if top is not None and kit['folder'].split('/')[1] not in [n for _, n, _ in top]:
        return []
    return [d for d in st['own'] if inside(d, 1) is not None]


# ---------------------------------------------------------------- command line
def refuse(e):
    say('::error::REFUSED: %s Nothing on the server was touched.' % e)
    tell('## Refused, nothing on the server was touched\n%s\n' % e)
    return 1


def write_manifest(repo='.'):
    """Write manifest.json. Returns the lines to print."""
    entries = expand(json.loads(read(os.path.join(repo, KIT)).decode('utf-8')), repo)
    check_entries(entries, repo)
    with open(os.path.join(repo, MANIFEST), 'w', newline='\n') as f:
        f.write(dump(entries))
    return review(load_kit(repo)) + ['Written. Read the lines above, then commit pack/ and write the sha256 down: the upload asks '
                                     'for it.']


def main(argv):
    sys.stdout, sys.stderr = PublicLog(sys.stdout), PublicLog(sys.stderr)
    if argv not in (['manifest'], ['guard'], ['run']) and (argv[:1] != ['add'] or not set(argv[1:]) - {'--replace'}):
        say(__doc__.split('\n\n')[1])
        return 2
    if argv[0] in ('add', 'manifest'):
        try:
            if argv[0] == 'add':
                return add(argv[1:])
            say('\n'.join(write_manifest()))
            return 0
        except (Refused, OSError, ValueError) as e:
            say('REFUSED: %s Nothing was written.' % e)
            return 1
    try:
        kit = request(os.environ)
        if argv == ['guard']:
            say('\n'.join(review(kit)))
            if kit['mode'] != 'undo':
                say(try_offer(kit) or 'no resource pack is offered')
            say('request OK: mode=%s, %d entries' % (kit['mode'], len(kit['entries'])))
            return 0
    except Refused as e:
        return refuse(e)
    say('request: mode=%s, manifest sha256 %s, %d entries' % (kit['mode'], kit['sha256'], len(kit['entries'])))
    shutil.rmtree(COPY, ignore_errors=True)
    work = tempfile.mkdtemp(prefix='base-kit-', dir=os.environ.get('RUNNER_TEMP') or None)
    try:
        st = look(kit, work)
        return do_check(kit, st) if kit['mode'] == 'check' else (do_upload if kit['mode'] == 'upload' else do_undo)(kit, st, work)
    except Exception:                                         # an error of this program: say so in the summary, not only in the log
        traceback.print_exc()
        say('::error::the program broke off (see above). %s' % (CUT_OFF if kit.get('writing') else 'Nothing was changed.'))
        tell('## The program broke off\n%s\n' % (CUT_OFF if kit.get('writing') else 'Nothing was changed on the server.'))
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
