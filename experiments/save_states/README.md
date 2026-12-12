<div align="center">

<img src="../../docs/art/header.svg" width="100%" alt="Flash Archive"/>

# Flash Archive // Save States

**Phase 06 / Runtime preservation**

[![Status](https://img.shields.io/badge/Status-Experimental-FF6B35?style=flat)](#01--scope)
[![Engine](https://img.shields.io/badge/Ruffle-v0.8.0-E63946?style=flat)](https://github.com/ruffle-rs/ruffle/tree/v0.8.0)
[![License](https://img.shields.io/badge/License-GPL--3.0-FFB703?style=flat)](../../LICENSE)

[Scope](#01--scope) · [Architecture](#02--engine-work) · [Experiment](#03--reproduce-the-test) · [Acceptance](#04--acceptance)

</div>

## 01 / Scope

Some Flash games never offered a way to save progress. Others only saved completed levels. The purpose of this branch is to investigate whether a game can be stopped at a particular moment and continued from that same moment after closing the player.

Phase 05 handles the SharedObject files that a game writes itself. Phase 06 is different: the player would have to preserve its own execution state, including data that the SWF never writes to disk.

The pinned Ruffle desktop build does not expose a save state API. The work therefore belongs primarily in the engine, not in the PySide6 interface. The branch starts from main independently of phases 04.1 and 05. No change is made to the production launcher or the official Ruffle build.

| Component | Current branch |
| :--- | :--- |
| Experimental snapshot file format | Implemented in Python |
| Movie and engine identity checks | Implemented |
| Original AVM1 regression fixture | Source and generator included |
| Engine capture and restoration | Not implemented |
| AVM2 support | Not implemented |
| Launcher slots and controls | Deferred until engine proof |
| Production release | Not planned for this branch yet |

The file format is an experiment. It is not a save state feature by itself. A payload containing arbitrary bytes, an SWF, a screenshot or a SharedObject is not proof of a restorable runtime.

## 02 / Engine work

The exact upstream source for this investigation is [Ruffle v0.8.0](https://github.com/ruffle-rs/ruffle/tree/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3), commit `cd4cb8f45f144d5a9209f496ee09b60ad136b5b3`. The official Windows engine remains pinned by [prepare_runtime.py](../../launcher/tools/prepare_runtime.py).

| Source | State to investigate |
| :--- | :--- |
| [core/src/player.rs](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/core/src/player.rs) | Player, GcRootData, frame execution, timers, RNG and input |
| [core/src/avm1/runtime.rs](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/core/src/avm1/runtime.rs) | AVM1 interpreter and object state |
| [core/src/avm2.rs](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/core/src/avm2.rs) | AVM2 interpreter and object state |
| [core/src/context.rs](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/core/src/context.rs) | Update context and queued actions |
| [desktop/src/player.rs](https://github.com/ruffle-rs/ruffle/blob/cd4cb8f45f144d5a9209f496ee09b60ad136b5b3/desktop/src/player.rs) | Desktop player lifecycle and event handling |

The GC arena is a graph of live objects. Copying the memory of the process is not a portable serialization scheme. A snapshot needs a way to represent object identity, references, cycles and types, then reconstruct them in a new arena. GPU handles, file descriptors and live network connections cannot simply be restored as saved addresses.

```mermaid
flowchart TD
    A[Running SWF] --> B[Frame boundary]
    B --> C[Engine capture]
    C --> D[Opaque snapshot]
    D --> E[Validated state file]
    E --> F[Fresh engine process]
    F --> G[Restore engine state]
    G --> H[Resume execution]
```

Only the validated state file and the test fixture exist here. Capture and restore are the next engine tasks. See [ENGINE.md](ENGINE.md) for the proposed order and rejection conditions. The upstream discussion is [Ruffle issue #1446](https://github.com/ruffle-rs/ruffle/issues/1446); [#18667](https://github.com/ruffle-rs/ruffle/issues/18667) was closed in favor of it.

### State file

```text
Field                 Bytes
Magic                     8
Format version            1
SWF SHA-256              32
Engine SHA-256           32
Payload length            8
Payload SHA-256          32
Opaque payload       variable
```

The fixed header uses big-endian encoding. The payload is limited to 64 MiB for the experiment. A reader rejects an unsupported version, a different movie, a different engine binary, truncated data, extra bytes and a mismatched checksum. Writing uses a temporary file in the destination directory and replaces the old file only after the new data has been flushed. The checksum detects corruption, not authenticity. Never send unknown payloads to an engine deserializer merely because their checksum matches.

## 03 / Reproduce the test

Python 3.10 or newer is sufficient for the experiment. No launcher build, external compiler or third party Python dependency is required.

From the Flash Archive root:

```sh
python -m unittest discover -s experiments/save_states -v
```

To generate the original eight-frame AVM1 movie inside a separate Ruffle checkout, using Git Bash or another shell with the paths adjusted to your machine:

```sh
git clone https://github.com/ruffle-rs/ruffle.git ../ruffle-state-lab
git -C ../ruffle-state-lab checkout --detach cd4cb8f45f144d5a9209f496ee09b60ad136b5b3
python experiments/save_states/build_fixture.py ../ruffle-state-lab/tests/tests/swfs/avm1/flash_archive_checkpoint
cd ../ruffle-state-lab/tests
cargo test -p tests --test tests -- flash_archive_checkpoint
```

The generator refuses to overwrite an existing directory. It produces test.swf, test.toml and output.txt. The SWF updates two ActionScript variables across eight frames, traces their values and stops at the last frame. It uses no SharedObject or network requests. The expected output is calculated independently in Python. The upstream runner must still confirm that the actual player produces it.

```text
experiments/save_states/
    README.md
    ENGINE.md
    state_file.py
    build_fixture.py
    test_experiment.py
```

## 04 / Acceptance

| Test | Required result |
| :--- | :--- |
| Baseline | The pinned Ruffle runner emits the expected trace |
| First checkpoint | Capture at the end of frame 4 |
| Fresh process | Load the same SWF in a new engine process and restore the checkpoint |
| Continuation | Only the expected remaining frames execute; the trace matches frames 5 to 8 |
| Negative control | Loading a different SWF or engine build fails without replacing the active state |
| Object graph | Preserve aliasing and cyclic references in a separate AVM1 fixture |
| Determinism | Preserve timers, RNG and input in dedicated fixtures |
| Isolation | The state experiment never writes to the normal game library |

A successful first checkpoint is only an AVM1 proof of concept. It does not establish universal compatibility. AVM2, asynchronous loading, audio, video and externally observable effects each need their own tests. No save button should appear in the launcher before an engine proof and a separate compatibility review.

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Section divider"/>

**Flash Archive / Onlyrutsuu**

Thanks to the Ruffle contributors and the original Flash developers.

[Back to Flash Archive](../../README.md) · [Ruffle](https://ruffle.rs/)

</div>
