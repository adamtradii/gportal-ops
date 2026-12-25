#!/usr/bin/env python3
"""A real Minecraft client on a machine without screen or graphics card: for pictures, and for clicking through menus (Xvfb and Mesa's software OpenGL).
It starts offline with a made-up name, so it is good for the lab's own worlds and servers only.

  python3 client.py <folder> install <neoforge-21.1.268-installer.jar>      the game, NeoForge, libraries and pictures, no sounds: 220 MB, a minute or two
  python3 client.py <folder> start [--heap 2600M] [--name Commander] [--wait 300] [game arguments]
                             game arguments: --quickPlaySingleplayer "<folder in saves>"   or   --quickPlayMultiplayer 127.0.0.1:25620
  python3 client.py <folder> status | stop
  python3 client.py <folder> world <folder in saves>      a world copied from a server: allows commands, creative mode, forgets the stored player (he then starts at the spawn point)
  python3 client.py <folder> cmd "/time set noon" "/gamemode spectator"     types commands into the chat; waits until the chat line is really open
  python3 client.py <folder> look <name> x y z lx ly lz  [<name> ...]       feet at x y z, eyes on lx ly lz, everything but the world hidden, picture shots/<name>.png
  python3 client.py <folder> do "key e , wait 1 , click 700 420 , snap menu"

do: key <name ..> | hold <name> <seconds> | type <text> | move x y | click x y [button] | rclick x y | sclick x y (with shift) | use | suse (with shift) | hit | scroll <n> |
    drag x1 y1 x2 y2 | wait <seconds> | snap <name>        separated by " , "; names of keys as X11 calls them: e, Escape, Return, F1, Shift_L; ctrl+a

Mods, config, kubejs and defaultconfigs go into <folder>/game, as in any instance, worlds into <folder>/game/saves. The window is 1600 x 900 with GUI scale 2; `cmd` reads
the chat line off the screen, so leave both as they are. Needs: JDK 21, Xvfb, libgl1-mesa-dri, and python-xlib and pillow from pip."""
import hashlib, json, math, os, subprocess, sys, time, urllib.request, uuid
from concurrent.futures import ThreadPoolExecutor

NEO, VANILLA, DISPLAY = 'neoforge-21.1.268', '1.21.1', os.environ.get('LAB_DISPLAY', ':78')
OPTIONS = """version:3955
onboardAccessibility:false
narrator:0
tutorialStep:none
skipMultiplayerWarning:true
joinedFirstServer:true
pauseOnLostFocus:false
renderDistance:9
simulationDistance:5
graphicsMode:1
renderClouds:"false"
maxFps:30
enableVsync:false
guiScale:2
lang:en_us
autoJump:false
fullscreen:false
overrideWidth:1600
overrideHeight:900
"""


def allowed(rules):
    """the launcher's rules, for Linux on a PC"""
    if not rules: return True
    ok = False
    for r in rules:
        o = r.get('os', {})
        if o.get('name', 'linux') == 'linux' and o.get('arch', 'x86_64') in ('x86_64', 'x64') and 'features' not in r: ok = r['action'] == 'allow'
    return ok


def versions(mc): return [json.load(open('%s/versions/%s/%s.json' % (mc, v, v))) for v in (NEO, VANILLA)]


def get(url, path, sha):
    if os.path.exists(path) and hashlib.sha1(open(path, 'rb').read()).hexdigest() == sha: return 0
    os.makedirs(os.path.dirname(path), exist_ok=True); err = None
    for i in range(4):
        try:
            d = urllib.request.urlopen(url, timeout=40).read()
            if hashlib.sha1(d).hexdigest() != sha: raise IOError('wrong checksum')
            open(path + '.part', 'wb').write(d); os.replace(path + '.part', path); return len(d)
        except Exception as e: err = e; time.sleep(1.5 * (i + 1))
    return '%s: %s' % (url, err)


