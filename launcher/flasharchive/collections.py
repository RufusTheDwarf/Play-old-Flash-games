# SPDX-License-Identifier: GPL-3.0-or-later
"""Synchronize public collection assets and the independent approved catalog."""

from dataclasses import dataclass, field
import logging
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit

from jsonschema import ValidationError
from packaging.version import Version

from . import core, releases
from .catalog_rules import COLLECTION_TAG, collection_location

LOG = logging.getLogger(__name__)
API = f'https://api.github.com/repos/{core.REPO}/releases'
SNAPSHOT_FORMAT = 1


class RateLimited(OSError):
    """Keep the previous catalog and defer requests after a quota response."""

    def __init__(self, retry_after=None, reset=None):
        def number(value):
            return int(value) if isinstance(value, str) and value.isascii() and value.isdecimal() and len(value) <= 12 else 0

        self.delay = max(3600, number(retry_after), number(reset) - int(time.time()) + 1)
        super().__init__('GitHub request limit reached. Refresh deferred.')


@dataclass
class LibrarySnapshot:
    catalog: dict
    assets: list[dict] = field(default_factory=list)
    pages: dict = field(default_factory=dict)
    complete: bool = False
    review: list[dict] = field(default_factory=list)


def conditional_json(url, old_pages, pages, cancel=None):
    core.check_cancel(cancel)
    cached = old_pages.get(url, {})
    etag = cached.get('etag') if isinstance(cached, dict) else None
    headers = {}
    if isinstance(etag, str) and '\r' not in etag and '\n' not in etag and 'body' in cached:
        headers['If-None-Match'] = etag
    expected_host = {urlsplit(url).hostname}
    for attempt in range(2):
        try:
            with core.request(url, expected_host, extra_headers=headers) as response:
                core.checked_url(response.geturl(), expected_host)
                body = core.read_json_response(response)
                pages[url] = {'etag': response.headers.get('ETag'), 'body': body}
                return body
        except HTTPError as exc:
            code = exc.code
            retry_after = exc.headers.get('Retry-After') if exc.headers else None
            remaining = exc.headers.get('X-RateLimit-Remaining') if exc.headers else None
            reset = exc.headers.get('X-RateLimit-Reset') if exc.headers else None
            exc.close()
            if code == 304 and headers:
                pages[url] = cached
                return cached['body']
            if code == 429 or code == 403 and (retry_after or remaining == '0'):
                raise RateLimited(retry_after, reset) from exc
            if attempt or not 500 <= code <= 599 or retry_after:
                raise OSError(f'GitHub returned HTTP {code}. The cached library is available.') from exc
            if cancel:
                cancel.wait(0.5)
                core.check_cancel(cancel)
            else:
                time.sleep(0.5)


def asset_record(api_asset, release):
    name = api_asset.get('name')
    if not isinstance(name, str):
        raise ValueError('GitHub collection returned a file with no name')
    if not name.lower().endswith('.swf'):
        return None
    state = api_asset.get('state')
    if not isinstance(state, str):
        raise ValueError('GitHub SWF returned no upload state')
    if state != 'uploaded':
        return None
    tag = release['tag_name']
    asset_id = api_asset.get('id')
    if type(asset_id) is not int or asset_id <= 0:
        raise ValueError('GitHub collection returned an invalid asset ID')
    size = api_asset.get('size')
    digest = api_asset.get('digest')
    url = api_asset.get('browser_download_url')
    sha = digest[7:] if isinstance(digest, str) and digest.startswith('sha256:') else ''
    sha = sha if core.SHA.fullmatch(sha) else ''
    try:
        if collection_location(url) != (tag, name):
            raise ValueError('Wrong collection or filename')
    except ValueError:
        url = None
    reasons = []
    if not url:
        reasons.append('Invalid asset URL')
    if type(size) is not int or not 0 < size <= core.MAX_GAME:
        reasons.append('Invalid size')
        size = None
    if not sha:
        reasons.append('Missing or invalid SHA-256')
    published_at = release.get('published_at')
    return {
        'id': asset_id, 'name': name, 'tag': tag, 'size': size, 'sha256': sha, 'url': url,
        'published_at': published_at if isinstance(published_at, str) else '',
        'issue': ' / '.join(reasons),
    }


