#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare an approved catalog entry or a review record from a local SWF."""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from launcher.flasharchive import REPO, core
from launcher.flasharchive.catalog_rules import COLLECTION_TAG, validate
from launcher.flasharchive.library_view import PAYLOAD_FIELDS
from launcher.flasharchive.swf import inspect_swf


def ask(label, default=''):
    suffix = f' [{default}]' if default else ''
    return input(f'{label}{suffix}: ').strip() or default


def items(value):
    return list(dict.fromkeys(item.strip() for item in value.split(',') if item.strip()))


def asset_url(tag, filename):
    return f'https://github.com/{REPO}/releases/download/{tag}/{quote(filename, safe="")}'


def add_optional(target, values):
    target.update({key: value for key, value in values.items() if value not in ('', [], {})})


def image_metadata(path, tag):
    if not core.safe_filename(path.name) or path.suffix.lower() not in {'.png', '.jpg', '.jpeg'}:
        raise ValueError('Choose a safe PNG or JPEG filename')
    evidence = ask('Image redistribution evidence')
    url = ask('Image HTTPS URL', asset_url(tag, path.name) if tag else '')
    if not evidence or not url:
        raise ValueError('Each published image needs an HTTPS URL and its own rights evidence')
    core.checked_url(url, None)
    size = path.stat().st_size
    with path.open('rb') as stream:
        signature = stream.read(8)
    if not 0 < size <= core.MAX_IMAGE or not (signature == b'\x89PNG\r\n\x1a\n' or signature.startswith(b'\xff\xd8\xff')):
        raise ValueError('Choose a PNG or JPEG image no larger than 4 MiB')
    return {'url': url, 'rights_evidence': evidence,
            'size_bytes': size, 'sha256': core.digest(path)}


def prompt_media(tag):
    result = []
    while (filename := ask('Authorized screenshot or illustration (Enter to finish)')):
        kind = ask('Image role (logo / menu / gameplay)', 'gameplay')
        result.append({'kind': kind, **image_metadata(Path(filename.strip('"')), tag)})
    return result


def prepare(filename, schema, *, thumbnail=None):
    core.swf_check(filename)
    technical = inspect_swf(filename)
    if not core.safe_filename(filename.name) or filename.suffix.lower() != '.swf':
        raise ValueError('Choose a safe Windows filename ending in .swf')
    game = {
        'id': ask('Stable game ID', re.sub(r'[^a-z0-9]+', '-', filename.stem.lower()).strip('-')),
        'title': ask('Display title', filename.stem),
        'creator': ask('Original developer'),
        'sha256': core.digest(filename),
        'size_bytes': filename.stat().st_size,
        'technical': technical,
    }
    if not core.ID.fullmatch(game['id']) or len(game['id']) > 100 or not game['creator']:
        raise ValueError('Provide a stable game ID and original developer')
    year = ask('Release year')
    add_optional(game, {
        'year': int(year) if year else '',
        'original_title': ask('Original title if different'),
        'alternative_titles': items(ask('Alternative titles, comma-separated')),
        'description': ask('Description'),
        'game_version': ask('Game version if known'),
        'languages': items(ask('Languages, comma-separated')),
        'genre': ask('Genre'),
        'categories': items(ask('Categories, comma-separated')),
        'tags': items(ask('Tags, comma-separated')),
        'series': ask('Series or franchise'),
        'studio': ask('Studio'),
        'publisher': ask('Publisher'),
        'source_url': ask('Original HTTPS source'),
    })
    credits = []
    while (name := ask('Additional original credit name (Enter to finish)')):
        credits.append({'name': name, 'role': ask('Credit role e.g. Artist or Composer')})
    add_optional(game, {'credits': credits})
    archive = {}
    add_optional(archive, {
        'archive_url': ask('Archive HTTPS source'), 'added_on': ask('Date added (YYYY-MM-DD)'),
        'proposed_by': ask('Proposed by'), 'tested_by': ask('Tested by'),
        'documented_by': ask('Documented by'),
    })
    add_optional(game, {'preservation': archive})
    add_optional(technical, {'external_resources': items(ask('External resources, comma-separated'))})
    compatibility = ask('Compatibility (playable / partial / unknown)', 'unknown')
    if compatibility not in {'playable', 'partial', 'unknown'}:
        raise ValueError('Unknown compatibility status')
    notes = ask('Compatibility notes')
    ruffle = ask('Ruffle version used for testing')
    platform = ask('Test platform')
    offline = ask('Offline (confirmed / partial / requires network / unknown)', 'unknown')
    if offline not in {'confirmed', 'partial', 'requires network', 'unknown'}:
        raise ValueError('Unknown offline status')
    game['compatibility'] = {'status': compatibility, 'ruffle_version': ruffle,
                             'platform': platform, 'notes': notes}
    game['offline'] = offline
    rights = ask('Redistribution (unverified / authorized / denied)', 'unverified')
    if rights not in {'unverified', 'authorized', 'denied'}:
        raise ValueError('Unknown rights status')
    tag = ask('Collection tag (catalog-X.Y.Z)', 'catalog-0.1.0' if rights == 'authorized' else '')
    if tag and not COLLECTION_TAG.fullmatch(tag):
        raise ValueError('Collection tags use catalog-X.Y.Z')
    plan = {'tag': tag, 'filename': filename.name, 'size_bytes': game['size_bytes'],
            'sha256': game['sha256'], 'upload_allowed': rights == 'authorized'}
    thumbnail = thumbnail or ask('Authorized thumbnail path (Enter to skip)')
    if thumbnail:
        game['thumbnail'] = image_metadata(Path(str(thumbnail).strip('"')), tag)
    add_optional(game, {'media': prompt_media(tag)})
    if rights != 'authorized':
        properties = schema['properties']['games']['items']['properties']
        for key, data in game.items():
            if key == 'compatibility':
                continue
            field_errors = list(Draft202012Validator(properties[key]).iter_errors(data))
            if field_errors:
                raise ValueError(f'{key}: {field_errors[0].message}')
        if game.get('source_url'):
            core.checked_url(game['source_url'], None)
        if archive.get('archive_url'):
            core.checked_url(archive['archive_url'], None)
        for image in game.get('media', []):
            core.checked_url(image['url'], None)
        review = {**game, 'compatibility': compatibility, 'validation': notes,
                  'rights_status': rights, 'download_enabled': False, 'filename': filename.name}
        add_optional(review, {'collection': tag})
        return {'review_entry': review, 'release': plan}
    if not tag:
        raise ValueError('An approved GitHub file needs a collection tag')
    game.update(distribution='github_release', download_url=ask('Exact asset URL', asset_url(tag, filename.name)),
                rights={'status': 'authorized', 'evidence': ask('Documented SWF redistribution evidence')})
    asset_id = ask('GitHub asset ID if already published')
    if asset_id:
        game['asset_id'] = int(asset_id)
    errors = validate({'schema_version': 2, 'catalog_version': '0.0.0', 'games': [game]}, schema)
    if errors:
        raise ValueError('\n'.join(errors))
    return {'catalog_entry': game, 'release': plan}


