<div align="center">

<img src="assets/cover.svg" width="420" alt="Neon Circuit original cover art"/>

# Neon Circuit

Puzzle / Flash Archive Originals

</div>

Rotate the links on three increasingly intricate boards to connect the input to the output. Earn points for speed and efficient turns.

## Controls and scoring

Arrows select a tile; Space or a click rotates it. Each board has a clock. Connect IN to OUT three times. Score rewards time remaining and fewer rotations.

Enter starts or retries. P or Esc pauses. Losing focus pauses the game until resumed. The local best score is recorded using a game-specific SharedObject when a run ends, if storage is available.

## Build

From the repository root, with Haxe 4.3.7 and Python 3.11 or newer:

~~~sh
python scripts/build_originals.py --game neon-circuit
python scripts/validate_originals.py --game neon-circuit
~~~

Open `build/originals/neon-circuit.swf` in the pinned Ruffle desktop player. The movie is AVM2, 640 x 420 at 30 frames per second. No external assets, services or audio are required. See the [collection guide](../README.md) and [runtime test instructions](../../../docs/ORIGINALS.md).

## Actual Ruffle captures

<p align="center"><img src="assets/menu.png" width="48%" alt="Neon Circuit menu in Ruffle"/> <img src="assets/gameplay.png" width="48%" alt="Neon Circuit gameplay in Ruffle"/></p>

Captured from the actual SWF in [offline CI run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192), using ordinary controls. The SVG cover is an illustration, not a screenshot. The checked build is 9462 bytes; SHA-256:

`d33612015ff86508c3e46ffb4ef1524ca0ba0cba8e4bdb780219b7047a8b2927`

The pure model campaign passed; the Ruffle smoke verified menu, start, ordinary input and pause/resume. Manual desktop acceptance remains pending. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
