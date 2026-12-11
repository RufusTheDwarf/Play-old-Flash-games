"""Validate catalog structure and static URL rules (no network requests)."""
import argparse
import json
from pathlib import Path
import sys


from jsonschema import Draft202012Validator

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from launcher.flasharchive.catalog_rules import validate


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
