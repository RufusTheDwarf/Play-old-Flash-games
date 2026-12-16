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

## Community testing

Follow [TESTING.md](TESTING.md) for the published Windows release. Report reproducible bugs using the issue forms; use Discussions for general feedback. Send suspected vulnerabilities through the private route in [SECURITY.md](SECURITY.md). Use synthetic fixtures and preserve user privacy. Add a regression test when fixing a reproducible defect.
