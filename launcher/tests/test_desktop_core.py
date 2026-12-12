# SPDX-License-Identifier: GPL-3.0-or-later
import hashlib
import io
import json
import tempfile
import unittest
import urllib.error
import zipfile
from pathlib import Path
from threading import Event
from unittest.mock import patch

from flasharchive.storage import staging_directory
from flasharchive import core, releases, runtime, state


class Reply(io.BytesIO):
    def geturl(self):
        return 'https://release-assets.githubusercontent.com/fixture'


class DesktopCoreTests(unittest.TestCase):
    def setUp(self):
        self.root = self.enterContext(staging_directory(Path(tempfile.gettempdir())))
        data = patch.object(core, 'DATA', self.root)
        data.start()
        self.addCleanup(data.stop)

    def test_offline_and_invalid_cache(self):
        catalog = {**core.EMPTY, 'catalog_version': '0.2.0'}
        with patch.object(core, 'get_json', return_value=catalog):
            self.assertEqual(core.sync_catalog(), catalog)
        for result in (None, {'schema_version': 23}, core.EMPTY):
            with patch.object(core, 'get_json', return_value=result):
                with self.assertRaises((ValueError, core.ValidationError)):
                    core.sync_catalog()
        with patch.object(core, 'get_json', side_effect=urllib.error.URLError('offline')):
            with self.assertRaises(urllib.error.URLError):
                core.sync_catalog()
        self.assertEqual(core.cached_catalog(), catalog)

    def test_cancel_partial_download(self):
        data = b'original transfer fixture' * 12000
        target = self.root / 'verified.dat'
        cancel = Event()

        def progress(received, total):
            if 0 < received < total:
                cancel.set()

        with patch.object(core, 'request', return_value=Reply(data)):
            with self.assertRaises(core.Cancelled):
                core.download('https://github.com/a', target, hashlib.sha256(data).hexdigest(),
                              len(data), len(data), progress, cancel=cancel)
        self.assertFalse(target.exists())
        self.assertEqual(list(self.root.glob('*.part')), [])

    def test_install_and_remove_original_swf_fixture(self):
        # 1-frame, 1 FPS FWS with a zero-sized stage and only ShowFrame and End tags.
        payload = bytes.fromhex('08 00 00 01 01 00 40 00 00 00')
        swf = b'FWS\x06' + (len(payload) + 8).to_bytes(4, 'little') + payload
        game = {
            'id': 'original-fixture', 'title': 'Original fixture', 'creator': 'Flash Archive',
            'source_url': 'https://example.com/fixture', 'distribution': 'github_release',
            'download_url': f'https://github.com/{core.REPO}/releases/download/catalog-0.1.0/fixture.swf',
            'sha256': hashlib.sha256(swf).hexdigest(), 'size_bytes': len(swf),
            'rights': {'status': 'authorized', 'evidence': 'Generated test bytes'},
            'compatibility': {'status': 'playable', 'ruffle_version': 'test', 'platform': 'test', 'notes': ''},
        }
        with patch.object(core, 'request', return_value=Reply(swf)):
            core.install_game(game, collection_asset={
                'id': 1, 'name': 'fixture.swf', 'tag': 'catalog-0.1.0',
                'url': game['download_url'], 'sha256': game['sha256'], 'size': len(swf),
            })
        self.assertEqual(core.game_path(game['id']).read_bytes(), swf)
        self.assertEqual(core.library()[0]['title'], game['title'])
        core.remove_game(game['id'])
        self.assertEqual(core.library(), [])

    def test_config_migration_and_recovery(self):
        path = self.root / 'settings.json'
        path.write_text('{"auto_check": false, "interval_hours": 999}')
        result, warning = state.load_settings(path)
        self.assertEqual(warning, '')
        self.assertFalse(result['check_launcher'])
        self.assertFalse(result['check_ruffle'])
        self.assertEqual(result['interval_hours'], 48)
        path.write_text('{invalid')
        result, warning = state.load_settings(path)
        self.assertTrue(warning)
        self.assertTrue(result['check_launcher'])
        self.assertFalse(path.exists())
        self.assertEqual(next(self.root.glob('settings.corrupt-*.json')).read_text(), '{invalid')

    def test_release_api_malformed_and_prerelease(self):
        bad = {'tag_name': [1, 2], 'draft': False, 'assets': [None]}
        with patch.object(core, 'get_json', return_value={'error': 'not an array'}):
            with self.assertRaises(ValueError):
                releases.launcher_release()
        self.assertIsNone(releases.release_asset(core.REPO, bad, lambda name: True))
        self.assertTrue(releases.is_newer('v0.2.0-rc.1', '0.1.0'))
        self.assertFalse(releases.is_newer('catalog-9.0.0', '0.1.0'))
        tag = 'v0.2.0-rc.1'
        name = 'FlashArchive-Setup.exe'
        release = {'tag_name': tag, 'draft': False, 'prerelease': True, 'assets': [
            {'name': name, 'browser_download_url': f'https://github.com/{core.REPO}/releases/download/{tag}/{name}',
             'digest': 'sha256:' + 'a' * 64, 'size': 123, 'state': 'uploaded'},
        ]}
        self.assertIsNone(releases.newest([release], core.REPO, lambda n: n == name))
        self.assertEqual(releases.newest([release], core.REPO, lambda n: n == name, True)['tag'], tag)

    def test_windows_archive_paths(self):
        archive = self.root / 'fixture.zip'
        for filenames in (['CON.txt'], ['ok/A', 'OK/a'], ['foo ', 'ruffle.exe'], ['file', 'file/other']):
            with self.subTest(filenames=filenames):
                with zipfile.ZipFile(archive, 'w') as output:
                    for name in filenames:
                        output.writestr(name, 'test')
                with self.assertRaises(ValueError):
                    runtime.extract_engine(archive, self.root / 'unpacked')
        self.assertFalse((self.root / 'unpacked').exists())

    def test_runtime_rollback_and_corrupt_version(self):
        root = runtime.runtime_root()
        engines = []
        for number in ('0.1.0', '0.2.0'):
            tag = 'v' + number
            folder = root / 'versions' / (tag + '-' + 'a' * 16)
            folder.mkdir(parents=True)
            exe = folder / 'ruffle.exe'
            exe.write_bytes(b'executable fixture')
            core.atomic_json(folder / 'engine.json', {'tag': tag, 'exe_sha256': core.digest(exe)})
            engines.append(folder)
        runtime.activate_engine(engines[1])
        self.assertEqual(runtime.current_engine()[0], engines[1])
        runtime.activate_engine(engines[0])
        self.assertEqual(runtime.current_engine()[0], engines[0])
        (engines[1] / 'ruffle.exe').write_bytes(b'corrupt')
        with self.assertRaises(ValueError):
            runtime.activate_engine(engines[1])
        self.assertEqual(runtime.current_engine()[0], engines[0])

    def test_no_untrusted_installer_execution(self):
        with self.assertRaisesRegex(ValueError, 'trusted update signer'):
            releases.verify_installer(self.root / 'setup.exe', {})


    def test_runtime_uses_profile_paths_and_respects_codec_preference(self):
        game_path = self.root / 'Épreuve test.swf'
        game_path.write_bytes(b'FWS\x08' + (8).to_bytes(4, 'little'))
        with patch.object(core, 'BASE', self.root / 'program'), \
             patch.object(core, 'game_path', return_value=game_path):
            game = {'id': 'fixture', 'sha256': core.digest(game_path)}
            with self.assertRaisesRegex(ValueError, 'Ruffle is missing or damaged'):
                runtime.play(game)
            folder = core.BASE / 'runtime'
            folder.mkdir(parents=True)
            player = folder / 'ruffle.exe'
            player.write_bytes(b'fixture')
            core.atomic_json(folder / 'engine.json', {'tag': 'v0.8.0', 'exe_sha256': core.digest(player)})
            with patch.object(runtime.subprocess, 'Popen') as launch:
                runtime.play(game)
                arguments = launch.call_args.args[0]
                self.assertEqual(arguments[-1], str(game_path))
                self.assertEqual(arguments[arguments.index('--save-directory') + 1],
                                 str((self.root / 'saves/games/fixture/shared-objects').resolve()))
                self.assertEqual(arguments[arguments.index('--storage') + 1], 'disk')
                self.assertEqual(arguments[arguments.index('--spoof-url') + 1],
                                 'file:///FlashArchive/games/fixture/game.swf')
                self.assertFalse(launch.call_args.kwargs['shell'])
                preferences = self.root / 'ruffle-config/preferences.toml'
                self.assertEqual(preferences.read_text(), 'enable_openh264 = false\n')
                preferences.write_text('enable_openh264 = true\n')
                runtime.play(game)
                self.assertEqual(preferences.read_text(), 'enable_openh264 = true\n')
