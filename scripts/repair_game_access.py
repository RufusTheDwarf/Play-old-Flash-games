# SPDX-License-Identifier: GPL-3.0-or-later
"""Repair only proven CPython elevated-temporary-directory ACLs on profile SWFs."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from ctypes import wintypes as w


def descriptor(path):
    # GetNamedSecurityInfo returns the owner and protected DACL without changing either.
    api = ctypes.WinDLL('advapi32', use_last_error=True)
    sd = w.HANDLE()
    error = api.GetNamedSecurityInfoW(str(path), 1, 5, None, None, None, None, ctypes.byref(sd))
    if error:
        raise ctypes.WinError(error)
    text = w.LPWSTR()
    try:
        if not api.ConvertSecurityDescriptorToStringSecurityDescriptorW(
                sd, 1, 5, ctypes.byref(text), None):
            raise ctypes.WinError(ctypes.get_last_error())
        return text.value
    finally:
        ctypes.windll.kernel32.LocalFree(text)
        ctypes.windll.kernel32.LocalFree(sd)


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def regular(path, directory=False):
    info = path.lstat()
    return (not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
            and (stat.S_ISDIR(info.st_mode) if directory else
                 stat.S_ISREG(info.st_mode) and info.st_nlink == 1))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('backup', type=Path, help='New, private JSON report outside the profile')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--expected', type=int, help='Abort unless this many files match')
    args = parser.parse_args()
    if os.name != 'nt':
        parser.error('Windows only')
    system = Path(os.environ['SystemRoot']) / 'System32'
    sid = subprocess.check_output([system / 'whoami.exe', '/user', '/fo', 'csv', '/nh'])
    user = re.search(rb'"(S-1-5-21-[0-9-]+)"', sid)[1].decode('ascii')
    root = Path(os.environ['LOCALAPPDATA']) / 'FlashArchive'
    games = root / 'games'
    if not regular(root, True) or not regular(games, True) or args.backup.resolve().is_relative_to(root.resolve()):
        parser.error('Use a plain profile directory and a separate backup path')
    plan = []
    for folder in sorted(games.iterdir()):
        if not regular(folder, True) or not re.fullmatch('[a-z0-9-]{1,100}', folder.name):
            continue
        meta = folder / 'game.json'
        if not meta.exists() or not regular(meta):
            continue
        game = json.loads(meta.read_text('utf-8'))
        movie = game.get('movie', 'game.swf')
        if game.get('id') != folder.name or not re.fullmatch(r'(game|[0-9a-f]{64})\.swf', movie):
            continue
        path = folder / movie
        if not path.exists() or not regular(path):
            continue
        acl = descriptor(path)
        if acl != 'O:BAD:P(A;;FA;;;SY)(A;;FA;;;BA)(A;;FA;;;OW)':
            continue
        digest = sha(path)
        if digest != game.get('sha256') or path.stat().st_size != game.get('size_bytes'):
            raise ValueError(f'Integrity mismatch, stopped before changing ACLs: {path}')
        plan.append(dict(path=str(path), sha256=digest, sddl=acl))
    if args.expected is not None and len(plan) != args.expected:
        parser.error(f'Found {len(plan)} matches, expected {args.expected}')
    with args.backup.open('x', encoding='utf-8') as out:
        json.dump(dict(user=user, files=plan), out, indent=2)
        out.flush()
        os.fsync(out.fileno())
    if args.apply:
        for row in plan:
            path = Path(row['path'])
            if (not regular(path.parent, True) or not regular(path)
                    or descriptor(path) != row['sddl'] or sha(path) != row['sha256']):
                raise ValueError(f'File changed since audit: {path}')
            subprocess.run([system / 'icacls.exe', path, '/grant', f'*{user}:(M)', '/L'],
                           check=True, stdout=subprocess.DEVNULL)
            if sha(path) != row['sha256'] or user not in descriptor(path):
                raise ValueError(f'Failed post-repair verification: {path}')
    print('Repaired' if args.apply else 'Matched', len(plan), 'movies')


if __name__ == '__main__':
    main()
