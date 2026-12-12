# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a portable private artwork pack from reviewed metadata and original images."""

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'launcher'))
from flasharchive import artwork, artwork_pack, core


def prepare(manifest_path: Path, target: Path):
    manifest = json.loads(manifest_path.read_text('utf-8'))
    if manifest['schema_version'] != 1:
        raise ValueError('Unsupported artwork manifest version')
    root = manifest_path.resolve().parent
    if target.exists():
        raise FileExistsError(f'Choose a new output filename: {target}')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as directory:
        temporary = Path(directory) / 'pack.zip'
        with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as archive:
            ids = set()
            for game in manifest['games']:
                if game['id'] in ids or not core.ID.fullmatch(game['id']):
                    raise ValueError('Invalid or duplicate game ID')
                ids.add(game['id'])
                for role, image in game['images'].items():
                    name = image['path']
                    if role not in artwork_pack.ROLES or name not in [
                            f"catalog/images/{game['id']}/{role}.{ext}" for ext in ('png', 'jpg', 'jpeg')]:
                        raise ValueError('Unexpected image member name')
                    path = (root / name).resolve()
                    if not path.is_relative_to(root):
                        raise ValueError('Image outside pack directory')
                    with path.open('rb') as stream:
                        data = stream.read(core.MAX_IMAGE + 1)
                    width, height = artwork.validate_bytes(data, name)
                    calculated = dict(width=width, height=height, size_bytes=len(data),
                                      sha256=hashlib.sha256(data).hexdigest())
                    if any(image.get(k, v) != v for k, v in calculated.items()):
                        raise ValueError(f'Reviewed image changed: {name}')
                    image.update(calculated)
                    archive.writestr(zipfile.ZipInfo(name), data)
                artwork_pack.validate_game(game)
            archive.writestr(zipfile.ZipInfo(artwork_pack.MANIFEST),
                             json.dumps(manifest, ensure_ascii=False, indent=2).encode('utf-8'))
            artwork_pack.members(archive)
        # Exclusive creation also protects an existing pack if another builder finishes first.
        with target.open('xb') as output, temporary.open('rb') as source:
            try:
                shutil.copyfileobj(source, output)
            except OSError:
                output.close()
                target.unlink(missing_ok=True)
                raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    prepare(args.manifest, args.output)
