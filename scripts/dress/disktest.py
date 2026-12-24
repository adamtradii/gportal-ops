#!/usr/bin/env python3
"""disktest.py: finding F4 in the small lab with the pack's real saving mods (c2me, smoothchunk, fastasyncworldsave, cupboard and their settings).
525 chunks round the airbase are kept loaded, changed and released again, the way the airbase pack does it; then the disk is watched: quiet player first, walking player after.
No lab lock: it only runs while enough memory is free, and it ends its own server at once when memory gets short."""
import glob, json, os, re, shutil, signal, subprocess, sys, threading, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from labsrv import S, Server, utc
import diskwatch as D
H = S + '/dress'; L = S + '/lab-dresssmall'; R = H + '/runs/disk'; W = L + '/world4'
log = lambda t: (print(utc(), t, flush=True), open(R + '/log.txt', 'a').write('%s %s\n' % (utc(), t)))
from labsrv import room as avail
QUIET, WALK = int(sys.argv[1]) if len(sys.argv) > 1 else 600, int(sys.argv[2]) if len(sys.argv) > 2 else 420


def prep():
    for q in ('world4', 'logs', 'crash-reports'): shutil.rmtree(L + '/' + q, ignore_errors=True)
    for q in ('region', 'entities', 'datapacks', 'data'): os.makedirs(W + '/' + q)
    for q in ('region', 'entities'):
        for f in glob.glob('%s/live/now0422/%s/*.mca' % (S, q)): shutil.copy(f, '%s/%s/' % (W, q))
    shutil.copy(H + '/flat_level.dat', W + '/level.dat')
    for p in ('smoothchunk-*', 'cupboard-*', 'c2me-*', 'fastasyncworldsave-*'):
        for f in glob.glob(S + '/lab-dress/mods/' + p): shutil.copy(f, L + '/mods/')
    for f in ('smoothchunk.json', 'c2me.toml', 'cupboard.json', 'fastasyncworldsave.json'): os.path.exists(S + '/lab-dress/config/' + f) and shutil.copy(S + '/lab-dress/config/' + f, L + '/config/')
    p = open(L + '/server.properties').read(); p = re.sub(r'(?m)^server-port=.*$', 'server-port=25623', p); open(L + '/server.properties', 'w').write(p); log('small lab ready: %s' % sorted(x[:22] for x in os.listdir(L + '/mods')))


def guard(s):
    while s.alive():
        if avail() < 1200: log('memory short (%d MB): my small server ends itself' % avail()); s.kill(); return
        time.sleep(1)


