<div align="center">

<img src="assets/cover.svg" width="420" alt="Orbital Siege original cover art"/>

# Orbital Siege

Arcade / Flash Archive Originals

</div>

Rotate a central turret and fire at approaching drones. Survive three progressively faster waves with the station shield intact.

## Controls and scoring

Left/Right rotates the turret. Hold Space to fire. Destroy incoming drones before they reach the station. Five shields and three waves.

Enter starts or retries. P or Esc pauses. Losing focus pauses the game until resumed. The local best score is recorded using a game-specific SharedObject when a run ends, if storage is available.

## Build

From the repository root, with Haxe 4.3.7 and Python 3.11 or newer:

~~~sh
python scripts/build_originals.py --game orbital-siege
python scripts/validate_originals.py --game orbital-siege
~~~

Open `build/originals/orbital-siege.swf` in the pinned Ruffle desktop player. The movie is AVM2, 640 x 420 at 30 frames per second. No external assets, services or audio are required. See the [collection guide](../README.md) and [runtime test instructions](../../../docs/ORIGINALS.md).

The cover is original vector artwork, not a gameplay capture. Generated draft metadata accompanies the SWF. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
