# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared static rules for the launcher and catalog maintenance command."""

import re
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

from .core import ID, MAX_GAME, REPO, checked_url, safe_filename, asset_filename

COLLECTION = re.compile(
    rf'https://github\.com/{re.escape(REPO)}/releases/download/'
    r'catalog-\d+\.\d+\.\d+/[A-Za-z0-9_-][A-Za-z0-9._-]*\.swf\Z'
)


def validate(data, schema, *, structure=True) -> list[str]:
    if structure:
        errors = [f'{error.json_path}: {error.message}'
                  for error in Draft202012Validator(schema).iter_errors(data)]
        if errors:
            return errors
    errors = []
    seen = set()
    hashes = set()
    for game in data['games']:
        game_id = game['id']
        if not ID.fullmatch(game_id):
            errors.append(f'Invalid game ID: {game_id!r}')
        if game['sha256'] in hashes:
            errors.append(f'Duplicate game checksum: {game_id}')
        hashes.add(game['sha256'])
        if game_id in seen:
            errors.append(f'Duplicate game ID: {game_id}')
        seen.add(game_id)
        if re.fullmatch(r'local-[0-9a-f]{64}', game_id):
            errors.append(f'Reserved local game ID: {game_id}')
        if game['size_bytes'] > MAX_GAME:
            errors.append(f'Game exceeds size limit: {game_id}')
        for field in ('source_url', 'download_url'):
            try:
                checked_url(game[field], None)
            except ValueError:
                errors.append(f'{game_id}: invalid HTTPS {field}')
        url = game['download_url']
        try:
            name = asset_filename(url)
            if not safe_filename(name) or not name.lower().endswith('.swf'):
                errors.append(f'{game_id}: invalid SWF filename')
        except ValueError:
            errors.append(f'{game_id}: invalid download URL')
        if game['distribution'] == 'github_release' and not COLLECTION.fullmatch(url):
            errors.append(f'{game_id}: invalid versioned game release URL')
        if 'screenshot' in game:
            url = game['screenshot']['url']
            try:
                checked_url(url, None)
                if not urlsplit(url).path.lower().endswith(('.png', '.jpg', '.jpeg')):
                    raise ValueError
            except ValueError:
                errors.append(f'{game_id}: invalid screenshot URL')
    return errors
