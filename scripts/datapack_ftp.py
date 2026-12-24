#!/usr/bin/env python3
"""FTP half of .github/workflows/grassland-datapack.yml ("World datapack"): look at, add or delete ONE datapack zip in
world4/datapacks on the G-Portal server.

  MODE=check    read-only: what is in the folder (names, sizes) and whether each known zip equals this repo's file
  MODE=upload   put pack/datapacks/<ZIP> there and read it back; only then, if ALSO_REMOVE names an old zip, delete it
  MODE=remove   delete <ZIP> there

How it stays safe (tests: python3 scripts/test_datapack_ftp.py, the real lftp against a throw-away folder):
  * scripts/datapack_guard.py checks the request first. A refused request sends no FTP command at all.
  * No decision rests on a listing. This FTP has no NLST (CLAUDE.md) and a listing can fail. "There" means a `get` of
    the exact name came back. "Not there" means the server itself answered that the path does not exist. A network
    error is neither of the two, and then nothing is changed. The folder listing (`cd` + `ls`, i.e. LIST, as this
    workflow has always done it) is printed for information only.
  * Upload = `rm -f` of the exact name plus a PLAIN `put` (never `put -c`: that resumes onto an old file), then the
    file is read back and compared byte by byte. lftp's exit status only tells about its LAST command, so it is never
    taken as proof. No folder is created: a missing world4/datapacks stops the run.
  * The old zip is deleted only after the new one is on the server and verified. Every `rm` names one of the allowed
    zips inside world4/datapacks and nothing else. A failed upload deletes nothing else and puts the name back as it
    was before the run.
  * Before an upload: no other known pack that stays on the server may define the same function names (two packs
    with a `terra:start` would make "/function terra:start" ambiguous).
  * Before an upload: the server's level-name must be world4, else the zip would land in a world the game does not
    load. server.properties is read into the runner's temp folder and deleted; only its level-name is ever printed
    (that file holds the RCON password).
  * A server file that is deleted or replaced and is not identical to this repo's copy is kept in removed/
    (the workflow saves that folder as an artifact).
Environment: HOST PORT FUSER FPASS (secrets), MODE ZIP CONFIRM EXPECTED_SHA256 ALSO_REMOVE, SLEEP (seconds between
retries), LFTP_CMD (tests only).
"""
import filecmp
import os
import re
import shutil
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import datapack_guard as G  # noqa: E402
import props_keys as P      # noqa: E402  reads server.properties the way the game does, shows one key only
import tfg_ftp as F         # noqa: E402  one definition of lftp call, quoting, redaction, "absent" and "error"

DIR = G.REMOTE_DIR
WORLD = DIR.split('/')[0]   # the world folder this workflow is fixed to
COPY = 'server-copy'        # what the server holds, as downloaded during this run
KEPT = 'removed'            # deleted or replaced server files that this repo does not hold
say, gha = F.say, F.gha
LIST_RE = re.compile(r'^([-dlbcps])[-rwxsStT]{9}\S*\s+\d+\s+\S+\s+\S+\s+(\d+)\s+[A-Za-z]{3}\s+\d{1,2}\s+'
                     r'(?:\d{1,2}:\d{2}|\d{4})\s+(.+?)\s*$')


def remote(name):
    return '%s/%s' % (DIR, name)


def tail(out, rc=None):
    return ' | '.join(out[-2:]) or ('rc=%s' % rc if rc is not None else 'no answer')


# ---------------------------------------------------------------- reading the server
def folder_state():
    """('ok' | 'absent' | 'error', lftp lines): can the server change into world4/datapacks? Nothing is created."""
    out = []
    for i in range(3):
        rc, out = F.run_lftp(F.PRELUDE + 'set cmd:fail-exit yes\ncd %s\nbye\n' % F.q(DIR), 300)
        if rc == 0:
            return 'ok', out
        if any(F.ABSENT.search(l) for l in out):
            return 'absent', out
        say('cd %s: try %d failed (%s)' % (DIR, i + 1, tail(out, rc)))
        if i < 2:
            F.nap()
    return 'error', out


