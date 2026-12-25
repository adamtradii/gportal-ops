#!/usr/bin/env python3
"""Read the game server's log without publishing anybody's network address.

Why: this repository is public, so any signed-in GitHub account can read its job logs, and the server writes the address
of everybody who joins into logs/latest.log: the game in "<name>[/<address>:<port>] logged in", the Sable mod in "UDP
authentication complete with /<address>:<port>" (seen on 2026-12-23/24; switching the game's log-ips off would not stop
the second one).

  server_log.py --fetch   download logs/<LOGFILE> (default latest.log) over FTP into the runner's temp folder, print the
                          report below, delete the copy. LOGFILE may name an older log (2026-12-23-1.log.gz); the names
                          that are there are listed at the end
  server_log.py FILE      the same report for a file on this machine (also a lab console)
  server_log.py --mask    a filter from stdin to stdout that hides addresses and nothing else (server-file.yml,
                          fetch-logs.yml)

The report: from when to when the log runs; the lines the run book asks for, in order (WANTED); how many ERROR lines there
are of which kind, and which kinds came only after the last typed /function command.
A log that starts late proves nothing about what happened before: the game begins a new latest.log at every start and at
midnight, server time (loader-4.0.45.jar, log4j2.xml: OnStartupTriggeringPolicy, TimeBasedTriggeringPolicy, archives
logs/yyyy-MM-dd-<i>.log.gz).
Tests: python3 scripts/test_server_log.py
"""
import gzip
import os
import re
import shutil
import sys
import tempfile

# Every run of four numbers with dots is hidden, so a mod version such as 19.0.0.1 goes too; that is the safe side.
V4 = re.compile(r'(?<![0-9])(?:[0-9]{1,3}\.){3}[0-9]{1,3}(?![0-9])')
# Java prints all eight groups of an IPv6 address, with or without brackets, and a port may follow; five or more groups of
# hex digits in a row are hidden, and so is the "::" short form. A clock time (22:41:01) has only three groups.
GROUP = r'[0-9A-Fa-f]{1,5}'
V6 = re.compile(r'(?<![0-9A-Za-z])(?:(?:%s:){4,}%s|(?:%s(?::%s)*)?::(?:%s(?::%s)*))(?![0-9A-Za-z])' % ((GROUP,) * 6))
HIDDEN = '<address>'
COLOUR = re.compile('\x1b\\[[0-9;]*m')              # a lab console holds colour codes, the log file does not
LOG_RE = re.compile(r'latest\.log|[0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{1,2}\.log\.gz')
PACKS = 'Airbase|Hill|Base|Camp|Great Hall|Works|Garrison|Hilltop|Oil|Fuel|Factory|Power|Turbolift'      # what our packs put before their messages
WANTED = re.compile('|'.join((
    r'resource-pack|resource pack',                      # does the server offer the uniforms (server.properties)
    r'Starting minecraft server version', r'Preparing level "', r'Done \([0-9]',                    # the start
    r'(Found new|Missing) data pack', r'Missing metadata in pack', r'Failed to load (function|datapacks)',
    r"Couldn't (load (tag|function)|read tag list)", r'Not all defined tags', r'Whilst parsing command',
    r'[0-9]+ data pack\(s\)',                                                                        # the pack
    r'Running function', r'Function \S+ returned', r'Failed to execute function', r'Command execution stopped',
    r'Registered structure pack', r'(Missing Mod: .* for Pack|Wrong Pack Format|Error Reading pack)',
    r'Loaded script server_scripts', r'KubeJS server scripts',                                       # the base kit
    r'\[(?:%s)\]' % PACKS, r'Killed [0-9]+ entit', r'No entity was found', r'force loaded chunk',  # the run
    r"Can't keep up!", r'A single server tick took', r'Considering it to be crashed',
    r'(Preparing|saved to:?.*) crash.report', r'Encountered an unexpected exception', r'Exception ticking world',
    r'Stopping (the )?server', r'Saving worlds', r'Saved the game', r'Unable to save the game',
    r'All dimensions are saved', r'(joined|left) the game', r'lost connection')))
LINE = re.compile(r'\[(?P<time>[^\]]*?[0-9]{2}:[0-9]{2}:[0-9]{2}[^\]]*)\] \[[^\]]*/(?P<level>[A-Z]+)\] \[(?P<who>[^\]]*)\]: (?P<text>.*)')
MOST = 400                  # wanted lines printed at most (the first and the last half)


NAMES = (re.compile(r'\]: ([A-Za-z0-9_]{2,16}) (?:joined|left) the game'), re.compile(r'\]: ([A-Za-z0-9_]{2,16})\[[^\]\n]{0,80}\] logged in with entity id'),
         re.compile(r'\]: ([A-Za-z0-9_]{2,16}) lost connection'), re.compile(r'\[([A-Za-z0-9_]{2,16}): '), re.compile(r'\]: <([A-Za-z0-9_]{2,16})> '),
         re.compile(r'\]: (?:\[Not Secure\] )?\[(?!(?:Server|Rcon)\])([A-Za-z0-9_]{2,16})\] \[(?:%s)\]' % PACKS))     # who typed the line of a pack


def mask(text):
    return V6.sub(HIDDEN, V4.sub(HIDDEN, text))


def kind(m):
    """An ERROR line without its numbers, so that repeated ones count as one kind."""
    return re.sub(r'[0-9]+', '#', '%s %s' % (m.group('who').strip('/'), m.group('text')))[:150]


