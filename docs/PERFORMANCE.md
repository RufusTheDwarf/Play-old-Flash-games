<div align="center">

<img src="art/header.svg" width="100%" alt="Flash Archive"/>

# Phase 08 // Performance & Optimization

**Flash Archive / Desktop Edition**

[![Engine](https://img.shields.io/badge/Ruffle-v0.8.0-FF6B35?style=flat)](https://github.com/ruffle-rs/ruffle/tree/v0.8.0)
[![Platform](https://img.shields.io/badge/Windows-x64-E63946?style=flat)](#01--playback)
[![License](https://img.shields.io/badge/License-GPL--3.0-FFB703?style=flat)](../LICENSE)

[Playback](#01--playback) · [Launcher](#02--launcher) · [Benchmarks](#03--benchmarks) · [Validation](#04--validation)

</div>

## 01 / Playback

This branch gives each game a local rendering profile. The launcher normally uses the preferences already stored by Ruffle. A user with a problematic graphics driver or a machine with two GPUs can choose an alternative without editing Ruffle's configuration or changing the SWF.

Open **Tools / Default performance...** to set the default for the library. Select a game and open **Library / Game performance...** to override individual settings for that game. Choose **Inherit** to use the corresponding global setting, or **Use Ruffle preferences** to leave that option entirely under the engine's control. Reset restores the dialog defaults; Save commits the changes.

| Control | Choices | Ruffle argument |
| :--- | :--- | :--- |
| Graphics backend | Engine preference, Automatic, Vulkan, Direct3D 12, OpenGL | `--graphics` |
| GPU power preference | Engine preference, Low, High | `--power` |
| Stage quality | Engine preference, Low, Medium, High | `--quality` |

Changes take effect on the next launch. They do not terminate or restart a running game. The selected backend must be supported by the local driver and GPU; power preference is a request rather than a guarantee that a particular GPU is selected. Stage quality is an ActionScript stage preference. Its effect on rendering and performance depends on the Ruffle implementation and the movie. There is no FPS guarantee.

The launcher does not force a different frame rate. Flash games can depend on their original frame timing. Changing the frame rate could alter gameplay instead of making the emulator faster.

The supported options were checked against the pinned [desktop CLI](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/desktop/src/cli.rs), [graphics enums](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/render/wgpu/src/clap.rs) and [stage quality definitions](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/render/src/quality.rs) of Ruffle v0.8.0. Other engine versions remain usable with no launcher overrides. If an override is active with an unverified version, the launch is rejected with an explanation. Reset the relevant profiles to Ruffle preferences or activate the verified engine. New versions should be added only after checking their options and actual playback.

### Profile storage

The existing settings.json gains an optional performance object:

```json
{
  "performance": {
    "default": {
      "graphics": "default",
      "power": "high"
    },
    "games": {
      "orbit-scout": {
        "power": "low",
        "quality": "medium"
      }
    }
  }
}
```

Per-game keys are logical library IDs. Settings survive application restarts and game revisions that retain the same logical ID. The original game, catalog, engine binary and native saves are not modified. Old profiles without this object use Ruffle preferences as before.

Only recognized option names and values become command-line arguments. The launcher continues to verify the SWF and Ruffle executable before starting the process. Filesystem, TCP and external URL restrictions are preserved. No arbitrary launch arguments are accepted.

## 02 / Launcher

The existing lazy artwork loader is retained. The changes focus on repeated work in the main window and the library.

| Area | Change |
| :--- | :--- |
| Startup | Populate the initial library once instead of refreshing on the first navigation signal |
| Idle CPU | Start the game polling timer only when a game is running; stop it when the last game exits |
| Process exit | Refresh the library once when several games finish in the same poll |
| Filtering | Skip building search strings when the query is empty; compute categories only when needed |
| Favorites | Use set membership during filtering and table population |
| Table | Suspend painting while replacing rows, restore painting and signals even on failure |
| Preview | Reuse the scaled preview until its source or dimensions change |
| Cache | Keep the existing 64-image cache and bound remembered artwork misses to 1,024 entries |

No persistent cache files are removed. Artwork verification and the offline library behavior remain unchanged. A new local artwork association or catalog refresh still clears the negative cache. There is no new network request on the default playback path.

```mermaid
flowchart LR
    A[Global preferences] --> C[Effective profile]
    B[Game overrides] --> C
    C --> D[Validate engine and options]
    D --> E[Verified SWF and Ruffle]
    E --> F[Native Ruffle process]
```

## 03 / Benchmarks

The benchmark uses an original synthetic library, not downloaded games. It runs the actual library filter and records a median, minimum and maximum duration for four cases. The result count and SHA-256 of the ordered IDs make it possible to check that an optimization did not change the result.

From the root of the phase 08 checkout with the existing pinned launcher dependencies installed:

```sh
python launcher/tools/benchmark_library.py --rows 10000 --repeat 15
```

To compare against the exact base of this branch, create a separate worktree. These commands use Git Bash.

```sh
git worktree add --detach ../flash-archive-perf-base 797aef92326566840686358e929d3ce76af64cbf
python launcher/tools/benchmark_library.py --launcher ../flash-archive-perf-base/launcher > before.json
python launcher/tools/benchmark_library.py > after.json
```

Run both with the same interpreter and dependencies on the same machine. The counts and order hashes must match. Compare the median times. CI checks the result equivalence but does not fail solely on noisy timing measurements.

The launcher also records its window construction time in logs/launcher.log under the user profile. This excludes the later asynchronous catalog and update checks. Compare cold and warm startup separately. For actual RAM, CPU and GPU observations, use Task Manager or a profiler while running the same movie, with the same engine build and rendering backend. Record the driver, resolution, system load and game revision. There is no measured universal FPS or RAM improvement claimed by this branch.

## 04 / Validation

From the repository root:

```sh
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
cd launcher
python -m unittest discover -s tests -v
```

The tests cover profile inheritance, resetting overrides, malformed settings, command argument restrictions, unchanged security options, filtering, the negative cache bound, dialog persistence and idle polling.

Before release, verify actual playback on Windows 10 and Windows 11 with a standard user account. Use the original demo games and a personal authorized SWF. Test each backend available on the machine, both GPU power preferences and a reset to the default. Record startup, memory and CPU with the same catalog and display scaling. Test a failed or unavailable graphics backend and ensure that changing the profile permits another launch. Confirm that save data and the offline library remain intact.

The branch starts from main independently of phases 04.1, 05, 06, 07 and 09. When integrating the other branches, retain the per-game save ID, the translated status search, the platform-specific executable and the Linux external-process environment. Translate the new performance dialog in phase 07. Review overlapping edits to runtime.py, library_view.py, state.py and ui.py before the signed squash merge.

The official engine, installer signature policy and release permissions remain unchanged.

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Section divider"/>

**Flash Archive / Onlyrutsuu**

[Back to Flash Archive](../README.md) · [Ruffle](https://ruffle.rs/)

</div>
