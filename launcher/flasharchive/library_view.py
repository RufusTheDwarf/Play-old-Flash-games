# SPDX-License-Identifier: GPL-3.0-or-later
"""Join installed, approved and discovered game information for the library."""

from collections import defaultdict

from . import collections, core

# The original demos still exist on a historical release and in older caches.
RETIRED_DEMOS = {
    '22b75dd1189e92f79bb2d8bd5d8bb62308237ded2e7018d387d7876e89217d8d',
    '835eda621a72a2d006300eeb8b0266519bf84cbc8bae97fae2d178222152fa76',
}

PAYLOAD_FIELDS = (
    'distribution', 'download_url', 'size_bytes', 'sha256', 'rights', 'asset_id',
    'compatibility', 'offline', 'game_version', 'technical',
)


def builds(game):
    return (game, *game.get('revisions', []))


def categories(game):
    values = [game.get('category'), *game.get('categories', [])]
    return list(dict.fromkeys(value for value in values if isinstance(value, str) and value))


def library_rows(snapshot, installed):
    by_url = {asset['url']: asset for asset in snapshot.assets if asset.get('url')}
    by_sha = {}
    approved = {entry['id']: entry for entry in snapshot.catalog['games']
                if entry['sha256'] not in RETIRED_DEMOS}
    local_groups = defaultdict(list)
    for game in approved.values():
        for payload in builds(game):
            by_sha[payload['sha256']] = game['id']
    for local in installed:
        logical_id = local['id']
        if local.get('origin') == 'local':
            logical_id = by_sha.get(local['sha256'], logical_id)
        local_groups[logical_id].append(local)

    rows = []
    for game_id in approved.keys() | local_groups.keys():
        entry = approved.get(game_id)
        local_group = local_groups.get(game_id, [])
        local = next((item for item in local_group if item['id'] == game_id), None)
        if not local and local_group:
            primary_sha = entry['sha256'] if entry else ''
            local = next((item for item in local_group if item['sha256'] == primary_sha), local_group[0])
        row = {**(local or {}), **(entry or {})}
        release_state, online_asset = collections.download_state(entry, by_url, snapshot.complete) if entry else ('', None)
        lookup_sha = local['sha256'] if local else row['sha256']
        if local and entry:
            payload = next((item for item in builds(entry) if item['sha256'] == lookup_sha), None)
            if lookup_sha != entry['sha256']:
                for key in PAYLOAD_FIELDS:
                    if key in local:
                        row[key] = local[key]
                    else:
                        row.pop(key, None)
            if payload:
                for key in PAYLOAD_FIELDS:
                    if key in payload:
                        row[key] = payload[key]
            row['sha256'] = lookup_sha
            if local.get('technical'):
                row['technical'] = {**row.get('technical', {}), **local['technical']}
        current_asset = by_url.get(row.get('download_url')) if local else online_asset
        if current_asset and current_asset.get('sha256') != lookup_sha:
            current_asset = None
        # Persisted local metadata keeps the last installed file's identity offline.
        if not current_asset and local:
            current_asset = local.get('collection_asset')
        eligible = entry if release_state == 'Available' else None
        needs_update = bool(local and eligible and eligible['sha256'] != lookup_sha)
        row.update(
            id=game_id, _local=local, _installed=bool(local),
            _imported=any(item.get('origin') == 'local' for item in local_group),
            _aliases=tuple({game_id, *(item['id'] for item in local_group)}),
            _remote=eligible, _update=needs_update, _asset=current_asset, _offer_asset=online_asset,
            _status=('Update available' if needs_update else 'Installed') if local else release_state,
            _availability=release_state, _builds=builds(entry) if entry else (),
        )
        rows.append(row)
    return rows


def discovery_rows(snapshot, review):
    by_url = {payload['download_url']: (game, payload)
              for game in snapshot.catalog['games'] for payload in builds(game)}
    review_by_sha = {record.get('sha256'): record for record in review
                     if isinstance(record, dict) and isinstance(record.get('title'), str)}
    reviewed_digests = {payload['sha256']: game for game, payload in by_url.values()}
    rows = []
    for asset in snapshot.assets:
        if asset['sha256'] in RETIRED_DEMOS:
            continue
        approved = by_url.get(asset.get('url'))
        if approved and collections.download_state(approved[1], {asset['url']: asset}, True)[0] == 'Available':
            continue
        record = review_by_sha.get(asset['sha256'], {})
        if record and (record.get('filename'), record.get('size_bytes')) != (asset['name'], asset['size']):
            record = {}
        related = approved[0] if approved else reviewed_digests.get(asset['sha256'], {})
        status = ('File mismatch' if approved else 'Invalid asset' if asset.get('issue') else
                  'Unlisted copy' if related else 'Rights unverified' if record else 'Unreviewed')
        compatibility = record.get('compatibility')
        row = dict(record)
        row.update(
            id=f'asset-{asset["id"]}', title=record.get('title') or related.get('title') or asset['name'],
            creator=record.get('creator') or related.get('creator') or 'Unknown',
            sha256=asset['sha256'], size_bytes=asset['size'], _status=status, _asset=asset,
            compatibility={'status': compatibility, 'notes': record.get('validation', '')} if compatibility else {},
            _local=None, _installed=False, _aliases=(), _remote=None, _update=False, _availability=status,
        )
        rows.append(row)
    return rows


def is_favorite(game, favorites):
    return any(game_id in favorites for game_id in game['_aliases'])


