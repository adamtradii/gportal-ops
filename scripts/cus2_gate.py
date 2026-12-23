#!/usr/bin/env python3
"""Is the G-Portal server ready for Create Ultimate Selection 2? Read-only, except `begin`.

The panel must have switched the server to NeoForge on Minecraft 1.21.1 first. The runtime is outside the FTP tree, so the
proof is logs/latest.log of the owner's first start: the loader's first line there names its version, e.g.
  ... ModLauncher running: args [--launchTarget, forgeserver, --fml.neoForgeVersion, 21.1.268, --fml.fmlVersion, 4.0.42,
      --fml.mcVersion, 1.21.1, ...]            (read from real NeoForge 21.1.234/238/268 server logs, 2026-12-23)
A Forge server writes --fml.forgeVersion instead. No readable proof = refused. Never a guess.

Subcommands: check   prints READY / NOT READY + every reason; exit 0 = ready, 1 = not
             begin   (install only, right before the wipe) writes the marker "<version> INSTALLING", so tfg-update.yml's
                     guard already protects a half-finished install
Environment: the FTP variables of tfg_ftp.py, SOURCE (serverpack|mrpack), WIPE_WORLD, SERVER_STOPPED=true (the owner says
he pressed Stop, for a log that does not show it). Tests: python3 scripts/test_cus2_gate.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tfg_ftp as F  # noqa: E402
from build_cus2 import MINECRAFT, PACKS  # noqa: E402
from build_pack import version_key  # noqa: E402

LOG = 'logs/latest.log'
FIRST_START = ('In the G-Portal panel pick Minecraft 1.21.1 with NeoForge %s, press Start once, wait until the console says '
               'Done, press Stop, then run this again.')


def on(name):
    return os.environ.get(name, '').strip().lower() == 'true'


def parse_log(text):
    """{'neoforge','minecraft','forge','when','stopped'} from a latest.log; a version is None when the log does not say."""
    lines = text.replace('\r', '').split('\n')
    launch = next((l for l in lines if 'ModLauncher running: args' in l), '')

    def arg(name):
        m = re.search(re.escape('--fml.' + name) + r',? +([0-9][^,\]\s]*)', launch)
        return m.group(1) if m else None
    when = re.match(r'\[([^\]]+)\]', launch)
    stop = max((i for i, l in enumerate(lines) if re.search(r'Stopping (the )?server\b|All dimensions are saved', l)),
               default=-1)
    # "You need to agree to the EULA" / a crash before the world loads: that process has ended too
    dead = any('You need to agree to the EULA' in l or 'Crash report saved to' in l for l in lines)
    return {'neoforge': arg('neoForgeVersion'), 'minecraft': arg('mcVersion'), 'forge': arg('forgeVersion'),
            'when': when.group(1) if when else '?', 'stopped': stop >= 0 or dead,
            'new_world': 'No existing world data, creating new world' in text}


def judge(log, pack, tfg_marker, stopped_said, wipe_world, level_name, world, world_name=''):
    """(errors, warnings) - pure. log: parse_log() result, or 'absent'/'error'. tfg_marker/world: 'ok'|'absent'|'error'."""
    errs, warns = [], []
    start = FIRST_START % pack['neoforge']
    if log == 'absent':
        errs.append('there is no %s on the server: it has not been started since the switch, or Java never launched. %s If it '
                    'does not start, run "Server file" with action put, path eula.txt, content eula=true, and use Verify '
                    'Game Files in the panel.' % (LOG, start))
    elif log == 'error':
        errs.append('%s could not be read over FTP, so nothing proves the server is on NeoForge. Run this again.' % LOG)
    elif log['neoforge'] is None or log['minecraft'] is None:
        errs.append('%s does not come from a NeoForge server%s. %s' % (
            LOG, ' (it is Forge %s, Minecraft %s)' % (log['forge'], log['minecraft']) if log['forge'] else
            ' (no loader version line in it)', start))
    else:
        if log['minecraft'] != MINECRAFT:
            errs.append('the server runs Minecraft %s, the pack needs %s. %s' % (log['minecraft'], MINECRAFT, start))
        elif not log['neoforge'].startswith('21.1.') or version_key(log['neoforge']) < version_key(pack['neoforge_min']):
            errs.append('the server runs NeoForge %s, but mods of this pack need %s or newer (21.1.x). %s' % (
                log['neoforge'], pack['neoforge_min'], start))
        elif log['neoforge'] != pack['neoforge']:
            warns.append('the server runs NeoForge %s, the pack names %s; its mods accept %s or newer' % (
                log['neoforge'], pack['neoforge'], pack['neoforge_min']))
        if not log['stopped']:
            t = ('the log does not show that the server was stopped. Installing under a running server breaks the pack and can '
                 'bring a deleted world back: press Stop in the panel')
            if stopped_said:
                warns.append('the log shows no stop; going on because server_stopped=true')
            else:
                errs.append(t + '. If it IS stopped, run again with server_stopped=true.')
    if tfg_marker == 'ok':
        errs.append('.tfg-version is still on the server, so the panel did not empty it: TerraFirmaGreg files would be mixed '
                    'with this pack. Check the switch in the panel; if it is right, delete .tfg-version with "Server file" and '
                    'run again.')
    elif tfg_marker == 'error':
        errs.append('.tfg-version could not be read (network). Run this again.')
    if wipe_world:
        if level_name is None:
            errs.append('wipe_world=true, but server.properties could not be read to see which folder is the world.')
        elif level_name != (world_name or 'world'):
            errs.append('wipe_world=true would delete %s, but this server\'s world is %r (level-name). Nothing is deleted on a '
                        'guess: run again with world_name=%s if that world may go.' % (
                            repr(world_name) if world_name else 'only world, world_nether and world_the_end', level_name,
                            level_name))
        elif world_name and not (isinstance(log, dict) and log.get('new_world')):
            errs.append('the last start did not create %r as a new world, so it may be one that people played on. It is not '
                        'deleted.' % world_name)
    elif world == 'ok':
        warns.append('there is a world on the server already. If it is the one the empty first start made, it was made WITHOUT '
                     'the pack\'s mods (no modded biomes or ores near spawn): install with wipe_world=true to get a new one.')
    return errs, warns


def read(remote):
    """(state, text) of one server file."""
    st, _ = F.fetch(remote, 'gate.tmp')
    text = open('gate.tmp', errors='replace').read() if st == 'ok' else ''
    if os.path.exists('gate.tmp'):
        os.remove('gate.tmp')
    return st, text


def cmd_check():
    pack = PACKS[os.environ.get('SOURCE') or 'serverpack']
    st, text = read(LOG)
    log = parse_log(text) if st == 'ok' else st
    if st == 'ok':
        F.say('%s: started %s, NeoForge %s, Minecraft %s, Forge %s, shows a stop: %s' % (
            LOG, log['when'], log['neoforge'], log['minecraft'], log['forge'], log['stopped']))
    st, text = read('server.properties')
    m = re.search(r'(?m)^level-name=(.*?)\s*$', text)
    level = None if st == 'error' else (m.group(1) if m else '') or 'world'
    tfg, _ = read('.tfg-version')
    mst, marker = read(F.CUS2_MARKER)
    world, _ = read('%s/level.dat' % level) if level else ('error', '')
    F.say('level-name: %s; world on the server: %s; .tfg-version: %s; %s: %s' % (
        level, world, tfg, F.CUS2_MARKER, marker.strip() if mst == 'ok' else mst))
    if world == 'ok':                                      # what is in it, before anybody deletes it
        for d in (level, level + '/playerdata'):
            names = F.listing(d)
            F.say('%s holds: %s' % (d, 'could not be listed' if names is None else ', '.join(sorted(names)) or 'nothing'))
    errs, warns = judge(log, pack, tfg, on('SERVER_STOPPED'), on('WIPE_WORLD'), level, world,
                        os.environ.get('WORLD_NAME', '').strip())
    for w in warns:
        F.gha('warning', w)
    for e in errs:
        F.gha('error', e)
    F.say('READY for Create Ultimate Selection 2 %s' % pack['version'] if not errs else 'NOT READY; nothing was changed')
    F.summary('## %s: Create Ultimate Selection 2 %s\n%s' % (
        'READY' if not errs else 'NOT READY (nothing was changed)', pack['version'],
        '\n'.join(['- ' + e for e in errs] + ['- note: ' + w for w in warns])))
    return 1 if errs else 0


def cmd_begin():
    with open('begin.txt', 'w') as f:
        f.write('%s INSTALLING' % PACKS[os.environ.get('SOURCE') or 'serverpack']['version'])
    if F.put_verified('begin.txt', F.CUS2_MARKER):
        F.say('%s written (install started)' % F.CUS2_MARKER)
        return 0
    F.gha('error', 'could not write %s; the server does not accept files. Nothing was deleted.' % F.CUS2_MARKER)
    return 1


if __name__ == '__main__':
    cmds = {'check': cmd_check, 'begin': cmd_begin}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        sys.exit('usage: cus2_gate.py %s' % '|'.join(cmds))
    sys.exit(cmds[sys.argv[1]]())
