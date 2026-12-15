# SPDX-License-Identifier: GPL-3.0-or-later
"""Per-game Ruffle SharedObject storage and portable, recoverable backups."""

import base64
import hashlib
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
from .storage import check_length, check_tree, extended, inspect_path, staging_directory

MAX_FILES = 4096
MAX_FILE = 64 * 1024**2
MAX_TOTAL = 256 * 1024**2
FORMAT = 2
MOVIE_URL = 'file:///FlashArchive/games/_/game.swf'


def storage_id(game_id):
    """Injective even on case-insensitive volumes. No index or digest truncation."""
    if (not isinstance(game_id, str) or not core.ID.fullmatch(game_id)
            or len(game_id) > 100 or not core.safe_filename(game_id)):
        raise ValueError('Invalid save game identifier')
    if game_id.startswith('local-') and core.SHA.fullmatch(game_id[6:]):
        raw = bytes.fromhex(game_id[6:])
        return 'l' + base64.b32encode(raw).decode('ascii').lower().rstrip('=')
    return 'g-' + game_id


def game_root(game_id):
    return core.DATA / 'saves' / 'v2' / storage_id(game_id)


def directory(game_id):
    return game_root(game_id) / 'so'


def movie_url(game_id):
    storage_id(game_id)
    # --save-directory already isolates games, including root-scoped objects.
    return MOVIE_URL


def key_path(url):
    path = urlsplit(url).path.strip('/')
    if re.match(r'^[A-Za-z]:/', path):
        path = path[3:]
    return PurePosixPath('localhost', path)


def rebase(relative, game_id):
    old = PurePosixPath('localhost', 'FlashArchive', 'games', game_id)
    if relative.is_relative_to(old):
        return key_path(MOVIE_URL).parent / relative.relative_to(old)
    return relative  # broader localPath keys keep their original scope


def safe_relative(name):
    if not isinstance(name, str) or len(name) > 1024:
        raise ValueError('Invalid save path')
    parts = name.split('/')
    if (len(parts) > 40 or not all(core.safe_filename(part) for part in parts)
            or not parts[-1].lower().endswith('.sol')):
        raise ValueError('Invalid save path')
    return PurePosixPath(*parts)


def present(folder):
    check_tree(extended(core.DATA), extended(folder))
    info = inspect_path(extended(folder))
    if info is None:
        return False
    if not stat.S_ISDIR(info.st_mode):
        raise ValueError(f'Expected a save directory: {folder.name}')
    return True


def walk_error(error):
    raise error


def files(root, *, strict=False):
    """Never follow a reparse point or mistake an unreadable subtree for empty."""
    if not present(root):
        return []
    root = extended(root)
    result = []
    total = 0
    for parent, folders, names in os.walk(root, followlinks=False, onerror=walk_error):
        parent = Path(parent)
        for name in folders:
            inspect_path(parent / name)
        for name in names:
            path = parent / name
            info = inspect_path(path)
            if info is None or not stat.S_ISREG(info.st_mode):
                raise ValueError('Unsafe save file')
            if path.suffix.lower() != '.sol':
                if strict:
                    raise ValueError('Unexpected file in save directory. Move it to a safe location first.')
                continue
            relative = safe_relative(path.relative_to(root).as_posix())
            total += info.st_size
            result.append((relative, path))
            if info.st_size > MAX_FILE or total > MAX_TOTAL or len(result) > MAX_FILES:
                raise ValueError('Save data exceeds backup limits')
    return sorted(result)


def previous_data(root, dest):
    if not present(root) or present(dest):
        return dest
    previous = [p for p in root.iterdir() if p.name.startswith('.previous-')]
    if not previous:
        return dest
    if len(previous) != 1 or not present(previous[0]):
        raise ValueError('Interrupted save replacement requires manual recovery')
    return previous[0]


def recover(game_id):
    """Recover an interrupted user-requested restore before attempting migration."""
    root = game_root(game_id)
    dest = directory(game_id)
    check_length(dest, directory=True)
    previous = previous_data(root, dest)
    if previous != dest:
        files(previous)
        previous.rename(dest)


