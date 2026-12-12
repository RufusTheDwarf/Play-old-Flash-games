# SPDX-License-Identifier: GPL-3.0-or-later
"""Original Flash Archive mini-games. Source and generated media under GPL-3.0-or-later.

Run with Python and PySide6 on Windows. No assets, fonts or code are downloaded.
Each stop frame has its own bitmap and clickable SWF hit regions.
"""
import argparse
import hashlib
import json
from math import sin
from pathlib import Path
import random
from struct import pack
import zlib

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QFont, QGuiApplication, QImage, QLinearGradient,
                           QPainter, QPen, QPolygonF)

WIDTH, HEIGHT = 640, 420
GAMES = {
    'orbit-scout': ('Orbit Scout', 'Find the one planet whose rings tilt the other way in each of five star fields.'),
    'summit-sums': ('Summit Sums', 'Pick the missing number to climb five mountain passes. A wrong step restarts the climb.'),
}
LICENSE = 'Original Flash Archive work, GPL-3.0-or-later. See build_demo.py and LICENSE.txt in this release.'


def rect_bits(*values):
    n = max(abs(i).bit_length() for i in values) + 1
    return f'{n:05b}' + ''.join(f'{i % (1 << n):0{n}b}' for i in values)


def binary(bits):
    bits += '0' * (-len(bits) % 8)
    return int(bits, 2).to_bytes(len(bits) // 8, 'big')


def tag(code, data=b''):
    prefix = pack('<H', code * 64 + min(len(data), 63))
    return prefix + (pack('<I', len(data)) if len(data) >= 63 else b'') + data


def shape(number, width, height, bitmap=None):
    w, h = width * 20, height * 20
    # One fill, no strokes. Use a clipped unsmoothed bitmap or a solid hit region.
    matrix = binary('1' + rect_bits(20 << 16, 20 << 16) + '000000')
    fill = b'\x41' + pack('<H', bitmap) + matrix if bitmap else b'\x00\xff\xff\xff\xff'
    edges = '000111' + rect_bits(0, 0) + '01'
    for axis, delta in ((0, w), (1, h), (0, -w), (1, -h)):
        n = abs(delta).bit_length() + 1
        edges += f'11{n - 2:04b}0{axis}{delta % (1 << n):0{n}b}'
    return tag(32, pack('<H', number) + binary(rect_bits(0, w, 0, h)) +
               b'\x01' + fill + b'\x00\x10' + binary(edges + '000000'))


def movie(frames):
    output = bytearray(binary(rect_bits(0, WIDTH * 20, 0, HEIGHT * 20)))
    output += pack('<HH', 24 << 8, len(frames)) + tag(69, bytes(4)) + tag(9, b'\x0a\x13\x2e')
    number, previous = 1, 0
    for image, buttons in frames:
        for depth in range(1, previous + 1):
            output += tag(28, pack('<H', depth))
        # Lossless2 stores premultiplied ARGB. All scene pixels are opaque.
        rgba = image.convertToFormat(QImage.Format.Format_RGBA8888)
        raw = bytes(rgba.constBits())
        argb = bytearray(len(raw))
        for lane in range(4):
            argb[lane::4] = raw[(lane - 1) % 4::4]
        output += tag(36, pack('<HBHH', number, 5, WIDTH, HEIGHT) + zlib.compress(argb, 9))
        output += shape(number + 1, WIDTH, HEIGHT, number)
        output += tag(4, pack('<HH', number + 1, 1) + b'\x00')
        number += 2
        for depth, (x, y, width, height, target) in enumerate(buttons, 2):
            output += shape(number, width, height)
            record = b'\x08' + pack('<HH', number, 1) + b'\x00\x00'
            goto = b'\x81\x02\x00' + pack('<H', target) + b'\x07\x00'
            output += tag(7, pack('<H', number + 1) + record + goto)
            output += tag(4, pack('<HH', number + 1, depth) + binary('00' + rect_bits(20 * x, 20 * y)))
            number += 2
        previous = len(buttons) + 1
        output += tag(12, b'\x07\x00') + tag(1)
    output += tag(0)
    return b'FWS\x08' + pack('<I', len(output) + 8) + output


def scene(game, level):
    orbit = game == 'orbit-scout'
    image = QImage(WIDTH, HEIGHT, QImage.Format.Format_RGB32)
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    rng = random.Random(31)
    white, accent = '#fff8df', '#ffce58' if orbit else '#ffec83'
    ink = '#132349' if orbit else '#113b46'
    gradient = QLinearGradient(0, 0, 0, 420)
    gradient.setColorAt(0, QColor('#090f35' if orbit else '#b44253'))
    gradient.setColorAt(1, QColor('#423574' if orbit else '#ffcb75'))
    painter.fillRect(image.rect(), gradient)
    buttons = []

    def label(x, y, text, size, color=white):
        font = QFont('Segoe UI')
        font.setWeight(QFont.Weight.Black)
        font.setPixelSize(size)
        painter.setFont(font)
        painter.setPen(QColor(color))
        painter.drawText(QRectF(x - 320, y - 55, 640, 110), Qt.AlignmentFlag.AlignCenter, text)

    def panel(x, y, w, h, color, radius=12):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawRoundedRect(QRectF(x, y, w, h), radius, radius)

    def disk(x, y, r, color):
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(color))
        painter.drawEllipse(QPointF(x, y), r, r)

    def planet(x, y, r, angle, hue):
        painter.save()
        painter.translate(x, y)
        painter.rotate(angle)
        disk(0, 0, r + 4, '#101433')
        disk(0, 0, r, hue)
        disk(-r * .18, -r * .4, r * .24, '#42ffffff')
        disk(r * .4, -r * .21, r * .08, '#65ffffff')
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor(white), max(3, r * .13)))
        painter.drawArc(QRectF(-1.55*r, -.38*r, 3.1*r, .76*r), 55*16, -290*16)
        painter.restore()

    if orbit:
        for _ in range(155):
            disk(rng.randrange(WIDTH), rng.randrange(HEIGHT), rng.choice([.6, 1, 1.6]), '#92b9e7')
        for x, y in ((82, 111), (582, 316), (516, 69), (131, 350)):
            panel(x - 6, y - 1, 12, 2, accent)
            panel(x - 1, y - 6, 2, 12, accent)
    else:
        disk(490, 158, 102, '#ffdf94')
        for y, color in ((257, '#91425a'), (310, '#513454'), (380, '#133c49')):
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(color))
            ridge = [QPointF(x, y - rng.randrange(20, 140) + abs(300-x)*.16)
                     for x in range(0, 681, 68)]
            painter.drawPolygon(QPolygonF(ridge + [QPointF(680, 420), QPointF(0, 420)]))
        for x in range(0, 654, 14):
            y = 382 + sin(x / 48) * 10
            painter.drawPolygon(QPolygonF([QPointF(x - 13, 420), QPointF(x + 13, 420),
                                           QPointF(x, y - rng.randrange(30))]))
    if level in (0, 6):
        if orbit:
            planet(320, 110, 67, -24, '#48c6ce')
            planet(151, 135, 13, 36, '#ec6b62')
            disk(448, 65, 9, accent)
        else:
            panel(318, 50, 5, 101, ink)
            panel(323, 50, 68, 37, accent, 4)
            label(357, 67, '+', 28, ink)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(ink))
            painter.drawPolygon(QPolygonF([QPointF(217, 190), QPointF(320, 103), QPointF(432, 190)]))
            painter.setBrush(QColor(white))
            painter.drawPolygon(QPolygonF([QPointF(277, 139), QPointF(320, 103), QPointF(366, 139),
                                           QPointF(338, 134), QPointF(321, 152), QPointF(305, 131)]))
        title = GAMES[game][0].upper() if level == 0 else 'ALL FIVE CLEAR!'
        label(320, 223, title, 58, ink)
        label(320, 217, title, 58)
        label(320, 274, 'F I N D   T H E   O D D   O R B I T' if orbit else 'F I L L   T H E   G A P', 16)
        panel(217, 320, 206, 58, ink)
        panel(217, 313, 206, 58, accent)
        label(320, 340, 'PLAY' if not level else 'PLAY AGAIN', 24, ink)
        buttons.append((217, 313, 206, 65, 1))
    else:
        label(320, 35, 'SPOT THE REVERSED RINGS' if orbit else 'FIND THE MISSING NUMBER', 23)
        for n in range(5):
            panel(231 + n * 37, 67, 30, 6, accent if n < level else '#66163356', 3)
        if orbit:
            cols, rows = [(3, 2), (4, 2), (4, 3), (5, 3), (6, 4)][level - 1]
            odd = (1, 6, 4, 13, 16)[level - 1]
            for j in range(cols * rows):
                x = int(57 + 526 * ((j % cols) + .5) / cols)
                y = int(85 + 300 * ((j // cols) + .5) / rows)
                radius = int(min(138 / cols, 77 / rows))
                planet(x, y, radius, (1 if j == odd else -1) * (32 - 3 * level),
                       rng.choice(('#ea695e', '#53bdd2', '#9e84e8', '#f29e52')))
                buttons.append((x-2*radius, y-radius-12, 4*radius, radius*2+24, level+1 if j == odd else 0))
        else:
            a, b, choices = [(3, 5, (4, 5, 6)), (7, 6, (6, 9, 5)), (15, 9, (7, 8, 9)),
                             (26, 18, (18, 16, 14)), (38, 27, (23, 27, 29))][level - 1]
            label(320, 161, f'{a} + ? = {a+b}', 60, ink)
            label(320, 156, f'{a} + ? = {a+b}', 60)
            for j, choice in enumerate(choices):
                x = 96 + j * 158
                panel(x, 252, 132, 85, ink)
                panel(x, 245, 132, 85, accent)
                label(x + 66, 285, str(choice), 39, ink)
                buttons.append((x, 245, 132, 92, level+1 if choice == b else 0))
    painter.end()
    return image, buttons


def generate(folder):
    folder.mkdir(parents=True)
    entries = []
    for game, (title, description) in GAMES.items():
        frames = [scene(game, level) for level in range(7)]
        path = folder / (game + '.swf')
        payload = movie(frames)
        path.write_bytes(payload)
        roles = {}
        for role, index in (('thumbnail', 0), ('gameplay', 2)):
            image = frames[index][0]
            location = folder / 'catalog' / 'images' / game / (role + '.png')
            location.parent.mkdir(parents=True, exist_ok=True)
            if not image.save(str(location)):
                raise OSError('Could not save game artwork')
            roles[role] = dict(path=location.relative_to(folder).as_posix(),
                               sha256=hashlib.sha256(location.read_bytes()).hexdigest(),
                               source=f'Original movie frame {index + 1}', rights_evidence=LICENSE)
        entries.append(dict(id=game, title=title, developer='Flash Archive', file=path.name,
                            swf_sha256=[hashlib.sha256(payload).hexdigest()], images=roles,
                            reuse_rights='authorized', rights=dict(status='authorized', evidence=LICENSE),
                            details=dict(category='Observation' if game == 'orbit-scout' else 'Puzzle',
                                         publisher='Flash Archive', year=2026, description=description),
                            game_version='1.0.0', compatibility=dict(status='unknown'), offline='unknown'))
    (folder / 'batch.json').write_text(json.dumps(dict(schema_version=1, games=entries), indent=2), 'utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    app = QGuiApplication([])
    generate(parser.parse_args().output)
