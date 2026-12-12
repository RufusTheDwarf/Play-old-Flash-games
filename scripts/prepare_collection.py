# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare multiple reviewed games, then verify a published collection. Never uploads."""
import argparse
import csv
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from scripts import prepare_artwork, prepare_game
from launcher.flasharchive import core, releases
from launcher.flasharchive.catalog_rules import COLLECTION_TAG
from launcher.flasharchive.collections import API
from launcher.flasharchive.swf import validate_movie
from launcher.flasharchive.storage import staging_directory


def read(path):
    return json.loads(path.read_text('utf-8'))


def reviewed(row):
    if (row.get('rights', {}).get('status') != 'authorized'
            or not row['rights'].get('evidence', '').strip()):
        return 'SWF permission or evidence missing'
    if (row.get('reuse_rights') != 'authorized' or set(row.get('images', {})) != {'thumbnail', 'gameplay'}
            or any(not img.get('rights_evidence', '').strip() for img in row['images'].values())):
        return 'Image permission, evidence or role missing'
    if len(row.get('swf_sha256', [])) != 1 or not row.get('file'):
        return 'One reviewed SWF revision is required'
    if row.get('compatibility', {}).get('status') not in ('playable', 'partial'):
        return 'Ruffle test missing'
    return None


def local_file(root, name):
    path = (root / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f'Expected a file within the batch folder: {name}')
    return path


def prepare_row(row, tag, root, assets):
    game_id = row['id']
    if not core.ID.fullmatch(game_id) or len(game_id) > 100 or not core.safe_filename(game_id):
        raise ValueError('Invalid game ID')
    source = local_file(root, row['file'])
    if source.suffix.lower() != '.swf':
        raise ValueError('Expected a SWF')
    core.swf_check(source)
    name = game_id + '.swf'
    target = assets / name
    shutil.copyfile(source, target)
    sha = core.digest(target)
    if [sha] != row['swf_sha256'] or target.stat().st_size != row.get('size_bytes', target.stat().st_size):
        raise ValueError(f'Reviewed SWF changed: {game_id}')
    entry = dict(id=game_id, title=row['title'], creator=row['developer'],
                 distribution='github_release', download_url=prepare_game.asset_url(tag, name),
                 size_bytes=target.stat().st_size, sha256=sha, technical=validate_movie(target),
                 rights=row['rights'], compatibility=row['compatibility'], offline=row.get('offline', 'unknown'),
                 source_url=row['source_url'])
    prepare_game.add_optional(entry, {key: row[key] for key in (
        'original_title', 'game_version', 'preservation', 'credits') if row.get(key)})
    prepare_game.add_optional(entry, {key: row['details'][key] for key in (
        'category', 'year', 'publisher', 'description', 'tags') if row.get('details', {}).get(key)})
    for kind, image in row['images'].items():
        path = local_file(root, image['path'])
        ext = path.suffix.lower()
        if ext not in ('.png', '.jpg', '.jpeg') or not core.SHA.fullmatch(image.get('sha256', '')):
            raise ValueError('Missing image checksum or unsupported format')
        name = f'{game_id}-{kind}{ext}'
        data = prepare_artwork.reviewed_image(path, name, image)
        (assets / name).write_bytes(data)
        item = dict(url=prepare_game.asset_url(tag, name), sha256=image['sha256'],
                    size_bytes=len(data), rights_evidence=image['rights_evidence'])
        if kind == 'thumbnail':
            entry[kind] = item
        else:
            if item['sha256'] == row['images']['thumbnail']['sha256']:
                raise ValueError('Use a separate gameplay image')
            entry['media'] = [dict(kind='gameplay', **item)]
    return entry


def candidate(entries, root=ROOT):
    data = read(root / 'catalog/games.json')
    for entry in entries:
        prepare_game.merge_entry(data, entry)
    prepare_game.finish_manifest(data, read(root / 'catalog/games.schema.json'))
    return data


COLUMNS = (
    'id', 'file', 'sha256', 'title', 'original_title', 'developer', 'publisher', 'year',
    'category', 'description', 'game_version', 'source_url', 'proposed_by', 'tested_by',
    'documented_by', 'compatibility', 'ruffle_version', 'platform', 'notes', 'offline',
    'swf_status', 'swf_evidence', 'image_status', 'thumbnail', 'thumbnail_sha256',
    'thumbnail_evidence', 'gameplay', 'gameplay_sha256', 'gameplay_evidence',
)


def worksheet(path):
    with path.open('x', encoding='utf-8-sig', newline='') as stream:
        csv.writer(stream, delimiter=';').writerow(COLUMNS)


def read_batch(path):
    if path.suffix.lower() != '.csv':
        return read(path)
    games = []
    with path.open(encoding='utf-8-sig', newline='') as stream:
        reader = csv.DictReader(stream, delimiter=';')
        if reader.fieldnames != list(COLUMNS):
            raise ValueError('Use the worksheet column headers')
        for fields in reader:
            if None in fields or None in fields.values():
                raise ValueError(f'Invalid CSV row {reader.line_num}')
            row = {key: value.strip() for key, value in fields.items()}
            details = {key: row[key] for key in ('publisher', 'category', 'description')}
            if row['year']:
                details['year'] = int(row['year'])
            images = {role: dict(path=row[role], sha256=row[role + '_sha256'],
                                 rights_evidence=row[role + '_evidence'])
                      for role in ('thumbnail', 'gameplay') if row[role]}
            game = {key: row[key] for key in ('id', 'file', 'title', 'original_title', 'developer',
                                              'game_version', 'source_url')}
            game.update(swf_sha256=[row['sha256']] if row['sha256'] else [],
                        details=details, images=images, reuse_rights=row['image_status'],
                        rights=dict(status=row['swf_status'], evidence=row['swf_evidence']),
                        compatibility=dict(status=row['compatibility'], ruffle_version=row['ruffle_version'],
                                           platform=row['platform'], notes=row['notes']),
                        offline=row['offline'] or 'unknown',
                        preservation={key: row[key] for key in ('proposed_by', 'tested_by', 'documented_by')
                                      if row[key]})
            games.append(game)
    return dict(schema_version=1, games=games)


