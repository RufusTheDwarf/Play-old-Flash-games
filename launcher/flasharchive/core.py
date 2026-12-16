# SPDX-License-Identifier: GPL-3.0-or-later
"""Catalog, verified transfers, and per-user library storage."""

import hashlib
import http.client
import json
import logging
import os
import re
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.request
from contextlib import contextmanager
from pathlib import Path
from threading import Event
from urllib.parse import unquote, urlsplit
from uuid import uuid4

from jsonschema import Draft202012Validator, ValidationError
from packaging.version import Version

from . import REPO, VERSION
from .state import atomic_json as write_json, read_json
from .swf import inspect_swf, validate_movie
from .storage import check_length, check_tree, movie_file, verify_read_access, windows_length

ASSETS = Path(__file__).resolve().parent / 'assets'
SOURCE_ROOT = ASSETS.parents[2]
BASE = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else ASSETS.parents[1]
DATA = Path(os.environ.get('LOCALAPPDATA', Path.home() / '.local' / 'share')) / 'FlashArchive'
RUFFLE = 'ruffle-rs/ruffle'
HOSTS = {
    'github.com', 'api.github.com', 'raw.githubusercontent.com',
    'release-assets.githubusercontent.com', 'objects.githubusercontent.com',
}
MAX_GAME = 128 * 1024**2
MAX_ENGINE = 256 * 1024**2
MAX_IMAGE = 4 * 1024**2
CATALOG_URL = f'https://api.github.com/repos/{REPO}/contents/catalog/games.json?ref=main'
REVIEW_URL = f'https://api.github.com/repos/{REPO}/contents/catalog/review-queue.json?ref=main'
EMPTY = {'schema_version': 1, 'catalog_version': '0.1.0', 'games': []}
SHA = re.compile(r'[0-9a-f]{64}\Z')
ID = re.compile(r'[a-z0-9]+(?:-[a-z0-9]+)*\Z')
VERSION_TAG = r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)'
TAG = re.compile(rf'v{VERSION_TAG}(?:-(?:alpha|beta|rc)\.?\d+)?\Z')
RESERVED = re.compile(r'(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³]|CONIN\$|CONOUT\$)\Z', re.I)
LOG = logging.getLogger(__name__)


class Cancelled(Exception):
    """The user cancelled a transfer before it was committed."""


def check_cancel(cancel: Event | None) -> None:
    if cancel and cancel.is_set():
        raise Cancelled('Transfer cancelled')


def safe_filename(name: str) -> bool:
    return (
        0 < windows_length(name) <= 200 and name not in {'.', '..'}
        and not name.endswith((' ', '.'))
        and not RESERVED.fullmatch(name.split('.')[0].rstrip(' '))
        and not any(ord(char) < 32 or char in '<>:"/\\|?*' for char in name)
    )


def external_path(path: Path) -> Path:
    if os.name == 'nt' and any(not safe_filename(part) for part in path.absolute().parts[1:]):
        raise ValueError('Invalid Windows file name. Choose a different path.')
    return check_length(path)


def profile_path(path: Path) -> Path:
    """Guard application-owned paths without restricting explicit external files."""
    if path.is_relative_to(DATA):
        check_tree(DATA, path)
    return check_length(path)


def atomic_json(path, data):
    write_json(profile_path(path), data)


def checked_url(url: str, hosts: set[str] | None = HOSTS) -> str:
    if not isinstance(url, str) or not url or not url.isascii() or any(
        ord(char) <= 32 or char in '\\\x7f' for char in url
    ):
        raise ValueError('Invalid HTTPS URL')
    parts = urlsplit(url)
    if (parts.scheme != 'https' or not parts.hostname
            or parts.username is not None or parts.password is not None
            or parts.port not in (None, 443) or parts.fragment
            or (hosts is not None and parts.hostname not in hosts)):
        raise ValueError('Untrusted HTTPS URL')
    return url


class Redirects(urllib.request.HTTPRedirectHandler):
    def __init__(self, hosts=HOSTS):
        self.hosts = hosts

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        checked_url(newurl, self.hosts)
        if urlsplit(req.full_url).hostname == 'raw.githubusercontent.com':
            raise ValueError('Unexpected redirect for a pinned GitHub file')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def request(url: str, hosts: set[str] = HOSTS, *, extra_headers=None):
    host = urlsplit(checked_url(url, hosts)).hostname
    headers = {'User-Agent': f'FlashArchive/{VERSION}'}
    if host == 'api.github.com':
        headers['Accept'] = ('application/vnd.github.raw+json' if url in (CATALOG_URL, REVIEW_URL)
                             else 'application/vnd.github+json')
    headers.update(extra_headers or {})
    req = urllib.request.Request(url, headers=headers)
    return urllib.request.build_opener(Redirects(hosts)).open(req, timeout=12)


