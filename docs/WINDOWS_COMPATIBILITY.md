# Windows compatibility

## Why the alias test failed

A local SWF has a 70-character ID, `local-` plus 64 hexadecimal digits. The old launcher used it both in the physical save directory and in the file URL passed to Ruffle. [Ruffle 0.8.0](https://github.com/ruffle-rs/ruffle/blob/v0.8.0/core/src/shared_object.rs) uses the URL path under `localhost` for the default SharedObject key. Even `game.swf` is a directory in that key.

With a 47-unit temporary root, the old directory measured 254 UTF-16 units. Creating it with Python 3.14.11 on Windows build 26200 raised WinError 206. Adding `progress.sol` brought the total to 267. The same test now uses 153 and 166 respectively. The original alias test still writes and compares both copies.

The engine and launcher can see different results. During a restricted Windows run, the pinned Ruffle wrote a 57-byte SOL at a 290-unit path. Python could read it using an extended path, while an ordinary stat failed. An apparently empty backup could therefore miss real progress. [Saved progress](SAVES.md) explains how the launcher reads old SOL trees and publishes checked copies.

## Path budget

[Microsoft's Win32 guide](https://learn.microsoft.com/en-us/windows/win32/fileio/maximum-file-path-limitation) describes the 260-unit limit including the terminator and the extra space needed for directory creation. Flash Archive budgets 259 visible UTF-16 units for ordinary files and 247 for created directories. [CPython's Windows support](https://docs.python.org/3.14/using/windows.html#removing-the-max-path-limitation) depends on the machine configuration. The launcher uses absolute extended paths only for internal save operations, including old files, staging and recovery. The player, Qt and file dialogs receive ordinary paths. No registry change, drive alias or administrator access is needed.

The table counts the leading separator and everything after the profile root `%LOCALAPPDATA%\FlashArchive`. Add the actual length of that root. The example uses 43 units. Rows with variable inputs specify the input used.

| Profile path | Added units | Example total |
| --- | ---: | ---: |
| Local import, full ID and `game.swf` | 86 | 129 |
| 100-character catalog ID and `game.json` | 117 | 160 |
| Same ID and a 64-digit revision filename ending in `.swf` | 176 | 219 |
| Same ID and a temporary download ending in `.part` | 124 | 167 |
| Local `progress.sol`, old / new | 220 / 119 | 263 / 162 |
| 100-character catalog ID and new `progress.sol` | 168 | 211 |
| Local / maximum catalog ID recovery ZIP | 105 / 154 | 148 / 197 |
| Restore stage and default `progress.sol` | 107 | 150 |
| Catalog snapshot / rotated log / corrupt settings copy | 21 / 20 / 55 | 64 / 63 / 98 |
| Cached / private thumbnail or screenshot | 86 / 93 | 129 / 136 |
| Ruffle v0.8.0 version metadata / staged player | 69 / 75 | 112 / 118 |
| Ruffle preferences / v0.1.0 launcher update download | 31 / 49 | 74 / 92 |

SWFs choose their own object names. Legacy URLs may also contain encoded profile paths. These inputs, future runtime releases, redirected roots and user-selected locations have no single fixed maximum. Backups limit relative names to 1,024 characters, 40 components and 200 UTF-16 units per component, with up to 4,096 files, 64 MiB per file and 256 MiB total. Do not assume Explorer can manage every historical path. Use a shorter accessible location for an external SWF or ZIP if the launcher reports an unsupported path. Do not move individual SOL files between game folders.

## Build and install

Run this from a trusted checkout or extracted source ZIP on Windows x64.

~~~powershell
powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause
~~~

If execution is denied, inspect `Get-ExecutionPolicy -List` and use an approved source location or your organization's build environment. The command wrapper respects policy. The build verifies bootstrap installer hashes and publisher signatures. It also checks the upstream Ruffle ZIP digest against the pin. Internet access is required for a fresh build.

The pinned PySide6 wheel adds up to 143 units below `launcher` in the default virtual environment. PyInstaller work files and logs added 71 and 57 in the measured checkout. For a launcher path over 95 units, the build uses a private temporary workspace for the environment and caches. The output still goes to `launcher/dist`. The longest measured output adds 105 units, so the build asks for a shorter source location above 154 units. A source ZIP extracted without Git metadata built successfully with a 136-unit launcher path and a 241-unit output file.

Keep the entire [PyInstaller one-folder bundle](https://pyinstaller.org/en/stable/operating-mode.html) together. The interpreter, [Qt platform plugin](https://doc.qt.io/qt-6/windows-deployment.html), assets, notices and Ruffle are part of it. The package check launches the frozen application, exercises save recovery, loads the store fixture and checks the player. The longest file adds 87 units to the installation directory. Setup accepts a directory up to 172 units and uses [Inno Setup's lowest privilege mode](https://jrsoftware.org/inno-setup/documentation/topic_setup_privilegesrequired.htm). The default is `%LOCALAPPDATA%\Programs\FlashArchive`.

## Reproduce a restricted run

1. Use a disposable Windows 11 x64 standard account. Record `Get-ExecutionPolicy -List` and run `python launcher/tools/check_windows_paths.py` with the build interpreter. The build runs it automatically.
2. Check both the reported registry value and the observed 254-unit directory probe. Only a rejected operation with error 206 demonstrates the restriction. A permissive CI runner still checks fixed path budgets and real file operations. Never change the host policy for a test.
3. Build from the clone and an extracted ZIP with spaces and accents. On a fresh VM also exercise both prerequisite installers. Keep the setup, portable archive, report and checksum file together.
4. Follow the [installer checklist](WINDOWS_DESKTOP.md) and [save acceptance steps](SAVES.md). Verify with a real game that writes progress, including after a restart and a compatible update. Repeat on an actual redirected profile. Simulated network and disk failures do not demonstrate behavior on every network share or full volume.
