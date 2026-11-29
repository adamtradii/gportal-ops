#!/usr/bin/env python3
"""Crew mod compatibility gate (failsafe 4): does the crew jar the server runs today (saved in keep/ by `tfg_ftp.py save`)
find every TFC member it calls in the TFC that the NEW pack bundles inside TerraFirmaGreg-Core (stage/mods)?

Same check as tfgworkers' api-check.yml (scripts/crew_api_check.py is a vendored copy of its lab/api_check.py): the TFC jar is
the Core jar's META-INF/jarjar/*tfc*/*terrafirmacraft* jar, else the Core jar itself. Needs javap (JDK).
Writes crew-gate.txt (first word ok | missing | nojar | error) and exits 0 ok, 1 missing members, 2 cannot check.
"""
import glob, os, re, subprocess, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
STAGE = os.environ.get('STAGE', 'stage')


def out(word, text, rc):
    open('crew-gate.txt', 'w').write('%s %s\n' % (word, text))
    print('crew gate: %s %s' % (word, text), flush=True)
    p = os.environ.get('GITHUB_STEP_SUMMARY')
    if p:
        open(p, 'a').write('### Crew mod check against the new pack: **%s**\n%s\n' % (word.upper(), text))
    return rc


def main():
    crews = sorted(glob.glob('keep/mods/tfgcrew*.jar'))
    if not crews:
        return out('nojar', 'no crew jar (mods/tfgcrew*.jar) was saved from the server', 2)
    cores = sorted(f for f in glob.glob(os.path.join(STAGE, 'mods', '*.jar'))
                   if re.match(r'(?i)terrafirmagreg-core', os.path.basename(f)))
    if len(cores) != 1:
        return out('error', 'expected one TerraFirmaGreg-Core jar in the new pack, found %d' % len(cores), 2)
    core = cores[0]
    tfc = core
    with zipfile.ZipFile(core) as z:
        inner = [n for n in z.namelist() if n.startswith('META-INF/jarjar/') and n.endswith('.jar')
                 and re.search(r'(?i)terrafirmacraft|tfc', os.path.basename(n))]
        if inner:
            os.makedirs('crewgate', exist_ok=True)
            tfc = os.path.join('crewgate', os.path.basename(inner[0]))
            open(tfc, 'wb').write(z.read(inner[0]))
    lines = []
    rc_all = 0
    for crew in crews:
        r = subprocess.run([sys.executable, os.path.join(HERE, 'crew_api_check.py'), crew, tfc],
                           capture_output=True, text=True)
        txt = r.stdout + r.stderr
        print(txt, flush=True)
        res = [l for l in txt.splitlines() if l.startswith(('RESULT', 'MISSING'))]
        if not any(l.startswith('RESULT') for l in res):
            return out('error', '%s: the check did not run (%s)' % (os.path.basename(crew), txt.strip()[-300:]), 2)
        lines.append('%s vs %s (TFC %s): %s' % (os.path.basename(crew), os.path.basename(core),
                                                 os.path.basename(tfc), '; '.join(res[:30])))
        rc_all = max(rc_all, 1 if r.returncode else 0)
    return out('missing' if rc_all else 'ok', '\n'.join('- ' + l for l in lines), rc_all)


if __name__ == '__main__':
    sys.exit(main())
