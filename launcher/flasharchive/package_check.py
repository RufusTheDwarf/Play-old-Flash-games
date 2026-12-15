# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the actual frozen interpreter, Qt backend, catalog schema and player."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import traceback

from PySide6.QtCore import qVersion
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from . import REPO, VERSION, collections, core, runtime, saves


def check_saves():
    """Exercise migration and portable recovery with the frozen Windows APIs."""
    local = 'local-' + 'a' * 64
    movie = core.game_path(local)
    key = saves.key_path(saves.movie_url(local)) / 'probe.sol'
    original = saves.prepare(local, movie) / key
    original.parent.mkdir(parents=True)
    original.write_bytes(b'package probe')
    game_id = 'build-check-fixture'
    current = saves.prepare(game_id, movie, aliases=(local,)) / key
    backup = saves.reset(game_id)
    if current.exists() or not backup:
        raise ValueError('Save recovery archive missing')
    saves.import_backup(game_id, backup)
    if original.read_bytes() != b'package probe' or current.read_bytes() != original.read_bytes():
        raise ValueError('Frozen save migration or restore failed')


def check_store(app):
    """Exercise the frozen library with an isolated original metadata fixture."""
    from .ui import Window

    previous = core.DATA
    with tempfile.TemporaryDirectory(prefix='flash-archive-build-check-') as folder:
        core.DATA = Path(folder)
        window = None
        try:
            check_saves()
            if collections.cached_snapshot().catalog['games']:
                raise ValueError('Fresh package unexpectedly contains a game catalog')
            game = {
                'id': 'build-check-fixture', 'title': 'Build check fixture',
                'creator': 'Flash Archive test', 'source_url': 'https://example.com/fixture',
                'description': 'Synthetic catalog entry for the package smoke test.',
                'distribution': 'github_release',
                'download_url': f'https://github.com/{REPO}/releases/download/catalog-0.1.0/fixture.swf',
                'sha256': 'a' * 64, 'size_bytes': 18,
                'rights': {'status': 'authorized', 'evidence': 'Synthetic test metadata only'},
                'compatibility': {'status': 'playable', 'ruffle_version': 'test',
                                  'platform': 'test', 'notes': ''},
            }
            catalog = core.validate_catalog({
                'schema_version': 2, 'catalog_version': '0.1.0', 'games': [game],
            })
            asset = collections.asset_record({
                'id': 1, 'name': 'fixture.swf', 'state': 'uploaded',
                'browser_download_url': game['download_url'],
                'size': game['size_bytes'], 'digest': 'sha256:' + game['sha256'],
            }, {'tag_name': 'catalog-0.1.0'})
            core.atomic_json(collections.snapshot_path(), {
                'format': collections.SNAPSHOT_FORMAT, 'catalog': catalog,
                'assets': [asset], 'pages': {}, 'review': [],
            })
            window = Window(start_services=False)
            if (window.table.rowCount() != 1 or window.selected is None
                    or window.selected['id'] != game['id']
                    or window.game_title.text() != game['title']
                    or window.description.text() != game['description']
                    or not window.play_button.isEnabled()
                    or window.catalog_timer.isActive()):
                raise ValueError('Frozen launcher did not load the verified fixture catalog')
            window.show()
            app.processEvents()
        finally:
            if window is not None:
                window.close()
                window.deleteLater()
                app.processEvents()
            core.DATA = previous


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
        check_store(app)
        report.update(ruffle=tag, ruffle_output=player.stdout.strip(), store='ok', saves='ok', status='ok')
        result = 0
    except Exception:
        report.update(status='error', traceback=traceback.format_exc())
        result = 1
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return result