def discover(fetch=None):
    """Index all uploaded SWFs in stable catalog releases; software tags are ignored."""
    known_tags = set()
    known_releases = set()
    known_ids = set()
    known_urls = set()
    index = []
    for page in releases.release_pages(core.REPO, fetch=fetch, complete=True):
        for release in page:
            tag = release.get('tag_name')
            release_id = release.get('id')
            if not isinstance(tag, str) or type(release_id) is not int or release_id <= 0:
                raise ValueError('GitHub release returned an invalid tag or ID')
            if release_id in known_releases:
                raise ValueError('Repeated GitHub release ID during pagination')
            known_releases.add(release_id)
            if not COLLECTION_TAG.fullmatch(tag):
                continue
            if any(type(release.get(flag)) is not bool for flag in ('draft', 'prerelease')):
                raise ValueError('GitHub collection returned invalid publication flags')
            # Preview software settings never authorize preview game collections.
            if release['draft'] or release['prerelease']:
                continue
            if tag in known_tags:
                raise ValueError('Repeated GitHub collection tag')
            known_tags.add(tag)
            endpoint = f'{API}/{release_id}/assets'
            for asset_page in releases.paged_json(endpoint, fetch=fetch, complete=True):
                for raw in asset_page:
                    asset = asset_record(raw, release)
                    if asset is None:
                        continue
                    if asset['id'] in known_ids:
                        raise ValueError('Repeated GitHub asset ID during pagination')
                    known_ids.add(asset['id'])
                    if asset['url']:
                        if asset['url'] in known_urls:
                            raise ValueError('Repeated GitHub asset URL during pagination')
                        known_urls.add(asset['url'])
                    index.append(asset)
    return index


def snapshot_path():
    return core.DATA / 'catalog' / 'library.json'


def cached_snapshot() -> LibrarySnapshot:
    data = core.read_json(snapshot_path(), None)
    if isinstance(data, dict) and data.get('format') == SNAPSHOT_FORMAT:
        try:
            catalog = core.validate_catalog(data['catalog'])
            assets = data['assets']
            pages = data['pages']
            if not isinstance(pages, dict) or not isinstance(assets, list) or not all(
                isinstance(asset, dict) and type(asset.get('id')) is int
                and isinstance(asset.get('tag'), str) and isinstance(asset.get('name'), str)
                and isinstance(asset.get('sha256'), str)
                and 'size' in asset and (asset['size'] is None or type(asset['size']) is int)
                and (asset.get('url') is None or isinstance(asset['url'], str))
                for asset in assets
            ):
                raise ValueError('Invalid discovery snapshot')
            return LibrarySnapshot(catalog, assets, pages, complete=True, review=validate_review(data.get('review', [])))
        except (KeyError, ValueError, ValidationError):
            LOG.warning('Ignoring invalid library snapshot')
    return LibrarySnapshot(core.cached_catalog())


def synchronize(cancel=None) -> LibrarySnapshot:
    previous = cached_snapshot()
    pages = {}

    def fetch(url):
        return conditional_json(url, previous.pages, pages, cancel)

    catalog = core.validate_catalog(fetch(core.CATALOG_URL))
    if Version(catalog['catalog_version']) < Version(previous.catalog['catalog_version']):
        raise ValueError('Catalog version is older than the cached version')
    review_data = fetch(core.REVIEW_URL)
    if not isinstance(review_data, dict) or 'games' not in review_data:
        raise ValueError('Invalid remote review queue')
    review = validate_review(review_data['games'])
    assets = discover(fetch)
    core.check_cancel(cancel)
    current = LibrarySnapshot(catalog, assets, pages, complete=True, review=review)
    if current != previous:
        core.atomic_json(snapshot_path(), {
            'format': SNAPSHOT_FORMAT,
            'catalog': catalog,
            'assets': assets,
            'pages': pages,
            'review': review,
        })
    return current


def download_state(payload, by_url, complete):
    """The approved catalog and published asset must agree on the exact file."""
    if payload['distribution'] == 'authorized_external':
        return 'Available', None
    asset = by_url.get(payload['download_url'])
    if not complete:
        return 'Awaiting verification', None
    if not asset:
        return 'Unavailable', None
    tag, name = collection_location(payload['download_url'])
    if (asset.get('issue') or asset.get('url') != payload['download_url']
            or type(asset.get('id')) is not int or asset['id'] <= 0
            or asset.get('tag') != tag or asset.get('name') != name
            or asset.get('size') != payload['size_bytes']
            or asset.get('sha256') != payload['sha256']
            or ('asset_id' in payload and payload['asset_id'] != asset['id'])):
        return 'File mismatch', asset
    return 'Available', asset


def validate_review(records):
    if not isinstance(records, list) or not all(
        isinstance(record, dict) and isinstance(record.get('title'), str)
        and core.SHA.fullmatch(str(record.get('sha256', '')))
        and record.get('download_enabled') is False
        for record in records
    ):
        raise ValueError('Invalid descriptive review records')
    return records


def review_records():
    return cached_snapshot().review
