#!/usr/bin/env python3
"""The two storage add-on mods for MineColonies on the G-Portal server: are they there, put both there, take both away.
.github/workflows/colony-addons.yml calls it, MODE is check, upload or undo:
  guard   check the request and download both files (no server contact, no FTP secrets)
  run     look at the server; with upload or undo change it

What the mods do, what was tested and what every player has to do: docs/minecolonies/ADDONS.md
  * Exactly the two files in FILES, by name, size and checksum. The newest files of both mods do not load with the MineColonies of this
    server pack. They belong to somebody else, so every run downloads them; they are never kept in this public repo.
  * Both or none: Compatibility does not load without Tweaks. When an upload cannot be finished, both are taken away again.
  * Two settings go with them (OURS). By its own default Tweaks takes the breaks away from everybody who has a job: no free time, and craftsmen
    without an order hop from seat to seat instead of sitting down. The two lines bring back what MineColonies itself does; the game adds all the
    other lines of that file at its first start. Only when no such file is there yet: a file that is there is never changed, only told.
  * An upload is refused when MineColonies or Structurize is another file than the one the two were tested with, and when another version
    of the two lies in mods/.
  * Nobody can join without the same two files on the own PC. So they go up only at a stop the owner made for it (type STOPPED).
  * A pack install (cus2-install.yml) empties mods/. After one, run the upload again BEFORE the first start: a world that is started
    without the two mods loses their blocks, and some of its colonists stop with errors (10 of 151 on a test server).
Every word with the server goes through base_kit.py and ftp_exact.py: short sessions that end, plain put, everything read back, "not
there" only in the server's own words, nothing secret in the public log.   Tests: python3 scripts/test_colony_addons.py"""
import os
import re
import shutil
import sys
import tempfile
import tomllib
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base_kit as K     # noqa: E402  the sessions, the read-back, the public log
import build_cus2 as C   # noqa: E402  download with size and checksum

MODS, JARS = 'mods', 'addon-jars'           # the folder on the server; where the downloaded files lie on the runner
SETTINGS = 'config/minecolonies_tweaks-server.toml'
OURS = b'[jobs]\n\tdisableLeisure = false\n\n\t[jobs.crafing]\n\t\tdecideDelay = 400\n'            # "crafing" is how the mod spells it
CDN = 'https://mediafilez.forgecdn.net/files/%d/%d/%s'     # CurseForge's own download host; 'id' = the number of the file's page there
FILES = [                                   # the first one works without the second, the second needs the first
    {'name': 'MineColonies_Tweaks-1.21.1-3.33.jar', 'id': 8600087, 'size': 793271,
     'sha256': '308947fa84cd555d409e539bfb363644a22199c59b2673c4b96a4a7bf56d4a17',
     'sha512': '2f58628bbb57c8b79ff18587c22f1f3fd443d875f2674f34691b7b325730365984722ab511fbaeed3e10322b4537e9b317eeefa23c58d090aeb8045ab54e9a38'},
    {'name': 'MineColonies_Compatibility-1.21.1-3.60.jar', 'id': 9255068, 'size': 1511130,
     'sha256': '1ca9053f6c8a74b96fdc4b68ea9cc3a012d9f5abd133095b09e47b2503ff6e13',
     'sha512': '145ff1ea8a344fdbc43bad079ee36c7343a8902c50422825a00606292bf8bae75ebbd609103ac4a64a9a1fee1dd8a15d0f895efa820767f8f9e833c5072f628c'}]
TESTED_WITH = {'minecolonies-1.1.1368-1.21.1.jar': 77945293, 'structurize-1.0.832-1.21.1.jar': 1063849}
RELATED = re.compile(r'(?i)minecolonies[^a-z]*(compat|tweaks)')      # any version of the two
NAMES = ' and '.join(f['name'] for f in FILES)
AGAIN = 'start a NEW run of this workflow with the same inputs ("Re-run jobs" is refused)'
CUT_OFF = ('Writing to the server has begun. The result follows below. If NO result follows (the run was cancelled or timed out), one of the two '
           'files may be there in part. Owner: do NOT start the server yet. Lead: %s.' % AGAIN)


