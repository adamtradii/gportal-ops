#!/usr/bin/env python3
"""FTP half of .github/workflows/tfg-update.yml (everything that touches the G-Portal server).

Why this is a script and not workflow YAML: it can be tested locally (scripts/test_tfg_ftp.py runs it against
a throw-away directory through the real lftp binary), and every step shares one definition of "present",
"absent" and "failed".

Facts this is built around (all read out of the failed runs 40356210574 and 40530320802, 2026-10-26/27):
  * lftp's exit status is the status of the LAST command only. A chunk with five failed puts followed by a
    successful one exits 0, so "chunk done (try 1)" proved nothing. We read lftp's own error lines instead.
  * 'put -c' onto a file that already exists in full ends in "put: <file>: file size increased during
    transfer" (seen for files that were uploaded complete one try earlier). On a smaller remote file it
    RESUMES, i.e. appends the tail of the new file to the old one. We never use 'put -c' on pack files.
  * G-Portal FTP has no NLST. 'get' on a missing path answers "550 path does not exists (<path>)" and that is
    the only existence probe used for decisions. 'cls -1 <dir>' (LIST based) is used where it works and its
    absence is never fatal.
  * A transient failure must never be read as "file absent" (the old code wrote server.properties from an
    empty file when a get failed for network reasons, and treated an unreadable version marker as "none",
    which reinstalls the whole pack).

Environment: HOST PORT FUSER FPASS (secrets), DRY_RUN=true (read-only: print plans, change nothing),
WIPE_WORLD, KEEP_FILES, LATEST (= the pack version string: TFG tag, or '<tag>+cf<n>' for the Crownfall pack), SLEEP (seconds between retries, default 10), LFTP_CMD (JSON argv, tests only).
Subcommands: current | release | save | wipe | upload | fixes | restore | marker
             | stagemanifest | stagecheck | backup | verify | rollback | timeguard   (failsafes, 2026-11-29; see CLAUDE.md "Failsafes")
             | cus2guard   (tfg-update.yml only: refuse while the server holds the CUS2 pack)
Another pack uses the same code through these (unset = exactly the TFG behaviour, see .github/workflows/cus2-install.yml):
WIPE_DIRS (folder names), FIXES (one "file|key=value" a line), MARKER (default .tfg-version), REQUIRE_JAR (regex: a jar the
stage must hold), RERUN (what the failure text tells a person to do), STRICT_WIPE=true (leftovers after the wipe = exit 1).
STAGE (default stage): the tree upload/verify use (rollback-stage for the rollback). PHASE=start|prewipe for timeguard.
"""
import filecmp
import json
import os
import random
import re
import subprocess
import sys
import time
import hashlib
import shutil
import datetime
import urllib.request

DRY = os.environ.get('DRY_RUN', '').strip().lower() == 'true'
SLEEP = float(os.environ.get('SLEEP', '10'))
STAGE = os.environ.get('STAGE', 'stage')
WIPE_DIRS = (os.environ.get('WIPE_DIRS') or 'mods config kubejs defaultconfigs scripts tacz patchouli_books').split()
MARKER = os.environ.get('MARKER') or '.tfg-version'
CUS2_MARKER = '.cus2-version'
REQUIRE_JAR = os.environ.get('REQUIRE_JAR') or r'terrafirmagreg-core.*\.jar'
RERUN = os.environ.get('RERUN') or ('Re-run "TFG auto-update" with force=true (safe to repeat: every file is overwritten by '
                                    'exact name)')
WORLD_NAME = os.environ.get('WORLD_NAME', '').strip()   # the server's level-name when it is not 'world' (cus2-install only)
if WORLD_NAME and not re.fullmatch(r'[A-Za-z0-9_-]+', WORLD_NAME):
    raise SystemExit('WORLD_NAME %r is not a plain folder name; nothing was changed' % WORLD_NAME)
WORLD_DIRS = [WORLD_NAME] if WORLD_NAME else ['world', 'world_nether', 'world_the_end']
# Folders that must never be wiped, whatever a pack's overrides ask for (wipe-extra.txt, written by build_pack.py).
# MineColonies keeps ALL colony data in <world>/minecolonies/ (ldtteam/minecolonies BackUpHelper: LevelResource.ROOT +
# "minecolonies": colonies.dat, <dimension>/colony<N>.dat, backups) i.e. INSIDE the world folder, which only
# wipe_world=true touches. 'minecolonies' is listed anyway in case a level-name ever puts it at the root.
PROTECTED_DIRS = {'logs', 'crash-reports', 'libraries', 'backups', 'minecolonies', 'discordintegration-data'}
PRELUDE = ('set ftp:ssl-allow yes\nset ftp:use-site-chmod no\nset net:max-retries 6\n'
           'set net:reconnect-interval-base 5\nset net:timeout 40\n')
ABSENT = re.compile(r'(?i)does not exist|no such file|not found')
FATAL = re.compile(r'(?i)fatal error|login (failed|incorrect)|max-retries|connection refused|not connected')
CHUNK_BYTES = 120 * 1024 * 1024
CHUNK_FILES = 400          # also cap files per session: shorter sessions, cheaper retries (chunk 0 had 4051 files)
FIXES = [  # (file, "key=value") - the same fixes the workflow has always re-applied, see CLAUDE.md
    ('config/modernfix-mixins.properties', 'mixin.perf.clear_mixin_classinfo=false'),
    # Simple Voice Chat must NOT use its default UDP 24454 (taken on the shared G-Portal host; the bind failure
    # shuts the whole server down ~1 s after load). -1 = share the game port; query must then be OFF.
    ('config/voicechat/voicechat-server.properties', 'port=-1'),
    ('server.properties', 'enable-query=false'),
    ('server.properties', 'enable-rcon=true'),
    # TFC worldgen: must be set before the first boot creates the world. Appended last so it wins.
    ('server.properties', 'level-type=tfc:overworld'),
    # A fresh G-Portal reinstall ships no eula.txt; without it the host never launches Java.
    ('eula.txt', 'eula=true'),
]
if os.environ.get('FIXES'):
    FIXES = [tuple(l.strip().split('|', 1)) for l in os.environ['FIXES'].splitlines() if l.strip()]
    if any(len(f) != 2 or '=' not in f[1] for f in FIXES):
        raise SystemExit('FIXES must hold one "file|key=value" a line')