def level_name():
    """('ok', name, line to print) | ('absent' | 'error', None, line): the world folder the game loads, i.e. level-name
    of server.properties (game default "world"). Nothing else of that file is ever shown or kept."""
    tmp = tempfile.mkdtemp(prefix='server-props-', dir=os.environ.get('RUNNER_TEMP') or None)
    try:
        local = os.path.join(tmp, 'server.properties')
        st, _ = F.fetch('server.properties', local)
        if st != 'ok':
            return st, None, 'level-name: %s' % ('server.properties is not on the server' if st == 'absent'
                                                 else 'server.properties could not be read (network)')
        with open(local, 'rb') as f:
            pairs, _ = P.parse(P.decode(f.read()))
        values = [v for k, v in pairs if k == 'level-name']
        if not values:
            return 'ok', 'world', 'level-name: not set (the game then loads "world")'
        return 'ok', values[-1], P.describe('level-name', values)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def parse_listing(lines):
    """Unix-style LIST lines -> ([(kind, name, size)], [lines that are something else]). Pure, unit tested."""
    entries, other = [], []
    for l in lines:
        l = l.strip()
        m = LIST_RE.match(l)
        if not m:
            if l and not re.fullmatch(r'total \d+', l):
                other.append(l)
            continue
        kind, size, name = m.group(1), int(m.group(2)), m.group(3)
        if kind == 'l' and ' -> ' in name:
            name = name.split(' -> ')[0]
        if name not in ('.', '..'):
            entries.append(('dir' if kind == 'd' else 'file', name, size))
    return entries, other


def listing():
    """Best effort, for information: (entries, other lines), or None when the server gave no usable answer."""
    rc, out = F.run_lftp(F.PRELUDE + 'set cmd:fail-exit yes\nset cache:enable no\ncd %s\nls\nbye\n' % F.q(DIR), 300)
    if rc != 0:
        say('listing of %s failed (%s)' % (DIR, tail(out, rc)))
        return None
    return parse_listing(out)


def probe(name, stage, tries=3):
    """What the server holds as world4/datapacks/<name>: present (with a local copy), absent, or unknown."""
    local = os.path.join(COPY, stage, name)
    st, out = F.fetch(remote(name), local, tries)
    if st == 'ok':
        return {'state': 'present', 'size': os.path.getsize(local), 'sha256': G.sha256(local), 'path': local}
    if st == 'absent':
        return {'state': 'absent'}
    return {'state': 'unknown', 'why': tail(out)}


def look(stage, level=None):
    return {'zips': {n: probe(n, stage) for n in G.ALLOWED_ZIPS}, 'listing': listing(), 'level': level}


def repo_file(name):
    p = os.path.join(G.PACK_DIR, name)
    return p if os.path.isfile(p) else None


def same_as_repo(info, name):
    p = repo_file(name)
    return bool(p) and info.get('state') == 'present' and filecmp.cmp(p, info['path'], shallow=False)


def functions_of(path):
    """Function names of a zip on disk; None when it cannot be read as a zip."""
    try:
        with zipfile.ZipFile(path) as z:
            return G.function_ids(z.namelist())
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, ValueError, EOFError):
        return None


def name_list(items, n=4):
    items = list(items)
    return ', '.join(items[:n]) + (' and %d more' % (len(items) - n) if len(items) > n else '')


# ---------------------------------------------------------------- saying what is there
def describe(name, info):
    if info['state'] == 'absent':
        return 'not on the server'
    if info['state'] == 'unknown':
        return 'could not be read (%s): unknown' % (info.get('why') or 'network')
    rel = ('the same file as in this repo' if same_as_repo(info, name)
           else 'NOT the file this repo holds' if repo_file(name) else 'this repo holds no such file')
    return 'on the server, %d bytes, sha256 %s, %s' % (info['size'], info['sha256'], rel)


