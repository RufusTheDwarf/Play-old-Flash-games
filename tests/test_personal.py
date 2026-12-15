# SPDX-License-Identifier: GPL-3.0-or-later
import json
import lzma
from pathlib import Path
import tempfile
import unittest
import zlib

from launcher.flasharchive import core
from scripts import prepare_personal as tool

MOVIE = bytes.fromhex('465753061200000008000001010040000000')


class PersonalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.source = self.base / 'input'
        self.source.mkdir()
        self.out = self.base / 'library'

    def test_signatures_deduplication_and_dry_run(self):
        raw = MOVIE[:3] + b'\r' + MOVIE[4:]
        (self.source / 'a.swf').write_bytes(raw)
        (self.source / 'b.SWF').write_bytes(raw)
        (self.source / 'c.swf').write_bytes(b'CWS' + raw[3:8] + zlib.compress(raw[8:]))
        stream = lzma.compress(raw[8:], format=lzma.FORMAT_ALONE)
        header = b'ZWS' + raw[3:8] + (len(stream) - 13).to_bytes(4, 'little')
        (self.source / 'd.swf').write_bytes(header + stream[:5] + stream[13:])
        (self.source / 'e.swf').write_bytes(raw[:-1])
        (self.source / 'f.swf').write_bytes(b'not a movie')
        (self.source / 'g.swf').write_bytes(raw + b'junk')
        summary = tool.prepare([self.source], self.out, dry=True)
        self.assertFalse(self.out.exists())
        self.assertEqual((summary['movies'], summary['duplicates'], summary['invalid']), (1, 3, 3))
        self.assertEqual(tool.prepare([self.source], self.out), summary)
        before = (self.out / 'manifest.json').read_bytes()
        self.assertEqual(tool.prepare([self.source], self.out), summary)
        self.assertEqual((self.out / 'manifest.json').read_bytes(), before)
        self.assertEqual((self.source / 'e.swf').read_bytes(), raw[:-1])

    def test_resources_inventory_and_variants(self):
        game = self.source / 'first.swf'
        game.write_bytes(MOVIE)
        (self.source / 'inventory.csv').write_text(
            f'title;sha256;year\nPrivate title;{core.digest(game)};2006\n', encoding='utf-8')
        levels = self.source / 'levels'
        levels.mkdir()
        (levels / 'one.swf').write_bytes(MOVIE)
        (levels / 'two.xml').write_bytes(b'<level/>')
        (levels / 'gamedata').mkdir()
        (levels / 'gamedata/three.swf').write_bytes(MOVIE)
        (levels / 'backup.sol').write_bytes(b'save')
        (levels / 'player.exe').write_bytes(b'ignored')
        tool.prepare([self.source], self.out)
        item = tool.read(self.out / 'manifest.json', {})['games'][0]
        self.assertEqual((item['title'], item['year']), ('Private title', 2006))
        self.assertEqual([i['path'] for i in item['support']], ['levels/one.swf', 'levels/two.xml', 'levels/gamedata/three.swf'])
        self.assertEqual(item['frames'], 1)
        other = self.base / 'private-title.swf'
        other.write_bytes(MOVIE[:3] + b'\x08' + MOVIE[4:])
        self.assertEqual(tool.prepare([other], self.out)['movies'], 2)
        self.assertFalse(list(self.out.rglob('*.sol')))
        self.assertFalse(list(self.out.rglob('*.exe')))
        self.assertEqual(tool.read(self.out / 'candidates.json', {})['games'], [])
        with self.assertRaises(ValueError):
            tool.prepare([self.base], self.out)

    def test_incremental_duplicate_and_exclusion(self):
        original = self.source / 'a.swf'
        original.write_bytes(MOVIE)
        second = self.source / 'b.swf'
        second.write_bytes(MOVIE)
        tool.prepare([original], self.out)
        self.assertEqual(tool.prepare([second], self.out)['duplicates'], 1)
        core.atomic_json(self.out / 'metadata/edits.json', {core.digest(original): {'exclude': 'Animation'}})
        self.assertEqual(tool.prepare([original], self.out)['movies'], 0)
        self.assertEqual(original.read_bytes(), MOVIE)

    def test_reviews_are_separate(self):
        movie = self.source / 'test.swf'
        movie.write_bytes(MOVIE)
        tool.prepare([movie], self.out)
        game = tool.read(self.out / 'manifest.json', {})['games'][0]
        game.update(creator='Fixture', identification='fixture', compatibility=dict(status='partial', platform='test',
                                                          ruffle_version='test', notes='Test fixture'))
        game['thumbnail'] = dict(sha256='a' * 64, kind='thumbnail')
        game['media'] = [dict(sha256='b' * 64, kind='gameplay')]
        review = dict(source_url='https://example.com/fixture', reuse_rights='authorized',
                      rights=dict(status='authorized', evidence='Synthetic fixture'),
                      image_evidence={'a' * 64: 'Test image'})
        approvals = {game['sha256']: review}
        self.assertFalse(list(tool.candidates([game], approvals)))
        review['image_evidence']['b' * 64] = 'Second test image'
        self.assertEqual(len(list(tool.candidates([game], approvals))), 1)
        self.assertNotIn('download_url', json.dumps(game))
