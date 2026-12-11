# SPDX-License-Identifier: GPL-3.0-or-later
"""Editable pixel-art source for the launcher and installer."""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'flasharchive/assets'
INSTALLER = ROOT / 'installer'
AMBER = '#ffb453'
ORANGE = '#e87a35'
RED = '#a22f21'
INK = '#141414'


def cartridge():
    icon = Image.new('RGBA', (32, 32))
    draw = ImageDraw.Draw(icon)
    draw.rectangle((3, 3, 28, 28), fill='#100e0d')
    draw.rectangle((4, 4, 27, 26), fill='#403a36')
    draw.line((4, 26, 4, 4, 27, 4), fill='#8b8176')
    draw.rectangle((7, 7, 24, 20), fill='#161311')
    draw.rectangle((8, 8, 23, 19), fill=RED)
    draw.rectangle((9, 9, 22, 10), fill=ORANGE)
    draw.polygon([(17, 9), (21, 9), (16, 14), (20, 14), (10, 19), (14, 14), (11, 14)], fill='#ffe09a')
    for y in (23, 25):
        draw.line((8, y, 23, y), fill=INK)
    for x in (9, 12, 15, 18, 21):
        draw.rectangle((x, 28, x + 1, 30), fill='#c28d36')
    return icon


def pixel_scale(image, size):
    return image.resize(size, Image.Resampling.NEAREST)


def crt(draw, x, y):
    def box(x1, y1, x2, y2, color, outline=None):
        draw.rectangle((x+x1, y+y1, x+x2, y+y2), fill=color, outline=outline)

    box(9, 54, 59, 64, '#121111')
    box(18, 52, 49, 61, '#514337')
    box(13, 60, 54, 64, '#8b7460')
    box(0, 2, 66, 54, '#171311')
    box(1, 0, 63, 52, '#625044', '#aa8e70')
    box(4, 3, 60, 46, '#27221e', '#2f261f')
    box(7, 6, 57, 43, '#3b2721')
    for scan in range(9, 43, 3):
        draw.line((x+9, y+scan, x+55, y+scan), fill='#513226')
    box(50, 48, 54, 49, '#332b24')
    box(56, 48, 58, 49, AMBER)
    draw.polygon([(x+a, y+b) for a, b in [(34, 10), (46, 10), (33, 22), (43, 22),
                 (22, 38), (28, 25), (21, 25)]], fill=AMBER)