def entries():
    return [dict(f, kind='mod', source=JARS + '/' + f['name'], destination=MODS + '/' + f['name']) for f in FILES]


def request(env):
    """The mode of one request. Refused before anything touches the server."""
    mode, attempt = env.get('MODE', '').strip(), (env.get('GITHUB_RUN_ATTEMPT') or '1').strip()
    if mode not in K.MODES:
        raise K.Refused('mode must be one of %s (got %r).' % (', '.join(K.MODES), mode))
    if mode != 'check':
        if env.get('CONFIRM', '').strip() != K.CONFIRM_WORD:
            raise K.Refused('mode=%s changes files on the server. Stop the server in the G-Portal panel, then type %s (capital letters) in '
                            'the confirm box.' % (mode, K.CONFIRM_WORD))
        if attempt != '1':
            raise K.Refused('this is a re-run (attempt %s) of an old run, so nobody has said now that the server is stopped. Start a NEW '
                            'run and type %s again.' % (attempt, K.CONFIRM_WORD))
        if K.near_restart():
            raise K.Refused(K.near_restart())
    return mode


def download():
    """Both files into JARS, size and checksum compared. A file that is there already and right is used."""
    for e in entries():
        try:
            C.download(CDN % (*divmod(e['id'], 1000), e['name']), e['source'], e['size'], e['sha512'])
        except (C.BuildError, OSError) as err:
            raise K.Refused('%s could not be downloaded as the file that was tested: %s.' % (e['name'], err))
        K.say('%s: downloaded, %d bytes, sha256 %s, the tested file' % (e['name'], e['size'], K.X.sha256(e['source'])))


def settings():
    """The settings file as an entry like the two mods."""
    source = os.path.join(JARS, os.path.basename(SETTINGS))
    os.makedirs(JARS, exist_ok=True)
    with open(source, 'wb') as f:
        f.write(OURS)
    return {'kind': 'settings', 'source': source, 'destination': SETTINGS, 'size': len(OURS), 'sha256': K.X.sha256(source)}


def breaks(data):
    """What a settings file that is there says about the breaks, in words. Only these two values are ever told."""
    try:
        jobs = tomllib.loads(data.decode('utf-8'))['jobs']
        free, wait = jobs['disableLeisure'], jobs['crafing']['decideDelay']
    except (ValueError, KeyError, TypeError):
        free = wait = None
    if not isinstance(free, bool) or type(wait) is not int:
        return 'in it the two lines about breaks are not readable'
    return ('colonists take breaks, as in MineColonies itself' if (free, wait) == (False, 400) else
            'colonists do NOT take breaks as in MineColonies itself: disableLeisure = %s (false), decideDelay = %d (400)' % (str(free).lower(), wait))


def look():
    """st['mods'] = [(kind, name, size)] of mods/ on the server or None, st['now'] = {file: same | cut off | missing | unknown}. The version is
    part of the name, so other bytes under one of our two names are a transfer that was cut off. st['set'] = {SETTINGS: the same words, or
    'theirs' for a file that is not ours}, st['breaks'] = what that file says."""
    ours = settings()
    got, now = K.read_many({e['destination']: e['sha256'] for e in entries() + [ours]}, 'look'), {}
    for e in entries() + [ours]:
        how, local = got[e['destination']]
        now[e['destination']] = {'absent': 'missing', 'unknown': 'unknown'}.get(how) or (
            'same' if K.X.sha256(local) == e['sha256'] else 'cut off')
    how, local = got[SETTINGS]
    data = K.read(local) if how == 'ok' else b''
    if now[SETTINGS] == 'cut off' and not OURS.startswith(data):
        now[SETTINGS] = 'theirs'
    return {'mods': K.inside(MODS), 'set': {SETTINGS: now.pop(SETTINGS)}, 'breaks': breaks(data) if data else '', 'now': now}


