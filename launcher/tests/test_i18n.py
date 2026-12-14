# SPDX-License-Identifier: GPL-3.0-or-later
import os
import tempfile
import unittest
from pathlib import Path
from string import Formatter
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from flasharchive import collections, core, i18n, library_view, state, ui
from test_collections import TAG, approved, asset, release


class LanguageTests(unittest.TestCase):
    def test_fallback_and_formatting(self):
        en = i18n.translator('en')
        fr = i18n.translator('fr')
        self.assertEqual(en('Play'), 'Play')
        self.assertEqual(fr('Play'), 'Jouer')
        self.assertEqual(fr('Untranslated message'), 'Untranslated message')
        self.assertEqual(fr('Playing {title}', title='Game {1}'), 'Jeu en cours : Game {1}')
        for value in (None, [], 'de', 'FR'):
            self.assertEqual(i18n.translator(value)('Play'), 'Play')

    def test_translation_placeholders(self):
        formatter = Formatter()
        for source, translation in i18n.FR.items():
            with self.subTest(source=source):
                fields = lambda text: sorted(field for _, field, _, _ in formatter.parse(text)
                                             if field is not None)
                self.assertEqual(fields(source), fields(translation))

    def test_settings_migration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'settings.json'
            self.assertEqual(state.load_settings(path)[0]['language'], 'en')
            for language, expected in (('fr', 'fr'), ('en', 'en'), ('bad', 'en'), ([], 'en')):
                state.atomic_json(path, {'language': language, 'favorites': ['game'], 'unknown': 3})
                values, _ = state.load_settings(path)
                self.assertEqual(values['language'], expected)
                self.assertEqual(values['favorites'], ['game'])
                self.assertEqual(values['unknown'], 3)

    def test_status_search_keeps_internal_keys(self):
        game = approved()
        snapshot = collections.LibrarySnapshot(
            {'schema_version': 2, 'catalog_version': '0.1.0', 'games': [game]},
            [collections.asset_record(asset(), release(TAG, 17))], complete=True)
        row, = library_view.library_rows(snapshot, [])
        self.assertEqual(row['_status'], 'Available')
        for term in ('available', 'disponibles'):
            self.assertEqual(library_view.filtered_rows(
                [row], term, '', 'Title', status_label=i18n.translator('fr')), [row])
        self.assertEqual(row['_status'], 'Available')


class LanguageWindowTests(unittest.TestCase):
    def test_switch_language_at_next_start(self):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen'}):
            app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as profile, \
             patch.object(core, 'DATA', Path(profile)), \
             patch.object(ui.Window, 'startup'), \
             patch.object(ui.Window, 'schedule_artwork'), \
             patch.object(collections, 'cached_snapshot') as snapshot:
            game = approved()
            snapshot.return_value = collections.LibrarySnapshot(
                {'schema_version': 2, 'catalog_version': '0.1.0', 'games': [game]},
                [collections.asset_record(asset(), release(TAG, 17))], complete=True)
            path = Path(profile) / 'settings.json'
            state.atomic_json(path, {'language': 'fr'})
            window = ui.Window()
            try:
                self.assertEqual(window.nav.item(ui.ALL).text(), 'Tous les jeux')
                self.assertEqual(window.table.horizontalHeaderItem(0).text(), 'Titre')
                self.assertEqual(window.play_button.text(), 'Télécharger')
                self.assertEqual(window.saves_menu.title(), 'Progression sauvegardée')
                self.assertEqual(window.saves_menu.actions()[1].text(), 'Exporter une sauvegarde...')
                self.assertEqual(window.sort_by.currentData(), 'Title')
                window.sort_by.setCurrentIndex(1)
                self.assertEqual(window.sort_by.currentData(), 'Developer')
                window.search.setText('disponibles')
                self.assertEqual(window.table.rowCount(), 1)
                self.assertEqual(window.selected['title'], game['title'])
                self.assertEqual(window.selected['_status'], 'Available')
                window.downloads.begin('fixture.swf', 100)
                window.downloads.finish('Complete')
                self.assertEqual(window.downloads.table.item(0, 5).text(), 'Terminé')
                self.assertEqual(window.downloads.progress.value(), 100)
                window.settings.language.setCurrentIndex(window.settings.language.findData('en'))
                self.assertEqual(state.load_settings(path)[0]['language'], 'en')
                self.assertEqual(window.nav.item(ui.ALL).text(), 'Tous les jeux')
            finally:
                window.close()
                window.deleteLater()
                app.processEvents()
            window = ui.Window()
            try:
                self.assertEqual(window.nav.item(ui.ALL).text(), 'All Games')
                self.assertEqual(window.play_button.text(), 'Download')
                self.assertEqual(window.saves_menu.title(), 'Saved progress')
            finally:
                window.close()
                window.deleteLater()
                app.processEvents()