# ---------------------------------------------------------------- plumbing
def say(msg=''):
    print(msg, flush=True)


def gha(level, msg):
    print('::%s::%s' % (level, msg), flush=True)


def summary(text):
    p = os.environ.get('GITHUB_STEP_SUMMARY')
    if p:
        with open(p, 'a') as f:
            f.write(text + '\n')


def q(s):
    """lftp double-quoted word."""
    return '"%s"' % s.replace('\\', '\\\\').replace('"', '\\"')


def lftp_argv():
    if os.environ.get('LFTP_CMD'):
        return json.loads(os.environ['LFTP_CMD'])
    return ['lftp', '-p', os.environ.get('PORT') or '21', '-u',
            '%s,%s' % (os.environ.get('FUSER', ''), os.environ.get('FPASS', '')), os.environ['HOST']]


def redact(line):
    for s in (os.environ.get('FPASS'), os.environ.get('HOST')):
        if s and len(s) > 3:
            line = line.replace(s, '***')
    return line


def run_lftp(script, timeout=3600):
    """Run one lftp session; returns (exit status, output lines). The status is lftp's: LAST command only."""
    try:
        p = subprocess.run(lftp_argv(), input=script, capture_output=True, text=True,
                           errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, ['lftp: session timed out after %ds' % timeout]
    out = (p.stdout or '') + (p.stderr or '')
    return p.returncode, [redact(l) for l in out.splitlines() if l.strip()]


def nap():
    if SLEEP:
        time.sleep(SLEEP)


def fetch(remote, local, tries=3):
    """Download one file. Returns 'ok' | 'absent' | 'error' (never confuses a network fault with absence)."""
    out = []
    for i in range(tries):
        if os.path.exists(local):
            os.remove(local)
        os.makedirs(os.path.dirname(local) or '.', exist_ok=True)
        rc, out = run_lftp(PRELUDE + 'get %s -o %s\nbye\n' % (q(remote), q(local)), 900)
        if rc == 0 and os.path.exists(local):
            return 'ok', out
        if os.path.exists(local):
            os.remove(local)
        if any(ABSENT.search(l) for l in out):
            return 'absent', out
        say('get %s: try %d failed (%s)' % (remote, i + 1, ' | '.join(out[-2:]) or 'rc=%s' % rc))
        if i < tries - 1:
            nap()
    return 'error', out


def listing(path):
    """Best effort 'cls -1': list of entry names under path, [] when empty or absent, None when it cannot say."""
    rc, out = run_lftp(PRELUDE + 'cls -1 %s\nbye\n' % q(path), 300)
    if rc != 0:
        return [] if any(ABSENT.search(l) for l in out) else None
    pre = path.rstrip('/') + '/'
    names = []
    for l in out:
        l = l.strip()
        if l.startswith(pre):
            l = l[len(pre):]
        l = l.rstrip('/')
        if l and l not in ('.', '..'):
            names.append(l)
    return names


def valid_wipe_dir(d):
    """May the updater `rm -rf` this top-level folder name because a pack's overrides brought it? One plain path
    segment; never a world folder, never runtime/log/backup/colony data."""
    if not d or '/' in d or '\\' in d or d in ('.', '..') or d.startswith('.'):
        return False
    l = d.lower()
    return not (l.startswith('world') or l in PROTECTED_DIRS or d in WORLD_DIRS)


def read_extra_wipe(path='wipe-extra.txt'):
    """(dirs, rejected). The pack build writes the extra folders its overrides bring; absent file = none."""
    if not os.path.exists(path):
        return [], []
    names = [l.strip() for l in open(path) if l.strip() and not l.strip().startswith('#')]
    return [n for n in names if valid_wipe_dir(n) and n not in WIPE_DIRS], [n for n in names if not valid_wipe_dir(n)]


def read_keep(path='keep/.saved'):
    if not os.path.exists(path):
        return []
    return [l.rstrip('\n') for l in open(path) if l.strip()]


# ---------------------------------------------------------------- release choice (pure, unit tested)
def pick_release(rels, vmatch=''):
    rels = [r for r in rels if not r.get('draft') and not r.get('prerelease')]
    v = (vmatch or '').strip()
    if v:
        if re.fullmatch(r'v?[0-9]+(\.[0-9]+)+', v):          # a plain version means exactly that tag
            want = v.lstrip('v')
            rels = [r for r in rels if r.get('tag_name', '').lstrip('v') == want]
        else:
            rels = [r for r in rels if re.search(v, r.get('tag_name', ''))]
    if not rels:
        raise SystemExit('no matching TFG release found for version_match=%r' % v)
    r = rels[0]
    zips = [a for a in r.get('assets', []) if re.search(r'(?i)server', a['name']) and a['name'].endswith('.zip')]
    zips.sort(key=lambda a: 'serverpack' not in a['name'].lower())
    if not zips:
        raise SystemExit('release %s has no server zip; assets: %s'
                         % (r['tag_name'], ', '.join(a['name'] for a in r.get('assets', []))))
    return r, zips[0]


def pick_client_asset(r):
    """TFG's CurseForge-app import zip (TerraFirmaGreg-Modern-<ver>-curseforge.zip), or None."""
    zips = [a for a in r.get('assets', []) if re.search(r'(?i)curseforge', a['name']) and a['name'].endswith('.zip')]
    return zips[0] if zips else None


def cmd_release():
    h = {'Authorization': 'Bearer ' + os.environ['GH_TOKEN'], 'Accept': 'application/vnd.github+json',
         'User-Agent': 'tfg-auto-update'}
    url = 'https://api.github.com/repos/TerraFirmaGreg-Team/Modpack-Modern/releases?per_page=100'
    rels = None
    for i in range(4):
        try:
            rels = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=60))
            break
        except Exception as e:  # rate limit, 5xx, DNS: retry, then fail BEFORE anything destructive
            say('release lookup try %d failed: %s' % (i + 1, e))
            time.sleep(5 * (i + 1) if SLEEP else 0)
    if rels is None:
        raise SystemExit('could not read the TFG release list; nothing was changed')
    try:
        r, asset = pick_release(rels, os.environ.get('VMATCH', ''))
    except SystemExit as e:
        say('available tags: ' + ', '.join(x.get('tag_name', '?') for x in rels[:20]))
        raise e
    open('latest.txt', 'w').write(r['tag_name'])
    open('tfg_tag.txt', 'w').write(r['tag_name'])          # build_pack.py 'version' turns this into the pack version
    open('asset_url.txt', 'w').write(asset['browser_download_url'])
    if asset.get('size'):                                   # build_pack.py refuses a serverpack download of another size
        open('asset_size.txt', 'w').write(str(asset['size']))
    open('release_url.txt', 'w').write(r['html_url'])
    client = pick_client_asset(r)
    if client:
        open('client_asset_url.txt', 'w').write(client['browser_download_url'])
    say('latest release: %s %s' % (r['tag_name'], asset['name']))
    return 0


