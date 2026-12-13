# SPDX-License-Identifier: GPL-3.0-or-later
"""Build original Haxe games as offline AVM2 SWFs. No releases are published."""
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from validate_originals import inspect_swf, load_games

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "games" / "originals"
DEFAULT_OUTPUT = ROOT / "build" / "originals"
VERSION = "4.3.7"


def compiler():
    binary = shutil.which("haxe")
    if not binary:
        raise RuntimeError("Haxe 4.3.7 is required on PATH; see docs/ORIGINALS.md")
    result = subprocess.run([binary, "--version"], capture_output=True, text=True, check=True)
    version = (result.stdout + result.stderr).strip()
    if version != VERSION:
        raise RuntimeError(f"Haxe {VERSION} required; got {version!r}")
    return binary


def build_game(binary, game, output):
    game_id = game["id"]
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".original-", dir=output) as temporary:
        target = Path(temporary) / f"{game_id}.swf"
        subprocess.run([
            binary, "-cp", str(SOURCE / "shared"),
            "-cp", str(SOURCE / game_id / "src"),
            "-main", game["main"], "-D", "native_trace", "--swf", str(target),
            "--swf-version", "10", "--swf-header", "640:420:30:10151d",
        ], cwd=ROOT, check=True)
        payload = target.read_bytes()
        technical = inspect_swf(payload)
        record = {
            **{k: v for k, v in game.items() if k != "main"},
            "technical": technical,
            "filename": target.name,
            "size_bytes": len(payload),
            "sha256": hashlib.sha256(payload).hexdigest(),
            "publication_status": "unpublished",
            "compatibility": {"status": "untested", "target": "Ruffle v0.8.0"},
            "offline": "unknown",
            "rights": {
                "status": "authorized",
                "evidence": "Original Flash Archive source and artwork, GPL-3.0-or-later.",
            },
            "artwork": {"cover": f"games/originals/{game_id}/assets/cover.svg",
                        "gameplay": None},
        }
        manifest = Path(temporary) / f"{game_id}.json"
        manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        target.replace(output / target.name)
        manifest.replace(output / manifest.name)
    shutil.copyfile(ROOT / "LICENSE", output / "LICENSE.txt")
    shutil.copyfile(SOURCE / "licenses" / "HAXE-STDLIB.txt", output / "HAXE-STDLIB.txt")
    print(f"{game_id}: {len(payload)} bytes / {record['sha256']}")


def main():
    games = load_games()
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--list", action="store_true")
    action.add_argument("--game", choices=sorted(games))
    action.add_argument("--all", action="store_true")
    action.add_argument("--test", action="store_true", help="run pure Haxe model tests")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    try:
        if args.list:
            for game in games.values():
                print(f"{game['id']}: {game['title']}")
            return 0
        binary = compiler()
        if args.test:
            paths = ["-cp", str(SOURCE / "shared"), "-cp", str(SOURCE / "tests")]
            for game_id in games:
                paths += ["-cp", str(SOURCE / game_id / "src")]
            subprocess.run([binary, *paths, "-main", "ModelTests", "--interp"], cwd=ROOT, check=True)
        else:
            for game in games.values() if args.all else [games[args.game]]:
                build_game(binary, game, args.output.resolve())
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Originals build failed: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
