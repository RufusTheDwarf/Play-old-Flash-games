# SPDX-License-Identifier: GPL-3.0-or-later
"""Experimental transport for opaque engine snapshots. Not an emulator."""

import hashlib
import os
import re
import struct
import tempfile
from pathlib import Path

MAGIC = b'FASTATE\0'
VERSION = 1
MAX_PAYLOAD = 64 * 1024 * 1024
HEADER = struct.Struct('>8sB32s32sQ32s')


def _digest(value):
    if not isinstance(value, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', value):
        raise ValueError('Expected a SHA-256 digest')
    return bytes.fromhex(value)


def encode(payload, *, movie_sha256, engine_sha256):
    if not isinstance(payload, bytes) or not 0 < len(payload) <= MAX_PAYLOAD:
        raise ValueError('Invalid snapshot payload size')
    return HEADER.pack(
        MAGIC, VERSION, _digest(movie_sha256), _digest(engine_sha256),
        len(payload), hashlib.sha256(payload).digest(),
    ) + payload


def decode(data, *, movie_sha256, engine_sha256):
    if not isinstance(data, bytes) or len(data) < HEADER.size:
        raise ValueError('Incomplete state header')
    magic, version, movie, engine, size, digest = HEADER.unpack_from(data)
    if magic != MAGIC or version != VERSION:
        raise ValueError('Unsupported state format')
    if movie != _digest(movie_sha256):
        raise ValueError('State belongs to another SWF')
    if engine != _digest(engine_sha256):
        raise ValueError('State belongs to another engine build')
    if not 0 < size <= MAX_PAYLOAD or len(data) != HEADER.size + size:
        raise ValueError('Invalid snapshot payload length')
    payload = data[HEADER.size:]
    if hashlib.sha256(payload).digest() != digest:
        raise ValueError('Snapshot integrity check failed')
    return payload


def write_state(path, payload, *, movie_sha256, engine_sha256):
    data = encode(payload, movie_sha256=movie_sha256, engine_sha256=engine_sha256)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix='.part')
    temporary = Path(name)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def read_state(path, *, movie_sha256, engine_sha256):
    with Path(path).open('rb') as stream:
        header = stream.read(HEADER.size)
        if len(header) != HEADER.size:
            raise ValueError('Incomplete state header')
        size = HEADER.unpack(header)[4]
        if not 0 < size <= MAX_PAYLOAD:
            raise ValueError('Invalid snapshot payload length')
        data = header + stream.read(size + 1)
    return decode(data, movie_sha256=movie_sha256, engine_sha256=engine_sha256)
