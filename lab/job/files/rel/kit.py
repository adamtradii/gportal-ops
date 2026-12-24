#!/usr/bin/env python3
"""kit.py: the lead's part of the evening, done with the REAL upload tools of gportal-ops against a small FTP server whose root is the lab server folder.
Environment, order and typed words as in .github/workflows/base-kit.yml and grassland-datapack.yml.  No contact with the real server: the host is always 127.0.0.1."""
import hashlib, json, os, re, shutil, subprocess, sys, time

S = '/tmp/claude-0/s/964308353904/scratchpad'
WT = os.environ.get('KIT_WT', '/home/user/wt-dress')


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()


def tree_sha(folder):
    """one number for a folder: names and contents"""
    h = hashlib.sha256()
    for dp, dn, fn in os.walk(folder):
        dn.sort()
        for n in sorted(fn): p = os.path.join(dp, n); h.update((os.path.relpath(p, folder) + '\0' + sha(p) + '\n').encode())
    return h.hexdigest()


def with_folders(MiniFTP):
    """the repo's test server knows no folders (MKD, RMD); the real one does (the modpack installer made some there). The words of the refusals are the real server's as far as known."""
    class Lab(MiniFTP):
        def client(self, c):
            srv = self

            class Wire:
                def __getattr__(self, n): return getattr(c, n)

                def makefile(self, mode):
                    here = '/'
                    for raw in c.makefile(mode):
                        cmd, _, arg = raw.decode('utf-8', 'replace').rstrip('\r\n').partition(' '); cmd = cmd.upper(); p = os.path.normpath(arg if arg.startswith('/') else here.rstrip('/') + '/' + arg); real = srv.root + p
                        if cmd == 'CWD' and os.path.isdir(real): here = p
                        if cmd in ('MKD', 'RMD'):
                            srv.log.append((cmd, arg))
                            try: (os.mkdir if cmd == 'MKD' else os.rmdir)(real); c.sendall(b'257 "%s" created\r\n' % p.encode() if cmd == 'MKD' else b'250 removed\r\n')
                            except FileExistsError: c.sendall(b'550 already exists\r\n')
                            except OSError: c.sendall(b'550 path does not exists\r\n' if not os.path.exists(real) else b'550 not empty\r\n')
                            continue
                        yield raw
            try: super().client(Wire())
            except OSError: pass                                # the other side has gone
    return Lab


class Kit:
    def __init__(self, repo, log):
        self.repo, self.log, self.steps = repo, log, []

    def make(self, parts, one_run=True):
        """parts: airbase zip, hill zip, colony zip, script, optional style pack folder -> a copy of the repo with the kit in it, made as BASE-KIT.md section 2 says (one `add` with all files).
        one_run: the airbase zip travels in the kit; else it goes up with "World datapack" """
        shutil.rmtree(self.repo, ignore_errors=True); shutil.copytree(WT, self.repo, ignore=shutil.ignore_patterns('.git', '__pycache__')); self.airbase = parts['airbase']
        if not one_run: shutil.copy(parts['airbase'], self.repo + '/pack/datapacks/airbase_terrain.zip')
        add = [parts['airbase']] * one_run + [parts['hill'], parts['colony'], parts['script']] + ([parts['style']] if parts.get('style') else [])
        r = subprocess.run([sys.executable, 'scripts/base_kit.py', 'add'] + add, cwd=self.repo, capture_output=True, text=True, timeout=300)
        self.log('kit add: exit %d\n%s' % (r.returncode, indent(r.stdout + r.stderr)))
        if r.returncode: raise SystemExit('the kit could not be made')
        self.sha = sha(self.repo + '/pack/basekit/manifest.json'); self.kit = json.load(open(self.repo + '/pack/basekit/manifest.json')); return self.sha

    def ftp(self, root):
        sys.path.insert(0, self.repo + '/scripts'); import mini_ftp                                 # noqa: E401
        self.srv = with_folders(mini_ftp.MiniFTP)(root); self.root = root; return self.srv.port

    def tool(self, name, script, args=(), limit=1500, **env):
        """one step of a workflow; `guard` steps get no login, as in Actions"""
        base = {k: v for k, v in os.environ.items() if k in ('PATH', 'HOME', 'LANG', 'LC_ALL')}
        base.update(GITHUB_RUN_ATTEMPT='1', RUNNER_TEMP=self.repo + '/tmp', GITHUB_STEP_SUMMARY=self.repo + '/summary.md', **env); os.makedirs(self.repo + '/tmp', exist_ok=True); open(self.repo + '/summary.md', 'w').close()
        t = time.time(); r = subprocess.run([sys.executable, 'scripts/' + script, *args], cwd=self.repo, env=base, capture_output=True, text=True, timeout=limit)
        dt = time.time() - t; out = (r.stdout + r.stderr).strip(); summ = open(self.repo + '/summary.md').read().strip()
        self.log('--- %s: %s %s -> exit %d after %.0f s\n%s%s' % (name, script, ' '.join(args), r.returncode, dt, indent(out), ('\n   SUMMARY:\n' + indent(summ)) if summ else ''))
        self.steps.append(dict(name=name, exit=r.returncode, seconds=round(dt, 1), summary=summ[:600])); return r.returncode, out, summ

    def login(self): return dict(HOST='127.0.0.1', PORT=str(self.srv.port), FUSER='tester', FPASS='lab-only-password')

    def base_kit(self, mode, confirm=''):
        e = dict(MODE=mode, MANIFEST_SHA256=self.sha if mode != 'check' or confirm else self.sha, CONFIRM=confirm)
        c, o, s = self.tool('Base kit %s, guard' % mode, 'base_kit.py', ('guard',), **e)
        return self.tool('Base kit %s' % mode, 'base_kit.py', ('run',), **e, **self.login()) if c == 0 else (c, o, s)

    def world_datapack(self, mode, also='none', confirm=''):
        e = dict(MODE=mode, ZIP='airbase_terrain.zip', EXPECTED_SHA256=sha(self.airbase) if mode == 'upload' else '', ALSO_REMOVE=also, CONFIRM=confirm)
        c, o, s = self.tool('World datapack %s, guard' % mode, 'datapack_guard.py', **e)
        return self.tool('World datapack %s' % mode, 'datapack_ftp.py', **e, **self.login()) if c == 0 else (c, o, s)

    def old_zip_away(self, mode='remove'):
        """the second stop of the evening: "World datapack", mode remove, zip airport_to_grassland.zip"""
        e = dict(MODE=mode, ZIP='airport_to_grassland.zip', EXPECTED_SHA256='', ALSO_REMOVE='none', CONFIRM='STOPPED' if mode == 'remove' else '')
        c, o, s = self.tool('World datapack %s, guard' % mode, 'datapack_guard.py', **e)
        return self.tool('World datapack %s' % mode, 'datapack_ftp.py', **e, **self.login()) if c == 0 else (c, o, s)

    def server_log(self): return self.tool('Server log (safe read)', 'server_log.py', ('--fetch',), LOGFILE='latest.log', **self.login())

    def settings(self): return self.tool('Server settings (safe read)', 'props_keys.py', ('--fetch',), KEYS='', **self.login())

    def close(self): self.srv.close()


def indent(t, n=4): return '\n'.join(' ' * n + l for l in t.split('\n'))