def cmd_current():
    st, out = fetch(MARKER, 'current.txt')
    if st == 'error':
        gha('error', 'cannot read %s (network, not "missing"): %s. Nothing was changed; '
                     're-run later. NOT treating this as "no version" because that would reinstall the pack.'
            % (MARKER, ' | '.join(out[-2:])))
        return 3
    cur = open('current.txt').read().strip() if st == 'ok' else 'none'
    open('current.txt', 'w').write(cur or 'none')
    say('current version marker: %s' % (cur or 'none'))
    return 0


# ---------------------------------------------------------------- save
def valid_keep(p):
    return bool(p) and not p.startswith('/') and '..' not in p.split('/') and not p.startswith('#')


def cmd_save():
    os.makedirs('keep', exist_ok=True)
    extra = []
    st, out = fetch('.keep-files', 'keep/.list')
    if st == 'error':
        gha('error', 'cannot read the server\'s .keep-files (network). Nothing was deleted; re-run.')
        return 1
    if st == 'ok':
        extra = [l.strip() for l in open('keep/.list', errors='replace').read().replace('\r', '').split('\n')
                 if l.strip() and not l.strip().startswith('#')]
    drop = os.environ.get('KEEP_DROP', '').strip()
    names = sorted({p for p in os.environ.get('KEEP_FILES', '').split() + extra
                    if valid_keep(p) and not (drop and re.search(drop, p))})
    saved = []
    for f in names:
        st, out = fetch(f, 'keep/' + f)
        if st == 'ok' and os.path.getsize('keep/' + f) > 0:
            say('saved %s (%d bytes)' % (f, os.path.getsize('keep/' + f)))
            saved.append(f)
        elif st == 'absent':
            gha('warning', '%s is not on the server, nothing to keep' % f)
        else:
            gha('error', 'could not read %s (%s). Nothing was deleted; re-run, the wipe must not start '
                         'without a safe copy.' % (f, st))
            return 1
    open('keep/.saved', 'w').write(''.join(f + '\n' for f in saved))
    say('%d file(s) kept for the put-back' % len(saved))
    return 0


# ---------------------------------------------------------------- wipe
def staged_samples(d, n=3, max_bytes=2 * 1024 * 1024):
    out = []
    for dp, _, fns in os.walk(os.path.join(STAGE, d)):
        for fn in fns:
            fp = os.path.join(dp, fn)
            if os.path.getsize(fp) <= max_bytes:
                out.append((os.path.getsize(fp), os.path.relpath(fp, STAGE).replace(os.sep, '/')))
    return [rel for _, rel in sorted(out)[:n]]


def leftovers(d):
    """Names still on the server under d. Uses the listing when it works, else get-probes of staged files."""
    names = listing(d)
    if names is not None:
        return ['%s/%s' % (d, n) for n in names], 'listing'
    left = []
    for rel in staged_samples(d):
        st, _ = fetch(rel, 'probe.tmp', tries=2)
        if st != 'absent':
            left.append(rel)
    if os.path.exists('probe.tmp'):
        os.remove('probe.tmp')
    return left, 'probe'


def cmd_wipe():
    extra, rejected = read_extra_wipe()
    rejected += [d for d in WIPE_DIRS if not valid_wipe_dir(d)]
    if rejected:                                           # before anything is deleted
        gha('error', 'the wipe list names protected/invalid folder(s): %s. Nothing was deleted.' % ', '.join(rejected))
        return 1
    dirs = WIPE_DIRS + extra + (WORLD_DIRS if os.environ.get('WIPE_WORLD', '').strip().lower() == 'true' else [])
    if extra:
        say('pack overrides add these folders to the wipe: %s' % ', '.join(extra))
    say('%s: rm -rf %s' % ('WOULD DELETE (dry run)' if DRY else 'deleting', ' '.join(dirs)))
    if os.environ.get('WIPE_WORLD', '').strip().lower() == 'true':
        gha('warning', 'wipe_world=true: the world folders are deleted too - that includes MineColonies colonies '
                       '(world/minecolonies/)')
    pending = {d: None for d in dirs}                       # dir -> specific leftovers from the last look
    for rnd in range(1, 4):
        if not pending:
            break
        say('--- wipe pass %d: %s' % (rnd, ' '.join(pending)))
        for d, entries in list(pending.items()):
            if DRY:
                continue
            script = PRELUDE
            if entries:                                      # pass 2+: the dir survived; take its entries one by one
                script += ''.join('rm -rf %s\n' % q(e) for e in entries)
            script += 'rm -rf %s\nbye\n' % q(d)
            t0 = time.time()
            rc, out = run_lftp(script, 3600)
            say('%s: rc=%s %.0fs %s' % (d, rc, time.time() - t0, ' | '.join(out[-3:])))
        nxt = {}
        for d in pending:
            left, how = leftovers(d)
            if left:
                say('%s: %d left over (%s): %s' % (d, len(left), how, ', '.join(left[:8])))
                nxt[d] = left if how == 'listing' else None
            else:
                say('%s: gone (%s)' % (d, how))
        if DRY:
            say('DRY RUN: %d of %d pack folder(s) currently have content on the server: %s' % (
                len(nxt), len(pending), ', '.join(nxt) or 'none'))
            return 0
        pending = nxt
        if pending:
            nap()
    if pending:
        msg = ('wipe left old files in: %s. The upload overwrites every pack file by exact name, so this is not '
               'fatal, but jars that only exist in the OLD pack would stay and can crash the boot (duplicate mods).'
               % ', '.join(pending))
        gha('warning' if not DRY else 'notice', msg)
        summary('- WIPE INCOMPLETE: ' + ', '.join(pending))
        if os.environ.get('STRICT_WIPE', '').strip().lower() == 'true':
            gha('error', 'the wipe must be complete for this pack; nothing was uploaded')
            return 1
    return 0


