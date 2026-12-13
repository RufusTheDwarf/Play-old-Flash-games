# SPDX-License-Identifier: GPL-3.0-or-later
"""Qt main window and command routing."""

import logging
import subprocess
import sys
import time
from collections import OrderedDict
from functools import partial
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Event

from PySide6.QtCore import Qt, QEvent, QObject, Signal, QRunnable, QThreadPool, QTimer, QUrl, QLockFile, Slot
from PySide6.QtGui import QDesktopServices, QFont, QIcon, QPixmap, QTextOption
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QFrame, QHBoxLayout, QHeaderView, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPlainTextEdit, QScrollArea, QSplitter, QStackedWidget,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)
from jsonschema import ValidationError

from . import APP_NAME, AUTHOR, COPYRIGHT, DEVELOPER, EDITION, NAME, PUBLISHER, REPO, SLOGAN, VERSION
from . import artwork, artwork_pack, collections, core, library_view, performance, releases, runtime
from .state import atomic_json, load_settings
from .widgets import Downloads, Settings, button, format_size, label

LOG = logging.getLogger(__name__)
ALL, INSTALLED, AVAILABLE, FAVORITES, IMPORTS, DISCOVERIES, DOWNLOADS, SETTINGS = range(8)
SECTIONS = ('All Games', 'Installed', 'Available', 'Favorites', 'Local Imports', 'Discoveries', 'Downloads', 'Settings')
LIBRARY_SECTIONS = {ALL, INSTALLED, AVAILABLE, FAVORITES, IMPORTS, DISCOVERIES}
ICONS = ('library', 'disk', 'download', 'star', 'disk', 'library', 'download', 'tools')
OPERATION_ERRORS = (OSError, ValueError, ValidationError, subprocess.SubprocessError)


class Signals(QObject):
    complete = Signal(object, str, str)
    progress = Signal(int, int)