def install(home, installer):
    mc = home + '/mc'; os.makedirs(mc, exist_ok=True); t = time.time()
    if not os.path.exists(mc + '/launcher_profiles.json'): open(mc + '/launcher_profiles.json', 'w').write('{"profiles":{}}')
    r = subprocess.run(['java', '-jar', os.path.abspath(installer), '--install-client', mc], cwd=home, capture_output=True, text=True)
    if r.returncode or not os.path.exists('%s/versions/%s/%s.json' % (mc, NEO, NEO)): print(r.stdout[-1500:], r.stderr[-800:]); return 1
    neo, van = versions(mc); todo = []
    for j in (van, neo):
        for l in j['libraries']:
            a = l.get('downloads', {}).get('artifact')
            if allowed(l.get('rules')) and a and a.get('url'): todo.append((a['url'], '%s/libraries/%s' % (mc, a['path']), a['sha1']))
    i = van['assetIndex']; index = '%s/assets/indexes/%s.json' % (mc, i['id']); print('list of assets:', get(i['url'], index, i['sha1']))
    for name, o in json.load(open(index))['objects'].items():
        if name.endswith('.ogg') or '/lang/' in name and not name.endswith('en_us.json'): continue      # sounds and other languages are left out: the log says so once each, harmless
        h = o['hash']; todo.append(('https://resources.download.minecraft.net/%s/%s' % (h[:2], h), '%s/assets/objects/%s/%s' % (mc, h[:2], h), h))
    with ThreadPoolExecutor(16) as ex: r = list(ex.map(lambda q: get(*q), todo))
    bad = [x for x in r if isinstance(x, str)]; game = home + '/game'; os.makedirs(game + '/mods', exist_ok=True); os.makedirs(home + '/natives', exist_ok=True)
    if not os.path.exists(game + '/options.txt'): open(game + '/options.txt', 'w').write(OPTIONS)
    print('%d files, %.0f MB new, %d failed, %d s' % (len(todo), sum(x for x in r if isinstance(x, int)) / 1e6, len(bad), time.time() - t)); print('\n'.join(bad[:5])); return 1 if bad else 0


def pid(home, name='client'):
    """the program this folder started, when it still runs"""
    try: p = int(open('%s/%s.pid' % (home, name)).read()); return p if (home if name == 'client' else 'Xvfb') in open('/proc/%d/cmdline' % p).read() else None
    except (OSError, ValueError): return None


def log(home):
    try: return open(home + '/game/logs/latest.log', errors='replace').read()
    except OSError: return ''


