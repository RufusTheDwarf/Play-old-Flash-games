# SPDX-License-Identifier: GPL-3.0-or-later
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from flasharchive import APP_NAME, COPYRIGHT, EDITION, NAME, PUBLISHER, VERSION

numbers = tuple(map(int, VERSION.split('.'))) + (0,)
properties = {
    'CompanyName': PUBLISHER,
    'FileDescription': APP_NAME,
    'FileVersion': VERSION,
    'InternalName': 'FlashArchive',
    'LegalCopyright': COPYRIGHT,
    'OriginalFilename': 'FlashArchive.exe',
    'ProductName': NAME,
    'ProductVersion': VERSION,
    'Comments': EDITION,
}
strings = ',\n'.join(f'    StringStruct({key!r}, {value!r})' for key, value in properties.items())
text = f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}, mask=0x3f, flags=0x0,
                    OS=0x40004, fileType=0x1, subtype=0, date=(0,0)),
  kids=[StringFileInfo([StringTable('040904B0', [
{strings}])]), VarFileInfo([VarStruct('Translation', [1033,1200])])])"""
(ROOT / 'installer/version.txt').write_text(text, encoding='utf-8')
print(VERSION)
