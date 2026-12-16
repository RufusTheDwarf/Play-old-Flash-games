# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import os
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

from PySide6.QtWidgets import QApplication

from flasharchive import collections, core, library_view, personal, runtime, ui
from test_artwork import fixture_png
from test_collections import HTTPReply, ORIGINAL_SWF, SHA, approved, asset, release, TAG


class PersonalStoreTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        profile = patch.object(core, 'DATA', Path(tmp.name) / 'profile')
        profile.start()
        self.addCleanup(profile.stop)
        self.root = Path(tmp.name) / 'source'
        self.movie = self.root / 'games/sample/original.swf'
        self.movie.parent.mkdir(parents=True)
        self.movie.write_bytes(ORIGINAL_SWF)
        self.level = self.movie.parent / 'levels/one.xml'
        self.level.parent.mkdir()
        self.level.write_bytes(b'level')
        self.item = dict(id='sample', title='Test movie', creator='Unknown', technical={},
                         filename='original.swf', file='games/sample/original.swf',
                         size_bytes=len(ORIGINAL_SWF), sha256=SHA, compatibility={'status': 'unknown'},
                         support=[dict(path='levels/one.xml', size_bytes=5,
                                       sha256=hashlib.sha256(b'level').hexdigest())])
        self.index = dict(personal_version=1, count=1, games=[self.item])
        core.atomic_json(self.root / 'manifest.json', self.index)

    def remote(self, revision, index=None):
        ref = {'ref': 'refs/heads/main', 'object': {'type': 'commit', 'sha': revision}}
        urls = {f'https://api.github.com/repos/{core.REPO}/git/ref/heads/main': ref,
                personal.raw_url(revision, 'manifest.json'): index or self.index}
        with patch.object(core, 'request', side_effect=lambda url, *a, **kw: HTTPReply(url, urls[url])):
            return personal.synchronize(None)

    def test_pinned_bundle_and_artwork_survive_refresh(self):
        png = fixture_png()
        self.item['thumbnail'] = dict(kind='thumbnail', path='artwork/sample/cover.png',
                                      sha256=hashlib.sha256(png).hexdigest(), size_bytes=len(png))
        self.item['support'][0]['path'] = 'levels/un été #1.xml'
        first, = self.remote('a' * 40)
        index = dict(self.index, games=[dict(self.item, title='New title')])
        second, = self.remote('b' * 40, index)
        self.assertEqual(second['title'], 'New title')
        self.assertEqual(personal.cached(None), [second])
        base = f"https://raw.githubusercontent.com/{core.REPO}/{'a' * 40}/personal-library/"
        files = {base + self.item['file']: ORIGINAL_SWF,
                 base + 'games/sample/levels/un%20%C3%A9t%C3%A9%20%231.xml': b'level',
                 base + 'artwork/sample/cover.png': png}
        image = personal.display(first)['thumbnail']
        with patch.object(core, 'request', side_effect=lambda url, *a: HTTPReply(url, raw=files.pop(url))):
            game_id = personal.install(None, first, lambda *_: None)
            self.assertEqual(core.artwork_file(image).read_bytes(), png)
        self.assertFalse(files)
        self.assertEqual((core.game_path(game_id).parent / 'levels/un été #1.xml').read_bytes(), b'level')
        with patch.object(core, 'request', side_effect=URLError('offline')):
            self.assertEqual(core.artwork_file(image, allow_download=False).read_bytes(), png)
            self.assertRaises(OSError, personal.synchronize, None)
            self.assertEqual(personal.cached(None), [second])
            self.assertEqual(core.library()[0]['sha256'], SHA)

    def test_partial_snapshot_and_path_collisions_retain_cache(self):
        old = self.remote('a' * 40)
        old_file = personal.cache_path(None).read_bytes()
        level = self.item['support'][0]
        for change in (dict(support=[level, dict(level, path='LEVELS/ONE.XML')]),
                       dict(support=[dict(level, path='original.swf/level.xml')]),
                       dict(support=[dict(level, path='../level.xml')]),
                       dict(dependencies={'bundled': 2}), dict(_revision='a' * 40)):
            invalid = dict(self.index, games=[dict(self.item, **change)])
            self.assertRaises(ValueError, self.remote, 'b' * 40, invalid)
        self.assertRaises(ValueError, self.remote, 'b' * 40, dict(self.index, count=2))
        self.assertEqual(personal.cached(None), old)
        self.assertEqual(personal.cache_path(None).read_bytes(), old_file)
        self.assertRaises(ValueError, personal.raw_url, 'main', self.item['file'])
        self.assertRaises(ValueError, personal.raw_url, 'a' * 40, 'a/../x')

    def test_interrupted_missing_invalid_or_redirected_file_keeps_bundle_uninstalled(self):
        game, = self.remote('a' * 40)
        url = personal.raw_url(game['_revision'], self.item['file'])
        other = personal.raw_url('b' * 40, self.item['file'])
        redirect = core.Redirects()
        self.assertRaises(ValueError, redirect.redirect_request,
                          Request(url), None, 302, '', {}, other)
        for error in (HTTPError(url, 404, 'missing', {}, None), HTTPReply(url, raw=b'cut'),
                      HTTPReply(url, raw=b'wrong'), HTTPReply(other, raw=b'level')):
            with patch.object(core, 'request', side_effect=[HTTPReply(url, raw=ORIGINAL_SWF), error]):
                self.assertRaises((ValueError, OSError), personal.install, None, game, lambda *_: None)
            self.assertFalse(list((core.DATA / 'games').iterdir()))
        cancel = Event()
        with patch.object(core, 'request', return_value=HTTPReply(url, raw=ORIGINAL_SWF)):
            self.assertRaises(core.Cancelled, personal.install, None, game, lambda *_: cancel.set(), cancel)
        self.assertFalse(list((core.DATA / 'games').iterdir()))
        level = personal.raw_url(game['_revision'], 'games/sample/levels/one.xml')
        with patch.object(core, 'request', side_effect=[
                HTTPReply(url, raw=ORIGINAL_SWF), HTTPReply(level, raw=b'level')]):
            personal.install(None, game, lambda *_: None)
        self.assertEqual(len(core.library()), 1)

    def test_store_downloads_only_on_request_and_keeps_last_snapshot(self):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen', personal.ENV: ''}):
            app = QApplication.instance() or QApplication([])
            window = ui.Window(start_services=False)
        self.addCleanup(window.close)
        def finish():
            self.assertTrue(window.pool.waitForDone(5000))
            app.processEvents()

        revision = 'a' * 40
        ref = {'ref': 'refs/heads/main', 'object': {'type': 'commit', 'sha': revision}}
        with patch.object(collections, 'synchronize', side_effect=URLError('release API offline')), \
             patch.object(core, 'request', side_effect=[
                 HTTPReply(f'https://api.github.com/repos/{core.REPO}/git/ref/heads/main', ref),
                 HTTPReply(personal.raw_url(revision, 'manifest.json'), self.index)]) as network:
            window.sync(quiet=True)
            finish()
            self.assertEqual(network.call_count, 2)
            self.assertTrue(window.selected['_personal'])
            self.assertEqual(window.table.rowCount(), 1)
            self.assertEqual(core.library(), [])
        with patch.object(core, 'request', side_effect=URLError('offline')):
            window.sync(quiet=True)
            finish()
        self.assertEqual(window.selected['_remote']['_revision'], revision)

    def test_retired_demos_in_old_snapshots_are_hidden(self):
        for digest in library_view.RETIRED_DEMOS:
            entry = approved(sha=digest)
            snapshot = collections.LibrarySnapshot({'games': [entry]}, [
                collections.asset_record(asset(sha=digest), release(TAG, 1))], complete=True)
            self.assertEqual(library_view.library_rows(snapshot, []), [])
            snapshot.catalog['games'].clear()
            self.assertEqual(library_view.discovery_rows(snapshot, []), [])

    def test_refresh_offline_and_bad_paths(self):
        self.assertEqual(personal.synchronize(self.root), [self.item])
        core.atomic_json(self.root / 'manifest.json', dict(self.index, count=2))
        with self.assertRaises(ValueError):
            personal.synchronize(self.root)
        self.assertEqual(core.read_json(personal.cache_path(self.root), None), self.index)
        for path in ('../x.xml', 'a/../x.xml', 'NUL.xml', 'levels/tool.exe', 'C:/a.xml', 'a\\b.xml'):
            self.item['support'][0]['path'] = path
            with self.assertRaises(ValueError):
                personal.validate(self.index)

    def test_failed_transfers_do_not_install(self):
        self.level.write_bytes(b'wrong')
        with self.assertRaises(ValueError):
            personal.install(self.root, self.item, lambda *_: None)
        self.assertEqual(core.library(), [])
        self.level.write_bytes(b'level')
        cancel = Event()
        with self.assertRaises(core.Cancelled):
            personal.install(self.root, self.item, lambda *_: cancel.set(), cancel)
        self.assertEqual(core.library(), [])
        self.movie.write_bytes(b'X' + ORIGINAL_SWF[1:])
        with self.assertRaises(ValueError):
            personal.install(self.root, self.item, lambda *_: None)
        self.assertEqual(core.library(), [])

    def test_ui_copy_offline_and_remove(self):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen', personal.ENV: str(self.root)}):
            app = QApplication.instance() or QApplication([])
            personal.synchronize(self.root)
            with patch.object(core, 'request', side_effect=AssertionError('unexpected HTTP')):
                window = ui.Window(start_services=False)
                try:
                    self.assertTrue(window.selected['_personal'])
                    self.assertTrue(window.play_button.isEnabled())
                    window.play_or_install()
                    window.pool.waitForDone(10000)
                    app.processEvents()
                    game, = core.library()
                    self.assertEqual(game['id'], 'local-' + SHA)
                    self.assertEqual(core.import_game(self.movie), game['id'])
                    self.assertEqual(len(window.library_entries), 1)
                    self.assertTrue(window.library_entries[0]['_installed'])
                    self.root.rename(self.root.with_name('disconnected'))
                    movie = core.game_path(game['id'])
                    self.assertEqual(movie.name, 'original.swf')
                    self.assertEqual((movie.parent / 'levels/one.xml').read_bytes(), b'level')
                    with patch.object(runtime, 'current_engine', return_value=(self.root, 'test')), \
                         patch.object(runtime.saves, 'prepare', return_value=core.DATA / 'temporary'), \
                         patch.object(runtime.subprocess, 'Popen') as start:
                        runtime.play(game)
                        args = start.call_args.args[0]
                        self.assertIn('--base', args)
                        self.assertIn('--proxy', args)
                        self.assertIn('--spoof-url', args)
                    core.remove_game(game['id'])
                    self.assertFalse(movie.exists())
                    self.assertEqual(core.library(), [])
                finally:
                    window.close()
                    app.processEvents()
