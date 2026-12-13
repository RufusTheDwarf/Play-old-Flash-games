# SPDX-License-Identifier: GPL-3.0-or-later
"""Versioned Ruffle installations, activation and local playback."""

import os
import re
import stat
import subprocess
import tarfile
import zipfile
from pathlib import Path
from uuid import uuid4

from packaging.version import Version

from . import core, platforms
from .storage import staging_directory

ENGINE_DIR = re.compile(rf'(v{core.VERSION_TAG}(?:-(?:alpha|beta|rc)\.?\d+)?)-[0-9a-f]{{12,64}}(?:-[0-9a-f]{{8}})?\Z')


def extract_engine(archive: Path, target: Path, cancel=None) -> Path:
    """Validate every member before writing and keep upstream notices."""
    if archive.name.endswith('.tar.gz'):
        return extract_linux_engine(archive, target, cancel)
    with zipfile.ZipFile(archive) as source:
        entries = source.infolist()
        if len(entries) > 2000 or sum(entry.file_size for entry in entries) > 512 * 1024**2:
            raise ValueError('Oversized Ruffle archive')
        names = {}
        seen = set()
        for entry in entries:
            name = entry.orig_filename
            parts = name.removesuffix('/').split('/')
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if (not all(core.safe_filename(part) for part in parts) or len(parts) > 16
                    or mode not in (0, stat.S_IFREG, stat.S_IFDIR)
                    or entry.flag_bits & 1):
                raise ValueError('Unsafe Ruffle archive member')
            key = name.rstrip('/').casefold()
            if key in seen:
                raise ValueError('Duplicate Ruffle archive member')
            seen.add(key)
            for index in range(1, len(parts) + 1):
                spelling = '/'.join(parts[:index])
                folder = index < len(parts) or entry.is_dir()
                previous = names.setdefault(spelling.casefold(), (spelling, folder))
                if previous != (spelling, folder):
                    raise ValueError('Conflicting Ruffle archive paths')
        for entry in entries:
            core.check_cancel(cancel)
            source.extract(entry, target)
    matches = list(target.rglob('ruffle.exe'))
    if len(matches) != 1 or not (matches[0].parent / 'LICENSE.md').is_file():
        raise ValueError('Unexpected Ruffle archive structure')
    # The desktop ZIP also ships a standalone MSI. The launcher only runs the desktop player.
    (matches[0].parent / 'setup.msi').unlink(missing_ok=True)
    return matches[0].parent


def extract_linux_engine(archive: Path, target: Path, cancel=None) -> Path:
    """Extract regular files only. Never restore archive permissions or links."""
    with tarfile.open(archive, 'r:gz') as source:
        entries = []
        spellings = {}
        seen = set()
        total = 0
        for entry in source:
            core.check_cancel(cancel)
            name = entry.name.removeprefix('./').rstrip('/')
            if name in ('', '.') and entry.isdir():
                continue
            parts = name.split('/')
            if (not all(core.safe_filename(part) for part in parts) or len(parts) > 16
                    or not (entry.isdir() or entry.isfile()) or entry.issparse()
                    or entry.size < 0 or (entry.isdir() and entry.size)):
                raise ValueError('Unsafe Ruffle archive member')
            key = name.casefold()
            if key in seen:
                raise ValueError('Duplicate Ruffle archive member')
            seen.add(key)
            for index in range(1, len(parts) + 1):
                spelling = '/'.join(parts[:index])
                folder = index < len(parts) or entry.isdir()
                previous = spellings.setdefault(spelling.casefold(), (spelling, folder))
                if previous != (spelling, folder):
                    raise ValueError('Conflicting Ruffle archive paths')
            total += entry.size
            entries.append((entry, parts))
            if len(entries) > 2000 or total > 512 * 1024**2:
                raise ValueError('Oversized Ruffle archive')
        matches = [parts for entry, parts in entries if entry.isfile() and parts[-1] == 'ruffle']
        if len(matches) != 1:
            raise ValueError('Unexpected Ruffle archive structure')
        executable = matches[0]
        if not any(entry.isfile() and parts == [*executable[:-1], 'LICENSE.md']
                   for entry, parts in entries):
            raise ValueError('Missing Ruffle license')
        for entry, parts in entries:
            core.check_cancel(cancel)
            destination = target.joinpath(*parts)
            if entry.isdir():
                destination.mkdir(parents=True, exist_ok=True)
                continue
            destination.parent.mkdir(parents=True, exist_ok=True)
            with source.extractfile(entry) as original, destination.open('xb') as output:
                remaining = entry.size
                while remaining:
                    core.check_cancel(cancel)
                    chunk = original.read(min(remaining, 1024**2))
                    if not chunk:
                        raise ValueError('Truncated Ruffle archive')
                    output.write(chunk)
                    remaining -= len(chunk)
        binary = target.joinpath(*executable)
        binary.chmod(0o755)
        return binary.parent


def runtime_root() -> Path:
    return core.DATA / 'runtime' / 'ruffle'


def engine_info(folder: Path, verify=False) -> str | None:
    meta = core.read_json(folder / 'engine.json', {})
    if not isinstance(meta, dict):
        return None
    exe = folder / platforms.executable_name()
    tag = meta.get('tag')
    if (isinstance(tag, str) and core.TAG.fullmatch(tag) and exe.is_file()
            and core.SHA.fullmatch(str(meta.get('exe_sha256', '')))
            and (not platforms.linux() or os.access(exe, os.X_OK))):
        if not verify:
            return tag
        try:
            if core.digest(exe) == meta['exe_sha256']:
                return tag
        except OSError:
            pass
    return None


