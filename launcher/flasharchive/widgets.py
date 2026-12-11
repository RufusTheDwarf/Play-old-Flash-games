# SPDX-License-Identifier: GPL-3.0-or-later
"""The Downloads and Settings pages."""

import time
from functools import partial

from PySide6.QtCore import Qt, Signal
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
    def __init__(self, cancel):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.addWidget(label('Downloads', 'pageTitle'))
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(['File', 'Received', 'Total', 'Progress', 'Speed', 'Status'])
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
        self.detail.setAccessibleName('Transfer details')
        self.detail.setFixedHeight(67)
        layout.addWidget(self.detail)
        self.progress = QProgressBar()
        layout.addWidget(self.progress)
        self.cancel = button('Cancel transfer', cancel)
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
        self.set_cells({0: name, 1: '0 B', 2: format_size(size), 3: '0%', 4: '', 5: 'Connecting'})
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
        status = 'Verifying / preparing files' if received == size else 'Downloading'
        self.set_cells({1: format_size(received), 3: f'{fraction}%', 4: f'{format_size(rate)}/s', 5: status})
        self.progress.setRange(0, 100)
        self.progress.setValue(fraction)

    def finish(self, status, detail=''):
        self.set_cells({5: status})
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
        layout = QVBoxLayout(self)
        layout.addWidget(label('Settings', 'pageTitle'))
        versions = QGroupBox('Installed software and updates')
        form = QFormLayout(versions)
        self.current_launcher = label()
        self.latest_launcher = label('Not checked')
        self.current_engine = label()
        self.latest_engine = label('Not checked')
        form.addRow('Flash Archive version', self.current_launcher)
        form.addRow('Latest available version', self.latest_launcher)
        form.addRow('Ruffle installed version', self.current_engine)
        form.addRow('Ruffle latest available version', self.latest_engine)
        actions = QHBoxLayout()
        self.check = button('Check for Updates', check)
        self.update = button('Install launcher update...', update)
        actions.addWidget(self.check)
        actions.addWidget(self.update)
        actions.addStretch()
        form.addRow(actions)
        layout.addWidget(versions)

        ruffle = QGroupBox('Ruffle versions')
        form = QFormLayout(ruffle)
        self.installed = QComboBox()
        self.installed.setAccessibleName('Installed Ruffle versions')
        self.available = QComboBox()
        self.available.setAccessibleName('Available Ruffle versions')
        installed = QHBoxLayout()
        installed.addWidget(self.installed, 1)
        self.activate = button('Use selected version', activate)
        installed.addWidget(self.activate)
        available = QHBoxLayout()
        available.addWidget(self.available, 1)
        self.install_engine = button('Install selected version...', install_engine)
        available.addWidget(self.install_engine)
        available.addWidget(button('Find Ruffle versions', show_engines))
        form.addRow('Installed', installed)
        form.addRow('Available', available)
        layout.addWidget(ruffle)

        checks = QGroupBox('Update preferences')
        form = QFormLayout(checks)
        for key, text in (
            ('check_launcher', 'Check launcher updates on startup'),
            ('check_ruffle', 'Check Ruffle updates on startup'),
            ('prereleases', 'Include pre-releases'),
            ('auto_install', 'Automatically install Ruffle updates'),
        ):
            setting = QCheckBox(text)
            setting.setChecked(values[key])
            setting.toggled.connect(partial(self.changed.emit, key))
            form.addRow(setting)
        interval = QSpinBox()
        interval.setRange(1, 48)
        interval.setValue(values['interval_hours'])
        interval.setSuffix(' h')
        interval.valueChanged.connect(partial(self.changed.emit, 'interval_hours'))
        form.addRow('Check again every', interval)
        note = label('Launcher installers require confirmation before they run.')
        note.setWordWrap(True)
        form.addRow(note)
        layout.addWidget(checks)
        layout.addWidget(button('Open local storage', open_data), alignment=Qt.AlignmentFlag.AlignLeft)
        layout.addStretch()
