# Library synchronization

Flash Archive refreshes two sources in the background when it starts. You can browse the last valid data while a refresh runs. A fresh offline profile has no library index yet. **File → Import SWF** is still available.

| Source | What the Store reads | How files are matched |
| --- | --- | --- |
| [GitHub library](../personal-library/manifest.json) | `personal-library/manifest.json` on `main` | Relative paths at the manifest's Git commit, exact byte counts and SHA-256 |
| [Approved catalog](../catalog/games.json) | `catalog/games.json`, the descriptive [review queue](../catalog/review-queue.json) and GitHub release assets | For a GitHub download, the stable `catalog-X.Y.Z` asset must match the approved URL, size, SHA-256 and asset ID when specified |

A library entry can have unverified redistribution rights. Only the approved catalog records an authorization decision for a release download. The review queue cannot enable downloads.

## What happens on refresh

The default refresh interval is five minutes after a successful sync. In **Settings**, select an interval of 5 to 60 minutes or choose manual refresh after startup. **F5** requests an immediate refresh unless a GitHub request limit is in effect.

For the GitHub library, the launcher resolves the branch to a commit and reads the manifest at that revision. It keeps the revision with the cached library. A branch update during a download cannot switch a level, image or secondary SWF to another revision. The launcher fetches visible artwork as needed. It waits for **Download** before fetching the game files.

The approved catalog checks the release and asset pages before replacing its snapshot. A failed or incomplete refresh leaves the last good data in place. Installed games and saves remain on disk across refreshes.

## If a download fails

- **First launch with an empty list**. Check your connection to GitHub, then press **F5**. If GitHub has limited requests, wait until the launcher retries.
- **Missing or corrupt file**. Refresh and try **Download** again. The launcher verifies each file in a temporary directory. A missing resource, unsafe path or checksum mismatch prevents the incomplete game from appearing in **Installed**.
- **Interrupted transfer**. Choose **Download** again when the connection returns. The transfer starts over.
- **Offline play**. Use **Installed**. Cached metadata and images remain available. Some games still depend on external servers.
- **Unexpected library**. Check whether `FLASH_ARCHIVE_LIBRARY` points to a folder. This selects the local library in place of both GitHub sources. See [Play and synchronize](PERSONAL_LIBRARY.md#play-and-synchronize).

## Validation

Run these checks from the repository root with the launcher dependencies installed.

```powershell
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
Set-Location launcher
python -m unittest discover -s tests -v
```

The catalog validator counts approved entries in `catalog/games.json`. A count of zero is compatible with a populated GitHub library. For a Windows acceptance check, start with a fresh profile, refresh online and verify that browsing creates no game installation. Download a multi-file game and check its resources. Restart offline and verify the cached library, artwork and installed game. Test artwork and gameplay separately from file integrity.
