# SPDX-License-Identifier: GPL-3.0-or-later
"""Compare isolated operations, not launcher startup or playback."""
import argparse
import hashlib
import json
import os
import platform
import stat
import subprocess
import time
from pathlib import Path


def average(count, operation):
    start = time.perf_counter()
    for _ in range(count):
        operation()
    return (time.perf_counter() - start) * 1000 / count


def digest(path):
    # Match the preview's regular-file and ancestor checks, without following links.
    for part in (path, *path.parents):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("Linked path")
    if not stat.S_ISREG(path.stat().st_mode):
        raise ValueError("Not a regular file")
    count = 0
    sha = hashlib.sha256()
    with path.open("rb") as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError("Not a regular file")
        while chunk := stream.read(64 * 1024):
            count += len(chunk)
            if count > 128 * 1024**2:
                raise ValueError("File exceeds limit")
            sha.update(chunk)
    return sha.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("file", type=Path)
    parser.add_argument("--iterations", type=int, default=30)
    parser.add_argument("--query", default="flash")
    args = parser.parse_args()
    if not 1 <= args.iterations <= 1000:
        parser.error("iterations must be 1 through 1000")
    args.file = args.file.absolute()
    if args.catalog.stat().st_size > 16 * 1024**2 or args.file.stat().st_size > 128 * 1024**2:
        parser.error("input exceeds Rust preview limits")
    raw = args.catalog.read_bytes()
    rows = json.loads(raw)["games"]
    fields = ("id", "title", "creator")
    if not args.query.isascii() or not all(
        isinstance(row.get(field), str) and row[field].isascii()
        for row in rows for field in fields
    ):
        parser.error("benchmark requires ASCII identity/search fields for equal case handling")

    def search():
        def matches(row):
            haystack = (row["title"] + " " + row["creator"]).lower()
            return all(term in haystack for term in args.query.lower().split())

        return sum(matches(row) for row in rows)

    def sort():
        return sorted(rows, key=lambda row: (
            not row["title"], row["title"].lower(), row["title"].lower(), row["id"]
        ))

    rust = json.loads(subprocess.check_output([
        str(args.binary.resolve()), "bench", str(args.catalog.absolute()),
        str(args.file), str(args.iterations), args.query,
    ], text=True, encoding="utf-8"))
    if (rust["sha256"], rust["bytes"], rust["rows"], rust["matches"]) != (
        digest(args.file), args.file.stat().st_size, len(rows), search()
    ):
        raise SystemExit("Input or operation results differ")
    python = {
        "parse_ms": average(args.iterations, lambda: json.loads(raw)),
        "search_ms": average(args.iterations, search),
        "sort_ms": average(args.iterations, sort),
        "sha256_ms": average(args.iterations, lambda: digest(args.file)),
    }
    print(json.dumps({
        "platform": platform.platform(),
        "python": platform.python_version(),
        "iterations": args.iterations,
        "rows": len(rows),
        "bytes": rust["bytes"],
        "query": args.query,
        "rust_ms_per_operation": {key: rust[key] for key in python},
        "python_ms_per_operation": python,
    }, indent=2))


if __name__ == "__main__":
    main()
