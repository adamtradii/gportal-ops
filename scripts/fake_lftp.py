#!/usr/bin/env python3
"""Test double for lftp: runs the REAL lftp against a local directory (file:// backend) and injects the
FTP-side failures seen in the 2026-10-27 incident. Used only by the scripts/test_*.py files.
A path that does not exist is answered in the words lftp prints for G-Portal's server ("Access failed: 550 path does not
exists (<path>)", workflow run 51539833280), not in those of a local folder.
  FAKE_STATE   json file with counters
  FAKE_FAIL    {"remote/path": n}  the first n puts of that path fail with a 550 and are skipped
  FAKE_NOWIPE  ["dir", ...]        'rm -rf dir' (and rm of its entries) silently does nothing
  FAKE_GETERR  ["path", ...]       'get path' fails with a network error instead of 550
  FAKE_EXISTS_ERR  1               a put onto an existing remote file fails like 'put -c' did (size increased)
  FAKE_CORRUPT {"remote/path": n}  the first n puts of that path store OTHER bytes of the same size and time, with no error
  FAKE_SAY     {"path": "text"}    'get path' fails and lftp prints "get: text"
  FAKE_LOGIN_FROM n                from the n-th session on every command is refused like a login: "530 User not found"
  FAKE_NORM    ["path", ...]       a plain 'rm path' (or 'rm -f path') is accepted but the file stays
  FAKE_LOG     file                every script received is appended to it, so a test can read what was sent
"""
import json, os, re, shlex, subprocess, sys

root = sys.argv[-1]
base = root[len('file://'):]
fail = json.loads(os.environ.get('FAKE_FAIL', '{}'))
nowipe = json.loads(os.environ.get('FAKE_NOWIPE', '[]'))
geterr = json.loads(os.environ.get('FAKE_GETERR', '[]'))
corrupt = json.loads(os.environ.get('FAKE_CORRUPT', '{}'))
norm = json.loads(os.environ.get('FAKE_NORM', '[]'))
answers = json.loads(os.environ.get('FAKE_SAY', '{}'))
state_p = os.environ.get('FAKE_STATE', os.path.join(base, '..', 'fake_state.json'))
state = json.load(open(state_p)) if os.path.exists(state_p) else {}
script = sys.stdin.read()
if os.environ.get('FAKE_LOG'):
    with open(os.environ['FAKE_LOG'], 'a') as f:
        f.write(script + '--- end of session\n')


state['sessions'] = state.get('sessions', 0) + 1
if os.environ.get('FAKE_LOGIN_FROM') and state['sessions'] >= int(os.environ['FAKE_LOGIN_FROM']):
    for cmd in [l.split()[0] for l in script.splitlines() if l.strip()]:
        if cmd in ('get', 'put', 'rm', 'cd', 'ls', 'cls'):
            sys.stderr.write('%s: Login failed: 530 User not found\n' % cmd)
    json.dump(state, open(state_p, 'w'))
    sys.exit(1)


def q(s):
    return '"%s"' % s.replace('\\', '\\\\').replace('"', '\\"')


def server_words(text):
    """The local folder's "No such file" -> what lftp prints when G-Portal's server answers that a path does not exist."""
    return re.sub(r'(?m)^(\w+: Access failed: )(?:%s/?)?(.*): No such file or directory$' % re.escape(base),
                  r'\g<1>550 path does not exists (\2)', text)


msgs, keep, last_injected, temp = [], [], False, []
for line in script.splitlines():
    if not line.strip():
        continue
    w = shlex.split(line)
    cmd, injected = w[0], False
    if cmd == 'put':
        local, rel = w[1], w[w.index('-o') + 1]
        if os.environ.get('FAKE_EXISTS_ERR') and os.path.exists(os.path.join(base, rel)) and '-c' in w:
            msgs.append('put: %s: file size increased during transfer' % local); injected = True
        elif state.get(rel, 0) < fail.get(rel, 0):
            state[rel] = state.get(rel, 0) + 1
            msgs.append('put: Access failed: 550 Permission denied (%s)' % rel); injected = True
        elif state.get('corrupt:' + rel, 0) < corrupt.get(rel, 0):
            state['corrupt:' + rel] = state.get('corrupt:' + rel, 0) + 1
            bad = local + '.fake-corrupt'
            with open(local, 'rb') as f:
                data = f.read()
            with open(bad, 'wb') as f:
                f.write(bytes(b ^ 0x55 for b in data))
            os.utime(bad, ns=(os.stat(local).st_atime_ns, os.stat(local).st_mtime_ns))
            temp.append(bad)
            line = 'put %s -o %s' % (q(bad), q(rel))
    elif cmd == 'rm' and any(x.startswith('-') and 'r' in x for x in w[1:]):
        tgt = [x for x in w[1:] if not x.startswith('-')][0]
        if tgt.split('/')[0] in nowipe:
            injected = False
            continue
    elif cmd == 'rm' and any(x in norm for x in w[1:] if not x.startswith('-')):
        continue
    elif cmd == 'get':
        rem = w[1]
        if rem in geterr:
            msgs.append('get: Fatal error: Max-retries exceeded'); injected = True
        elif rem in answers:
            msgs.append('get: ' + answers[rem]); injected = True
    if cmd not in ('bye', 'exit'):          # real lftp: 'bye' ends with the status of the command before it
        last_injected = injected
    if not injected:
        keep.append(line)
p = subprocess.run(['lftp', root], input='\n'.join(keep) + '\n', capture_output=True, text=True)
for t in temp:
    os.remove(t)
sys.stdout.write(p.stdout)
sys.stderr.write(server_words(p.stderr) + '\n'.join(msgs) + ('\n' if msgs else ''))
json.dump(state, open(state_p, 'w'))
sys.exit(1 if last_injected else p.returncode)
