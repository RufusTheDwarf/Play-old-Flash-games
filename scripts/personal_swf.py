# SPDX-License-Identifier: GPL-3.0-or-later
"""Read-only evidence for the personal library. Never execute a movie here."""
import hashlib
from pathlib import Path
import re

from launcher.flasharchive import core, swf

RESOURCE = re.compile(rb'(?i)\.(?:swf|xml|json|dat|bin|jpg|png|gif|mp3|ogg|flv|txt)\b')
PREFIX = re.compile(rb'(?i)[a-z0-9_./-]+$')
HOST = re.compile(rb'(?i)https?://([a-z0-9.-]{2,120}\.[a-z]{2,15})')
SCRIPT = re.compile(rb'(?i)\b(?:loadMovie(?:Num)?|loadVariables|loadSound|URLLoader|URLRequest|'
                    rb'XMLSocket|NetConnection|ExternalInterface|preloader(?:main)?|mochiads|adloader)\b')


def evidence(data):
    """Report clues, never treat hyperlinks or ad SDKs alone as dependencies."""
    def strings(pattern):
        return sorted({m.decode('ascii').lower() for m in pattern.findall(data)})[:100]

    resources = set()
    for match in RESOURCE.finditer(data):
        prefix = PREFIX.search(data[max(0, match.start() - 160):match.start()])
        if prefix:
            resources.add((prefix[0] + match[0]).decode('ascii').lower())
        if len(resources) >= 100:
            break
    return dict(resources=sorted(resources), hosts=strings(HOST), calls=strings(SCRIPT),
                nitrome=b'nitrome' in data.lower())


def inspect(path: Path):
    result = dict(size_bytes=path.stat().st_size, sha256=core.digest(path))
    with path.open('rb') as stream:
        header = stream.read(8)
    result['signature'] = header[:3].decode('ascii', 'replace')
    if len(header) != 8 or header[:3] not in (b'FWS', b'CWS', b'ZWS'):
        result['invalid'] = 'Missing or invalid SWF signature/header'
        return result
    if result['size_bytes'] > core.MAX_GAME or int.from_bytes(header[4:], 'little') > 512 * 1024**2:
        result['unsupported'] = 'Exceeds the launcher size limit'
        return result
    try:
        core.swf_check(path)
        result['technical'] = swf.inspect_swf(path)
        with swf.movie_body(path) as (body, end):
            start = body.tell()
            first = body.read(1)
            body.seek(start + (5 + 4 * (first[0] >> 3) + 7) // 8 + 2)
            result['frames'] = int.from_bytes(body.read(2), 'little')
            body.seek(start)
            digest = hashlib.sha256(header[3:4])
            # Keep overlap for resource strings spanning a block boundary.
            clues = {}
            tail = b''
            while block := body.read(2 ** 20):
                digest.update(block)
                for key, values in evidence(tail + block).items():
                    if isinstance(values, bool):
                        clues[key] = clues.get(key, False) or values
                    else:
                        clues[key] = sorted(set(clues.get(key, [])) | set(values))[:100]
                tail = block[-180:]
            result.update(content_sha256=digest.hexdigest(), clues=clues)
            body.seek(start)
            swf.check_tags(body, end, lambda: None)
    except ValueError as exc:
        result['invalid'] = str(exc)
    return result