def state_lines(st):
    lines = ['`%s`: %s' % (n, describe(n, st['zips'][n])) for n in G.ALLOWED_ZIPS]
    if st.get('level'):
        lines.append('the world the game loads (server.properties): %s' % st['level'])
    if st['listing'] is None:
        lines.append('the folder listing could not be read; the lines above come from reading each file by name')
        return lines
    entries, other = st['listing']
    extra = [e for e in entries if e[1] not in G.ALLOWED_ZIPS]
    for kind, name, size in extra:
        lines.append('also in the folder: `%s`%s' % (name, ' (a folder)' if kind == 'dir' else ' (%d bytes)' % size))
    if not extra and not other:
        lines.append('nothing else is in the folder')
    for o in other[:10]:
        lines.append('listing line not understood: %s' % o)
    sizes = {name: size for kind, name, size in entries if kind == 'file'}
    for n in G.ALLOWED_ZIPS:                                   # the listing is only a second opinion; say when it differs
        info = st['zips'][n]
        if info['state'] == 'present' and sizes.get(n, info['size']) != info['size']:
            lines.append('note: the listing gives `%s` %d bytes, the download %d bytes' % (n, sizes[n], info['size']))
        if info['state'] == 'present' and n not in sizes:
            lines.append('note: `%s` was downloaded but the listing does not show it' % n)
        if info['state'] == 'absent' and n in sizes:
            lines.append('note: the listing shows `%s` but the server says it does not exist' % n)
    return lines


def clashes(st):
    """Pairs of known zips on the server that define the same function names."""
    present = [n for n in G.ALLOWED_ZIPS if st['zips'][n]['state'] == 'present']
    out = []
    for i, a in enumerate(present):
        for b in present[i + 1:]:
            fa, fb = functions_of(st['zips'][a]['path']), functions_of(st['zips'][b]['path'])
            shared = sorted(set(fa or ()) & set(fb or ()))
            if shared:
                out.append('`%s` and `%s` both define %d function name(s) (%s): only one of them may stay before a '
                           '/function command is typed' % (a, b, len(shared), name_list(shared)))
    return out


def bullets(lines):
    return '\n'.join('- ' + l for l in lines)


def show(title, st):
    say('=== ' + title)
    for l in state_lines(st) + clashes(st):
        say('  ' + l.replace('`', ''))


def finish(title, happened, st, nxt, rc):
    """Print the outcome, write the step summary in plain words, return the exit code."""
    say('=== ' + title)
    for l in happened:
        say('  ' + l.replace('`', ''))
    show('Now in %s on the server' % DIR, st)
    F.summary('## %s\n%s\n\n### In `%s` on the server now\n%s\n\n### What happens next\n%s\n'
              % (title, bullets(happened), DIR, bullets(state_lines(st) + clashes(st)), nxt))
    say('=== What happens next')
    say(nxt.replace('`', ''))
    return rc


# ---------------------------------------------------------------- changing the server
def keep(info, name, label):
    """Save a server file that is about to be deleted or replaced, unless this repo holds the identical file."""
    if same_as_repo(info, name):
        return ''
    os.makedirs(KEPT, exist_ok=True)
    dst = os.path.join(KEPT, label)
    shutil.copyfile(info['path'], dst)
    say('kept %s (%d bytes, sha256 %s): this repo does not hold that exact file' % (dst, info['size'], info['sha256']))
    return ' A copy of it is in the artifact of this run (`%s`), because this repo does not hold that exact file.' % dst


