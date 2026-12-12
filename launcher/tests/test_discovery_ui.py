# SPDX-License-Identifier: GPL-3.0-or-later
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QLabel

from flasharchive import collections, core, ui
from test_collections import TAG, approved, asset, release


class DiscoveryWindowTests(unittest.TestCase):
    def test_library_controls_and_credits(self):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen'}):
            app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as profile, \
             patch.object(core, 'DATA', Path(profile)), \
             patch.object(ui.Window, 'startup'), \
             patch.object(collections, 'cached_snapshot') as snapshot:
            game = {**approved(), 'year': 2007, 'categories': ['Strategy']}
            unauthorized = collections.asset_record(asset(12, 'unreviewed.swf', sha='a' * 64), release(TAG, 17))
            approved_file = collections.asset_record(asset(), release(TAG, 17))
            snapshot.return_value = collections.LibrarySnapshot(
                {'schema_version': 2, 'catalog_version': '0.1.0', 'games': [game]},
                [approved_file, unauthorized], complete=True,
            )
            window = ui.Window()
            try:
                app.processEvents()
                header = window.findChild(ui.QFrame, 'header')
                header_text = [widget.text() for widget in header.findChildren(QLabel)]
                self.assertIn('Desktop Edition', header_text)
                self.assertFalse(any('Onlyrutsuu' in name for name in header_text))
                about = window.about_dialog()
                self.assertIn('Onlyrutsuu', about.informativeText())
                self.assertIn('RufusTheDwarf', about.informativeText())
                self.assertTrue(window.play_button.isEnabled())
                self.assertEqual(window.play_button.text(), 'Download')
                window.nav.setCurrentRow(ui.AVAILABLE)
                self.assertEqual(window.table.rowCount(), 1)
                window.nav.setCurrentRow(ui.IMPORTS)
                self.assertEqual(window.table.rowCount(), 0)
                window.nav.setCurrentRow(ui.ALL)
                window.toggle_favorite()
                window.nav.setCurrentRow(ui.FAVORITES)
                self.assertEqual(window.table.rowCount(), 1)
                window.search.setText('2007 Strategy')
                self.assertEqual(window.table.rowCount(), 1)
                window.search.clear()
                window.nav.setCurrentRow(ui.DISCOVERIES)
                self.assertEqual(window.table.rowCount(), 1)
                self.assertIn('Unreviewed', window.selected['_status'])
                self.assertFalse(window.play_button.isEnabled())
            finally:
                window.close()
