# Flash Archive Launcher / Technical guide

Desktop Edition 0.1.0 runs on Windows x64. The compact library uses Qt Widgets with the palette in launcher/flasharchive/assets/dark.qss. The UI remembers favorites and uses workers for downloads, release checks and playback launch. It renders the cached catalog and local library immediately.

| Area | Source |
| --- | --- |
| Main window and commands | launcher/flasharchive/ui.py |
| Settings and Transfers views | launcher/flasharchive/widgets.py |
| HTTP, verification, catalog and installed SWFs | launcher/flasharchive/core.py |
| Temporary storage and Windows read-back | launcher/flasharchive/storage.py |
| Shared catalog validation | launcher/flasharchive/catalog_rules.py |
| JSON storage and settings recovery | launcher/flasharchive/state.py |
| Release selection and Authenticode | launcher/flasharchive/releases.py |
| Ruffle archive verification, activation and process launch | launcher/flasharchive/runtime.py |
| Windows metadata, installer and packaging | launcher/tools, launcher/installer and launcher/build.ps1 |

The catalog maintenance command and the launcher share the schema and URL rules. A cache is committed only after the schema, rights field, sizes, URLs and duplicates pass validation. The library uses staged files and atomic JSON commits. Content replacements receive a distinct file path so an interrupted metadata write leaves the old selection available.

One transfer can install at a time. A profile lock makes launcher writes single-instance. Runtime downloads go to a staging directory, with member names checked for Windows reserved names, collisions, traversal and symlinks before extraction. Version activation is a pointer update and retains previous files. Game processes receive an argument list, an isolated disk-backed SharedObject directory and a stable local save URL.

Read [build and storage details](../launcher/BUILD_FR.md) and the [test report](../launcher/TEST_REPORT.md).

## Dynamic collections

collections.py reads catalog/games.json from the GitHub Contents API on main and indexes stable catalog-X.Y.Z releases. It paginates the separate assets endpoint for every collection. Only uploaded SWFs with signed-off metadata matching the exact HTTPS asset URL, SHA-256, size and optional asset ID are eligible through GitHub. Draft and prerelease collections are skipped. Existing authorized external HTTPS entries retain their prior download path.

A successful refresh writes one atomic snapshot in the user catalog directory. Conditional ETag requests reuse validated bodies. Rate limits, partial pagination and invalid responses leave the previous snapshot intact. Runtime and launcher update checks use their own conventions and continue to enforce trusted Authenticode for executable launcher updates.

library_view.py groups installed files and approved entries under stable IDs, including imports with matching hashes. Discovery rows identify unknown releases, copies and mismatches. The UI keeps its compact layout, adds sorting and puts secondary metadata in the More details dialog. An update changes the selected SWF only after confirmation and verification. The previous SWF and save files stay on disk. The content may derive its own save key from the SWF path.

Official behavior for conditional requests and asset fields is documented by [GitHub REST API guidance](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api) and [Release assets](https://docs.github.com/en/rest/releases/assets).

## Collection independence and saved progress

See [Phase 04.1 / Phase 05](SAVES.md) for clean-profile behavior, save migration, backup operations and acceptance tests. The packaged launcher does not embed a game or review manifest.

## Phase acceptance

See [catalog synchronization](CATALOG_SYNC.md) and [saved progress](SAVES.md) for the separate acceptance procedures.