def put_checked(local, name, tries=3):
    """rm -f the exact name, PLAIN put, read the file back, compare byte by byte. True only when it is identical."""
    size, back = os.path.getsize(local), os.path.join(COPY, 'readback', name)
    for i in range(tries):
        rc, out = F.run_lftp(F.PRELUDE + 'rm -f %s\nput %s -o %s\nbye\n'
                             % (F.q(remote(name)), F.q(local), F.q(remote(name))), 900)
        st, _ = F.fetch(remote(name), back, tries=2)
        if st == 'ok' and os.path.getsize(back) == size and filecmp.cmp(local, back, shallow=False):
            say('%s: on the server and read back: %d bytes, sha256 %s, identical (try %d)'
                % (name, size, G.sha256(back), i + 1))
            return True
        if st == 'absent':
            got = 'the file is not on the server'
        elif st != 'ok':
            got = 'the read-back failed'
        elif os.path.getsize(back) != size:
            got = '%d bytes came back, %d were sent' % (os.path.getsize(back), size)
        else:
            got = 'the size is right but the content differs'
        say('%s: try %d did not verify: %s (lftp: %s)' % (name, i + 1, got, tail(out, rc)))
        if i < tries - 1:
            F.nap()
    return False


def remove_exact(name, tries=3):
    """Delete exactly world4/datapacks/<name> and prove it. The only proof accepted is the server's own
    "does not exist" answer to a get of that name. Returns 'removed' | 'still-there' | 'unknown'."""
    last = 'unknown'
    for i in range(tries):
        rc, out = F.run_lftp(F.PRELUDE + 'rm %s\nbye\n' % F.q(remote(name)), 300)
        st, _ = F.fetch(remote(name), os.path.join(COPY, 'gone-check', name), tries=2)
        if st == 'absent':
            say('%s: deleted; the server now answers that it does not exist (try %d)' % (name, i + 1))
            return 'removed'
        last = 'still-there' if st == 'ok' else 'unknown'
        say('%s: try %d: %s (lftp: %s)' % (name, i + 1, 'the file is still there' if st == 'ok'
                                           else 'could not check whether it is gone', tail(out, rc)))
        if i < tries - 1:
            F.nap()
    return last


NEXT_NOTHING = 'Nothing. This run only looked.'
NEXT_RERUN = ('Owner: nothing to do, and no command in the game yet. Lead: the server is as it was before this run; '
              'run the workflow again (it is safe to repeat).')
NEXT_UNSURE = ('Owner: do NOT start the server yet. Lead: run this workflow with mode=check and read what the folder '
               'holds before anything else.')


def do_check(st, world_problem):
    unknown = [n for n in G.ALLOWED_ZIPS if st['zips'][n]['state'] == 'unknown']
    happened = ['Only looked. Nothing was changed.']
    if unknown:
        gha('error', 'could not read %s (network). The check is not complete; run it again.' % ', '.join(unknown))
        happened.append('Could not read: %s. Run the check again.' % ', '.join('`%s`' % n for n in unknown))
    if world_problem:
        gha('error', world_problem)
        happened.append(world_problem)
    return finish('Check of %s' % DIR, happened, st, NEXT_NOTHING, 1 if unknown or world_problem else 0)


def do_remove(plan, before):
    name = plan['zip']
    cur = before['zips'][name]
    if cur['state'] == 'unknown':
        gha('error', 'could not read whether %s is on the server (network). Nothing was changed.' % name)
        return finish('Remove stopped, nothing was changed', ['Could not read whether `%s` is there.' % name], before,
                      NEXT_RERUN, 1)
    if cur['state'] == 'absent':
        return finish('Nothing to remove', ['`%s` is not on the server. Nothing was changed.' % name], before,
                      'Nothing.', 0)
    note = keep(cur, name, name)
    result = remove_exact(name)
    after = look('after', before['level'])
    if result == 'removed' and after['zips'][name]['state'] == 'absent':
        return finish('Removed %s' % name,
                      ['Deleted `%s` (%d bytes, sha256 %s). The server now answers that it does not exist.%s'
                       % (name, cur['size'], cur['sha256'], note)], after,
                      'Owner: nothing. If the server had loaded this pack, its next start logs '
                      '`Missing data pack file/%s` once; that is expected.' % name, 0)
    why = {'removed': 'the server answered that it is gone, but the last read of the folder does not confirm it',
           'still-there': 'the file is still there', 'unknown': 'its absence could not be proven'}[result]
    gha('error', '%s: the delete is not confirmed (%s).' % (name, why))
    return finish('Remove FAILED', ['The delete of `%s` is not confirmed: %s.' % (name, why)], after, NEXT_UNSURE, 1)


