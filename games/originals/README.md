<div align="center">

<img src="assets/header.svg" width="100%" alt="Flash Archive Originals"/>

# Phase 11 // Original Flash Games

[![Haxe](https://img.shields.io/badge/Haxe-4.3.7-FF6B35?style=flat-square&logo=haxe)](https://haxe.org/)
[![Format](https://img.shields.io/badge/SWF-AVM2-333333?style=flat-square)](../../docs/ORIGINALS.md)
[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-FFB703?style=flat-square)](../../LICENSE)

[Games](#02--collection) · [Build](#03--build-and-play) · [Tests](#05--validation) · [Technical guide](../../docs/ORIGINALS.md) · [Handoff](CODEX_HANDOFF.md)

</div>

## 01 / Flash Archive Originals

The archive already contains two original demonstrations, Orbit Scout and Summit Sums, published in collection 0.1.1. This branch adds a separate source collection for new Flash games. It keeps the existing demos and public download catalog unchanged.

Each new game uses a native Flash display list, original vector geometry and a small independent Haxe entry point. There is no HTML5 wrapper, JavaScript runtime, Adobe toolchain, advertising or service dependency. Each game has a three-stage campaign, a score, an end screen and a retry action. The shared shell handles the menu, input, pause and native local best scores.

## 02 / Collection

Original cover illustrations are available in each game folder. The gallery below shows actual gameplay captured from Ruffle v0.8.0 in the offline [CI run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192), after sending ordinary keyboard input. Each game folder also includes its captured title screen.

<table>
<tr>
<td align="center" width="33%"><a href="neon-circuit/README.md"><img src="neon-circuit/assets/gameplay.png" width="100%" alt="Neon Circuit gameplay"/><br/>Neon Circuit</a><br/><sub>PUZZLE</sub></td>
<td align="center" width="33%"><a href="ember-depths/README.md"><img src="ember-depths/assets/gameplay.png" width="100%" alt="Ember Depths gameplay"/><br/>Ember Depths</a><br/><sub>PLATFORMER</sub></td>
<td align="center" width="33%"><a href="static-defense/README.md"><img src="static-defense/assets/gameplay.png" width="100%" alt="Static Defense gameplay"/><br/>Static Defense</a><br/><sub>TOWER DEFENSE</sub></td>
</tr>
<tr>
<td align="center"><a href="vector-drift/README.md"><img src="vector-drift/assets/gameplay.png" width="100%" alt="Vector Drift gameplay"/><br/>Vector Drift</a><br/><sub>RACING</sub></td>
<td align="center"><a href="signal-lost/README.md"><img src="signal-lost/assets/gameplay.png" width="100%" alt="Signal Lost gameplay"/><br/>Signal Lost</a><br/><sub>ADVENTURE / PUZZLE</sub></td>
<td align="center"><a href="orbital-siege/README.md"><img src="orbital-siege/assets/gameplay.png" width="100%" alt="Orbital Siege gameplay"/><br/>Orbital Siege</a><br/><sub>ARCADE</sub></td>
</tr>
</table>

| Game | Objective | Input |
| :--- | :--- | :--- |
| Neon Circuit | Rotate connected paths under a clock | Arrows + Space or mouse |
| Ember Depths | Jump across lava, recover embers, reach the lift | Arrows, Space/Up |
| Static Defense | Budget turret placement and survive waves | 1-6 or mouse, Space |
| Vector Drift | Drive through gates on winding courses | Arrow keys |
| Signal Lost | Find cells, power a panel and escape before the battery drains | Arrow keys |
| Orbital Siege | Aim a turret and survive drone formations | Left/Right, Space |

Enter starts, resumes or retries; the menu button also accepts a click. P or Esc pauses. Losing focus clears held keys and pauses the simulation. All six are silent games by design. Scores are saved locally after a completed or failed run if they beat the previous best. A storage error should not prevent play.

## 03 / Build and play

Install [Haxe 4.3.7](https://haxe.org/download/version/4.3.7/) and Python 3.11 or newer. The Haxe executable must be on PATH. No Haxelib packages or proprietary player SDK are required.

From the repository root:

~~~sh
python scripts/build_originals.py --list
python scripts/build_originals.py --game neon-circuit
python scripts/build_originals.py --all
python scripts/validate_originals.py
python scripts/build_originals.py --test
~~~

Each build writes a true SWF and an unpublished JSON metadata record into `build/originals/`. Generated files are ignored by Git. To play locally, open a compiled SWF in the official pinned [Ruffle v0.8.0](https://github.com/ruffle-rs/ruffle/releases/tag/v0.8.0) player or import your own copy through Flash Archive's local import feature. No download release is published by this branch.

Compare clean builds:

~~~sh
python scripts/build_originals.py --all --output build/originals-repeat
python scripts/validate_originals.py --compare build/originals-repeat
~~~

## 04 / Source layout

~~~text
games/originals/
  README.md
  CODEX_HANDOFF.md
  assets/header.svg
  shared/
    Model.hx
    Canvas.hx
    Shell.hx
  tests/ModelTests.hx
  neon-circuit/
    README.md
    game.json
    assets/cover.svg, menu.png, gameplay.png
    src/NeonCircuit.hx
  ember-depths/
  static-defense/
  vector-drift/
  signal-lost/
  orbital-siege/
scripts/
  build_originals.py
  validate_originals.py
  test_originals_ruffle.py
catalog/originals-draft.json
docs/ORIGINALS.md
.github/workflows/phase-11-originals.yml
~~~

Every game directory uses the same four-file pattern. Models contain the actual rules and can be tested with Haxe's interpreter without importing Flash APIs. The shell and renderer are compiled only for Flash.

## 05 / Validation

| Check | Method |
| :--- | :--- |
| Build | Haxe 4.3.7, independent game entry points |
| SWF structure | Bounds, declared length, stage rectangle, frame rate, AVM2 flag, ABC and final End tag |
| Reproducibility | Compare all movie bytes and draft JSON across two builds |
| Gameplay | Deterministic model tests covering campaign completion, loss and scoring |
| Runtime | Pinned Linux Ruffle, Xvfb, actual window captures, menu/start/pause/resume traces |
| Persistence | Signal Lost scripted input, native .sol and reopen check |
| Public catalog | Existing validator; no unpublished asset added |

**Verified CI:** six independent SWFs, identical across two builds, six complete model campaigns, six Ruffle start/input/pause/resume checks inside an isolated network namespace. Signal Lost was completed using real keyboard input and reopened with its saved best score of 1575. Public catalog validation passed with two unchanged entries; the existing root suite reported 14 tests (4 optional image tests skipped). The full Windows/Linux manual playthrough and launcher save integration remain pending.

[Unpublished build and artwork records](../../catalog/originals-draft.json) include the exact SHA-256 and sizes of the movies and captured PNGs. This is not a download manifest.

The current results and remaining manual acceptance tasks are tracked in [CODEX_HANDOFF.md](CODEX_HANDOFF.md) and the [Actions workflow](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/workflows/phase-11-originals.yml). A successful model simulation is not a manual playthrough or a complete Ruffle compatibility report.

## 06 / License

The new game sources, vector art and generated game content are GPL-3.0-or-later. The Haxe compiler is a build tool and its standard library has its own MIT terms. Ruffle is an independent runtime under MIT OR Apache-2.0. No third-party game resources are copied. Read [the technical guide](../../docs/ORIGINALS.md#licensing) for packaging requirements.

<div align="center">

<img src="../../docs/art/footer.svg" width="100%" alt="Flash Archive"/>

Developed by RufusTheDwarf · Published by Onlyrutsuu

Thanks to the Haxe and Ruffle contributors, and to the developers who kept independent browser games alive.

</div>
