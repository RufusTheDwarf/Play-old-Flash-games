# SPDX-License-Identifier: GPL-3.0-or-later
"""Optional read-only feed from a trusted local or synchronized directory."""
import hashlib
import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator

from . import core, storage, swf

ENV = 'FLASH_ARCHIVE_LIBRARY'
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


def check_file(item, limit):
    if (not isinstance(item, dict) or not isinstance(item.get('sha256'), str)
            or not core.SHA.fullmatch(item['sha256']) or type(item.get('size_bytes')) is not int
            or not 0 < item['size_bytes'] <= limit):
        raise ValueError('Invalid personal file descriptor')


def validate(index):
    """Allow only display data, checked relative files and local artwork."""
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
        if any(k in game for k in ('distribution', 'download_url', 'asset_id')):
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
        support = game.get('support', [])
        if not isinstance(support, list) or len(support) > 2000:
            raise ValueError('Invalid personal resources')
        total = game['size_bytes']
        for item in support:
            check_file(item, core.MAX_GAME)
            path = relative(item.get('path'))
            if path.suffix.lower() not in SUPPORT or path.as_posix().casefold() in names:
                raise ValueError('Unexpected or duplicate resource')
            names.add(path.as_posix().casefold())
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
    token = hashlib.sha256(str(root).encode()).hexdigest()[:20]
    return core.profile_path(core.DATA / 'catalog' / f'personal-{token}.json')


def synchronize(root, cancel=None):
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
    def local_image(image):
        return {k: image[k] for k in ('kind', 'sha256', 'size_bytes')} | {
            'local': True, 'personal_path': image['path']}
    row = {k: game[k] for k in (*FIELDS, 'filename', 'size_bytes', 'sha256', 'compatibility') if k in game}
    row.update(id='local-' + game['sha256'], origin='local', collection='Personal library',
               rights_status='unverified', media=[local_image(i) for i in game.get('media', [])])
    if isinstance(game.get('dependencies'), dict):
        note = game['dependencies'].get('review')
        if isinstance(note, str):
            row['preservation'] = {'notes': note}
    if game.get('thumbnail'):
        row['thumbnail'] = local_image(game['thumbnail'])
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
    validate(dict(personal_version=1, count=1, games=[game]))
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
            path = location(root, f"games/{game['id']}/{name}")
            storage.check_length(target / 'files' / name)
            dest = storage.check_length(bundle / 'files' / name)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(read_verified(path, item, cancel))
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