# ---------------------------------------------------------------- upload
def build_chunks():
    chunks, cur, cur_bytes = [], [], 0
    for dp, dns, fns in os.walk(STAGE):
        dns.sort()
        for fn in sorted(fns):
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, STAGE).replace(os.sep, '/')
            size = os.path.getsize(full)
            if cur and (cur_bytes + size > CHUNK_BYTES or len(cur) >= CHUNK_FILES):
                chunks.append(cur)
                cur, cur_bytes = [], 0
            cur.append((full, rel, size))
            cur_bytes += size
    if cur:
        chunks.append(cur)
    return chunks


def chunk_script(files):
    s, dirs = PRELUDE, set()
    for full, rel, _ in files:
        d = os.path.dirname(rel)
        if d and d not in dirs:
            parts = d.split('/')
            for k in range(1, len(parts) + 1):
                p = '/'.join(parts[:k])
                if p not in dirs:
                    s += 'mkdir -pf %s\n' % q(p)
                    dirs.add(p)
        # Delete by exact name, then a PLAIN put (never 'put -c': it resumes onto a same-named remote file).
        # lftp itself reconnects and continues a transfer that drops inside one put.
        s += 'rm -f %s\nput %s -o %s\n' % (q(rel), q(full), q(rel))
    return s


def parse_failures(out, rc, files):
    """(set of rel paths that failed, True when the whole batch must be redone)."""
    failed, unmapped = set(), False
    for l in out:
        if not (l.startswith('put: ') or FATAL.search(l)):
            continue
        hit = [rel for full, rel, _ in files if (full + ':') in l or ('(%s)' % rel) in l]
        if hit:
            failed.update(hit)
        else:
            unmapped = True
    if rc != 0 and files and files[-1][1] not in failed:
        unmapped = True                                        # the last put failed and said nothing we can map
    return failed, unmapped


def sample_for_verify(chunks):
    pick, small = {}, []
    for ch in chunks:
        fit = [f for f in ch if f[2] <= 8 * 1024 * 1024] or sorted(ch, key=lambda f: f[2])[:1]
        pick[fit[-1][1]] = fit[-1]
        small += [f for f in ch if f[2] <= 1024 * 1024]
    for f in (f for ch in chunks for f in ch if '/' not in f[1]):   # top-level files were the ones never wiped
        pick[f[1]] = f
    rnd = random.Random(len(small))
    for f in rnd.sample(small, min(20, len(small))):
        pick[f[1]] = f
    return list(pick.values())


def cmd_upload():
    chunks = build_chunks()
    os.makedirs('chunks', exist_ok=True)
    for i, ch in enumerate(chunks):
        open('chunks/%04d.lftp' % i, 'w').write(chunk_script(ch))
    total = sum(len(c) for c in chunks)
    say('generated %d chunks, %d files, %d MB' % (len(chunks), total, sum(f[2] for c in chunks for f in c) >> 20))
    if DRY:
        for i, ch in enumerate(chunks):
            lines = chunk_script(ch).splitlines()
            say('--- chunks/%04d.lftp: %d files, %d MB, %d script lines; first lines:' % (i, len(ch), sum(f[2] for f in ch) >> 20, len(lines)))
            for l in lines[:9]:
                say('    ' + l)
            if any(l.startswith('put -c') for l in lines):
                gha('error', 'BUG: put -c in a generated script')
                return 1
        say('--- verify sample would be: ' + ', '.join(f[1] for f in sample_for_verify(chunks))[:600])
        say('DRY RUN: nothing uploaded')
        return 0
    failed = {}
    for i, ch in enumerate(chunks):
        pending, ok = ch, False
        for attempt in (1, 2, 3):
            t0 = time.time()
            rc, out = run_lftp(chunk_script(pending), 3600)
            bad, whole = parse_failures(out, rc, pending)
            say('chunk %04d attempt %d: %d file(s), %.0fs, rc=%s, %s' % (
                i, attempt, len(pending), time.time() - t0, rc, 'OK' if not (bad or whole) else '%d failed%s' % (
                    len(bad), ' + unmapped error' if whole else '')))
            for l in out[:12]:
                say('    ' + l)
            if not bad and not whole:
                ok = True
                break
            if not whole:
                pending = [f for f in pending if f[1] in bad]
            if attempt < 3:
                nap()
        if not ok:
            for f in pending:
                failed[f[1]] = 'chunk %04d failed 3 tries' % i
            gha('error', 'chunk %04d FAILED after 3 tries; failed files (%d): %s' % (
                i, len(pending), ', '.join(f[1] for f in pending[:25])))
            say('continuing with the next chunk so the put-back and fixes can still run')
    # Verify by reading back a sample (no listing exists on this FTP): last file of each chunk, top-level files, 20 small ones.
    say('--- read-back verify')
    for full, rel, size in sample_for_verify(chunks):
        if rel in failed:
            continue
        st, out = fetch(rel, 'verify.tmp', tries=2)
        if st != 'ok' or not filecmp.cmp(full, 'verify.tmp', shallow=False):
            failed[rel] = 'read-back %s' % ('missing' if st == 'absent' else 'unreadable' if st == 'error' else 'differs')
            say('VERIFY FAIL %s: %s' % (rel, failed[rel]))
    if os.path.exists('verify.tmp'):
        os.remove('verify.tmp')
    open('upload-failed.txt', 'w').write(''.join('%s\t%s\n' % kv for kv in sorted(failed.items())))
    if failed:
        gha('error', '%d file(s) did not upload: %s' % (len(failed), ', '.join(sorted(failed)[:25])))
        summary('## UPLOAD INCOMPLETE: %d file(s)\n%s\n\nNext steps: the pack is partly installed. %s, '
                'or put the listed files by hand with server-file.yml. Do not trust a restart until it is green.\n'
                % (len(failed), '\n'.join('- `%s` (%s)' % kv for kv in sorted(failed.items())[:60]), RERUN))
        return 1
    say('upload complete: %d files, sample verified' % total)
    return 0


