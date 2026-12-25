#!/usr/bin/env python3
"""docs/airbase/RUNBOOK.md against the code and the pack it describes.   Run: python3 scripts/test_runbook.py
The book is closed: the airbase was uploaded and built on 24 December 2026. The pack still lies in the repository, in the
base kit and on the server, so the book has to go on fitting exactly this zip: no open mark, its sha256, and every
message that the pack can print."""
import hashlib
import json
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
HEAD, REST = BOOK.split('\n## 1. ')
CARD = REST.split('\n## 2. ')[0]
ONE_FOR_EACH = {r'check failed: ': 'check failed: <what>', r'step \S+ did not finish': 'step <name> did not finish',             # one line for each block, step or place: the book has their form
                r'Something stands in the place of the airbase: between x -?\d+ and -?\d+, z -?\d+ and -?\d+$': 'Something stands in the place of the airbase: between x <x> and <x>, z <z> and <z>'}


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
    out = ['a FILL IN mark is left'] if '[FILL IN]' in book else []
    with open(path, 'rb') as f:
        if hashlib.sha256(f.read()).hexdigest() not in book:
            out.append('the sha256 of the zip')
    for text in sorted(messages(path)):
        parts = [form for start, form in ONE_FOR_EACH.items() if re.match(start, text)]
        if not parts:                                          # the fixed words, sentence by sentence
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
                           'say [Airbase] Something nobody wrote down has happened.\n'
                           'say [Airbase] Something stands in the place of the airbase: between x -5 and 7, z 8 and 9\n'
                           'say [Airbase] Something stands in the place of the airbase: between x -5 and the pond\n')
            with open(path, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
            news = ['the message "Something nobody wrote down has happened."',
                    'the message "Something stands in the place of the airbase: between x -5 and the pond"']
            self.assertEqual(missing(path, FLAT + ' [FILL IN]'), ['a FILL IN mark is left', 'the sha256 of the zip'] + news)
            self.assertEqual(missing(path, FLAT + sha), news)

    def test_the_run_book_fits_the_committed_pack(self):
        self.assertGreater(len(messages(FINAL)), 300)
        self.assertEqual(missing(FINAL), [])

    def test_the_book_is_closed_with_the_file_that_the_kit_holds(self):
        with open(FINAL, 'rb') as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        kit = [e for e in json.loads(read('pack', 'basekit', 'manifest.json'))['entries'] if e.get('source') == 'pack/datapacks/airbase_terrain.zip']
        self.assertEqual([e['sha256'] for e in kit], [sha])
        mark = [re.match(r'Started \((pack \w+)\)', m)[1] for m in messages(FINAL) if m.startswith('Started')]
        for words in ['CLOSED: done on 24 December 2026', sha, 'run 51657554184', '12:42:41'] + mark:
            self.assertIn(words, HEAD)


if __name__ == '__main__':
    unittest.main()
