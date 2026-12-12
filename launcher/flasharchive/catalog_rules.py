# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared static rules for the launcher and catalog maintenance command."""

import re
from urllib.parse import unquote, urlsplit

from jsonschema import Draft202012Validator

from .core import ID, MAX_GAME, REPO, VERSION_TAG, checked_url, safe_filename, asset_filename

COLLECTION_TAG = re.compile(rf'catalog-{VERSION_TAG}\Z')
RELEASE_PATH = f'/{REPO}/releases/download/'


def collection_location(url: str) -> tuple[str, str]:
    """Return the tag and decoded filename of a pinned project SWF URL."""
    parts = urlsplit(checked_url(url, {'github.com'}))
    if parts.netloc != 'github.com' or parts.query or not parts.path.startswith(RELEASE_PATH):
        raise ValueError('Invalid versioned game release URL')
    segments = parts.path.removeprefix(RELEASE_PATH).split('/')
    if len(segments) != 2 or not COLLECTION_TAG.fullmatch(segments[0]):
        raise ValueError('Invalid collection tag or path')
    name = unquote(segments[1], errors='strict')
    if not safe_filename(name) or not name.lower().endswith('.swf'):
        raise ValueError('Invalid SWF filename')
    return segments[0], name


def validate_payload(payload):
    url = checked_url(payload['download_url'], None)
    if payload['size_bytes'] > MAX_GAME:
        raise ValueError('Game exceeds size limit')
    if payload['distribution'] == 'github_release':
        collection_location(url)
    else:
        name = asset_filename(url)
        if not safe_filename(name) or not name.lower().endswith('.swf'):
            raise ValueError('Invalid SWF filename')
        if 'asset_id' in payload:
            raise ValueError('The asset ID applies only to GitHub distributions')


def validate(data, schema, *, structure=True) -> list[str]:
    if structure:
        errors = [f'{error.json_path}: {error.message}'
                  for error in Draft202012Validator(schema).iter_errors(data)]
        if errors:
            return errors
    errors = []
    seen = set()
    hashes = {}
    urls = set()
    for game in data['games']:
        game_id = game['id']
        if not ID.fullmatch(game_id) or not safe_filename(game_id):
            errors.append(f'Invalid game ID: {game_id!r}')
        if game_id in seen:
            errors.append(f'Duplicate game ID: {game_id}')
        seen.add(game_id)
        if re.fullmatch(r'local-[0-9a-f]{64}', game_id):
            errors.append(f'Reserved local game ID: {game_id}')
        try:
            checked_url(game['source_url'], None)
            if archive := game.get('preservation', {}).get('archive_url'):
                checked_url(archive, None)
            images = [game[key] for key in ('thumbnail', 'screenshot') if key in game] + game.get('media', [])
            for image in images:
                image_url = checked_url(image['url'], None)
                if not urlsplit(image_url).path.lower().endswith(('.png', '.jpg', '.jpeg')):
                    raise ValueError('Invalid image URL')
        except ValueError as exc:
            errors.append(f'{game_id}: {exc}')
        for payload in (game, *game.get('revisions', [])):
            try:
                validate_payload(payload)
            except ValueError as exc:
                errors.append(f'{game_id}: {exc}')
            sha = payload['sha256']
            if hashes.setdefault(sha, game_id) != game_id:
                errors.append(f'Duplicate game checksum: {game_id}')
            url = payload['download_url']
            if url in urls:
                errors.append(f'Duplicate download URL: {game_id}')
            urls.add(url)
    return errors
