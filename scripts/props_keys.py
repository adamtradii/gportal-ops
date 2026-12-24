#!/usr/bin/env python3
"""Print a short fixed list of server.properties keys, and nothing else of that file, ever.

Why: the G-Portal panel writes rcon.password (and rcon.port, server-ip, query.port) into server.properties on every
start (CLAUDE.md, "G-Portal facts"), and this repository is public: any signed-in GitHub account can read its job logs.
server-file.yml's `get` prints a whole file, so it refuses this one.

  props_keys.py FILE [KEY ...]      the keys of a local file (default: all of ALLOWED)
  props_keys.py --fetch [KEY ...]   download server.properties over FTP into the runner's temp folder, print the
                                    keys, delete the copy (env HOST PORT FUSER FPASS; keys may also come from env KEYS)

What it guarantees (tests: python3 scripts/test_props_keys.py):
  * A key outside ALLOWED is refused before any file is opened and before any FTP command is sent (exit 2).
  * One line for every asked key: "<key>: <value>" or "<key>: not set".
  * A value is shown only when it is one that key can have: a number, true or false, one of the four difficulties, a
    folder name without white space. For any other value the line only says that it is set. The same goes for a value
    that runs over more than one line of the file (a back-slash at a line's end joins the next line to it).
  * No line that holds the text behind rcon.password, wherever that stands in the file, is ever printed (render()).
  * Nothing else of the file is written anywhere: not to stdout, not to stderr, not into an error text. Errors name
    the problem, never the content.
The file is read the way the game reads it (server jar 1.21.1 / NeoForge 21.1.268,
net.minecraft.server.dedicated.Settings.loadFromFile: java.util.Properties.load on UTF-8, else ISO-8859-1): '#' and
'!' start a comment line; key and value are split at the first '=', ':' or white space; a back-slash escapes the next
character and, at the end of a line, joins the next line; of several equal keys the LAST wins; white space behind a
value is kept (JDK 21: java.util.Properties.load0, loadConvert and LineReader.readLine, read with javap). The game then
reads a number with a space behind it as "not a number" and silently uses its default (Settings.wrapNumberDeserializer
catches the NumberFormatException), so that case is pointed out.
"""
import os
import re
import shutil
import sys
import tempfile

ALLOWED = ('max-tick-time', 'function-permission-level', 'op-permission-level', 'view-distance',
           'simulation-distance', 'spawn-protection', 'level-name', 'difficulty', 'enable-command-block',
           'sync-chunk-writes', 'max-world-size', 'spawn-npcs', 'spawn-animals', 'spawn-monsters')
NUMBER = (re.compile(r'-?[0-9]{1,12}'), 'a number')
SWITCH = (re.compile(r'(?i)true|false'), 'true or false')
LEVEL = (re.compile(r'peaceful|easy|normal|hard|[0-3]'), 'one of the four difficulties')
NAME = (re.compile(r'[A-Za-z0-9_.()+-]{1,64}'), 'a folder name without white space')
SHAPE = {'max-tick-time': NUMBER, 'function-permission-level': NUMBER, 'op-permission-level': NUMBER,
         'view-distance': NUMBER, 'simulation-distance': NUMBER, 'spawn-protection': NUMBER, 'max-world-size': NUMBER,
         'level-name': NAME, 'difficulty': LEVEL, 'enable-command-block': SWITCH, 'sync-chunk-writes': SWITCH,
         'spawn-npcs': SWITCH, 'spawn-animals': SWITCH, 'spawn-monsters': SWITCH}
WS = ' \t\f'                # java.util.Properties' white space
REMOTE = 'server.properties'


class Refused(Exception):
    """A key that may not be printed was asked for. Raised before anything is read."""


# ---------------------------------------------------------------- java.util.Properties.load, ported
def decode(data):
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return data.decode('latin-1')


def _continues(line):
    """True when the natural line ends in an odd number of back-slashes (the line terminator is escaped)."""
    return (len(line) - len(line.rstrip('\\'))) % 2 == 1


def natural_lines(text):
    return re.split(r'\r\n|\r|\n', text)


def logical_lines(text):
    """Natural lines -> [(logical line, did it run over more than one natural line?)]: blank and comment lines dropped,
    continued lines joined."""
    out, natural = [], natural_lines(text)
    i, n = 0, len(natural)
    while i < n:
        line, joined = natural[i].lstrip(WS), False
        i += 1
        if not line or line[0] in '#!':
            continue
        while _continues(line):
            line, joined = line[:-1], True
            if i >= n:
                break
            nxt = natural[i].lstrip(WS)
            i += 1
            if line:
                line += nxt
            elif nxt and nxt[0] not in '#!':       # the line so far was only "\": the next one starts afresh
                line = nxt
            else:
                break
        if line:
            out.append((line, joined))
    return out


def split_line(line):
    """(raw key, raw value) of one logical line, as Properties.load0 splits it."""
    n, k, has_sep, esc = len(line), 0, False, False
    start = n
    while k < n:
        c = line[k]
        if c in '=:' and not esc:
            start, has_sep = k + 1, True
            break
        if c in WS and not esc:
            start = k + 1
            break
        esc = (not esc) if c == '\\' else False
        k += 1
    while start < n:
        c = line[start]
        if c not in WS:
            if not has_sep and c in '=:':
                has_sep = True
            else:
                break
        start += 1
    return line[:k], line[start:]


