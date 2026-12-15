# SPDX-License-Identifier: GPL-3.0-or-later
"""Import reviewed, role-specific images by exact movie SHA-256."""

import hashlib
import json
import stat
import tempfile
import zipfile
from collections import defaultdict
from pathlib import Path

from . import artwork, core

ROLES = ('thumbnail', 'gameplay')
DETAIL_FIELDS = ('year', 'publisher', 'description', 'tags', 'category')
MANIFEST = 'image-manifest.json'
MAX_MANIFEST = 8 * 1024**2


def members(archive):
    files = {}
    total = 0
    for item in archive.infolist():
        name = item.orig_filename
        if (item.is_dir() or not all(core.safe_filename(part) for part in name.split('/'))
                or stat.S_ISLNK(item.external_attr >> 16) or name.casefold() in files):
            raise ValueError(f'Invalid or duplicate pack member: {name}')
        files[name.casefold()] = item
        total += item.file_size
        if (item.file_size > (MAX_MANIFEST if name == MANIFEST else core.MAX_IMAGE)
                or total > 1024**3 or len(files) > 20001):
            raise ValueError('Artwork pack exceeds import limits')
    return files


def validate_details(details):
    if (not isinstance(details, dict) or details.keys() - set(DETAIL_FIELDS)
            or any(not isinstance(details[k], str) for k in ('publisher', 'description', 'category') if k in details)
            or ('year' in details and (type(details['year']) is not int or not 1900 <= details['year'] <= 2100))
            or ('tags' in details and (not isinstance(details['tags'], list)
                                       or not all(isinstance(t, str) for t in details['tags'])))):
        raise ValueError('Invalid descriptive artwork metadata')


def validate_game(game):
    if not isinstance(game, dict):
        raise ValueError('Invalid artwork record')
    game_id = game.get('id')
    hashes = game.get('swf_sha256')
    images = game.get('images')
    if (not isinstance(game_id, str) or not core.ID.fullmatch(game_id)
            or not isinstance(game.get('title'), str) or not isinstance(game.get('developer'), str)
            or not isinstance(hashes, list) or not all(isinstance(h, str) and core.SHA.fullmatch(h) for h in hashes)
            or not isinstance(images, dict) or not images or not images.keys() <= set(ROLES)):
        raise ValueError(f'Invalid artwork identity or roles: {game_id}')
    validate_details(game.get('details', {}))
    digests = set()
    for role, image in images.items():
        if not isinstance(image, dict):
            raise ValueError('Invalid image descriptor')
        sha, _ = core.artwork_key(image)
        path = image.get('path')
        if (path not in [f'catalog/images/{game_id}/{role}.{ext}' for ext in ('png', 'jpg', 'jpeg')]
                or type(image.get('width')) is not int or type(image.get('height')) is not int
                or not isinstance(image.get('source'), str) or not image['source']
                or not isinstance(game.get('reuse_rights'), str) or not game['reuse_rights'] or sha in digests):
            raise ValueError(f'Invalid image path, metadata or duplicate roles: {game_id}')
        digests.add(sha)


def stage_image(archive, image, directory):
    name = image['path']
    if archive.getinfo(name).file_size != image['size_bytes']:
        raise ValueError(f'Size mismatch: {name}')
    content = archive.read(name)
    if hashlib.sha256(content).hexdigest() != image['sha256']:
        raise ValueError(f'Image checksum mismatch: {name}')
    if artwork.validate_bytes(content, name) != (image['width'], image['height']):
        raise ValueError(f'Image dimensions differ: {name}')
    (directory / image['sha256']).write_bytes(content)


def import_pack(path: Path, cancel=None):
    report = {'added': [], 'unchanged': [], 'preserved': [], 'ambiguous': [], 'unmatched': []}
    try:
        with zipfile.ZipFile(core.external_path(path)) as archive:
            files = members(archive)
            if MANIFEST not in files:
                raise ValueError('Missing image-manifest.json')
            manifest = json.loads(archive.read(MANIFEST))
            if (not isinstance(manifest, dict) or manifest.get('schema_version') != 1
                    or not isinstance(manifest.get('games'), list)):
                raise ValueError('Unsupported artwork pack manifest')
            games = manifest['games']
            owners = defaultdict(set)
            ids = set()
            expected = {MANIFEST}
            for game in games:
                validate_game(game)
                if game['id'] in ids:
                    raise ValueError('Duplicate game ID in artwork pack')
                ids.add(game['id'])
                expected.update(image['path'] for image in game['images'].values())
                for sha in game['swf_sha256']:
                    owners[sha].add(game['id'])
            if set(archive.namelist()) != expected:
                raise ValueError('Pack does not contain exactly the reviewed image files')

            # Stage outside the live cache. A damaged last image leaves the index and blobs intact.
            with tempfile.TemporaryDirectory(prefix='flasharchive-images-') as directory:
                staged = Path(directory)
                for game in games:
                    core.check_cancel(cancel)
                    for image in game['images'].values():
                        stage_image(archive, image, staged)
                core.check_cancel(cancel)
                with core.edit_local_artworks() as records:
                    for game in games:
                        core.check_cancel(cancel)
                        apply_game(game, owners, staged, records, report)
    except (zipfile.BadZipFile, KeyError, RuntimeError, NotImplementedError) as exc:
        raise ValueError(f'Unreadable artwork pack: {exc}') from exc
    return report


def apply_game(game, owners, staged, records, report):
    game_id = game['id']
    if not game['swf_sha256']:
        report['unmatched'].append(game_id)
    for sha in sorted(set(game['swf_sha256'])):
        row = records.get(sha, {})
        if len(owners[sha]) != 1 or row.get('game_id', game_id) != game_id:
            report['ambiguous'].append([game_id, sha])
            continue
        records[sha] = row
        row.setdefault('game_id', game_id)
        row.setdefault('title', game['title'])
        row.setdefault('developer', game['developer'])
        if game.get('details'):
            row['details'] = {**game['details'], **row.get('details', {})}
        for role, image in game['images'].items():
            existing = row.get(role)
            if existing is not None and (not isinstance(existing, dict) or existing.get('sha256') != image['sha256']):
                decision = 'preserved'
            else:
                descriptor = core.store_image((staged / image['sha256']).read_bytes())
                if existing:
                    decision = 'unchanged'
                else:
                    row[role] = dict(descriptor, source=image['source'], reuse_rights=game['reuse_rights'])
                    decision = 'added'
            report[decision].append([game_id, sha, role])
