# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import os
import struct
import tempfile
import time
import unittest
import zlib
from pathlib import Path
from unittest.mock import patch

from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

from flasharchive.storage import staging_directory
from flasharchive import artwork, collections, core, library_view, ui
from test_collections import HTTPReply, TAG, approved, asset, release


def fixture_png(width=12, height=6):
    def chunk(kind, data):
        return (struct.pack('>I', len(data)) + kind + data
                + struct.pack('>I', zlib.crc32(kind + data)))

    header = struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)
    rgb_row = b'\0' + bytes([227, 116, 58]) * width
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
            + chunk(b'IDAT', zlib.compress(rgb_row * height)) + chunk(b'IEND', b''))


class ArtworkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.dict(os.environ, {'QT_QPA_PLATFORM': 'offscreen'}):
            cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = self.enterContext(staging_directory(Path(tempfile.gettempdir())))
        data = patch.object(core, 'DATA', directory)
        data.start()
        self.addCleanup(data.stop)
        self.png = fixture_png()
        self.image = {
            'url': 'https://github.com/example/flash/releases/download/catalog-0.1.0/cover.png',
            'size_bytes': len(self.png), 'sha256': hashlib.sha256(self.png).hexdigest(),
            'rights_evidence': 'Original test fixture',
        }

    def test_verified_cache_survives_offline_and_rejects_corruption(self):
        with patch.object(core, 'request', return_value=HTTPReply(self.image['url'], raw=self.png)) as request:
            path = core.artwork_file(self.image)
            self.assertEqual(path.read_bytes(), self.png)
            self.assertEqual(request.call_count, 1)
        with patch.object(core, 'request', side_effect=AssertionError('Offline must not request artwork')):
            self.assertEqual(core.artwork_file(self.image, allow_download=False), path)
            picture = artwork.load(self.image, None, None, allow_download=False)
            self.assertEqual((picture.width(), picture.height()), (12, 6))
            path.write_bytes(bytes(len(self.png)))
            self.assertIsNone(core.artwork_file(self.image, allow_download=False))
        with patch.object(core, 'request', return_value=HTTPReply(self.image['url'], raw=self.png[:-1] + b'\0')):
            with self.assertRaisesRegex(ValueError, 'integrity'):
                core.artwork_file(self.image)
        self.assertFalse(list(path.parent.glob('*.part')))
        with patch.object(core, 'request', return_value=HTTPReply(self.image['url'], raw=self.png)):
            self.assertEqual(core.artwork_file(self.image).read_bytes(), self.png)

    def test_local_image_metadata_is_separate(self):
        game = approved()
        file = core.DATA / 'capture.png'
        file.write_bytes(self.png)
        descriptor = artwork.attach(game['sha256'], file)
        self.assertTrue(descriptor['local'])
        self.assertEqual(core.local_artworks()[game['sha256']]['thumbnail'], descriptor)
        with patch.object(core, 'request', side_effect=AssertionError('Local artwork needs no network')):
            self.assertEqual(core.artwork_file(descriptor).read_bytes(), self.png)
        file.write_bytes(b'not a PNG')
        with self.assertRaises(ValueError):
            artwork.attach(game['sha256'], file)
        self.assertEqual(core.local_artworks()[game['sha256']]['thumbnail'], descriptor)
        self.assertNotIn('thumbnail', game)

    def test_thumbnail_schema_and_independent_preview(self):
        screenshot = {key: value for key, value in self.image.items() if key != 'rights_evidence'}
        screenshot['url'] = screenshot['url'].replace('cover', 'screenshot')
        game = {**approved(), 'thumbnail': self.image, 'screenshot': screenshot}
        manifest = {**core.EMPTY, 'schema_version': 2, 'games': [game]}
        self.assertEqual(core.validate_catalog(manifest), manifest)
        self.assertEqual(library_view.thumbnail(game), self.image)
        self.assertEqual(library_view.artwork(game), [('Screenshot', screenshot), ('Thumbnail', self.image)])
        with self.assertRaises(core.ValidationError):
            core.validate_catalog({**manifest, 'schema_version': 1})
        with self.assertRaises(core.ValidationError):
            core.validate_catalog({**manifest, 'games': [{**game, 'thumbnail': {
                key: value for key, value in self.image.items() if key != 'rights_evidence'
            }}]})
        self.assertIsNone(library_view.thumbnail(approved()))

    def test_missing_gameplay_uses_placeholder_and_manual_roles_are_independent(self):
        movie = core.DATA / 'example.swf'
        movie.write_bytes(bytes.fromhex('465753061200000008000001010040000000'))
        core.import_game(movie)
        cover = core.DATA / 'cover.png'
        cover.write_bytes(self.png)
        frame = core.DATA / 'frame.png'
        frame.write_bytes(fixture_png(16, 9))
        with patch.object(ui.Window, 'startup'):
            window = ui.Window()

        def attach(role, path):
            with patch.object(ui.QFileDialog, 'getOpenFileName', return_value=(str(path), '')):
                window.set_local_artwork(role)
            deadline = time.monotonic() + 4
            while window.jobs and time.monotonic() < deadline:
                self.app.processEvents()
                time.sleep(0.01)
            self.assertFalse(window.jobs)

        try:
            attach('thumbnail', cover)
            thumbnail = library_view.thumbnail(window.selected)
            self.assertIsNone(window.preview_choice.currentData())
            self.assertTrue(window.play_button.isEnabled())
            attach('gameplay', frame)
            self.assertEqual(window.preview_choice.currentData()['sha256'], core.digest(frame))
            self.assertEqual(library_view.thumbnail(window.selected), thumbnail)
            self.assertEqual(thumbnail['sha256'], core.digest(cover))
        finally:
            window.close()

    def test_viewport_limits_requests_and_scrolls_on_demand(self):
        games, assets = [], []
        pictures = []
        for number in range(120):
            sha = f'{number + 100:064x}'
            name = f'game-{number}.swf'
            cover = dict(self.image, sha256=f'{number + 500:064x}')
            game = {**approved(sha=sha, name=name), 'id': f'game-{number}',
                    'title': f'Game {number:03}', 'thumbnail': cover}
            games.append(game)
            assets.append(collections.asset_record(asset(number + 1, name=name, sha=sha), release(TAG, 17)))
            pictures.append(cover['sha256'])
        manifest = {**core.EMPTY, 'schema_version': 2, 'games': games}
        remote = collections.LibrarySnapshot(manifest, assets, complete=True)
        requested = []

        def render(image, *_args, **_kwargs):
            requested.append(image['sha256'])
            canvas = QImage(24, 12, QImage.Format.Format_RGB32)
            canvas.fill(QColor('#e87a35'))
            return canvas

        def until(condition):
            limit = time.monotonic() + 4
            while not condition() and time.monotonic() < limit:
                self.app.processEvents()
                time.sleep(0.015)
            self.assertTrue(condition())

        with patch.object(collections, 'cached_snapshot', return_value=remote), \
             patch.object(artwork, 'load', side_effect=render), patch.object(ui.Window, 'startup'):
            window = ui.Window()
            window.artwork_online = True
            window.show()
            try:
                self.app.processEvents()
                first = len(window.visible_games())
                until(lambda: len(window.artwork_cache) >= first)
                self.assertGreater(first, 1)
                self.assertLess(first, len(games))
                self.assertEqual(requested, pictures[:first])
                self.assertNotEqual(window.table.item(0, 0).icon().cacheKey(), window.placeholder_icon.cacheKey())
                window.table.scrollToBottom()
                until(lambda: pictures[-1] in requested and not window.jobs)
                self.assertNotIn(pictures[len(pictures) // 2], requested)
            finally:
                window.close()
