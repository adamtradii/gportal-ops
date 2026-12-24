#!/usr/bin/env python3
"""fakejava.py: stands in for the game server when the driver itself is tested (no Java, no memory): answers the console commands with lines like those of the real log"""
import json, os, re, shutil, sys, threading, time
H = os.path.dirname(os.path.abspath(__file__)); n = 0
def out(t, src='minecraft/MinecraftServer'): sys.stdout.write('[%s] [Server thread/INFO] [%s]: %s\n' % (time.strftime('%H:%M:%S', time.gmtime()), src, t)); sys.stdout.flush()
def later(rows):
    def go():
        for d, t in rows: time.sleep(d); out(*t) if isinstance(t, tuple) else out(t)
    threading.Thread(target=go, daemon=True).start()
say = lambda t: '[Not Secure] [Server] ' + t
lab = lambda t: ('CHAT to Tester: ' + t, 'LAB/')
time.sleep(1); new = os.environ.get('FAKE_SECOND') is None
for z in sorted(os.listdir('world4/datapacks')): out('Found new data pack file/%s, loading it automatically' % z)
out('Registered structure pack: US Military Base', 'structurize/'); out('Loaded script server_scripts:colony_base.js in 0.0 s', 'KubeJS Server/'); out('Loaded 3/3 KubeJS server scripts in 0.6 s with 0 errors and 0 warnings', 'KubeJS Server/'); out('Done (1.000s)! For help, type "help"', 'minecraft/DedicatedServer')
done = set(open('fake.state').read().split()) if os.path.exists('fake.state') else set(); run = set(); P = {}
def finish(x): done.add(x); done.discard(x + '~'); run.discard(x); open('fake.state', 'w').write(' '.join(done))
def begin(x): done.add(x + '~'); run.add(x); open('fake.state', 'w').write(' '.join(done))
def airfield(): return [w for w, (d, x, y, z) in P.items() if d == 'overworld' and x > -1168 and z < 4860]
def tunnel(): return [w for w, (d, x, y, z) in P.items() if d == 'overworld' and x < -1190]
def work(x, name, where):
    def go():
        begin(x); out(say('[%s] Started (pack fake).' % name)); t0 = time.time(); told = 0
        while where():
            if time.time() - told > 10: told = time.time(); out(say('[%s] %s is standing in the work area. Please walk west onto your iron pad; the build starts by itself when the area is empty.' % (name, where()[0])))
            time.sleep(0.3)
        out(say('[%s] Area loaded. Building; this takes a minute or two.' % name)); time.sleep(25); out(say('[%s] Done. Self-check passed: all.' % name)); out(*lab('[%s] Done.' % name)); finish(x)
    threading.Thread(target=go, daemon=True).start()
def base(first=1):
    def go():
        begin('colony'); out(*lab('[Base] Your base is coming: 13 buildings, one every 5 seconds.'))
        for i in range(first, 14):
            told = 0
            while i == 2 and any(d == 'overworld' and abs(x + 1155) < 6 and z > 4890 for d, x, y, z in P.values()):
                if time.time() - told > 5: told = time.time(); out(*lab('[Base] Someone stands where the clinic goes. Please step off the site, it comes a few seconds later.'))
                time.sleep(0.3)
            told = 0
            while P.get('Tester', ('overworld',))[0] != 'overworld':
                if time.time() - told > 5: told = time.time(); out(*lab('[Base] Please come back to the overworld, the building goes on there.'))
                time.sleep(0.3)
            out(*lab('[Base] Building %d of 13: something' % i)); time.sleep(1)
        out(*lab('[Base] All 13 buildings stand.')); out(*lab('[Base] 12 colonists moved in. 14 people live here now, there are beds for 20.')); finish('colony')
    threading.Thread(target=go, daemon=True).start()
