# Flash Archive Launcher / Technical guide

Desktop Edition 0.1.0 runs on Windows x64. The compact library uses Qt Widgets with the palette in launcher/flasharchive/assets/dark.qss. The UI remembers favorites and uses workers for downloads, release checks and playback launch. It renders the cached catalog and local library immediately.

| Area | Source |
| --- | --- |
| Main window and commands | launcher/flasharchive/ui.py |
| Settings and Transfers views | launcher/flasharchive/widgets.py |
| HTTP, verification, catalog and installed SWFs | launcher/flasharchive/core.py |
| Shared catalog validation | launcher/flasharchive/catalog_rules.py |
| JSON storage and settings recovery | launcher/flasharchive/state.py |
| Release selection and Authenticode | launcher/flasharchive/releases.py |
| Ruffle archive verification, activation and process launch | launcher/flasharchive/runtime.py |
| Windows metadata, installer and packaging | launcher/tools, launcher/installer and launcher/build.ps1 |

The catalog maintenance command and the launcher share the schema and URL rules. A cache is committed only after the schema, rights field, sizes, URLs and duplicates pass validation. The library uses staged files and atomic JSON commits. Content replacements receive a distinct file path so an interrupted metadata write leaves the old selection available.

One transfer can install at a time. A profile lock makes launcher writes single-instance. Runtime downloads go to a staging directory, with member names checked for Windows reserved names, collisions, traversal and symlinks before extraction. Version activation is a pointer update and retains previous files. Game processes receive an argument list and a stable local save path.

Read [build and storage details](../launcher/BUILD_FR.md) and the [test report](../launcher/TEST_REPORT.md).
