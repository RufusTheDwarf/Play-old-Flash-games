# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PySide6.QtWidgets import QApplication, QComboBox, QDialog

from flasharchive import collections, core, library_view, performance, runtime, state, ui
from test_collections import TAG, approved, asset, release


class PerformanceTests(unittest.TestCase):
    def test_profiles_inherit_and_reset(self):
        values = performance.set_profile({}, None, {'graphics': 'vulkan', 'power': 'high'})
        values = performance.set_profile(values, 'fixture', {'power': 'low', 'graphics': 'ruffle'})
        self.assertEqual(performance.effective_profile(values, 'fixture'),
                         {'graphics': 'ruffle', 'power': 'low'})
        self.assertEqual(performance.effective_profile(values, 'other'),
                         {'graphics': 'vulkan', 'power': 'high'})
        reset = performance.set_profile(values, 'fixture', {})
        self.assertEqual(performance.effective_profile(reset, 'fixture'), values['default'])
        self.assertIn('fixture', values['games'])

    def test_untrusted_values_and_engine(self):
        self.assertEqual(performance.normalize_settings({
            'default': {'graphics': '--tcp-connections', 'power': [], 'quality': 'low'},
            'games': {'../escape': {'power': 'high'}, 'good': {'power': 'high', 'extra': True}},
        }), {'default': {'quality': 'low'}, 'games': {'good': {'power': 'high'}}})
        self.assertEqual(performance.launch_args({}, 'v1.0.0'), [])
        self.assertEqual(performance.launch_args({'graphics': 'ruffle'}, 'v1.0.0'), [])
        with self.assertRaisesRegex(ValueError, 'verified only'):
            performance.launch_args({'graphics': 'vulkan'}, 'v1.0.0')
        with patch.object(performance.sys, 'platform', 'linux'):
            with self.assertRaisesRegex(ValueError, 'Windows'):
                performance.launch_args({'graphics': 'dx12'}, 'v0.8.0')
        with patch.object(performance.sys, 'platform', 'win32'):
            self.assertEqual(performance.launch_args(
                {'graphics': 'dx12', 'power': 'low', 'quality': 'medium'}, 'v0.8.0'),
                ['--graphics', 'dx12', '--power', 'low', '--quality', 'medium'])

    def test_saved_preferences_and_legacy_profile(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(state.load_settings(path)[0]['performance'], {'default': {}, 'games': {}})
            state.atomic_json(path, {'favorites': ['fixture'], 'custom': 5, 'performance': {
                'default': {'graphics': 'vulkan'}, 'games': {'fixture': {'power': 'low'}}}})
            values, _ = state.load_settings(path)
            self.assertEqual(values['favorites'], ['fixture'])
            self.assertEqual(values['custom'], 5)
            self.assertEqual(performance.effective_profile(values['performance'], 'fixture'),
                             {'graphics': 'vulkan', 'power': 'low'})

    def test_recent_misses(self):
        cache = performance.RecentMisses(2)
        cache.add('a')
        cache.add('b')
        self.assertIn('a', cache)
        cache.add('c')
        self.assertNotIn('b', cache)
        self.assertIn('a', cache)
        self.assertIn('c', cache)
        self.assertEqual(len(cache), 2)
        cache.clear()
        self.assertEqual(len(cache), 0)

    def test_runtime_flags_preserve_safety_and_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            movie = root / 'fixture.swf'
            movie.write_bytes(b'FWS\x08' + (8).to_bytes(4, 'little'))
            game = {'id': 'fixture', 'sha256': core.digest(movie)}
            with patch.object(core, 'DATA', root), patch.object(core, 'game_path', return_value=movie), \
                 patch.object(runtime, 'current_engine', return_value=(root, 'v0.8.0')), \
                 patch.object(runtime.subprocess, 'Popen') as launch:
                runtime.play(game)
                before = launch.call_args.args[0]
                runtime.play(game, profile={'graphics': 'vulkan', 'power': 'low', 'quality': 'medium'})
                after = launch.call_args.args[0]
                self.assertEqual(after, before[:-1] +
                                 ['--graphics', 'vulkan', '--power', 'low', '--quality', 'medium'] +
                                 before[-1:])
                self.assertFalse(launch.call_args.kwargs['shell'])
                self.assertEqual(after[after.index('--tcp-connections') + 1], 'deny')
                self.assertEqual(after[after.index('--filesystem-access-mode') + 1], 'deny')

    def test_filter_results_and_shortcut(self):
        game = {**approved(), 'year': 2007, 'categories': ['Strategy']}
        snapshot = collections.LibrarySnapshot(
            {'schema_version': 2, 'catalog_version': '0.1.0', 'games': [game]},
            [collections.asset_record(asset(), release(TAG, 17))], complete=True)
        rows = library_view.library_rows(snapshot, [])
        with patch.object(library_view, 'categories', side_effect=AssertionError('Unused categories')):
            self.assertEqual(library_view.filtered_rows(rows, '', '', 'Title'), rows)
        self.assertEqual(library_view.filtered_rows(rows, '2007 strategy', '', 'Title'), rows)
        self.assertEqual(library_view.filtered_rows(rows, '', 'Strategy', 'Title'), rows)
        self.assertEqual(library_view.filtered_rows(rows, '', '', 'Title', [game['id']], favorites=True), rows)
        self.assertEqual(library_view.filtered_rows(rows, 'missing', '', 'Title'), [])


class PerformanceWindowTests(unittest.TestCase):
    def test_profile_dialog_and_polling(self):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen'}):
            app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(core, 'DATA', Path(folder)), \
             patch.object(ui.Window, 'startup'), \
             patch.object(ui.Window, 'schedule_artwork'), \
             patch.object(collections, 'cached_snapshot') as snapshot:
            game = approved()
            snapshot.return_value = collections.LibrarySnapshot(
                {'schema_version': 2, 'catalog_version': '0.1.0', 'games': [game]},
                [collections.asset_record(asset(), release(TAG, 17))], complete=True)
            window = ui.Window()
            try:
                self.assertFalse(window.poll_timer.isActive())
                self.assertTrue(window.game_profile_action.isEnabled())

                def accept(dialog):
                    combo, power, quality = dialog.findChildren(QComboBox)
                    combo.setCurrentIndex(combo.findData('vulkan'))
                    power.setCurrentIndex(power.findData('low'))
                    return QDialog.DialogCode.Accepted

                with patch.object(QDialog, 'exec', accept):
                    window.edit_performance(True)
                self.assertEqual(performance.effective_profile(window.values['performance'], game['id']),
                                 {'graphics': 'vulkan', 'power': 'low'})
                self.assertEqual(state.load_settings(window.settings_path)[0]['performance'],
                                 window.values['performance'])

                window.processes = {'one': Mock(), 'two': Mock()}
                for process in window.processes.values():
                    process.poll.return_value = 0
                window.poll_timer.start()
                with patch.object(window, 'refresh') as refresh:
                    window.poll_games()
                    refresh.assert_called_once()
                self.assertFalse(window.poll_timer.isActive())
                self.assertEqual(window.processes, {})
            finally:
                window.close()
                window.deleteLater()
                app.processEvents()
