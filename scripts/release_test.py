"""Create an original random release-test payload or verify a downloaded copy."""
import argparse
import hashlib
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / ".flash-archive-work"
CHUNK = 1024 * 1024


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(CHUNK), b""):
            hasher.update(block)
    return hasher.hexdigest()


def generate(work, mib):
    work.mkdir(parents=True, exist_ok=True)
    ignore = work / ".gitignore"
    if not ignore.exists():
        ignore.write_text("*\n", encoding="utf-8")
    payload = work / "download-test.bin"
    manifest = work / "SHA256SUMS.txt"
    if payload.exists() or manifest.exists():
        raise FileExistsError("Test files already exist; keep them or use a new --work directory.")
    h = hashlib.sha256()
    with payload.open("xb") as f:
        for _ in range(mib):
            data = os.urandom(CHUNK)
            f.write(data)
            h.update(data)
    with manifest.open("x", encoding="ascii") as f:
        f.write(f"{h.hexdigest()}  {payload.name}\n")
    print(f"Created {payload} ({mib} MiB)\nSHA-256: {h.hexdigest()}")


def verify(path, manifest):
    expected = manifest.read_text(encoding="ascii").split()[0].lower()
    if len(expected) != 64 or any(c not in "0123456789abcdef" for c in expected):
        raise ValueError("Invalid SHA-256 manifest")
    actual = digest(path)
    print(f"Expected: {expected}\nActual:   {actual}")
    print("PASS" if actual == expected else "FAIL: digest mismatch")
    return actual == expected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    gen = sub.add_parser("generate")
    gen.add_argument("--work", type=Path, default=WORK)
    gen.add_argument("--mib", type=int, choices=range(1, 101), metavar="1..100", default=36)
    check = sub.add_parser("verify")
    check.add_argument("--file", type=Path, default=WORK / "downloaded-test.bin")
    check.add_argument("--manifest", type=Path, default=WORK / "SHA256SUMS.txt")
    args = parser.parse_args()
    try:
        if args.action == "generate":
            generate(args.work, args.mib)
            return 0
        return 0 if verify(args.file, args.manifest) else 1
    except (OSError, ValueError, IndexError) as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
