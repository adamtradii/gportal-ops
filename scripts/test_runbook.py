#!/usr/bin/env python3
"""docs/airbase/RUNBOOK.md against the code and the pack it describes.   Run: python3 scripts/test_runbook.py
Once pack/datapacks/airbase_terrain.zip is in the repo, the last test asks that the run book was refreshed for exactly
that zip: no FILL IN mark left, its sha256 in the table, and every message the pack can print in the run book."""
import hashlib
import os
import re
import tempfile
import unittest
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FLOWS = os.path.join(ROOT, '.github', 'workflows')
FINAL = os.path.join(ROOT, 'pack', 'datapacks', 'airbase_terrain.zip')


def read(*parts):
    with open(os.path.join(ROOT, *parts), encoding='utf-8') as f:
        return f.read()


BOOK = read('docs', 'airbase', 'RUNBOOK.md')
FLAT = ' '.join(BOOK.split())
CARD = BOOK.split('\n## 1. ')[1].split('\n## 2. ')[0]


def messages(path):
    """What the pack can say, without the "[Airbase] " in front."""
    out = set()
    with zipfile.ZipFile(path) as z:
        for n in z.namelist():
            if n.endswith('.mcfunction'):
                out.update(re.findall(r'\bsay \[Airbase\] (.+)', z.read(n).decode('utf-8')))
    return out


def missing(path, book=FLAT):
    """Why the run book does not fit this zip: a list, empty when it does."""
    out = ['a FILL IN mark is left'] if re.search(r'\[FILL IN\](?!\*\* only the final)', book) else []     # not the legend
    with open(path, 'rb') as f:
        if hashlib.sha256(f.read()).hexdigest() not in book:
            out.append('the sha256 of the zip')
    for text in sorted(messages(path)):
        if re.match(r'check failed: |step \S+ did not finish', text):       # one line for each block or step
            parts = ['check failed: <what>' if text.startswith('check') else 'step <name> did not finish']
        else:                                                  # the fixed words, sentence by sentence
            parts = [s for p in re.split(r'\$\(\w+\)|@s\b', text) for s in re.split(r'(?<=[.:;?)])\s+|\s+(?=\()', p)]
        if any(len(p.strip()) >= 12 and p.strip() not in book for p in parts):
            out.append('the message "%s"' % text)
    return out


class RunBook(unittest.TestCase):
    def test_every_result_of_the_upload_is_in_the_table(self):
        code = read('scripts', 'datapack_ftp.py')
        titles = set(re.findall(r"finish\(\s*'([^'%]+)", code)) | set(re.findall(r"'## ([^'%\\]+)", code))
        self.assertGreater(len(titles), 9)
        table = BOOK.split('### 3.3 ')[1].split('\n## ')[0]
        for t in titles:
            self.assertIn('`' + t.strip(), table)
        self.assertIn('no result heading at all', table)

    def test_links_go_to_workflows_of_that_name(self):
        links = re.findall(r'\[([^\]]+)\]\(https://github\.com/adamtradii/gportal-ops/actions/workflows/([^)]+)\)', BOOK)
        self.assertGreaterEqual(len(links), 6)
        for name, file in links:
            with open(os.path.join(FLOWS, file), encoding='utf-8') as f:
                self.assertIn('\nname: %s\n' % name, '\n' + f.read())

    def test_every_change_of_the_world_on_the_card_has_a_backup_before_it(self):
        run, wheels = CARD.split('**The floating wheels by hand')
        for part, backup, change in ((run, 'Make a NEW backup', '/function terra:start\n'),
                                     (wheels, 'a finished backup comes first', '/kill @e')):
            self.assertIn(change, part)
            self.assertLess(part.index(backup), part.index(change))
        self.assertLess(run.index('"pack is loaded"'), run.index('/function terra:start\n'))
        self.assertLess(run.index('/function terra:start\n'), run.index('/save-all flush'))
        typed = set(re.findall(r'(?m)^ +(/\S+)', CARD)) | set(re.findall(r'[Tt]ype `(/\S+)', CARD))
        self.assertEqual(typed, {'/function', '/kill', '/save-all'})

    def test_nothing_advises_to_print_the_raw_log_or_the_settings_file(self):
        for m in re.finditer(r'`get`', FLAT):
            self.assertNotRegex(FLAT[m.start():m.start() + 60], r'\.log|server\.properties')
        self.assertNotRegex(FLAT, r'(?:[0-9]{1,3}\.){3}[0-9]{1,3}')          # and no network address

    def test_every_source_that_is_named_exists(self):
        text, sources = BOOK.split('\n## 8. ')[0], BOOK.split('\n## 8. ')[1]
        have = set(re.findall(r'\*\*(S[0-9]+[a-z]?)\*\*', sources))
        used = {s for mark in re.findall(r'\[[^\[\]]*V: ([^\[\]]*)\]', text) for s in re.findall(r'\bS[0-9]+[a-z]?\b', mark)}
        self.assertGreater(len(used), 15)
        self.assertEqual(used - have, set())

    def test_a_run_book_that_was_not_refreshed_is_noticed(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'x.zip')
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('data/terra/function/start.mcfunction',
                           'execute if score a b matches 1 run return run say [Airbase] Already built. Nothing to do.\n'
                           '$say [Airbase] In the work area: @s at $(x) $(y) $(z)\nsay [Airbase] check failed: torch at 1 2 3\n'
                           'say [Airbase] Something nobody wrote down has happened.\n')
            with open(path, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            news = 'the message "Something nobody wrote down has happened."'
            self.assertEqual(missing(path, FLAT + ' [FILL IN]'), ['a FILL IN mark is left', 'the sha256 of the zip', news])
            self.assertEqual(missing(path, FLAT.replace('[FILL IN]', '') + sha), [news])

    @unittest.skipUnless(os.path.exists(FINAL), 'the final pack is not in the repo yet')
    def test_the_run_book_fits_the_committed_pack(self):
        self.assertTrue(messages(FINAL))
        self.assertEqual(missing(FINAL), [])


if __name__ == '__main__':
    unittest.main()
