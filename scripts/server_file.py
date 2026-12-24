#!/usr/bin/env python3
"""The "Server file toolbox" (.github/workflows/server-file.yml): read, append to, replace or delete ONE file of the
G-Portal server.   Environment: ACTION FPATH CONTENT, GITHUB_RUN_ATTEMPT (set by GitHub), and those of ftp_exact.py.
  server_file.py --check   look at the request only: no server contact, no secrets needed
  server_file.py           check again, then do it

  get     print the file. Network addresses are hidden, and so is what follows a key such as password, secret or token.
  append  CONTENT holds line(s) ("\\n" = new line): a key=value line replaces every line with that key, any other line is
          added once. All other bytes of the file stay as they are, whatever their encoding.
  put     the file becomes exactly CONTENT.          delete  the file goes, and the server must say that it is gone.
append and put are read back and compared; when that fails the earlier file is put back.

This repository is public: any signed-in GitHub account can read the job log, and GitHub prints the typed inputs into it.
So server.properties, into which the panel writes the RCON password, is never printed: only append works for it. And a line
that sets a password is refused, for any file; the text of the refusal says that the typed value is already out.
Tests: python3 scripts/test_server_file.py
"""
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import server_log as L  # noqa: E402  hides network addresses

ACTIONS = ('get', 'append', 'put', 'delete')
SENSITIVE = 'server.properties'
SECRET_KEY = r'(?:password|passwd|secret|token|webhook[a-z_-]*|api[-_ ]?key)["\']?\s*[=:]'


def sensitive(path):
    """Is this server.properties, or a copy of it, however it is spelled?"""
    return SENSITIVE in re.sub(r'[^a-z0-9.]', '', path.lower())


def lines_of(content):
    """CONTENT as typed -> text: \\n is a new line, \\t a tab, \\\\ a back-slash; anything else stays."""
    return re.sub(r'\\([nt\\])', lambda m: {'n': '\n', 't': '\t', '\\': '\\'}[m.group(1)], content)


def refusal(action, path, content, attempt=''):
    """Why this request is not carried out, or None. Decided before any contact with the server."""
    if action not in ACTIONS:
        return 'the action must be one of %s (got %r)' % (', '.join(ACTIONS), action)
    if (not path or path.startswith('/') or '..' in path or path.endswith(('/', '/.')) or
            re.search(r'["*?\\\x00-\x1f\x7f]', path)):
        return ('the path must be relative to the server root and name one file, without "..", quotes, back-slashes, '
                'wildcards or line breaks, and without a slash at its end (got %r)' % path)
    if action != 'get' and (attempt or '1').strip() != '1':
        return 'this is a re-run of an old run, and it would change the server again: start a new run'
    if sensitive(path) and action != 'append':
        return ('%s is refused for %s: it holds the RCON password, and without it the game loads another world. To read '
                "settings run the workflow 'Server settings (safe read)'; to set one use append" % (action, path))
    if action in ('append', 'put') and re.search('(?i)' + SECRET_KEY + r'\s*["\']?[^\s"\',}]', lines_of(content)):
        return ('the content sets a password or a token. This job log is public and GitHub has already printed what you '
                'typed: treat that value as published and use another one, set in the G-Portal panel')
    return None


def hide(text):
    """The text of a file, ready for a public job log."""
    return L.mask(re.sub(r'(?im)^(.*?' + SECRET_KEY + r').*$', r'\1 <hidden>', text.replace('\0', '')))


def set_lines(data, content):
    """bytes of a file + the typed lines -> (new bytes, messages)."""
    lines = data.split(b'\n')
    if lines[-1] == b'':
        lines.pop()                                            # the file ended with a new line (or was empty)
    messages = []
    for text in lines_of(content).split('\n'):
        if not text:
            continue
        new, cut = text.encode('utf-8'), text.find('=')
        same_key = [l for l in lines if cut > 0 and l.startswith(text[:cut + 1].encode('utf-8'))]
        if same_key == [new] or (not same_key and new in lines):
            messages.append('already present: ' + text)
            continue
        lines = [l for l in lines if l not in same_key] + [new]
        messages.append('replaced: %s -> %s' % (text[:cut], text) if same_key else 'appended: ' + text)
    return b''.join(l + b'\n' for l in lines), messages


def run(action, path, content, tmp):
    import ftp_exact as X
    gha, old, new, back = X.F.gha, os.path.join(tmp, 'old'), os.path.join(tmp, 'new'), os.path.join(tmp, 'back')
    if action == 'delete':
        rc, out = X.session('rm %s\n' % X.q(path))
        if rc != 0 and X.says_no_such(out, path):
            gha('error', '%s is not on the server: nothing was deleted (check the spelling)' % path)
            return 1
        if X.get(path, back, 2, limit=240)[0] == 'absent':
            print('deleted %s; the server now answers that it does not exist' % path)
            return 0
        gha('error', '%s: the delete is not confirmed (%s)' % (path, X.tail(out, rc)))
        return 1
    st, out = X.get(path, old, limit=240)
    if st == 'error':
        gha('error', 'could not read %s (network?). Nothing was changed. (%s)' % (path, L.mask(X.tail(out))))
        return 1
    if action == 'get':
        if st == 'absent':
            gha('error', '%s is not on the server' % path)
            return 1
        print('================= %s =================' % path)
        print(hide(L.read(old)))
        return 0
    if st == 'absent':
        if sensitive(path):                                    # never replace it by the typed lines alone
            gha('error', '%s is not on the server. Nothing was changed.' % path)
            return 1
        print('%s is not on the server yet: it will be created' % path)
    before = b''
    if st == 'ok':
        with open(old, 'rb') as f:
            before = f.read()
    if action == 'append':
        after, messages = set_lines(before, content)
        print('\n'.join(messages))
    else:
        after = (lines_of(content) + '\n').encode('utf-8')
    if st == 'ok' and after == before:
        print('%s is as asked already: nothing was sent' % path)
        return 0
    with open(new, 'wb') as f:
        f.write(after)
    if not X.put(new, path, back, remove_first=False):
        undone = st == 'ok' and X.put(old, path, back, remove_first=False)
        gha('error', 'the new %s could not be read back as sent. %s' % (path, 'The earlier file is back in place.' if undone
            else 'The file on the server may be damaged: do NOT start the server, run this again first.'))
        return 1
    print('saved %s; read back: the server copy is what was sent' % path)
    if sensitive(path):
        print('(%s itself is never printed)' % path)
    else:
        print('================= %s (after) =================' % path)
        print('\n'.join(hide(L.read(new)).split('\n')[-21:] if action == 'append' else [hide(L.read(new))]))
    return 0


def main(argv):
    env = os.environ
    action, path, content = env.get('ACTION', '').strip(), env.get('FPATH', '').strip(), env.get('CONTENT', '')
    why = refusal(action, path, content, env.get('GITHUB_RUN_ATTEMPT', ''))
    if why:
        print('::error::REFUSED: %s. Nothing on the server was touched.' % why, flush=True)
        return 1
    if '--check' in argv:
        print('request OK: %s %s' % (action, path))
        return 0
    tmp = tempfile.mkdtemp(prefix='server-file-', dir=env.get('RUNNER_TEMP') or None)
    try:
        return run(action, path, content, tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
