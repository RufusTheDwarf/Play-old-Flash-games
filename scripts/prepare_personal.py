#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare a private, portable library. Nothing is uploaded or added to Git."""
import argparse
from collections import defaultdict
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import unicodedata
import zipfile

from jsonschema import ValidationError

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from launcher.flasharchive import artwork, artwork_pack, core, personal, storage
from scripts import personal_swf, prepare_collection

SUPPORT_DIRS = {'levels', 'stages', 'tracks', 'worlds', 'gamedata', 'data', 'assets', 'mountains',
                'xml_stages', 'areas', 'towers', 'api', 'sounds', 'images', 'resources', 'audio'}
RETIRED = {'orbit-scout', 'summit-sums', 'neon-circuit', 'ember-depths', 'static-defense',
           'vector-drift', 'signal-lost', 'orbital-siege'}


def read(path, default):
    return json.loads(path.read_text('utf-8-sig')) if path.exists() else default


def slug(name):
    plain = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode().lower()
    key = re.sub('[^a-z0-9]+', '-', plain)[:44].strip('-') or 'movie'
    return key if core.safe_filename(key) else 'movie-' + key


def inventory(folder):
    rows = read(folder / 'inventory.json', {}).get('games', [])
    table = folder / 'inventory.csv'
    if not rows and table.exists():
        with table.open(encoding='utf-8-sig', newline='') as stream:
            dialect = csv.Sniffer().sniff(stream.readline(), ';,')
            stream.seek(0)
            rows = list(csv.DictReader(stream, dialect=dialect))
    return {item['sha256']: item for item in rows if item.get('sha256')}


def walk(folder):
    def fail(error):
        raise error
    for root, dirs, files in os.walk(folder, onerror=fail):
        dirs[:] = sorted(d for d in dirs if not (Path(root) / d).is_symlink()
                         and not (Path(root) / d).is_junction() and d != '.git')
        for name in sorted(files):
            path = Path(root) / name
            if not path.is_symlink():
                yield path


def sources(inputs, output):
    for source in inputs:
        source = source.resolve(strict=True)
        if output.is_relative_to(source) or source.is_relative_to(output):
            raise ValueError('Keep input and output folders separate')
        if source.is_file():
            if source.suffix.lower() != '.swf':
                raise ValueError('Expected a SWF or a directory')
            yield source, source.name, {}, []
            continue
        index = inventory(source)
        paths = [p for p in walk(source) if p.suffix.lower() in personal.SUPPORT]
        movies = [p for p in paths if p.suffix.lower() == '.swf']
        parents = {p.parent for p in movies}
        resources = defaultdict(list)
        for item in paths:
            if item.suffix.lower() != '.swf' and item.parent in parents:
                resources[item.parent].append(item)
            for parent in reversed(item.parents[1:]):
                if parent in parents and item.relative_to(parent).parts[0].lower() in SUPPORT_DIRS:
                    resources[parent].append(item)
                    break
        for path in movies:
            parts = path.relative_to(source).parts
            owner = next((parent for parent in reversed(path.parents) if parent in parents
                          and parent != path.parent
                          and path.relative_to(parent).parts[0].lower() in SUPPORT_DIRS), None)
            if owner:
                related = None
            else:
                related = resources[path.parent]
            yield path, '/'.join((source.name, *parts)), index, related


def put(path, data, dry):
    """Publish complete files only and leave unrelated files untouched."""
    storage.check_length(path)
    if dry or (path.is_file() and path.read_bytes() == data):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with storage.movie_file(path.parent) as tmp:
        tmp.write_bytes(data)
        os.replace(tmp, path)


def worksheet(items):
    columns = ('id', 'title', 'identification', 'creator', 'year', 'category', 'series', 'filename',
               'size_bytes', 'sha256', 'compression', 'swf_version', 'width', 'height', 'frame_rate',
               'frames', 'resources', 'compatibility', 'offline', 'thumbnail', 'source')
    table = io.StringIO(newline='')
    writer = csv.writer(table, delimiter=';')
    writer.writerow(columns)
    for game in items:
        row = dict(game, **game['technical'], resources=len(game['support']),
                   compatibility=game['compatibility']['status'],
                   thumbnail=(game.get('thumbnail') or {}).get('path', ''))
        values = [str(row.get(k, '')) for k in columns]
        writer.writerow(["'" + v if v.lstrip().startswith(('=', '+', '-', '@')) else v for v in values])
    return table.getvalue().encode('utf-8-sig')


