# SPDX-License-Identifier: GPL-3.0-or-later
"""Read a revision-pinned GitHub library or a trusted local directory."""
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.parse import quote

from jsonschema import Draft202012Validator, ValidationError

from . import collections, core, storage, swf

ENV = 'FLASH_ARCHIVE_LIBRARY'
BRANCH = 'main'
RAW_HOST = 'raw.githubusercontent.com'
REVISION = re.compile(r'[0-9a-f]{40}\Z')
MAX_INDEX = 16 * 1024**2
SUPPORT = {'.swf', '.json', '.xml', '.txt', '.bin', '.dat', '.jpg', '.jpeg', '.gif', '.png',
           '.mp3', '.ogg', '.wav', '.flv'}
FIELDS = ('title', 'creator', 'description', 'year', 'category', 'technical', 'series',
          'studio', 'publisher', 'original_title', 'tags', 'offline')


def configured():
    value = os.environ.get(ENV)
    return Path(value).absolute() if value else None


def relative(name):
    if not isinstance(name, str) or not all(core.safe_filename(p) for p in name.split('/')):
        raise ValueError('Invalid personal library path')
    return Path(name)


def location(root, name):
    return core.external_path(storage.check_tree(root, root / relative(name)))


def raw_url(revision, name):
    if not isinstance(revision, str) or not REVISION.fullmatch(revision):
        raise ValueError('Invalid library revision')
    path = quote(relative(name).as_posix(), safe='/')
    return f'https://{RAW_HOST}/{core.REPO}/{revision}/personal-library/{path}'


def check_file(item, limit):
    if (not isinstance(item, dict) or not isinstance(item.get('sha256'), str)
            or not core.SHA.fullmatch(item['sha256']) or type(item.get('size_bytes')) is not int
            or not 0 < item['size_bytes'] <= limit):
        raise ValueError('Invalid personal file descriptor')


def validate(index):
    """Validate the whole snapshot before replacing any cached metadata."""
    games = index.get('games') if isinstance(index, dict) else None
    if (not isinstance(games, list) or index.get('personal_version') != 1
            or type(index.get('count')) is not int or index.get('count') != len(games) or len(games) > 5000):
        raise ValueError('Invalid or incomplete personal library')
    props = json.loads((core.catalog_assets() / 'games.schema.json').read_text('utf-8'))[
        'properties']['games']['items']['properties']
    fields = Draft202012Validator({'required': ['title', 'creator', 'technical'],
                                   'properties': {k: props[k] for k in FIELDS}})
    ids, hashes = set(), set()
    for game in games:
        check_file(game, core.MAX_GAME)
        fields.validate(game)
        if any(k in game for k in ('distribution', 'download_url', 'asset_id', '_revision')):
            raise ValueError('Public payload in a personal library')
        key = game.get('id')
        if (not isinstance(key, str) or not core.ID.fullmatch(key) or not core.safe_filename(key)
                or len(key) > 60 or key in ids or game['sha256'] in hashes):
            raise ValueError('Invalid or duplicate personal game')
        ids.add(key)
        hashes.add(game['sha256'])
        name = game.get('filename')
        if (not isinstance(name, str) or not core.safe_filename(name) or not name.lower().endswith('.swf')
                or game.get('file') != f'games/{key}/{name}'):
            raise ValueError('Invalid personal movie path')
        names = {name.casefold()}
        directories = set()
        support = game.get('support', [])
        if not isinstance(support, list) or len(support) > 2000:
            raise ValueError('Invalid personal resources')
        dependencies = game.get('dependencies', {})
        if not isinstance(dependencies, dict) or dependencies.get('bundled', len(support)) != len(support):
            raise ValueError('Incomplete personal resources')
        total = game['size_bytes']
        for item in support:
            check_file(item, core.MAX_GAME)
            path = relative(item.get('path'))
            key_path = path.as_posix().casefold()
            parents = {p.as_posix().casefold() for p in path.parents}
            if (path.suffix.lower() not in SUPPORT or key_path in names or key_path in directories
                    or parents.intersection(names)):
                raise ValueError('Unexpected or duplicate resource')
            directories.update(parents)
            names.add(key_path)
            total += item['size_bytes']
        if total > 512 * 1024**2:
            raise ValueError('Game bundle too large')
        compat = game.get('compatibility')
        if (not isinstance(compat, dict) or compat.get('status') not in ('playable', 'partial', 'unknown')
                or not all(isinstance(value, str) for value in compat.values())):
            raise ValueError('Invalid personal compatibility')
        media = game.get('media', [])
        if not isinstance(media, list) or len(media) > 16:
            raise ValueError('Invalid personal media')
        for image in media + ([game['thumbnail']] if game.get('thumbnail') else []):
            check_file(image, core.MAX_IMAGE)
            path = relative(image.get('path'))
            if (path.parent != Path('artwork') / key or path.suffix.lower() not in ('.png', '.jpg', '.jpeg')
                    or image.get('kind') not in ('thumbnail', 'gameplay', 'menu')):
                raise ValueError('Invalid personal image')
    return games


def cache_path(root):
    source = str(root) if root is not None else f'https://{RAW_HOST}/{core.REPO}/{BRANCH}'
    token = hashlib.sha256(source.encode()).hexdigest()[:20]
    return core.profile_path(core.DATA / 'catalog' / f'personal-{token}.json')


def pinned(snapshot):
    if not isinstance(snapshot, dict):
        raise ValueError('Invalid library cache')
    revision = snapshot.get('revision')
    raw_url(revision, 'manifest.json')
    return [dict(game, _revision=revision) for game in validate(snapshot.get('index'))]


