# SPDX-License-Identifier: GPL-3.0-or-later
"""Versioned Ruffle installations, activation and local playback."""

import os
import re
import stat
import subprocess
import zipfile
from pathlib import Path
from uuid import uuid4

from packaging.version import Version

from . import core, saves
from .storage import staging_directory
from .releases import engine_zip

ENGINE_DIR = re.compile(rf'(v{core.VERSION_TAG}(?:-(?:alpha|beta|rc)\.?\d+)?)-[0-9a-f]{{12,64}}(?:-[0-9a-f]{{8}})?\Z')


def extract_engine(archive: Path, target: Path, cancel=None) -> Path:
    """Validate every member before writing and keep upstream notices."""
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
            core.profile_path(target.joinpath(*parts))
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


def runtime_root() -> Path:
    return core.profile_path(core.DATA / 'runtime' / 'ruffle')


def engine_info(folder: Path, verify=False) -> str | None:
    try:
        meta = core.read_json(core.profile_path(folder / 'engine.json'), {})
        core.profile_path(folder / 'ruffle.exe')
    except ValueError:
        return None
    if not isinstance(meta, dict):
        return None
    exe = folder / 'ruffle.exe'
    tag = meta.get('tag')
    if (isinstance(tag, str) and core.TAG.fullmatch(tag) and exe.is_file()
            and core.SHA.fullmatch(str(meta.get('exe_sha256', '')))):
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
    if (not core.TAG.fullmatch(tag) or not core.SHA.fullmatch(sha) or not engine_zip(name)
            or asset['url'] != f'https://github.com/{core.RUFFLE}/releases/download/{tag}/{name}'):
        raise ValueError('Invalid official Ruffle asset')
    versions = root / 'versions'
    core.profile_path(versions).mkdir(parents=True, exist_ok=True)
    stem = f'{tag}-{sha[:16]}'
    core.profile_path(versions / (stem + '-00000000') / 'ruffle.exe')
    for folder in versions.glob(stem + '*'):
        core.profile_path(folder)
        meta = core.read_json(folder / 'engine.json', {})
        if (ENGINE_DIR.fullmatch(folder.name) and isinstance(meta, dict)
                and meta.get('sha256') == sha and engine_info(folder, verify=True) == tag):
            core.check_cancel(cancel)
            if activate:
                activate_engine(folder, root)
            return folder
    with staging_directory(root) as temp:
        archive = temp / 'engine.zip'
        core.fetch_asset(asset, archive, core.MAX_ENGINE, progress, cancel)
        unpacked = temp / 'unpacked'
        unpacked.mkdir()
        folder = extract_engine(archive, unpacked, cancel)
        core.atomic_json(folder / 'engine.json', {
            'tag': tag, 'sha256': sha, 'exe_sha256': core.digest(folder / 'ruffle.exe'),
            'source': asset['url'],
        })
        # A previously damaged directory or a running engine is never overwritten.
        dest = versions / f'{stem}-{uuid4().hex[:8]}'
        core.check_cancel(cancel)
        os.replace(folder, dest)
    if activate:
        activate_engine(dest, root)
    return dest


def play(game, *, save_id=None, aliases=()):
    movie = core.game_path(game['id'])
    core.swf_check(movie)
    if core.digest(movie) != game['sha256']:
        raise ValueError('Local game checksum mismatch')
    extra = []
    if game.get('private_file'):
        from . import personal
        for item in game.get('support', []):
            path = personal.location(movie.parent, item['path'])
            if path.stat().st_size != item['size_bytes'] or core.digest(path) != item['sha256']:
                raise ValueError('Personal resource checksum mismatch')
        extra = ['--base', movie.parent.as_uri() + '/', '--proxy', 'http://127.0.0.1:1']
    folder, _ = current_engine(verify=True)
    if folder is None:
        raise ValueError('Ruffle is missing or damaged. Open Settings and choose Find Ruffle versions.')
    save_id = game['id'] if save_id is None else save_id
    save_dir = saves.prepare(save_id, movie, aliases=(*aliases, game['id']))
    for directory in ('ruffle-config', 'ruffle-cache'):
        core.profile_path(core.DATA / directory).mkdir(parents=True, exist_ok=True)
    # Ruffle enables a Cisco codec download by default. Preserve explicit Ruffle preferences.
    preferences = core.profile_path(core.DATA / 'ruffle-config' / 'preferences.toml')
    try:
        with preferences.open('x', encoding='utf-8') as stream:
            stream.write('enable_openh264 = false\n')
    except FileExistsError:
        pass
    return subprocess.Popen([
        str(folder / 'ruffle.exe'), '--open-url-mode', 'deny',
        '--filesystem-access-mode', 'deny', '--tcp-connections', 'deny',
        '--storage', 'disk', '--save-directory', str(save_dir.resolve()),
        '--spoof-url', saves.movie_url(save_id),
        '--config', str(core.DATA / 'ruffle-config'),
        '--cache-directory', str(core.DATA / 'ruffle-cache'), *extra, str(movie),
    ], cwd=folder, shell=False)