def read_json_response(response, *, limit=4 * 1024**2, cancel=None):
    deadline = time.monotonic() + 30
    data = bytearray()
    checked_url(response.geturl())
    read_chunk = getattr(response, 'read1', response.read)
    while chunk := read_chunk(64 * 1024):
        check_cancel(cancel)
        if time.monotonic() > deadline:
            raise TimeoutError('GitHub response timed out')
        data.extend(chunk)
        if len(data) > limit:
            raise ValueError('GitHub response too large')
    return json.loads(data)


def get_json(url: str):
    with request(url) as response:
        return read_json_response(response)


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def download(url, target, sha, size, limit, progress=lambda n, t: None, *,
             cancel=None, hosts=HOSTS, attempts=3):
    if not isinstance(sha, str) or not SHA.fullmatch(sha) or type(size) is not int or not 0 < size <= limit:
        raise ValueError('Invalid expected size or SHA-256')
    checked_url(url, hosts)
    profile_path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic() + 300
    for attempt in range(attempts):
        check_cancel(cancel)
        fd, name = tempfile.mkstemp(dir=target.parent, suffix='.part')
        temp = Path(name)
        try:
            with os.fdopen(fd, 'wb') as stream:
                source = request(url) if hosts is HOSTS else request(url, hosts)
                with source as response:
                    checked_url(response.geturl(), hosts)
                    if urlsplit(url).hostname == 'raw.githubusercontent.com' and response.geturl() != url:
                        raise ValueError('Unexpected GitHub file URL')
                    received = 0
                    progress(0, size)
                    h = hashlib.sha256()
                    read_chunk = getattr(response, 'read1', response.read)
                    while chunk := read_chunk(64 * 1024):
                        check_cancel(cancel)
                        if time.monotonic() > deadline:
                            raise TimeoutError('Transfer exceeded its five-minute limit')
                        received += len(chunk)
                        if received > size:
                            raise ValueError('Unexpected download size')
                        h.update(chunk)
                        stream.write(chunk)
                        progress(received, size)
            check_cancel(cancel)
            if received != size or h.hexdigest() != sha:
                raise ValueError('Download integrity check failed')
            os.replace(temp, target)
            return
        except (urllib.error.URLError, TimeoutError, ConnectionError, http.client.HTTPException) as exc:
            if isinstance(exc, urllib.error.HTTPError):
                exc.close()
            check_cancel(cancel)
            if isinstance(exc, urllib.error.HTTPError) and exc.code not in {408, 429, 500, 502, 503, 504}:
                raise
            if attempt == attempts - 1 or time.monotonic() >= deadline:
                raise
            if cancel:
                cancel.wait(0.5 * (attempt + 1))
            else:
                time.sleep(0.5 * (attempt + 1))
        finally:
            temp.unlink(missing_ok=True)


def catalog_assets():
    return ASSETS if getattr(sys, 'frozen', False) else SOURCE_ROOT / 'catalog'


def validate_catalog(data, schema=None):
    from .catalog_rules import validate
    schema = schema if schema is not None else json.loads((catalog_assets() / 'games.schema.json').read_text('utf-8'))
    Draft202012Validator(schema).validate(data)
    errors = validate(data, schema, structure=False)
    if errors:
        raise ValueError(errors[0])
    return data


def sync_catalog():
    data = validate_catalog(get_json(CATALOG_URL))
    previous = cached_catalog()
    if Version(data['catalog_version']) < Version(previous['catalog_version']):
        raise ValueError('Catalog version is older than the local catalog')
    atomic_json(DATA / 'catalog' / 'games.json', data)
    return data


def cached_catalog():
    paths = [DATA / 'catalog' / 'games.json', DATA / 'catalog.json']
    if not getattr(sys, 'frozen', False):
        paths.append(catalog_assets() / 'games.json')  # Developer checkout only.
    for path in paths:
        candidate = read_json(path, None)
        if candidate is not None:
            try:
                return validate_catalog(candidate)
            except (ValueError, ValidationError):
                LOG.warning('Ignoring invalid catalog %s', path.name)
    return {**EMPTY, 'games': []}


def swf_check(path: Path) -> None:
    size = path.stat().st_size
    with path.open('rb') as stream:
        header = stream.read(8)
    expanded = int.from_bytes(header[4:8], 'little')
    if (len(header) != 8 or header[:3] not in (b'FWS', b'CWS', b'ZWS')
            or not 8 <= expanded <= 512*1024**2 or not 8 <= size <= MAX_GAME):
        raise ValueError('Invalid or oversized SWF header')
    if header[:3] == b'FWS' and expanded != size:
        raise ValueError('Uncompressed SWF size mismatch')


