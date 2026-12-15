# SPDX-License-Identifier: GPL-3.0-or-later
import base64
import json
import os
import shutil
import stat
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from flasharchive import core, saves
from flasharchive.storage import extended, windows_length
from test_collections import ORIGINAL_SWF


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

    def old_store(self, game_id):
        return extended(self.root / 'saves' / 'games' / game_id / 'shared-objects')

    def old_key(self, game_id):
        return saves.key_path(f'file:///FlashArchive/games/{game_id}/game.swf') / 'progress.sol'

    def test_long_legacy_alias_and_redirected_profile(self):
        game_id = 'local-' + 'fe' * 32
        self.root = self.root / ('Profil déplacé 東京 ' + 'x' * 24)
        core.DATA = self.root
        # tempfile cleanup itself cannot enumerate the old tree with MAX_PATH.
        self.root.mkdir()
        self.addCleanup(shutil.rmtree, extended(self.root))
        old = self.write(self.old_store(game_id), self.old_key(game_id))
        self.assertGreater(windows_length(old), 260)
        movie = core.game_path(game_id)
        current = saves.prepare(game_id, movie) / self.key(game_id)
        self.assertLess(windows_length(current), 248)
        self.assertEqual(current.read_bytes(), old.read_bytes())
        current.write_bytes(b'newer progress')
        self.assertEqual((saves.prepare(game_id, movie) / self.key(game_id)).read_bytes(), b'newer progress')
        self.assertEqual(old.read_bytes(), b'original progress')
        recognized = saves.prepare('test-game', movie, aliases=(game_id,)) / self.key()
        self.assertEqual(recognized.read_bytes(), b'newer progress')
        target = self.root / 'sauvegarde été.zip'
        saves.export_backup(game_id, target)
        current.write_bytes(b'later')
        count, recovery = saves.import_backup(game_id, target)
        self.assertEqual(count, 1)
        self.assertEqual(current.read_bytes(), b'newer progress')
        saves.import_backup(game_id, recovery)
        self.assertEqual(current.read_bytes(), b'later')
        self.assertTrue(old.is_file())

    def test_physical_ids_are_lossless_and_disjoint(self):
        first = 'local-' + '0' * 64
        second = first[:-1] + '1'
        encoded = saves.storage_id(first)
        self.assertEqual(base64.b32decode(encoded[1:].upper() + '====').hex(), first[6:])
        ids = [first, second, encoded, 'g-' + encoded, 'a' * 100]
        self.assertEqual(len({saves.storage_id(i).casefold() for i in ids}), len(ids))
        for game_id in ids:
            path = saves.prepare(game_id, core.game_path(game_id))
            sol = self.write(path, self.key(game_id), game_id.encode())
            self.assertLess(windows_length(sol), 248)
        for game_id in ids:
            sol = saves.directory(game_id) / self.key(game_id)
            self.assertEqual(sol.read_text(), game_id)

    def test_import_repair_metadata_remove_and_reinstall(self):
        source = self.write(self.root, 'À moi 日本.swf', ORIGINAL_SWF)
        game_id = core.import_game(source)
        self.assertEqual(game_id, 'local-' + core.digest(source))
        movie = core.game_path(game_id)
        active = self.write(saves.prepare(game_id, movie), self.key(game_id))
        movie.with_name('game.json').write_bytes(b'{')
        self.assertEqual(core.import_game(source), game_id)
        self.assertEqual(core.library()[0]['id'], game_id)
        core.remove_game(game_id)
        self.assertFalse(movie.exists())
        self.assertEqual(core.import_game(source), game_id)
        self.assertEqual(saves.prepare(game_id, movie) / self.key(game_id), active)
        self.assertEqual(active.read_bytes(), b'original progress')

    def test_legacy_alias_before_first_launch_and_old_backup(self):
        alias = 'local-' + 'b' * 64
        old = self.old_store(alias)
        self.addCleanup(shutil.rmtree, extended(self.root / 'saves'))
        source = self.write(old, self.old_key(alias))
        self.write(old, self.old_key(alias).parent.parent / 'folder.sol', b'folder')
        self.write(old, 'localhost/root.sol', b'root')
        active = saves.prepare('test-game', self.movie, aliases=(alias,))
        self.assertEqual((active / self.key()).read_bytes(), source.read_bytes())
        self.assertEqual((active / self.key().parent.parent / 'folder.sol').read_bytes(), b'folder')
        self.assertEqual((active / 'localhost/root.sol').read_bytes(), b'root')
        target = self.root / 'v1.zip'
        with zipfile.ZipFile(target, 'w') as output:
            output.writestr('manifest.json', json.dumps({'format': 1, 'game_id': alias}))
            output.writestr('data/' + self.old_key(alias).as_posix(), b'v1')
        saves.import_backup(alias, target)
        self.assertEqual((saves.directory(alias) / self.key(alias)).read_bytes(), b'v1')
        self.assertEqual(source.read_bytes(), b'original progress')

    def test_corrupt_legacy_marker_does_not_resurrect_a_reset(self):
        old = self.old_store('test-game')
        old.mkdir(parents=True)
        (old.parent / 'legacy-migrated.json').write_text('{')
        ancient = self.write(self.root / 'saves', saves.key_path(self.movie.resolve().as_uri()) / 'x.sol')
        alias = self.write(saves.prepare('old-import', core.game_path('old-import')), self.key('old-import'))
        self.assertEqual(saves.files(saves.prepare('test-game', self.movie, aliases=('old-import',))), [])
        self.assertTrue(alias.is_file())
        self.assertTrue(ancient.is_file())
        self.assertEqual((old.parent / 'legacy-migrated.json').read_text(), '{')

    def test_initialized_legacy_store_has_priority_over_a_stale_alias(self):
        old = self.old_store('test-game')
        original = self.write(old, self.old_key('test-game'), b'current')
        (old.parent / 'legacy-migrated.json').write_text('{"format": 1}')
        alias = self.write(self.old_store('other'), self.old_key('other'), b'older')
        active = saves.prepare('test-game', self.movie, aliases=('other',))
        self.assertEqual((active / self.key()).read_bytes(), original.read_bytes())
        self.assertEqual(alias.read_bytes(), b'older')

    def test_interrupted_migration_retries_without_partial_data(self):
        old = self.old_store('test-game')
        first = self.write(old, self.old_key('test-game'))
        second = self.write(old, 'localhost/z.sol', b'second')
        def interrupt(source, target):
            if source.name == 'z.sol':
                target.write_bytes(b'partial')
                raise OSError(28, 'disk full')
            return copy(source, target)
        copy = saves.copy_verified
        with patch.object(saves, 'copy_verified', side_effect=interrupt):
            with self.assertRaisesRegex(OSError, 'Originals were kept'):
                saves.prepare('test-game', self.movie)
        self.assertFalse(saves.directory('test-game').exists())
        abandoned = self.write(old.parents[2], 'v2/.stage-interrupted/so/partial.sol')
        current = saves.prepare('test-game', self.movie)
        self.assertEqual((current / self.key()).read_bytes(), first.read_bytes())
        self.assertEqual((current / 'localhost/z.sol').read_bytes(), second.read_bytes())
        self.assertEqual(len(saves.files(current)), 2)
        self.assertTrue(abandoned.exists())

    def test_damaged_source_copy_and_conflict_never_publish(self):
        original = self.write(self.old_store('test-game'), self.old_key('test-game'), b'\x00\xbf\x00\x00')
        with self.assertRaisesRegex(ValueError, 'Damaged'):
            saves.prepare('test-game', self.movie)
        original.write_bytes(b'one')
        with patch.object(shutil, 'copyfileobj', side_effect=lambda src, dst: dst.write(b'truncated')):
            with self.assertRaisesRegex(ValueError, 'verification failed'):
                saves.prepare('test-game', self.movie)
        other = self.write(self.old_store('other'), self.old_key('other'), b'two')
        with self.assertRaisesRegex(ValueError, 'Conflicting'):
            saves.prepare('test-game', self.movie, aliases=('other',))
        self.assertFalse(saves.directory('test-game').exists())
        self.assertEqual((original.read_bytes(), other.read_bytes()), (b'one', b'two'))

    def test_legacy_replacement_recovery_does_not_move_source(self):
        previous = self.old_store('test-game').parent / '.previous-old'
        original = self.write(previous, self.old_key('test-game'))
        active = saves.prepare('test-game', self.movie)
        self.assertEqual((active / self.key()).read_bytes(), original.read_bytes())
        self.assertTrue(original.exists())

    def test_reject_windows_aliases_and_archive_links(self):
        for name in ('nul', 'con', 'com9', 'lpt1'):
            with self.assertRaises(ValueError):
                saves.prepare(name, self.movie)
            with self.assertRaises(ValueError):
                core.game_path(name)
        for name in ('NUL .sol', 'AUX.txt.sol', 'LPT².sol', 'bad:stream.sol', 'bad./file.sol',
                     'a//file.sol', 'a/./file.sol', 'file?.sol', 'C:/file.sol', 'a/../file.sol'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                saves.safe_relative(name)
        current = self.write(saves.prepare('test-game', self.movie), self.key())
        archive = self.root / 'conflict.zip'
        with zipfile.ZipFile(archive, 'w') as output:
            output.writestr('manifest.json', json.dumps({'format': 1, 'game_id': 'test-game'}))
            output.writestr('data/' + self.old_key('test-game').as_posix(), b'old')
            output.writestr('data/' + self.key().as_posix(), b'other')
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            saves.import_backup('test-game', archive)
        with zipfile.ZipFile(archive, 'w') as output:
            output.writestr('manifest.json', json.dumps({'format': 2, 'game_id': 'test-game'}))
            link = zipfile.ZipInfo('data/link.sol')
            link.external_attr = stat.S_IFLNK << 16
            output.writestr(link, '../outside')
        with self.assertRaisesRegex(ValueError, 'Unsafe'):
            saves.import_backup('test-game', archive)
        self.assertEqual(current.read_bytes(), b'original progress')

    def test_profile_junction_and_hardlinks_are_rejected(self):
        outside = self.root / 'untouched'
        outside.mkdir()
        other = self.write(outside, 'x.sol')
        link = self.root / 'saves'
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(outside), str(link))
        else:
            link.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'Unsafe link'):
            saves.prepare('test-game', self.movie)
        self.assertEqual(list(outside.iterdir()), [other])
        if os.name == 'nt':
            link.rmdir()
        else:
            link.unlink()
        active = saves.prepare('test-game', self.movie)
        (active / 'x.sol').hardlink_to(other)
        with self.assertRaisesRegex(ValueError, 'Unsafe link'):
            saves.reset('test-game')
        self.assertTrue(other.is_file())

    @unittest.skipUnless(os.name == 'nt', 'Windows share modes and UTF-16 path limits')
    def test_locked_legacy_file_and_external_paths(self):
        import _winapi
        original = self.write(self.old_store('test-game'), self.old_key('test-game'))
        handle = _winapi.CreateFile(str(original), _winapi.GENERIC_READ, 0, 0, _winapi.OPEN_EXISTING, 0, 0)
        try:
            with self.assertRaisesRegex(OSError, 'Originals were kept'):
                saves.prepare('test-game', self.movie)
        finally:
            _winapi.CloseHandle(handle)
        current = saves.prepare('test-game', self.movie) / self.key()
        self.assertEqual(current.read_bytes(), original.read_bytes())
        deep = self.root / ('a' * 100) / ('b' * 100) / ('\U0001f600' * 12)
        with self.assertRaisesRegex(ValueError, 'Path too long'):
            core.import_game(deep / 'test.swf')
        with self.assertRaisesRegex(ValueError, 'Path too long'):
            saves.export_backup('test-game', deep / 'test.zip')
        self.assertFalse(deep.parents[1].exists())
