# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a portable Linux x86_64 directory and archive without installing it."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from flasharchive import platforms

REPO = ROOT.parent
WORK = ROOT / '.build-cache' / 'linux'
DIST = ROOT / 'dist' / 'linux'


def run(*args, cwd=ROOT, env=None):
    subprocess.run([str(arg) for arg in args], cwd=cwd, env=env, check=True)


def main():
    if not platforms.linux() or not platforms.supported():
        raise SystemExit('Build on Linux x86_64.')
    if os.geteuid() == 0:
        raise SystemExit('Build as a regular user, not root.')
    run(sys.executable, '-m', 'pip', 'check')
    run(sys.executable, 'scripts/validate_catalog.py', cwd=REPO)
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v', cwd=REPO)
    env = {**os.environ, 'QT_QPA_PLATFORM': 'offscreen'}
    run(sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v', env=env)
    run(sys.executable, 'tools/prepare_runtime.py')
    WORK.mkdir(parents=True, exist_ok=True)
    DIST.mkdir(parents=True, exist_ok=True)
    # Copy assets into build staging, leaving the source tree intact.
    assets = WORK / 'assets'
    shutil.copytree(ROOT / 'flasharchive/assets', assets, dirs_exist_ok=True)
    shutil.copyfile(REPO / 'catalog/games.schema.json', assets / 'games.schema.json')
    run(sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir',
        '--name', 'FlashArchive', '--workpath', WORK / 'work', '--specpath', WORK,
        '--distpath', DIST, '--add-data', f'{assets}:flasharchive/assets', ROOT / 'main.py')
    app = DIST / 'FlashArchive'
    shutil.copytree(ROOT / 'runtime', app / 'runtime')
    shutil.copyfile(REPO / 'LICENSE', app / 'LICENSE.txt')
    shutil.copyfile(REPO / 'THIRD_PARTY_NOTICES.md', app / 'THIRD_PARTY_NOTICES.md')
    shutil.copyfile(REPO / 'docs/LINUX.md', app / 'LINUX.md')
    run(sys.executable, 'tools/bundle_notices.py', app)

    with tempfile.TemporaryDirectory(dir=WORK) as temporary:
        report = Path(temporary) / 'package-check.json'
        run(app / 'FlashArchive', '--build-check', report,
            env={**env, 'XDG_DATA_HOME': temporary})
        result = json.loads(report.read_text(encoding='utf-8'))
        if result.get('status') != 'ok':
            raise RuntimeError('Frozen package failed validation')
        shutil.copyfile(report, app / 'package-check.json')

    archive = DIST / 'FlashArchive-Linux-x86_64.tar.gz'
    with tempfile.NamedTemporaryFile(dir=DIST, suffix='.part', delete=False) as stream:
        temporary = Path(stream.name)
    try:
        # PyInstaller's Linux package may contain required symbolic links.
        with tarfile.open(temporary, 'w:gz', dereference=False) as output:
            output.add(app, arcname='FlashArchive')
        os.replace(temporary, archive)
    finally:
        temporary.unlink(missing_ok=True)
    with archive.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    (DIST / 'SHA256SUMS.txt').write_text(f'{digest}  {archive.name}\n', encoding='ascii')
    print(f'{archive}\nSHA-256: {digest}')


if __name__ == '__main__':
    main()