def wizard_art(icon):
    artwork = Image.new('RGB', (164, 314), INK)
    draw = ImageDraw.Draw(artwork)
    for y in range(0, 314, 2):
        draw.line((0, y, 163, y), fill='#1b1917')
    draw.rectangle((6, 7, 157, 307), outline='#705142')
    draw.rectangle((10, 11, 153, 303), outline='#49382e')
    draw.rectangle((0, 0, 163, 3), fill=ORANGE)
    draw.rectangle((0, 310, 163, 313), fill=RED)
    for x, y in [(16, 18), (147, 18), (16, 296), (147, 296)]:
        draw.rectangle((x-1, y-1, x+1, y+1), fill='#967758')
    for y in (71, 193, 211):
        draw.line((15, y, 148, y), fill='#554037')
        draw.line((15, y+2, 148, y+2), fill='#30261f')
    draw.text((82, 35), 'FLASH ARCHIVE', fill=AMBER, anchor='mt', font_size=17)
    draw.text((82, 55), 'DESKTOP EDITION', fill='#ded1bb', anchor='mt', font_size=11)
    draw.rectangle((27, 99, 137, 180), fill='#2b211b', outline='#5c4233')
    for i in range(5):
        draw.line((31, 153 + i*4, 132, 153 + i*4), fill='#634633')
    crt(draw, 38, 105)
    cart = pixel_scale(icon, (46, 46))
    artwork.paste(cart, (91, 143), cart)
    for i in range(5):
        draw.rectangle((40+i*19, 201, 44+i*19, 204), fill=ORANGE if i < 3 else '#594336')
    draw.text((82, 245), 'Created by', fill='#ded1bb', anchor='mt', font_size=12)
    draw.text((82, 263), 'ONLYRUTSUU', fill=AMBER, anchor='mt', font_size=15)
    pixel_scale(artwork, (328, 628)).save(INSTALLER / 'wizard.bmp')

    # The finish panel shows the archive disk completing its write operation.
    finish = artwork.copy()
    final = ImageDraw.Draw(finish)
    final.rectangle((17, 83, 146, 184), fill='#1b1917')
    final.rectangle((25, 109, 138, 165), fill='#342923', outline='#97735a')
    final.line((27, 111, 136, 111), fill='#bd9773')
    final.rectangle((30, 118, 132, 149), fill='#151311', outline='#554236')
    final.rectangle((35, 121, 127, 144), fill='#2c221b', outline='#635041')
    final.rectangle((48, 154, 89, 158), fill='#191512')
    for x in (111, 117, 123):
        final.rectangle((x, 154, x + 2, 156), fill=AMBER)
    final.line((73, 133, 80, 140, 94, 125), fill=AMBER, width=3)
    for x in range(40, 118, 19):
        final.rectangle((x, 201, x + 4, 204), fill=AMBER)
    pixel_scale(finish, (328, 628)).save(INSTALLER / 'wizard-finish.bmp')


    banner = Image.new('RGB', (164, 44), INK)
    ink = ImageDraw.Draw(banner)
    ink.rectangle((0, 0, 163, 43), outline='#6c5140')
    ink.rectangle((0, 41, 163, 43), fill=ORANGE)
    banner.paste(icon, (7, 4), icon)
    ink.text((43, 10), 'FLASH ARCHIVE', fill=AMBER, font_size=13)
    ink.text((43, 25), 'DESKTOP EDITION', fill='#ded1bb', font_size=9)
    pixel_scale(banner, (328, 88)).save(INSTALLER / 'wizard-banner.bmp')

    small = Image.new('RGB', (55, 55), INK)
    mark = pixel_scale(icon, (46, 46))
    small.paste(mark, (4, 4), mark)
    small.save(INSTALLER / 'wizard-small.bmp')

    splash = Image.new('RGB', (384, 180), INK)
    ink = ImageDraw.Draw(splash)
    ink.rectangle((0, 0, 383, 179), outline='#634633')
    ink.rectangle((0, 176, 383, 179), fill=RED)
    crt(ink, 26, 52)
    ink.text((114, 62), 'FLASH ARCHIVE', fill=AMBER, font_size=27)
    ink.text((115, 101), 'Created by Onlyrutsuu', fill='#eeeeee', font_size=16)
    splash.save(ASSETS / 'splash.png')


def navigation_art():
    for name in ('library', 'disk', 'star', 'download', 'tools'):
        image = Image.new('RGBA', (16, 16))
        icon = ImageDraw.Draw(image)
        if name == 'library':
            icon.rectangle((2, 2, 13, 13), fill='#4d4336', outline=AMBER)
            for y in (5, 8, 11):
                icon.line((4, y, 11, y), fill='#f3dec0')
        elif name == 'disk':
            icon.polygon([(2, 2), (11, 2), (13, 4), (13, 13), (2, 13)], fill='#a9693c', outline=AMBER)
            icon.rectangle((4, 3, 10, 6), fill=INK)
            icon.rectangle((5, 9, 10, 12), fill='#f3dec0')
        elif name == 'star':
            icon.polygon([(7, 1), (9, 5), (14, 6), (10, 9), (11, 14),
                          (7, 11), (3, 14), (4, 9), (0, 6), (5, 5)], fill=AMBER, outline='#b85e24')
        elif name == 'download':
            icon.polygon([(6, 1), (9, 1), (9, 6), (13, 6), (7, 12), (2, 6), (6, 6)], fill=AMBER)
            icon.line((2, 11, 2, 14, 13, 14, 13, 11), fill=ORANGE)
        else:
            icon.line((4, 12, 10, 6), fill=AMBER, width=4)
            icon.arc((6, 0, 15, 9), start=0, end=270, fill=ORANGE, width=3)
        image.save(ASSETS / f'{name}.png')


if __name__ == '__main__':
    mark = cartridge()
    large = pixel_scale(mark, (256, 256))
    large.save(ASSETS / 'logo.png')
    large.save(ASSETS / 'flasharchive.ico', sizes=[(16,16), (24,24), (32,32), (48,48), (64,64), (128,128), (256,256)])
    wizard_art(mark)
    navigation_art()