def filtered_rows(rows, query, category, sort_by, favorite_ids=(), *,
                  installed=False, favorites=False, available=False, imports=False, status_label=str):
    terms = query.casefold().split()
    visible = []
    for game in rows:
        if installed and not game['_installed'] or favorites and not is_favorite(game, favorite_ids):
            continue
        if available and (game['_installed'] or not game.get('_remote')):
            continue
        if imports and not game.get('_imported'):
            continue
        tags = categories(game)
        if category and category not in tags:
            continue
        fields = [game.get(key, '') for key in
                  ('title', 'original_title', 'creator', 'year', 'genre', 'series', '_status')]
        fields.extend([*tags, *game.get('alternative_titles', []), *game.get('tags', []),
                       status_label(game.get('_status', ''))])
        haystack = ' '.join(str(field) for field in fields).casefold()
        if all(term in haystack for term in terms):
            visible.append(game)
    fields = {'Title': 'title', 'Developer': 'creator', 'Category': 'category', 'Status': '_status', 'Year': 'year'}
    sort_key = fields[sort_by]

    def order(game):
        value = next(iter(categories(game)), '') if sort_by == 'Category' else game.get(sort_key)
        if sort_by == 'Year':
            return (type(value) is not int, -value if type(value) is int else 0, game['title'].casefold(), game['id'])
        return (not value, str(value or '').casefold(), game['title'].casefold(), game['id'])

    return sorted(visible, key=order)


def thumbnail(game):
    for key in ('_local_thumbnail', 'thumbnail'):
        if isinstance(game.get(key), dict):
            return game[key]
    return next((image for image in game.get('media', []) if image.get('kind') == 'thumbnail'), None)


def artwork(game):
    media = []
    if isinstance(game.get('_local_gameplay'), dict):
        media.append(('Local gameplay', game['_local_gameplay']))
    if isinstance(game.get('screenshot'), dict):
        media.append(('Screenshot', game['screenshot']))
    for image in sorted(game.get('media', []), key=lambda img: img['kind'] != 'gameplay'):
        media.append((image['kind'].capitalize(), image))
    if isinstance(game.get('_local_thumbnail'), dict):
        media.append(('Local thumbnail', game['_local_thumbnail']))
    if isinstance(game.get('thumbnail'), dict):
        media.append(('Thumbnail', game['thumbnail']))
    # A descriptor can be reused deliberately by more than one field.
    unique = {}
    for label, image in media:
        key = (image.get('sha256'), image.get('size_bytes'), image.get('url'), image.get('local'))
        unique.setdefault(key, (label, image))
    return list(unique.values())


def detail_sections(game):
    archive = game.get('preservation', {})
    readers = [
        ('Original developer', game.get('creator')),
        ('Studio', game.get('studio')),
        ('Publisher', game.get('publisher')),
    ]
    readers.extend((credit['role'], credit['name']) for credit in game.get('credits', []))
    readers.extend((label, archive.get(key)) for label, key in (
        ('Proposed by', 'proposed_by'), ('Tested by', 'tested_by'), ('Documented by', 'documented_by'),
    ))
    tech = game.get('technical', {})
    compatibility = game.get('compatibility', {})
    asset = game.get('_asset') or {}
    rights = game.get('rights', {})
    approved = game.get('_remote') if game['_update'] else None
    revision_list = [
        f'{build.get("game_version", "Version unknown")} · {core.asset_filename(build["download_url"])} · {build["sha256"]}'
        for build in game.get('_builds', ())
    ]
    return {
        'Overview': [
            ('Original title', game.get('original_title')), ('Description', game.get('description')),
            ('Alternative titles', ', '.join(game.get('alternative_titles', []))),
            ('Release year', game.get('year')), ('Languages', ', '.join(game.get('languages', []))),
            ('Genre', game.get('genre')), ('Categories', ', '.join(categories(game))),
            ('Tags', ', '.join(game.get('tags', []))), ('Series', game.get('series')),
        ],
        'Credits': readers,
        'Technical': [
            ('SWF version', tech.get('swf_version')),
            ('Stage dimensions', f'{tech["width"]:g} × {tech["height"]:g}' if tech.get('width') and tech.get('height') else ''),
            ('Frame rate', f'{tech["frame_rate"]:g} fps' if 'frame_rate' in tech else ''),
            ('Tested Ruffle version', compatibility.get('ruffle_version')),
            ('Test platform', compatibility.get('platform')),
            ('Compatibility', compatibility.get('status')), ('Test notes', compatibility.get('notes')),
            ('Offline', game.get('offline')), ('External resources', ', '.join(tech.get('external_resources', []))),
        ],
        'Archive': [
            ('Collection', asset.get('tag') or game.get('collection')),
            ('Collection published', asset.get('published_at')), ('Original source', game.get('source_url')),
            ('Archive source', archive.get('archive_url') or game.get('historical_release')),
            ('Added to Flash Archive', archive.get('added_on')), ('Archive notes', archive.get('notes')),
            ('Redistribution', rights.get('status') or game.get('rights_status')),
            ('Permission evidence', rights.get('evidence')),
        ],
        'File': [
            ('File name', asset.get('name') or game.get('filename') or
             (core.asset_filename(game['download_url']) if game.get('download_url') else '')),
            ('File size in bytes', game.get('size_bytes')), ('SHA-256', game.get('sha256')),
            ('GitHub asset ID', asset.get('id') or game.get('asset_id')),
            ('Download source', game.get('download_url')),
            ('Availability', game.get('_availability')), ('Discovery issue', asset.get('issue')),
            ('Installed game version' if game['_installed'] else 'Game version', game.get('game_version')),
            ('Offered game version', approved.get('game_version', 'Unknown') if approved else ''),
            ('Catalog builds', '\n'.join(revision_list)),
        ],
    }
