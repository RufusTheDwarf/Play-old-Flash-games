<div align="center">

<img src="docs/header.svg" width="100%" alt="Flash Archive Rust migration"/>

# Phase 10 // Rust Migration

[![Rust](https://img.shields.io/badge/Rust-2021-FF6B35?style=flat-square&logo=rust)](https://www.rust-lang.org/)
[![License](https://img.shields.io/badge/License-GPL--3.0--or--later-FFB703?style=flat-square)](../LICENSE)
[![Status](https://img.shields.io/badge/Status-Development_preview-333333?style=flat-square)](CODEX_HANDOFF.md)

[Architecture](#02--architecture) · [Build](#03--build) · [Tests](#05--tests-and-benchmarks) · [Handoff](CODEX_HANDOFF.md)

</div>

## 01 / Scope

The desktop launcher stays in Python and PySide6. This branch adds a small independent Rust command-line program for reading the public catalog and local game library, checking installed SWFs, and preparing a Ruffle argument vector without starting the player.

The preview does not install, update, delete, download or run games. It does not modify the user profile. This keeps the first migration review separate from the pending desktop features and makes it possible to compare equivalent core operations before committing to a GUI toolkit.

The source base is main at `797aef92326566840686358e929d3ce76af64cbf`. No pending phase is imported.

## 02 / Architecture

~~~mermaid
flowchart LR
    A[CLI / JSON output] --> B[Catalog validation]
    A --> C[Local library and settings]
    A --> D[Ruffle inspection and dry-run plan]
    B --> E[Canonical catalog schema]
    B --> F[Read-only storage]
    C --> F
    D --> C
    D --> F
    F --> G[Existing user profile]
    D -. no process execution .-> H[Ruffle desktop]
~~~

One Cargo package exposes reusable library functions and an independent executable. There is no workspace, GUI runtime, Python dependency or network client. The existing schema is embedded from the repository, not duplicated.

~~~text
launcher-rust/
  Cargo.toml
  Cargo.lock
  rust-toolchain.toml
  README.md
  CODEX_HANDOFF.md
  docs/
    header.svg
    DECISIONS.md
  src/
    lib.rs
    main.rs
    catalog.rs
    library.rs
    runtime.rs
    storage.rs
  benchmarks/
    compare.py
.github/workflows/phase-10-rust.yml
~~~

See [technical decisions](docs/DECISIONS.md) for the GUI comparison, feasibility study and security boundary.

## 03 / Build

Install [rustup](https://rustup.rs/). The project pins Rust 1.100.1 with rustfmt and Clippy in rust-toolchain.toml; Cargo.lock records the resolved dependency graph. On Windows, use the MSVC toolchain with Visual Studio C++ Build Tools and the Windows SDK. On Linux, install the distribution's C compiler and linker (for example, build-essential on Debian/Ubuntu). Internet access is needed to resolve crates on the first build.

From the repository root:

~~~sh
cd launcher-rust
cargo build --locked --release
cargo run --locked --release -- catalog ../catalog/games.json
cargo run --locked --release -- catalog ../catalog/games.json "scout" title
~~~

Use a copy of a profile or a temporary fixture first. Replace the example path and ID with an installed game. The profile directory is explicit; no automatic discovery or write access is needed.

~~~sh
cargo run --locked --release -- library /path/to/profile
cargo run --locked --release -- library /path/to/profile "" title "" favorites
cargo run --locked --release -- settings /path/to/profile
cargo run --locked --release -- verify /path/to/profile orbit-scout
cargo run --locked --release -- engine /path/to/profile
cargo run --locked --release -- plan /path/to/profile orbit-scout /path/to/ruffle-folder
~~~

On Windows, use a quoted path such as `"$env:LOCALAPPDATA\FlashArchive"` in PowerShell, preferably pointing at a disposable copy instead. Use an explicit engine folder for a bundled installation. The plan prints JSON and does not execute anything. The local engine metadata digest is not independent proof of authenticity. Do not turn the plan into a shell command.

## 04 / Feature status

| Feature | Preview | Remaining |
| :--- | :--- | :--- |
| Catalog | Canonical schema 1/2 and static URL/payload checks | Differential parity tests, release asset authorization and cache |
| Library | Existing game.json and both SWF naming layouts | Catalog/local alias and revision grouping, per-entry diagnostics |
| Search | Title and creator, category filter, title/creator/category sort | Full Unicode casefold and existing rich search fields |
| Settings and favorites | Read JSON and filter local IDs | Defaults and alias parity, atomic writes, UI |
| SWF integrity | Bounded SHA-256, exact size, header check | Full SWF parser parity |
| Runtime | Active pointer or explicit folder, v0.8.0 metadata digest, argument plan | Authentic upstream verification, platform/ABI checks, process supervision |
| Downloads | Not implemented | Async transfers, redirect policy, cancellation and transactional installation |
| Saves | No reads or writes to save data | Phase 05 integration and save path compatibility |
| Universal save states | Not implemented | Experimental engine research from phase 06 |
| Artwork and cache | Metadata is preserved in JSON output | Image validation, private packs, offline cache |
| GUI and internationalization | JSON CLI only | Desktop UI, translations and accessibility tests |
| Graphics profiles | No argument overrides | Phase 08 profile validation and integration |
| Packaging and signing | Source-only prototype | Installer, notices, package reproducibility, Authenticode |

The CLI reports whether verification was actually performed. A valid manifest is not an offer to download. Local metadata does not establish redistribution rights. All unknown user settings remain untouched; malformed metadata produces an error rather than an automatic repair.

## 05 / Tests and benchmarks

~~~sh
cargo fmt --all --check
cargo clippy --locked --all-targets --all-features -- -D warnings
cargo test --locked --all
cargo build --locked --release
~~~

The Windows and Linux workflow runs these checks and a catalog smoke test. Tests use temporary directories and original synthetic headers. No game distribution or binary execution is required.

The benchmark compares isolated JSON decoding, title/creator search, title sorting and bounded file hashing with equivalent Python operations. It deliberately excludes schema validation, GUI initialization, Ruffle and network transfers. Use the same input file, machine and iteration count. Python 3.11 or newer is recommended.

~~~sh
python benchmarks/compare.py target/release/flasharchive-preview ../catalog/games.json ../catalog/games.json --iterations 100
~~~

On Windows add `.exe` to the binary path. For a larger workload use a local, non-distributed fixture and keep the same inputs for both implementations. The script checks the digest, size, row count and match count before printing timings. Repeat runs with warm and cold filesystem caches separately. The [CI smoke run](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49147011488) executed this comparison on the two-entry catalog. It is a correctness and tooling check, not a representative performance baseline. See the handoff for observed timings and validation status.

## 06 / Security and compatibility

The stable launcher remains the only supported playback and installation path. The Rust code is read-only and forbids unsafe Rust in the project modules. It limits reads, rejects unsafe IDs and linked paths, and never invokes an external command. It is not a sandbox and cannot eliminate concurrent filesystem replacement races. Close the existing launcher and test with an isolated profile.

No release has been prepared. A future integration must preserve the current catalog authorization, update signature policy and user data layouts. See the [handoff](CODEX_HANDOFF.md) for release gates.

<div align="center">

<img src="../docs/art/footer.svg" width="100%" alt="Flash Archive"/>

**Flash Archive / Desktop Edition**

Developed by RufusTheDwarf · Published by Onlyrutsuu

Thanks to the Ruffle developers, the Rust community and everyone preserving Flash games.

</div>
