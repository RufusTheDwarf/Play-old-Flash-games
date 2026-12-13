<div align="center">

<img src="assets/cover.svg" width="420" alt="Ember Depths original cover art"/>

# Ember Depths

Platformer / Flash Archive Originals

</div>

Jump across fractured ledges, collect three embers per room and reach the lift. Preserve your three lives through progressively tighter jumps.

## Controls and scoring

Left/Right moves; Up or Space jumps. Collect three embers per chamber and land at the lift. Falling into lava costs a life.

Enter starts or retries. P or Esc pauses. Losing focus pauses the game until resumed. The local best score is recorded using a game-specific SharedObject when a run ends, if storage is available.

## Build

From the repository root, with Haxe 4.3.7 and Python 3.11 or newer:

~~~sh
python scripts/build_originals.py --game ember-depths
python scripts/validate_originals.py --game ember-depths
~~~

Open `build/originals/ember-depths.swf` in the pinned Ruffle desktop player. The movie is AVM2, 640 x 420 at 30 frames per second. No external assets, services or audio are required. See the [collection guide](../README.md) and [runtime test instructions](../../../docs/ORIGINALS.md).

## Actual Ruffle captures

<p align="center"><img src="assets/menu.png" width="48%" alt="Ember Depths menu in Ruffle"/> <img src="assets/gameplay.png" width="48%" alt="Ember Depths gameplay in Ruffle"/></p>

Captured from the actual SWF in [offline CI run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192), using ordinary controls. The SVG cover is an illustration, not a screenshot. The checked build is 9293 bytes; SHA-256:

`ece679574b6c62dde5e258b34cc2ad52fd0a540985bb722aa59966a2c63df40b`

The pure model campaign passed; the Ruffle smoke verified menu, start, ordinary input and pause/resume. Manual desktop acceptance remains pending. No release asset or public catalog entry is claimed.

## License

GPL-3.0-or-later. Developed by RufusTheDwarf, published by Onlyrutsuu. Graphics are drawn by the game source; no third-party sprites or music.