def shared_entries(movie):
    # Pre-isolation Ruffle keys were based on the real movie location.
    # Only the game's own directory and its movies can be attributed safely.
    parent = movie.parent.resolve()
    old = core.DATA / 'saves' / key_path(parent.as_uri())
    key = key_path(MOVIE_URL)
    for relative, path in files(old):
        first = relative.parts[0]
        if first.lower().endswith('.swf'):
            if first not in {movie.name, 'game.swf'} and not (parent / first).is_file():
                continue
            yield key.joinpath(*relative.parts[1:]), path
        else:
            yield key.parent / relative, path


def legacy_entries(game_id, movie):
    root = extended(core.DATA / 'saves' / 'games' / game_id)
    source = previous_data(root, root / 'shared-objects')
    for relative, path in files(source):
        yield rebase(relative, game_id), path
    # The old marker could represent a deliberate reset. Never resurrect shared
    # data if it exists, even if its JSON was damaged.
    if inspect_path(root / 'legacy-migrated.json') is None:
        yield from shared_entries(movie)


def migration_entries(game_id, movie, aliases):
    if movie.parent.name in aliases and movie.parent.name != game_id:
        movie = core.game_path(game_id)
    yield from legacy_entries(game_id, movie)
    for alias in sorted(set(aliases) - {game_id}):
        recover(alias)
        if present(directory(alias)):
            yield from files(directory(alias))
        else:
            yield from legacy_entries(alias, core.game_path(alias))


def validate_sol(path):
    # Keep opaque game data byte-for-byte. Catch empty and visibly truncated
    # Flash LSO envelopes without interpreting game-specific AMF values.
    with path.open('rb') as stream:
        header = stream.read(10)
    if not header or (header.startswith(b'\x00\xbf') and (
            header[6:] != b'TCSO' or int.from_bytes(header[2:6], 'big') + 6 != path.stat().st_size)):
        raise ValueError(f'Damaged save {path.name}. Original files were kept.')