# ---------------------------------------------------------------- put-back helpers
def put_verified(local, remote, tries=4):
    """rm by exact name, plain put, read back, compare. True when the server copy equals local."""
    for i in range(tries):
        d = os.path.dirname(remote)
        rc, out = run_lftp(PRELUDE + ('mkdir -pf %s\n' % q(d) if d else '') + 'rm -f %s\nput %s -o %s\nbye\n' % (
            q(remote), q(local), q(remote)), 900)
        st, _ = fetch(remote, 'back.tmp', tries=2)
        if st == 'ok' and filecmp.cmp(local, 'back.tmp', shallow=False):
            os.remove('back.tmp')
            return True
        say('%s: try %d did not verify (%s)' % (remote, i + 1, ' | '.join(out[-2:])))
        nap()
    if os.path.exists('back.tmp'):
        os.remove('back.tmp')
    return False


def cmd_fixes():
    bad = 0
    byfile = {}
    for f, line in FIXES:
        byfile.setdefault(f, []).append(line)
    for f, lines in byfile.items():
        st, out = fetch(f, 'fix.tmp')
        if st == 'error':                                    # never write a file we could not read
            gha('error', 'fix skipped, could not read %s (%s)' % (f, ' | '.join(out[-1:])))
            bad += 1
            continue
        text = open('fix.tmp', errors='replace').read() if st == 'ok' else ''
        cur = text.replace('\r\n', '\n').split('\n')
        if cur and cur[-1] == '':
            cur.pop()
        new = list(cur)
        for line in lines:
            if line not in new:
                key = line.split('=', 1)[0] + '='
                new = [l for l in new if not l.startswith(key)] + [line]
        if new == cur and st == 'ok':
            say('%s: already correct (%s)' % (f, ', '.join(lines)))
            continue
        open('fix.tmp', 'w', newline='\n').write('\n'.join(new) + '\n')
        if DRY:
            say('WOULD PATCH %s: %s (file %s)' % (f, ', '.join(lines), 'present' if st == 'ok' else 'missing, would be created'))
            continue
        if put_verified('fix.tmp', f):
            say('PASS patched %s: %s' % (f, ', '.join(lines)))
        else:
            gha('error', '%s could not be patched/verified' % f)
            bad += 1
    if os.path.exists('fix.tmp'):
        os.remove('fix.tmp')
    return 1 if bad else 0


def cmd_restore():
    files = read_keep()
    if not files:
        say('nothing was saved, nothing to put back')
        return 0
    bad = 0
    for f in files:
        if DRY:
            say('WOULD PUT BACK %s (%d bytes)' % (f, os.path.getsize('keep/' + f)))
        elif put_verified('keep/' + f, f, tries=5):
            say('PASS restored %s' % f)
        else:
            gha('error', '%s did not come back intact - the only copy was on this runner. Re-run tfgworkers\' '
                         'deploy-gportal before starting the server.' % f)
            bad += 1
    return 1 if bad else 0


def cmd_marker():
    latest = os.environ['LATEST']
    open('tfg-version.txt', 'w').write(latest)
    if DRY:
        say('WOULD WRITE %s = %s' % (MARKER, latest))
        return 0
    ok = put_verified('tfg-version.txt', MARKER)
    say('marker on the server wanted %r: %s' % (latest, 'verified' if ok else 'NOT written'))
    if not ok:
        gha('error', 'the version marker did not write; the next run would reinstall again')
        return 1
    if MARKER == '.tfg-version' and os.environ.get('REPLACE_CUS2', '').strip().lower() == 'true':
        run_lftp(PRELUDE + 'rm -f %s\nbye\n' % q(CUS2_MARKER), 300)        # TFG replaced CUS2: drop its marker
        if fetch(CUS2_MARKER, 'probe.tmp', tries=2)[0] != 'absent':
            gha('warning', '%s is still on the server; the next update will ask for replace_cus2 again' % CUS2_MARKER)
    summary('## Pack updated to %s' % latest)
    if MARKER != '.tfg-version':
        summary('- Players need the client of exactly this version.')
        return 0
    summary('- Players must install the matching client from %s' % os.environ.get('RELEASE_URL', ''))
    summary('- World untouched (wipe_world was not set). Restart the server in G-Portal to load the update.')
    return 0


def cmd_cus2guard():
    """TFG updater only, before anything is deleted: the server holds Create Ultimate Selection 2 (or a started install of
    it) when .cus2-version is there. TFG would wipe it, so that needs replace_cus2=true. Unreadable = refused."""
    st, out = fetch(CUS2_MARKER, 'cus2.txt')
    if st == 'absent':
        say('no %s on the server: not a CUS2 server' % CUS2_MARKER)
        return 0
    if st == 'error':
        gha('error', 'cannot read %s (network). Nothing was changed; re-run later.' % CUS2_MARKER)
        return 1
    txt = 'the server holds Create Ultimate Selection 2 (%s)' % open('cus2.txt', errors='replace').read().strip()
    if os.environ.get('REPLACE_CUS2', '').strip().lower() == 'true':
        gha('warning', '%s; replace_cus2=true, so TFG will replace it' % txt)
        return 0
    gha('error', '%s. TFG was NOT installed and nothing was changed. To really go back to TFG: switch the G-Portal panel '
                 'to Forge 1.20.1-47.4.13 first, then run this with replace_cus2=true.' % txt)
    summary('## STOPPED: %s. Nothing was changed.' % txt)
    return 1


# ================================================================ FAILSAFES (2026-11-29, owner: "please enable/write failsafes")
# Stage + verify before any delete, backup + automatic rollback, post-install read-back, restart timing guard.
OLD_STAGE = os.environ.get('OLD_STAGE', os.path.join('old', 'stage'))
ROLLBACK_STAGE = 'rollback-stage'
DIFF_MAX_BYTES = int(os.environ.get('DIFF_MAX_MB', '600')) << 20


