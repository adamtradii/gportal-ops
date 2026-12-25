"""server.py: one game server on this machine: start, console, wait for a line, clean stop, power cut."""
import os
import re
import signal
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'scripts'))
from server_log import mask  # noqa: E402  hides network addresses: every line of a public log goes through it

DONE = r'Done \([0-9.]+s\)! For help'
SAVED = r'ThreadedAnvilChunkStorage: All dimensions are saved'
COLOUR = re.compile('\x1b\\[[0-9;]*m')
ARGS = '@libraries/net/neoforged/neoforge/21.1.268/unix_args.txt'


def utc(): return time.strftime('%H:%M:%S', time.gmtime())


def say(*a): print(utc(), mask(' '.join(map(str, a))), flush=True)


def tool(name):
    h = os.environ.get('JAVA_HOME_21_X64') or os.environ.get('JAVA_HOME', '')
    p = os.path.join(h, 'bin', name)
    return p if os.path.exists(p) else name


def available():
    """MB of memory this machine can still give"""
    return int(re.search(r'MemAvailable:\s+(\d+)', open('/proc/meminfo').read()).group(1)) // 1024


class Gone(Exception):
    """the server is not running any more although it should"""


class Server:
    def __init__(self, folder, heap='7g', log=say):
        self.d, self.heap, self.log = os.path.abspath(folder), heap, log
        self.out, self.p, self.n = os.path.join(self.d, 'out.txt'), None, 0
        self.rss_max = self.heap_max = 0
        self.flags = ['-Xms1g', '-XX:+UseG1GC', '-XX:MaxGCPauseMillis=200']                # the same as in the lab; a full heap from the start gains 4 s and takes 3 GB more of the machine

    # ---- process
    def start(self):
        if self.alive():
            raise SystemExit('the server is running already')
        self.n += 1
        cmd = [*(os.environ.get('FARM_JAVA') or tool('java')).split(), '-Xmx' + self.heap, *self.flags, '-Djava.net.preferIPv4Stack=true',
               '-Dlog4j2.formatMsgNoLookups=true', ARGS, 'nogui']
        env = {k: v for k, v in os.environ.items() if not k.endswith('_TOKEN') and k not in ('JAVA_TOOL_OPTIONS', '_JAVA_OPTIONS')}          # the mods get no token of this job
        free, self.t0 = available(), time.time()
        if os.path.exists(self.out):
            os.remove(self.out)
        self.p = subprocess.Popen(cmd, cwd=self.d, stdin=subprocess.PIPE, stdout=open(self.out, 'wb'), stderr=subprocess.STDOUT, env=env, start_new_session=True)
        threading.Thread(target=self._watch, args=(self.p,), daemon=True).start()
        self.log('server start %d, heap %s, %d MB of memory were free' % (self.n, self.heap, free))

    def _watch(self, p):
        """memory, every 2 seconds, as long as this process lives"""
        while p.poll() is None:
            try:
                r = int(re.search(r'VmRSS:\s+(\d+)', open('/proc/%d/status' % p.pid).read()).group(1)) // 1024
                self.rss, self.rss_max = r, max(self.rss_max, r)
            except (OSError, AttributeError):
                pass
            time.sleep(2)

    def alive(self): return self.p is not None and self.p.poll() is None

    def heap_used(self, gc=False):
        if not self.alive():
            return None
        try:
            if gc:
                subprocess.run([tool('jcmd'), str(self.p.pid), 'GC.run'], capture_output=True, timeout=60)
            t = subprocess.run([tool('jstat'), '-gc', str(self.p.pid)], capture_output=True, text=True, timeout=30).stdout.split('\n')
            v = dict(zip(t[0].split(), (float(q) if q != '-' else 0 for q in t[1].split())))
            h = round((v['S0U'] + v['S1U'] + v['EU'] + v['OU']) / 1024)
            self.heap_max = max(self.heap_max, h)
            return h
        except (IndexError, KeyError, ValueError, OSError, subprocess.SubprocessError):
            return None

    # ---- console
    def size(self): return os.path.getsize(self.out) if os.path.exists(self.out) else 0

    def text(self, since=0):
        with open(self.out, 'rb') as f:
            f.seek(since)
            return COLOUR.sub('', f.read().decode('utf-8', 'replace'))

    def cmd(self, *lines, gap=0.05):
        for q in lines:
            if not self.alive():
                raise Gone('the server is gone, not typed: ' + q)
            try:
                self.p.stdin.write((q + '\n').encode())
                self.p.stdin.flush()
            except (BrokenPipeError, OSError):
                raise Gone('the server is gone, not typed: ' + q)
            time.sleep(gap)

    def wait(self, pat, seconds, since=0, poll=0.1):
        """the first line after byte `since` that matches; None after `seconds` or when the server is gone"""
        r, t0, p, rest = re.compile(pat), time.time(), since, b''
        while True:
            alive = self.alive()
            if os.path.exists(self.out):
                with open(self.out, 'rb') as f:
                    f.seek(p)
                    b = f.read()
                p += len(b)
                b = rest + b
                k = b.rfind(b'\n') + 1
                rest = b[k:]
                for l in COLOUR.sub('', b[:k].decode('utf-8', 'replace')).split('\n'):
                    if r.search(l):
                        return l
            if not alive or time.time() - t0 > seconds:
                return None
            time.sleep(poll)

    def ask(self, command, pat, seconds=20):
        m = self.size()
        self.cmd(command)
        return self.wait(pat, seconds, m)

    def boot(self, seconds=900):
        l = self.wait(DONE, seconds, 0, 0.5)
        if not l:
            q = self.text().split('\n')
            why = [x.strip()[:400] for i, x in enumerate(q) if re.search(r"can.t proceed with server load|^Caused by: |Failed to start the minecraft server|Encountered an unexpected exception|ModLoadingException|Missing or unsupported mandatory", x)
                   or i and re.search(r"can.t proceed with server load", q[i - 1])]
            raise Gone('THE SERVER DID NOT START (%d s, exit code %s). Why: %s\nthe last lines:\n%s' % (time.time() - self.t0, self.p.poll(), ' / '.join(list(dict.fromkeys(why))[-4:]) or 'no reason found', '\n'.join(x[:300] for x in q[-15:])))
        self.boot_s = time.time() - self.t0
        self.log('booted after %d s (%d MB): %s' % (self.boot_s, self.rss_max, l.strip().split(']: ')[-1][:40]))
        return self.boot_s

    def stop(self, seconds=400):
        """clean stop; returns (seconds, saved cleanly)"""
        if not self.alive():
            return 0, False
        m, t = self.size(), time.time()
        try:
            self.cmd('stop')
        except Gone:
            return 0, False
        ok = self.wait(SAVED, seconds, m) is not None
        try:
            self.p.wait(60)
            how = ''
        except subprocess.TimeoutExpired:
            self.kill()
            how = ', the process had to be ended by force afterwards'
        self.log('stopped after %d s, saved cleanly: %s%s' % (time.time() - t, ok, how))
        return round(time.time() - t), ok

    def kill(self):
        """the power cut: nothing is saved"""
        if self.alive():
            os.killpg(self.p.pid, signal.SIGKILL)
            self.p.wait(60)
