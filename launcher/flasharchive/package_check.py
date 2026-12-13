# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the actual frozen interpreter, Qt backend, embedded catalog and player."""

import json
from pathlib import Path
import subprocess
import sys
import traceback

from PySide6.QtCore import qVersion
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import VERSION, core, platforms, runtime


def check_package(report_path: Path) -> int:
    report = {'launcher': VERSION, 'python': sys.version.split()[0], 'qt': qVersion()}
    try:
        app = QApplication(['FlashArchive'])
        report['qt_platform'] = app.platformName()
        app.setStyle('Fusion')
        app.setStyleSheet((core.ASSETS / 'dark.qss').read_text(encoding='utf-8'))
        icon = QIcon(str(core.ASSETS / 'flasharchive.ico'))
        if icon.pixmap(16, 16).isNull():
            raise ValueError('Application icon does not load')
        if platforms.linux():
            core.validate_catalog(core.EMPTY)
        else:
            catalog = core.catalog_assets() / 'games.json'
            core.validate_catalog(json.loads(catalog.read_text(encoding='utf-8')))
        engine = core.BASE / 'runtime'
        tag = runtime.engine_info(engine, verify=True)
        if not tag:
            raise ValueError('Bundled Ruffle executable failed integrity verification')
        player = subprocess.run(
            [str(engine / platforms.executable_name()), '--version'],
            cwd=engine, capture_output=True, text=True, encoding='utf-8', errors='replace',
            timeout=12, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            env=platforms.external_environment(),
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
