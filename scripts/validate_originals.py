# SPDX-License-Identifier: GPL-3.0-or-later
"""Check generated SWFs and draft metadata; never modify the public catalog."""
import argparse
import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "games" / "originals"
MAX_SIZE = 2 * 1024 * 1024
IDS = ("neon-circuit", "ember-depths", "static-defense", "vector-drift", "signal-lost", "orbital-siege")


def load_games():
    games = {}
    for game_id in IDS:
        game = json.loads((SOURCE / game_id / "game.json").read_text(encoding="utf-8"))
        if game.get("id") != game_id or not re.fullmatch(r"[A-Z][A-Za-z0-9]+", game.get("main", "")):
            raise ValueError(f"Invalid source identity: {game_id}")
        if game.get("license") != "GPL-3.0-or-later" or game.get("version") != "1.0.0":
            raise ValueError(f"Invalid license/version: {game_id}")
        if not all(isinstance(game.get(k), str) and game[k] for k in
                   ("title", "category", "description", "summary", "creator", "publisher")):
            raise ValueError(f"Missing source metadata: {game_id}")
        games[game_id] = game
    return games


def inspect_swf(payload):
    if not 8 <= len(payload) <= MAX_SIZE or payload[:3] not in (b"FWS", b"CWS"):
        raise ValueError("Expected bounded FWS/CWS movie")
    expanded = struct.unpack_from("<I", payload, 4)[0]
    if not 8 <= expanded <= MAX_SIZE:
        raise ValueError("Invalid declared SWF length")
    if payload[:3] == b"CWS":
        decompressor = zlib.decompressobj()
        body = decompressor.decompress(payload[8:], MAX_SIZE + 1)
        if not decompressor.eof or decompressor.unused_data or decompressor.unconsumed_tail:
            raise ValueError("Invalid compressed SWF")
    else:
        body = payload[8:]
    if len(body) + 8 != expanded or not body:
        raise ValueError("SWF length mismatch")

    nbits = body[0] >> 3
    if not 1 <= nbits <= 31:
        raise ValueError("Invalid stage rectangle")
    offset = (5 + 4 * nbits + 7) // 8
    if len(body) < offset + 4:
        raise ValueError("Truncated movie header")
    bits = "".join(f"{b:08b}" for b in body[:offset])
    values = []
    for i in range(4):
        value = int(bits[5 + i*nbits:5 + (i+1)*nbits], 2)
        values.append(value - (1 << nbits) if value & (1 << (nbits-1)) else value)
    width, height = (values[1]-values[0])/20, (values[3]-values[2])/20
    fps, frame_count = struct.unpack_from("<HH", body, offset)
    if (width, height, fps/256) != (640, 420, 30) or frame_count < 1:
        raise ValueError("Unexpected stage dimensions or frame rate")
    offset += 4
    avm2 = abc = False
    ended = False
    while offset < len(body):
        if offset+2 > len(body):
            raise ValueError("Truncated tag")
        tag = struct.unpack_from("<H", body, offset)[0]
        offset += 2
        code, size = tag >> 6, tag & 63
        if size == 63:
            if offset+4 > len(body):
                raise ValueError("Truncated extended tag")
            size = struct.unpack_from("<I", body, offset)[0]
            offset += 4
        if offset+size > len(body):
            raise ValueError("Tag exceeds movie")
        if code == 69 and size == 4:
            avm2 = bool(body[offset] & 8)
            if body[offset] & 1:
                raise ValueError("Network access flag set")
        if code in (72, 82) and size > 0:
            abc = True
        offset += size
        if code == 0:
            ended = size == 0 and offset == len(body)
            break
    if not (avm2 and abc and ended):
        raise ValueError("Missing AVM2 code, attributes or final End tag")
    return {"swf_version": payload[3], "width": int(width), "height": int(height),
            "frame_rate": fps/256, "virtual_machine": "AVM2"}


def validate(output, compare=None, game_id=None):
    games = load_games()
    ids = [game_id] if game_id else games
    for game_id in ids:
        record = json.loads((output / f"{game_id}.json").read_text(encoding="utf-8"))
        path = output / f"{game_id}.swf"
        if path.stat().st_size > MAX_SIZE:
            raise ValueError(f"SWF too large: {game_id}")
        payload = path.read_bytes()
        technical = inspect_swf(payload)
        if (record.get("technical") != technical or record.get("sha256") != hashlib.sha256(payload).hexdigest()
                or record.get("size_bytes") != len(payload) or record.get("filename") != path.name
                or record.get("publication_status") != "unpublished"
                or any(k in record for k in ("download_url", "asset_id"))
                or record.get("rights", {}).get("status") != "authorized"):
            raise ValueError(f"Invalid draft metadata: {game_id}")
        for key, value in games[game_id].items():
            if key != "main" and record.get(key) != value:
                raise ValueError(f"Metadata drift: {game_id}/{key}")
        if compare is not None:
            if payload != (compare / path.name).read_bytes():
                raise ValueError(f"Non-reproducible SWF: {game_id}")
            if record != json.loads((compare / f"{game_id}.json").read_text(encoding="utf-8")):
                raise ValueError(f"Non-reproducible metadata: {game_id}")
        print(f"Validated {game_id} ({len(payload)} bytes, AVM2)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "build" / "originals")
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--game", choices=IDS)
    args = parser.parse_args()
    try:
        validate(args.output, args.compare, args.game)
    except (OSError, ValueError, zlib.error, struct.error) as error:
        parser.exit(1, f"Originals validation failed: {error}\n")


if __name__ == "__main__":
    main()
