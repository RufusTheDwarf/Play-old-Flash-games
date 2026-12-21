# SPDX-License-Identifier: GPL-3.0-or-later
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from experiments.save_states import build_fixture, state_file

IDENTITY = {'movie_sha256': 'a' * 64, 'engine_sha256': 'b' * 64}


class StateFileTests(unittest.TestCase):
    def test_roundtrip(self):
        payload = b'opaque engine bytes\x00\xff'
        self.assertEqual(state_file.decode(state_file.encode(payload, **IDENTITY), **IDENTITY), payload)

    def test_identity(self):
        data = state_file.encode(b'payload', **IDENTITY)
        for key in IDENTITY:
            with self.subTest(key=key), self.assertRaises(ValueError):
                state_file.decode(data, **{**IDENTITY, key: 'c' * 64})

    def test_invalid_content(self):
        data = state_file.encode(b'payload', **IDENTITY)
        for invalid in (b'', data[:10], data[:-1], data + b'\0',
                        b'\0' + data[1:], data[:8] + b'\x02' + data[9:],
                        data[:-1] + bytes([data[-1] ^ 1])):
            with self.subTest(data=invalid[:12]), self.assertRaises(ValueError):
                state_file.decode(invalid, **IDENTITY)
        with self.assertRaises(ValueError):
            state_file.encode(b'', **IDENTITY)
        with self.assertRaises(ValueError):
            state_file.encode(b'x', **{**IDENTITY, 'engine_sha256': 'bad'})

    def test_size_limit(self):
        with patch.object(state_file, 'MAX_PAYLOAD', 4):
            with self.assertRaises(ValueError):
                state_file.encode(b'12345', **IDENTITY)
            data = state_file.encode(b'1234', **IDENTITY)
            with patch.object(state_file, 'MAX_PAYLOAD', 3):
                with self.assertRaises(ValueError):
                    state_file.decode(data, **IDENTITY)

    def test_disk_roundtrip_and_failed_replace(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'slot.state'
            state_file.write_state(path, b'original', **IDENTITY)
            with patch.object(state_file.os, 'replace', side_effect=OSError('denied')):
                with self.assertRaises(OSError):
                    state_file.write_state(path, b'replacement', **IDENTITY)
            self.assertEqual(state_file.read_state(path, **IDENTITY), b'original')
            self.assertEqual(list(Path(tmp).iterdir()), [path])
            with path.open('ab') as stream:
                stream.write(b'extra')
            with self.assertRaises(ValueError):
                state_file.read_state(path, **IDENTITY)

    def test_oversized_declared_length(self):
        header = state_file.HEADER.pack(state_file.MAGIC, state_file.VERSION,
                                       bytes(32), bytes(32), state_file.MAX_PAYLOAD + 1, bytes(32))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'invalid.state'
            path.write_bytes(header)
            with self.assertRaises(ValueError):
                state_file.read_state(path, **IDENTITY)


class FixtureTests(unittest.TestCase):
    def test_deterministic_swf_structure(self):
        movie = build_fixture.movie()
        self.assertEqual(movie, build_fixture.movie())
        self.assertEqual(movie[:4], b'FWS\x08')
        self.assertEqual(struct.unpack_from('<I', movie, 4)[0], len(movie))
        rect_bits = 5 + 4 * (movie[8] >> 3)
        position = 8 + (rect_bits + 7) // 8
        rate, count = struct.unpack_from('<HH', movie, position)
        self.assertEqual((rate, count), (24 << 8, build_fixture.FRAMES))
        position += 4
        tags = []
        while position < len(movie):
            header, = struct.unpack_from('<H', movie, position)
            position += 2
            size = header & 63
            if size == 63:
                size, = struct.unpack_from('<I', movie, position)
                position += 4
            tags.append(header >> 6)
            position += size
        self.assertEqual(position, len(movie))
        self.assertEqual(tags.count(12), count)
        self.assertEqual(tags.count(1), count)
        self.assertEqual(tags[-1], 0)

    def test_expected_trace(self):
        lines = build_fixture.expected_trace().splitlines()
        self.assertEqual(lines[:4], ['FA_COUNTER=11', 'FA_ACCUMULATOR=1',
                                     'FA_COUNTER=14', 'FA_ACCUMULATOR=16'])
        self.assertEqual(lines[-2:], ['FA_COUNTER=32', 'FA_ACCUMULATOR=2266'])

    def test_generate_new_directory_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / 'fixture'
            build_fixture.generate(target)
            self.assertEqual((target / 'test.swf').read_bytes(), build_fixture.movie())
            self.assertEqual((target / 'test.toml').read_text(), 'num_ticks = 8\n')
            self.assertEqual((target / 'output.txt').read_text(), build_fixture.expected_trace())
            with self.assertRaises(FileExistsError):
                build_fixture.generate(target)


if __name__ == '__main__':
    unittest.main()
