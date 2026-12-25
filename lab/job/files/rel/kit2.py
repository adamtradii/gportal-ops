#!/usr/bin/env python3
"""kit2.py: the lead's upload for phases 2 to 6, done with the REAL tool of the ops repo (scripts/base_kit.py of main) against a small FTP server whose root is my lab server folder.
Never any contact with the real server: the host is always 127.0.0.1.   As a program: kit2.py <folder> pack.zip ...   makes the kit there and prints its manifest number."""
import json, os, re, shutil, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import sha, tree_sha, with_folders, indent                                                      # noqa: F401
S = '/tmp/claude-0/s/964308353904/scratchpad'; WT = os.environ.get('KIT_WT', '/home/user/wt-main')
MOST = 10                                                                                              # data packs in one kit: the tool on main takes 5, the evening needs 8


class Kit:
    def __init__(self, repo, log): self.repo, self.log, self.steps = repo, log, []

    def make(self, packs, colony, script, style=''):
        """a copy of the repo, the new zips added, colony pack and script marked as "may replace the older build on the server" """
        shutil.rmtree(self.repo, ignore_errors=True); shutil.copytree(WT, self.repo, ignore=shutil.ignore_patterns('.git', '__pycache__', 'preview.png', 'cus2', 'crownfall', 'uniforms', 'natural_terrain.zip')); f = self.repo + '/scripts/base_kit.py'; t = open(f).read()
        m = re.search(r"(\.zip', )(\d+)(, 'data packs'\))", t); self.limit = int(m.group(2))
        if self.limit < 3 + len(packs): t = t[:m.start(2)] + str(MOST) + t[m.end(2):]; open(f, 'w').write(t); self.log('NOTE: the tool on main takes at most %d data packs, this kit has %d; raised to %d in my copy (finding R1)' % (self.limit, 3 + len(packs), MOST))
        tmp = self.repo + '/new'; os.makedirs(tmp)
        for k, p in packs.items(): shutil.copy(p, tmp + '/' + os.path.basename(p))
        # building pack 4 stands in the kit on main already, with "replace": it is not added once more
        shutil.copy(colony, tmp + '/colony_pack.zip'); shutil.copy(script, tmp + '/colony_base.js')
        self.review([*packs.values(), colony]); packs and self.add(['new/' + os.path.basename(p) for p in packs.values()])
        style = '' if style and os.path.realpath(style) == os.path.realpath(WT + '/pack/us-military-base/dist/US Military Base') else style; self.add(['--replace', 'new/colony_pack.zip', 'new/colony_base.js'] + ([style] if style else [])); shutil.rmtree(tmp); self.sha = sha(self.repo + '/pack/basekit/manifest.json'); self.kit = json.load(open(self.repo + '/pack/basekit/manifest.json')); return self.sha

    def review(self, zips):
        """step a of LEAD2.md: the lines for packs that go on by themselves after a stop are written first, in this order (a line with the same destination is replaced); so the manifest number is the one the lead gets"""
        import zipfile
        LOAD = 'data/minecraft/tags/function/load.json'; f = self.repo + '/pack/basekit/kit.json'; k = json.load(open(f)); self.reviewed = []
        for z in zips:
            if LOAD not in zipfile.ZipFile(z).namelist(): continue
            b = os.path.basename(z); q = {'kind': 'datapack', 'source': 'pack/datapacks/' + b, 'destination': 'world4/datapacks/' + b, **({'replace': True} if b == 'colony_pack.zip' else {}), 'reviewed': [LOAD]}; i = next((i for i, e in enumerate(k['entries']) if e['destination'] == q['destination']), None); self.reviewed.append(q)
            if i is None: k['entries'].append(q)
            else: k['entries'][i] = q
            self.log('THE LEAD HAS TO WRITE THIS LINE into pack/basekit/kit.json (reviewed: it acts by itself): ' + json.dumps(q))
        json.dump(k, open(f, 'w'), indent=1)

    def add(self, what):
        """as the lead does it; a pack with a file that acts by itself (load.json, G1) is refused until its line stands in kit.json: the tool prints that line, it is written there and the same command is typed again"""
        for _ in range(9):
            r = subprocess.run([sys.executable, 'scripts/base_kit.py', 'add'] + what, cwd=self.repo, capture_output=True, text=True, timeout=300); out = (r.stdout + r.stderr).strip(); self.log('kit add %s: exit %d\n%s' % (' '.join(what), r.returncode, indent(out))); m = re.search(r'like this and run the same command again: (\{.*\})', out)
            if r.returncode == 0: return
            if not m: break
            line = json.loads(m.group(1)); f = self.repo + '/pack/basekit/kit.json'; k = json.load(open(f)); k['entries'] = [e for e in k['entries'] if e['destination'] != line['destination']] + [line]; json.dump(k, open(f, 'w'), indent=1); self.reviewed = getattr(self, 'reviewed', []) + [line]; self.log('THE LEAD HAS TO WRITE THIS LINE into pack/basekit/kit.json (reviewed: it acts by itself): ' + json.dumps(line))
        raise SystemExit('the kit could not be made')

    def ftp(self, root):
        sys.path.insert(0, self.repo + '/scripts'); import mini_ftp                                        # noqa: E401
        self.srv = with_folders(mini_ftp.MiniFTP)(root); self.root = root; return self.srv.port

    def tool(self, name, script, args=(), limit=1500, **env):
        """one step of a workflow; `guard` steps get no login, as on GitHub"""
        base = {k: v for k, v in os.environ.items() if k in ('PATH', 'HOME', 'LANG', 'LC_ALL')}; base.update(GITHUB_RUN_ATTEMPT='1', RUNNER_TEMP=self.repo + '/tmp', GITHUB_STEP_SUMMARY=self.repo + '/summary.md', **env); os.makedirs(self.repo + '/tmp', exist_ok=True); open(self.repo + '/summary.md', 'w').close()
        if os.environ.get('NOW_UTC'): base['NOW_UTC'] = os.environ['NOW_UTC']
        t = time.time(); r = subprocess.run([sys.executable, 'scripts/' + script, *args], cwd=self.repo, env=base, capture_output=True, text=True, timeout=limit); dt = time.time() - t; out = (r.stdout + r.stderr).strip(); summ = open(self.repo + '/summary.md').read().strip()
        short = [l for l in out.split('\n') if not re.search(r'^\s*\S+\s+blueprints/us-military-base/|blueprints/us-military-base/\S.*: (?:same|missing|on the server and read back)', l)]; self.log('--- %s -> exit %d after %.0f s\n%s\n   SUMMARY:\n%s' % (name, r.returncode, dt, indent('\n'.join(short[-60:])), indent(summ.split('<details>')[0][:3000]))); self.steps.append(dict(name=name, exit=r.returncode, seconds=round(dt, 1))); return r.returncode, out, summ

    def base_kit(self, mode, confirm=''):
        e = dict(MODE=mode, MANIFEST_SHA256=self.sha, CONFIRM=confirm); c, o, s = self.tool('Base kit %s, guard' % mode, 'base_kit.py', ('guard',), **e)
        return self.tool('Base kit %s' % mode, 'base_kit.py', ('run',), **e, HOST='127.0.0.1', PORT=str(self.srv.port), FUSER='tester', FPASS='lab-only-password') if c == 0 else (c, o, s)

    def close(self): self.srv.close()


if __name__ == '__main__':
    k = Kit(sys.argv[1], print); n = lambda f: os.path.basename(f)
    z = [f for f in sys.argv[2:] if f.endswith('.zip') and n(f) != 'colony_pack.zip']; print(k.make({n(f)[:-4]: f for f in z}, next(f for f in sys.argv[2:] if n(f) == 'colony_pack.zip'), next(f for f in sys.argv[2:] if f.endswith('.js'))))
