# SPDX-License-Identifier: GPL-3.0-or-later
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIST = Path(__file__).resolve().parent / "dist"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(DIST), **kwargs)

    def end_headers(self):
        for line in (DIST / "_headers").read_text().splitlines():
            if line.startswith("  ") and not line.strip().startswith("Cache-Control"):
                key, value = line.strip().split(": ", 1)
                self.send_header(key, value)
        self.send_header("Cache-Control", "no-cache")
        super().end_headers()


if __name__ == "__main__":
    if not (DIST / "index.html").is_file():
        raise SystemExit("Run web/build.py first")
    ThreadingHTTPServer(("127.0.0.1", 8080), Handler).serve_forever()
