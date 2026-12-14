# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from flasharchive import core, saves


class SaveTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(core, 'DATA', self.root))
        self.movie = self.root / 'games' / 'test-game' / 'game.swf'
        self.movie.parent.mkdir(parents=True)
        self.movie.write_bytes(b'fixture')

    def write(self, root, relative, content=b'original progress'):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def key(self, game_id='test-game'):
        return saves.key_path(saves.movie_url(game_id)) / 'progress.sol'

    def test_migration_revision_reset_and_reinstall(self):
        legacy = self.write(self.root / 'saves',
                            saves.key_path(self.movie.resolve().as_uri()) / 'progress.sol')
        directory = saves.prepare('test-game', self.movie)
        current = directory / self.key()
        self.assertEqual(current.read_bytes(), legacy.read_bytes())
        current.write_bytes(b'new progress')
        revision = self.movie.with_name('a' * 64 + '.swf')
        revision.write_bytes(b'new revision')
        self.assertEqual(saves.prepare('test-game', revision), directory)
        self.assertEqual(current.read_bytes(), b'new progress')
        self.movie.unlink()
        revision.unlink()
        self.assertEqual(current.read_bytes(), b'new progress')
        backup = saves.reset('test-game')
        self.assertTrue(backup.is_file())
        self.assertFalse(current.exists())
        saves.prepare('test-game', self.movie)
        self.assertFalse(current.exists())
        self.assertTrue(legacy.is_file())
        count, _ = saves.import_backup('test-game', backup)
        self.assertEqual(count, 1)
        self.assertEqual(current.read_bytes(), b'new progress')

    def test_export_import_isolated_and_portable(self):
        one = saves.prepare('test-game', self.movie)
        two = saves.prepare('other-game', self.movie)
        self.write(one, self.key(), b'one')
        other = self.write(two, self.key('other-game'), b'two')
        target = self.root / 'portable.zip'
        self.assertEqual(saves.export_backup('test-game', target), 1)
        with self.assertRaisesRegex(ValueError, 'another game'):
            saves.import_backup('other-game', target)
        self.assertEqual(other.read_bytes(), b'two')
        new_profile = self.root / 'new profile'
        with patch.object(core, 'DATA', new_profile):
            count, backup = saves.import_backup('test-game', target)
            self.assertEqual(count, 1)
            self.assertIsNone(backup)
            self.assertEqual((saves.directory('test-game') / self.key()).read_bytes(), b'one')

    def test_alias_migration_preserves_original(self):
        alias = 'local-' + 'a' * 64
        directory = saves.prepare(alias, self.movie)
        original = self.write(directory, self.key(alias))
        result = saves.prepare('test-game', self.movie, aliases=(alias,))
        self.assertEqual((result / self.key()).read_bytes(), original.read_bytes())
        self.assertTrue(original.is_file())

    def test_invalid_backup_leaves_current_progress(self):
        directory = saves.prepare('test-game', self.movie)
        current = self.write(directory, self.key(), b'keep')
        target = self.root / 'invalid.zip'
        for name in ('data/../escape.sol', 'data/CON.sol', 'data/a\\escape.sol', 'data/a.txt'):
            with self.subTest(name=name):
                with zipfile.ZipFile(target, 'w') as archive:
                    archive.writestr('manifest.json', json.dumps({'format': 1, 'game_id': 'test-game'}))
                    # ZipInfo normalizes separators on Windows when writing.
                    # Write a neutral name, then mutate both ZIP headers to test raw input.
                    archive.writestr(name.replace('\\', '~'), b'bad')
                if '\\' in name:
                    raw = target.read_bytes()
                    neutral = name.replace('\\', '~').encode('ascii')
                    self.assertEqual(raw.count(neutral), 2)
                    target.write_bytes(raw.replace(neutral, name.encode('ascii')))
                    with zipfile.ZipFile(target) as archive:
                        self.assertEqual(archive.infolist()[1].orig_filename, name)
                with self.assertRaises(ValueError):
                    saves.import_backup('test-game', target)
                self.assertEqual(current.read_bytes(), b'keep')
        with zipfile.ZipFile(target, 'w') as archive:
            archive.writestr('manifest.json', json.dumps({'format': 1, 'game_id': 'test-game'}))
            archive.writestr('data/Path/x.sol', b'bad')
            archive.writestr('data/path/y.sol', b'bad')
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            saves.import_backup('test-game', target)
        self.assertEqual(current.read_bytes(), b'keep')
        target.write_bytes(b'invalid archive')
        with self.assertRaises(ValueError):
            saves.import_backup('test-game', target)
        self.assertEqual(current.read_bytes(), b'keep')

    def test_interrupted_replacement_recovery(self):
        directory = saves.prepare('test-game', self.movie)
        current = self.write(directory, self.key())
        previous = directory.parent / '.previous-test'
        directory.rename(previous)
        saves.recover('test-game')
        self.assertTrue(current.is_file())
        self.assertFalse(previous.exists())

    def test_unknown_files_prevent_destructive_reset(self):
        directory = saves.prepare('test-game', self.movie)
        unknown = self.write(directory, 'notes.txt', b'preserve')
        with self.assertRaisesRegex(ValueError, 'Unexpected file'):
            saves.reset('test-game')
        self.assertEqual(unknown.read_bytes(), b'preserve')

    def test_invalid_identifier(self):
        for value in ('../test', 'C:/test', '', 'a' * 101):
            with self.assertRaises(ValueError):
                saves.directory(value)
