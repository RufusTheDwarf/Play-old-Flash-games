# SPDX-License-Identifier: GPL-3.0-or-later
import io
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flasharchive import core, platforms, releases, runtime


class LinuxTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def archive(self, entries):
        path = self.root / 'fixture.tar.gz'
        with tarfile.open(path, 'w:gz') as stream:
            for name, kind, data in entries:
                member = tarfile.TarInfo(name)
                member.type = kind
                if kind == tarfile.REGTYPE:
                    member.size = len(data)
                    stream.addfile(member, io.BytesIO(data))
                else:
                    member.linkname = 'outside'
                    stream.addfile(member)
        return path

    def test_platform_asset_filter(self):
        with patch.object(platforms.sys, 'platform', 'linux'), \
             patch.object(platforms.platform, 'machine', return_value='x86_64'):
            self.assertTrue(platforms.engine_asset('ruffle-0.8.0-linux-x86_64.tar.gz'))
            self.assertFalse(platforms.engine_asset('ruffle-0.8.0-linux-aarch64.tar.gz'))
            self.assertFalse(platforms.engine_asset('ruffle-0.8.0-windows-x86_64.zip'))
            with patch.object(platforms.platform, 'machine', return_value='aarch64'):
                self.assertFalse(platforms.engine_asset('ruffle-0.8.0-linux-x86_64.tar.gz'))
        with patch.object(platforms.sys, 'platform', 'win32'):
            self.assertTrue(platforms.engine_asset('ruffle-0.8.0-windows-x86_64.zip'))

    def test_data_path(self):
        with patch.object(platforms.sys, 'platform', 'linux'), \
             patch.dict(os.environ, {'XDG_DATA_HOME': str(self.root), 'LOCALAPPDATA': 'ignored'}):
            self.assertEqual(platforms.data_path(), self.root / 'FlashArchive')
            with patch.dict(os.environ, {'XDG_DATA_HOME': 'relative'}):
                self.assertEqual(platforms.data_path(), Path.home() / '.local/share/FlashArchive')

    def test_tar_valid_and_notices(self):
        archive = self.archive([('./ruffle', tarfile.REGTYPE, b'fixture'),
                                ('LICENSE.md', tarfile.REGTYPE, b'license'),
                                ('README.md', tarfile.REGTYPE, b'notes')])
        destination = self.root / 'engine'
        self.assertEqual(runtime.extract_engine(archive, destination), destination)
        self.assertEqual((destination / 'ruffle').read_bytes(), b'fixture')
        self.assertEqual((destination / 'LICENSE.md').read_bytes(), b'license')
        if os.name != 'nt':
            self.assertTrue(os.access(destination / 'ruffle', os.X_OK))

    def test_tar_rejects_unsafe_members_before_extraction(self):
        valid = [('ruffle', tarfile.REGTYPE, b'fixture'),
                 ('LICENSE.md', tarfile.REGTYPE, b'license')]
        for name, kind in (('../escape', tarfile.REGTYPE), ('/absolute', tarfile.REGTYPE),
                           ('a\\b', tarfile.REGTYPE), ('link', tarfile.SYMTYPE),
                           ('hardlink', tarfile.LNKTYPE), ('device', tarfile.CHRTYPE),
                           ('RUFFLE', tarfile.REGTYPE), ('ruffle/child', tarfile.REGTYPE)):
            with self.subTest(name=name):
                archive = self.archive(valid + [(name, kind, b'bad')])
                destination = self.root / 'engine'
                with self.assertRaises(ValueError):
                    runtime.extract_engine(archive, destination)
                self.assertFalse(destination.exists())

    def test_no_windows_installer_on_linux(self):
        with patch.object(releases.sys, 'platform', 'linux'), \
             patch.object(core, 'get_json', side_effect=AssertionError('No installer lookup')):
            self.assertIsNone(releases.launcher_release())

    def test_frozen_environment(self):
        with patch.object(platforms.sys, 'platform', 'linux'), \
             patch.object(platforms.sys, 'frozen', True, create=True), \
             patch.dict(os.environ, {'LD_LIBRARY_PATH': '/bundled', 'LD_LIBRARY_PATH_ORIG': '/original'}):
            env = platforms.external_environment()
            self.assertEqual(env['LD_LIBRARY_PATH'], '/original')
            self.assertNotIn('LD_LIBRARY_PATH_ORIG', env)
            self.assertEqual(os.environ['LD_LIBRARY_PATH'], '/bundled')
