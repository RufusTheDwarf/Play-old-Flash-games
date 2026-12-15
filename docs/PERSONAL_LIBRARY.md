# Personal libraries

Keep original files in a separate folder. The repository ignores `FLASH/`, `Flash-Games-Clean/`, `personal-inbox/` and `personal-library/`. Store each multi-file game in its own directory with its original entry point, resource names and subfolders. Unpack archives separately and review their contents before adding a game. Avoid copying players, plugins, browser profiles, save files or a whole Flashpoint installation into the library.

## Prepare and update

Run these commands in PowerShell at the repository root with the launcher environment installed.

~~~powershell
$py = '.\launcher\.venv\Scripts\python.exe'
& $py scripts\prepare_personal.py personal-inbox --dry-run
& $py scripts\prepare_personal.py personal-inbox
& $py scripts\prepare_personal.py 'D:\Games\example.swf'
~~~

Pass one or more folders or movies. Use `--output D:\FA` for a short private destination outside Git. Simulation reads and validates the sources without updating the library. For the maintainer's extracted archive and reviewed artwork, run the following command.

~~~powershell
& $py scripts\prepare_personal.py FLASH personal-inbox --artwork-pack 'FlashArchive-Image-Pack-Builder\FlashArchive-Artwork-Reviewed.zip'
~~~

The importer reads inventory.json or a comma or semicolon separated inventory.csv by SHA-256. It checks the decoded timeline, hashes the version and decoded bytes to recognize recompressed copies, and preserves distinct revisions. A filename alone is a provisional label. The importer keeps original filenames, including local resource paths such as levels, tracks and assets. Review dynamically constructed paths, server calls and SWFs that load another movie. A static string can refer to credits, optional advertising or an embedded resource. Browse reports/collection.csv for the current inventory. Inspect reports/files.json and reports/excluded.json for each decision. Review unresolved entries before playing. Existing entries survive incremental imports. To reassess exclusions or rebuild from scratch, use a new output directory and copy your metadata edits first.

## Edit a record

Find the movie SHA-256 in manifest.json. In metadata/edits.json, use that full lowercase SHA-256 as the key and a JSON object as the value. Supported fields include title, creator, studio, series, year, description, category, evidence, dependencies, compatibility and offline. Add an exclude field with a reason to omit a non-game. Excluding an existing entry removes it from the index and leaves the files on disk. Use title_id to group distinct builds for reporting. Rerun the importer on the original folder. Edit the input records instead of the generated manifest.

Add thumbnail.png and gameplay.png under artwork/<game-id>/, or use JPEG files with the same stems. Each image must fit within 4 MiB. Keep the source and permission record for each image. A reviewed artwork ZIP maps images to exact SWF hashes. Unmatched titles use the launcher placeholder. The local artwork menu also allows per-computer overrides.

## Play and synchronize

~~~powershell
$env:FLASH_ARCHIVE_LIBRARY = (Resolve-Path .\personal-library).Path
& $py launcher\main.py
~~~

The variable selects the private folder for this process. Close the launcher and remove the variable with `Remove-Item Env:FLASH_ARCHIVE_LIBRARY` to return to the public GitHub feed. An older launcher needs the updated code once. Subsequent additions only change the library. At startup, on F5 and on the configured timer, the launcher reads manifest.json and keeps the last valid snapshot per folder. Select a game in Available and choose Download. The launcher checks sizes and SHA-256, stages the bundle in the user profile and makes it available offline. Installed copies keep their local SHA-256 identity and the existing save system.

For multiple computers, use a private synchronized folder on each machine. Authenticate in the sync client. Choose one writer, share only with authorized accounts, and keep reports, metadata edits and candidate records private. Only games/, artwork/ and manifest.json are needed for playback. Copy content first and replace the manifest last. Use ordinary local files or mark them available offline if the provider exposes placeholders as reparse points. Only select folders you trust. A malicious writer could replace a file and its checksum together. Point each computer at its local path. The client controls cloud transfer and may prefetch files. The launcher only copies a game into its profile when requested. This does not sync progress.

A direct private HTTPS feed would need an authenticated manifest reader and a streaming download path for games and images. Use an OS credential store and per-host authorization headers, reject cross-host redirects and keep credentials out of URLs, logs, manifests and Git. The folder workflow needs no API token or server code.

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

Only catalog/games.json drives public downloads. The review queue and private manifest are never public feeds. For individual contributions use scripts/prepare_game.py without --apply for a preview. A private batch can be prepared with metadata/approvals.json keyed by exact movie SHA-256. Each reviewed record needs source_url, rights with status and evidence, reuse_rights and an image_evidence map keyed by the two image hashes. Set authorized only with documented permission for each item, including any texts. Verify a creator, a single self-contained SWF, the offline status and a compatibility record with status, ruffle_version, platform and notes. Unverified records stay out of candidates.json.

Use the reviewed candidates.json with scripts/prepare_collection.py stage as described in docs/RELEASES.md. Only verify a release after the maintainer publishes it. The verification step checks actual GitHub assets before producing public metadata. A change to the approved manifest on main is picked up by the default Store on refresh without a new setup.
