#!/usr/bin/env python3
"""Read, write and delete ONE file by its exact name on the G-Portal server, and never claim more than was proven.
Used by the small tools: datapack_ftp.py, props_keys.py, server_log.py, server_file.py. (The pack updaters use tfg_ftp.py,
whose lftp call, quoting and redaction are shared here.) Tests: python3 scripts/test_ftp_exact.py

  * "Not on the server" is said for ONE answer only, the one this server is known to give for a path that does not exist
    (workflow run 51539833280, 2026-12-24):
        get: Access failed: 550 path does not exists (world4/region/r.40002.40002.mca)
    with exactly the asked path in it. A refused login, a busy server, a time-out or any other wording is an error, and
    nothing may be decided on an error. When `folder` is given, the same session must also be able to open that folder
    AFTER the get, so a server that has stopped answering properly cannot pass for "the file is gone".
  * A file counts as read only when lftp itself went on after the get (`get ... && echo`), not because no error was seen.
  * lftp's exit status only tells about its LAST command, so an upload or a delete is proven by reading, never by status.
  * It always comes back. lftp gives up after 2 tries of 20 s, and a session that still hangs is ended after SESSION_S:
    against a port that accepts the connection and then says nothing, one `cd` kept lftp busy for ten minutes even with
    these limits (measured 2026-12-24). After BUDGET_S no new try is started. So a tool can say what it knows before
    GitHub ends the job.
Environment: HOST PORT FUSER FPASS (secrets), SLEEP (seconds between tries), SESSION_S, BUDGET_S, LFTP_CMD (tests only).
"""
import hashlib
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tfg_ftp as F  # noqa: E402  one definition of the lftp call, its quoting and the redaction of its output

PRELUDE = ('set ftp:ssl-allow yes\nset ftp:use-site-chmod no\nset net:max-retries 2\n'
           'set net:reconnect-interval-base 5\nset net:timeout 20\n')
SESSION_S = float(os.environ.get('SESSION_S') or 90)
BUDGET_S = float(os.environ.get('BUDGET_S') or 600)
STARTED = time.monotonic()
GOT = 'GOT-IT'
NO_SUCH = re.compile(r'(get|cd|rm): Access failed: 550 path does not exists? \((.*)\)')
LIST_RE = re.compile(r'^([-dlbcps])[-rwxsStT]{9}\S*\s+\d+\s+\S+\s+\S+\s+(\d+)\s+[A-Za-z]{3}\s+\d{1,2}\s+'
                     r'(?:\d{1,2}:\d{2}|\d{4})\s+(.+?)\s*$')
say, q = F.say, F.q


def over():
    """True once the time budget of this run is used up: finish what is running, start no further try."""
    return time.monotonic() - STARTED > BUDGET_S


def session(commands, limit=None):
    """One lftp session with short limits. (exit status of the LAST command, output lines)."""
    return F.run_lftp(PRELUDE + commands + 'bye\n', limit or SESSION_S)


def tail(lines, rc=None):
    return ' | '.join(lines[-2:]) or ('rc=%s' % rc if rc is not None else 'no answer')


def says_no_such(lines, path):
    """Did the server itself answer that exactly this path does not exist, and did nothing else go wrong?"""
    if any(F.FATAL.search(l) for l in lines):
        return False
    hits = [m for m in (NO_SUCH.fullmatch(l.strip()) for l in lines) if m]
    return any(m.group(2).strip('/') == path.strip('/') for m in hits)


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def same(a, b):
    """Byte for byte the same file? Always read from disk: filecmp.cmp answers from a cache when name, size and time are
    equal, and lftp gives every read-back of one upload the same name, size and time."""
    return os.path.getsize(a) == os.path.getsize(b) and sha256(a) == sha256(b)


def forget(local):
    if os.path.exists(local):
        os.remove(local)


def get(path, local, tries=3, folder=None, limit=None):
    """Download one file. ('ok' | 'absent' | 'error', lftp's lines); see the rules at the top."""
    out = []
    for i in range(tries):
        forget(local)
        os.makedirs(os.path.dirname(local) or '.', exist_ok=True)
        rc, out = session('get %s -o %s && echo %s\n%s'
                          % (q(path), q(local), GOT, 'cd %s\n' % q(folder) if folder else ''), limit)
        if GOT in out and os.path.exists(local):
            return 'ok', out
        forget(local)
        if says_no_such(out, path) and (rc == 0 or not folder):
            return 'absent', out
        say('get %s: try %d failed (%s)' % (path, i + 1, tail(out, rc)))
        if i + 1 == tries or over():
            break
        F.nap()
    return 'error', out


def put(local, path, back, tries=3, folder=None, remove_first=True):
    """PLAIN put (never `put -c`: that resumes onto an old file), then read the file back into `back` and compare.
    True only when it is identical. remove_first: `rm -f` of the exact name before the put, as the pack updater does."""
    size = os.path.getsize(local)
    for i in range(tries):
        rc, out = session('%sput %s -o %s\n' % ('rm -f %s\n' % q(path) if remove_first else '', q(local), q(path)))
        st, _ = get(path, back, 2, folder)
        if st == 'ok' and same(local, back):
            say('%s: on the server and read back: %d bytes, sha256 %s, identical (try %d)' % (path, size, sha256(back), i + 1))
            return True
        got = ('the file is not on the server' if st == 'absent' else 'the read-back failed' if st != 'ok'
               else '%d bytes came back, %d were sent' % (os.path.getsize(back), size) if os.path.getsize(back) != size
               else 'the size is right but the content differs')
        say('%s: try %d did not verify: %s (lftp: %s)' % (path, i + 1, got, tail(out, rc)))
        if i + 1 == tries or over():
            break
        F.nap()
    return False


def remove(path, scratch, tries=3, folder=None):
    """Delete exactly this file and prove it: 'removed' (the server answers that it does not exist) | 'still-there' |
    'unknown'."""
    last = 'unknown'
    for i in range(tries):
        rc, out = session('rm %s\n' % q(path))
        st, _ = get(path, scratch, 2, folder)
        if st == 'absent':
            say('%s: deleted; the server now answers that it does not exist (try %d)' % (path, i + 1))
            return 'removed'
        last = 'still-there' if st == 'ok' else 'unknown'
        say('%s: try %d: %s (lftp: %s)' % (path, i + 1, 'the file is still there' if st == 'ok'
                                           else 'could not check whether it is gone', tail(out, rc)))
        if i + 1 == tries or over():
            break
        F.nap()
    return last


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


def listing(folder):
    """What is in a folder: (entries, other lines), or None when the server gave no usable answer. Best effort and for
    information only: `cd` + `ls` (LIST), because this server knows no NLST."""
    rc, out = session('set cmd:fail-exit yes\nset cache:enable no\ncd %s\nls\n' % q(folder))
    if rc != 0:
        say('listing of %s failed (%s)' % (folder, tail(out, rc)))
        return None
    return parse_listing(out)
