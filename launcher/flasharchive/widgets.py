# SPDX-License-Identifier: GPL-3.0-or-later
"""The Downloads and Settings pages."""

import time
from functools import partial

from PySide6.QtCore import Qt, Signal
from .i18n import LANGUAGES, translator

from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout, QHeaderView,
    QLabel, QPlainTextEdit, QProgressBar, QPushButton, QSpinBox, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget, QAbstractItemView,
)


def label(text='', name=''):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    if name:
        widget.setObjectName(name)
    return widget


def button(text, callback, name=''):
    widget = QPushButton(text)
    if name:
        widget.setObjectName(name)
    widget.clicked.connect(callback)
    return widget


def format_size(amount):
    for unit, scale in (('MiB', 1024**2), ('KiB', 1024)):
        if amount >= scale:
            return f'{amount / scale:,.1f} {unit}'
    return f'{amount:,} B'


class Downloads(QWidget):
    def __init__(self, cancel, language='en'):
        super().__init__()
        self.t = translator(language)
        layout = QVBoxLayout(self)
        layout.addWidget(label(self.t('Downloads'), 'pageTitle'))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels([self.t('File'), self.t('Received'), self.t('Total'), self.t('Progress'), self.t('Speed'), self.t('Status')])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.itemSelectionChanged.connect(self.show_detail)
        layout.addWidget(self.table, 1)
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setAccessibleName(self.t('Transfer details'))
        self.detail.setFixedHeight(67)
        layout.addWidget(self.detail)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.cancel = button(self.t('Cancel transfer'), cancel)
        self.cancel.setEnabled(False)
        layout.addWidget(self.cancel, alignment=Qt.AlignmentFlag.AlignRight)
        self.row = -1
        self.details = {}
        self.active = False

    def set_cells(self, fields):
        for column, text in fields.items():
            self.table.setItem(self.row, column, QTableWidgetItem(text))

    def begin(self, name, size):
        self.row = self.table.rowCount()
        self.table.insertRow(self.row)
        self.set_cells({0: name, 1: '0 B', 2: format_size(size), 3: '0%', 4: '', 5: self.t('Connecting')})
        self.started = time.monotonic()
        self.table.selectRow(self.row)
        self.table.scrollToBottom()
        self.progress.setRange(0, 0)
        self.active = True
        self.cancel.setEnabled(True)

    def advance(self, received, size):
        if received == 0:
            self.started = time.monotonic()
        fraction = received * 100 // size
        rate = int(received / max(0.01, time.monotonic() - self.started))
        status = self.t('Verifying / preparing files' if received == size else 'Downloading')
        self.set_cells({1: format_size(received), 3: f'{fraction}%', 4: f'{format_size(rate)}/s', 5: status})
        self.progress.setRange(0, 100)
        self.progress.setValue(fraction)

    def finish(self, status, detail=''):
        self.set_cells({5: self.t(status)})
        self.details[self.row] = detail
        self.show_detail()
        self.cancel.setEnabled(False)
        self.active = False
        self.progress.setRange(0, 100)
        self.progress.setValue(100 if status == 'Complete' else 0)

    def show_detail(self):
        self.detail.setPlainText(self.details.get(self.table.currentRow(), ''))


