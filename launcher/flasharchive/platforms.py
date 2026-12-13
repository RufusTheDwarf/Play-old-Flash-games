# SPDX-License-Identifier: GPL-3.0-or-later
"""Platform-specific paths and official Ruffle assets."""

import os
import platform
import re
import sys
from pathlib import Path


def linux():
    return sys.platform.startswith('linux')


def supported():
    return sys.platform == 'win32' or (linux() and platform.machine().lower() in ('x86_64', 'amd64'))


def data_path():
    if sys.platform == 'win32':
        return Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local')) / 'FlashArchive'
    base = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    if not base.is_absolute():
        base = Path.home() / '.local/share'
    return base / 'FlashArchive'


def executable_name():
    return 'ruffle' if linux() else 'ruffle.exe'


def engine_asset(name):
    if not isinstance(name, str) or not supported():
        return False
    suffix = r'linux-x86_64\.tar\.gz' if linux() else r'windows-x86_64\.zip'
    return re.fullmatch(r'ruffle-[A-Za-z0-9._-]+-' + suffix, name) is not None