def loops(lines):
    """Blocks that set each other off without end ("Too many chained neighbor updates"): each time the game stands still for seconds.
    The log names the place where it gave up; the places with the most lines come first. And the reason of every packet that failed."""
    spots, when = {}, {}
    for l in lines:
        m = re.search(r'First skipped position: (-?[0-9]+), (-?[0-9]+), (-?[0-9]+)', l)
        if m:
            k = ' '.join(m.groups())
            spots[k] = spots.get(k, 0) + 1
            when.setdefault(k, []).append(l[1:19])
    out = []
    if spots:
        out.append('--- %d time(s) "Too many chained neighbor updates" at %d place(s): times, x y z, first and last time'
                   % (sum(spots.values()), len(spots)))
        out += ['%6d x %s   %s .. %s' % (spots[k], k, when[k][0], when[k][-1]) for k in sorted(spots, key=lambda k: -spots[k])[:30]]
    for i, l in enumerate(lines):
        if 'Failed to handle packet' in l:
            why = [x.strip()[:200] for x in lines[i + 1:i + 40] if re.match(r'\s*(?:Caused by: )?[\w.$]+(?:Exception|Error)\b', x)]
            out.append('--- failed packet %s because of: %s' % (l[1:19], ' <- '.join(why[:3]) or 'not said'))
    return out


def report(text):
    """The text of a server log -> the lines to print, every address hidden."""
    zeros = text.count('\0')
    text = mask(COLOUR.sub('', text.replace('\0', '')))     # first of all, so nothing below can print an address
    for name in sorted({n for q in NAMES for n in q.findall(text)}, key=len, reverse=True):      # this log is public: no player names
        text = re.sub(r'(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])' % re.escape(name), '<player>', text)
    lines = [l.rstrip('\r') for l in text.split('\n')]
    found = [(i, l, LINE.match(l)) for i, l in enumerate(lines)]
    stamped = [(l, m) for _, l, m in found if m]
    if not stamped:
        return ['no log line found in %d line(s)' % len(lines)]
    out = ['log lines from %s to %s (server time), %d lines in the file' % (stamped[0][1].group('time'),
                                                                           stamped[-1][1].group('time'), len(lines))]
    out.append('it begins with a server start' if any('ModLauncher' in l for l, _ in stamped[:20]) else
               'NOTE: it does not begin with a server start. What happened before the first line is in an older log.')
    if zeros:
        out.append('NOTE: the file holds %d zero bytes: a part of it is missing.' % zeros)
    want = [l for _, l, _ in found if WANTED.search(l)]
    out.append('--- %d line(s) of interest' % len(want))
    if len(want) > MOST:
        want = want[:MOST // 2] + ['... %d line(s) left out ...' % (len(want) - MOST)] + want[-(MOST // 2):]
    out += [l[:400] for l in want]
    out += loops(lines)
    typed = max([i for i, l, _ in found if 'Running function' in l] or [-1])
    before, after = {}, {}
    for i, _, m in found:
        if m and m.group('level') in ('ERROR', 'FATAL'):
            d = after if 0 <= typed < i else before
            d[kind(m)] = d.get(kind(m), 0) + 1
    if typed >= 0:
        fresh = sorted((k for k in after if k not in before), key=lambda k: -after[k])
        out.append('--- %d kind(s) of ERROR only after the last "Running function" line' % len(fresh))
        out += ['%6d x %s' % (after[k], k) for k in fresh[:40]]
    total = {k: before.get(k, 0) + after.get(k, 0) for k in set(before) | set(after)}
    out.append('--- %d kind(s) of ERROR in the whole log (numbers written as #)' % len(total))
    out += ['%6d x %s' % (total[k], k) for k in sorted(total, key=lambda k: (-total[k], k))[:15]]
    return out


def read(path):
    with (gzip.open if path.endswith('.gz') else open)(path, 'rb') as f:
        return f.read().decode('utf-8', 'replace')


def fetch(name):
    """Download one log, print its report and the names of the older ones, delete the copy."""
    import ftp_exact as X
    if not LOG_RE.fullmatch(name):
        print('::error::the log must be latest.log or a name such as 2026-12-23-1.log.gz', flush=True)
        return 2
    tmp = tempfile.mkdtemp(prefix='server-log-', dir=os.environ.get('RUNNER_TEMP') or None)
    try:
        local = os.path.join(tmp, name)
        st, _ = X.get('logs/' + name, local, tries=2, limit=240)
        if st == 'ok':
            print('logs/%s, %d bytes' % (name, os.path.getsize(local)))
            print('\n'.join(report(read(local))), flush=True)
        else:
            print('::error::logs/%s %s' % (name, 'is not on the server' if st == 'absent' else
                                          'could not be read (network). Nothing is known; run it again'), flush=True)
        there = X.listing('logs')
        old = sorted((n, size) for k, n, size in there[0] if k == 'file' and LOG_RE.fullmatch(n)) if there else None
        print('--- logs on the server: %s' % ('the folder could not be listed' if old is None else
                                              ', '.join('%s (%d bytes)' % o for o in old[-20:]) or 'none'), flush=True)
        return 0 if st == 'ok' else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if len(argv) != 2 or argv[1] in ('-h', '--help'):
        print(__doc__)
        return 2
    if argv[1] == '--mask':
        for raw in sys.stdin.buffer:
            sys.stdout.write(mask(raw.decode('utf-8', 'replace')))
        return 0
    if argv[1] == '--fetch':
        return fetch((os.environ.get('LOGFILE') or 'latest.log').strip())
    print('\n'.join(report(read(argv[1]))))
    return 0


if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main(sys.argv))
