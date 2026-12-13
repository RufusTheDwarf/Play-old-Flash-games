<div align="center">

<img src="assets/cover.svg" width="420" alt="Signal Lost original cover art"/>

# Signal Lost

Adventure / Puzzle / Flash Archive Originals

</div>

Navigate three grid-based sectors, recover two cells, activate the control panel and reach the exit before the battery runs out.

## Controls and scoring

Arrow keys move one tile. Find both B cells, visit P, then E. Only valid moves consume battery steps. Walls and locked exits block movement.

Enter starts or retries. P or Esc pauses. Losing focus pauses the game until resumed. The local best score is recorded using a game-specific SharedObject when a run ends, if storage is available.

## Build

From the repository root, with Haxe 4.3.7 and Python 3.11 or newer:

~~~sh
python scripts/build_originals.py --game signal-lost
python scripts/validate_originals.py --game signal-lost
~~~

Open `build/originals/signal-lost.swf` in the pinned Ruffle desktop player. The movie is AVM2, 640 x 420 at 30 frames per second. No external assets, services or audio are required. See the [collection guide](../README.md) and [runtime test instructions](../../../docs/ORIGINALS.md).

## Actual Ruffle captures

<p align="center"><img src="assets/menu.png" width="48%" alt="Signal Lost menu in Ruffle"/> <img src="assets/gameplay.png" width="48%" alt="Signal Lost gameplay in Ruffle"/></p>

Captured from the actual SWF in [offline CI run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192), using ordinary controls. The SVG cover is an illustration, not a screenshot. The checked build is 9285 bytes; SHA-256:

`5a9bc6108e304bfeebc58fd077f4fce0abe99eb4a44e88a95f00233118310501`

The pure model campaign passed; the Ruffle smoke verified menu, start, ordinary input and pause/resume. The full campaign also completed in Ruffle and the saved score of 1575 survived a restart. Manual desktop acceptance remains pending. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
