# SPDX-License-Identifier: GPL-3.0-or-later
"""Profile staging and Windows read-back checks."""
from contextlib import contextmanager
import os
from pathlib import Path
import shutil
import stat
import tempfile
from uuid import uuid4


def windows_length(path):
    return len(str(path).encode('utf-16-le', 'surrogatepass')) // 2


def check_length(path, *, directory=False):
    """Keep ordinary paths usable by non-long-path-aware Windows tools."""
    if os.name == 'nt':
        full = path.absolute()
        if (windows_length(full) > (247 if directory else 259)
                or windows_length(full.parent) > 247):
            raise ValueError('Path too long for Windows. Choose a shorter folder or file name.')
    return path


def extended(path):
    """Access existing SOL trees, including those written by Ruffle beyond MAX_PATH."""
    if os.name != 'nt':
        return path
    name = str(path.absolute())
    if name.startswith('\\\\?\\'):
        return Path(name)
    if name.startswith('\\\\'):
        return Path('\\\\?\\UNC\\' + name[2:])
    return Path('\\\\?\\' + name)


def inspect_path(path):
    """Unlike Path.exists(), propagate access errors and reject dangling links."""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if (stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & 0x400
            or (stat.S_ISREG(info.st_mode) and info.st_nlink > 1)):
        raise ValueError(f'Unsafe link in local storage: {path.name}')
    return info


def check_tree(root, path):
    """Trust the configured profile parent, including redirected Local AppData."""
    relative = path.relative_to(root)
    if '..' in relative.parts:
        raise ValueError('Path outside local storage')
    current = root
    inspect_path(root)
    for part in relative.parts:
        current /= part
        if inspect_path(current) is None:
            break
    return path


@contextmanager
def staging_directory(parent: Path):
    # On Windows mkdir(0700) in an elevated process can bind OWNER RIGHTS to
    # Administrators. A same-volume rename would carry this DACL into the profile.
    folder = parent / f'.stage-{uuid4().hex}'
    folder.mkdir(mode=0o777 if os.name == 'nt' else 0o700)
    try:
        yield folder
    finally:
        shutil.rmtree(folder)


@contextmanager
def movie_file(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=folder, suffix='.part')
    os.close(fd)
    path = Path(name)
    try:
        yield path
    finally:
        path.unlink(missing_ok=True)


def verify_read_access(path: Path):
    """Reopen the file and check read access for the linked standard token if elevated."""
    with path.open('rb') as stream:
        stream.read(1)
    if os.name != 'nt':
        return

    import ctypes as ct
    from ctypes import wintypes as win

    api = ct.WinDLL('advapi32', use_last_error=True)
    kernel = ct.WinDLL('kernel32', use_last_error=True)
    token = win.HANDLE()
    linked = win.HANDLE()
    size = win.DWORD()
    elevation = win.DWORD()

    def check(ok):
        if not ok:
            raise ct.WinError(ct.get_last_error())

    def query(info_class, result):
        check(api.GetTokenInformation(token, info_class, ct.byref(result),
                                      ct.sizeof(result), ct.byref(size)))

    check(api.OpenProcessToken(win.HANDLE(-1), 8, ct.byref(token)))  # TOKEN_QUERY
    try:
        query(18, elevation)  # TokenElevationType
        if elevation.value == 2:  # TokenElevationTypeFull
            query(19, linked)  # TokenLinkedToken
            # Linked tokens may only be usable for identification. AccessCheck
            # evaluates that token without impersonating it on a worker thread.
            sd = win.HANDLE()
            error = api.GetNamedSecurityInfoW(str(path), 1, 7, None, None, None, None, ct.byref(sd))
            if error:
                raise ct.WinError(error)
            try:
                mapping = (win.DWORD * 4)(0x120089, 0x120116, 0x1200A0, 0x1F01FF)
                privileges = ct.create_string_buffer(1024)
                size.value = ct.sizeof(privileges)
                granted, allowed = win.DWORD(), win.BOOL()
                check(api.AccessCheck(sd, linked, mapping[0], mapping, privileges,
                                      ct.byref(size), ct.byref(granted), ct.byref(allowed)))
                if not allowed.value:
                    raise PermissionError('Game is not readable by the standard Windows user')
            finally:
                kernel.LocalFree(sd)
    finally:
        if linked.value:
            kernel.CloseHandle(linked)
        kernel.CloseHandle(token)
