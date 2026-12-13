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

The cover is original vector artwork, not a gameplay capture. Generated draft metadata accompanies the SWF. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
