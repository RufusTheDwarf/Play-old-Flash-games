# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from flasharchive.storage import staging_directory
from flasharchive import collections, core, library_view, releases
from flasharchive.swf import inspect_swf, validate_movie

ORIGINAL_SWF = bytes.fromhex('465753061200000008000001010040000000')
SHA = hashlib.sha256(ORIGINAL_SWF).hexdigest()
TAG = 'catalog-0.1.0'
ROOT = f'https://github.com/{core.REPO}/releases/download/'


def asset(asset_id=11, name='original.swf', tag=TAG, sha=SHA):
    return {'id': asset_id, 'name': name, 'browser_download_url': f'{ROOT}{tag}/{name}',
            'digest': 'sha256:' + sha, 'size': len(ORIGINAL_SWF), 'state': 'uploaded'}


def approved(tag=TAG, sha=SHA, name='original.swf'):
    return {'id': 'studio-game', 'title': 'Original Game', 'creator': 'Archive Studio',
            'source_url': 'https://example.com/game', 'distribution': 'github_release',
            'download_url': f'{ROOT}{tag}/{name}', 'sha256': sha, 'size_bytes': len(ORIGINAL_SWF),
            'rights': {'status': 'authorized', 'evidence': 'Original test fixture'},
            'compatibility': {'status': 'playable', 'ruffle_version': 'test', 'platform': 'test', 'notes': ''}}


def release(tag, release_id, **flags):
    return {'id': release_id, 'tag_name': tag, 'draft': False, 'prerelease': False,
            'published_at': '2026-12-11T10:00:14Z', **flags}


class HTTPReply(io.BytesIO):
    def __init__(self, url, content=None, etag='"snapshot"', *, raw=None):
        super().__init__(raw if raw is not None else json.dumps(content).encode())
        self.url = url
        self.headers = {'ETag': etag}

    def geturl(self):
        return self.url


