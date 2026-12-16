# Contributing // Flash Archive

Suggestions, testing and corrections are welcome. Do not upload game files to issues or pull requests unless their redistribution is explicitly permitted.

## Game review

1. Identify the exact game, build and creator.
2. Find an authorized source and document its terms or permission evidence.
3. Obtain the file lawfully. Test it locally using an official Ruffle build.
4. Record the tested Ruffle version, operating system, menu, controls, sound, gameplay and external dependencies.
5. Compute SHA-256 and the exact file size for any candidate download.
6. Publish a versioned release asset only when its redistribution is authorized.
7. Add an approved entry to `catalog/games.json` and run validation.

Use the [game suggestion form](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues/new?template=game-suggestion.yml). Candidates without permission remain in `catalog/review-queue.json`; they are not part of the public download catalog.

## Local checks

Python 3.10 or later is required for the preparation tools. From the repository root:

```powershell
python -m pip install -r requirements-dev.txt
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
```

Keep changes focused. Preserve attribution and existing license files. Never commit downloaded game binaries, test payloads or personal permission correspondence inadvertently.

## Development workflow

Fork the repository if needed, clone your fork, fetch the intended base and create a focused branch. Read AGENTS.md and the component documentation first. Do not commit private profiles, builds, credentials or unapproved games.

```sh
git clone https://github.com/RufusTheDwarf/Play-old-Flash-games.git
cd Play-old-Flash-games
git status --short
git switch -c contribution/my-change
```

For actual contributions use your fork remote. Run the root checks above and the launcher suite from launcher using its documented environment. See [Windows build](launcher/BUILD_FR.md), [integration handoff](docs/PHASE_15_HANDOFF.md) and [internationalization](docs/INTERNATIONALIZATION.md). Linux, Web, Rust, accounts and later Originals require their corresponding historical branch instructions until integrated. Don't claim to build a component that is absent. Keep translations in sync, use existing patterns, add regression tests, and document user-visible changes. For original games include source, build instructions and explicit asset licenses. Review licenses and rights independently of code tests.

Run the launch documentation validator with Python 3.10+ and PyYAML installed in a development virtual environment:
```sh
python -m pip install PyYAML
python scripts/validate_launch_docs.py
```
Open a pull request with scope, results and limitations. No direct main push or release without approval. See [catalog contributions](docs/guides/CATALOG_CONTRIBUTION.md), [compatibility](docs/guides/COMPATIBILITY_TESTING.md), [conduct](CODE_OF_CONDUCT.md) and [security](SECURITY.md). DCO is under consideration, not imposed.