"""Validate catalog structure and static URL rules (no network requests)."""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "/RufusTheDwarf/Play-old-Flash-games/releases/download/"


def validate(data, schema):
    errors = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(schema).iter_errors(data)]
    if errors:
        return errors
    seen = set()
    for game in data["games"]:
        game_id = game["id"]
        if game_id in seen:
            errors.append(f"Duplicate game ID: {game_id}")
        seen.add(game_id)
        for field in ("source_url", "download_url"):
            try:
                url = urlsplit(game[field])
                if url.scheme != "https" or not url.hostname or url.username or url.password or url.fragment or url.port not in (None, 443) or "\\" in game[field]:
                    raise ValueError("Expected a plain HTTPS URL")
            except ValueError as exc:
                errors.append(f"{game_id}: {field}: {exc}")
        if game["distribution"] == "github_release":
            try:
                url = urlsplit(game["download_url"])
                suffix = url.path[len(PREFIX):].split("/")
                if url.hostname != "github.com" or not url.path.startswith(PREFIX) or len(suffix) != 2 or not all(suffix) or suffix[0] == "latest" or url.query or any(x in (".", "..") for x in suffix):
                    errors.append(f"{game_id}: expected a versioned project release asset URL")
            except ValueError:
                pass  # malformed URL is reported above
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalog", type=Path, default=ROOT / "catalog/games.json")
    args = parser.parse_args()
    try:
        data = json.loads(args.catalog.read_text(encoding="utf-8"))
        schema = json.loads((ROOT / "catalog/games.schema.json").read_text(encoding="utf-8"))
        Draft202012Validator.check_schema(schema)
        errors = validate(data, schema)
    except (OSError, ValueError) as exc:
        print(f"Invalid catalog: {exc}")
        return 1
    if errors:
        print("\n".join(errors))
        return 1
    print(f"Catalog valid: {len(data['games'])} approved download entries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