def merge_entry(manifest, entry, approved=True):
    games = manifest['games']
    index = next((i for i, item in enumerate(games) if item['id'] == entry['id']), None)
    if index is None:
        games.append(entry)
    else:
        old = games[index]
        if approved:
            history = old.get('revisions', [])
            if old['download_url'] != entry['download_url']:
                history = [{key: old[key] for key in PAYLOAD_FIELDS if key in old}, *history]
            elif old['sha256'] != entry['sha256']:
                raise ValueError('Publish changed bytes under a new collection asset URL')
            entry = {**entry, 'revisions': [build for build in history if build['download_url'] != entry['download_url']]}
        games[index] = entry


def finish_manifest(manifest, schema):
    manifest['schema_version'] = 2
    major, minor, patch = map(int, manifest['catalog_version'].split('.'))
    manifest['catalog_version'] = f'{major}.{minor}.{patch + 1}'
    if errors := validate(manifest, schema):
        raise ValueError('\n'.join(errors))


def apply_entry(prepared, schema, root=ROOT):
    approved = 'catalog_entry' in prepared
    entry = prepared['catalog_entry' if approved else 'review_entry']
    path = root / 'catalog' / ('games.json' if approved else 'review-queue.json')
    manifest = json.loads(path.read_text('utf-8'))
    merge_entry(manifest, entry, approved)
    if approved:
        finish_manifest(manifest, schema)
    core.atomic_json(path, manifest)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('swf', nargs='?', type=Path)
    parser.add_argument('--thumbnail', type=Path, help='Local PNG or JPEG for the library thumbnail')
    parser.add_argument('--output', type=Path, help='Write the prepared metadata and release information as JSON')
    parser.add_argument('--apply', action='store_true', help='Update the local catalog or review queue')
    args = parser.parse_args()
    schema = json.loads((ROOT / 'catalog/games.schema.json').read_text('utf-8'))
    try:
        filename = args.swf or Path(ask('Local SWF path').strip('"'))
        prepared = prepare(filename, schema, thumbnail=args.thumbnail)
        if args.output:
            core.atomic_json(args.output, prepared)
        else:
            print(json.dumps(prepared, ensure_ascii=False, indent=2))
        if args.apply:
            print(f'Updated {apply_entry(prepared, schema)}')
    except (EOFError, OSError, ValueError) as exc:
        print(f'Game preparation failed: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
