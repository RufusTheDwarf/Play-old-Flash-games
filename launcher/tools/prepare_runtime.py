# SPDX-License-Identifier: GPL-3.0-or-later
"""Stage the exact official Ruffle desktop runtime for Windows."""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flasharchive import releases, runtime

PINNED_TAG = 'v0.8.0'
PINNED_SHA = '7833834077b76700dd69e01c0dbd8e7fce735235da555a59f9e83f27793bcf82'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tag', default=PINNED_TAG)
    parser.add_argument('--sha256', help='Required when overriding the default tag')
    parser.add_argument('--cache', type=Path, default=ROOT / '.build-cache' / 'engines')
    args = parser.parse_args()
    expected = args.sha256 or (PINNED_SHA if args.tag == PINNED_TAG else '')
    if not expected:
        parser.error('--sha256 is required for a different tag')
    asset = releases.engine_release(args.tag)
    if asset['sha'] != expected.lower():
        parser.error('The published asset SHA-256 differs from the build pin')
    folder = runtime.install_engine(
        asset, args.cache,
        lambda received, total: print(f'\rRuffle: {received * 100 // total:3d}%', end='', flush=True),
        activate=False,
    )
    bundled = ROOT / 'runtime'
    staging = ROOT / 'runtime.staging'
    if staging.exists():
        shutil.rmtree(staging)
    shutil.copytree(folder, staging)
    if bundled.exists():
        shutil.rmtree(bundled)
    staging.rename(bundled)
    print(f'\nRuffle {asset["tag"]} · SHA-256 {asset["sha"]}')


if __name__ == '__main__':
    main()
