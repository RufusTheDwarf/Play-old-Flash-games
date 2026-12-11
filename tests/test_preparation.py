import copy
import json
import tempfile
import unittest
from pathlib import Path

from scripts.release_test import generate, verify
from scripts.validate_catalog import validate

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = json.loads((ROOT / "catalog/games.schema.json").read_text())
BASE = {"schema_version": 1, "catalog_version": "0.1.0", "games": []}
GAME = {
    "id": "fictional-test", "title": "Test only", "creator": "Test author",
    "source_url": "https://example.com/source", "distribution": "github_release",
    "download_url": "https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/download/catalog-0.1.0/test.swf",
    "sha256": "a" * 64, "size_bytes": 42,
    "rights": {"status": "authorized", "evidence": "Fictional test fixture"},
    "compatibility": {"status": "playable", "ruffle_version": "test", "platform": "test", "notes": ""},
}


class PreparationTests(unittest.TestCase):
    def test_empty_catalog(self):
        self.assertEqual(validate(BASE, SCHEMA), [])

    def test_valid_fixture(self):
        self.assertEqual(validate({**BASE, "games": [GAME]}, SCHEMA), [])

    def test_unverified_rights(self):
        game = copy.deepcopy(GAME)
        game["rights"]["status"] = "unknown"
        self.assertTrue(validate({**BASE, "games": [game]}, SCHEMA))

    def test_duplicate_ids(self):
        self.assertTrue(validate({**BASE, "games": [GAME, GAME]}, SCHEMA))

    def test_wrong_repo(self):
        game = {**GAME, "download_url": GAME["download_url"].replace("RufusTheDwarf", "someone-else")}
        self.assertTrue(validate({**BASE, "games": [game]}, SCHEMA))

    def test_bad_digest(self):
        self.assertTrue(validate({**BASE, "games": [{**GAME, "sha256": "bad"}]}, SCHEMA))

    def test_bad_https(self):
        self.assertTrue(validate({**BASE, "games": [{**GAME, "source_url": "http://example.com"}]}, SCHEMA))

    def test_release_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            generate(work, 1)
            payload = work / "download-test.bin"
            manifest = work / "SHA256SUMS.txt"
            self.assertEqual(payload.stat().st_size, 1024 * 1024)
            self.assertTrue(verify(payload, manifest))
            with self.assertRaises(FileExistsError):
                generate(work, 1)
            payload.write_bytes(b"corrupted")
            self.assertFalse(verify(payload, manifest))


if __name__ == "__main__":
    unittest.main()