def sized_listing(path, tries=3):
    """'cls -1 -s --block-size=1 <path>' -> ({name: size} of files, set of sub-folder names); ({}, set()) when the
    folder is absent; None when the server cannot say (after retries). Never guesses."""
    for i in range(tries):
        rc, out = run_lftp(PRELUDE + 'cls -1 -s --block-size=1 %s\nbye\n' % q(path), 300)
        if rc != 0:
            if any(ABSENT.search(l) for l in out):
                return {}, set()
            say('listing %s: try %d failed (%s)' % (path, i + 1, ' | '.join(out[-2:]) or 'rc=%s' % rc))
            if i < tries - 1:
                nap()
            continue
        files, dirs, pre = {}, set(), path.rstrip('/') + '/'
        for l in out:
            m = re.match(r'\s*(\d+)\s+(.+?)\s*$', l)
            if not m:
                continue
            name = m.group(2)
            if name.startswith(pre):
                name = name[len(pre):]
            if name.endswith('/'):
                if name.rstrip('/') not in ('.', '..', ''):
                    dirs.add(name.rstrip('/'))
            elif name not in ('.', '..'):
                files[name] = int(m.group(1))
        return files, dirs
    return None


def local_files(d):
    """{name: size} of the plain files directly in folder d (no sub-folders)."""
    if not os.path.isdir(d):
        return {}
    return {f: os.path.getsize(os.path.join(d, f)) for f in os.listdir(d) if os.path.isfile(os.path.join(d, f))}


def compare_files(server, expected):
    """(missing, wrong size [(name, server, expected)], extra) - pure, unit tested."""
    missing = sorted(n for n in expected if n not in server)
    wrong = sorted((n, server[n], expected[n]) for n in expected if n in server and server[n] != expected[n])
    extra = sorted(n for n in server if n not in expected)
    return missing, wrong, extra


