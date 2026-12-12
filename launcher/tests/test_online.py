# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
from pathlib import Path
import tempfile
from threading import Event
import unittest
from unittest.mock import patch

from flasharchive import collections, core, library_view
from flasharchive.storage import staging_directory
from test_collections import TAG, ORIGINAL_SWF, HTTPReply, approved, asset, release


class OnlineLibraryTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(staging_directory(Path(tempfile.gettempdir())))
        self.enterContext(patch.object(core, 'DATA', directory))
        self.game = {**approved(), 'asset_id': 11}
        self.asset = collections.asset_record(asset(), release(TAG, 1))

    def install(self, data=ORIGINAL_SWF, cancel=None):
        with patch.object(core, 'request', return_value=HTTPReply(self.asset['url'], raw=data)):
            core.install_game(self.game, cancel=cancel, collection_asset=self.asset)

    def test_wrong_file_identity_never_starts_download(self):
        for field, value in (('name', 'other.swf'), ('tag', 'catalog-4.0.0'), ('size', 42),
                             ('sha256', '0'*64), ('id', 12), ('url', self.asset['url'] + '?new')):
            with self.subTest(field=field), patch.object(core, 'request') as request:
                with self.assertRaises(ValueError):
                    core.install_game(self.game, collection_asset={**self.asset, field: value})
                request.assert_not_called()

    def test_metadata_only_after_readable_movie(self):
        for result in ([PermissionError('staging')], [None, PermissionError('final')]):
            with patch.object(core, 'verify_read_access', side_effect=result):
                with self.assertRaises(PermissionError):
                    self.install()
            self.assertFalse(core.library())
            self.assertFalse(list(core.DATA.rglob('*.part')))
            self.assertFalse(list(core.DATA.rglob('*.swf')))
            self.assertFalse(list(core.DATA.rglob('game.json')))

    def test_both_movie_paths_inherit_the_destination(self):
        source = core.DATA / 'source.swf'
        source.write_bytes(ORIGINAL_SWF)
        with patch.object(core, 'save_movie', wraps=core.save_movie) as save:
            self.install()
            core.import_game(source)
            self.assertEqual(save.call_count, 2)
            for call in save.call_args_list:
                temp, game = call.args
                self.assertEqual(temp.parent, core.game_path(game['id']).parent)
                self.assertFalse(temp.exists())

    def test_malformed_tail_with_matching_hash_and_header(self):
        data = ORIGINAL_SWF[:-2] + b'\xff\xff'
        self.game['sha256'] = self.asset['sha256'] = hashlib.sha256(data).hexdigest()
        with self.assertRaisesRegex(ValueError, 'tag stream'):
            self.install(data)
        self.assertFalse(core.library())
        self.assertFalse(list(core.DATA.rglob('*.part')))

    def test_update_denied_preserves_previous_movie_and_metadata(self):
        self.install()
        path = core.game_path(self.game['id'])
        old = path.with_name('game.json').read_bytes()
        data = ORIGINAL_SWF[:3] + b'\x07' + ORIGINAL_SWF[4:]
        self.game['sha256'] = self.asset['sha256'] = hashlib.sha256(data).hexdigest()
        with patch.object(core, 'verify_read_access', side_effect=[None, PermissionError()]):
            with self.assertRaises(PermissionError):
                self.install(data)
        self.assertEqual(path.read_bytes(), ORIGINAL_SWF)
        self.assertEqual(path.with_name('game.json').read_bytes(), old)

    def test_cancel_validation_and_preserve_user_import_in_filters(self):
        cancel = Event()
        def stop(path, check):
            cancel.set()
            check()
        with patch.object(core, 'validate_movie', stop), self.assertRaises(core.Cancelled):
            self.install(cancel=cancel)
        self.assertFalse(core.library())
        self.assertFalse(list(core.DATA.rglob('*.part')))
        snapshot = collections.LibrarySnapshot({'games': [self.game]}, [self.asset], complete=True)
        public = library_view.library_rows(snapshot, [])
        self.assertEqual(library_view.filtered_rows(public, '', '', 'Title', available=True), public)
        local = {**self.game, 'id': 'local-' + self.game['sha256'], 'origin': 'local'}
        rows = library_view.library_rows(snapshot, [local])
        self.assertEqual(library_view.filtered_rows(rows, '', '', 'Title', imports=True), rows)
        self.assertFalse(library_view.filtered_rows(rows, '', '', 'Title', available=True))

    def test_catalog_uses_raw_github_contents(self):
        with patch('urllib.request.build_opener') as opener:
            core.request(core.CATALOG_URL)
            req = opener.return_value.open.call_args.args[0]
            self.assertEqual(req.get_header('Accept'), 'application/vnd.github.raw+json')
            self.assertEqual(req.full_url, f'https://api.github.com/repos/{core.REPO}/contents/catalog/games.json?ref=main')