def do_upload(plan, before):
    name, also, zips = plan['zip'], plan['also_remove'], before['zips']
    unknown = [n for n in G.ALLOWED_ZIPS if zips[n]['state'] == 'unknown']
    if unknown:
        gha('error', 'could not read %s on the server (network). Nothing was changed; run it again.'
            % ', '.join(unknown))
        return finish('Upload stopped, nothing was changed',
                      ['Could not read: %s.' % ', '.join('`%s`' % n for n in unknown)], before, NEXT_RERUN, 1)
    # 1. no other pack that stays may define the same function names
    mine, clash = set(plan['functions']), []
    for n in G.ALLOWED_ZIPS:
        if n in (name, also) or zips[n]['state'] != 'present':
            continue
        theirs = functions_of(zips[n]['path'])
        shared = sorted(mine & set(theirs)) if theirs is not None else None
        if shared is None:
            clash.append('`%s` is on the server but cannot be read as a zip, so its function names are unknown' % n)
        elif shared:
            clash.append('`%s` is on the server and defines %d of the same function name(s) (%s)'
                         % (n, len(shared), name_list(shared)))
    if clash:
        gha('error', 'REFUSED: another pack on the server defines the same functions as %s. Nothing was changed.' % name)
        return finish('Upload refused, nothing was changed',
                      clash + ['With both packs in place nobody can say which one a /function command runs.'], before,
                      'Lead: delete the other pack first (choose it in also_remove, or run mode=remove for it), then '
                      'run the upload again.', 1)
    # 2. the new zip
    cur, happened = zips[name], []
    if cur['state'] == 'present' and filecmp.cmp(plan['local'], cur['path'], shallow=False):
        say('%s is already on the server and identical: not uploaded again' % name)
        happened.append('`%s` was already on the server and is identical to the repo file (%d bytes, sha256 %s). '
                        'Not uploaded again.' % (name, plan['size'], plan['sha256']))
        uploaded = True
    else:
        note = keep(cur, name, 'previous-' + name) if cur['state'] == 'present' else ''
        uploaded = put_checked(plan['local'], name)
        if uploaded:
            happened.append('Uploaded `%s` and read it back: %d bytes, sha256 %s, identical to the repo file.%s%s'
                            % (name, plan['size'], plan['sha256'],
                               ' It replaced another file of that name.' if cur['state'] == 'present' else '', note))
    if not uploaded:                                           # put the name back as it was; delete nothing else
        if cur['state'] == 'present':
            undo = ('The file that had that name before the run is back in place.' if put_checked(cur['path'], name)
                    else 'The file that had that name before the run could NOT be put back.')
        else:
            F.run_lftp(F.PRELUDE + 'rm -f %s\nbye\n' % F.q(remote(name)), 300)
            gone = F.fetch(remote(name), os.path.join(COPY, 'gone-check', name), tries=2)[0] == 'absent'
            undo = ('No part of the failed upload is left on the server.' if gone
                    else 'A part of the failed upload may still be on the server.')
        happened = ['The upload of `%s` FAILED: 3 tries, none could be read back identical.' % name, undo,
                    'Nothing else was deleted%s.' % (': `%s` was not touched' % also if also else '')]
        gha('error', 'upload of %s not verified. %s Nothing else was deleted.' % (name, undo))
        after = look('after', before['level'])
        same = after['zips'][name]['state'] == cur['state'] and after['zips'][name].get('sha256') == cur.get('sha256')
        return finish('Upload FAILED', happened, after, NEXT_RERUN if same else NEXT_UNSURE, 1)
    # 3. only now the old zip
    rc = 0
    if also:
        old = zips[also]
        if old['state'] == 'absent':
            happened.append('The old `%s` was not on the server: nothing to delete.' % also)
        else:
            note = keep(old, also, also)
            result = remove_exact(also)
            if result == 'removed':
                happened.append('Deleted the old `%s` (%d bytes). The server now answers that it does not exist.%s'
                                % (also, old['size'], note))
            else:
                rc = 1
                happened.append('The old `%s` could NOT be deleted (%s). The new zip is in place.' % (also, result))
                gha('error', 'the old %s could not be deleted, or its absence could not be proven (%s). The new zip '
                             'is in place.' % (also, result))
    after = look('after', before['level'])
    fin = after['zips'][name]
    if not (fin['state'] == 'present' and fin['sha256'] == plan['sha256']):
        rc = 1
        happened.append('LAST CHECK FAILED: `%s` does not read back as uploaded any more.' % name)
        gha('error', 'last check: %s does not read back as uploaded' % name)
    if also and rc == 0 and after['zips'][also]['state'] != 'absent':
        rc = 1
        happened.append('LAST CHECK FAILED: the old `%s` is not proven gone.' % also)
        gha('error', 'last check: %s is not proven gone' % also)
    if rc:
        return finish('Upload done, but one step FAILED', happened, after, NEXT_UNSURE, 1)
    cmd = G.start_command(plan['functions'])
    nxt = ('1. Owner: start the server in the G-Portal panel and wait until you can join.\n'
           '2. Owner: go to the place the lead named, type `%s` ONCE, and tell the lead what the chat shows.\n'
           '3. Lead: read the server log. A zip name the server has not loaded before shows there as '
           '`Found new data pack file/%s, loading it automatically`%s.'
           % (cmd or 'the start command of this pack', name,
              '; a deleted pack it had loaded shows once as `Missing data pack file/%s`, which is expected' % also
              if also else ''))
    return finish('Upload done and verified', happened, after, nxt, 0)