class Job(QRunnable):
    def __init__(self, task, done, quiet):
        super().__init__()
        self.task = task
        self.done = done
        self.quiet = quiet
        self.signals = Signals()
        self.cancel = Event()
        self.last_progress = 0.0

    def progress(self, received, total):
        now = time.monotonic()
        if received in (0, total) or now - self.last_progress >= 0.12:
            self.last_progress = now
            self.signals.progress.emit(received, total)

    def run(self):
        try:
            result = self.task(self.progress, self.cancel)
        except core.Cancelled as exc:
            self.signals.complete.emit(None, 'Cancelled', str(exc))
        except OPERATION_ERRORS as exc:
            self.signals.complete.emit(None, 'Failed', str(exc))
            LOG.warning('Background operation failed (%s)', type(exc).__name__)
        except Exception as exc:
            self.signals.complete.emit(None, 'Failed', f'Unexpected error ({type(exc).__name__}).')
            LOG.error('Unexpected background operation error (%s)', type(exc).__name__)
        else:
            self.signals.complete.emit(result, 'Complete', '')


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        started_at = time.perf_counter()
        self.setWindowTitle(f'{APP_NAME}  |  {EDITION}')
        self.setWindowIcon(QIcon(str(core.ASSETS / 'flasharchive.ico')))
        self.resize(1100, 700)
        self.setMinimumSize(900, 560)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(4)
        self.jobs = {}
        self.closing = False
        self.artwork_cache = OrderedDict()
        self.artwork_misses = performance.RecentMisses()
        self.preview_render_key = None
        self.artwork_retry = None
        self.pending_artwork = None
        self.artwork_online = False
        self.placeholder = QPixmap(str(core.ASSETS / 'logo.png'))
        self.placeholder_icon = artwork.icon(self.placeholder)
        self.artwork_timer = QTimer(self)
        self.artwork_timer.setSingleShot(True)
        self.artwork_timer.setInterval(100)
        self.artwork_timer.timeout.connect(self.update_artwork)
        self.rows = []
        self.selected = None
        self.remote = collections.cached_snapshot()
        self.review = collections.review_records()
        self.library_entries = []
        self.discoveries = []
        self.local = {}
        self.processes = {}
        self.engine_offers = []
        self.app_offer = None
        self.installer_candidate = None
        self.settings_path = core.DATA / 'settings.json'
        self.values, warning = load_settings(self.settings_path)

        shell = QWidget()
        self.setCentralWidget(shell)
        outer = QVBoxLayout(shell)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self.make_header())
        body = QHBoxLayout()
        body.setSpacing(0)
        outer.addLayout(body, 1)
        self.nav = QListWidget()
        self.nav.setObjectName('navigation')
        self.nav.setAccessibleName('Navigation')
        self.nav.setFixedWidth(166)
        for icon, text in zip(ICONS, SECTIONS):
            self.nav.addItem(QListWidgetItem(QIcon(str(core.ASSETS / f'{icon}.png')), text))
        body.addWidget(self.nav)
        self.pages = QStackedWidget()
        body.addWidget(self.pages, 1)
        self.pages.addWidget(self.make_library())
        self.downloads = Downloads(self.cancel_transfer)
        self.pages.addWidget(self.downloads)
        self.settings = Settings(
            self.values, partial(self.check_updates, manual=True), partial(self.check_updates, engine_only=True),
            self.install_selected_engine, self.activate_selected_engine, self.update_app, self.open_storage,
        )
        self.settings.current_launcher.setText(VERSION)
        self.settings.changed.connect(self.save_setting)
        self.pages.addWidget(self.settings)
        self.nav.currentRowChanged.connect(self.navigate)
        self.make_menus()
        self.network = label('Catalog · connecting', 'statusText')
        self.count = label('', 'statusText')
        for widget in (self.count, self.network, label(f'v{VERSION}', 'statusText')):
            self.statusBar().addPermanentWidget(widget)
        self.nav.blockSignals(True)
        self.nav.setCurrentRow(ALL)
        self.nav.blockSignals(False)
        self.load_library()
        self.load_engines()
        self.statusBar().showMessage(warning or 'Ready')
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll_games)
        self.poll_timer.setInterval(700)
        self.check_timer = QTimer(self)
        self.check_timer.timeout.connect(self.check_updates)
        self.set_check_interval()
        QTimer.singleShot(0, self.startup)
        LOG.info('Window construction: %.1f ms', (time.perf_counter() - started_at) * 1000)

    def make_header(self):
        header = QFrame()
        header.setObjectName('header')
        layout = QHBoxLayout(header)
        layout.setContentsMargins(13, 8, 15, 8)
        logo = label()
        logo.setPixmap(QPixmap(str(core.ASSETS / 'logo.png')).scaled(50, 50, Qt.AspectRatioMode.KeepAspectRatio))
        layout.addWidget(logo)
        titles = QVBoxLayout()
        titles.setSpacing(1)
        titles.addWidget(label('FLASH ARCHIVE', 'brand'))
        titles.addWidget(label(SLOGAN, 'slogan'))
        layout.addLayout(titles, 1)
        layout.addWidget(label(EDITION, 'edition'), alignment=Qt.AlignmentFlag.AlignVCenter)
        return header

    def make_library(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search games, years or status')
        self.search.setAccessibleName('Search games')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(label('Category'))
        self.category = QComboBox()
        self.category.setAccessibleName('Category')
        self.category.currentTextChanged.connect(self.refresh)
        toolbar.addWidget(self.category)
        self.sort_by = QComboBox()
        self.sort_by.addItems(['Title', 'Developer', 'Year', 'Category', 'Status'])
        self.sort_by.setAccessibleName('Sort games by')
        self.sort_by.currentIndexChanged.connect(self.refresh)
        toolbar.addWidget(label('Sort by'))
        toolbar.addWidget(self.sort_by)
        self.sync_button = button('Refresh catalog', self.sync)
        toolbar.addWidget(self.sync_button)
        layout.addLayout(toolbar)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.setChildrenCollapsible(False)
        layout.addWidget(split, 1)
        list_panel = QWidget()
        list_layout = QVBoxLayout(list_panel)
        list_layout.setContentsMargins(0, 0, 0, 0)
        list_layout.setSpacing(0)
        self.list_title = label('All Games', 'paneTitle')
        list_layout.addWidget(self.list_title)
        self.table = QTableWidget(0, 5)
        self.table.setAccessibleName('Games')
        self.table.setHorizontalHeaderLabels(['Title', 'Developer', 'Year', 'Category', 'Status'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(44)
        self.table.setIconSize(artwork.THUMBNAIL_SIZE)
        self.table.verticalScrollBar().valueChanged.connect(self.schedule_artwork)
        self.table.viewport().installEventFilter(self)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 100), (2, 46), (3, 96), (4, 120)):
            self.table.setColumnWidth(column, width)
        self.table.itemSelectionChanged.connect(self.selection)
        self.table.cellDoubleClicked.connect(lambda *_: self.play_or_install())
        list_layout.addWidget(self.table, 1)
        split.addWidget(list_panel)
        split.addWidget(self.make_details())
        split.setSizes([575, 340])
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        return page

    def make_details(self):
        panel = QFrame()
        panel.setObjectName('detailPanel')
        panel.setMinimumWidth(285)
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(label('Game information', 'paneTitle'))
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        details = QWidget()
        details.setObjectName('details')
        content = QVBoxLayout(details)
        content.setContentsMargins(10, 5, 10, 8)
        self.game_title = label('', 'gameTitle')
        self.game_title.setWordWrap(True)
        content.addWidget(self.game_title)
        self.description = label()
        self.description.setWordWrap(True)
        self.preview = label('', 'preview')
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(70)
        self.preview.setMaximumHeight(210)
        self.preview.installEventFilter(self)
        content.addWidget(self.preview)
        self.preview_button = button('Load artwork', self.load_screenshot)
        preview_controls = QHBoxLayout()
        self.preview_choice = QComboBox()
        self.preview_choice.setAccessibleName('Game artwork')
        self.preview_choice.currentIndexChanged.connect(self.preview_changed)
        preview_controls.addWidget(self.preview_choice)
        preview_controls.addWidget(self.preview_button)
        preview_controls.addStretch()
        content.addLayout(preview_controls)
        content.addWidget(self.description)
        self.game_form = QFormLayout()
        self.game_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.game_fields = {}
        for field in ('Developer', 'Publisher', 'Release year', 'Category', 'Status', 'Ruffle', 'Offline', 'Size', 'Collection', 'Source', 'SHA-256'):
            if field in ('SHA-256', 'Source'):
                value = QPlainTextEdit()
                value.setReadOnly(True)
                value.setAccessibleName(field)
                value.setObjectName('checksum' if field == 'SHA-256' else 'sourceField')
                value.setWordWrapMode(QTextOption.WrapMode.WrapAnywhere)
                value.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
                value.setFixedHeight(44)
            else:
                value = label()
                value.setWordWrap(True)
                value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.game_fields[field] = value
            self.game_form.addRow(label(field, 'fieldName'), value)
        content.addLayout(self.game_form)
        self.details_button = button('More details...', self.show_game_details)
        content.addWidget(self.details_button, alignment=Qt.AlignmentFlag.AlignLeft)
        content.addStretch()
        scroll.setWidget(details)
        side.addWidget(scroll, 1)
        self.game_update = button('Update', self.update_game)
        side.addWidget(self.game_update, alignment=Qt.AlignmentFlag.AlignHCenter)
        buttons = QHBoxLayout()
        buttons.setContentsMargins(8, 0, 8, 8)
        self.play_button = button('Play', self.play_or_install, 'primary')
        self.favorite_button = button('Favorite', self.toggle_favorite)
        self.remove_button = button('Uninstall...', self.remove_game)
        for control in (self.play_button, self.favorite_button, self.remove_button):
            buttons.addWidget(control)
        side.addLayout(buttons)
        return panel

    def make_menus(self):
        file_menu = self.menuBar().addMenu('&File')
        self.import_action = file_menu.addAction('&Import SWF...', self.import_local, 'Ctrl+I')
        file_menu.addAction('Open local storage', self.open_storage)
        file_menu.addSeparator()
        file_menu.addAction('E&xit', self.close, 'Alt+F4')
        view = self.menuBar().addMenu('&View')
        for index, text in enumerate(SECTIONS):
            view.addAction(text, partial(self.nav.setCurrentRow, index), f'Ctrl+{index + 1}')
        view.addSeparator()
        view.addAction('Focus search', self.focus_search, 'Ctrl+F')
        library = self.menuBar().addMenu('&Library')
        library.addAction('Play / Download', self.play_or_install, 'Ctrl+Return')
        library.addAction('Toggle favorite', self.toggle_favorite)
        self.game_profile_action = library.addAction('Game performance...', partial(self.edit_performance, True))
        self.local_artwork_menu = library.addMenu('Set local artwork')
        for kind in artwork_pack.ROLES:
            self.local_artwork_menu.addAction(kind.capitalize() + '...', partial(self.set_local_artwork, kind))
        self.pack_action = library.addAction('Import artwork pack...', self.import_artwork_pack)
        library.addAction('Uninstall game...', self.remove_game)
        library.addSeparator()
        library.addAction('Refresh catalog', self.sync, 'F5')
        tools = self.menuBar().addMenu('&Tools')
        tools.addAction('Check for Updates', partial(self.check_updates, manual=True))
        tools.addAction('Manage Ruffle', partial(self.nav.setCurrentRow, SETTINGS))
        tools.addAction('Default performance...', partial(self.edit_performance, False))
        self.cancel_action = tools.addAction('Cancel transfer', self.cancel_transfer)
        help_menu = self.menuBar().addMenu('&Help')
        help_menu.addAction('Project on GitHub', partial(self.open_link, f'https://github.com/{REPO}'))
        help_menu.addAction('About Flash Archive', self.about)

    def open_link(self, link):
        QDesktopServices.openUrl(QUrl(link))

    def open_storage(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(core.DATA)))

    def focus_search(self):
        if self.nav.currentRow() not in LIBRARY_SECTIONS:
            self.nav.setCurrentRow(ALL)
        self.search.setFocus()
        self.search.selectAll()

    def navigate(self, index):
        if index < 0:
            return
        self.pages.setCurrentIndex({DOWNLOADS: 1, SETTINGS: 2}.get(index, 0))
        if index in LIBRARY_SECTIONS:
            self.list_title.setText(SECTIONS[index])
            self.update_categories()
            self.refresh()

    def edit_performance(self, per_game, checked=False):
        game = self.selected
        if self.closing or (per_game and not (game and game['_aliases'])):
            return
        game_id = game['id'] if per_game else None
        values = performance.normalize_settings(self.values['performance'])
        profile = values['games'].get(game_id, {}) if per_game else values['default']
        dialog = QDialog(self)
        dialog.setWindowTitle('Game performance' if per_game else 'Default performance')
        layout = QVBoxLayout(dialog)
        if per_game:
            layout.addWidget(label(game['title']))
        note = label('Applies to the next launch. Overrides are verified for Ruffle v0.8.0. '
                     'GPU support depends on the system. Quality is a stage preference, not an FPS guarantee.')
        note.setWordWrap(True)
        layout.addWidget(note)
        form = QFormLayout()
        names = {
            'graphics': 'Graphics backend', 'power': 'GPU power preference', 'quality': 'Stage quality',
        }
        labels = {
            'ruffle': 'Use Ruffle preferences', 'default': 'Automatic backend', 'vulkan': 'Vulkan',
            'dx12': 'Direct3D 12', 'gl': 'OpenGL', 'low': 'Low', 'medium': 'Medium', 'high': 'High',
        }
        controls = {}
        for key, options in performance.OPTIONS.items():
            combo = QComboBox()
            if per_game:
                inherited = values['default'].get(key, 'ruffle')
                combo.addItem(f'Inherit ({labels[inherited]})', '')
            for option in options:
                if option == 'dx12' and sys.platform != 'win32':
                    continue
                combo.addItem(labels[option], option)
            combo.setCurrentIndex(max(0, combo.findData(profile.get(key, '' if per_game else 'ruffle'))))
            controls[key] = combo
            form.addRow(names[key], combo)
        layout.addLayout(form)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                   QDialogButtonBox.StandardButton.Cancel |
                                   QDialogButtonBox.StandardButton.Reset)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        def reset():
            for combo in controls.values():
                combo.setCurrentIndex(0)
        buttons.button(QDialogButtonBox.StandardButton.Reset).clicked.connect(reset)
        layout.addWidget(buttons)
        dialog.resize(460, 250)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            updated = {key: combo.currentData() for key, combo in controls.items()}
            self.save_setting('performance', performance.set_profile(values, game_id, updated))

    def save_setting(self, key, value):
        updated = {**self.values, key: value}
        try:
            atomic_json(self.settings_path, updated)
        except OSError as exc:
            self.warn(f'Could not save settings: {exc}')
            return
        self.values = updated
        if key == 'interval_hours':
            self.set_check_interval()
        elif key == 'prereleases':
            self.app_offer = None
            self.engine_offers = []
            self.settings.available.clear()
            self.settings.latest_engine.setText('Not checked')
            self.settings.latest_launcher.setText('Not checked')
            self.update_controls()
        elif key == 'favorites':
            self.refresh()

    def set_check_interval(self):
        self.check_timer.start(self.values['interval_hours'] * 3600 * 1000)

    def startup(self):
        self.sync(quiet=True)
        self.check_updates()

    def run_job(self, key, task, done=lambda result: None, quiet=False):
        if self.closing or key in self.jobs:
            return False
        job = Job(task, done, quiet)
        self.jobs[key] = job
        job.signals.complete.connect(self.finished, Qt.ConnectionType.QueuedConnection)
        if key == 'transfer':
            job.signals.progress.connect(self.downloads.advance, Qt.ConnectionType.QueuedConnection)
        self.pool.start(job)
        self.update_controls()
        return True

    @Slot(object, str, str)
    def finished(self, result, status, error):
        sender = self.sender()
        key = next((key for key, job in self.jobs.items() if job.signals is sender), None)
        if key is None:
            return
        job = self.jobs.pop(key)
        if key == 'transfer':
            self.downloads.finish(status, error)
            self.statusBar().showMessage(f'Transfer {status.lower()}', 8000)
        if status == 'Complete':
            job.done(result)
        elif key == 'artwork':
            if status == 'Cancelled':
                self.schedule_artwork()
            else:
                job.done(None)
        else:
            if key == 'catalog':
                self.artwork_online = False
                self.network.setText('Catalog offline · cached' if self.remote.complete else 'Catalog offline')
                self.selection()
            self.statusBar().showMessage(error or status, 15000)
            if status == 'Failed' and not job.quiet and not self.closing:
                self.warn(error)
        self.update_controls()
        if self.closing and not self.jobs:
            QTimer.singleShot(0, self.close)

    def warn(self, text):
        box = QMessageBox(QMessageBox.Icon.Warning, NAME, text, parent=self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.exec()

    def sync(self, checked=False, *, quiet=False):
        def done(data):
            self.remote = data
            self.artwork_online = True
            self.artwork_misses.clear()
            self.network.setText(f'Catalog · {data.catalog["catalog_version"]}')
            self.load_library()
            self.statusBar().showMessage(
                f'{len(data.catalog["games"])} approved games · {len(data.assets)} published SWF files', 8000,
            )

        if self.run_job('catalog', lambda _, cancel: collections.synchronize(cancel), done, quiet):
            self.network.setText('Catalog · connecting')
            self.selection()

    def load_library(self):
        self.local = {game['id']: game for game in core.library()}
        self.library_entries = library_view.library_rows(self.remote, self.local.values())
        self.discoveries = library_view.discovery_rows(self.remote, self.review)
        try:
            locally_saved = core.local_artworks()
        except (ValueError, OSError):
            locally_saved = {}
            self.statusBar().showMessage('Local artwork index is unreadable. Games remain available.', 15000)
        for game in (*self.library_entries, *self.discoveries):
            entry = locally_saved.get(game['sha256'], {})
            for kind in artwork_pack.ROLES:
                image = entry.get(kind)
                # A private pack must not mask new public media. An explicit
                # manual replacement is still a per-user preference.
                if game.get('_builds') and isinstance(image, dict) and 'reuse_rights' in image:
                    continue
                if isinstance(image, dict) and image.get('local') is True and self.artwork_reference(image):
                    game['_local_' + kind] = image
            if game.get('origin') == 'local' and not game['_builds'] and entry.get('game_id'):
                details = entry.get('details', {})
                try:
                    artwork_pack.validate_details(details)
                except ValueError:
                    continue
                if game.get('creator') == 'Local import':
                    for key, field in (('title', 'title'), ('creator', 'developer')):
                        if isinstance(entry.get(field), str) and entry[field]:
                            game[key] = entry[field]
                for key, value in details.items():
                    game.setdefault(key, value)
        self.update_categories()
        self.refresh()

    def update_categories(self):
        current = self.category.currentText()
        entries = self.discoveries if self.nav.currentRow() == DISCOVERIES else self.library_entries
        values = {value for game in entries for value in library_view.categories(game)}
        self.category.blockSignals(True)
        self.category.clear()
        self.category.addItems(['All categories', *sorted(values, key=str.casefold)])
        self.category.setCurrentIndex(max(0, self.category.findText(current)))
        self.category.blockSignals(False)

    def refresh(self, *_):
        previous = self.selected['id'] if self.selected else None
        category = self.category.currentText() if self.category.currentIndex() > 0 else ''
        section = self.nav.currentRow()
        entries = self.discoveries if section == DISCOVERIES else self.library_entries
        rows = library_view.filtered_rows(
            entries, self.search.text(), category, self.sort_by.currentText(), self.values['favorites'],
            installed=section == INSTALLED, favorites=section == FAVORITES,
            available=section == AVAILABLE, imports=section == IMPORTS,
        )
        self.rows = rows
        favorites = set(self.values['favorites'])
        signals_blocked = self.table.blockSignals(True)
        updates_enabled = self.table.updatesEnabled()
        self.table.setUpdatesEnabled(False)
        try:
            self.table.clearContents()
            self.table.setRowCount(len(rows))
            select = 0
            for row, game in enumerate(rows):
                if game['id'] == previous:
                    select = row
                status = 'Playing' if game['id'] in self.processes else game['_status']
                category_text = ', '.join(library_view.categories(game))
                for column, value in enumerate((game['title'], game['creator'], game.get('year', ''), category_text, status)):
                    item = QTableWidgetItem(str(value))
                    item.setToolTip(str(value))
                    if column == 0:
                        if library_view.is_favorite(game, favorites):
                            item.setText(f'★ {value}')
                        item.setIcon(self.game_icon(game))
                    self.table.setItem(row, column, item)
            if rows:
                self.table.selectRow(select)
        finally:
            self.table.blockSignals(signals_blocked)
            self.table.setUpdatesEnabled(updates_enabled)
        self.count.setText(f'{len(rows)} shown · {len(self.local)} installed')
        self.selection()

    def selection(self):
        old_game = self.selected
        old_media = self.preview_choice.currentData()
        row = self.table.currentRow()
        self.selected = self.rows[row] if 0 <= row < len(self.rows) else None
        game = self.selected
        self.game_title.setText(game['title'] if game else 'No games in this view')
        if game:
            description = game.get('description', '')
        elif self.search.text() or self.category.currentIndex() > 0:
            description = 'Try a different search or category.'
        elif self.nav.currentRow() == DISCOVERIES:
            description = 'Published files pending review or requiring a metadata check appear here.'
        elif self.nav.currentRow() == IMPORTS:
            description = 'Use File → Import SWF to add a personal copy.'
        elif self.nav.currentRow() == FAVORITES:
            description = 'Choose Favorite on a game to find it here.'
        elif self.nav.currentRow() == INSTALLED:
            description = 'Choose a game in Available and click Download.'
        elif 'catalog' in self.jobs:
            description = 'Checking GitHub for published games…'
        elif not self.artwork_online:
            description = 'No games cached here. Refresh the catalog when connected.'
        else:
            description = 'No games available for download. Check Discoveries for files awaiting review.'
        self.description.setText(description)
        self.description.setVisible(bool(description))
        media = library_view.artwork(game) if game else []
        self.preview_choice.blockSignals(True)
        self.preview_choice.clear()
        if media and media[0][0] not in ('Local gameplay', 'Gameplay', 'Screenshot'):
            self.preview_choice.addItem('Gameplay unavailable', None)
        for name, image in media:
            self.preview_choice.addItem(name, image)
        same_game = bool(game and old_game and old_game['id'] == game['id'])
        if same_game and old_media:
            index = self.preview_choice.findData(old_media)
            if index >= 0:
                self.preview_choice.setCurrentIndex(index)
        self.preview_choice.blockSignals(False)
        self.preview_choice.setVisible(self.preview_choice.count() > 1)
        self.preview_button.setVisible(bool(media))
        self.preview.setVisible(bool(game))
        self.details_button.setVisible(bool(game))
        if not same_game or old_media != self.preview_choice.currentData():
            self.preview_changed()
        self.schedule_artwork()

        fields = {}
        if game:
            info = game.get('compatibility') or {}
            compatibility = str(info.get('status', 'Unknown')).capitalize()
            if info.get('ruffle_version'):
                compatibility += f' ({info["ruffle_version"]})'
            size = game.get('size_bytes')
            fields = {
                'Developer': game['creator'], 'Publisher': game.get('publisher', ''), 'Release year': game.get('year', ''),
                'Category': ', '.join(library_view.categories(game)),
                'Status': 'Running in Ruffle' if game['id'] in self.processes else game['_status'],
                'Ruffle': compatibility, 'Offline': str(game.get('offline', 'Unknown')).capitalize(),
                'Size': format_size(size) if type(size) is int else '',
                'Collection': (game.get('_asset') or {}).get('tag') or game.get('collection', ''),
                'Source': game.get('source_url', 'Local SWF' if game['_installed'] else ''),
                'SHA-256': game['sha256'],
            }
        for key, widget in self.game_fields.items():
            text = str(fields.get(key, ''))
            if isinstance(widget, QPlainTextEdit):
                widget.setPlainText(text)
            else:
                widget.setText(text)
            self.game_form.setRowVisible(widget, bool(text))
        self.update_controls()

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Type.Show, QEvent.Type.Resize):
            self.schedule_artwork()
        return super().eventFilter(watched, event)

    def schedule_artwork(self, *_):
        if not self.closing:
            self.artwork_timer.start()

    @staticmethod
    def artwork_reference(image):
        if not isinstance(image, dict):
            return None
        try:
            key = core.artwork_key(image)
        except ValueError:
            return None
        origin = 'local' if image.get('local') is True else image.get('url')
        return (key, origin) if isinstance(origin, str) else None

    def cached_artwork(self, image):
        reference = self.artwork_reference(image)
        if reference is not None and reference[0] in self.artwork_cache:
            key = reference[0]
            self.artwork_cache.move_to_end(key)
            return self.artwork_cache[key]
        return None

    def game_icon(self, game):
        cached = self.cached_artwork(library_view.thumbnail(game))
        return cached[1] if cached else self.placeholder_icon

    def visible_games(self):
        first = self.table.rowAt(0)
        if first < 0:
            return range(0)
        last = self.table.rowAt(self.table.viewport().height() - 1)
        if last < 0:
            last = len(self.rows) - 1
        return range(first, min(last + 1, len(self.rows)))

    def update_artwork(self):
        if self.closing or not self.table.isVisible():
            return
        selected_image = self.preview_choice.currentData()
        requests = [selected_image]
        self.paint_preview()
        for row in self.visible_games():
            game = self.rows[row]
            image = library_view.thumbnail(game)
            requests.append(image)
            item = self.table.item(row, 0)
            icon = self.game_icon(game)
            if item is not None and item.icon().cacheKey() != icon.cacheKey():
                item.setIcon(icon)

        if 'artwork' in self.jobs:
            if self.pending_artwork not in map(self.artwork_reference, requests):
                self.jobs['artwork'].cancel.set()
            return
        for image in requests:
            reference = self.artwork_reference(image)
            if reference is None or self.cached_artwork(image):
                continue
            manual = reference == self.artwork_retry
            if not manual and reference in self.artwork_misses:
                continue
            if manual:
                self.artwork_retry = None
            self.fetch_artwork(image, reference, allow_download=manual or self.artwork_online)
            break

    def fetch_artwork(self, image, reference, *, allow_download):
        def result(picture):
            if picture is None:
                if allow_download or not self.artwork_online or image.get('local') is True:
                    self.artwork_misses.add(reference)
            else:
                pixmap = QPixmap.fromImage(picture)
                key = reference[0]
                self.artwork_cache[key] = (pixmap, artwork.icon(pixmap))
                self.artwork_cache.move_to_end(key)
                if len(self.artwork_cache) > 64:
                    self.artwork_cache.popitem(last=False)
            self.schedule_artwork()

        self.pending_artwork = reference
        self.run_job('artwork', lambda progress, cancel: artwork.load(
            image, progress, cancel, allow_download=allow_download,
        ), result, quiet=True)

    def preview_changed(self):
        self.paint_preview()
        self.schedule_artwork()

    def paint_preview(self):
        image = self.preview_choice.currentData()
        exact = self.cached_artwork(image)
        cached = exact
        source = cached[0] if cached else self.placeholder
        width, height = (max(1, self.preview.width() - 8), 196) if cached else (65, 65)
        render_key = (source.cacheKey(), width, height, bool(cached))
        if render_key != self.preview_render_key:
            picture = source.scaled(width, height, Qt.AspectRatioMode.KeepAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation)
            self.preview_render_key = render_key
            self.preview.setFixedHeight(max(70, picture.height() + 2))
            self.preview.setPixmap(picture)
        self.preview.setToolTip(self.preview_choice.currentText() if cached else 'Flash Archive placeholder')
        self.preview_button.setVisible(bool(image) and not exact)

    def load_screenshot(self):
        self.artwork_retry = self.artwork_reference(self.preview_choice.currentData())
        self.schedule_artwork()

    def set_local_artwork(self, kind):
        game = self.selected
        if not game or not self.local_artwork_menu.isEnabled():
            return
        source, _ = QFileDialog.getOpenFileName(self, 'Choose a local game image', '', 'Images (*.png *.jpg *.jpeg)')
        if source:
            self.run_job('attach-artwork', lambda *_: artwork.attach(game['sha256'], Path(source), kind),
                         self.artwork_updated)

    def artwork_updated(self, _):
        self.artwork_misses.clear()
        self.load_library()

    def import_artwork_pack(self):
        source, _ = QFileDialog.getOpenFileName(self, 'Choose a reviewed artwork pack', '', 'Artwork pack (*.zip)')
        if source:
            def apply_pack(_, cancel):
                report = artwork_pack.import_pack(Path(source), cancel)
                core.atomic_json(core.local_artwork_path() / 'import-report.json', report)
                return report

            def completed(report):
                self.artwork_updated(report)
                self.statusBar().showMessage(f"Artwork imported · {len(report['added'])} new associations. "
                                             "See catalog/local-artwork/import-report.json in local storage.", 20000)
            self.run_job('attach-artwork', apply_pack, completed)

    def show_game_details(self):
        if not self.selected:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(self.selected['title'])
        layout = QVBoxLayout(dialog)
        tabs = QTabWidget()
        for name, items in library_view.detail_sections(self.selected).items():
            pane = QPlainTextEdit()
            pane.setReadOnly(True)
            rows = [f'{key}  {value}' for key, value in items if value is not None and value != '']
            pane.setPlainText('\n\n'.join(rows) or 'No information recorded.')
            tabs.addTab(pane, name)
        layout.addWidget(tabs, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(570, 405)
        dialog.exec()

    def mutation_busy(self):
        return any(key in self.jobs for key in ('library', 'transfer', 'activate'))

    def update_controls(self):
        game = self.selected
        mutating = self.mutation_busy()
        playing = bool(game and game['id'] in self.processes)
        launching = 'launch' in self.jobs
        self.import_action.setEnabled(not mutating and not self.closing)
        self.sync_button.setEnabled('catalog' not in self.jobs and not self.closing)
        self.favorite_button.setEnabled(bool(game and game['_aliases']) and not self.closing)
        self.game_profile_action.setEnabled(bool(game and game['_aliases']) and not self.closing)
        favorite = game and library_view.is_favorite(game, self.values['favorites'])
        self.favorite_button.setText('Unfavorite' if favorite else 'Favorite')
        self.remove_button.setEnabled(bool(game and game['_installed']) and not mutating and not playing and not launching)
        if game and game['_installed']:
            play_text = 'Running' if playing else 'Play'
            runnable = not launching and not playing
        else:
            play_text = 'Download' if game and game['_remote'] else 'Unavailable'
            runnable = bool(game and game['_remote']) and not mutating
        self.play_button.setText(play_text)
        self.play_button.setEnabled(runnable and not self.closing)
        self.game_update.setVisible(bool(game and game['_update']))
        self.game_update.setEnabled(bool(game and game['_update']) and not mutating and not playing and not launching)
        self.preview_button.setEnabled('artwork' not in self.jobs and not self.closing)
        editable = 'attach-artwork' not in self.jobs and not self.closing
        self.pack_action.setEnabled(editable)
        self.local_artwork_menu.setEnabled(bool(game and core.SHA.fullmatch(game['sha256'])) and editable)
        checking = 'updates' in self.jobs
        self.settings.check.setEnabled(not checking and not self.closing)
        self.settings.update.setEnabled(bool(self.app_offer) and not mutating and not self.closing)
        self.settings.install_engine.setEnabled(bool(self.engine_offers) and not mutating and not self.closing)
        self.settings.activate.setEnabled(self.settings.installed.count() > 0 and not mutating and not self.closing)
        self.cancel_action.setEnabled(self.downloads.active)

    def toggle_favorite(self):
        if self.selected and self.favorite_button.isEnabled():
            favorites = set(self.values['favorites'])
            if library_view.is_favorite(self.selected, favorites):
                favorites.difference_update(self.selected['_aliases'])
            else:
                favorites.add(self.selected['id'])
            self.save_setting('favorites', sorted(favorites))

    def import_local(self):
        if not self.import_action.isEnabled():
            return
        filename, _ = QFileDialog.getOpenFileName(self, 'Import a local Flash game', '', 'Flash movies (*.swf)')
        if filename:
            self.import_path(Path(filename))

    def import_path(self, filename):
        def done(game_id):
            self.load_library()
            self.search.clear()
            self.category.setCurrentIndex(0)
            self.nav.setCurrentRow(IMPORTS)
            for row, game in enumerate(self.rows):
                if game_id in game['_aliases']:
                    self.table.selectRow(row)
                    break
            self.statusBar().showMessage('Local game imported', 5000)
        self.run_job('library', lambda *_: core.import_game(filename), done)

    def transfer(self, name, size, task, done, *, show=True):
        if self.mutation_busy() or not self.run_job('transfer', task, done, quiet=True):
            return
        self.downloads.begin(name, size)
        self.update_controls()
        if show:
            self.nav.setCurrentRow(DOWNLOADS)

    def cancel_transfer(self):
        if job := self.jobs.get('transfer'):
            job.cancel.set()
            self.downloads.cancel.setEnabled(False)
            self.statusBar().showMessage('Cancelling transfer...')

    def play_or_install(self):
        game = self.selected
        if not game or not self.play_button.isEnabled():
            return
        if game['_installed']:
            profile = performance.effective_profile(self.values['performance'], game['id'])
            def started(process):
                self.processes[game['id']] = process
                if not self.poll_timer.isActive():
                    self.poll_timer.start()
                self.refresh()
                self.statusBar().showMessage(f'Playing {game["title"]}', 5000)

            self.run_job('launch', lambda *_: runtime.play(game['_local'], profile=profile), started)
        elif game['_remote']:
            self.install_entry(game)

    def install_entry(self, game):
        current = next((item for item in self.library_entries if item['id'] == game['id']), None)
        if not current or current['_remote'] != game['_remote']:
            self.statusBar().showMessage('The catalog changed. Select the game again.', 5000)
            return
        entry = current['_remote']

        def installed(_):
            self.load_library()
            if self.nav.currentRow() == DOWNLOADS:
                self.search.clear()
                self.category.setCurrentIndex(0)
                self.nav.setCurrentRow(INSTALLED)
                for row, item in enumerate(self.rows):
                    if item['id'] == entry['id']:
                        self.table.selectRow(row)
                        break

        self.transfer(
            core.asset_filename(entry['download_url']), entry['size_bytes'],
            lambda progress, cancel: core.install_game(
                entry, progress, cancel, collection_asset=current['_offer_asset'],
            ),
            installed,
        )

    def update_game(self):
        game = self.selected
        if not game or not self.game_update.isEnabled():
            return
        version = game['_remote'].get('game_version', 'version unknown')
        prompt = (f'Install the catalog build of {game["title"]} ({version})?\n\n'
                  'The existing SWF and saves are kept. Save compatibility depends on the game.')
        if QMessageBox.question(self, 'Install updated game', prompt) == QMessageBox.StandardButton.Yes:
            self.install_entry(game)

    def remove_game(self):
        game = self.selected
        if not game or not self.remove_button.isEnabled():
            return
        if QMessageBox.question(self, 'Uninstall game', f'Remove the installed SWF for {game["title"]}?\nGame saves are kept.') == QMessageBox.StandardButton.Yes:
            self.run_job('library', lambda *_: core.remove_game(game['_local']['id']), lambda _: self.load_library())

    def poll_games(self):
        changed = False
        for game_id, process in tuple(self.processes.items()):
            status = process.poll()
            if status is not None:
                del self.processes[game_id]
                changed = True
                if status:
                    self.statusBar().showMessage(f'Ruffle exited with code {status}.', 12000)
                    LOG.warning('Ruffle process exited with code %d', status)
        if changed:
            self.refresh()
        if not self.processes:
            self.poll_timer.stop()

    def load_engines(self):
        self.current_runtime = runtime.current_engine()
        active, tag = self.current_runtime
        self.settings.current_engine.setText(tag)
        self.settings.installed.clear()
        for folder, version in runtime.installed_engines():
            origin = 'bundled' if folder == core.BASE / 'runtime' else 'local'
            self.settings.installed.addItem(f'{version} ({origin})' + (' · active' if folder == active else ''), folder)
            if folder == active:
                self.settings.installed.setCurrentIndex(self.settings.installed.count() - 1)
        self.update_controls()

    def check_updates(self, checked=False, *, manual=False, engine_only=False):
        check_engine = manual or engine_only or self.values['check_ruffle']
        check_app = not engine_only and (manual or self.values['check_launcher'])
        include_pre = self.values['prereleases']

        def task(_, cancel):
            results = {}
            for key, check in (
                ('engine', partial(releases.engine_versions, include_pre, engine_only) if check_engine else None),
                ('app', partial(releases.launcher_release, include_pre) if check_app else None),
            ):
                core.check_cancel(cancel)
                if check:
                    try:
                        results[key] = (check(), '')
                    except OPERATION_ERRORS as exc:
                        results[key] = (None, str(exc))
                        LOG.warning('%s update check failed (%s)', key, type(exc).__name__)
            return results

        def done(results):
            if self.values['prereleases'] != include_pre or self.closing:
                return
            errors = []
            if 'engine' in results:
                offered, error = results['engine']
                self.engine_offers = offered or []
                self.settings.available.clear()
                for asset in self.engine_offers:
                    self.settings.available.addItem(asset['tag'], asset)
                self.settings.latest_engine.setText('Check failed' if error else self.engine_offers[0]['tag'])
                if error:
                    errors.append(f'Ruffle: {error}')
            if 'app' in results:
                offered, error = results['app']
                self.app_offer = offered if offered and releases.is_newer(offered['tag'], VERSION) else None
                self.settings.latest_launcher.setText('Check failed' if error else offered['tag'] if offered else 'No eligible release')
                if error:
                    errors.append(f'Launcher: {error}')
            self.statusBar().showMessage('Update check complete' if not errors else ' / '.join(errors), 16000)
            if (self.values['auto_install'] and self.engine_offers and 'engine' in results
                    and releases.is_newer(self.engine_offers[0]['tag'], self.current_runtime[1])
                    and not self.mutation_busy()):
                self.install_engine(self.engine_offers[0], automatic=True)

        if (check_engine or check_app) and self.run_job('updates', task, done, quiet=True):
            if manual or engine_only:
                self.nav.setCurrentRow(SETTINGS)
            if check_app:
                self.settings.latest_launcher.setText('Checking...')
            if check_engine:
                self.settings.latest_engine.setText('Checking...')

    def install_selected_engine(self):
        asset = self.settings.available.currentData()
        if asset and self.settings.install_engine.isEnabled():
            self.install_engine(asset)

    def install_engine(self, asset, automatic=False):
        if not automatic and QMessageBox.question(
            self, 'Install Ruffle',
            f'Install official Ruffle {asset["tag"]} from GitHub?\n'
            'The new version becomes active for the next game launched.',
        ) != QMessageBox.StandardButton.Yes:
            return
        self.transfer(
            asset['name'], asset['size'],
            lambda progress, cancel: runtime.install_engine(asset, runtime.runtime_root(), progress, cancel),
            lambda _: self.load_engines(), show=not automatic,
        )

    def activate_selected_engine(self):
        folder = self.settings.installed.currentData()
        if folder and self.settings.activate.isEnabled():
            self.run_job('activate', lambda *_: runtime.activate_engine(folder), lambda _: self.load_engines())

    def update_app(self):
        asset = self.app_offer
        if not asset or not self.settings.update.isEnabled():
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(f'Flash Archive {asset["tag"]}')
        layout = QVBoxLayout(dialog)
        tag = asset['tag']
        layout.addWidget(label(f'Flash Archive {VERSION} → {tag}'))
        notes = QPlainTextEdit(asset['notes'] or 'No release notes were provided.')
        notes.setReadOnly(True)
        layout.addWidget(notes)
        controls = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        controls.rejected.connect(dialog.reject)
        if releases.UPDATE_SIGNERS:
            controls.addButton('Download installer', QDialogButtonBox.ButtonRole.AcceptRole)
            controls.accepted.connect(dialog.accept)
        else:
            layout.addWidget(label('This build has no trusted update signer. Review the release on GitHub.'))
            link = controls.addButton('Open release', QDialogButtonBox.ButtonRole.ActionRole)
            link.clicked.connect(partial(self.open_link, f'https://github.com/{REPO}/releases/tag/{tag}'))
        layout.addWidget(controls)
        dialog.resize(570, 350)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        def done(path):
            if not self.closing and QMessageBox.question(
                self, 'Run verified installer',
                f'Windows validated the trusted publisher for {tag}. Close Flash Archive and run Setup?',
            ) == QMessageBox.StandardButton.Yes:
                self.installer_candidate = (path, asset)
                self.close()

        self.transfer(asset['name'], asset['size'],
                      lambda progress, cancel: releases.prepare_installer(asset, progress, cancel), done)

    def about(self):
        self.about_dialog().exec()

    def about_dialog(self):
        box = QMessageBox(self)
        box.setWindowTitle('About Flash Archive')
        box.setIconPixmap(QPixmap(str(core.ASSETS / 'logo.png')).scaled(54, 54))
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(f'{NAME} · {EDITION}\n{APP_NAME} {VERSION}')
        box.setInformativeText(f'Created by {AUTHOR}\nDeveloper: {DEVELOPER}\nPublished by {PUBLISHER}\n'
                               f'{COPYRIGHT}\nGPL-3.0-or-later\n\nPowered by Ruffle (MIT / Apache-2.0).\n{SLOGAN}')
        return box

    def closeEvent(self, event):
        if self.jobs:
            self.closing = True
            for job in self.jobs.values():
                job.cancel.set()
            self.statusBar().showMessage('Closing after current operations stop...')
            self.update_controls()
            event.ignore()
        else:
            event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(VERSION)
    app.setOrganizationName(PUBLISHER)
    app.setStyle('Fusion')
    app.setFont(QFont('Tahoma', 9))
    try:
        core.DATA.mkdir(parents=True, exist_ok=True)
        log_dir = core.DATA / 'logs'
        log_dir.mkdir(exist_ok=True)
        handler = RotatingFileHandler(log_dir / 'launcher.log', maxBytes=256 * 1024, backupCount=2, encoding='utf-8')
        handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s %(message)s'))
        logging.getLogger('flasharchive').addHandler(handler)
        lock = QLockFile(str(core.DATA / 'launcher.lock'))
        lock.setStaleLockTime(0)
        if not lock.tryLock(0):
            QMessageBox.warning(None, NAME, 'The Flash Archive library is already open or cannot be locked.')
            return 1
        app.setStyleSheet((core.ASSETS / 'dark.qss').read_text(encoding='utf-8'))
        window = Window()
    except OSError as exc:
        QMessageBox.critical(None, NAME, f'Could not open local storage: {exc}')
        return 1
    window.show()
    code = app.exec()
    lock.unlock()
    if window.installer_candidate:
        path, asset = window.installer_candidate
        try:
            releases.run_installer(path, asset)
        except OPERATION_ERRORS as exc:
            QMessageBox.warning(None, NAME, f'Could not start Setup: {exc}')
            return 1
    return code
