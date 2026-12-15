# SPDX-License-Identifier: GPL-3.0-or-later
"""Report effective Windows path support without changing system policy."""
import sys
import tempfile
import winreg
from pathlib import Path


def main():
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r'SYSTEM\CurrentControlSet\Control\FileSystem') as key:
        try:
            policy = winreg.QueryValueEx(key, 'LongPathsEnabled')[0]
        except FileNotFoundError:
            policy = 'unset'
    print(f'Windows {sys.getwindowsversion().build}, Python {sys.version.split()[0]}, LongPathsEnabled={policy}')
    with tempfile.TemporaryDirectory(prefix='fa-probe-') as folder:
        parent = Path(folder)
        ordinary = parent / ('n' * (253 - len(str(parent).encode('utf-16-le')) // 2))
        try:
            ordinary.mkdir()
        except OSError as exc:
            if exc.winerror != 206:
                raise
            print('Ordinary 254-unit directory path rejected with WinError 206. Restricted-path run.')
        else:
            print('Ordinary 254-unit directory path accepted. Restricted Windows still needs a separate VM run.')


if __name__ == '__main__':
    main()