def installed_engines(root=None) -> list[tuple[Path, str]]:
    root = root or runtime_root()
    versions = root / 'versions'
    result = []
    for parent in (versions, core.DATA / 'engines'):
        for path in parent.glob('v*'):
            if ENGINE_DIR.fullmatch(path.name) and (tag := engine_info(path)):
                result.append((path, tag))
    bundled = core.BASE / 'runtime'
    if tag := engine_info(bundled):
        result.append((bundled, tag))
    return sorted(result, key=lambda item: Version(item[1]), reverse=True)


def resolve_active(root: Path):
    active = core.read_json(root / 'active-version.json', {})
    directory = active.get('directory') if isinstance(active, dict) else None
    if directory == 'bundled':
        return core.BASE / 'runtime'
    if isinstance(directory, str) and ENGINE_DIR.fullmatch(directory):
        parent = core.DATA / 'engines' if active.get('legacy') is True else root / 'versions'
        return parent / directory
    legacy = core.read_json(core.DATA / 'engines' / 'active.json', {})
    directory = legacy.get('directory') if isinstance(legacy, dict) else None
    if isinstance(directory, str) and ENGINE_DIR.fullmatch(directory):
        return core.DATA / 'engines' / directory
    return None


def current_engine(root=None, verify=False) -> tuple[Path | None, str]:
    root = root or runtime_root()
    active = resolve_active(root)
    if active and (tag := engine_info(active, verify)):
        return active, tag
    bundled = core.BASE / 'runtime'
    if tag := engine_info(bundled, verify):
        return bundled, tag
    return None, 'Unavailable'


def activate_engine(folder: Path, root=None) -> str:
    root = root or runtime_root()
    if folder == core.BASE / 'runtime':
        pointer = {'directory': 'bundled'}
    elif ENGINE_DIR.fullmatch(folder.name) and folder.parent == root / 'versions':
        pointer = {'directory': folder.name}
    elif ENGINE_DIR.fullmatch(folder.name) and folder.parent == core.DATA / 'engines':
        pointer = {'directory': folder.name, 'legacy': True}
    else:
        raise ValueError('Unrecognized Ruffle directory')
    tag = engine_info(folder, verify=True)
    if not tag:
        raise ValueError('Ruffle executable integrity check failed')
    core.atomic_json(root / 'active-version.json', pointer)
    return tag


def install_engine(asset, root, progress=lambda n, t: None, cancel=None, activate=True):
    tag, sha, name = asset['tag'], asset['sha'], asset['name']
    if (not core.TAG.fullmatch(tag) or not core.SHA.fullmatch(sha) or not platforms.engine_asset(name)
            or asset['url'] != f'https://github.com/{core.RUFFLE}/releases/download/{tag}/{name}'):
        raise ValueError('Invalid official Ruffle asset')
    versions = root / 'versions'
    versions.mkdir(parents=True, exist_ok=True)
    stem = f'{tag}-{sha[:16]}'
    for folder in versions.glob(stem + '*'):
        meta = core.read_json(folder / 'engine.json', {})
        if (ENGINE_DIR.fullmatch(folder.name) and isinstance(meta, dict)
                and meta.get('sha256') == sha and engine_info(folder, verify=True) == tag):
            core.check_cancel(cancel)
            if activate:
                activate_engine(folder, root)
            return folder
    with staging_directory(root) as temp:
        archive = temp / ('engine.tar.gz' if platforms.linux() else 'engine.zip')
        core.fetch_asset(asset, archive, core.MAX_ENGINE, progress, cancel)
        unpacked = temp / 'unpacked'
        unpacked.mkdir()
        folder = extract_engine(archive, unpacked, cancel)
        core.atomic_json(folder / 'engine.json', {
            'tag': tag, 'sha256': sha, 'exe_sha256': core.digest(folder / platforms.executable_name()),
            'source': asset['url'],
        })
        # A previously damaged directory or a running engine is never overwritten.
        dest = versions / f'{stem}-{uuid4().hex[:8]}'
        core.check_cancel(cancel)
        os.replace(folder, dest)
    if activate:
        activate_engine(dest, root)
    return dest


def play(game):
    movie = core.game_path(game['id'])
    core.swf_check(movie)
    if core.digest(movie) != game['sha256']:
        raise ValueError('Local game checksum mismatch')
    folder, _ = current_engine(verify=True)
    if folder is None:
        raise ValueError('Ruffle is missing or damaged. Open Settings and choose Find Ruffle versions.')
    for directory in ('saves', 'ruffle-config', 'ruffle-cache'):
        (core.DATA / directory).mkdir(parents=True, exist_ok=True)
    # Ruffle enables a Cisco codec download by default. Preserve explicit Ruffle preferences.
    preferences = core.DATA / 'ruffle-config' / 'preferences.toml'
    try:
        with preferences.open('x', encoding='utf-8') as stream:
            stream.write('enable_openh264 = false\n')
    except FileExistsError:
        pass
    return subprocess.Popen([
        str(folder / platforms.executable_name()), '--open-url-mode', 'deny',
        '--filesystem-access-mode', 'deny', '--tcp-connections', 'deny',
        '--save-directory', str(core.DATA / 'saves'),
        '--config', str(core.DATA / 'ruffle-config'),
        '--cache-directory', str(core.DATA / 'ruffle-cache'), str(movie),
    ], cwd=folder, shell=False, env=platforms.external_environment())