def unescape(s):
    """Properties.loadConvert: \\uXXXX, \\t \\n \\r \\f, and "\\x" -> "x". ValueError for a broken \\u escape."""
    out, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        i += 1
        if c != '\\':
            out.append(c)
            continue
        if i >= n:
            break
        c = s[i]
        i += 1
        if c == 'u':
            h = s[i:i + 4]
            if not re.fullmatch(r'[0-9a-fA-F]{4}', h):
                raise ValueError('broken unicode escape')
            out.append(chr(int(h, 16)))
            i += 4
        else:
            out.append({'t': '\t', 'r': '\r', 'n': '\n', 'f': '\f'}.get(c, c))
    return ''.join(out)


def entries(text):
    """([(key, value, joined from several lines?)] in file order, number of lines that could not be read)."""
    out, bad = [], 0
    for line, joined in logical_lines(text):
        k, v = split_line(line)
        try:
            out.append((unescape(k), unescape(v), joined))
        except ValueError:
            bad += 1
    return out, bad


# ---------------------------------------------------------------- the filter
def pick_keys(asked):
    """The keys to print: all of ALLOWED when none is asked for. Refused for any other key."""
    asked = [a.strip() for a in asked if a.strip()]
    bad = [a for a in asked if a not in ALLOWED]
    if bad:
        raise Refused('refused: %s. Only these keys can be printed: %s'
                      % (', '.join('%r is not an allowed key' % b for b in bad), ', '.join(ALLOWED)))
    out = []
    for a in asked or ALLOWED:
        if a not in out:
            out.append(a)
    return out


def describe(key, values):
    """The one line for one key. `values` = every (value, joined?) the file gives it, in file order."""
    if not values:
        return '%s: not set' % key
    raw, joined = values[-1]
    value = raw.rstrip(WS)
    shape, what = SHAPE[key]
    if joined:
        return '%s: (set, but not shown: it runs over more than one line of the file)' % key
    if not value:
        text = '(set, but empty)'
    elif not shape.fullmatch(value):
        return '%s: (set, but not shown: it is not %s)' % (key, what)
    else:
        text = value
    notes = []
    if value != raw:
        notes.append('%d white-space character(s) follow it in the file and the game does not remove them'
                     % (len(raw) - len(value)))
    if len(values) > 1:
        notes.append('set %d times in the file, the game uses the last one' % len(values))
    return '%s: %s%s' % (key, text, ' (note: %s)' % '; '.join(notes) if notes else '')


def passwords(text):
    """Whatever stands behind "rcon.password" on any line of the file, as written, also in a comment or a damaged line."""
    out = set()
    for line in natural_lines(text):
        for m in re.finditer(r'(?i)rcon\.password', line):
            out.add(line[m.end():].strip(WS + '=:'))
    return out - {''}


def render(data, keys=None):
    """bytes of a server.properties -> the lines to print. Nothing but the asked keys leaves this function."""
    keys = pick_keys(keys or [])
    text = decode(data)
    found, bad = entries(text)
    secret = passwords(text) | {v.strip() for k, v, _ in found if k.lower() == 'rcon.password' and v.strip()}
    lines = []
    for k in keys:
        line = describe(k, [(v, joined) for kk, v, joined in found if kk == k])
        lines.append('%s: (set, but not shown)' % k if any(s in line for s in secret) else line)     # the last check
    if bad:
        lines.append('note: %d line(s) of the file hold a broken \\u escape and were skipped' % bad)
    return lines


def level_name(data):
    """(the world folder the game loads, the line to print): level-name, or the game's default "world"."""
    values = [v for k, v, _ in entries(decode(data))[0] if k == 'level-name']
    if not values:
        return 'world', 'level-name: not set (the game then loads "world")'
    return values[-1], render(data, ['level-name'])[0]


# ---------------------------------------------------------------- command line
def fetch_and_print(keys):
    """Download server.properties into a private temp folder, print the asked keys, delete the copy."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ftp_exact as X                                  # 'absent' is never mixed up with 'error', and it always ends
    tmp = tempfile.mkdtemp(prefix='server-props-', dir=os.environ.get('RUNNER_TEMP') or None)
    local = os.path.join(tmp, 'server.properties')
    try:
        st, _ = X.get(REMOTE, local)
        if st != 'ok':
            print('::error::%s' % ('server.properties is not on the server' if st == 'absent'
                                   else 'server.properties could not be read (network). Nothing is known; run it again'),
                  flush=True)
            return 1
        with open(local, 'rb') as f:
            lines = render(f.read(), keys)
        print('server.properties, %d asked key(s). Nothing else of that file is printed.' % len(keys), flush=True)
        for l in lines:
            print(l, flush=True)
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        print('the downloaded copy was deleted from the runner' if not os.path.exists(tmp)
              else '::warning::the downloaded copy could not be deleted from the runner', flush=True)


def main(argv):
    if len(argv) < 2 or argv[1] in ('-h', '--help'):
        print('usage: props_keys.py FILE [KEY ...]   |   props_keys.py --fetch [KEY ...]\nkeys: ' + ' '.join(ALLOWED))
        return 2
    fetch = argv[1] == '--fetch'
    asked = argv[2:]
    if fetch and not asked:
        asked = os.environ.get('KEYS', '').replace(',', ' ').split()
    try:
        keys = pick_keys(asked)                            # before any file is opened or any FTP command is sent
    except Refused as e:
        print('::error::%s' % e, flush=True)
        return 2
    if fetch:
        return fetch_and_print(keys)
    try:
        with open(argv[1], 'rb') as f:
            data = f.read()
    except OSError as e:
        print('::error::cannot read the file (%s)' % e.__class__.__name__, flush=True)
        return 1
    for l in render(data, keys):
        print(l)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
