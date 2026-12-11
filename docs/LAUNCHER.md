# Launcher // Technical brief

Status: proposed architecture, implementation not started.

## Target

Windows 10/11 x64 desktop application. Python + PySide6 and PyInstaller are proposed for the first implementation. Ruffle Desktop remains a separately versioned dependency from its official upstream source. Check distribution obligations for all dependencies before shipping.

## Data flow

1. Load the last known valid catalog, or an embedded empty fallback.
2. Fetch the versioned JSON catalog over HTTPS and validate its schema.
3. Show only approved downloadable entries; never treat the review queue as a download source.
4. On an explicit install action, download to a temporary file under `%LOCALAPPDATA%\FlashArchive`, enforce a size limit, follow only allowed HTTPS redirects and verify the exact SHA-256 and size before atomic rename.
5. Launch an approved local SWF using Ruffle with a subprocess argument array, never a shell command constructed from remote data.
6. Preserve local game data and settings across updates. Uninstallation should distinguish game files from saves.

Use an allowlist for GitHub release URLs and approved external sources, validate the final redirect host, reject path traversal and arbitrary executable downloads. Keep runtime network access restricted where feasible; emulation is not a guarantee of safety. Support cancellation, timeout, retry, partial-file cleanup and a clear offline state.

A catalog fetched from the same hosting origin as the payload protects against accidental corruption when checksums are verified, but does not protect against a compromised maintainer account. Future releases should authenticate the catalog or use verified attestations and pin trusted release versions.

## First milestone

Catalog loading, search, one download at a time, progress, SHA-256 checks, local import and Ruffle launch. No account, no telemetry, no backend, no automatic execution of downloaded programs. Defer self-updates, batch scheduling and more complex multi-file games until after the basic flow is tested.
