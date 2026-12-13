# Phase 11 / Codex handoff

## Base and scope

Main at `797aef92326566840686358e929d3ce76af64cbf`, tree `de611c85f3a000c318d0900d908f0151bb45ae17`. PRs #3 (local independence), #4 (saves), #5 (experimental save states), #6 (i18n), #8 (performance), #7 (Linux) and #9 (Rust preview) were open/unmerged. No other branch has been imported. The API connection was authenticated as RufusTheDwarf. The environment has no local checkout, Haxe or Ruffle and shell DNS access to GitHub is unavailable; compilation and runtime tests use GitHub Actions, not an invented local run.

The existing Orbit Scout and Summit Sums generator, catalog entries, archive inventory, launcher and notices are preserved. Original demo reproduction requires the prior PySide6 build; do not replace the demos with these games.

## Implementation

Six folders each contain a game.json descriptor, game class, cover SVG and README. All classes compile independently through scripts/build_originals.py. Model has pure simulation state; Canvas wraps the Flash display list; Shell handles events, menu/pause/end, traces and game-specific SharedObject best score. The ModelTests interpreter target exercises the same model rules as the SWF, not a Python rewrite. No network APIs are used by the games.

| Title | Gameplay model |
| :--- | :--- |
| Neon Circuit | N/E/S/W bitmask rotation, route connectivity, three board clocks |
| Ember Depths | Gravity, ledge landing, lava and life loss, gems and exit lift |
| Static Defense | Tower purchase, range and cooldown, enemy waves, reactor shields |
| Vector Drift | Steering, acceleration/braking, road boundaries, gate and time scoring |
| Signal Lost | Grid collision, two collected cells, panel and exit, step battery |
| Orbital Siege | Rotation and cooldown, bullet/drone collisions, wave and shield state |

The stage is 640x420 at 30 FPS, AVM2. The build enables native Flash trace output, not the Haxe overlay. Haxe 4.3.7, Python 3.11+, no Haxelib packages. See docs/ORIGINALS.md for references, compiler invocation and publication requirements. Output lives under build/originals and build/originals-captures; no generated SWFs or private save files belong in Git. Cover illustrations are explicitly not screenshots. The UI uses device fonts and deliberately contains no audio.

## Validation

The workflow is [Phase 11 CI](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/workflows/phase-11-originals.yml). Run the following from a clean clone:

~~~sh
python scripts/build_originals.py --all
python scripts/build_originals.py --all --output build/originals-repeat
python scripts/validate_originals.py --compare build/originals-repeat
python scripts/build_originals.py --test
~~~

Runtime integration: run scripts/test_originals_ruffle.py under Xvfb with the verified official Ruffle Linux v0.8.0 executable. The artifacts include SWF/JSON, actual screenshots and logs if generated successfully. Inspect the exact CI head before interpreting any result. Initial run [49158573647](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49158573647) found unqualified static helper calls and Haxe's on-screen trace behavior. Fixed with explicit Model calls and -D native_trace. The subsequent [run 49158900943](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49158900943), commit c73805a, passed all steps: six SWFs built twice with identical bytes, six pure model campaigns completed, failure and scoring assertions passed, public catalog validated with two entries, all six opened and accepted start/pause/resume in Ruffle v0.8.0 on Linux. Signal Lost completed through real keyboard input and reopened with its native saved best score of 1575. The 12 captured menu/gameplay PNGs were reviewed as a contact sheet. The first runtime smoke used a failing proxy and deny flags, not an isolated network namespace. The next [run 49159221192](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49159221192) at eb56460 passed all steps: pinned Haxe SHA, double compile and exact equality, all six model campaigns, catalog validation, existing root unittest suite (14 tests, 4 optional PySide6 image tests skipped), all six Ruffle smoke tests with ordinary gameplay actions inside a fresh network namespace, full Signal Lost campaign and .sol reopen (1575). The verified artifact contains both license notices, SWFs, draft JSON and 12 genuine 640x420 PNGs. Gameplay captures were visually checked and all PNG bytes were copied from the run's export without alteration. See catalog/originals-draft.json for exact digests, sizes, source commit and provenance. The final asset/documentation commit retains the same Haxe game code; CI checks the draft record against newly generated SWFs and committed PNGs. No full manual playthrough or Windows Ruffle test is claimed.

## Remaining checks

* Review the green CI evidence and rerun the final head checks if source changes. Verify each stage visually and play all six manually in Windows and Linux. Recheck resize, focus pause, key repeat, mouse hit regions, score, failure, retry, slow-runner timing and accessibility.
* Verify SharedObject storage for each title and launcher-level phase 05 save backup/restore. Keep game IDs and SWF file paths stable; native save identity can depend on the movie path. No universal save-state compatibility is promised.
* Validate the original public catalog and existing root and launcher suites independently. The new source paths are isolated; the existing Python packages and runtime binaries are untouched.
* Use the captured menu/gameplay PNGs for release artwork, or replace them with reviewed new captures after a game change. Review colors/text contrast before final publication. Keep generated SWFs and private profiles out of Git. Exact digests and sizes are produced by the build metadata and must match the distributed assets.
* Verify corresponding source and license notices for every released SWF; include the Haxe standard library MIT notice. Review potential title/trademark collisions before publication. No release is authorized.

## Integration with prior phases

| PR | Integration |
| :--- | :--- |
| #3 | Use real authorized release assets with transactional catalog sync, not generated draft JSON. |
| #4 | Test native SharedObjects in per-game save paths and backup/restore. |
| #5 | Keep engine snapshots experimental; no dependency. |
| #6 | Keep stable IDs; game UI is English, independent from launcher locale. |
| #8 | Do not override native frame rate; check profiles and artwork cache with actual SWFs. |
| #7 | Use official Linux runtime and XDG profile conventions when testing actual launcher imports. |
| #9 | Catalog remains implementation-independent; Rust preview can read the eventual approved manifest. |

Keep the PR in draft. Only squash-and-merge after authorization; verify the resulting GitHub signature. Do not publish a release or merge main from this phase.
