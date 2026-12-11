# Catalog

`games.json` is the machine-readable public download catalog. It starts empty intentionally. `review-queue.json` contains game suggestions, not approved downloads. `games.schema.json` defines version 1 of the public format. Only include entries with documented redistribution authorization and a recorded local compatibility test.

Run `python scripts/validate_catalog.py` from the root after edits. The validator checks structure, duplicate IDs and URL consistency. It does not verify legal permission, network availability or actual game compatibility.

For a release-hosted game, the download URL must be a versioned release asset of `RufusTheDwarf/Play-old-Flash-games`, not `latest`. For an external game, retain explicit evidence of permission and a reviewed HTTPS URL. Local-only commercial titles are imported by the future launcher and do not belong in this download catalog.