def kept_mods():
    """{name: size} of the saved keep files that live directly in mods/ (the crew jar)."""
    out = {}
    for f in read_keep():
        if f.startswith('mods/') and f.count('/') == 1 and os.path.exists('keep/' + f):
            out[f[5:]] = os.path.getsize('keep/' + f)
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def tree_manifest(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        for fn in fns:
            fp = os.path.join(dp, fn)
            out[os.path.relpath(fp, root).replace(os.sep, '/')] = [os.path.getsize(fp), sha256(fp)]
    return out


def cmd_stagemanifest():
    """Right after the pack build: size + sha256 of every staged file (stage-manifest.json)."""
    m = tree_manifest(STAGE)
    json.dump(m, open('stage-manifest.json', 'w'), indent=0, sort_keys=True)
    say('stage manifest: %d files, %d MB' % (len(m), sum(v[0] for v in m.values()) >> 20))
    return 0


def cmd_stagecheck():
    """Right before the wipe: the staged tree is exactly what was built and verified (nothing lost or changed on the
    runner), it is a real pack (TFG Core jar in mods/, enough files). Fails = nothing on the server is touched."""
    if not os.path.exists('stage-manifest.json'):
        gha('error', 'no stage-manifest.json: the pack was not staged and verified. Nothing was deleted.')
        return 1
    want = json.load(open('stage-manifest.json'))
    have = tree_manifest(STAGE)
    bad = sorted(set(want) ^ set(have)) + sorted(k for k in want if k in have and want[k] != have[k])
    errs = []
    if bad:
        errs.append('staged tree changed since it was verified (%d files): %s' % (len(bad), ', '.join(bad[:10])))
    n_min = int(os.environ.get('MIN_STAGED_FILES', '1000'))
    if len(have) < n_min:
        errs.append('only %d staged files (minimum %d)' % (len(have), n_min))
    if not any(re.fullmatch(REQUIRE_JAR, f, re.I) for f in local_files(os.path.join(STAGE, 'mods'))):
        errs.append('no jar like %s in the staged mods/' % REQUIRE_JAR)
    for e in errs:
        gha('error', e + '. Nothing was deleted.')
    if not errs:
        say('stage check: %d files, sizes + sha256 unchanged since the build' % len(have))
    return 1 if errs else 0


def write_plan(plan):
    json.dump(plan, open('rollback.json', 'w'), indent=1, sort_keys=True)
    say('rollback plan: ' + json.dumps(plan, sort_keys=True))
    summary('### Rollback (backup) plan\n- ready: **%s**%s\n- mods: %s\n- config: %s\n' % (
        'yes' if plan.get('ready') else 'NO', '' if plan.get('ready') else ' (%s)' % plan.get('reason'),
        plan.get('mods', '?'), plan.get('config', '?')))


def cmd_backup():
    """Read-only. Before the wipe: manifest of what the server holds now (backup/manifest-*), a copy of what the
    rebuilt OLD pack (old/stage, scripts/old_pack.py) cannot supply, and rollback-stage/ = the tree that puts the
    server back exactly as it is (mods/ by name + size). Writes rollback.json {ready, reason, ...}. File CONTENTS
    stay on this runner only (configs can hold tokens); only names and sizes are published."""
    os.makedirs('backup', exist_ok=True)
    plan = {'ready': False}
    lst = sized_listing('mods')
    if lst is None:
        plan['reason'] = 'the server mods/ listing could not be read'
        write_plan(plan)
        return 0
    mods, mod_dirs = lst
    with open('backup/manifest-mods.tsv', 'w') as f:
        f.write(''.join('%d\t%s\n' % (v, k) for k, v in sorted(mods.items())))
        f.write(''.join('dir\t%s/\n' % d for d in sorted(mod_dirs)))
    say('server mods/: %d files, %d MB, %d sub-folder(s)' % (len(mods), sum(mods.values()) >> 20, len(mod_dirs)))
    for d in WIPE_DIRS[1:]:                                    # best effort, names and sizes only
        rc, out = run_lftp(PRELUDE + 'find -l %s\nbye\n' % q(d), 600)
        open('backup/manifest-%s.txt' % d, 'w').write('\n'.join(out) + '\n')
    # config/: the server's own copy (mods write and change their configs at run time). Complete = every file the
    # recursive listing names was downloaded with its size; otherwise the rollback uses the old pack's config.
    cfg_ok, cfg_note = False, 'old pack defaults (server copy not taken)'
    want = {}
    for l in open('backup/manifest-config.txt'):
        m = re.match(r'-\S+\s+\S+\s+(\d+)\s+\S+\s+\S+\s+(config/.+?)\s*$', l)
        if m:
            want[m.group(2)] = int(m.group(1))
    if want:
        shutil.rmtree('backup/server-config', ignore_errors=True)
        rc, out = run_lftp(PRELUDE + 'mirror --no-perms --parallel=4 config %s\nbye\n'
                           % q(os.path.abspath('backup/server-config')), 1500)
        got = {}
        for dp, _, fns in os.walk('backup/server-config'):
            for fn in fns:
                fp = os.path.join(dp, fn)
                got['config/' + os.path.relpath(fp, 'backup/server-config').replace(os.sep, '/')] = os.path.getsize(fp)
        miss = [k for k in want if got.get(k) != want[k]]
        if not miss:
            cfg_ok, cfg_note = True, 'server copy (%d files)' % len(got)
        else:
            cfg_note = 'old pack defaults (server copy incomplete: %d of %d files, e.g. %s)' % (
                len(want) - len(miss), len(want), ', '.join(miss[:3]))
    plan['config'] = cfg_note
    if not os.path.isdir(OLD_STAGE):
        why = open('old/why.txt').read().strip() if os.path.exists('old/why.txt') else 'not built'
        plan['reason'] = 'the installed pack could not be rebuilt: ' + why
        write_plan(plan)
        return 0
    keep = kept_mods()
    keep_names = set(keep) | {p[5:] for p in os.environ.get('KEEP_FILES', '').split() if p.startswith('mods/')}
    old = local_files(os.path.join(OLD_STAGE, 'mods'))
    need = {n: v for n, v in mods.items() if n not in keep_names and old.get(n) != v}
    plan['exact_old_pack'] = not need and all(n in mods for n in old)
    if sum(need.values()) > DIFF_MAX_BYTES:
        plan['reason'] = ('the server holds %d MB of mods the rebuilt pack does not have (%s): it is not that pack'
                          % (sum(need.values()) >> 20, ', '.join(sorted(need)[:5])))
        write_plan(plan)
        return 0
    os.makedirs('backup/mods', exist_ok=True)
    for n, v in sorted(need.items()):
        st, out = fetch('mods/' + n, 'backup/mods/' + n)
        if st != 'ok' or os.path.getsize('backup/mods/' + n) != v:
            plan['reason'] = 'could not copy mods/%s from the server (%s)' % (n, st)
            write_plan(plan)
            return 0
        say('copied mods/%s (%d bytes, not in the rebuilt pack)' % (n, v))
    shutil.rmtree(ROLLBACK_STAGE, ignore_errors=True)
    shutil.copytree(OLD_STAGE, ROLLBACK_STAGE)
    rmods = os.path.join(ROLLBACK_STAGE, 'mods')
    for n in local_files(rmods):
        os.remove(os.path.join(rmods, n))
    for n in mods:
        if n in keep_names:
            continue
        shutil.copyfile(os.path.join('backup/mods', n) if n in need else os.path.join(OLD_STAGE, 'mods', n),
                        os.path.join(rmods, n))
    if cfg_ok:
        skip = set(read_keep())
        for dp, _, fns in os.walk('backup/server-config'):
            for fn in fns:
                rel = 'config/' + os.path.relpath(os.path.join(dp, fn), 'backup/server-config').replace(os.sep, '/')
                if rel in skip:
                    continue
                dst = os.path.join(ROLLBACK_STAGE, rel)
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copyfile(os.path.join(dp, fn), dst)
    got = local_files(rmods)
    if any(got.get(n) != v for n, v in mods.items() if n not in keep_names):
        plan['reason'] = 'rollback-stage/mods does not equal the server mods/ listing'
        write_plan(plan)
        return 0
    plan.update(ready=True, reason='', mods='%d jars = the server mods/ now (%d copied from the server, rest from the '
                'rebuilt %s pack)' % (len(got), len(need), open('old/version.txt').read().strip()
                                      if os.path.exists('old/version.txt') else 'old'),
                marker=open('current.txt').read().strip() if os.path.exists('current.txt') else '?')
    write_plan(plan)
    return 0


def cmd_verify():
    """After the install: read the server back. mods/ must hold exactly the staged jars + the kept files (crew jar)
    with their exact sizes; every staged top-level entry of the other pack folders must exist. Extra jars (would
    load twice / old versions) are deleted once and the listing read again. Any mismatch = exit 1 (-> rollback)."""
    expected = local_files(os.path.join(STAGE, 'mods'))
    expected.update(kept_mods())
    errs, lst = [], None
    for attempt in (1, 2):
        lst = sized_listing('mods')
        if lst is None:
            break
        missing, wrong, extra = compare_files(lst[0], expected)
        if not extra or DRY or attempt == 2:
            break
        say('removing %d jar(s) that are not in the pack: %s' % (len(extra), ', '.join(extra[:20])))
        run_lftp(PRELUDE + ''.join('rm -f %s\n' % q('mods/' + n) for n in extra) + 'bye\n', 900)
    if lst is None:
        errs.append('mods/ listing could not be read back')
    else:
        if missing:
            errs.append('%d jar(s) missing: %s' % (len(missing), ', '.join(missing[:20])))
        if wrong:
            errs.append('%d jar(s) with the wrong size: %s' % (len(wrong), ', '.join(
                '%s (server %d, pack %d)' % w for w in wrong[:10])))
        if extra:
            errs.append('%d jar(s) not in the pack: %s' % (len(extra), ', '.join(extra[:20])))
        say('mods/: %d on the server, %d expected (crew jar(s) kept: %s)' % (
            len(lst[0]), len(expected), ', '.join('%s %d bytes' % kv for kv in kept_mods().items()) or 'none'))
    extra_dirs, _ = read_extra_wipe()
    for d in WIPE_DIRS[1:] + extra_dirs:
        top = sorted(os.listdir(os.path.join(STAGE, d))) if os.path.isdir(os.path.join(STAGE, d)) else []
        if not top:
            continue
        names = listing(d)
        if names is None:
            errs.append('%s/ listing could not be read back' % d)
            continue
        gone = [t for t in top if t not in names]
        if gone:
            errs.append('%s/: %d staged entr(y/ies) missing: %s' % (d, len(gone), ', '.join(gone[:10])))
    open('verify-report.txt', 'w').write('\n'.join(errs) + '\n' if errs else 'OK\n')
    if errs:
        for e in errs:
            gha('notice' if DRY else 'error', 'verify (%s): %s' % (STAGE, e))
        summary('### Post-install verify (%s): %s\n%s\n' % (STAGE, 'DRY RUN, server not changed' if DRY else 'FAILED',
                                                            '\n'.join('- ' + e for e in errs)))
        return 0 if DRY else 1
    say('verify (%s): server matches the pack' % STAGE)
    summary('### Post-install verify (%s): OK (mods/ names + sizes, crew jar, folders)' % STAGE)
    return 0


def cmd_rollback():
    """Put the server back to the pack it had (rollback-stage/ from cmd_backup) after a failed install or a failed
    verify: wipe -> upload -> fixes -> put back the kept files -> verify. The version marker was never changed."""
    global STAGE
    plan = json.load(open('rollback.json')) if os.path.exists('rollback.json') else {}
    if not plan.get('ready') or not os.path.isdir(ROLLBACK_STAGE):
        gha('error', 'NO ROLLBACK POSSIBLE (%s). The server holds a partial install.' % plan.get('reason', 'no plan'))
        summary('## ROLLBACK NOT POSSIBLE: %s\nKeep the server STOPPED. Re-run "TFG auto-update" by hand with '
                'force=true (and version_match = the old version) or fix it with the steps above.' % plan.get('reason'))
        return 1
    say('=== ROLLBACK to %s' % plan.get('marker'))
    STAGE = ROLLBACK_STAGE
    steps = [('wipe', cmd_wipe), ('upload', cmd_upload), ('fixes', cmd_fixes), ('restore', cmd_restore),
             ('verify', cmd_verify)]
    res = []
    for name, fn in steps:
        rc = fn()
        res.append('%s=%s' % (name, 'ok' if rc == 0 else 'FAILED'))
        say('rollback %s: %s' % (name, res[-1]))
    ok = all(r.endswith('=ok') for r in res)
    open('rollback-result.txt', 'w').write(('OK ' if ok else 'FAILED ') + ' '.join(res) + '\n')
    summary('## %s: server put back to %s (%s)' % ('ROLLED BACK' if ok else 'ROLLBACK FAILED', plan.get('marker'),
                                                    ', '.join(res)))
    return 0 if ok else 1


# ---------------------------------------------------------------- restart timing guard
TZ_NAME = 'America/Los_Angeles'
RESTART_LOCAL = [(4, 0), (16, 0)]          # the server restarts itself at 4 AM and 4 PM Pacific


def restarts_around(now_utc):
    """Every restart (UTC) from yesterday to the day after tomorrow, Pacific time with DST, sorted."""
    from zoneinfo import ZoneInfo
    tz = ZoneInfo(TZ_NAME)
    local = now_utc.astimezone(tz).date()
    out = []
    for dd in (-1, 0, 1, 2):
        d = local + datetime.timedelta(days=dd)
        for h, m in RESTART_LOCAL:
            out.append(datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=tz).astimezone(datetime.timezone.utc))
    return sorted(out)


