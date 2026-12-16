# SPDX-License-Identifier: GPL-3.0-or-later
"""Read bounded SWF header metadata without running ActionScript."""

import lzma
import tempfile
import zlib
from contextlib import contextmanager
from pathlib import Path

MAX_PREFIX = 32


def movie_prefix(stream, signature):
    if signature == b'FWS':
        return stream.read(MAX_PREFIX)
    if signature == b'CWS':
        decoder = zlib.decompressobj()
    else:
        # SWF stores a compressed length and LZMA properties separately.
        properties = stream.read(9)
        if len(properties) < 9:
            raise ValueError('Truncated SWF LZMA header')
        dictionary = int.from_bytes(properties[5:9], 'little')
        if dictionary > 64 * 1024**2:
            raise ValueError('Oversized SWF LZMA dictionary')
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
        prefix = properties[4:] + b'\xff' * 8
        decoder.decompress(prefix, MAX_PREFIX)
    output = bytearray()
    # Only the prefix is needed. Bound both input and decoded output.
    for _ in range(16):
        block = stream.read(4096)
        if not block or len(output) >= MAX_PREFIX or decoder.eof:
            break
        output.extend(decoder.decompress(block, MAX_PREFIX - len(output)))
    return bytes(output)


def inspect_swf(path: Path) -> dict:
    with path.open('rb') as stream:
        header = stream.read(8)
        declared = int.from_bytes(header[4:8], 'little')
        if len(header) != 8 or header[:3] not in (b'FWS', b'CWS', b'ZWS') or not header[3] or declared < 14:
            raise ValueError('Invalid SWF movie header')
        try:
            prefix = movie_prefix(stream, header[:3])
        except (lzma.LZMAError, zlib.error) as exc:
            raise ValueError('Invalid compressed SWF header') from exc
    if not prefix:
        raise ValueError('Missing SWF movie body')
    bits = prefix[0] >> 3
    rect_size = (5 + 4 * bits + 7) // 8
    if len(prefix) < rect_size + 6:
        raise ValueError('Truncated SWF stage or first tag')
    rectangle = int.from_bytes(prefix[:rect_size], 'big') >> (rect_size * 8 - 5 - 4 * bits)
    coords = [0] * 4
    if bits:
        mask = (1 << bits) - 1
        for i in range(3, -1, -1):
            coord = rectangle & mask
            coords[i] = coord - (1 << bits) if coord & (1 << (bits - 1)) else coord
            rectangle >>= bits
    xmin, xmax, ymin, ymax = coords
    if xmax < xmin or ymax < ymin:
        raise ValueError('Invalid SWF stage rectangle')
    rate = int.from_bytes(prefix[rect_size:rect_size + 2], 'little') / 256
    tag = int.from_bytes(prefix[rect_size + 4:rect_size + 6], 'little')
    length = tag & 63
    offset = rect_size + 6
    if length == 63:
        if len(prefix) < offset + 4:
            raise ValueError('Truncated SWF tag length')
        length = int.from_bytes(prefix[offset:offset + 4], 'little')
        offset += 4
    if offset + length > declared - 8:
        raise ValueError('SWF tag extends beyond the declared movie length')
    result = {'swf_version': header[3], 'frame_rate': rate}
    if xmax > xmin and ymax > ymin:
        result.update(width=(xmax - xmin) / 20, height=(ymax - ymin) / 20)
    return result


def _inflate(source, body, signature, expected, check):
    if signature == b'CWS':
        decoder = zlib.decompressobj()
    else:
        properties = source.read(9)
        if len(properties) != 9 or int.from_bytes(properties[5:], 'little') > 64 * 1024**2:
            raise ValueError('Invalid SWF LZMA properties')
        decoder = lzma.LZMADecompressor(format=lzma.FORMAT_ALONE)
        compressed = source.seek(0, 2) - 17
        if int.from_bytes(properties[:4], 'little') != compressed:
            raise ValueError('SWF LZMA size mismatch')
        source.seek(17)
        decoder.decompress(properties[4:] + b'\xff' * 8)
    pending = b''
    while not decoder.eof:
        check()
        if not pending and getattr(decoder, 'needs_input', True):
            pending = source.read(65536)
            if not pending:
                raise ValueError('Truncated SWF compression stream')
        block = decoder.decompress(pending, 65536)
        pending = getattr(decoder, 'unconsumed_tail', b'')
        if body.tell() + len(block) > expected:
            raise ValueError('Expanded SWF exceeds its declared size')
        body.write(block)
    if body.tell() != expected or decoder.unused_data or source.read(1):
        raise ValueError('SWF compression size mismatch')


def check_tags(body, end, check):
    first = body.read(1)
    if not first:
        raise ValueError('Empty movie')
    body.seek((5 + 4 * (first[0] >> 3) + 7) // 8 - 1 + 2, 1)
    frames = int.from_bytes(body.read(2), 'little')
    seen = 0
    for i in range(2_000_000):
        if not i % 4096:
            check()
        tag = body.read(2)
        if len(tag) != 2:
            break
        code, length = divmod(int.from_bytes(tag, 'little'), 64)
        if length == 63:
            extended = body.read(4)
            if len(extended) != 4:
                break
            length = int.from_bytes(extended, 'little')
        if body.tell() + length > end:
            break
        if code == 0:
            if not length and body.tell() == end:
                if not seen or seen != frames:
                    raise ValueError(f'Invalid SWF frame count: declared {frames}, found {seen}')
                return
            break
        if code == 1:
            if length:
                raise ValueError(f'Invalid SWF ShowFrame payload length: {length}')
            seen += 1
        body.seek(length, 1)
    raise ValueError('Invalid SWF tag stream, frame count or end marker')


@contextmanager
def movie_body(path: Path, check=lambda: None):
    """Expose a bounded, decoded timeline without executing any ActionScript."""
    with path.open('rb') as source:
        header = source.read(8)
        end = int.from_bytes(header[4:], 'little')
        if header[:3] not in (b'FWS', b'CWS', b'ZWS') or not 14 <= end <= 512 * 1024**2:
            raise ValueError('Invalid or oversized movie')
        if header[:3] == b'FWS':
            if path.stat().st_size != end:
                raise ValueError('Uncompressed SWF size mismatch')
            yield source, end
        else:
            with tempfile.SpooledTemporaryFile(max_size=16 * 1024**2) as body:
                try:
                    _inflate(source, body, header[:3], end - 8, check)
                except (zlib.error, lzma.LZMAError) as exc:
                    raise ValueError('Invalid compressed movie') from exc
                body.seek(0)
                yield body, end - 8


def validate_movie(path: Path, check=lambda: None):
    """Validate the full top-level timeline of a distribution, without executing code."""
    metadata = inspect_swf(path)
    with movie_body(path, check) as (body, end):
        check_tags(body, end, check)
    return metadata
