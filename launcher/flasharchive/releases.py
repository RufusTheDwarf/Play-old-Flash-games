# SPDX-License-Identifier: GPL-3.0-or-later
"""Read the upstream release manifests and enforce executable update trust."""

import hashlib
import os
import re
import subprocess
import sys
from pathlib import Path

from packaging.version import InvalidVersion, Version

from . import REPO
from . import core, platforms

# Populate with SHA-256 fingerprints of real publisher leaf certificates at release time.
UPDATE_SIGNERS: frozenset[str] = frozenset()
LAUNCHER_TAG = re.compile(rf'v{core.VERSION_TAG}(?:-(?:alpha|beta|rc)(?:\.?[0-9]+)?)?\Z')


def release_asset(repo, release, predicate, include_pre=False):
    if not isinstance(release, dict) or release.get('draft') is not False:
        return None
    tag = release.get('tag_name')
    pattern = LAUNCHER_TAG if repo == REPO else core.TAG
    if not isinstance(tag, str) or not pattern.fullmatch(tag):
        return None
    if not include_pre and (release.get('prerelease') is not False or Version(tag).is_prerelease):
        return None
    assets = release.get('assets')
    if not isinstance(assets, list):
        return None
    for asset in assets:
        if not isinstance(asset, dict):
            continue
        name = asset.get('name')
        sha = asset.get('digest')
        size = asset.get('size')
        url = asset.get('browser_download_url')
        if not isinstance(name, str) or not core.safe_filename(name) or not predicate(name):
            continue
        if url != f'https://github.com/{repo}/releases/download/{tag}/{name}':
            continue
        if not isinstance(sha, str) or not sha.startswith('sha256:') or not core.SHA.fullmatch(sha[7:]):
            continue
        if type(size) is not int or not 0 < size <= core.MAX_ENGINE or asset.get('state') != 'uploaded':
            continue
        notes = release.get('body')
        return dict(tag=tag, name=name, url=url, sha=sha[7:], size=size,
                    notes=notes[:12000] if isinstance(notes, str) else '')


def newest(releases, repo, predicate, include_pre=False):
    if not isinstance(releases, list) or any(not isinstance(item, dict) for item in releases):
        raise ValueError('Invalid GitHub releases response')
    candidates = (release_asset(repo, release, predicate, include_pre) for release in releases)
    return max((asset for asset in candidates if asset),
               key=lambda asset: Version(asset['tag']), default=None)


def paged_json(endpoint: str, limit=10, *, fetch=None, complete=False):
    """Read sequential pages. A complete snapshot needs a confirmed final page."""
    fetch = fetch or core.get_json
    for page in range(1, limit + 1 + int(complete)):
        response = fetch(f'{endpoint}?per_page=100&page={page}')
        if not isinstance(response, list) or len(response) > 100 or any(not isinstance(item, dict) for item in response):
            raise ValueError('Invalid paginated GitHub response')
        if page > limit:
            if response:
                raise ValueError('GitHub pagination limit reached; cached library kept')
            return
        yield response
        if len(response) < 100:
            return


def release_pages(repo: str, limit=10, *, fetch=None, complete=False):
    return paged_json(f'https://api.github.com/repos/{repo}/releases',
                      limit, fetch=fetch, complete=complete)


def launcher_release(include_pre=False):
    # Authenticode protects Windows installers only. Linux updates are manual.
    if sys.platform != 'win32':
        return None
    releases = [release for page in release_pages(REPO) for release in page]
    return newest(releases, REPO, lambda name: name == 'FlashArchive-Setup.exe', include_pre)


def engine_zip(name: str) -> bool:
    return re.fullmatch(r'ruffle-[A-Za-z0-9._-]+-windows-x86_64\.zip', name) is not None


def engine_release(tag=None):
    if tag is not None and (not core.TAG.fullmatch(tag) or Version(tag).is_prerelease):
        raise ValueError('Expected an official stable Ruffle tag')
    endpoint = 'latest' if tag is None else f'tags/{tag}'
    release = core.get_json(f'https://api.github.com/repos/{core.RUFFLE}/releases/{endpoint}')
    asset = release_asset(core.RUFFLE, release, platforms.engine_asset)
    if not asset or (tag is not None and asset['tag'] != tag):
        raise ValueError('No matching stable Ruffle archive for this platform with SHA-256')
    return asset


def engine_versions(include_pre=False, fetch_history=False):
    if not (include_pre or fetch_history):
        return [engine_release()]
    by_tag = {}
    # Nightlies use nightly-YYYY-MM-DD. The versioned preview channel uses semantic tags.
    for page in release_pages(core.RUFFLE, limit=2):
        for release in page:
            asset = release_asset(core.RUFFLE, release, platforms.engine_asset, include_pre=include_pre)
            if asset:
                by_tag[asset['tag']] = asset
    stable = engine_release()
    by_tag[stable['tag']] = stable
    return sorted(by_tag.values(), key=lambda asset: Version(asset['tag']), reverse=True)


def is_newer(tag: str, installed: str) -> bool:
    try:
        candidate = Version(tag)
    except (InvalidVersion, TypeError):
        return False
    try:
        return candidate > Version(installed)
    except (InvalidVersion, TypeError):
        return True


def verify_installer(path: Path, asset: dict) -> None:
    if not UPDATE_SIGNERS:
        raise ValueError('This build has no trusted update signer. Visit the project release page.')
    if sys.platform != 'win32':
        raise ValueError('Authenticode verification requires Windows')
    if path.stat().st_size != asset['size'] or core.digest(path) != asset['sha']:
        raise ValueError('Installer integrity check failed')
    powershell = Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe'
    command = (
        '$s = Get-AuthenticodeSignature -LiteralPath $env:FLASHARCHIVE_VERIFICATION_FILE; '
        'if ($s.Status -ne "Valid") {exit 1}; '
        '[Console]::Write([Convert]::ToBase64String($s.SignerCertificate.RawData))'
    )
    result = subprocess.run(
        [str(powershell), '-NoProfile', '-NonInteractive', '-Command', command],
        env={**os.environ, 'FLASHARCHIVE_VERIFICATION_FILE': str(path)},
        capture_output=True, timeout=30, check=False, creationflags=subprocess.CREATE_NO_WINDOW,
    )
    if result.returncode != 0:
        raise ValueError('The installer has no valid Windows Authenticode signature')
    import base64
    signer = hashlib.sha256(base64.b64decode(result.stdout, validate=True)).hexdigest()
    if signer not in UPDATE_SIGNERS:
        raise ValueError('Installer certificate is outside the trusted publisher list')


def prepare_installer(asset, progress, cancel):
    path = core.DATA / 'downloads' / 'launcher' / asset['tag'] / asset['name']
    if not UPDATE_SIGNERS:
        raise ValueError('This build has no trusted update signer. Visit the project release page.')
    core.fetch_asset(asset, path, core.MAX_ENGINE, progress, cancel)
    try:
        verify_installer(path, asset)
    except (ValueError, OSError, subprocess.TimeoutExpired):
        path.unlink(missing_ok=True)
        raise
    return path


def run_installer(path: Path, asset: dict) -> None:
    verify_installer(path, asset)
    subprocess.Popen([str(path)], cwd=path.parent, shell=False)
