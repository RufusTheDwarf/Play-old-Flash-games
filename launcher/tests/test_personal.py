# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import os
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from flasharchive import core, personal, runtime, ui
from test_collections import ORIGINAL_SWF, SHA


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
