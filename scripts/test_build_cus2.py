#!/usr/bin/env python3
"""Tests for scripts/build_cus2.py with small synthetic packs; no network.   Run: python3 scripts/test_build_cus2.py"""
import contextlib, hashlib, io, json, os, shutil, sys, tempfile, unittest, zipfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_cus2 as B  # noqa: E402

DEP = '[[dependencies.%s]]\nmodId="%s"\ntype="required"\nversionRange="%s"\nside="%s"\n'


def jar(mod=None, deps=(), nested=None, extra=None):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z:
        if mod:
            z.writestr('META-INF/neoforge.mods.toml', 'modLoader="javafml"\nloaderVersion="[4,)"\n[[mods]]\nmodId="%s"\n' % mod
                       + ''.join(DEP % ((mod,) + d) for d in deps))
        if nested:                                              # some real jars keep them in META-INF/jars/
            z.writestr('META-INF/jars/in.jar', nested)
            z.writestr('META-INF/jarjar/metadata.json', '{"jars":[{"path":"META-INF/jars/in.jar"}]}')
        for k, v in (extra or {}).items():
            z.writestr(k, v)
    return b.getvalue()


NEO = [('neoforge', '[21.1.248,)', 'BOTH'), ('minecraft', '[1.21,1.21.1)', 'BOTH')]
VARS = 'A comment\nMINECRAFT_VERSION=1.21.1\nMODLOADER=NeoForge\nMODLOADER_VERSION=21.1.268\nJAVA_ARGS="-Xmx4G"\n'


