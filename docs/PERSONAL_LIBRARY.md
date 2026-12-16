# GitHub and local libraries

The Store reads [personal-library/manifest.json on main](https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/main/personal-library/manifest.json) alongside the [approved catalog](../catalog/games.json). No GitHub account, clone or launcher update is needed to pick up library changes. The [CSV index](../personal-library/classement.csv) groups builds by studio or creator, series and title. The launcher reads the JSON.

Open **Available**, select a game you are entitled to use and choose **Download**. The launcher fetches the entry SWF and the files listed under `support`, preserving relative paths for levels, data and other movies. It takes each file from the Git commit that supplied the manifest. Artwork loads separately as you browse. Installation finishes only after all game files pass their size and SHA-256 checks.

The current library's redistribution status is `unverified`. Listing a game here does not add it to the approved catalog. For the refresh schedule, offline cache and error recovery, see [Library synchronization](CATALOG_SYNC.md).

For a single local SWF, use **File → Import SWF**. For a folder with multiple games or a game with supporting files, follow the steps below.

## Prepare and update

Keep originals in a separate input folder. Give each multi-file game its own directory with its original entry point, resource names and subfolders. Unpack archives separately and review their contents. Leave out players, plugins, browser profiles, saves, caches and the Flashpoint installation.

Run these commands in PowerShell at the repository root with the [launcher environment](../launcher/BUILD_FR.md) installed. Place your input under `personal-inbox`. The example writes a private collection outside the checkout.

~~~powershell
$py = '.\launcher\.venv\Scripts\python.exe'
$library = Join-Path $env:USERPROFILE 'FlashLibrary'
& $py scripts\prepare_personal.py personal-inbox --output $library --dry-run
& $py scripts\prepare_personal.py personal-inbox --output $library
~~~

Pass one or more folders or movies. The first command checks the inputs without writing files. Repeat the second command to add new games to the same folder. To include a reviewed artwork ZIP, pass `--artwork-pack C:\path\to\images.zip`.

**Check the output path before importing.** Without `--output`, the tool targets the tracked `personal-library/` tree. Git ignores `FLASH/`, `Flash-Games-Clean/`, `personal-inbox/`, local reports and metadata edits. Files in the prepared games and artwork folders can be committed.

The importer reads inventory.json or a comma or semicolon separated inventory.csv by SHA-256. It checks the decoded timeline, hashes the version and decoded bytes to recognize recompressed copies, and preserves distinct revisions. A filename alone is a provisional label. The importer keeps original filenames, including local resource paths such as levels, tracks and assets. Review dynamically constructed paths, server calls and SWFs that load another movie. A static string can refer to credits, optional advertising or an embedded resource. Browse reports/collection.csv for the current inventory. Inspect reports/files.json and reports/excluded.json for each decision. Review unresolved entries before playing. Existing entries survive incremental imports. To reassess exclusions or rebuild from scratch, use a new output directory and copy your metadata edits first.

## Edit a record

Find the movie SHA-256 in manifest.json. In metadata/edits.json, use that full lowercase SHA-256 as the key and a JSON object as the value. Supported fields include title, creator, studio, series, year, description, category, evidence, dependencies, compatibility and offline. Add an exclude field with a reason to omit a non-game. Excluding an existing entry removes it from the index and leaves the files on disk. Use title_id to group distinct builds for reporting. Rerun the importer on the original folder. Edit the input records instead of the generated manifest.

Add `thumbnail.png` and `gameplay.png` under `artwork/<game-id>/`, or use JPEG files with the same stems. Each image must fit within 4 MiB. Keep the source and permission record for each image. A reviewed artwork ZIP maps images to exact SWF hashes. Unmatched titles use the launcher placeholder. The local artwork menu also allows per-computer overrides.

## Play and synchronize

Close the launcher. From the same PowerShell session, select your local library and run the launcher from source. To test the checked-out collection, use `$library = '.\personal-library'` first.

~~~powershell
$env:FLASH_ARCHIVE_LIBRARY = (Resolve-Path -LiteralPath $library).Path
& $py launcher\main.py
~~~

