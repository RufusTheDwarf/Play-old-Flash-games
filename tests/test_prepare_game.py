# SPDX-License-Identifier: GPL-3.0-or-later
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import prepare_game as tool
from launcher.flasharchive import core

ORIGINAL = bytes.fromhex('465753061200000008000001010040000000')


class PreparationWorkflowTests(unittest.TestCase):
    def test_review_is_default_and_apply_keeps_separation(self):
        schema = json.loads((tool.ROOT / 'catalog/games.schema.json').read_text('utf-8'))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            folder = root / 'catalog'
            folder.mkdir()
            (folder / 'games.json').write_text(json.dumps(core.EMPTY), encoding='utf-8')
            (folder / 'review-queue.json').write_text('{"games": []}', encoding='utf-8')
            swf = root / 'original.swf'
            swf.write_bytes(ORIGINAL)
            supplied = {'Original developer': 'Flash Archive test fixture'}

            def prompts(label, default=''):
                return supplied.get(label, default)

            with patch.object(tool, 'ask', side_effect=prompts):
                review = tool.prepare(swf, schema)
                self.assertFalse(review['release']['upload_allowed'])
                self.assertFalse(review['review_entry']['download_enabled'])
                reviewed = json.loads(tool.apply_entry(review, schema, root).read_text('utf-8'))
                self.assertEqual(len(reviewed['games']), 1)
                self.assertEqual(json.loads((folder / 'games.json').read_text('utf-8')), core.EMPTY)
                supplied.update({
                    'Redistribution (unverified / authorized / denied)': 'authorized',
                    'Compatibility (playable / partial / unknown)': 'playable',
                    'Ruffle version used for testing': 'fixture',
                    'Test platform': 'Test only',
                    'Original HTTPS source': 'https://example.com/original',
                })
                with self.assertRaisesRegex(ValueError, 'evidence'):
                    tool.prepare(swf, schema)
                supplied['Documented SWF redistribution evidence'] = 'Original test fixture'
                approved = tool.prepare(swf, schema)
            self.assertTrue(approved['release']['upload_allowed'])
            issued = json.loads(tool.apply_entry(approved, schema, root).read_text('utf-8'))
            self.assertEqual(issued['schema_version'], 2)
            self.assertEqual(issued['catalog_version'], '0.1.1')
            self.assertEqual(issued['games'][0]['sha256'], core.digest(swf))
            self.assertEqual(issued['games'][0]['rights']['status'], 'authorized')


    def test_thumbnail_evidence_and_manifest_output(self):
        import base64

        schema = json.loads((tool.ROOT / 'catalog/games.schema.json').read_text('utf-8'))
        with tempfile.TemporaryDirectory() as temp:
            profile = Path(temp)
            swf = profile / 'original.swf'
            swf.write_bytes(ORIGINAL)
            cover = profile / 'cover.png'
            cover.write_bytes(base64.b64decode(
                'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/6V0AAAAASUVORK5CYII='
            ))
            supplied = {
                'Original developer': 'Flash Archive test fixture',
                'Collection tag (catalog-X.Y.Z)': 'catalog-0.1.0',
            }

            def prompts(label, default=''):
                return supplied.get(label, default)

            with patch.object(tool, 'ask', side_effect=prompts):
                with self.assertRaisesRegex(ValueError, 'rights evidence'):
                    tool.prepare(swf, schema, thumbnail=cover)
                supplied['Image redistribution evidence'] = 'Open test fixture'
                reviewed = tool.prepare(swf, schema, thumbnail=cover)

            item = reviewed['review_entry']
            self.assertFalse(item['download_enabled'])
            self.assertEqual(item['thumbnail']['url'], tool.asset_url('catalog-0.1.0', 'cover.png'))
            self.assertEqual(item['thumbnail']['sha256'], core.digest(cover))
            self.assertEqual(item['thumbnail']['rights_evidence'], 'Open test fixture')