class CollectionTests(unittest.TestCase):
    def setUp(self):
        profile = self.enterContext(staging_directory(Path(tempfile.gettempdir())))
        patch_data = patch.object(core, 'DATA', profile)
        patch_data.start()
        self.addCleanup(patch_data.stop)
        # Keep fixture versions independent of the latest bundled fallback.
        core.atomic_json(profile / 'catalog/games.json', core.EMPTY)

    def catalog(self, *games):
        return {'schema_version': 2, 'catalog_version': '0.1.0', 'games': list(games)}

    def fixture_pages(self):
        return {
            core.CATALOG_URL: self.catalog(approved()),
            core.REVIEW_URL: {'games': []},
            f'{collections.API}?per_page=100&page=1': [release(TAG, 17)],
            f'{collections.API}/17/assets?per_page=100&page=1': [asset()],
        }

    def sync(self, pages):
        with patch.object(core, 'request', side_effect=lambda url, *a, **kw: HTTPReply(url, pages[url])):
            return collections.synchronize()

    def test_multi_release_and_asset_pagination(self):
        other_tag = 'catalog-0.2.0'
        first_page = [release(TAG, 17), release('v0.2.0-beta', 18),
                      release('catalog-0.3.0', 19, prerelease=True), release('catalog-0.4.0', 20, draft=True),
                      release('catalog-latest', 21)]
        first_page += [release(f'test-{n}', 1000 + n) for n in range(95)]
        calls = []

        def fetch(url):
            calls.append(url)
            info = urlsplit(url)
            first = parse_qs(info.query)['page'] == ['1']
            if info.path.endswith('/17/assets'):
                return [asset(i, f'original-{i}.swf') for i in range(100, 200)] if first else [
                    asset(300, 'extra.SWF'), asset(301, 'Ignore.exe'),
                    dict(asset(302, 'Pending.swf'), state='starter'),
                ]
            if info.path.endswith('/35/assets'):
                return [asset(500, 'next.swf', other_tag)]
            return first_page if first else [release(other_tag, 35)]

        found = collections.discover(fetch)
        self.assertEqual(len(found), 102)
        self.assertEqual(found[-1]['tag'], other_tag)
        self.assertEqual(len(calls), 5)
        self.assertEqual(found[-2]['name'], 'extra.SWF')

    def test_repeated_pages_and_digest_validation(self):
        pages = self.fixture_pages()
        key = f'{collections.API}/17/assets?per_page=100&page=1'
        pages[key] = [asset(), dict(asset(12, 'invalid.swf'), digest='sha256:abc'),
                      dict(asset(13, 'missing.swf'), digest=None),
                      dict(asset(14, 'redirect.swf'), browser_download_url='https://example.com/not.swf')]
        snapshot = self.sync(pages)
        discoveries = library_view.discovery_rows(snapshot, [])
        self.assertEqual({game['_status'] for game in discoveries}, {'Invalid asset'})
        self.assertEqual(len(discoveries), 3)
        self.assertTrue(all(not game['_remote'] for game in discoveries))
        pages[key].append(asset())
        with self.assertRaisesRegex(ValueError, 'Repeated'):
            self.sync(pages)
        self.assertEqual(len(collections.cached_snapshot().assets), 4)

    def test_etag_cache_limit_invalid_and_removal(self):
        pages = self.fixture_pages()
        first = self.sync(pages)
        self.assertEqual(library_view.library_rows(first, [])[0]['_status'], 'Available')
        cached_bytes = collections.snapshot_path().read_bytes()

        def unchanged(url, *args, extra_headers):
            self.assertEqual(extra_headers, {'If-None-Match': '"snapshot"'})
            raise HTTPError(url, 304, 'unchanged', {}, None)

        with patch.object(core, 'request', side_effect=unchanged):
            self.assertEqual(collections.synchronize().assets, first.assets)
        for error in (URLError('offline'), HTTPError('', 403, 'limit', {'X-RateLimit-Remaining': '0'}, None),
                      HTTPError('', 429, 'limit', {'Retry-After': '12'}, None)):
            with patch.object(core, 'request', side_effect=error):
                with self.assertRaises(OSError):
                    collections.synchronize()
            self.assertEqual(collections.snapshot_path().read_bytes(), cached_bytes)
        pages[core.CATALOG_URL] = {'schema_version': 8}
        with self.assertRaises(core.ValidationError):
            self.sync(pages)
        self.assertEqual(collections.snapshot_path().read_bytes(), cached_bytes)
        pages[core.CATALOG_URL] = self.catalog(approved())
        pages[f'{collections.API}/17/assets?per_page=100&page=1'] = []
        removed = self.sync(pages)
        row = library_view.library_rows(removed, [])[0]
        self.assertEqual(row['_status'], 'Unavailable')
        local = {**approved(), 'origin': 'catalog'}
        self.assertTrue(library_view.library_rows(removed, [local])[0]['_installed'])
        self.assertIsNone(row['_remote'])

    def test_v2_version_identity_and_library_query(self):
        primary = {**approved('catalog-0.2.0', 'f' * 64), 'game_version': 'Gold',
                   'year': 2007, 'categories': ['Tower Defense', 'Strategy'],
                   'alternative_titles': ['Night Siege'],
                   'credits': [{'role': 'Artist', 'name': 'Illustrator'}, {'role': 'Composer', 'name': 'Musician'}]}
        old = approved()
        prior = {key: value for key, value in old.items() if key in library_view.PAYLOAD_FIELDS}
        primary['revisions'] = [{**prior, 'game_version': 'Classic'}]
        snapshot = collections.LibrarySnapshot(self.catalog(core.validate_catalog(self.catalog(primary))['games'][0]), [
            collections.asset_record(asset(), release(TAG, 17)),
            collections.asset_record(asset(25, tag='catalog-0.2.0', sha='f' * 64), release('catalog-0.2.0', 18)),
            collections.asset_record(asset(26, name='copy.swf', tag='catalog-0.2.0'), release('catalog-0.2.0', 18)),
        ], complete=True)
        local = {**old, 'id': 'local-' + SHA, 'origin': 'local'}
        row, = library_view.library_rows(snapshot, [local])
        self.assertEqual(row['game_version'], 'Classic')
        self.assertIs(row['_remote'], primary)
        self.assertTrue(row['_update'])
        self.assertEqual(library_view.filtered_rows([row], 'siege studio 2007 update', 'Strategy', 'Year',
                                                   [local['id']], favorites=True), [row])
        self.assertEqual(library_view.filtered_rows([row], '', 'Action', 'Status'), [])
        self.assertIn(('Composer', 'Musician'), library_view.detail_sections(row)['Credits'])
        copies = library_view.discovery_rows(snapshot, [])
        self.assertEqual([entry['_status'] for entry in copies], ['Unlisted copy'])

    def test_authorized_game_path_and_swf_validation(self):
        pages = self.fixture_pages()
        snapshot = self.sync(pages)
        row, = library_view.library_rows(snapshot, [])
        source = row['_remote']['download_url']
        with patch.object(core, 'request', return_value=HTTPReply(source, raw=ORIGINAL_SWF)):
            core.install_game(row['_remote'], collection_asset=row['_offer_asset'])
        self.assertEqual(core.game_path(row['id']).read_bytes(), ORIGINAL_SWF)
        self.assertEqual(core.library()[0]['collection_asset']['id'], 11)
        self.assertEqual(inspect_swf(core.game_path(row['id']))['swf_version'], 6)
        malformed = core.DATA / 'malformed.swf'
        malformed.write_bytes(b'FWS\x09\x0c\x00\x00\x00test')
        with self.assertRaises(ValueError):
            inspect_swf(malformed)
        with patch.object(core, 'request', return_value=HTTPReply('https://example.net/outside', raw=ORIGINAL_SWF)):
            with self.assertRaises(ValueError):
                core.install_game(row['_remote'], collection_asset=row['_offer_asset'])

    def test_launcher_beta_never_matches_a_collection(self):
        beta = release('v0.2.0-beta', 1, prerelease=True)
        beta['assets'] = [{**asset(tag='v0.2.0-beta', name='FlashArchive-Setup.exe')}]
        collection = release(TAG, 2)
        collection['assets'] = [{**asset(name='FlashArchive-Setup.exe')}]
        by_name = lambda name: name == 'FlashArchive-Setup.exe'
        self.assertIsNone(releases.newest([beta, collection], core.REPO, by_name))
        self.assertEqual(releases.newest([beta, collection], core.REPO, by_name, True)['tag'], 'v0.2.0-beta')


    def test_compressed_swf_metadata(self):
        import lzma
        import zlib
        body = ORIGINAL_SWF[8:]
        alone = lzma.compress(body, format=lzma.FORMAT_ALONE)
        formats = (
            b'CWS\x06' + ORIGINAL_SWF[4:8] + zlib.compress(body),
            b'ZWS\x0d' + ORIGINAL_SWF[4:8] + (len(alone) - 13).to_bytes(4, 'little') + alone[:5] + alone[13:],
        )
        for index, data in enumerate(formats):
            file = core.DATA / f'compressed-{index}.swf'
            file.write_bytes(data)
            core.swf_check(file)
            self.assertEqual(inspect_swf(file)['frame_rate'], 1.0)
            self.assertEqual(validate_movie(file)['frame_rate'], 1.0)
            file.write_bytes(data[:-3])
            with self.assertRaises(ValueError):
                validate_movie(file)


    def test_transient_github_failure_retries_and_no_asset_blocks_install(self):
        pages = self.fixture_pages()
        calls = []

        def transient(url, *args, **kwargs):
            calls.append(url)
            if len(calls) == 1:
                raise HTTPError(url, 503, 'temporary', {}, None)
            return HTTPReply(url, pages[url])

        with self.assertRaisesRegex(ValueError, 'could not be matched'):
            core.install_game(approved())
        with patch.object(core, 'request', side_effect=transient), patch.object(collections.time, 'sleep'):
            snapshot = collections.synchronize()
        self.assertEqual(calls[:2], [core.CATALOG_URL, core.CATALOG_URL])
        self.assertTrue(snapshot.complete)

    def test_review_is_remote_descriptive_and_transactional(self):
        pages = self.fixture_pages()
        record = {'title': 'Review only', 'sha256': 'a' * 64, 'download_enabled': False}
        pages[core.REVIEW_URL] = {'games': [record]}
        snapshot = self.sync(pages)
        self.assertEqual(snapshot.review, [record])
        self.assertEqual(collections.cached_snapshot().review, [record])
        self.assertEqual(len(snapshot.catalog['games']), 1)
        previous = collections.snapshot_path().read_bytes()
        pages[core.REVIEW_URL] = {'games': [dict(record, download_enabled=True)]}
        with self.assertRaises(ValueError):
            self.sync(pages)
        self.assertEqual(collections.snapshot_path().read_bytes(), previous)
        pages[core.REVIEW_URL] = {'games': []}
        self.assertEqual(self.sync(pages).review, [])

    def test_frozen_start_does_not_use_checkout_or_embedded_catalog(self):
        (core.DATA / 'catalog/games.json').unlink()
        with patch.object(core.sys, 'frozen', True, create=True):
            self.assertEqual(core.cached_catalog()['games'], [])