You can also start `FlashArchive.exe` from this shell in place of the Python command. While the variable is set, the Store reads only that folder. It refreshes on startup, on **F5** and on the configured timer. **Download** verifies and copies the selected files into your Windows profile. To return to GitHub, close the launcher, run `Remove-Item Env:FLASH_ARCHIVE_LIBRARY` in that shell and reopen it.

For multiple computers, use a private synchronized folder on each machine. Authenticate in the sync client. Choose one writer, share only with authorized accounts, and keep reports, metadata edits and candidate records private. Only games/, artwork/ and manifest.json are needed for playback. Copy content first and replace the manifest last. Use ordinary local files or mark them available offline if the provider exposes placeholders as reparse points. Only select folders you trust. A malicious writer could replace a file and its checksum together. Point each computer at its local path. The client controls cloud transfer and may prefetch files. The launcher only copies a game into its profile when requested. This does not sync progress.

## Add a game to the GitHub library

1. Check that the game, its supporting files, artwork and text can be shared. Keep private permission records outside Git. Document uncertain identity, compatibility and rights accurately.
2. From an up-to-date checkout, prepare the new game with `--output personal-library` using the commands above. Check the dry run first. Review each changed record and test it in folder mode. Check a level change or another action that reads supporting files.
3. Update `personal-library/classement.csv` to match the new records. Review the staged paths and sizes. Include the manifest, the index and all referenced files for that game in the same commit. Keep raw sources, duplicate copies, reports, edits and credentials out of the commit.
4. After review and integration into `main`, press **F5**. Check the new entry, its artwork and its download from a fresh profile. The library refresh works independently of launcher releases.

## Check compatibility

Use the pinned Ruffle executable with temporary configuration, cache and memory storage. The following command sends HTTP requests to an unused loopback port and denies Flash sockets, external links and unsolicited filesystem access. Use an isolated offline machine for stronger containment. Never import a shared settings.sol or relax global Flash security.

~~~powershell
$test = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ([guid]::NewGuid()))
'enable_openh264 = false' | Set-Content -Encoding ascii (Join-Path $test preferences.toml)
$g = (Get-Content personal-library\manifest.json -Raw -Encoding UTF8 | ConvertFrom-Json).games[0]
$movie = (Resolve-Path (Join-Path personal-library $g.file)).Path
& .\launcher\runtime\ruffle.exe --config $test.FullName --cache-directory $test.FullName --storage memory --open-url-mode deny --tcp-connections deny --filesystem-access-mode deny --proxy http://127.0.0.1:1 $movie
~~~

For a timed startup check run the following command. Omit the ID to launch the entire library sequentially. Each check uses a fresh temporary profile. Results go to reports/ruffle/ and the importer combines them with the record in reports/games/ on the next run.

~~~powershell
& $py scripts/probe_personal.py personal-library --id bad-ice-cream --seconds 8
~~~

Check the menu, controls, actual play, a level transition, sound and offline resources. Record the exact build hash, Ruffle version, platform and observations. Mark compatibility unknown until verified, partial for observed limitations, and playable only after real gameplay. Record offline separately. A surviving process proves neither.

## Public review

Only `catalog/games.json` drives the approved release catalog. The review queue is descriptive. For individual contributions use `scripts/prepare_game.py` without `--apply` for a preview. A private batch can be prepared with `metadata/approvals.json` keyed by exact movie SHA-256. Each reviewed record needs `source_url`, rights with status and evidence, `reuse_rights` and an `image_evidence` map keyed by the two image hashes. Set `authorized` only with documented permission for each item, including any texts. Verify a creator, a single self-contained SWF, the offline status and a compatibility record with status, `ruffle_version`, platform and notes. Unverified records stay out of `candidates.json`.

Use the reviewed candidates.json with scripts/prepare_collection.py stage as described in docs/RELEASES.md. Only verify a release after the maintainer publishes it. The verification step checks actual GitHub assets before producing public metadata. A change to the approved manifest on main is picked up by the default Store on refresh without a new setup.
