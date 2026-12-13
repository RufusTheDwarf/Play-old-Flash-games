<div align="center">

<img src="assets/cover.svg" width="420" alt="Static Defense original cover art"/>

# Static Defense

Tower Defense / Flash Archive Originals

</div>

Place turrets on six foundations, earn credits from destroyed invaders and survive three waves without losing all reactor shields.

## Controls and scoring

Click foundations or use 1-6 to build for 45 credits. Space starts a wave. Kills earn credits and points. Protect five reactor shields through three waves.

Enter starts or retries. P or Esc pauses. Losing focus pauses the game until resumed. The local best score is recorded using a game-specific SharedObject when a run ends, if storage is available.

## Build

From the repository root, with Haxe 4.3.7 and Python 3.11 or newer:

~~~sh
python scripts/build_originals.py --game static-defense
python scripts/validate_originals.py --game static-defense
~~~

Open `build/originals/static-defense.swf` in the pinned Ruffle desktop player. The movie is AVM2, 640 x 420 at 30 frames per second. No external assets, services or audio are required. See the [collection guide](../README.md) and [runtime test instructions](../../../docs/ORIGINALS.md).

## Actual Ruffle captures

<p align="center"><img src="assets/menu.png" width="48%" alt="Static Defense menu in Ruffle"/> <img src="assets/gameplay.png" width="48%" alt="Static Defense gameplay in Ruffle"/></p>

Captured from the actual SWF in [offline CI run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192), using ordinary controls. The SVG cover is an illustration, not a screenshot. The checked build is 9516 bytes; SHA-256:

`c7358118e6532acbb7bdff14e45c8f6322764db06521fd37e0b2e0dc62427c7f`

The pure model campaign passed; the Ruffle smoke verified menu, start, ordinary input and pause/resume. Manual desktop acceptance remains pending. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
