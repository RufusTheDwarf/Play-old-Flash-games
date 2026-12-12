# Catalog

`games.json` is the machine-readable public download catalog. Collection 0.1.1 includes Orbit Scout and Summit Sums. `review-queue.json` contains game suggestions, not approved downloads. `games.schema.json` validates versions 1 and 2 of the public format. Only include entries with documented redistribution authorization and a recorded local compatibility test.

Run `python scripts/validate_catalog.py` from the root after edits. The validator checks structure, duplicate IDs and URL consistency. It does not verify legal permission, network availability or actual game compatibility.

For a release-hosted game, the download URL must be a versioned release asset of `RufusTheDwarf/Play-old-Flash-games`, not `latest`. For an external game, retain explicit evidence of permission and a reviewed HTTPS URL. Local-only commercial titles are imported by the launcher and do not belong in this download catalog.

Optional version 1 fields include creator metadata such as year, category, description and offline compatibility. Screenshots use approved HTTPS PNG or JPEG URLs with their own SHA-256 and size. The launcher fetches a screenshot on request and caches verified bytes.

## Version 2 and compatibility

The same canonical schema validates version 1 and version 2. A version 1 file continues to work with its original fields. Switch schema_version to 2 to add the following optional fields. Increase catalog_version when changing the published manifest.

| Field | Purpose |
| --- | --- |
| original_title, alternative_titles, description, year, game_version | Game identity and the selected build version |
| languages, genre, category, categories, tags, series | Browse and search |
| creator, studio, publisher, credits | Original developer and credits by role and name |
| source_url, preservation | Original and archive sources, date added and preservation contributors |
| technical, compatibility, offline | SWF version, stage size, FPS, dependencies and test results |
| asset_id | Published GitHub asset ID when known |
| thumbnail | Primary library thumbnail in PNG or JPEG, with its own HTTPS URL, SHA-256, size and rights evidence |
| media | HTTPS logo, thumbnail, menu or gameplay image with its own size, SHA-256 and permission evidence |
| accent | Optional six-digit color for uses that preserve text contrast |
| revisions | Previous approved file descriptors for the same game |

Keep the selected file at the game level. Each revision has its own URL, size, SHA-256, rights and compatibility. The game version is independent of the collection tag. The approved file URL is pinned. For changed bytes, publish to a new asset URL and keep the game ID. The launcher shows an update for a different catalog-selected file and keeps the installed copy working until accepted.

The Phase 02 launcher reads version 1 caches and installed records. Earlier launcher builds with schema 1 support continue to use their existing cache if the public catalog switches to schema 2. The new catalog/library.json records the last complete approved manifest, asset inventory and HTTP validators. Review records remain descriptive and can enrich discovery rows. They never grant installation.

From the repository root, use the maintainer CLI to inspect a real local SWF and prepare metadata.

~~~powershell
.\launcher\.venv\Scripts\python.exe scripts/prepare_game.py 'C:\Flash\original.swf' --output 'prepared-game.json'
~~~

Add **--apply** to write the local review queue or approved manifest. The default rights status is unverified. Approved records require documented redistribution evidence and a compatibility test. The CLI prepares metadata only. Review rights and asset URLs before committing a manifest change.

## Artwork

Use thumbnail for the compact library list, screenshot for a featured screenshot, and media for additional gameplay captures. The launcher also recognizes the older media thumbnail kind. It fetches only the thumbnails visible in the library and the artwork of the selected game, then reuses the verified image cache offline.

The maintainer CLI prompts for an optional thumbnail. You can also pass --thumbnail with the path to an authorized PNG or JPEG. The CLI records the image’s own redistribution evidence separately from the game’s rights. In the launcher, Library → Set local artwork attaches a private capture to the game’s checksum and keeps it in the user profile.
