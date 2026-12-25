#!/usr/bin/env python3
"""labsrv.py: one lab server of the release tester (folder, console, shared lock). Only ends processes it started itself (pid files + -Dlabname=dress)."""
import os, re, shutil, signal, subprocess, time

S = '/tmp/claude-0/s/964308353904/scratchpad'
LOCK = S + '/lab.lock.d'


def utc(): return time.strftime('%H:%M:%S', time.gmtime())


def room():
    """MB that all our processes together may still take before the kernel ends the biggest one (limit of the shared process group, 13.7 GB; learned the hard way on 24 Dec 14:06)"""
    try:
        g = '/sys/fs/cgroup/memory' + next(l.split(':', 2)[2] for l in open('/proc/self/cgroup').read().split('\n') if ':memory:' in l); st = dict(l.split() for l in open(g + '/memory.stat').read().strip().split('\n'))
        a = (int(open(g + '/memory.limit_in_bytes').read()) - int(st.get('total_rss', st['rss'])) - int(st.get('total_shmem', 0))) >> 20
    except (OSError, StopIteration, KeyError, ValueError): a = 1 << 30
    return min(a, int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) // 1024)


class Lock:
    """the shared lab lock: a directory; released only when it still carries our name"""
    def __init__(self, who='dress'): self.who, self.mine = who, False

    def take(self, wait_s=3600, log=print, idle_s=float(os.environ.get('REL_IDLE', '20'))):
        """the lead's order (24 Dec, 13:53): everybody else goes first; I take the lab only when it has been free for a whole minute (the others look every 5 s, so then nobody waits)"""
        t0 = time.time(); said = 0; free = None
        while True:
            if os.path.isdir(LOCK): free = None
            elif free is None: free = time.time()
            elif time.time() - free >= idle_s:
                try: os.mkdir(LOCK); break
                except FileExistsError: free = None
            if time.time() - t0 > wait_s: raise SystemExit('the lab stayed busy for %d s' % wait_s)
            if free is None and time.time() - said > 120:
                said = time.time()
                try: log('lab busy: ' + open(LOCK + '/owner').read().strip())
                except OSError: log('lab busy')
            time.sleep(1)
        with open(LOCK + '/owner', 'w') as f: f.write('%s %s\n' % (self.who, utc()))
        self.mine = True; self.t0 = time.time(); log('lab lock taken after %d s' % (time.time() - t0))

    def release(self, log=print):
        if not self.mine: return
        try:
            if open(LOCK + '/owner').read().startswith(self.who): shutil.rmtree(LOCK, ignore_errors=True)
        except OSError: pass
        self.mine = False; log('lab lock released (held %d s)' % (time.time() - self.t0))