def time_guard(now_utc, phase):
    """(ok, text). start: refuse within START_GUARD_MIN (90) before a restart or AFTER_RESTART_MIN (30) after one.
    prewipe: refuse unless PREWIPE_NEED_MIN (120: install + a full rollback) remain before the next restart."""
    before = int(os.environ.get('START_GUARD_MIN', '90'))
    after = int(os.environ.get('AFTER_RESTART_MIN', '30'))
    need = int(os.environ.get('PREWIPE_NEED_MIN', '120'))
    rs = restarts_around(now_utc)
    nxt = min(r for r in rs if r > now_utc)
    prev = max(r for r in rs if r <= now_utc)
    to_next = (nxt - now_utc).total_seconds() / 60
    since = (now_utc - prev).total_seconds() / 60
    txt = 'next server restart %s UTC in %.0f min, last one %.0f min ago' % (nxt.strftime('%Y-%m-%d %H:%M'), to_next, since)
    if since < after:
        return False, txt + ' (server may still be booting; wait %d min after a restart)' % after
    limit = before if phase == 'start' else need
    if to_next < limit:
        return False, txt + ' (%s needs %d min before the next restart)' % (phase, limit)
    return True, txt


def cmd_timeguard():
    phase = os.environ.get('PHASE', 'start')
    now = datetime.datetime.now(datetime.timezone.utc)
    if os.environ.get('NOW_UTC'):                                    # tests
        now = datetime.datetime.fromisoformat(os.environ['NOW_UTC']).replace(tzinfo=datetime.timezone.utc)
    ok, txt = time_guard(now, phase)
    say('time guard (%s): %s -> %s' % (phase, txt, 'ok' if ok else 'REFUSED'))
    if not ok:
        summary('## Time guard (%s): not now. %s. Nothing on the server was touched.' % (phase, txt))
    return 0 if ok else 1


COMMANDS = {'current': cmd_current, 'release': cmd_release, 'save': cmd_save, 'wipe': cmd_wipe,
            'upload': cmd_upload, 'fixes': cmd_fixes, 'restore': cmd_restore, 'marker': cmd_marker,
            'stagemanifest': cmd_stagemanifest, 'stagecheck': cmd_stagecheck, 'backup': cmd_backup,
            'verify': cmd_verify, 'rollback': cmd_rollback, 'timeguard': cmd_timeguard, 'cus2guard': cmd_cus2guard}

if __name__ == '__main__':
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        sys.exit('usage: tfg_ftp.py %s' % '|'.join(COMMANDS))
    if DRY:
        say('*** DRY RUN: read-only. No delete, no put, no rm on the server. ***')
    sys.exit(COMMANDS[sys.argv[1]]())