def to_send(st):
    """The settings file goes first: alone it does nothing, and it is in place whenever the mods are."""
    return ([] if st['set'][SETTINGS] in ('same', 'theirs') else [settings()]) + entries()


def put_there(st):
    """Send what is missing and read it back. True when all is as it should be."""
    now = {**st['now'], **st['set']}
    good = K.transfer(to_send(st), now)
    st['set'][SETTINGS] = now.pop(SETTINGS)
    st['now'].update(now)
    return good


def take_away(st, paths):
    """Delete the mods, and our settings file as long as the game has not made its own out of it. True when all of it is gone."""
    now = {**st['now'], **st['set']}
    good = K.delete(paths + [p for p, s in st['set'].items() if s in ('same', 'cut off')], now)
    st['set'][SETTINGS] = now.pop(SETTINGS)
    st['now'].update(now)
    return good


def doubts(st):
    """Every reason why nothing may be uploaded now."""
    if st['mods'] is None:
        return ['the folder mods/ on the server could not be listed']
    out, sizes, ours = [], {n: s for kind, n, s in st['mods'] if kind == 'file'}, {f['name'] for f in FILES}
    for name, size in TESTED_WITH.items():
        if sizes.get(name) != size:
            like = [n for n in sizes if n.lower().startswith(name.split('-')[0] + '-')]
            out.append('the two mods were tested with %s (%d bytes); in mods/ is %s' % (
                name, size, 'a file of that name with %d bytes' % sizes[name] if name in sizes else K.few(like) or 'none like it'))
    other = sorted(n for _, n, _ in st['mods'] if RELATED.search(n) and n not in ours)
    if other:
        out.append('mods/ holds another version of one of them: %s. Two versions of one mod stop the server at its start' % K.few(other))
    if 'unknown' in [*st['now'].values(), *st['set'].values()]:
        out.append('one of the files could not be read')
    return out


def finish(st, title, lines, nxt, rc):
    """The outcome in plain words, last in the log and in the step summary."""
    lines = lines + ['ON THE SERVER NOW: %s: %s' % (n.split('/')[1], s) for n, s in st['now'].items()]
    if st['breaks']:
        lines.append('The settings file of the Tweaks mod is there already and stays as it is: ' + st['breaks'])
    K.say('=== ' + title)
    for l in lines:
        K.say('  ' + l)
    K.say('=== What happens next')
    K.say(nxt)
    K.tell('## %s\n%s\n\n### What happens next\n%s\n' % (title, '\n'.join('- ' + l for l in lines), nxt))
    return rc


NOTHING = 'Nothing. This run only looked.'
AFTER_UPLOAD = (
    '1. Every player: both files into the mods folder on the own PC, before joining (docs/minecolonies/ADDONS.md). Without them nobody gets in.\n'
    '2. Owner: start the server in the G-Portal panel.\n'
    '3. Lead: read the log (workflow "Server log (safe read)"): `Done (` must be there, and no error that names minecolonies_compatibility or '
    'minecolonies_tweaks.\n'
    '4. A Warehouse that stood before today: once `/minecolonies colony requestsystem-reset <number of the colony>`, then the network also crafts '
    'for the colony.')


def check(st, log):
    against = doubts(st)
    lines = ['Only looked. Nothing was changed.', log]
    if st['mods'] is not None:
        lines.append('mods/ holds %d jar files' % sum(k == 'file' and n.lower().endswith('.jar') for k, n, _ in st['mods']))
    lines += ['WOULD STOP AN UPLOAD: ' + a for a in against]
    states = set(st['now'].values())
    if against:
        return finish(st, 'Check: an upload would be refused', lines, 'Lead: clear the point(s) above, then check again.', 1)
    return finish(st, 'Check: ' + ('both mods are on the server, identical to the tested files' if states == {'same'} else
                                   'none of the two mods is on the server, and they could go up' if states == {'missing'} else
                                   'only a part of the two mods is on the server. Do NOT start it: run upload or undo'), lines, NOTHING,
                  0 if len(states) == 1 and states != {'cut off'} else 1)


