# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-game Ruffle SharedObject storage and portable, recoverable backups."""

import json
import os
import re
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit
from uuid import uuid4

from . import core
from .storage import staging_directory

MAX_FILES = 4096
MAX_FILE = 64 * 1024**2
MAX_TOTAL = 256 * 1024**2
FORMAT = 1


def game_root(game_id):
    if not isinstance(game_id, str) or not core.ID.fullmatch(game_id) or len(game_id) > 100:
        raise ValueError('Invalid save game identifier')
    return core.DATA / 'saves' / 'games' / game_id


def directory(game_id):
    return game_root(game_id) / 'shared-objects'


def movie_url(game_id):
    game_root(game_id)
    return f'file:///FlashArchive/games/{game_id}/game.swf'


def key_path(url):
    path = urlsplit(url).path.strip('/')
    if re.match(r'^[A-Za-z]:/', path):
        path = path[3:]
    return PurePosixPath('localhost', path)


def linked(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400)
    )


def safe_relative(name):
    if not isinstance(name, str) or len(name) > 1024:
        raise ValueError('Invalid save path')
    parts = name.split('/')
    if (len(parts) > 40 or not all(core.safe_filename(part) for part in parts)
            or not parts[-1].lower().endswith('.sol')):
        raise ValueError('Invalid save path')
    return PurePosixPath(*parts)


def files(root, *, strict=False):
    """Enumerate regular SOL files only; never follow links or reparse points."""
    if not root.exists():
        return []
    if linked(root) or not root.is_dir():
        raise ValueError('Unsafe save directory')
    result = []
    total = 0
    for parent, folders, names in os.walk(root, followlinks=False):
        parent = Path(parent)
        for name in folders:
            if linked(parent / name):
                raise ValueError('Unsafe linked save directory')
        for name in names:
            path = parent / name
            if linked(path) or not path.is_file():
                raise ValueError('Unsafe save file')
            if path.suffix.lower() != '.sol':
                if strict:
                    raise ValueError('Unexpected file in save directory; move it to a safe location first')
                continue
            relative = safe_relative(path.relative_to(root).as_posix())
            size = path.stat().st_size
            total += size
            result.append((relative, path))
            if size > MAX_FILE or total > MAX_TOTAL or len(result) > MAX_FILES:
                raise ValueError('Save data exceeds backup limits')
    return sorted(result)


def copy_missing(source, target):
    for relative, path in files(source):
        dest = target / relative
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Never overwrite an existing save or follow a linked destination.
        try:
            with dest.open('xb') as stream, path.open('rb') as original:
                shutil.copyfileobj(original, stream)
        except FileExistsError:
            continue
        except Exception:
            dest.unlink(missing_ok=True)
            raise


def recover(game_id):
    """Restore a directory left by an interrupted replacement, if unambiguous."""
    root = game_root(game_id)
    if not root.exists():
        return
    if linked(root):
        raise ValueError('Unsafe save directory')
    dest = directory(game_id)
    if dest.exists():
        if linked(dest) or not dest.is_dir():
            raise ValueError('Unsafe save directory')
        return
    previous = list(root.glob('.previous-*'))
    if previous:
        if len(previous) != 1 or linked(previous[0]) or not previous[0].is_dir():
            raise ValueError('Interrupted save replacement requires manual recovery')
        os.replace(previous[0], dest)


def prepare(game_id, movie, *, aliases=()):
    """Keep an immutable save URL across game revisions and profile paths.

    Copy identifiable old saves once, without touching the shared legacy store.
    Legacy keys scoped above the game directory cannot safely be attributed.
    """
    recover(game_id)
    root = game_root(game_id)
    dest = directory(game_id)
    root.mkdir(parents=True, exist_ok=True)
    if linked(root) or (dest.exists() and linked(dest)):
        raise ValueError('Unsafe save directory')
    dest.mkdir(exist_ok=True)
    marker = root / 'legacy-migrated.json'
    if not marker.exists():
        legacy = core.DATA / 'saves'
        canonical = dest / key_path(movie_url(game_id))
        old_parent = key_path(movie.parent.resolve().as_uri())
        # Prefer the currently selected revision when filenames collide.
        candidates = [movie, movie.parent / 'game.swf']
        candidates.extend(sorted(movie.parent.glob('*.swf')))
        for old in dict.fromkeys(candidates):
            source = legacy / key_path(old.resolve().as_uri())
            copy_missing(source, canonical)
        # A game may explicitly use its directory as localPath.
        old_folder = legacy / old_parent
        if old_folder.is_dir() and not linked(old_folder):
            for relative, path in files(old_folder):
                if relative.parts[0].lower().endswith('.swf'):
                    continue
                target = canonical.parent / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    with target.open('xb') as stream, path.open('rb') as original:
                        shutil.copyfileobj(original, stream)
        # A local import may subsequently be recognized in the public catalog.
        # Its isolated saves are copied, never removed, under the logical ID.
        for alias in aliases:
            if alias == game_id:
                continue
            alias_prefix = key_path(movie_url(alias)).parent
            new_prefix = key_path(movie_url(game_id)).parent
            for relative, path in files(directory(alias)):
                if relative.is_relative_to(alias_prefix):
                    relative = new_prefix / relative.relative_to(alias_prefix)
                target = dest / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                if not target.exists():
                    with target.open('xb') as stream, path.open('rb') as original:
                        shutil.copyfileobj(original, stream)
        core.atomic_json(marker, {'format': FORMAT})
    return dest


