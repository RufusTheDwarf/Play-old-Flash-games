# Windows Desktop // Dynamic Store & Installer

This is the Windows finalization checkpoint of Phase 15. Linux, Web, accounts, friends, Rust and universal save states are not part of this checkpoint.

## Store

The repository remains the single source of approved game metadata. The launcher reads `catalog/games.json` and `catalog/review-queue.json` from the public main branch, then verifies uploaded SWF assets from stable `catalog-X.Y.Z` releases. A release asset alone is not permission to distribute a game. The review queue is descriptive.

```mermaid
flowchart LR
    A[GitHub approved catalog] --> D[Conditional background requests]
    B[Stable release assets] --> D
    C[Review queue] --> D
    D --> E[Validate complete snapshot]
    E --> F[Atomic local cache]
    F --> G[Store and installed library]
    G --> H[Confirmed verified game download]
```

A fresh installed launcher contains the schema, not a bundled copy of the games list. Start it while connected to fetch the first catalog. An existing profile opens with its last valid catalog and local games, even without the repository checkout.

In Settings, choose the catalog refresh interval independently of launcher and Ruffle update checks. The default is five minutes after completion of the preceding refresh. Available intervals are 5, 10, 15, 30 and 60 minutes, or manual-only after startup. The Refresh Catalog action (F5) remains available. There is never more than one catalog request job. Automatic refresh is deferred during a local library or save operation. Identical snapshots do not rewrite the cache or rebuild the table. Changes preserve search, selected game if still present, navigation and scroll position where possible.

Conditional requests reuse ETags. Failure retains the validated catalog and installed games. Automatic retries after failures wait at least 15, then 30, then 60 minutes (or the configured interval if longer). A rate-limit response defers further catalog requests for at least one hour and honors numeric Retry-After and X-RateLimit-Reset deadlines if longer. The cooldown is held in the current launcher session. It does not replace upstream quota management and does not control separate Ruffle or launcher update requests.

A new revision is an update offer, never an automatic SWF replacement. Metadata changes alone do not replace existing SWFs or saves. The user confirms an update. The current install path retains the previous SWF and uses the logical game ID for saves. The manifest must match the approved file URL, size, digest and optional asset ID before installation; the downloaded bytes are validated before committing the local game record.

## Publish a collection change

Use the existing catalog contribution tooling in scripts/prepare_game.py and the procedure in [RELEASES.md](RELEASES.md). Publish only authorized files, including the actual SWF and approved artwork assets; generate matching hashes and sizes, update the canonical manifest, increment its version and run the validator. The manifest must be on main and the stable release assets must be accessible before a running launcher can discover them. No launcher build is necessary for subsequent compatible catalog edits. Do not use the descriptive review queue as an install manifest.

## Build the Windows installer

Use a Windows x64 checkout or an extracted source ZIP in a writable folder. The build keeps its output in `launcher/dist`. See [Windows compatibility](WINDOWS_COMPATIBILITY.md) for the path budget, temporary workspace and policy checks.

```powershell
powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause
```

The existing pinned build downloads and verifies missing prerequisites, runs the tests, packages Python/Qt, Ruffle and the schema, compiles Inno Setup and produces the EXE, portable ZIP, checksums and build report under launcher/dist. It must not include any bundled public game manifest, SWF, private save or user profile.

The Windows installer workflow builds from a source archive in a nested folder with spaces and an accent on a disposable runner. It checks artifact hashes, installs the setup, compares every packaged file and exercises the frozen program with the native Qt Windows plugin. The same checks run after reinstall. Both an old and a current synthetic save must survive reinstall and uninstall. The package probe also copies an import's saved progress to a catalog ID and restores a recovery ZIP in a temporary profile. The frozen store probe uses a temporary local metadata fixture, not a live GitHub request. It does not prove actual gameplay or a clean Windows 11 standard-user GUI installation.

The workflow does not upload or publish binaries. Compile locally for the actual distributable file. Do not bypass Authenticode or SmartScreen. The publisher remains Onlyrutsuu; publisher metadata is not a signature.

## Acceptance on the maintainer's Windows 11 VM

| Step | Expected result |
| --- | --- |
| Fresh Windows standard-user profile; run setup | Launch from Start menu without Python, Git or Ruffle installed separately |
| Start connected | Both currently authorized original demo games appear with their published information |
| Leave launcher running; publish a separately authorized catalog change after maintainer approval | New metadata or game appears after the next successful refresh; no setup rebuild |
| Filter and select an existing game during refresh | Existing selection and search remain if the game still matches |
| Install approved game and play | Verified file starts in Ruffle |
| Disconnect and restart | Last valid catalog and installed games remain usable |
| Offer approved revision | Update indicator appears; old SWF and saves remain until confirmation |
| Confirm update | New bytes verified; previous SWF and save files preserved |
| Test a legacy local import with a real SharedObject | [Migration and recovery](SAVES.md) preserve the original and the game can resume |
| Reinstall/uninstall | Local profile is preserved. Only the installed program is removed |

Run `python scripts/validate_catalog.py`, root unit tests and launcher unit tests with the pinned dependencies. The synthetic integration test covers initial discovery, ETag reuse, newly published entries, verified install and revision, offline behavior, rate limiting and scheduling.

Do not merge main, sign, publish or deploy until the required Windows tests and maintainer authorization are recorded. The other integration phases are intentionally deferred.

**Flash Archive / Onlyrutsuu**
