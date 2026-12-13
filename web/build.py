# SPDX-License-Identifier: GPL-3.0-or-later
"""Build a static, verified snapshot of the public collection."""
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"
LIMIT = 25 * 1024 * 1024
REPO = "RufusTheDwarf/Play-old-Flash-games"
RUFFLE = "0.8.0"
RUFFLE_ASSET = 769330301
RUFFLE_SIZE = 10649994
RUFFLE_SHA256 = "9c08a0220a79dbe410435499d576d7ce6d0f146b4691ceb1e4e4d46ed2cf0bc4"
HOSTS = {"github.com", "api.github.com", "release-assets.githubusercontent.com",
         "objects.githubusercontent.com"}


def check_url(url):
    p = urlsplit(url)
    if p.scheme != "https" or p.netloc not in HOSTS or p.fragment:
        raise ValueError("Unexpected download destination")


class Redirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, limit):
    check_url(url)
    opener = urllib.request.build_opener(Redirect())
    with opener.open(urllib.request.Request(url, headers={
        "User-Agent": "FlashArchive-Web-Build", "Accept": "*/*"
    }), timeout=60) as response:
        check_url(response.geturl())
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Download exceeds limit")
    return data


def release(repo, tag):
    result = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases/tags/{tag}", 4 * 1024 * 1024))
    if result["tag_name"] != tag or result["draft"] or result["prerelease"]:
        raise ValueError("Not a stable release")
    return result["assets"]


def verified(url, size, digest):
    if not isinstance(size, int) or not 0 < size <= LIMIT or not re.fullmatch(r"[0-9a-f]{64}", digest):
        raise ValueError("Invalid asset identity")
    data = fetch(url, size)
    if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("Asset identity mismatch")
    return data


def asset(record, assets, url_key):
    url = record[url_key]
    match = next((a for a in assets if a["browser_download_url"] == url), None)
    if not match or match["size"] != record["size_bytes"] or (
        "asset_id" in record and match["id"] != record["asset_id"]
    ):
        raise ValueError("Release inventory mismatch")
    return verified(url, record["size_bytes"], record["sha256"])


def engine(out):
    assets = release("ruffle-rs/ruffle", f"v{RUFFLE}")
    name = f"ruffle-{RUFFLE}-web-selfhosted.zip"
    a = next(a for a in assets if a["name"] == name)
    digest = a.get("digest") or ""
    if a["id"] != RUFFLE_ASSET or a["size"] != RUFFLE_SIZE or digest != "sha256:" + RUFFLE_SHA256:
        raise ValueError("Pinned upstream archive identity mismatch")
    data = verified(a["browser_download_url"], RUFFLE_SIZE, RUFFLE_SHA256)
    target = out / "ruffle"
    target.mkdir()
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        total = 0
        for info in archive.infolist():
            if info.is_dir():
                continue
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", info.filename) or info.filename in {".", ".."}:
                raise ValueError("Unexpected Ruffle archive path")
            total += info.file_size
            if info.file_size > LIMIT or total > 100 * 1024 * 1024:
                raise ValueError("Ruffle archive exceeds limit")
            (target / info.filename).write_bytes(archive.read(info))
    if not (target / "ruffle.js").is_file():
        raise ValueError("Missing Ruffle loader")
    (target / "upstream.json").write_text(json.dumps({"version": RUFFLE, "digest": digest,
        "source": "https://github.com/ruffle-rs/ruffle/tree/v" + RUFFLE}, indent=2))


def build(out):
    subprocess.run([sys.executable, str(ROOT / "scripts/validate_catalog.py")], cwd=ROOT, check=True)
    catalog = json.loads((ROOT / "catalog/games.json").read_text(encoding="utf-8"))
    shutil.copytree(WEB / "src", out, dirs_exist_ok=True)
    shutil.copy(ROOT / "LICENSE", out / "LICENSE.txt")
    shutil.copy(ROOT / "THIRD_PARTY_NOTICES.md", out / "THIRD_PARTY_NOTICES.txt")
    engine(out)
    releases = {}
    available = {}
    for game in catalog["games"]:
        if game["rights"]["status"] != "authorized" or game["distribution"] != "github_release":
            continue
        pattern = rf"https://github\.com/{REPO}/releases/download/(catalog-\d+\.\d+\.\d+)/[A-Za-z0-9_.-]+\.swf"
        match = re.fullmatch(pattern, game["download_url"])
        if not match or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", game["id"]):
            continue
        if game["size_bytes"] > LIMIT:
            continue
        tag = match[1]
        if tag not in releases:
            releases[tag] = release(REPO, tag)
        inventory = releases[tag]
        data = asset(game, inventory, "download_url")
        if data[:3] not in (b"FWS", b"CWS", b"ZWS"):
            raise ValueError("Invalid SWF")
        folder = out / "assets" / game["id"]
        folder.mkdir(parents=True)
        (folder / "game.swf").write_bytes(data)
        entry = {"movie": f"/assets/{game['id']}/game.swf", "images": []}
        for index, image in enumerate([game[k] for k in ("thumbnail", "screenshot") if k in game] + game.get("media", [])):
            if not image.get("rights_evidence"):
                continue
            if not image["url"].startswith(f"https://github.com/{REPO}/releases/download/{tag}/"):
                continue
            data = asset(image, inventory, "url")
            ext = ".png" if data.startswith(b"\x89PNG\r\n\x1a\n") else ".jpg" if data.startswith(b"\xff\xd8\xff") else None
            if not ext:
                raise ValueError("Invalid image")
            filename = f"image-{index}{ext}"
            (folder / filename).write_bytes(data)
            entry["images"].append(f"/assets/{game['id']}/{filename}")
        available[game["id"]] = entry
    (out / "catalog.json").write_text(json.dumps(catalog, ensure_ascii=False), encoding="utf-8")
    (out / "availability.json").write_text(json.dumps(available), encoding="utf-8")
    for path in out.rglob("*"):
        if path.is_file() and path.stat().st_size > LIMIT:
            raise ValueError(f"Pages asset limit: {path.name}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=WEB) as tmp:
        stage = Path(tmp) / "dist"
        stage.mkdir()
        build(stage)
        target = WEB / "dist"
        if target.exists():
            shutil.rmtree(target)
        shutil.move(str(stage), target)
    print("Verified static build: web/dist")
