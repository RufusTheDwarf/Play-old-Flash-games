# SPDX-License-Identifier: GPL-3.0-or-later
"""Linux/X11 integration smoke test. Use xvfb-run and upstream Ruffle v0.8.0."""
import argparse
import json
import os
import re
import socket
import subprocess
import tempfile
import time
from pathlib import Path

from validate_originals import IDS

SIGNAL_PATH = (
    "Down Down Down Down Right Right Right Right Right Left Up Up Right Right Right Up Up "
    "Right Down Down Right Right Down Down Left Left Left Right Right Right Right Right Up Up "
    "Down Down Left Right Right Right Up Up Up Up "
    "Right Right Down Down Right Right Down Down Left Left Left Left Right Right Right Right "
    "Right Right Right Up Up Left Right Up Up"
).split()


def wait_for(process, log, pattern, timeout=25):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        data = log.read_text(encoding="utf-8", errors="replace")
        match = re.search(pattern, data)
        if match:
            return match
        if process.poll() is not None:
            raise RuntimeError(f"Ruffle exited: {process.returncode}\n{data[-6000:]}")
        time.sleep(0.15)
    raise RuntimeError(f"Missing trace {pattern!r}\n{data[-6000:]}")


def window_for(process):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        result = subprocess.run(["xdotool", "search", "--onlyvisible", "--pid", str(process.pid)],
                                capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            return result.stdout.splitlines()[-1]
        time.sleep(0.2)
    raise RuntimeError("Ruffle window not found")


def send(window, *keys):
    subprocess.run(["xdotool", "windowfocus", "--sync", window], check=True, timeout=10)
    subprocess.run(["xdotool", "key", "--clearmodifiers", "--delay", "90", *keys],
                   check=True, timeout=30)


def hold(window, keys, seconds):
    subprocess.run(["xdotool", "windowfocus", "--sync", window], check=True, timeout=10)
    subprocess.run(["xdotool", "keydown", *keys], check=True, timeout=10)
    try:
        time.sleep(seconds)
    finally:
        subprocess.run(["xdotool", "keyup", *keys], check=True, timeout=10)


def exercise(window, game):
    # Use the normal input surface; no debug flags or model state injection.
    if game == "neon-circuit":
        send(window, "Right", "space")
    elif game == "ember-depths":
        hold(window, ["Right"], 0.35)
        hold(window, ["Right", "space"], 0.32)
    elif game == "static-defense":
        send(window, "1", "2", "3", "space")
        time.sleep(1.7)
    elif game == "vector-drift":
        hold(window, ["Up"], 1.5)
    elif game == "signal-lost":
        send(window, *SIGNAL_PATH[:4])
    elif game == "orbital-siege":
        time.sleep(1.45)
        hold(window, ["space"], 0.5)


def capture(window, target):
    subprocess.run(["import", "-window", window, str(target)], check=True, timeout=15)
    result = subprocess.check_output(["identify", "-format", "%w %h %k", str(target)], text=True)
    width, height, colors = map(int, result.split())
    if width < 500 or height < 300 or colors < 10:
        raise RuntimeError(f"Unexpected screenshot dimensions/colors: {result}")


def run_movie(engine, game, movie, profile, out, replay=False):
    config = profile / "config"
    config.mkdir(parents=True, exist_ok=True)
    (config / "preferences.toml").write_text("enable_openh264 = false\n", encoding="utf-8")
    cache = profile / "cache"
    cache.mkdir(exist_ok=True)
    saves = profile / "saves"
    saves.mkdir(exist_ok=True)
    log = out / (game + ("-reopen" if replay else "") + ".log")
    env = {**os.environ, "RUST_LOG": "warn,ruffle=info,avm_trace=info",
           "WINIT_UNIX_BACKEND": "x11", "XDG_SESSION_TYPE": "x11"}
    args = [str(engine), "--no-gui", "--width", "640", "--height", "420",
            "--open-url-mode", "deny", "--filesystem-access-mode", "deny",
            "--tcp-connections", "deny", "--proxy", "http://127.0.0.1:1",
            "--gamemode", "off", "--volume", "0", "--storage", "disk",
            "--save-directory", str(saves), "--config", str(config),
            "--cache-directory", str(cache), str(movie)]
    with log.open("w", encoding="utf-8") as stream:
        process = subprocess.Popen(args, stdout=stream, stderr=subprocess.STDOUT, env=env)
        try:
            ready = wait_for(process, log, rf"ORIGINALS READY {game} BEST (\d+)")
            if replay:
                return int(ready.group(1))
            if int(ready.group(1)) != 0:
                raise RuntimeError("Expected fresh isolated profile")
            window = window_for(process)
            time.sleep(0.7)
            capture(window, out / f"{game}-menu.png")
            send(window, "Return")
            wait_for(process, log, rf"ORIGINALS START {game}")
            exercise(window, game)
            time.sleep(0.2)
            capture(window, out / f"{game}-gameplay.png")
            send(window, "p")
            wait_for(process, log, rf"ORIGINALS PAUSE {game}")
            send(window, "Return")
            wait_for(process, log, rf"ORIGINALS RESUME {game}")
            if game == "signal-lost":
                send(window, *SIGNAL_PATH[4:])
                victory = wait_for(process, log, r"ORIGINALS END signal-lost 1 (\d+)")
                score = int(victory.group(1))
                if score <= 0:
                    raise RuntimeError("Signal Lost score was not positive")
                if not list(saves.rglob("*.sol")):
                    raise RuntimeError("Expected native SharedObject after victory")
                return score
            return None
        finally:
            process.terminate()
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ruffle", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("build/originals"))
    parser.add_argument("--captures", type=Path, default=Path("build/originals-captures"))
    parser.add_argument("--offline", action="store_true", help="require a network namespace with only loopback")
    args = parser.parse_args()
    if args.offline and any(name != "lo" for _, name in socket.if_nameindex()):
        parser.error("Offline mode requires an isolated network namespace")
    engine = args.ruffle.resolve(strict=True)
    version = subprocess.check_output([str(engine), "--version"], text=True).strip()
    if not re.search(r"\b0\.8\.0\b", version):
        parser.error(f"Expected Ruffle 0.8.0, got {version}")
    out = args.captures.resolve()
    out.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix="flash-originals-") as temp:
        for game in IDS:
            profile = Path(temp) / game
            movie = (args.output / f"{game}.swf").resolve(strict=True)
            score = run_movie(engine, game, movie, profile, out)
            if score is not None:
                persisted = run_movie(engine, game, movie, profile, out, replay=True)
                if score != persisted:
                    raise RuntimeError(f"SharedObject round trip: {score} != {persisted}")
            results.append({"id": game, "menu": "passed", "start": "passed",
                            "pause_resume": "passed", "input_exercised": True, "shared_object_score": score})
            print(f"Ruffle smoke passed: {game}, saved score={score}", flush=True)
    (out / "runtime-report.json").write_text(json.dumps({"ruffle": version, "network_namespace": args.offline, "games": results}, indent=2)+"\n",
                                             encoding="utf-8")


if __name__ == "__main__":
    main()