def cached(root):
    snapshot = core.read_json(cache_path(root), None)
    if snapshot is None:
        return []
    return pinned(snapshot) if root is None else validate(snapshot)


def synchronize_github(cancel=None):
    # Read the ref once. Every file, including late artwork requests, uses this commit.
    ref = collections.conditional_json(
        f'https://api.github.com/repos/{core.REPO}/git/ref/heads/{BRANCH}', {}, {}, cancel)
    obj = ref.get('object') if isinstance(ref, dict) else None
    if (not isinstance(obj, dict) or obj.get('type') != 'commit'
            or ref.get('ref') != f'refs/heads/{BRANCH}'):
        raise ValueError('Unexpected GitHub library reference')
    revision = obj.get('sha')
    url = raw_url(revision, 'manifest.json')
    cache = cache_path(None)
    previous = core.read_json(cache, None)
    core.check_cancel(cancel)
    if isinstance(previous, dict) and previous.get('revision') == revision:
        try:
            return pinned(previous)
        except (ValueError, ValidationError):
            pass  # Repair a damaged cache from the same immutable source.
    with core.request(url, {RAW_HOST}) as response:
        if response.geturl() != url:
            raise ValueError('Unexpected library manifest URL')
        index = core.read_json_response(response, limit=MAX_INDEX, cancel=cancel)
    snapshot = dict(revision=revision, index=index)
    games = pinned(snapshot)
    core.check_cancel(cancel)
    core.atomic_json(cache, snapshot)
    return games


def synchronize(root, cancel=None):
    if root is None:
        return synchronize_github(cancel)
    with location(root, 'manifest.json').open('rb') as source:
        data = source.read(MAX_INDEX + 1)
    if len(data) > MAX_INDEX:
        raise ValueError('Personal manifest too large')
    index = json.loads(data)
    games = validate(index)
    core.check_cancel(cancel)
    cache = cache_path(root)
    if core.read_json(cache, None) != index:
        core.atomic_json(cache, index)
    return games


def display(game):
    def picture(image):
        item = {k: image[k] for k in ('kind', 'sha256', 'size_bytes')}
        if '_revision' in game:
            return dict(item, url=raw_url(game['_revision'], image['path']))
        return dict(item, local=True, personal_path=image['path'])
    row = {k: game[k] for k in (*FIELDS, 'filename', 'size_bytes', 'sha256', 'compatibility') if k in game}
    row.update(id='local-' + game['sha256'], origin='local',
               collection='GitHub' if '_revision' in game else 'Personal library',
               rights_status='unverified', media=[picture(i) for i in game.get('media', [])])
    if isinstance(game.get('dependencies'), dict):
        note = game['dependencies'].get('review')
        if isinstance(note, str):
            row['preservation'] = {'notes': note}
    if game.get('thumbnail'):
        row['thumbnail'] = picture(game['thumbnail'])
    return row


def extend_rows(rows, games):
    by_sha = {r['sha256']: r for r in rows}
    for game in games:
        item = display(game)
        if row := by_sha.get(item['sha256']):
            if row['id'] == item['id']:
                row.update(item)
            continue
        rows.append(dict(item, _local=None, _installed=False, _imported=False,
                         _aliases=(item['id'],), _remote=game, _personal=True, _builds=(),
                         _update=False, _status='Available', _availability='Available'))


def read_verified(path, item, cancel=None):
    core.check_cancel(cancel)
    with path.open('rb') as stream:
        data = stream.read(item['size_bytes'] + 1)
    if len(data) != item['size_bytes'] or hashlib.sha256(data).hexdigest() != item['sha256']:
        raise ValueError('Personal file failed integrity verification')
    return data


def install(root, game, progress, cancel=None):
    descriptor = dict(game)
    revision = descriptor.pop('_revision', None)
    if (root is None) != (revision is not None):
        raise ValueError('Missing or inconsistent library source')
    validate(dict(personal_version=1, count=1, games=[descriptor]))
    local = display(game)
    local.update(private_file=game['filename'], support=game.get('support', []))
    parent = core.profile_path(core.DATA / 'games')
    parent.mkdir(parents=True, exist_ok=True)
    target = core.profile_path(parent / local['id'])
    if target.exists():
        raise ValueError('A local copy already exists. Refresh the library.')
    files = [dict(path=game['filename'], size_bytes=game['size_bytes'], sha256=game['sha256']),
             *local['support']]
    total = sum(item['size_bytes'] for item in files)
    done = 0
    with storage.staging_directory(parent) as stage:
        bundle = stage / 'bundle'
        for item in files:
            name = item['path']
            source = f"games/{game['id']}/{name}"
            storage.check_length(target / 'files' / name)
            dest = core.profile_path(bundle / 'files' / name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            if root is None:
                core.download(raw_url(revision, source), dest, item['sha256'], item['size_bytes'],
                              core.MAX_GAME, lambda n, _: progress(done + n, total),
                              cancel=cancel, hosts={RAW_HOST})
            else:
                dest.write_bytes(read_verified(location(root, source), item, cancel))
            storage.verify_read_access(dest)
            if core.digest(dest) != item['sha256']:
                raise ValueError('Personal copy changed')
            if dest.suffix.lower() == '.swf':
                swf.validate_movie(dest, lambda: core.check_cancel(cancel))
            done += item['size_bytes']
            progress(done, total)
        core.atomic_json(bundle / 'game.json', local)
        core.check_cancel(cancel)
        bundle.rename(target)
    return local['id']
