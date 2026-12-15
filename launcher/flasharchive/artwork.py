# SPDX-License-Identifier: GPL-3.0-or-later
"""Decode verified PNG/JPEG artwork and size it for the library."""

from pathlib import Path

from PySide6.QtCore import QByteArray, QBuffer, QIODevice, QSize, Qt
from PySide6.QtGui import QIcon, QImage, QImageReader, QPainter, QPixmap

from . import core

THUMBNAIL_SIZE = QSize(58, 38)
PREVIEW_SIZE = QSize(640, 420)
MAX_PIXELS = 12_000_000


def decode(reader: QImageReader) -> QImage:
    reader.setDecideFormatFromContent(True)
    reader.setAutoTransform(True)
    size = reader.size()
    if (bytes(reader.format()) not in {b'png', b'jpeg'}
            or not size.isValid() or not 0 < size.width() * size.height() <= MAX_PIXELS):
        raise ValueError('Artwork must be a supported PNG or JPEG within the image limits')
    if size.width() > PREVIEW_SIZE.width() or size.height() > PREVIEW_SIZE.height():
        reader.setScaledSize(size.scaled(PREVIEW_SIZE, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        raise ValueError('The artwork could not be decoded')
    return image


def load(image: dict, progress, cancel, *, allow_download: bool) -> QImage | None:
    path = core.artwork_file(image, progress, cancel, allow_download=allow_download)
    return decode(QImageReader(str(path))) if path else None


def validate_bytes(content: bytes, name: str = '') -> tuple[int, int]:
    if not 0 < len(content) <= core.MAX_IMAGE:
        raise ValueError('Artwork is empty or larger than 4 MiB')
    buffer = QBuffer()
    buffer.setData(QByteArray(content))
    buffer.open(QIODevice.OpenModeFlag.ReadOnly)
    reader = QImageReader(buffer)
    reader.setDecideFormatFromContent(True)
    size = reader.size()
    if name and bytes(reader.format()) != (b'png' if name.endswith('.png') else b'jpeg'):
        raise ValueError(f'Image format differs: {name}')
    decode(reader)
    return size.width(), size.height()


def attach(game_sha: str, source: Path, kind='thumbnail') -> dict:
    with core.external_path(source).open('rb') as stream:
        content = stream.read(core.MAX_IMAGE + 1)
    validate_bytes(content)
    return core.save_local_artwork(game_sha, content, kind)


def icon(pixmap: QPixmap) -> QIcon:
    """Keep the title aligned for landscapes, portraits and the placeholder."""
    scaled = pixmap.scaled(
        THUMBNAIL_SIZE, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
    )
    frame = QPixmap(THUMBNAIL_SIZE)
    frame.fill(Qt.GlobalColor.transparent)
    painter = QPainter(frame)
    painter.drawPixmap((frame.width() - scaled.width()) // 2, (frame.height() - scaled.height()) // 2, scaled)
    painter.end()
    result = QIcon(frame)
    result.addPixmap(frame, QIcon.Mode.Selected)
    return result