def main():
    env = os.environ
    try:
        plan = G.validate(env.get('MODE', ''), env.get('ZIP', ''), env.get('CONFIRM', ''),
                          env.get('EXPECTED_SHA256', ''), env.get('ALSO_REMOVE', 'none'))
    except G.Refused as e:
        return G.refuse(e)                                     # before the first FTP command
    for n in plan['notes']:
        say('note: ' + n)
    say('request: mode=%s zip=%s also_remove=%s' % (plan['mode'], plan['zip'], plan['also_remove'] or 'none'))
    shutil.rmtree(COPY, ignore_errors=True)
    fs, out = folder_state()
    if fs != 'ok':
        msg = ('the folder %s does not exist on the server (is the world still called world4?)' % DIR
               if fs == 'absent' else 'the folder %s could not be opened (%s)' % (DIR, tail(out)))
        gha('error', msg + '. Nothing was changed.')
        F.summary('## Stopped, nothing was changed\n%s.\n' % msg)
        return 1
    lst, level, level_line = level_name()
    world_problem = ''
    if lst != 'ok':
        world_problem = ('Could not find out which world the game loads: %s.' % level_line.split(': ', 1)[1])
    elif level != WORLD:
        world_problem = ('The game loads another world than %s (see the level-name line): a zip in %s would never be '
                         'loaded.' % (WORLD, DIR))
    before = look('before', level_line)
    if plan['mode'] == 'check':
        return do_check(before, world_problem)
    show('Before: %s on the server' % DIR, before)
    if plan['mode'] == 'remove':
        return do_remove(plan, before)
    if world_problem:
        gha('error', 'REFUSED: %s Nothing was changed.' % world_problem)
        return finish('Upload refused, nothing was changed', [world_problem], before,
                      NEXT_RERUN if lst == 'error' else
                      'Lead: find out why the game does not load %s (a restore? a change in the panel?) before '
                      'anything is uploaded.' % WORLD, 1)
    return do_upload(plan, before)


if __name__ == '__main__':
    sys.exit(main())