def stage(batch, tag, output, *, demo=False):
    data = read_batch(batch)
    if not COLLECTION_TAG.fullmatch(tag) or data.get('schema_version') != 1:
        raise ValueError('Expected a stable catalog tag and version 1 batch')
    if output.exists():
        raise FileExistsError('Choose a new staging folder')
    output.parent.mkdir(parents=True, exist_ok=True)
    approved, pending, ids = [], [], set()
    with staging_directory(output.parent) as work:
        result = work / 'result'
        assets = result / 'assets'
        assets.mkdir(parents=True)
        for row in data['games']:
            if row['id'] in ids:
                raise ValueError('Duplicate game ID in batch')
            ids.add(row['id'])
            if reason := reviewed(row):
                pending.append(dict(id=row['id'], reason=reason))
                continue
            approved.append(prepare_row(row, tag, batch.resolve().parent, assets))
        if demo:
            if {g['id'] for g in approved} != {'orbit-scout', 'summit-sums'}:
                raise ValueError('Expected the two original demos')
            shutil.copyfile(ROOT / 'scripts/build_demo.py', assets / 'build_demo.py')
            shutil.copyfile(ROOT / 'LICENSE', assets / 'LICENSE.txt')
        if approved:
            core.atomic_json(result / 'preview.json', candidate(approved))
        files = {p.name: dict(size=p.stat().st_size, sha256=core.digest(p)) for p in sorted(assets.iterdir())}
        if len(files) > 1000:
            raise ValueError('Split this batch into smaller collections')
        core.atomic_json(result / 'plan.json', dict(tag=tag, games=approved, files=files))
        core.atomic_json(result / 'pending.json', pending)
        result.rename(output)
    return len(approved), len(pending)


def verify(folder):
    """Confirm all bytes and IDs through public endpoints before producing a manifest."""
    plan = read(folder / 'plan.json')
    tag = plan['tag']
    if not COLLECTION_TAG.fullmatch(tag) or not plan['games']:
        raise ValueError('No approved collection')
    release = core.get_json(f'{API}/tags/{tag}')
    if (release.get('tag_name') != tag or release.get('draft') is not False
            or release.get('prerelease') is not False or type(release.get('id')) is not int):
        raise ValueError('A public stable release with the planned tag is required')
    index, ids = {}, set()
    for page in releases.paged_json(f"{API}/{release['id']}/assets", complete=True):
        for asset in page:
            name, asset_id = asset['name'], asset['id']
            if (not core.safe_filename(name) or name not in plan['files'] or name in index
                    or type(asset_id) is not int or asset_id <= 0 or asset_id in ids
                    or asset.get('state') != 'uploaded'
                    or asset.get('browser_download_url') != prepare_game.asset_url(tag, name)
                    or asset.get('digest') != 'sha256:' + plan['files'][name]['sha256']
                    or asset.get('size') != plan['files'][name]['size']):
                raise ValueError(f'Unexpected or mismatched release asset: {name}')
            index[name] = asset
            ids.add(asset_id)
    if index.keys() != plan['files'].keys():
        raise ValueError('Incomplete release')
    with tempfile.TemporaryDirectory() as tmp:
        for name, asset in index.items():
            core.download(asset['browser_download_url'], Path(tmp) / name, plan['files'][name]['sha256'],
                          asset['size'], core.MAX_GAME)
    for game in plan['games']:
        for item, key in ((game, 'download_url'), (game['thumbnail'], 'url'), (game['media'][0], 'url')):
            name = core.asset_filename(item[key])
            if (index[name]['browser_download_url'] != item[key] or
                    plan['files'][name] != dict(size=item['size_bytes'], sha256=item['sha256'])):
                raise ValueError('Plan no longer matches the staged game')
        game['asset_id'] = index[core.asset_filename(game['download_url'])]['id']
    if core.get_json(core.CATALOG_URL) != read(ROOT / 'catalog/games.json'):
        raise ValueError('Local catalog differs from main. Reconcile it before merging.')
    core.atomic_json(folder / 'games.json', candidate(plan['games']))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    subs = parser.add_subparsers(dest='command', required=True)
    subs.add_parser('worksheet').add_argument('csv', type=Path)
    build = subs.add_parser('stage')
    build.add_argument('batch', type=Path)
    build.add_argument('tag')
    build.add_argument('folder', type=Path)
    build.add_argument('--demo', action='store_true', help='Include the original demo source and license')
    check = subs.add_parser('verify')
    check.add_argument('folder', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'worksheet':
            worksheet(args.csv)
        elif args.command == 'stage':
            ready, pending = stage(args.batch, args.tag, args.folder, demo=args.demo)
            print(f'{ready} ready, {pending} pending. Nothing uploaded.')
        else:
            verify(args.folder)
            print('Verified candidate:', args.folder / 'games.json')
    except (OSError, KeyError, ValueError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
