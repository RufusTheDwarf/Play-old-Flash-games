# Phase 04.1 / Collection independence

## Collection independence

A packaged launcher contains the catalog schema, UI resources and pinned Ruffle engine, but no static game or review manifest. On a new profile the library starts empty until GitHub synchronization succeeds. The approved catalog and descriptive review queue are fetched from the repository, and release assets are discovered through the GitHub API. The validated snapshot is written atomically; failed refreshes retain the previous snapshot, installed games and cached images. Review entries never grant download permission.

The checkout remains useful for developing and validating the catalog. It is not required by the installed application. Public artwork is fetched from the approved metadata and verified against its size and SHA-256.

## Validation

Run the root catalog validation and test suite, then the launcher suite using the pinned Python dependencies:

    python scripts/validate_catalog.py
    python -m unittest discover -s tests -v
    cd launcher
    python -m unittest discover -s tests -v

Windows acceptance before publication:
1. Build and install into a clean standard-user Windows profile; ensure the package contains no games.json or review-queue.json. Disconnect the source checkout. Start offline, reconnect and refresh; install both original demo games and verify public artwork.
2. Disconnect network, restart and confirm installed games, cached metadata and images remain usable. Exercise rate limiting and interrupted refresh.

Real Windows installation and offline acceptance remain to be performed.