def export_backup(game_id, target):
    """Write a portable backup, atomically replacing the chosen output file."""
    recover(game_id)
    source = directory(game_id)
    entries = files(source)
    if not entries:
        raise ValueError('No saved progress is available for this game')
    target = Path(target)
    if target.resolve().is_relative_to(game_root(game_id).resolve()):
        raise ValueError('Choose a backup location outside the game save directory')
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=target.parent, suffix='.part')
    os.close(fd)
    temp = Path(name)
    try:
        with zipfile.ZipFile(temp, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('manifest.json', json.dumps({'format': FORMAT, 'game_id': game_id}))
            for relative, path in entries:
                archive.write(path, 'data/' + relative.as_posix())
        os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return len(entries)


def backup_current(game_id):
    recover(game_id)
    if not files(directory(game_id), strict=True):
        return None
    target = core.DATA / 'saves' / 'backups' / game_id / (uuid4().hex + '.zip')
    export_backup(game_id, target)
    return target


def extract_backup(game_id, source, target):
    if Path(source).stat().st_size > MAX_TOTAL + 8 * 1024**2:
        raise ValueError('Save backup exceeds size limit')
    with zipfile.ZipFile(source) as archive:
        members = archive.infolist()
        if len(members) > MAX_FILES + 1:
            raise ValueError('Too many backup entries')
        # ZIP names must be canonical before any entry is read, including the manifest.
        # ZipInfo normalizes backslashes on Windows; orig_filename retains the raw name.
        for entry in members:
            if (entry.orig_filename != entry.filename or '\\' in entry.orig_filename
                    or entry.flag_bits & 1):
                raise ValueError('Unsafe backup member')
        manifest = [entry for entry in members if entry.filename == 'manifest.json']
        if len(manifest) != 1 or manifest[0].file_size > 4096:
            raise ValueError('Invalid save backup manifest')
        expected = {'format': FORMAT, 'game_id': game_id}
        if json.loads(archive.read(manifest[0])) != expected:
            raise ValueError('Backup belongs to another game or unsupported format')
        total = 0
        seen = set()
        spellings = {}
        for entry in members:
            if entry is manifest[0]:
                continue
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if (not entry.filename.startswith('data/') or entry.is_dir()
                    or mode not in (0, stat.S_IFREG) or entry.flag_bits & 1
                    or entry.orig_filename != entry.filename):
                raise ValueError('Unsafe backup member')
            relative = safe_relative(entry.filename[5:])
            key = relative.as_posix().casefold()
            if key in seen or entry.file_size > MAX_FILE:
                raise ValueError('Duplicate or oversized backup member')
            seen.add(key)
            for index in range(1, len(relative.parts) + 1):
                spelling = '/'.join(relative.parts[:index])
                folder = index < len(relative.parts)
                previous = spellings.setdefault(spelling.casefold(), (spelling, folder))
                if previous != (spelling, folder):
                    raise ValueError('Conflicting backup paths')
            total += entry.file_size
            if total > MAX_TOTAL:
                raise ValueError('Backup exceeds size limit')
            path = target / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as original, path.open('xb') as output:
                shutil.copyfileobj(original, output)
        if not seen:
            raise ValueError('Backup contains no saved progress')
    return len(seen)


def replace_data(game_id, stage):
    """Retain the old directory until the replacement is in place."""
    root = game_root(game_id)
    dest = directory(game_id)
    previous = root / ('.previous-' + uuid4().hex)
    existed = dest.exists()
    if existed:
        os.replace(dest, previous)
    try:
        os.replace(stage, dest)
    except OSError:
        if existed:
            os.replace(previous, dest)
        raise
    if existed:
        # An archive has already been created before any mutation.
        shutil.rmtree(previous, ignore_errors=True)


def import_backup(game_id, source):
    recover(game_id)
    root = game_root(game_id)
    root.mkdir(parents=True, exist_ok=True)
    if linked(root):
        raise ValueError('Unsafe save directory')
    with staging_directory(root) as temp:
        stage = temp / 'data'
        stage.mkdir()
        try:
            count = extract_backup(game_id, source, stage)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
            raise ValueError('Invalid or unsupported save backup') from exc
        backup = backup_current(game_id)
        # Do not resurrect old legacy data following an explicit restore.
        core.atomic_json(root / 'legacy-migrated.json', {'format': FORMAT})
        replace_data(game_id, stage)
    return count, backup


def reset(game_id):
    recover(game_id)
    root = game_root(game_id)
    root.mkdir(parents=True, exist_ok=True)
    if linked(root):
        raise ValueError('Unsafe save directory')
    backup = backup_current(game_id)
    with staging_directory(root) as temp:
        stage = temp / 'data'
        stage.mkdir()
        core.atomic_json(root / 'legacy-migrated.json', {'format': FORMAT})
        replace_data(game_id, stage)
    return backup
