# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import json
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from flasharchive import artwork, artwork_pack, core, library_view
from test_artwork import fixture_png


class ArtworkPackTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.movie = '1' * 64
        self.pack = self.root / 'reviewed.zip'
        self.data = self.root / 'profile'
        change = patch.object(core, 'DATA', self.data)
        change.start()
        self.addCleanup(change.stop)

    def write_pack(self, ids=('game',), *, damage='', extra=None):
        games = []
        with zipfile.ZipFile(self.pack, 'w') as archive:
            for game_id in ids:
                images = {}
                for i, role in enumerate(artwork_pack.ROLES):
                    path = f'catalog/images/{game_id}/{role}.png'
                    content = fixture_png(12 + i, 6)
                    if damage == 'decode' and i:
                        content = content[:18]
                    images[role] = dict(path=path, width=12+i, height=6, size_bytes=len(content),
                                        sha256=hashlib.sha256(content).hexdigest(), source='Original test fixture')
                    if i and damage == 'checksum':
                        content = content[:-1] + b'!'
                    if not (i and damage == 'missing'):
                        archive.writestr(path, content)
                games.append(dict(id=game_id, title=game_id, developer='Fixture', swf_sha256=[self.movie],
                                  reuse_rights='original fixture', images=images, details={'year': 2007}))
            archive.writestr(artwork_pack.MANIFEST, json.dumps(dict(schema_version=1, games=games)))
            if extra:
                archive.writestr(extra, b'')

    def test_roles_idempotence_and_offline_lookup(self):
        self.write_pack()
        self.assertEqual(len(artwork_pack.import_pack(self.pack)['added']), 2)
        path = core.local_artwork_path() / 'games.json'
        stamp = path.stat().st_mtime_ns
        self.assertEqual(len(artwork_pack.import_pack(self.pack)['unchanged']), 2)
        self.assertEqual(path.stat().st_mtime_ns, stamp)
        roles = core.local_artworks()[self.movie]
        self.assertEqual(roles['details'], {'year': 2007})
        game = {f'_local_{k}': roles[k] for k in artwork_pack.ROLES}
        self.assertEqual(library_view.thumbnail(game), roles['thumbnail'])
        self.assertEqual(library_view.artwork(game)[0], ('Local gameplay', roles['gameplay']))
        self.assertEqual(len(list(path.parent.glob('*.image'))), 2)
        for role in artwork_pack.ROLES:
            self.assertTrue(core.artwork_file(roles[role], allow_download=False).is_file())

    def test_migrate_legacy_and_preserve_manual_replacement(self):
        old = core.save_local_artwork(self.movie, fixture_png(20, 10))
        path = core.local_artwork_path() / 'games.json'
        core.atomic_json(path, {self.movie: old})
        self.write_pack()
        report = artwork_pack.import_pack(self.pack)
        self.assertEqual(report['preserved'], [['game', self.movie, 'thumbnail']])
        self.assertEqual(core.local_artworks()[self.movie]['thumbnail'], old)
        image = self.root / 'new.png'
        image.write_bytes(fixture_png(15, 15))
        updated = artwork.attach(self.movie, image, 'gameplay')
        self.assertEqual(len(artwork_pack.import_pack(self.pack)['preserved']), 2)
        self.assertEqual(core.local_artworks()[self.movie]['gameplay'], updated)

    def test_failed_import_leaves_every_image_unchanged(self):
        old = core.save_local_artwork(self.movie, fixture_png(7, 5))
        for damage in ('checksum', 'decode', 'missing'):
            with self.subTest(damage=damage):
                self.write_pack(damage=damage)
                with self.assertRaises(ValueError):
                    artwork_pack.import_pack(self.pack)
                self.assertEqual(core.local_artworks(), {self.movie: {'thumbnail': old}})
                self.assertEqual(len(list(core.local_artwork_path().glob('*.image'))), 1)

    def test_ambiguous_digest_is_reported_without_binding(self):
        self.write_pack(('episode-one', 'episode-two'))
        self.assertEqual(len(artwork_pack.import_pack(self.pack)['ambiguous']), 2)
        self.assertEqual(core.local_artworks(), {})

    def test_pack_cannot_supply_installation_fields(self):
        with self.assertRaises(ValueError):
            artwork_pack.validate_details({'download_url': 'https://example.org/example.swf'})

    def test_manual_artwork_survives_invalid_index_and_cancel(self):
        self.write_pack()
        path = core.local_artwork_path() / 'games.json'
        path.parent.mkdir(parents=True)
        path.write_bytes(b'broken')
        with self.assertRaises(ValueError):
            artwork_pack.import_pack(self.pack)
        self.assertEqual(path.read_bytes(), b'broken')
        cancel = core.Event()
        cancel.set()
        with self.assertRaises(core.Cancelled):
            artwork_pack.import_pack(self.pack, cancel)
        self.assertEqual(path.read_bytes(), b'broken')

    def test_unsafe_zip_members_rejected(self):
        for name in ('../outside.png', '/outside', 'C:/outside', 'images\\test', 'NUL.png', 'IMAGE-MANIFEST.JSON'):
            with self.subTest(name=name):
                self.write_pack(extra=name)
                with self.assertRaises(ValueError):
                    artwork_pack.import_pack(self.pack)
                self.assertFalse(self.data.exists())
