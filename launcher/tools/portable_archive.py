# SPDX-License-Identifier: GPL-3.0-or-later
"""Make a complete portable ZIP, retrying transient Windows file locks."""
import os
import sys
import time
import zipfile
from pathlib import Path

folder = Path(sys.argv[1])
archive = Path(sys.argv[2])
staging = archive.with_suffix('.zip.part')
try:
    for attempt in range(4):
        try:
            with zipfile.ZipFile(staging, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as output:
                for file in sorted(folder.rglob('*')):
                    if file.is_file():
                        output.write(file, file.relative_to(folder))
            os.replace(staging, archive)
            break
        except PermissionError:
            if attempt == 3:
                raise
            time.sleep(1 + attempt)
finally:
    staging.unlink(missing_ok=True)
