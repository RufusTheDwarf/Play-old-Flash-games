# Flash Archive

Flash Archive Launcher, Desktop Edition. Author and publisher Onlyrutsuu, developer RufusTheDwarf. The original source is GPL-3.0-or-later. Preserve the root README’s existing sections and archive gallery.

## Working in this clone

- Start with git status and the build and test docs under launcher. Some Windows volumes report no ownership. If Git rejects this checkout, use git -c safe.directory with this exact path for the command.
- Preserve unrelated local work. Keep downloaded games, virtual environments, runtime binaries, builds and test profiles out of Git. No release, push or upload without the maintainer’s explicit permission.
- Run the root catalog validator and tests, and the launcher tests in launcher. See launcher/BUILD_FR.md for the pinned Windows build and artifact paths.
- The default Windows build installs the normal app for the current user and verifies the installed executable. Use -BuildOnly -NoPause for package-only automation. Keep build logs and PyInstaller working files out of Git.
- The PySide6 shell uses QSS and separate catalog, runtime, release and settings code. Tests use original or mocked payloads. Bloons gameplay testing uses the maintainer’s local SWF kept outside distributions.
- The catalog format is canonical under catalog. Keep the packaged schema copy synchronized. Only the public games.json is a download manifest. Keep review-queue.json out of that manifest while rights remain unverified.
- Keep launcher tags vX.Y.Z and collection tags catalog-X.Y.Z. Keep the Inno Setup AppId stable and keep all user data outside the application directory.
- Ruffle archives come from upstream ruffle-rs/ruffle. Build using the pinned ZIP digest, preserve license notices, and keep game playback independent of the launcher update channel.
- Launcher updates may execute only after the pinned Authenticode signer check and explicit user confirmation. The local 0.1.0 artifacts are unsigned.

## Collection maintenance

- The public manifest supports catalog schemas 1 and 2. Keep the canonical schema in catalog and sync the packaged copy through the build. Version 2 adds optional descriptive metadata and approved file revisions.
- The stable catalog release index follows GitHub's releases and assets API. Allow a fresh install only when a reviewed GitHub payload matches the asset ID when present, exact URL, size and SHA-256. The review queue is descriptive.
- Keep synchronization transactional. A failed or incomplete refresh must retain the previous snapshot and installed library. Do not mark any asset removed based on partial pagination or a rate-limit response.
- Run scripts/prepare_game.py for contribution metadata. Only an explicit authorized choice with evidence belongs in games.json. The tool never publishes.