class Server:
    def __init__(self, folder, heap='7g', name='dress', log=print):
        self.d, self.heap, self.name, self.log = folder, heap, name, log
        self.out = folder + '/out.txt'; self.pos = 0; self.rss = []

    # ---- process
    def pid(self):
        try: p = int(open(self.d + '/java.pid').read())
        except (OSError, ValueError): return None
        try: c = open('/proc/%d/cmdline' % p, 'rb').read()
        except OSError: return None
        return p if ('labname=' + self.name).encode() in c else None

    def start(self, need_mb=9000):
        if self.pid(): raise SystemExit('my server is running already')
        t1 = time.time() + 150
        while room() < need_mb and time.time() < t1: time.sleep(3)          # a server that has just been stopped gives its memory back a little later (g1r2, 25 Dec)
        free = room()
        if free < need_mb: raise SystemExit('only %d MB of memory available, %d wanted' % (free, need_mb))
        env = {k: v for k, v in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS') and not k.endswith('_TOKEN')}
        fifo = self.d + '/in'
        if os.path.exists(fifo): os.remove(fifo)
        os.mkfifo(fifo)
        h = subprocess.Popen(['bash', '-c', 'exec sleep 200000 > %s' % fifo], stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        open(self.d + '/hold.pid', 'w').write(str(h.pid))
        if os.path.exists(self.out): os.replace(self.out, self.d + '/out.prev.txt')
        o = open(self.out, 'wb'); i = open(fifo, 'rb')
        j = subprocess.Popen([*os.environ.get('DRESS_JAVA', 'java').split(), '-Dlabname=' + self.name, '-Xms1g', '-Xmx' + self.heap, '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=200', '-Djava.net.preferIPv4Stack=true',
                              '@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt', 'nogui'], cwd=self.d, stdin=i, stdout=o, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        open(self.d + '/java.pid', 'w').write(str(j.pid)); self.proc = j; self.pos = 0; self.t0 = time.time(); self.rss = []
        self.log('server started, pid %d, heap %s, %d MB were free' % (j.pid, self.heap, free))

    def alive(self):
        """our own child decides; the process name can still be empty for a moment right after the start"""
        p = getattr(self, 'proc', None)
        return p.poll() is None if p else self.pid() is not None

    def memory(self):
        """(resident MB, heap used MB after the last look) of the running server"""
        p = self.pid()
        if not p: return None
        r = int(re.search(r'VmRSS:\s+(\d+)', open('/proc/%d/status' % p).read()).group(1)) // 1024; self.rss.append(r); return r

    def heap_used(self, gc=False):
        p = self.pid(); env = {k: v for k, v in os.environ.items() if k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}
        if gc: subprocess.run(['jcmd', str(p), 'GC.run'], capture_output=True, env=env, timeout=60)
        t = subprocess.run(['jstat', '-gc', str(p)], capture_output=True, text=True, env=env, timeout=30).stdout.split('\n')
        try: v = dict(zip(t[0].split(), (float(q) if q != '-' else 0 for q in t[1].split()))); return round((v['S0U'] + v['S1U'] + v['EU'] + v['OU']) / 1024)
        except (IndexError, KeyError, ValueError): return None

    # ---- console
    def size(self): return os.path.getsize(self.out) if os.path.exists(self.out) else 0

    def text(self, since=0):
        with open(self.out, 'rb') as f: f.seek(since); return f.read().decode('utf-8', 'replace')

    def lines(self, since=0): return self.text(since).split('\n')

    def cmd(self, *c, gap=0.05):
        for q in c:
            with open(self.d + '/in', 'w') as f: f.write(q + '\n')
            time.sleep(gap)

    def wait(self, pat, seconds, since=0, poll=0.1):
        """the first line after byte `since` that matches; None after `seconds` or when the server is gone. The text is read piece by piece."""
        r = re.compile(pat); t0 = time.time(); p = since; rest = b''
        while True:
            if os.path.exists(self.out):
                with open(self.out, 'rb') as f: f.seek(p); b = f.read()
                p += len(b); b = rest + b; k = b.rfind(b'\n') + 1; rest = b[k:]
                for l in b[:k].decode('utf-8', 'replace').split('\n'):
                    if r.search(l): return l
            if time.time() - t0 > seconds: return None
            if not self.alive(): time.sleep(0.5); return next((l for l in self.lines(since) if r.search(l)), None)
            time.sleep(poll)

    def ask(self, command, pat, seconds=20):
        m = self.size(); self.cmd(command); return self.wait(pat, seconds, m)

    def boot(self, seconds=600):
        l = self.wait(r'Done \([0-9.]+s\)! For help', seconds, 0, 0.5)
        if not l: raise SystemExit('BOOT FAILED: ' + ' | '.join(self.lines()[-8:]))
        self.boot_s = time.time() - self.t0; self.log('booted after %d s: %s' % (self.boot_s, l[:140])); return self.boot_s

    def stop(self, seconds=300):
        """clean stop; returns (seconds, saved cleanly)"""
        if not self.alive(): self.log('the server is not running'); return 0, None
        m = self.size(); t = time.time(); self.cmd('stop'); ok = self.wait(r'ThreadedAnvilChunkStorage: All dimensions are saved', seconds, m) is not None
        for _ in range(120):
            if not self.alive(): break
            time.sleep(0.5)
        forced = False
        if self.alive():
            forced = True; os.kill(self.proc.pid if getattr(self, 'proc', None) else self.pid(), signal.SIGKILL); time.sleep(1)
        self.unhold(); self.log('stopped after %d s, saved cleanly: %s%s' % (time.time() - t, ok, ', had to be ended by force after the save' if forced else '')); return round(time.time() - t), ok

    def kill(self):
        """the power cut: no save"""
        p = self.proc.pid if getattr(self, 'proc', None) else self.pid()
        if p: os.kill(p, signal.SIGKILL)
        for _ in range(50):
            if not self.alive(): break
            time.sleep(0.2)
        self.unhold()

    def unhold(self):
        try:
            h = int(open(self.d + '/hold.pid').read())
            if open('/proc/%d/cmdline' % h, 'rb').read().startswith(b'sleep'): os.kill(h, signal.SIGTERM)
        except (OSError, ValueError): pass
        for n in ('java.pid', 'hold.pid'):
            try: os.remove(self.d + '/' + n)
            except OSError: pass