def files():
    return {'mods/a.jar': jar('a', NEO), 'config/a.toml': b'x=1', 'variables.txt': VARS.encode()}


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        self.stage = os.path.join(self.d, 'stage')
        self.log = io.StringIO()
        c = contextlib.redirect_stdout(self.log)
        c.__enter__()
        self.addCleanup(c.__exit__, None, None, None)

    def zip(self, fs, name='p.zip'):
        p = os.path.join(self.d, name)
        with zipfile.ZipFile(p, 'w') as z:
            for k, v in fs.items():
                z.writestr(k, v)
        return p

    def staged(self):
        return sorted(os.path.relpath(os.path.join(dp, f), self.stage) for dp, _, fns in os.walk(self.stage) for f in fns)

    def server(self, fs):
        return B.finish('serverpack', self.stage, B.build_serverpack(self.zip(fs), self.stage))

    def refused(self, fs, text):
        with self.assertRaises(B.BuildError) as e:
            self.server(fs)
        self.assertIn(text, str(e.exception))

    # ---- the server pack
    def test_serverpack_takes_the_pack_and_leaves_the_rest(self):
        fs = files()
        fs.update({'start.sh': b's', 'server.properties': b'p', 'libraries/x.jar': b'l', 'world/level.dat': b'w',
                   'mods/b.jar.disabled': b'd', 'config/a.toml.bak': b'o', 'config/a.json.bak.17': b'o', 'eula.txt': b'e'})
        r = self.server(fs)
        self.assertEqual(self.staged(), ['config/a.toml', 'mods/a.jar'])
        self.assertEqual((r['version'], r['jars'], r['files'], r['neoforge_min']), ('13.9.0', 1, 2, '21.1.248'))

    def test_one_wrapping_folder_is_removed(self):
        self.server({'My Pack 13/' + k: v for k, v in files().items()})
        self.assertEqual(self.staged(), ['config/a.toml', 'mods/a.jar'])

    def test_unsafe_paths_are_refused_before_anything_is_written(self):
        for bad in ('../evil', '/etc/x', 'mods/../../x.jar', 'C:/x', 'mods\\..\\x', 'config//x', 'config/a\nrm.toml'):
            self.assertFalse(B.safe_path(bad), bad)
        self.refused(dict(files(), **{'config/../../evil.txt': b'x'}), 'unsafe path')
        self.assertFalse(os.path.exists(self.stage))
        i = zipfile.ZipInfo('config/link')
        i.external_attr = 0o120777 << 16
        p = self.zip(files())
        with zipfile.ZipFile(p, 'a') as z:
            z.writestr(i, '/etc/passwd')
        self.assertIn('unsafe path', str(B.build_serverpack(p, self.stage)))

    def test_unknown_folder_and_wrong_loader_are_refused(self):
        self.refused(dict(files(), **{'mystery/x': b'1'}), 'does not know whether')
        self.refused(dict(files(), **{'variables.txt': VARS.replace('21.1.268', '21.1.100').encode()}), '21.1.100')

    def test_bad_mods_are_refused(self):
        self.refused(dict(files(), **{'mods/a2.jar': jar('a')}), 'there twice')
        self.refused(dict(files(), **{'mods/f.jar': jar(extra={'fabric.mod.json': '{}'})}), 'a Fabric mod')
        self.refused(dict(files(), **{'mods/f.jar': jar(extra={'META-INF/mods.toml': ''})}), 'an old Forge mod')
        self.refused(dict(files(), **{'mods/f.jar': b'not a zip'}), 'not a readable jar')
        self.refused(dict(files(), **{'mods/c.jar': jar('c', [('lib', '', 'BOTH')])}), "needs the mod 'lib'")
        self.refused(dict(files(), **{'mods/c.jar': jar('c', [('minecraft', '[1.20.1]', 'BOTH')])}), 'needs minecraft')
        self.refused(dict(files(), **{'mods/c.jar': jar('c', [('neoforge', '[21.1.250,)', 'BOTH')])}), 'correct PACKS')

    def test_jar_in_jar_and_client_side_needs(self):
        fs = dict(files(), **{'mods/c.jar': jar('c', [('lib', '', 'BOTH'), ('gui', '', 'CLIENT')], nested=jar('lib')),
                              'mods/z.jar': jar('z', [('minecraft', '[1.21,1.21z)', 'BOTH')])})
        self.assertEqual(self.server(fs)['jars'], 3)

    def test_client_only_jars_are_left_out(self):
        side = [('neoforge', '[21.1.1,)', 'CLIENT'), ('minecraft', '', 'CLIENT')]
        r = self.server(dict(files(), **{'mods/skin.jar': jar('skin', side), 'mods/auth.jar': jar('neo_auth')}))
        self.assertEqual(r['left_out_jars'], ['auth.jar', 'skin.jar'])
        self.assertEqual(self.staged(), ['config/a.toml', 'mods/a.jar'])

    def test_compare_mods(self):
        t = '\n'.join(B.compare_mods({'a': 'a2.jar', 'n': 'n.jar', 's': 's.jar'}, {'a': 'a1.jar', 'g': 'g.jar', 's': 's.jar'}))
        self.assertIn('1 new, 1 gone, 1 other version, 1 the same', t)
        self.assertIn('a: a1.jar -> a2.jar', t)

    def test_the_wrong_file_is_refused_by_the_pin(self):
        with mock.patch.dict(os.environ, SERVERPACK=self.zip(files()), SOURCE='serverpack', STAGE=self.stage):
            self.assertEqual(B.main(), 1)
        self.assertIn('is not the pinned file', self.log.getvalue())
        self.assertFalse(os.path.exists(self.stage))

    # ---- the .mrpack
    def entry(self, path, data, server='required', **kw):
        cache = os.path.join(self.d, 'cache')
        os.makedirs(cache, exist_ok=True)
        sha = hashlib.sha512(data).hexdigest()
        with open(os.path.join(cache, sha[:40]), 'wb') as f:
            f.write(data)
        return dict({'path': path, 'hashes': {'sha512': sha}, 'fileSize': len(data), 'env': {'server': server},
                     'downloads': ['https://cdn.modrinth.com/x']}, **kw)

    def mrpack(self, entries, over=None, **idx):
        d = dict({'formatVersion': 1, 'game': 'minecraft', 'versionId': '12.0.0', 'files': entries,
                  'dependencies': {'minecraft': '1.21.1', 'neoforge': '21.1.234'}}, **idx)
        p = self.zip(dict(over or {}, **{'modrinth.index.json': json.dumps(d)}), 'p.mrpack')
        return B.build_mrpack(p, self.stage, os.path.join(self.d, 'cache'))

    def test_mrpack_selection_and_overrides(self):
        a = jar('a', [('neoforge', '[21.1.238,)', 'BOTH')])
        errs = self.mrpack([self.entry('mods/a.jar', a), self.entry('mods/c.jar', b'c', 'unsupported'),
                            self.entry('resourcepacks/r.zip', b'r'), self.entry('shaderpacks/s.zip', b's')],
                           {'overrides/config/x.toml': 'both', 'overrides/config/x.toml.bak': 'old',
                            'overrides/mods/b.jar': jar('b'), 'server-overrides/config/x.toml': 'server'})
        self.assertEqual(self.staged(), ['config/x.toml', 'mods/a.jar', 'mods/b.jar'])
        self.assertEqual(open(os.path.join(self.stage, 'config/x.toml')).read(), 'server')
        self.assertEqual(B.finish('mrpack', self.stage, errs)['neoforge_min'], '21.1.238')

    def test_mrpack_refusals(self):
        ok = self.entry('mods/a.jar', b'a')
        for bad, text in ((dict(ok, path='../a.jar'), 'unsafe path'), (dict(ok, path='bin/a'), 'does not know'),
                          (dict(ok, hashes={}), 'no sha512'), (dict(ok, downloads=['http://evil/x']), 'allowed host')):
            with self.assertRaises(B.BuildError) as e:
                self.mrpack([bad])
            self.assertIn(text, str(e.exception))
        with self.assertRaises(B.BuildError):
            self.mrpack([ok, dict(ok)])
        with self.assertRaises(B.BuildError):
            self.mrpack([ok], versionId='11.0.0')
        with self.assertRaises(B.BuildError):
            self.mrpack([ok], dependencies={'minecraft': '1.21.1', 'neoforge': '1'})
        self.assertTrue(self.mrpack([ok], {'overrides/mods/a.jar': 'dup'}))

    def test_download_refuses_wrong_content(self):
        src, dst = self.zip(files()), os.path.join(self.d, 'out')
        size, sha = os.path.getsize(src), B.digest(src)
        with mock.patch.dict(os.environ, SLEEP='0'):
            B.download('file://' + src, dst, size, sha)
            for s, h in ((size + 1, sha), (size, '0' * 128)):
                with self.assertRaises(B.BuildError):
                    B.download('file://' + src, dst + '2', s, h, tries=2)
        self.assertFalse(os.path.exists(dst + '2') or os.path.exists(dst + '2.part'))


if __name__ == '__main__':
    unittest.main()