def game_path(game_id: str) -> Path:
    if not isinstance(game_id, str) or not ID.fullmatch(game_id) or len(game_id) > 100 or not safe_filename(game_id):
        raise ValueError('Invalid game identifier')
    folder = DATA / 'games' / game_id
    metadata = read_json(profile_path(folder / 'game.json'), {})
    if isinstance(metadata, dict) and 'private_file' in metadata:
        name = metadata['private_file']
        if (metadata.get('origin') != 'local' or not isinstance(name, str)
                or not safe_filename(name) or not name.lower().endswith('.swf')):
            raise ValueError('Invalid private movie path')
        return profile_path(folder / 'files' / name)
    movie = metadata.get('movie') if isinstance(metadata, dict) else None
    if isinstance(movie, str) and re.fullmatch(r'[0-9a-f]{64}\.swf', movie):
        return profile_path(folder / movie)
    return profile_path(folder / 'game.swf')


def library() -> list[dict]:
    result = []
    for path in sorted((DATA / 'games').glob('*/game.json')):
        try:
            game = read_json(profile_path(path), {})
            if (isinstance(game, dict) and game.get('id') == path.parent.name
                    and all(isinstance(game.get(key), str) for key in ('title', 'creator', 'origin'))
                    and SHA.fullmatch(str(game.get('sha256', ''))) and game_path(game['id']).is_file()):
                result.append(game)
        except ValueError as exc:
            LOG.warning('Ignoring unsafe library entry: %s', exc)
    return result


def save_movie(temp: Path, game: dict, cancel=None) -> None:
    old = game_path(game['id'])
    sha = game['sha256']
    changed = old.is_file() and digest(old) != sha
    target = old.with_name(f'{sha}.swf') if changed or old.name != 'game.swf' else old
    profile_path(target)
    if target.name != 'game.swf':
        game['movie'] = target.name
    if temp.parent != target.parent or digest(temp) != sha or temp.stat().st_size != game['size_bytes']:
        raise ValueError('Staged game changed or is outside the destination')
    verify_read_access(temp)
    check_cancel(cancel)
    created = not target.exists()
    os.replace(temp, target)
    try:
        verify_read_access(target)
        check_cancel(cancel)
        atomic_json(target.parent / 'game.json', game)
    except Exception:
        if created:
            target.unlink(missing_ok=True)
        raise


def fetch_asset(asset: dict, target: Path, limit: int, progress, cancel=None, *, attempts=3) -> None:
    url = asset['url']
    host = urlsplit(url).hostname
    hosts = HOSTS if host in HOSTS else {host}
    download(url, target, asset['sha'], asset['size'], limit, progress,
             cancel=cancel, hosts=hosts, attempts=attempts)


def install_game(game, progress=lambda n, t: None, cancel=None, *, collection_asset=None):
    validate_catalog({**EMPTY, 'schema_version': 2, 'games': [game]})
    if game['distribution'] == 'github_release':
        from .collections import cached_snapshot, download_state
        if collection_asset is None:
            snapshot = cached_snapshot()
            by_url = {asset.get('url'): asset for asset in snapshot.assets}
            state, collection_asset = download_state(game, by_url, snapshot.complete)
        else:
            state, _ = download_state(game, {collection_asset.get('url'): collection_asset}, True)
        if state != 'Available':
            raise ValueError('The published asset could not be matched to the approved game')
    with movie_file(game_path(game['id']).parent) as temp:
        asset = {'url': game['download_url'], 'sha': game['sha256'], 'size': game['size_bytes']}
        fetch_asset(asset, temp, MAX_GAME, progress, cancel)
        swf_check(temp)
        technical = validate_movie(temp, lambda: check_cancel(cancel))
        check_cancel(cancel)
        installed_game = {**game, 'origin': 'catalog',
                          'technical': {**game.get('technical', {}), **technical}}
        if collection_asset:
            installed_game['collection_asset'] = collection_asset
        save_movie(temp, installed_game, cancel=cancel)


def import_game(source: Path) -> str:
    external_path(source)
    swf_check(source)
    sha = digest(source)
    game_id = 'local-' + sha
    dest = game_path(game_id)
    record = read_json(profile_path(DATA / 'games' / game_id / 'game.json'), None)
    if (dest.is_file() and digest(dest) == sha and isinstance(record, dict)
            and record.get('id') == game_id and record.get('sha256') == sha
            and record.get('origin') == 'local'
            and all(isinstance(record.get(key), str) for key in ('title', 'creator'))):
        verify_read_access(dest)
        return game_id
    if dest.parent.name == 'files':
        raise ValueError('Remove the damaged personal installation before importing again')
    with movie_file(dest.parent) as temp:
        shutil.copyfile(source, temp)
        if digest(temp) != sha:
            raise ValueError('Source changed during import')
        swf_check(temp)
        game = {'id': game_id, 'title': source.stem, 'creator': 'Local import',
                'sha256': sha, 'origin': 'local', 'size_bytes': temp.stat().st_size}
        try:
            game['technical'] = inspect_swf(temp)
        except ValueError:
            # Legacy local imports can still use Ruffle's tolerant parser.
            pass
        if sha == '49c80e71958818cdd9c9066c2ac137b59a3add090193d4829c36f0b86b99b26e':
            game.update(title='Bloons Tower Defense', creator='Ninja Kiwi', year=2007,
                        category='Tower Defense', collection='catalog-0.1.0', offline='confirmed',
                        compatibility={'status': 'playable', 'notes': 'Tested by the maintainer.'})
        save_movie(temp, game)
    return game_id