def upload(st, log):
    against = doubts(st)
    if against:
        for a in against:
            K.F.gha('error', 'nothing was changed: ' + a)
        return finish(st, 'Upload refused, nothing was changed', against + [log],
                      'Lead: the server is as it was before this run. Read the reason above, then %s.' % AGAIN, 1)
    if set(st['now'].values()) == {'same'} and st['set'][SETTINGS] in ('same', 'theirs'):
        return finish(st, 'Upload: both mods were there already, identical. Nothing was changed', [log], AFTER_UPLOAD, 0)
    K.say('=== ' + CUT_OFF)
    K.tell(CUT_OFF + '\n')
    st['writing'] = True
    if put_there(st):
        return finish(st, 'Upload: both mods are on the server, read back and identical', [log] + (
            [] if st['breaks'] else ['With them went two settings, so that colonists keep their breaks (%s)' % SETTINGS]), AFTER_UPLOAD, 0)
    K.F.gha('error', 'the upload could not be finished; both files are taken away again')
    if take_away(st, list(st['now'])):
        return finish(st, 'Upload FAILED, both files were taken away again', ['mods/ is as it was without the two mods', log],
                      'Owner: the server can be started as before, without the two mods. Lead: %s.' % AGAIN, 1)
    return finish(st, 'Upload FAILED, and a file may be left on the server', [log],
                  'Owner: do NOT start the server yet. Lead: run mode=undo in a NEW run; when that fails too, delete %s in mods/ by hand in the '
                  'G-Portal file browser.' % NAMES, 1)


def undo(st, log):
    if set(st['now'].values()) == {'missing'} and st['set'][SETTINGS] in ('missing', 'theirs'):
        return finish(st, 'Undo: none of the two mods is on the server. Nothing was changed', [log], 'Nothing to do.', 0)
    K.say('=== ' + CUT_OFF)
    K.tell(CUT_OFF + '\n')
    st['writing'] = True
    if take_away(st, [n for n, s in st['now'].items() if s != 'missing']):
        return finish(st, 'Undo: both mods are gone from the server', [log],
                      'Owner: was the world already started with the two mods? Then do NOT start it without them: their blocks are lost and some '
                      'colonists stop with errors within minutes (seen on a test server). Put the backup from before the mods back first, or run '
                      'upload again. '
                      'All players take the two files out again too.', 0)
    return finish(st, 'Undo FAILED: a file may still be there', [log],
                  'Owner: do NOT start the server yet. Lead: %s; when that fails too, delete %s in mods/ by hand in the G-Portal file browser.'
                  % (AGAIN, NAMES), 1)


def main(argv):
    sys.stdout, sys.stderr = K.PublicLog(sys.stdout), K.PublicLog(sys.stderr)
    if argv not in (['guard'], ['run']):
        K.say(__doc__.split('\n\n')[0])
        return 2
    try:
        mode = request(os.environ)
        if mode != 'undo':                                    # to take them away nothing has to be downloaded
            download()
        if argv == ['guard']:
            K.say('request OK: mode=%s' % mode)
            return 0
    except K.Refused as e:
        return K.refuse(e)
    st, work = {}, tempfile.mkdtemp(prefix='colony-addons-', dir=os.environ.get('RUNNER_TEMP') or None)
    try:
        shutil.rmtree(K.COPY, ignore_errors=True)
        st.update(look())
        return {'check': check, 'upload': upload, 'undo': undo}[mode](st, K.seen_stop(work)[1])
    except Exception:                                         # an error of this program: say so in the summary, not only in the log
        traceback.print_exc()
        what = CUT_OFF if st.get('writing') else 'Nothing was changed on the server.'
        K.say('::error::the program broke off (see above). %s' % what)
        K.tell('## The program broke off\n%s\n' % what)
        return 1
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