def main():
    from labsrv import Lock; lock = Lock('dress'); prep(); lock.take(7200, log); t = time.time()
    while avail() < 5800:
        if time.time() - t > 5400: log('never enough memory'); return
        time.sleep(5)
    log('%d MB free, starting' % avail()); os.nice(15); s = Server(L, '1700m', name='dresssmall', log=log); s.start(4500); threading.Thread(target=guard, args=(s,), daemon=True).start(); ev = []
    try:
        s.boot(600); time.sleep(5); s.ask('lab join Tester creative', r'LAB joined|failed', 60); s.cmd('tp Tester -1180.5 90 4862.5'); s.ask('forceload query', r'.', 10); time.sleep(15); out = R + '/watch.pkl'
        for f in (out, out + '.stop'): os.path.exists(f) and os.remove(f)
        w = subprocess.Popen([sys.executable, H + '/diskwatch.py', 'record', W, out, '4']); time.sleep(6); x0, x1, z0, z1 = -1168, -929, 4560, 5119
        def change(y, block):
            m = s.size()
            for a, b in ((z0, z0 + 271), (z0 + 272, z0 + 543), (z0 + 544, z1)): s.cmd('forceload add %d %d %d %d' % (x0, a, x1, b))
            t = time.time()
            for z in range(z0, z1 + 1, 16):                                                     # until the farthest chunk answers
                s.cmd(*['execute if loaded %d 100 %d run fill %d %d %d %d %d %d %s' % (x, z, x, y, z, x + 15, y, z + 15, block) for x in range(x0, x1 + 1, 16)], gap=0.004)
            time.sleep(4); n = len(re.findall(r'Successfully filled', s.text(m)))
            for k in range(8):
                if n >= 525: break
                time.sleep(4); s.cmd(*['execute if loaded %d 100 %d unless block %d %d %d %s run fill %d %d %d %d %d %d %s' % (x, z, x, y, z, block, x, y, z, x + 15, y, z + 15, block) for z in range(z0, z1 + 1, 16) for x in range(x0, x1 + 1, 16)], gap=0.004); time.sleep(3); n = len(re.findall(r'Successfully filled', s.text(m)))
            log('%s at y %d: %d of 525 chunks changed after %.0f s' % (block, y, n, time.time() - t)); time.sleep(3); s.cmd('forceload remove all'); e = time.time(); ev.append(('released ' + block, e)); log('released')
            for i in (1, 2):
                m = s.size(); s.cmd('save-all flush'); l = s.wait('Saved the game', 120, m); ev.append(('saved %d %s' % (i, block), time.time())); log('save-all flush %d: %s' % (i, (l or 'no answer')[-40:])); time.sleep(10)
            return e
        def state(y, block):
            """how many of the 525 chunks have the new land on disk right now"""
            pal = D.A.Palette(); want = pal.get(block); g = 0; far = []
            for z in range(z0, z1 + 1, 16):
                for x in range(x0, x1 + 1, 16):
                    try: q = D.content('%s/region/r.%d.%d.mca' % (W, x >> 9, z >> 9), x >> 4, z >> 4, pal); ok = q and (q[1][(y + 64) >> 4, ((y + 64) % 16) * 256] == want)
                    except Exception: ok = False
                    g += bool(ok); ok or far.append(max(abs((x >> 4) + 74), abs((z >> 4) - 303)))
            return g, (min(far), max(far)) if far else None
        for y, block, seconds, walk in ((200, 'minecraft:stone', QUIET, False), (201, 'minecraft:glass', WALK, True)):
            s.cmd('tp Tester -1180.5 90 4862.5'); time.sleep(4); e = change(y, block); k = 0; t = time.time(); shown = 0
            while time.time() - e < seconds and s.alive():
                if walk:                                                                         # about 4.3 blocks a second: pad, airbase, runway to the north and south, back
                    path = [(-1180, 4862), (-1040, 4862), (-1040, 4600), (-960, 4600), (-960, 5080), (-1040, 4862), (-1180, 4862)]; d = (time.time() - t) * 4.3
                    for (ax, az), (bx, bz) in zip(path, path[1:]):
                        q = max(abs(bx - ax), abs(bz - az))
                        if d <= q: s.cmd('tp Tester %.1f 90 %.1f' % (ax + (bx - ax) * d / q, az + (bz - az) * d / q), gap=0); break
                        d -= q
                    else: t = time.time()
                    time.sleep(0.25)
                else: time.sleep(2)
                if time.time() - shown >= 20:
                    shown = time.time(); g, far = state(y, block); log('  %4.0f s after the release (%s): %d of 525 on disk%s' % (time.time() - e, 'walking' if walk else 'quiet', g, '' if not far else ', missing ones are %d to %d chunks from the pad' % far))
                    if g == 525: k += 1
                    if k >= 2: break
        json.dump(ev, open(R + '/events.json', 'w')); open(out + '.stop', 'w').write(''); w.wait(60)
    finally:
        if s.alive(): log('stop: %s s, clean %s' % s.stop())
        lock.release(log)
        log('at the end on disk: stone %s, glass %s' % (state(200, 'minecraft:stone')[0], state(201, 'minecraft:glass')[0])) if 'state' in dir() else None


if __name__ == '__main__': main()
# 24 Dec 14:06: this second server helped to push the shared group over its memory limit and the airbase team's server was killed. Never start it while another Java runs (LAB.md): it now asks for the lab lock.
