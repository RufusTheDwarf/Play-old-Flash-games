# SPDX-License-Identifier: GPL-3.0-or-later
import csv
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

if importlib.util.find_spec('PySide6'):
    from PySide6.QtGui import QColor, QImage
    from scripts import prepare_collection as pipeline


@unittest.skipUnless(importlib.util.find_spec('PySide6'), 'Install launcher requirements for image checks')
class CollectionPipelineTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.batch = self.root / 'review.csv'
        pipeline.worksheet(self.batch)
        self.output = self.root / 'out'
        self.tag = 'catalog-8.1.7'

    def add(self, name, version, **changes):
        path = self.root / (name + '.swf')
        movie = b'FWS' + bytes([version]) + bytes.fromhex('1200000008000001010040000000')
        path.write_bytes(movie)
        row = dict(id=name, file=path.name, sha256=hashlib.sha256(movie).hexdigest(),
                   title=name.title(), developer='Studio', source_url='https://example.org/',
                   compatibility='playable', ruffle_version='0.8.0', platform='Windows',
                   swf_status='authorized', swf_evidence='Original test', image_status='authorized')
        for kind, color in [('thumbnail', 'red'), ('gameplay', 'green')]:
            image = QImage(8, 8, QImage.Format.Format_RGB32)
            image.fill(QColor(color))
            image_path = self.root / f'{name}-{kind}.png'
            self.assertTrue(image.save(str(image_path)))
            row[kind] = image_path.name
            row[kind + '_evidence'] = 'Original image'
            row[kind + '_sha256'] = hashlib.sha256(image_path.read_bytes()).hexdigest()
        with self.batch.open('a', encoding='utf-8', newline='') as stream:
            csv.DictWriter(stream, pipeline.COLUMNS, delimiter=';').writerow({**row, **changes})

    def stage(self):
        return pipeline.stage(self.batch, self.tag, self.output)

    def test_separate_pending_and_merge_once(self):
        self.add('alpha-example', 7)
        self.add('beta-example', 8)
        self.add('unverified', 9, swf_status='unverified')
        self.add('missing', 10, gameplay_evidence=' ')
        self.assertEqual(self.stage(), (2, 2))
        self.assertEqual(len(list((self.output / 'assets').iterdir())), 6)
        self.assertNotIn('unverified', (self.output / 'preview.json').read_text())
        self.assertFalse((self.output / 'games.json').exists())
        self.assertEqual(len(pipeline.read(self.output / 'plan.json')['games']), 2)

    def test_partial_bundle_not_emitted(self):
        self.add('first-game', 7)
        self.add('second-game', 8, thumbnail_sha256='a'*64)
        with self.assertRaisesRegex(ValueError, 'image changed'):
            self.stage()
        self.assertFalse(self.output.exists())

    def test_missing_github_assets_cannot_enable_manifest(self):
        self.add('first-game', 7)
        self.stage()
        release = dict(id=4, tag_name=self.tag, draft=False, prerelease=False)
        with patch.object(pipeline.core, 'get_json', side_effect=[release, []]):
            with self.assertRaisesRegex(ValueError, 'Incomplete'):
                pipeline.verify(self.output)
        self.assertFalse((self.output / 'games.json').exists())

    def test_path_escape_is_rejected(self):
        self.add('outside-game', 7, file='../outside.swf')
        with self.assertRaisesRegex(ValueError, 'within the batch folder'):
            self.stage()
        self.assertFalse(self.output.exists())
