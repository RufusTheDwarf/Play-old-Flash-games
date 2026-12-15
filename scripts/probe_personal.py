#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run bounded startup checks with the pinned Windows player and isolated profiles."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from launcher.flasharchive import core, personal, runtime
from launcher.tools.prepare_runtime import PINNED_SHA, PINNED_TAG


def diagnostics(lines):
    """Retain diagnostic categories and hosts without query strings or local paths."""
    hosts = set()
    issues = set()
    for line in lines:
        if 'ERROR' in line or 'WARN' in line:
            hosts.update(re.findall(r'https?://([A-Za-z0-9.-]+)', line))
            if 'ERROR' in line:
                issues.add(line.split('ERROR', 1)[1].strip().split(': ', 1)[0][:100])
    return {'referenced_hosts': sorted(hosts), 'error_sources': sorted(issues)}


def probe(root, game, engine, seconds):
    movie = personal.location(root, game['file'])
    if core.digest(movie) != game['sha256']:
        raise ValueError('Movie changed')
    with tempfile.TemporaryDirectory(prefix='fa-probe-') as name:
        folder = Path(name)
        (folder / 'preferences.toml').write_text('enable_openh264 = false\n', 'utf-8')
        proxy = 'http://127.0.0.1:1'
        command = [
            engine / 'ruffle.exe', '--config', folder, '--cache-directory', folder,
            '--storage', 'memory', '--save-directory', folder, '--volume', '0',
            '--open-url-mode', 'deny', '--filesystem-access-mode', 'deny',
            '--tcp-connections', 'deny', '--proxy', proxy, movie,
        ]
        env = dict(os.environ, HTTP_PROXY=proxy, HTTPS_PROXY=proxy, ALL_PROXY=proxy, NO_PROXY='')
        with subprocess.Popen(command, cwd=folder, env=env, stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL) as process:
            try:
                exit_code = process.wait(timeout=seconds)
            except subprocess.TimeoutExpired:
                process.terminate()
                process.wait()
                exit_code = None
        signals = {}
        for log in folder.rglob('*.log'):
            with log.open('rb') as stream:
                signals = diagnostics(stream.read(512 * 1024).decode('utf-8', 'replace').splitlines())
                break
        return dict(sha256=game['sha256'], engine=PINNED_TAG, limit_seconds=seconds,
                    early_exit_code=exit_code, observation='Startup only. Gameplay unverified.', **signals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('library', type=Path)
    parser.add_argument('--id', help='Limit the check to one stable game ID')
    parser.add_argument('--seconds', type=int, choices=range(3, 61), default=8, metavar='3-60')
    args = parser.parse_args()
    engine = ROOT / 'launcher/runtime'
    if (runtime.engine_info(engine, verify=True) != PINNED_TAG
            or core.read_json(engine / 'engine.json', {}).get('sha256') != PINNED_SHA):
        parser.error('Prepare the pinned Ruffle runtime first')
    root = args.library.resolve()
    games = personal.validate(json.loads(personal.location(root, 'manifest.json').read_text('utf-8')))
    selected = [game for game in games if not args.id or game['id'] == args.id]
    if not selected:
        parser.error('No matching game')
    for game in selected:
        print(game['id'], flush=True)
        report = probe(root, game, engine, args.seconds)
        core.atomic_json(personal.location(root, f"reports/ruffle/{game['id']}.json"), report)


if __name__ == '__main__':
    main()