def start(home, a):
    if pid(home): print('it runs already'); return 1
    o = {'--heap': '2600M', '--name': 'Commander', '--wait': '300'}; rest = []
    while a:
        k = a.pop(0)
        if k in o: o[k] = a.pop(0)
        else: rest.append(k)
    mc, game = home + '/mc', home + '/game'; neo, van = versions(mc); jars = {}
    for j in (neo, van):
        for l in j['libraries']:
            if not allowed(l.get('rules')): continue
            c = l['name'].split(':'); jars.setdefault((c[0], c[1], c[3] if len(c) > 3 else ''), '%s/libraries/%s' % (mc, l['downloads']['artifact']['path']))
    h = bytearray(hashlib.md5(('OfflinePlayer:' + o['--name']).encode()).digest()); h[6] = h[6] & 0x0f | 0x30; h[8] = h[8] & 0x3f | 0x80
    know = {'natives_directory': home + '/natives', 'launcher_name': 'lab', 'launcher_version': '1', 'classpath': ':'.join([*jars.values(), '%s/versions/%s/%s.jar' % (mc, NEO, NEO)]),
            'library_directory': mc + '/libraries', 'classpath_separator': ':', 'version_name': NEO, 'auth_player_name': o['--name'], 'game_directory': game, 'assets_root': mc + '/assets',
            'assets_index_name': van['assetIndex']['id'], 'auth_uuid': str(uuid.UUID(bytes=bytes(h))), 'auth_access_token': '0', 'clientid': '0', 'auth_xuid': '0', 'user_type': 'legacy', 'version_type': 'lab'}

    def arguments(kind):
        out = []
        for j in (van, neo):
            for x in j['arguments'].get(kind, []):
                if isinstance(x, dict):
                    if any('features' in r for r in x['rules']) or not allowed(x['rules']): continue
                    out += x['value'] if isinstance(x['value'], list) else [x['value']]
                else: out.append(x)
        for k, v in know.items(): out = [x.replace('${%s}' % k, v) for x in out]
        return out
    env = dict(os.environ, DISPLAY=DISPLAY, LIBGL_ALWAYS_SOFTWARE='1', GALLIUM_DRIVER='llvmpipe', LP_NUM_THREADS='3', ALSOFT_DRIVERS='null'); env.pop('JAVA_TOOL_OPTIONS', None)
    if not os.path.exists('/tmp/.X11-unix/X' + DISPLAY[1:]):
        x = subprocess.Popen(['Xvfb', DISPLAY, '-screen', '0', '1600x900x24', '+extension', 'GLX', '-nolisten', 'tcp'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        open(home + '/Xvfb.pid', 'w').write(str(x.pid)); time.sleep(1)
    if os.path.exists(game + '/logs/latest.log'): os.replace(game + '/logs/latest.log', game + '/logs/before.log')
    p = subprocess.Popen(['java', '-Xms1G', '-Xmx' + o['--heap'], '-XX:+UseG1GC', *arguments('jvm'), neo['mainClass'], *arguments('game'), '--width', '1600', '--height', '900', *rest],
                         cwd=game, env=env, stdout=open(home + '/client.out', 'w'), stderr=subprocess.STDOUT, start_new_session=True)
    open(home + '/client.pid', 'w').write(str(p.pid)); t = time.time()
    done = ' joined the game' if any(x.startswith('--quickPlay') for x in rest) else 'Sound engine started'                 # the last thing it does before the title screen
    while time.time() - t < float(o['--wait']):
        time.sleep(2)
        if p.poll() is not None: print('it ended by itself, exit code', p.returncode, '- the end of client.out:'); print(open(home + '/client.out', errors='replace').read()[-2500:]); return 1
        if done in log(home) or done[1:] in log(home) and 'quickPlay' not in str(rest): print('up after %d s, process %d' % (time.time() - t, p.pid)); time.sleep(3); return 0
    print('not up after %s s, it goes on loading: look at game/logs/latest.log' % o['--wait']); return 1


def stop(home):
    for name in ('client', 'Xvfb'):
        p = pid(home, name)
        if not p: continue
        os.kill(p, 15); t = time.time()
        while pid(home, name) and time.time() - t < 30: time.sleep(.3)
        print(name, 'ended' if not pid(home, name) else 'does not end, process %d' % p)
    return 0


class Hands:
    """keys, mouse and pictures"""
    SHIFTED = dict(zip('!@#$%^&*()_+{}|:"<>?~', '1234567890-=[]\\;\',./`'))
    SPECIAL = dict(zip(' -=[]\\;\',./`', 'space minus equal bracketleft bracketright backslash semicolon apostrophe comma period slash grave'.split()))
    HOLD = {'shift': 'Shift_L', 'ctrl': 'Control_L', 'alt': 'Alt_L'}

    def __init__(s, home):
        from Xlib import X, XK, display
        from Xlib.ext import xtest
        from PIL import Image
        s.X, s.XK, s.fake, s.Image, s.shots = X, XK, xtest.fake_input, Image, home + '/shots'; s.d = display.Display(DISPLAY); s.root = s.d.screen().root; os.makedirs(s.shots, exist_ok=True)

    def code(s, n): return s.d.keysym_to_keycode(s.XK.string_to_keysym(s.SPECIAL.get(n, n)))

    def press(s, n, down=True, up=True):
        *mods, k = n.split('+') if len(n) > 1 else [n]; mods = [s.HOLD[m] for m in mods]
        for m in mods: s.fake(s.d, s.X.KeyPress, s.code(m))
        if down: s.fake(s.d, s.X.KeyPress, s.code(k)); s.d.sync(); time.sleep(.004)
        if up: s.fake(s.d, s.X.KeyRelease, s.code(k)); s.d.sync()
        for m in mods: s.fake(s.d, s.X.KeyRelease, s.code(m))
        s.d.sync(); time.sleep(.004)

    def write(s, text):
        for c in text: s.press('shift+' + (c.lower() if c.isupper() else s.SHIFTED[c]) if c.isupper() or c in s.SHIFTED else c)

    def move(s, x, y): s.fake(s.d, s.X.MotionNotify, x=int(x), y=int(y)); s.d.sync(); time.sleep(.08)

    def button(s, b, secs=.08, shift=False):
        if shift: s.fake(s.d, s.X.KeyPress, s.code('Shift_L')); s.d.sync(); time.sleep(.15)
        s.fake(s.d, s.X.ButtonPress, b); s.d.sync(); time.sleep(secs); s.fake(s.d, s.X.ButtonRelease, b); s.d.sync(); time.sleep(.12)
        if shift: s.fake(s.d, s.X.KeyRelease, s.code('Shift_L')); s.d.sync()

    def grab(s, x, y, w, h): g = s.root.get_image(x, y, w, h, s.X.ZPixmap, 0xffffffff); return s.Image.frombytes('RGB', (w, h), g.data, 'raw', 'BGRX')

    def snap(s, name): p = '%s/%s.png' % (s.shots, name); s.grab(0, 0, 1600, 900).save(p); print(p)

    def do(s, text):
        for c in text.split(' , '):
            what, _, rest = c.strip().partition(' '); q = rest.split()
            if what == 'key': [s.press(k) for k in q]
            elif what == 'hold': s.press(q[0], up=False); time.sleep(float(q[1])); s.press(q[0], down=False)
            elif what == 'type': s.write(rest)
            elif what == 'move': s.move(*q)
            elif what in ('click', 'rclick', 'sclick'): s.move(q[0], q[1]); s.button(3 if what == 'rclick' else int(q[2]) if len(q) > 2 else 1, shift=what == 'sclick')
            elif what in ('use', 'suse', 'hit'): s.button(1 if what == 'hit' else 3, shift=what == 'suse')
            elif what == 'scroll': [s.button(4 if int(q[0]) > 0 else 5, .02) for _ in range(abs(int(q[0])))]
            elif what == 'drag': s.move(q[0], q[1]); s.fake(s.d, s.X.ButtonPress, 1); s.d.sync(); time.sleep(.1); s.move(q[2], q[3]); s.fake(s.d, s.X.ButtonRelease, 1); s.d.sync()
            elif what == 'wait': time.sleep(float(q[0]))
            elif what == 'snap': s.snap(q[0])
            else: raise SystemExit('unknown: ' + c)

    def chat_open(s):
        """the "/" at the start of an open chat line: some light gray pixels at the bottom left"""
        b = s.grab(8, 874, 12, 20).tobytes(); return 12 <= sum(1 for i in range(240) if min(b[3 * i:3 * i + 3]) > 150 and max(b[3 * i:3 * i + 3]) - min(b[3 * i:3 * i + 3]) < 40) <= 40

    def until(s, wished, secs):
        t = time.time()
        while time.time() - t < secs:
            if s.chat_open() == wished: time.sleep(.1); return True
            time.sleep(.05)
        return False

    def cmd(s, commands):
        for c in commands:
            s.until(False, 4); time.sleep(.25)
            for _ in range(5):
                s.press('/')
                if s.until(True, 3): break
                s.press('Escape'); time.sleep(.8)
            else: raise SystemExit('the chat does not open for ' + c)
            time.sleep(.15); s.write(c.lstrip('/')); time.sleep(.5); s.press('Return')
        s.until(False, 4)

    def look(s, a):
        while len(a) >= 7:
            name, (x, y, z, lx, ly, lz) = a[0], map(float, a[1:7]); a = a[7:]; dx, dy, dz = lx - x, ly - y - 1.62, lz - z
            s.cmd(['tp @s %g %g %g %.2f %.2f' % (x, y, z, math.degrees(math.atan2(-dx, dz)), -math.degrees(math.atan2(dy, math.hypot(dx, dz))))])
            time.sleep(.6); s.press('F1'); time.sleep(float(os.environ.get('W', 3))); s.snap(name); s.press('F1'); time.sleep(.3)


def world(home, name):
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    import nbtio
    path = os.path.join(home, 'game', 'saves', name, 'level.dat')
    if not os.path.isfile(path): print('there is no %s' % path); return 1
    if pid(home): print('stop the game first'); return 1
    root = nbtio.load(path); d = root['Data']
    d['allowCommands'] = nbtio.Byte(1); d['GameType'] = nbtio.Int(1); d.pop('Player', None)
    nbtio.dump(root, path); print('commands allowed, creative mode, spawn point %s %s %s' % (d.get('SpawnX'), d.get('SpawnY'), d.get('SpawnZ'))); return 0


def main(a):
    if len(a) < 2: print(__doc__); return 2
    home, what, rest = os.path.abspath(a[0]), a[1], a[2:]; os.makedirs(home, exist_ok=True)
    if what == 'install': return install(home, rest[0])
    if what == 'start': return start(home, rest)
    if what == 'stop': return stop(home)
    if what == 'world': return world(home, rest[0])
    if what == 'status': print('runs, process %d' % pid(home) if pid(home) else 'does not run'); return 0
    if not pid(home): print('it does not run: client.py %s start' % a[0]); return 1
    if what == 'do': Hands(home).do(' '.join(rest))
    elif what == 'cmd': Hands(home).cmd(rest)
    elif what == 'look': Hands(home).look(rest)
    else: print(__doc__); return 2
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
