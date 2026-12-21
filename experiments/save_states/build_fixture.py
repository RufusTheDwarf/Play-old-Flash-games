# SPDX-License-Identifier: GPL-3.0-or-later
"""Build an original AVM1 regression movie without an ActionScript compiler."""

import argparse
from pathlib import Path
from struct import pack

FRAMES = 8


def tag(code, data=b''):
    prefix = pack('<H', code * 64 + min(len(data), 63))
    return prefix + (pack('<I', len(data)) if len(data) >= 63 else b'') + data


def push(value):
    if isinstance(value, str):
        data = b'\x00' + value.encode('ascii') + b'\x00'
    else:
        data = b'\x07' + pack('<i', value)
    return b'\x96' + pack('<H', len(data)) + data


def set_variable(name, value):
    return push(name) + push(value) + b'\x1d'


def get_variable(name):
    return push(name) + b'\x1c'


def add(name, increment):
    return push(name) + get_variable(name) + push(increment) + b'\x47\x1d'


def trace(name, prefix):
    return push(prefix) + get_variable(name) + b'\x21\x26'


def rectangle(width, height):
    values = (0, width * 20, 0, height * 20)
    n = max(abs(value).bit_length() for value in values) + 1
    bits = f'{n:05b}' + ''.join(f'{value:0{n}b}' for value in values)
    bits += '0' * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, 'big')


def movie():
    body = rectangle(320, 200) + pack('<HH', 24 << 8, FRAMES)
    body += tag(69, bytes(4)) + tag(9, b'\x0a\x13\x2e')
    for frame in range(1, FRAMES + 1):
        if frame == 1:
            actions = set_variable('counter', 11)
            actions += set_variable('accumulator', 1)
        else:
            actions = add('counter', 3)
            # accumulator = accumulator * 2 + counter
            actions += (push('accumulator') + get_variable('accumulator') + push(2)
                        + b'\x0c' + get_variable('counter') + b'\x47\x1d')
        actions += trace('counter', 'FA_COUNTER=')
        actions += trace('accumulator', 'FA_ACCUMULATOR=')
        if frame == FRAMES:
            actions += b'\x07'  # Stop rather than reset on timeline wrap.
        body += tag(12, actions + b'\x00') + tag(1)
    body += tag(0)
    return b'FWS\x08' + pack('<I', len(body) + 8) + body


def expected_trace():
    counter, accumulator = 11, 1
    lines = []
    for frame in range(1, FRAMES + 1):
        if frame > 1:
            counter += 3
            accumulator = accumulator * 2 + counter
        lines.extend((f'FA_COUNTER={counter}', f'FA_ACCUMULATOR={accumulator}'))
    return '\n'.join(lines) + '\n'


def generate(target):
    target = Path(target)
    target.mkdir(parents=True, exist_ok=False)
    (target / 'test.swf').write_bytes(movie())
    (target / 'test.toml').write_text(f'num_ticks = {FRAMES}\n', encoding='utf-8')
    (target / 'output.txt').write_text(expected_trace(), encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', type=Path, help='New upstream regression test directory')
    args = parser.parse_args()
    generate(args.target)


if __name__ == '__main__':
    main()