def load_pack(path):
    images = {}
    if path:
        with zipfile.ZipFile(path) as archive:
            artwork_pack.members(archive)
            manifest = json.loads(archive.read(artwork_pack.MANIFEST))
            for row in manifest['games']:
                artwork_pack.validate_game(row)
                if row.get('visual_review') != 'reviewed':
                    continue
                for sha in row['swf_sha256']:
                    if sha in images:
                        raise ValueError('Conflicting artwork associations')
                    images[sha] = row
    return images


def media(root, game, pack, row, dry):
    for role in artwork_pack.ROLES:
        folder = root / 'artwork' / game['id']
        files = [folder / (role + ext) for ext in ('.png', '.jpg', '.jpeg')]
        path = next((p for p in files if p.is_file()), None)
        image = row.get('images', {}).get(role)
        if path:
            storage.check_tree(root, path)
            data = path.read_bytes()
        elif image:
            with zipfile.ZipFile(pack) as archive:
                data = archive.read(image['path'])
            if len(data) != image['size_bytes'] or hashlib.sha256(data).hexdigest() != image['sha256']:
                raise ValueError('Artwork pack checksum mismatch')
            path = folder / Path(image['path']).name
        else:
            continue
        artwork.validate_bytes(data, path.name)
        sha = hashlib.sha256(data).hexdigest()
        previous = game.get('thumbnail') if role == 'thumbnail' else next(iter(game['media']), None)
        known = next((i for i in (image, previous) if i and i['sha256'] == sha), {})
        source = known.get('source', 'Personal artwork')
        item = dict(path=path.relative_to(root).as_posix(), size_bytes=len(data), sha256=sha,
                    source=source, kind=role, reuse_rights='unverified')
        if role == 'thumbnail':
            game[role] = item
        else:
            game['media'] = [item]
        put(path, data, dry)


def candidates(games, approvals):
    """Produce only local batch records. The public pipeline verifies release URLs later."""
    for game in games:
        review = approvals.get(game['sha256'])
        if (not review or game['support'] or game['creator'] == 'Unknown'
                or game.get('identification') == 'provisional' or not review.get('source_url')):
            continue
        images = {}
        for image in [game.get('thumbnail'), *game['media']]:
            if image:
                evidence = review.get('image_evidence', {}).get(image['sha256'], '')
                images[image['kind']] = dict(image, rights_evidence=evidence)
        row = dict(id=game['id'], file=game['file'], title=game['title'], developer=game['creator'],
                   size_bytes=game['size_bytes'], swf_sha256=[game['sha256']], images=images,
                   details={k: game[k] for k in artwork_pack.DETAIL_FIELDS if k in game},
                   compatibility=game['compatibility'], offline=game['offline'],
                   source_url=review['source_url'], rights=review.get('rights', {}),
                   reuse_rights=review.get('reuse_rights'))
        if (not prepare_collection.reviewed(row) and row['compatibility'].get('platform')
                and row['compatibility'].get('ruffle_version') and row['compatibility'].get('notes')):
            core.checked_url(row['source_url'], None)
            yield row


