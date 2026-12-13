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

## Actual Ruffle captures

<p align="center"><img src="assets/menu.png" width="48%" alt="Orbital Siege menu in Ruffle"/> <img src="assets/gameplay.png" width="48%" alt="Orbital Siege gameplay in Ruffle"/></p>

Captured from the actual SWF in [offline CI run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192), using ordinary controls. The SVG cover is an illustration, not a screenshot. The checked build is 9299 bytes; SHA-256:

`f878d3ea54c6c4044b42d380c12acbab88aec015d2d36332dfaa299e3a4471c7`

The pure model campaign passed; the Ruffle smoke verified menu, start, ordinary input and pause/resume. Manual desktop acceptance remains pending. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
