# SPDX-License-Identifier: GPL-3.0-or-later
"""Qt main window and command routing."""

import logging
import subprocess
import sys
import time
from functools import partial
from logging.handlers import RotatingFileHandler
from pathlib import Path
from threading import Event

from PySide6.QtCore import Qt, QObject, Signal, QRunnable, QThreadPool, QTimer, QUrl, QLockFile, Slot
from PySide6.QtGui import QDesktopServices, QFont, QIcon, QImageReader, QPixmap, QTextOption
from PySide6.QtWidgets import (
    QApplication, QAbstractItemView, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QFrame, QHBoxLayout, QHeaderView, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMessageBox, QPlainTextEdit, QScrollArea, QSplitter, QStackedWidget,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from jsonschema import ValidationError

from . import APP_NAME, AUTHOR, COPYRIGHT, DEVELOPER, EDITION, NAME, PUBLISHER, REPO, SLOGAN, VERSION
from . import core, releases, runtime
from .state import atomic_json, load_settings
from .widgets import Downloads, Settings, button, format_size, label

LOG = logging.getLogger(__name__)
SECTIONS = ('All Games', 'Installed Games', 'Favorites', 'Downloads', 'Settings')
ICONS = ('library', 'disk', 'star', 'download', 'tools')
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
        self.setWindowTitle(f'{APP_NAME}  |  {EDITION}')
        self.setWindowIcon(QIcon(str(core.ASSETS / 'flasharchive.ico')))
        self.resize(1100, 700)
        self.setMinimumSize(900, 560)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(4)
        self.jobs = {}
        self.closing = False
        self.rows = []
        self.selected = None
        self.remote = core.cached_catalog()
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
        self.network = label('Catalog · cached', 'statusText')
        self.count = label('', 'statusText')
        for widget in (self.count, self.network, label(f'v{VERSION}', 'statusText')):
            self.statusBar().addPermanentWidget(widget)
        self.load_library()
        self.load_engines()
        self.nav.setCurrentRow(0)
        self.statusBar().showMessage(warning or 'Ready')
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self.poll_games)
        self.poll_timer.start(700)
        self.check_timer = QTimer(self)
        self.check_timer.timeout.connect(self.check_updates)
        self.set_check_interval()
        QTimer.singleShot(0, self.startup)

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
        credit = QVBoxLayout()
        credit.addWidget(label(EDITION, 'edition'), alignment=Qt.AlignmentFlag.AlignRight)
        credit.addWidget(label(f'Created by {AUTHOR}', 'slogan'), alignment=Qt.AlignmentFlag.AlignRight)
        layout.addLayout(credit)
        return header

    def make_library(self):
        page = QWidget()
        layout = QVBoxLayout(page)
        toolbar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search by title or developer')
        self.search.setAccessibleName('Search games')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.refresh)
        toolbar.addWidget(self.search, 1)
        toolbar.addWidget(label('Category'))
        self.category = QComboBox()
        self.category.setAccessibleName('Category')
        self.category.currentTextChanged.connect(self.refresh)
        toolbar.addWidget(self.category)
        self.import_button = button('Import SWF...', self.import_local)
        self.sync_button = button('Refresh catalog', self.sync)
        toolbar.addWidget(self.import_button)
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
        self.table = QTableWidget(0, 4)
        self.table.setAccessibleName('Games')
        self.table.setHorizontalHeaderLabels(['Title', 'Developer', 'Category', 'Status'])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(24)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for column, width in ((1, 98), (2, 96), (3, 78)):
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
        content.addWidget(self.description)
        self.preview = label('', 'preview')
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(126)
        content.addWidget(self.preview)
        self.preview_button = button('Load screenshot', self.load_screenshot)
        content.addWidget(self.preview_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.game_form = QFormLayout()
        self.game_form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
        self.game_fields = {}
        for field in ('Developer', 'Release year', 'Category', 'Status', 'Ruffle', 'Offline', 'Size', 'Source', 'SHA-256'):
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
        content.addStretch()
        scroll.setWidget(details)
        side.addWidget(scroll, 1)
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
        file_menu.addAction('&Import SWF...', self.import_local, 'Ctrl+I')
        file_menu.addAction('Open local storage', self.open_storage)
        file_menu.addSeparator()
        file_menu.addAction('E&xit', self.close, 'Alt+F4')
        view = self.menuBar().addMenu('&View')
        for index, text in enumerate(SECTIONS):
            view.addAction(text, partial(self.nav.setCurrentRow, index), f'Ctrl+{index + 1}')
        view.addSeparator()
        view.addAction('Focus search', self.focus_search, 'Ctrl+F')
        library = self.menuBar().addMenu('&Library')
        library.addAction('Play / Install', self.play_or_install, 'Ctrl+Return')
        library.addAction('Toggle favorite', self.toggle_favorite)
        library.addAction('Uninstall game...', self.remove_game)
        library.addSeparator()
        library.addAction('Refresh catalog', self.sync, 'F5')
        tools = self.menuBar().addMenu('&Tools')
        tools.addAction('Check for Updates', partial(self.check_updates, manual=True))
        tools.addAction('Manage Ruffle', partial(self.nav.setCurrentRow, 4))
        self.cancel_action = tools.addAction('Cancel transfer', self.cancel_transfer)
        help_menu = self.menuBar().addMenu('&Help')
        help_menu.addAction('Project on GitHub', partial(self.open_link, f'https://github.com/{REPO}'))
        help_menu.addAction('About Flash Archive', self.about)

    def open_link(self, link):
        QDesktopServices.openUrl(QUrl(link))

    def open_storage(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(core.DATA)))

    def focus_search(self):
        if self.nav.currentRow() >= 3:
            self.nav.setCurrentRow(0)
        self.search.setFocus()
        self.search.selectAll()

    def navigate(self, index):
        self.pages.setCurrentIndex(0 if index < 3 else index - 2)
        if 0 <= index < 3:
            self.list_title.setText(SECTIONS[index])
            self.refresh()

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
        else:
            if key == 'catalog':
                self.network.setText('Catalog · cached')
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
            self.network.setText(f'Catalog · {data["catalog_version"]}')
            self.load_library()
            self.statusBar().showMessage(f'Catalog refreshed · {len(data["games"])} approved games', 5000)

        if self.run_job('catalog', lambda *_: core.sync_catalog(), done, quiet):
            self.network.setText('Catalog · connecting')

    def load_library(self):
        self.local = {game['id']: game for game in core.library()}
        current = self.category.currentText()
        categories = {game.get('category') for game in (*self.local.values(), *self.remote['games'])}
        self.category.blockSignals(True)
        self.category.clear()
        self.category.addItems(['All categories', *sorted(value for value in categories if isinstance(value, str) and value)])
        self.category.setCurrentIndex(max(0, self.category.findText(current)))
        self.category.blockSignals(False)
        self.refresh()

    def refresh(self, *_):
        previous = self.selected['id'] if self.selected else None
        remote = {game['id']: game for game in self.remote['games']}
        query = self.search.text().casefold().strip()
        section = self.nav.currentRow()
        category = self.category.currentText()
        rows = []
        for game_id in self.local.keys() | remote.keys():
            local = self.local.get(game_id)
            online = remote.get(game_id)
            game = {**(online or {}), **(local or {}), '_installed': bool(local), '_remote': online}
            if (section == 1 and not local) or (section == 2 and game_id not in self.values['favorites']):
                continue
            if query and query not in f'{game["title"]} {game["creator"]}'.casefold():
                continue
            if self.category.currentIndex() > 0 and category != game.get('category'):
                continue
            rows.append(game)
        rows.sort(key=lambda game: (game['title'].casefold(), game['id']))
        self.rows = rows
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(rows))
        select = 0
        for row, game in enumerate(rows):
            if game['id'] == previous:
                select = row
            status = 'Playing' if game['id'] in self.processes else 'Installed' if game['_installed'] else 'Available'
            for column, text in enumerate((game['title'], game['creator'], game.get('category', ''), status)):
                item = QTableWidgetItem(str(text))
                item.setToolTip(str(text))
                if column == 0 and game['id'] in self.values['favorites']:
                    item.setIcon(QIcon(str(core.ASSETS / 'star.png')))
                self.table.setItem(row, column, item)
        if rows:
            self.table.selectRow(select)
        self.table.blockSignals(False)
        self.count.setText(f'{len(rows)} shown · {len(self.local)} installed')
        self.selection()

    def selection(self):
        row = self.table.currentRow()
        self.selected = self.rows[row] if 0 <= row < len(self.rows) else None
        game = self.selected
        self.game_title.setText(game['title'] if game else 'No games in this view')
        self.description.setText(
            str(game.get('description', '')) if game else
            ('Try a different search or category.' if self.search.text() or self.category.currentIndex() > 0
             else 'Import a Flash game you have on this computer to start your library.')
        )
        self.description.setVisible(bool(self.description.text()))
        self.preview.clear()
        has_screenshot = bool(game and isinstance(game.get('screenshot'), dict))
        self.preview.setVisible(has_screenshot)
        self.preview_button.setVisible(has_screenshot)
        fields = {}
        if game:
            info = game.get('compatibility')
            info = info if isinstance(info, dict) else {}
            compatibility = str(info.get('status', 'Unknown')).capitalize()
            if info.get('ruffle_version'):
                compatibility += f' ({info["ruffle_version"]})'
            if info.get('notes'):
                compatibility += f' · {info["notes"]}'
            size = game.get('size_bytes')
            fields = {
                'Developer': game['creator'], 'Release year': game.get('year', ''),
                'Category': game.get('category', ''),
                'Status': 'Running in Ruffle' if game['id'] in self.processes else
                          'Installed' if game['_installed'] else 'Available',
                'Ruffle': compatibility, 'Offline': str(game.get('offline', 'Unknown')).capitalize(),
                'Size': format_size(size) if type(size) is int else '',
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

    def load_screenshot(self):
        game = self.selected
        if not game or 'screenshot' not in game:
            return

        def done(path):
            if not self.selected or self.selected.get('screenshot') != game['screenshot']:
                return
            reader = QImageReader(str(path))
            reader.setDecideFormatFromContent(True)
            size = reader.size()
            if bytes(reader.format()) not in {b'png', b'jpeg'} or not size.isValid() or size.width() * size.height() > 12_000_000:
                self.preview.setText('Unsupported screenshot')
                return
            pixmap = QPixmap.fromImage(reader.read())
            if pixmap.isNull():
                self.preview.setText('Could not display the screenshot')
                return
            self.preview.setPixmap(pixmap.scaled(
                self.preview.width(), 180, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
            ))
        if self.run_job('preview', lambda progress, cancel: core.screenshot(game, progress, cancel), done):
            self.preview.setText('Loading screenshot...')

    def mutation_busy(self):
        return any(key in self.jobs for key in ('library', 'transfer', 'activate'))

    def update_controls(self):
        game = self.selected
        mutating = self.mutation_busy()
        playing = bool(game and game['id'] in self.processes)
        launching = 'launch' in self.jobs
        self.import_button.setEnabled(not mutating and not self.closing)
        self.sync_button.setEnabled('catalog' not in self.jobs and not self.closing)
        self.favorite_button.setEnabled(bool(game) and not self.closing)
        self.favorite_button.setText('Unfavorite' if game and game['id'] in self.values['favorites'] else 'Favorite')
        self.remove_button.setEnabled(bool(game and game['_installed']) and not mutating and not playing and not launching)
        self.play_button.setText('Running' if playing else 'Play' if game and game['_installed'] else 'Install')
        self.play_button.setEnabled(bool(game) and not playing and not self.closing and
                                    (not launching if game and game['_installed'] else not mutating))
        checking = 'updates' in self.jobs
        self.settings.check.setEnabled(not checking and not self.closing)
        self.settings.update.setEnabled(bool(self.app_offer) and not mutating and not self.closing)
        self.settings.install_engine.setEnabled(bool(self.engine_offers) and not mutating and not self.closing)
        self.settings.activate.setEnabled(self.settings.installed.count() > 0 and not mutating and not self.closing)
        self.cancel_action.setEnabled(self.downloads.active)

    def toggle_favorite(self):
        if self.selected and not self.closing:
            favorites = set(self.values['favorites'])
            favorites.symmetric_difference_update({self.selected['id']})
            self.save_setting('favorites', sorted(favorites))

    def import_local(self):
        if not self.import_button.isEnabled():
            return
        filename, _ = QFileDialog.getOpenFileName(self, 'Import a local Flash game', '', 'Flash movies (*.swf)')
        if filename:
            self.import_path(Path(filename))

    def import_path(self, filename):
        def done(game_id):
            self.load_library()
            self.nav.setCurrentRow(1)
            for row, game in enumerate(self.rows):
                if game['id'] == game_id:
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
            self.nav.setCurrentRow(3)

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
            def started(process):
                self.processes[game['id']] = process
                self.refresh()
                self.statusBar().showMessage(f'Playing {game["title"]}', 5000)

            self.run_job('launch', lambda *_: runtime.play(game), started)
        elif game['_remote']:
            entry = game['_remote']
            self.transfer(
                core.asset_filename(entry['download_url']), entry['size_bytes'],
                lambda progress, cancel: core.install_game(entry, progress, cancel),
                lambda _: self.load_library(),
            )

    def remove_game(self):
        game = self.selected
        if not game or not self.remove_button.isEnabled():
            return
        if QMessageBox.question(self, 'Uninstall game', f'Remove the installed SWF for {game["title"]}?\nGame saves are kept.') == QMessageBox.StandardButton.Yes:
            self.run_job('library', lambda *_: core.remove_game(game['id']), lambda _: self.load_library())

    def poll_games(self):
        for game_id, process in tuple(self.processes.items()):
            status = process.poll()
            if status is not None:
                del self.processes[game_id]
                self.refresh()
                if status:
                    self.statusBar().showMessage(f'Ruffle exited with code {status}.', 12000)
                    LOG.warning('Ruffle process exited with code %d', status)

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
                self.nav.setCurrentRow(4)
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