class Settings(QWidget):
    changed = Signal(str, object)

    def __init__(self, values, check, show_engines, install_engine, activate, update, open_data):
        super().__init__()
        self.t = translator(values.get('language'))
        layout = QVBoxLayout(self)
        layout.addWidget(label(self.t('Settings'), 'pageTitle'))
        language_group = QGroupBox(self.t('Language'))
        language_form = QFormLayout(language_group)
        self.language = QComboBox()
        self.language.setAccessibleName(self.t('Interface language'))
        for code, name in LANGUAGES.items():
            self.language.addItem(name, code)
        self.language.setCurrentIndex(max(0, self.language.findData(values.get('language', 'en'))))
        self.language.currentIndexChanged.connect(
            lambda _: self.changed.emit('language', self.language.currentData())
        )
        language_form.addRow(self.t('Interface language'), self.language)
        language_note = label(self.t('Restart Flash Archive to apply the language change.'))
        language_note.setWordWrap(True)
        language_form.addRow(language_note)
        layout.addWidget(language_group)
        catalog = QGroupBox(self.t('Catalog refresh'))
        catalog_form = QFormLayout(catalog)
        self.catalog_interval = QComboBox()
        self.catalog_interval.setAccessibleName(self.t('Refresh the catalog in the background'))
        for minutes in (5, 10, 15, 30, 60, 0):
            text = self.t('Manual only after startup') if not minutes else self.t('{minutes} min', minutes=minutes)
            self.catalog_interval.addItem(text, minutes)
        minutes = values['catalog_refresh_minutes']
        if self.catalog_interval.findData(minutes) < 0:
            self.catalog_interval.addItem(self.t('{minutes} min', minutes=minutes), minutes)
        self.catalog_interval.setCurrentIndex(self.catalog_interval.findData(minutes))
        self.catalog_interval.currentIndexChanged.connect(
            lambda _: self.changed.emit('catalog_refresh_minutes', self.catalog_interval.currentData()))
        catalog_form.addRow(self.t('Refresh the catalog in the background'), self.catalog_interval)
        catalog_note = label(self.t('Metadata refreshes automatically. Game updates require confirmation.'))
        catalog_note.setWordWrap(True)
        catalog_form.addRow(catalog_note)
        layout.addWidget(catalog)
        versions = QGroupBox(self.t('Installed software and updates'))
        form = QFormLayout(versions)
        self.current_launcher = label()
        self.latest_launcher = label(self.t('Not checked'))
        self.current_engine = label()
        self.latest_engine = label(self.t('Not checked'))
        form.addRow(self.t('Flash Archive version'), self.current_launcher)
        form.addRow(self.t('Latest available version'), self.latest_launcher)
        form.addRow(self.t('Ruffle installed version'), self.current_engine)
        form.addRow(self.t('Ruffle latest available version'), self.latest_engine)
        actions = QHBoxLayout()
        self.check = button(self.t('Check for Updates'), check)
        self.update = button(self.t('Install launcher update...'), update)
        actions.addWidget(self.check)
        actions.addWidget(self.update)
        actions.addStretch()
        form.addRow(actions)
        layout.addWidget(versions)

        ruffle = QGroupBox(self.t('Ruffle versions'))
        form = QFormLayout(ruffle)
        self.installed = QComboBox()
        self.installed.setAccessibleName(self.t('Installed Ruffle versions'))
        self.available = QComboBox()
        self.available.setAccessibleName(self.t('Available Ruffle versions'))
        installed = QHBoxLayout()
        installed.addWidget(self.installed, 1)
        self.activate = button(self.t('Use selected version'), activate)
        installed.addWidget(self.activate)
        available = QHBoxLayout()
        available.addWidget(self.available, 1)
        self.install_engine = button(self.t('Install selected version...'), install_engine)
        available.addWidget(self.install_engine)
        available.addWidget(button(self.t('Find Ruffle versions'), show_engines))
        form.addRow(self.t('Installed'), installed)
        form.addRow(self.t('Available'), available)
        layout.addWidget(ruffle)

        checks = QGroupBox(self.t('Update preferences'))
        form = QFormLayout(checks)
        for key, text in (
            ('check_launcher', 'Check launcher updates on startup'),
            ('check_ruffle', 'Check Ruffle updates on startup'),
            ('prereleases', 'Include pre-releases'),
            ('auto_install', 'Automatically install Ruffle updates'),
        ):
            setting = QCheckBox(self.t(text))
            setting.setChecked(values[key])
            setting.toggled.connect(partial(self.changed.emit, key))
            form.addRow(setting)
        interval = QSpinBox()
        interval.setRange(1, 48)
        interval.setValue(values['interval_hours'])
        interval.setSuffix(' h')
        interval.valueChanged.connect(partial(self.changed.emit, 'interval_hours'))
        form.addRow(self.t('Check again every'), interval)
        note = label(self.t('Launcher installers require confirmation before they run.'))
        note.setWordWrap(True)
        form.addRow(note)
        layout.addWidget(checks)
        layout.addWidget(button(self.t('Open local storage'), open_data), alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()