for l in sys.stdin:
    c = l.strip(); m = re.match(r'lab as (\S+) (.*)', c); who, a = m.groups() if m else ('', c)
    q = re.match(r'(?:execute in minecraft:(\S+) run )?tp (\S+) (\S+) (\S+) (\S+)', a)
    if q: P[q.group(2).replace('@s', who)] = (q.group(1) or 'overworld', *map(float, q.group(3, 4, 5)))
    dim = P.get(who, ('overworld',))[0]
    if c == 'stop': out('Stopping server'); time.sleep(0.5); out('ThreadedAnvilChunkStorage: All dimensions are saved'); os._exit(0)
    if c.startswith('lab join'):
        P.setdefault(c.split()[2], ('overworld', -1180, 69, 4862)); out('LAB joined ' + c.split()[2], 'LAB/')
        for k, f in (('terra', lambda: work('terra', 'Airbase', airfield)), ('hill', lambda: work('hill', 'Hill', tunnel)), ('colony', lambda: base(5))):          # unfinished work goes on by itself
            if k + '~' in done and k not in run: f()
    elif c.startswith('tick sprint'): later([(0.6, 'Sprint completed with 45.51 ticks per second, or 21.97 ms per tick')]); globals().__setitem__('T0', globals().get('T0', 1000) + int(c.split()[2]))
    elif c == 'lab tick': out('LAB ticks 100 in 5.0 s, mean 10.0 ms, max 20.0 ms, over 50 ms 0, over 250 ms 0', 'LAB/')
    elif c.startswith('lab list'):
        k = json.load(open(H + '/runs/2/colony_watch.json')) if 'colony' in done else []
        import random
        for g in k:
            g['time'] = globals().get('T0', 1000); g['day'] = g['time'] // 24000; g['orders'] = []
            for z in g['citizens']: z['saturation'] = random.randint(20, 60); z['at'] = '%d 69 %d' % (random.randint(-1300, -1150), random.randint(4700, 4900))
        json.dump(k, open(c.split()[2], 'w')); out('LAB list written', 'LAB/')
    elif c.startswith('lab dump'): open(c.split()[-1], 'w').write('[]')
    elif c.startswith('dress ents'): open(c.split()[-1], 'w').write('1\tminecraft:player\t-1180\t69\t4862\t20\tfree\tFriend\n'); out('DRESS ents 1', 'DRESS/')
    elif c.startswith('dress'): out('DRESS %s ok' % c.split()[1], 'DRESS/')
    elif a == 'save-all flush': out('Saved the game')
    elif a == 'forceload query': out('No force loaded chunks were found in Overworld')
    elif a.startswith('data get entity'): out('Tester has the following entity data: 20.0f')
    elif a.startswith('data get storage'): out('Storage %s has the following contents: {%s}' % (a.split()[3], 'done:1b' if a.split()[3].split(':')[0] in done else ''))
    elif a.startswith('execute if entity'): out('Test passed' if a.split()[3] in P else 'Test failed')
    elif a.startswith('time query'): out('The time is 1000')
    elif a.startswith('time set'): out('Set the time to 18000')
    elif a.startswith('sable info'): out('Found 2 sub-levels')
    elif a == 'function terra:start':
        if dim != 'overworld': out(say('[Airbase] Not started, nothing was changed: this only works in the normal world.'))
        elif 'terra' in done: out(say('[Airbase] Already built. Nothing to do.'))
        elif 'terra' in run: out(say('[Airbase] Already running. Wait for the Done message.'))
        else: work('terra', 'Airbase', airfield)
    elif a == 'function hill:start':
        if dim != 'overworld': out(say('[Hill] Not started: this only works in the normal world.'))
        elif 'hill' in done: out(say('[Hill] Already built. Nothing to do.'))
        elif 'hill' in run: out(say('[Hill] Already running. Wait for the Done message.'))
        elif 'terra' not in done: later([(0.1, say('[Hill] Started (pack fake).')), (1, say('[Hill] STOPPED, nothing was changed: the road behind the hangars is not there.'))])
        else: work('hill', 'Hill', tunnel)
    elif a == 'colony start':
        if 'hill' not in done: out(*lab('[Base] The halls in the hill are not finished yet. Nothing was changed.'))
        elif who == 'Friend': out('CHAT to Friend: [Base] This base was started by another player.', 'LAB/')
        elif 'colony' in run: out(*lab('[Base] It is running already. The next building comes in a moment.'))
        elif 'colony' in done: out(*lab('[Base] Your base is coming: 13 buildings, one every 5 seconds.')); later([(1, lab('[Base] All 13 buildings stand.'))])
        else: base()
    elif a == 'colony report': out(*lab('[Base] US Military Base: 14 people'))
