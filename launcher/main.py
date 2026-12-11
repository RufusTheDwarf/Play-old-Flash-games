# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys

from flasharchive.ui import main

if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--build-check':
        from flasharchive.package_check import check_package
        raise SystemExit(check_package(Path(sys.argv[2])))
    raise SystemExit(main())
