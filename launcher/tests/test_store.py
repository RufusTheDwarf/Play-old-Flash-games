# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import os
import tempfile
import time
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from flasharchive import collections, core, saves, state, ui
from test_collections import ORIGINAL_SWF, SHA, TAG, HTTPReply, approved, asset, release


class StoreTests(unittest.TestCase):
    def test_refresh_settings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(state.load_settings(path)[0]['catalog_refresh_minutes'], 5)
            for raw, expected in [(False, 5), (0, 0), (1, 5), (10, 10), (100, 60), ('5', 5)]:
                state.atomic_json(path, {'catalog_refresh_minutes': raw, 'favorites': ['studio-game']})
                values, _ = state.load_settings(path)
                self.assertEqual(values['catalog_refresh_minutes'], expected)
                self.assertEqual(values['favorites'], ['studio-game'])

    def test_rate_limit_delay(self):
        with patch.object(collections.time, 'time', return_value=1000):
            self.assertEqual(collections.RateLimited('12', '4600').delay, 3601)
            self.assertEqual(collections.RateLimited('7200').delay, 7200)
            self.assertEqual(collections.RateLimited('invalid', None).delay, 3600)

    def test_live_store_refresh_install_update_and_offline(self):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen'}):
            app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(core, 'DATA', Path(folder)), \
             patch.object(ui.Window, 'startup'), \
             patch.object(ui.Window, 'schedule_artwork'), \
             patch.object(ui.personal, 'synchronize', return_value=[]):
            core.atomic_json(core.DATA / 'catalog/games.json', core.EMPTY)
            original = approved()
            second = {**approved(name='another.swf'), 'id': 'another-game',
                      'title': 'Another Game', 'description': 'Fresh metadata',
                      'sha256': 'b' * 64}
            pages = {
                core.CATALOG_URL: {'schema_version': 2, 'catalog_version': '0.1.1', 'games': [original]},
                core.REVIEW_URL: {'games': []},
                f'{collections.API}?per_page=100&page=1': [release(TAG, 17)],
                f'{collections.API}/17/assets?per_page=100&page=1': [asset()],
            }
            movies = {original['download_url']: ORIGINAL_SWF}
            requests = []
            unchanged = False
            failure = None

            def request(url, *args, **kwargs):
                requests.append(url)
                if failure:
                    raise failure(url)
                if url in movies:
                    return HTTPReply(url, raw=movies[url])
                if unchanged:
                    self.assertIn('If-None-Match', kwargs.get('extra_headers', {}))
                    raise HTTPError(url, 304, 'unchanged', {}, None)
                return HTTPReply(url, pages[url])

            def wait_for_jobs():
                deadline = time.monotonic() + 8
                while window.jobs and time.monotonic() < deadline:
                    app.processEvents()
                    time.sleep(.01)
                app.processEvents()
                self.assertFalse(window.jobs, 'Background operation did not finish')

            window = ui.Window()
            try:
                with patch.object(core, 'request', side_effect=request):
                    self.assertEqual(window.table.rowCount(), 0)
                    window.sync(quiet=True)
                    window.sync(quiet=True)  # no overlapping catalog requests
                    wait_for_jobs()
                    self.assertEqual(len(requests), 4)
                    self.assertEqual(window.selected['id'], original['id'])
                    self.assertEqual(window.play_button.text(), 'Download')
                    self.assertTrue(window.catalog_timer.isActive())

                    # An identical ETag response must not rewrite the file or the table.
                    unchanged = True
                    with patch.object(core, 'atomic_json', wraps=core.atomic_json) as write, \
                         patch.object(window, 'load_library', wraps=window.load_library) as rebuild:
                        window.background_sync()
                        wait_for_jobs()
                        write.assert_not_called()
                        rebuild.assert_not_called()
                    unchanged = False

                    # Publish another approved game without rebuilding the launcher.
                    pages[core.CATALOG_URL] = {
                        'schema_version': 2, 'catalog_version': '0.1.2',
                        'games': [original, second],
                    }
                    pages[f'{collections.API}/17/assets?per_page=100&page=1'].append(
                        asset(12, 'another.swf', sha=second['sha256']))
                    window.search.setText('Original')
                    window.background_sync()
                    wait_for_jobs()
                    self.assertEqual(window.search.text(), 'Original')
                    self.assertEqual(window.selected['id'], original['id'])
                    window.search.clear()
                    self.assertEqual(window.table.rowCount(), 2)
                    self.assertEqual(window.selected['id'], original['id'])
                    window.play_or_install()
                    wait_for_jobs()
                    self.assertEqual(core.game_path(original['id']).read_bytes(), ORIGINAL_SWF)

                    # A new revision becomes an offer, not an automatic replacement.
                    updated_bytes = ORIGINAL_SWF[:3] + b'\x07' + ORIGINAL_SWF[4:]
                    sha = hashlib.sha256(updated_bytes).hexdigest()
                    revised = {**approved(name='updated.swf', sha=sha), 'game_version': '2'}
                    pages[core.CATALOG_URL] = {
                        'schema_version': 2, 'catalog_version': '0.1.3',
                        'games': [revised, second],
                    }
                    pages[f'{collections.API}/17/assets?per_page=100&page=1'].append(
                        asset(13, 'updated.swf', sha=sha))
                    movies[revised['download_url']] = updated_bytes
                    old_path = core.game_path(original['id'])
                    saved = saves.prepare(original['id'], old_path)
                    marker = saved / saves.key_path(saves.movie_url(original['id'])) / 'fixture.sol'
                    marker.parent.mkdir(parents=True)
                    marker.write_bytes(b'fixture-save')
                    window.background_sync()
                    wait_for_jobs()
                    self.assertEqual(core.game_path(original['id']), old_path)
                    self.assertTrue(window.selected['_update'])
                    with patch.object(window, 'confirm', return_value=True):
                        window.update_game()
                        wait_for_jobs()
                    self.assertEqual(core.game_path(original['id']).read_bytes(), updated_bytes)
                    self.assertEqual(old_path.read_bytes(), ORIGINAL_SWF)
                    self.assertEqual(saves.prepare(original['id'], core.game_path(original['id'])), saved)
                    self.assertEqual(marker.read_bytes(), b'fixture-save')

                    before = collections.snapshot_path().read_bytes()
                    failure = lambda url: URLError('offline')
                    window.background_sync()
                    wait_for_jobs()
                    self.assertEqual(collections.snapshot_path().read_bytes(), before)
                    self.assertEqual(window.selected['sha256'], sha)
                    self.assertEqual(window.play_button.text(), 'Play')
                    self.assertGreaterEqual(window.catalog_timer.interval(), 900_000)

                    failure = lambda url: HTTPError(url, 429, 'limit', {'Retry-After': '7200'}, None)
                    window.sync(quiet=True)
                    wait_for_jobs()
                    self.assertGreaterEqual(window.catalog_timer.interval(), 7_190_000)
                    count = len(requests)
                    window.sync(quiet=True)
                    self.assertEqual(len(requests), count)
                    self.assertFalse(window.jobs)
                    self.assertEqual(collections.snapshot_path().read_bytes(), before)

                    window.settings.catalog_interval.setCurrentIndex(
                        window.settings.catalog_interval.findData(0))
                    self.assertFalse(window.catalog_timer.isActive())
                    self.assertEqual(state.load_settings(window.settings_path)[0]['catalog_refresh_minutes'], 0)
            finally:
                window.close()
                window.deleteLater()
                app.processEvents()
