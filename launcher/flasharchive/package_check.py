# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the actual frozen interpreter, Qt backend, catalog schema and player."""

import json
from pathlib import Path
import subprocess
import sys
import traceback

from PySide6.QtCore import qVersion
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import VERSION, core, runtime


def check_package(report_path: Path) -> int:
    report = {'launcher': VERSION, 'python': sys.version.split()[0], 'qt': qVersion()}
    try:
        app = QApplication(['FlashArchive'])
        report['qt_platform'] = app.platformName()
        app.setStyle('Fusion')
        app.setStyleSheet((core.ASSETS / 'dark.qss').read_text(encoding='utf-8'))
        icon = QIcon(str(core.ASSETS / 'flasharchive.ico'))
        if icon.pixmap(16, 16).isNull():
            raise ValueError('Windows application icon does not load')
        core.validate_catalog(core.EMPTY)
        if any((core.ASSETS / name).exists() for name in ('games.json', 'review-queue.json')):
            raise ValueError('Package must not contain a static collection manifest')
        engine = core.BASE / 'runtime'
        tag = runtime.engine_info(engine, verify=True)
        if not tag:
            raise ValueError('Bundled Ruffle executable failed integrity verification')
        player = subprocess.run(
            [str(engine / 'ruffle.exe'), '--version'],
            cwd=engine, capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=12, creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if player.returncode != 0:
            raise ValueError(f'Ruffle exited with {player.returncode}: {player.stderr}')
        report.update(ruffle=tag, ruffle_output=player.stdout.strip(), status='ok')
        result = 0
    except Exception:
        report.update(status='error', traceback=traceback.format_exc())
        result = 1
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result