def remove_game(game_id: str) -> None:
    game_path(game_id)  # Validate the identifier and installed path.
    folder = profile_path(DATA / 'games' / game_id)
    if folder.exists():
        trash = DATA / 'downloads' / f'removed-{uuid4().hex}'
        profile_path(trash)
        trash.parent.mkdir(parents=True, exist_ok=True)
        folder.rename(trash)
        try:
            shutil.rmtree(trash)
        except OSError:
            LOG.warning('Could not clean up a removed game immediately')


def asset_filename(url: str) -> str:
    return unquote(urlsplit(url).path.rsplit('/', 1)[-1])


def artwork_key(image: dict) -> tuple[str, int]:
    sha = image.get('sha256')
    size = image.get('size_bytes')
    if not isinstance(sha, str) or not SHA.fullmatch(sha) or type(size) is not int or not 0 < size <= MAX_IMAGE:
        raise ValueError('Invalid artwork checksum or size')
    return sha, size


def local_artwork_path() -> Path:
    return profile_path(DATA / 'catalog' / 'local-artwork')


def local_artworks() -> dict:
    """A pre-role image was a cover. Keep its blob and expose it as a thumbnail."""
    path = local_artwork_path() / 'games.json'
    try:
        records = json.loads(path.read_text('utf-8'))
    except FileNotFoundError:
        return {}
    if not isinstance(records, dict) or not all(isinstance(entry, dict) for entry in records.values()):
        raise ValueError('Unreadable local artwork index')
    return {sha: {'thumbnail': entry} if entry.get('local') is True else entry
            for sha, entry in records.items()}


@contextmanager
def edit_local_artworks():
    from PySide6.QtCore import QLockFile

    directory = local_artwork_path()
    directory.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(directory / 'index.lock'))
    if not lock.tryLock(5000):
        raise OSError('Local artwork is being updated. Try again.')
    try:
        records = local_artworks()
        before = json.dumps(records, sort_keys=True)
        yield records
        if json.dumps(records, sort_keys=True) != before:
            atomic_json(directory / 'games.json', records)
    finally:
        lock.unlock()


def store_image(content: bytes) -> dict:
    sha = hashlib.sha256(content).hexdigest()
    directory = local_artwork_path()
    target = directory / f'{sha}.image'
    image = {'sha256': sha, 'size_bytes': len(content), 'local': True}
    if target.is_file() and target.stat().st_size == len(content) and digest(target) == sha:
        return image
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as temp:
        source = Path(temp.name)
        try:
            temp.write(content)
        except OSError:
            temp.close()
            source.unlink(missing_ok=True)
            raise
    try:
        os.replace(source, target)
    finally:
        source.unlink(missing_ok=True)
    return image


def save_local_artwork(game_sha: str, content: bytes, kind='thumbnail') -> dict:
    if not SHA.fullmatch(game_sha) or kind not in ('thumbnail', 'gameplay') or not 0 < len(content) <= MAX_IMAGE:
        raise ValueError('Invalid game identifier, image role or artwork size')
    with edit_local_artworks() as records:
        image = store_image(content)
        records.setdefault(game_sha, {})[kind] = image
    return image


def artwork_file(image: dict, progress=lambda n, t: None, cancel=None, *, allow_download=True) -> Path | None:
    sha, size = artwork_key(image)
    local = image.get('local') is True
    if not local:
        url = checked_url(image.get('url'), None)
    folder = local_artwork_path() if local else DATA / 'catalog' / 'images'
    path = profile_path(folder / f'{sha}.image')
    check_cancel(cancel)
    if path.is_file() and path.stat().st_size == size and digest(path) == sha:
        return path
    if local and image.get('personal_path') and allow_download:
        from . import personal
        root = personal.configured()
        if root:
            data = personal.read_verified(personal.location(root, image['personal_path']), image, cancel)
            folder.mkdir(parents=True, exist_ok=True)
            store_image(data)
            return path
    if local or not allow_download:
        return None
    fetch_asset({'url': url, 'sha': sha, 'size': size}, path, MAX_IMAGE, progress, cancel, attempts=1)
    return path
