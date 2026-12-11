# Catalog

`games.json` is the machine-readable public download catalog. It starts empty intentionally. `review-queue.json` contains game suggestions, not approved downloads. `games.schema.json` defines version 1 of the public format. Only include entries with documented redistribution authorization and a recorded local compatibility test.

Run `python scripts/validate_catalog.py` from the root after edits. The validator checks structure, duplicate IDs and URL consistency. It does not verify legal permission, network availability or actual game compatibility.

For a release-hosted game, the download URL must be a versioned release asset of `RufusTheDwarf/Play-old-Flash-games`, not `latest`. For an external game, retain explicit evidence of permission and a reviewed HTTPS URL. Local-only commercial titles are imported by the launcher and do not belong in this download catalog.

Optional version 1 fields include creator metadata such as year, category, description and offline compatibility. Screenshots use approved HTTPS PNG or JPEG URLs with their own SHA-256 and size. The launcher fetches a screenshot on request and caches verified bytes.
