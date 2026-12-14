# Catalog contribution

Use the [game suggestion form](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues/new?template=game-suggestion.yml). Submit metadata only unless the maintainer explicitly approves file intake.

Required review fields: original title, creator or unknown, year or unknown, description, original site, exact revision and historical sources, technical format (AVM1/AVM2 if known), compatibility evidence and redistribution status for SWF, screenshots, audio and other assets. For authorized files record size, SHA-256 and source. Separate public references from private permissions.

```mermaid
flowchart TD
 A[Metadata proposal] --> B[Human review]
 B --> C[Rights review]
 C -->|Unknown or disputed| D[Review queue or metadata only]
 C -->|Evidence sufficient| E[Technical checks]
 E --> F[Maintainer approval]
 F --> G[Authorized versioned catalog update]
```

Use existing scripts/prepare_game.py and scripts/prepare_collection.py, following [release instructions](../RELEASES.md). Keep the public games.json manifest restricted to explicitly authorized downloadable revisions. Unknown rights belong in review-queue.json. Never infer rights from availability, age, freeware status or successful emulation. Do not upload private correspondence. See [creator permissions](../launch/CREATOR_PERMISSIONS.md), [copyright](../../COPYRIGHT.md), [takedown](../../TAKEDOWN.md) and [compatibility](COMPATIBILITY_TESTING.md). No submission automatically publishes a file.
