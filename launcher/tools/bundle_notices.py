# SPDX-License-Identifier: GPL-3.0-or-later
"""Preserve license files from wheels and Python in the Windows distribution."""
import shutil
import sys
from importlib.metadata import distribution
from pathlib import Path

dest = Path(sys.argv[1]) / 'licenses'
dest.mkdir(exist_ok=True)
for name in ('LGPL-3.0.txt', 'Qt-third-party.txt'):
    shutil.copyfile(Path(__file__).resolve().parents[1] / 'licenses' / name, dest / name)
shutil.copyfile(Path(sys.base_prefix) / 'LICENSE.txt', dest / 'Python-LICENSE.txt')
for module in ('PySide6-Essentials', 'shiboken6', 'attrs', 'jsonschema',
               'jsonschema-specifications', 'packaging', 'referencing', 'rpds-py', 'PyInstaller'):
    package = distribution(module)
    folder = dest / f'{module}-{package.version}'
    folder.mkdir(exist_ok=True)
    metadata = package.read_text('METADATA') or ''
    (folder / 'METADATA').write_text(metadata, encoding='utf-8')
    for record in package.files or ():
        if '.dist-info/' in record.as_posix() and record.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE')):
            shutil.copyfile(record.locate(), folder / record.name)