def prepare(inputs, root, dry=False, pack=None):
    root = root.resolve()
    def output(name):
        return personal.location(root, name)

    def write(name, value):
        data = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
        if name == 'manifest.json' and len(data) > personal.MAX_INDEX:
            raise ValueError('Personal manifest exceeds the launcher limit')
        put(output(name), data, dry)

    existing = read(output('manifest.json'), dict(personal_version=1, count=0, games=[]))
    games = {g['content_sha256']: g for g in personal.validate(existing)}
    ids = {g['id'] for g in games.values()}
    edits = read(output('metadata/edits.json'), {})
    approvals = read(output('metadata/approvals.json'), {})
    reviews = read(ROOT / 'catalog/review-queue.json', {})['games']
    reviewed = {r['sha256']: r for r in reviews}
    artwork_rows = load_pack(pack)
    files = read(output('reports/files.json'), {})
    cache = {row['sha256']: row['scan'] for row in files.values()}
    seen = set()
    origins = {record['sha256']: name for name, record in files.items() if record.get('status') == 'game'}
    for path, name, index, related in sources(inputs, root):
        sha = core.digest(path)
        scan = cache.get(sha) or personal_swf.inspect(path)
        if scan['sha256'] != sha:
            raise ValueError('File changed during scan')
        cache[sha] = scan
        info = index.get(sha, {})
        edit = edits.get(sha, {})
        row = artwork_rows.get(sha, {})
        title = edit.get('title') or row.get('title') or info.get('title') or path.stem[:160]
        key = slug(edit.get('id') or title)
        record = files[name] = dict(sha256=sha, scan=scan, title=title)
        reason = scan.get('invalid') or scan.get('unsupported') or edit.get('exclude')
        if reason:
            if edit.get('exclude') and scan.get('content_sha256') in games:
                prior = games[scan['content_sha256']]
                if prior['sha256'] == sha:
                    del games[scan['content_sha256']]
            record.update(status='invalid' if 'invalid' in scan else 'excluded', reason=reason)
            continue
        if related is None:
            record.update(status='resource', reason='Part of a parent game, preserve its relative path')
            continue
        if key in RETIRED or slug(path.stem) in RETIRED or slug(title) in RETIRED:
            record.update(status='excluded', reason='Retired demo')
            continue
        if 'flashpoint archive/flashpoint/legacy/vendor/' in name.lower():
            record.update(status='excluded', reason='Flashpoint vendor component')
            continue
        clues = scan['clues']
        # These ActionScript namespaces resemble filenames. Keep the raw clues in the audit.
        resources = [s for s in clues['resources'] if s != 'flash.xml'
                     and not (s.startswith(('com.', '__packages.')) and s.endswith('.json'))]
        if (scan['size_bytes'] < 65536 and 'preloadermain' in clues['calls']
                and any(s.endswith('.swf') for s in resources) and not edit.get('include')):
            record.update(status='excluded', reason='External preloader, check referenced SWF')
            continue
        fingerprint = scan['content_sha256']
        old = games.get(fingerprint)
        if old and (fingerprint in seen or old['sha256'] != sha or origins.get(sha, name) != name):
            record.update(status='duplicate', game_id=old['id'],
                          reason='Same binary' if old['sha256'] == sha else 'Same decoded movie and version')
            continue
        seen.add(fingerprint)
        if old:
            key = old['id']
        elif key in ids:
            key += '-' + fingerprint[:12]
        ids.add(key)
        game = dict(old or {})
        filename = game.get('filename', path.name)
        if not core.safe_filename(filename):
            raise ValueError(f'Unsafe movie filename for {key}')
        if not old:
            game.update(id=key, title=title, creator='Unknown', media=[], offline='unknown',
                        compatibility={'status': 'unknown'}, identification='provisional',
                        source=info.get('source', name), rights={'status': 'unverified'})
        game.update(filename=filename, file=f'games/{key}/{filename}', sha256=sha,
                    content_sha256=fingerprint, size_bytes=scan['size_bytes'], technical=dict(scan['technical']),
                    compression=scan['signature'], frames=scan['frames'])
        if row:
            game.update({k: v for k, v in row['details'].items() if v}, creator=row['developer'] or 'Unknown',
                        identification='reviewed SHA-256', flashpoint_id=row['flashpoint_id'])
            if len(game.get('description', '')) > 1200:
                game['description'] = game['description'][:1199].rsplit(' ', 1)[0] + '…'
        if info:
            game.update({k: info[k] for k in personal.FIELDS if info.get(k) and k != 'technical'})
            if isinstance(game.get('year'), str):
                game['year'] = int(game['year'])
        if ref := reviewed.get(sha):
            game.update({k: ref[k] for k in ('title', 'creator', 'year', 'category', 'offline') if k in ref},
                        identification='review record SHA-256',
                        compatibility={'status': ref['compatibility'], 'notes': ref.get('validation', '')})
        game.update({k: edit[k] for k in (*personal.FIELDS, 'compatibility', 'source', 'identification',
                                          'title_id', 'evidence', 'flashpoint_id') if k in edit and k != 'technical'})
        for field in ('year', 'category', 'description', 'series', 'studio', 'flashpoint_id'):
            if game.get(field) is None:
                game.pop(field, None)
        record.update(status='game', game_id=key, title=game['title'])
        support = []
        for asset in related:
            rel = asset.relative_to(path.parent).as_posix()
            if asset.parent == path.parent and rel.lower() not in resources:
                continue
            if asset.name.lower().startswith('read if ') or asset.name.lower().endswith(('_files.xml', '_meta.xml')):
                continue
            size = asset.stat().st_size
            if not 0 < size <= core.MAX_GAME:
                raise ValueError(f'Invalid resource size for {rel}')
            h = core.digest(asset)
            if asset.suffix.lower() == '.swf':
                if h not in cache:
                    cache[h] = personal_swf.inspect(asset)
                check = cache[h]
                if 'invalid' in check or 'unsupported' in check:
                    continue
            support.append(dict(path=rel, sha256=h, size_bytes=size))
            put(output(f'games/{key}/{rel}'), personal.read_verified(asset, support[-1]), dry)
        if old and old['support'] and not support:
            support = old['support']
        game['support'] = support
        if resources or support:
            paths = [i['path'] for i in support] + resources
            game['technical']['external_resources'] = list(dict.fromkeys(p for p in paths if len(p) <= 250))[:24]
        game['dependencies'] = dict(bundled=len(support), references=resources,
                                    review=edit.get('dependencies', 'Unknown. Static strings can include optional services.'))
        put(output(game['file']), personal.read_verified(path, game), dry)
        media(root, game, pack, row, dry)
        for picture in [game.get('thumbnail'), *game['media']]:
            if picture and picture['kind'] in edit.get('artwork_sources', {}):
                picture['source'] = edit['artwork_sources'][picture['kind']]
        games[fingerprint] = game

    items = sorted(games.values(), key=lambda g: g['id'])
    manifest = dict(personal_version=1, count=len(items), games=items)
    personal.validate(manifest)
    batch = list(candidates(items, approvals))
    identified = [g for g in items if g['identification'] != 'provisional']
    summary = dict(swf=len(files), movies=len(items), titles=len({g.get('title_id', g['id']) for g in items}),
                   identified_builds=len(identified),
                   identified_titles=len({g.get('title_id', g['id']) for g in identified}),
                   invalid=sum(r['status'] == 'invalid' for r in files.values()),
                   duplicates=sum(r['status'] == 'duplicate' for r in files.values()),
                   with_support=sum(bool(g['support']) for g in items),
                   thumbnails=sum(bool(g.get('thumbnail')) for g in items),
                   gameplay=sum(bool(g['media']) for g in items), candidates=len(batch))
    for game in items:
        key = game['id']
        probe = read(output(f'reports/ruffle/{key}.json'), {})
        if probe.get('sha256') != game['sha256']:
            probe = {}
        report = dict(game=game, probe=probe, notes='Only recorded play sessions establish gameplay.')
        write(f'reports/games/{key}.json', report)
    summary['valid_resource_swfs'] = sum(row['status'] == 'resource' for row in files.values())
    summary['excluded'] = sum(row['status'] == 'excluded' for row in files.values())
    summary['playable'] = sum(g['compatibility']['status'] == 'playable' for g in items)
    summary['partial'] = sum(g['compatibility']['status'] == 'partial' for g in items)
    summary['unknown'] = sum(g['compatibility']['status'] == 'unknown' for g in items)
    put(output('reports/collection.csv'), worksheet(items), dry)
    write('reports/files.json', files)
    write('reports/excluded.json', {k: v for k, v in files.items() if v['status'] != 'game'})
    write('reports/summary.json', summary)
    write('candidates.json', dict(schema_version=1, games=batch))
    if not output('metadata/edits.json').exists():
        write('metadata/edits.json', {})
    if not dry:
        for folder in ('games', 'artwork'):
            output(folder).mkdir(exist_ok=True)
    if not output('README.md').exists():
        put(output('README.md'), (ROOT / 'docs/PERSONAL_LIBRARY.md').read_bytes(), dry)
    write('manifest.json', manifest)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sources', nargs='+', type=Path)
    parser.add_argument('--output', type=Path, default=ROOT / 'personal-library')
    parser.add_argument('--artwork-pack', type=Path)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        print(json.dumps(prepare(args.sources, args.output, args.dry_run, args.artwork_pack), indent=2))
    except (OSError, TypeError, ValueError, KeyError, ValidationError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