def copy_verified(source, target):
    validate_sol(source)
    digest = core.digest(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as original, target.open('xb') as stream:
        shutil.copyfileobj(original, stream)
        stream.flush()
        os.fsync(stream.fileno())
    if digest != core.digest(target) or digest != core.digest(source):
        raise ValueError(f'Save verification failed for {source.name}. Original files were kept.')


def prepare(game_id, movie, *, aliases=()):
    """Publish a complete tree once. The directory itself is the commit marker."""
    recover(game_id)
    dest = directory(game_id)
    check_length(dest / key_path(MOVIE_URL), directory=True)
    if present(dest):
        files(dest)  # check descendants before handing them to the player
        return dest
    root = dest.parent
    root.mkdir(parents=True, exist_ok=True)
    try:
        with staging_directory(extended(root.parent)) as temp:
            stage = temp / 'so'
            stage.mkdir()
            seen = {}
            total = 0
            for relative, path in migration_entries(game_id, movie, aliases):
                key = relative.as_posix().casefold()
                if key in seen:
                    previous = seen[key]
                    if previous != relative or core.digest(stage / previous) != core.digest(path):
                        raise ValueError(f'Conflicting saves for {relative}. Both originals were kept. '
                                         'Move one copy to a safe location and retry.')
                    continue
                seen[key] = relative
                total += path.stat().st_size
                if len(seen) > MAX_FILES or total > MAX_TOTAL:
                    raise ValueError('Combined save data exceeds backup limits')
                copy_verified(path, stage / relative)
            stage.rename(extended(dest))
    except OSError as exc:
        raise OSError(f'Could not migrate saves. Originals were kept. Check free space, '
                      f'permissions and open games, then retry. {exc}') from exc
    return dest


def export_backup(game_id, target, *, recovery=False):
    """Write a portable backup, atomically replacing the chosen output file."""
    recover(game_id)
    source = directory(game_id)
    entries = files(source)
    if not entries:
        raise ValueError('No saved progress is available for this game')
    target = core.external_path(Path(target))
    if recovery:
        check_tree(core.DATA / 'saves' / 'backups', target)
        check_tree(core.DATA, target)
    elif target.resolve().is_relative_to((core.DATA / 'saves').resolve()):
        raise ValueError('Choose a backup location outside the saves folder')
    if target.suffix.lower() != '.zip':
        raise ValueError('Choose a ZIP file for the backup')
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=target.parent, suffix='.part')
    os.close(fd)
    temp = Path(name)
    try:
        with zipfile.ZipFile(temp, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr('manifest.json', json.dumps({'format': FORMAT, 'game_id': game_id}))
            for relative, path in entries:
                archive.write(path, 'data/' + relative.as_posix())
        with zipfile.ZipFile(temp) as archive:
            for relative, path in entries:
                with archive.open('data/' + relative.as_posix()) as original:
                    if hashlib.file_digest(original, 'sha256').hexdigest() != core.digest(path):
                        raise ValueError('Could not verify the save backup. Current progress was kept.')
        if recovery:
            temp.rename(target)
        else:
            os.replace(temp, target)
    finally:
        temp.unlink(missing_ok=True)
    return len(entries)


def backup_current(game_id):
    recover(game_id)
    if not files(directory(game_id), strict=True):
        return None
    target = core.DATA / 'saves' / 'backups' / storage_id(game_id) / (uuid4().hex + '.zip')
    export_backup(game_id, target, recovery=True)
    return target


def extract_backup(game_id, source, target):
    source = core.external_path(Path(source))
    if source.stat().st_size > MAX_TOTAL + 8 * 1024**2:
        raise ValueError('Save backup exceeds size limit')
    with zipfile.ZipFile(source) as archive:
        members = archive.infolist()
        if len(members) > MAX_FILES + 1:
            raise ValueError('Too many backup entries')
        # ZIP names must be canonical before any entry is read, including the manifest.
        # ZipInfo normalizes backslashes on Windows; orig_filename retains the raw name.
        for entry in members:
            if (entry.orig_filename != entry.filename or '\\' in entry.orig_filename
                    or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)
                    or entry.flag_bits & 1):
                raise ValueError('Unsafe backup member')
        manifest = [entry for entry in members if entry.filename == 'manifest.json']
        if len(manifest) != 1 or manifest[0].file_size > 4096:
            raise ValueError('Invalid save backup manifest')
        metadata = json.loads(archive.read(manifest[0]))
        if (not isinstance(metadata, dict) or type(metadata.get('format')) is not int
                or metadata['format'] not in (1, FORMAT)
                or metadata != {'format': metadata['format'], 'game_id': game_id}):
            raise ValueError('Backup belongs to another game or unsupported format')
        total = 0
        seen = set()
        spellings = {}
        for entry in members:
            if entry is manifest[0]:
                continue
            if not entry.filename.startswith('data/') or entry.is_dir():
                raise ValueError('Unsafe backup member')
            relative = safe_relative(entry.filename[5:])
            if metadata['format'] == 1:
                relative = rebase(relative, game_id)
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
            validate_sol(path)
        if not seen:
            raise ValueError('Backup contains no saved progress')
    return len(seen)


def replace_data(game_id, stage):
    """Retain the old directory until the replacement is in place."""
    root = game_root(game_id)
    dest = directory(game_id)
    previous = root / ('.previous-' + uuid4().hex)
    existed = present(dest)
    if existed:
        os.replace(dest, previous)
    try:
        os.replace(stage, extended(dest))
    except OSError:
        if existed:
            os.replace(previous, dest)
        raise
    if existed:
        # An archive has already been created before any mutation.
        shutil.rmtree(extended(previous), ignore_errors=True)


def import_backup(game_id, source):
    recover(game_id)
    root = game_root(game_id)
    root.mkdir(parents=True, exist_ok=True)
    with staging_directory(extended(root.parent)) as temp:
        stage = temp / 'data'
        stage.mkdir()
        try:
            count = extract_backup(game_id, source, stage)
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError) as exc:
            raise ValueError('Invalid or unsupported save backup') from exc
        backup = backup_current(game_id)
        replace_data(game_id, stage)
    return count, backup


def reset(game_id):
    recover(game_id)
    root = game_root(game_id)
    root.mkdir(parents=True, exist_ok=True)
    backup = backup_current(game_id)
    with staging_directory(extended(root.parent)) as temp:
        stage = temp / 'data'
        stage.mkdir()
        replace_data(game_id, stage)
    return backup
