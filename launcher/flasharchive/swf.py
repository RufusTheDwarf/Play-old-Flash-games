# SPDX-License-Identifier: GPL-3.0-or-later
"""Read bounded SWF header metadata without running ActionScript."""

import lzma
import zlib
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
