# Technical decisions / Rust migration

## Baseline

Main contains a PySide6 shell and Python modules for catalog rules, release discovery, runtime installation, local state, artwork and library rows. The public catalog is independent of the UI. Windows data lives outside the application directory. The existing build bundles Qt and CPython and uses a pinned upstream Ruffle v0.8.0 archive. The launcher update path requires a pinned Authenticode publisher and confirmation.

The stable launcher already separates Ruffle into another process. Replacing Python cannot speed up Flash bytecode, rendering, audio or game logic in that process by itself.

## Feasibility

| Area | Expected effect and verification |
| :--- | :--- |
| Startup | A small native CLI avoids Python/Qt startup, but a Rust desktop renderer may add its own initialization cost. Measure equivalent GUI cold/warm startup before deciding. |
| RAM | Avoiding the interpreter could reduce launcher working set; graphics textures and caches may dominate. Record private working set/RSS separately from Ruffle and its children. |
| CPU | Parsing and filtering may benefit from native code and cached keys. Idle timers, image scaling and I/O can dominate. Measure equal workloads, not language reputation. |
| Size | Compare full installed package, shared dependencies and Ruffle separately. A single optimized Rust binary is not the same as a complete GUI distribution. |
| Memory safety | Safe Rust prevents many lifetime and aliasing errors. Dependencies, FFI, filesystem races and external programs remain security boundaries. |
| Processes | Use a typed argument vector and explicit working directory/environment. Supervise children, handle exit/cancel and avoid shell interpretation. Never execute mutable metadata. |
| Downloads | A future async HTTP client can stream to same-directory staging files with cancellation and bounded size. Bandwidth and disk speed may dominate. Validate every redirect and approved release asset, then commit transactionally. |
| SHA-256 | Stream bounded data, compare size and digest. Python's hashlib already uses native code; Rust is not automatically faster. A mutable manifest digest is not authenticity. |
| Files and archives | Preserve versioned JSON and names. Add platform-aware zip/tar validation, collision and symlink rules, NTFS permissions, atomic commits and rollback before enabling writes. |
| Portability | The preview uses standard filesystem APIs on Windows/Linux. Actual engine ABI, Linux display stack and Windows packaging need platform tests. |
| Build and maintenance | Cargo improves dependency tracking, linting and tests. Compiling a full UI and maintaining a second stack has a cost. The preview pins its CI-resolved dependency graph and observed toolchain. |
| Signing | Cargo builds do not sign executables. Preserve the existing pinned certificate verification path, sign and timestamp release artifacts, then compute checksums. No signing secret belongs in CI source. |
| License | Original code remains GPL-3.0-or-later. MIT/Apache-2.0 dependencies can be compatible with GPLv3; review every resolved license, notices and corresponding source obligations before shipping. Ruffle remains independently licensed. |

## UI evaluation

No GUI dependency is added in this branch. The comparison concerns the maintained projects and documented features, not an untested claim about a specific renderer's memory consumption.

| Candidate | Maturity and dependencies | Accessibility and maintenance | License / decision |
| :--- | :--- | :--- | :--- |
| egui / eframe | Active pre-1.0 immediate-mode toolkit. Native rendering uses a graphics backend and window integration. Windows and Linux supported. Repainting and texture caching need profiling. | AccessKit integration is available on native platforms; verify Windows and Linux screen readers, focus and DPI. Custom desktop widgets may need work. | MIT OR Apache-2.0. Candidate for a compact prototype, not selected yet. |
| iced | Active pre-1.0 Elm-style native GUI with graphics backends including wgpu/software rendering. Declarative state and messages suit a library UI. | Accessibility implementation remains an explicit investigation; upstream PR #1849 was still draft in the 0.15 milestone. Check keyboard and screen reader support before adoption. | MIT. Revisit once UI and accessibility acceptance tests exist. |
| Slint | Declarative native markup compiled with the application, backend-dependent footprint. Desktop Windows/Linux supported. | Standard widgets and accessibility properties exist; verify chosen backend and tooling. Additional markup/build conventions to maintain. | GPLv3 or alternative Slint terms. GPL route is plausible for this GPL project; verify exact component licensing. |
| Tauri 2 | Mature system-webview architecture using WebView2 on Windows and WebKitGTK on Linux. Frontend assets and Rust backend need distinct build and IPC boundaries. | Semantic HTML can help accessibility but depends on implementation and platform webview. Requires capabilities, CSP and strict input handling. | MIT OR Apache-2.0. Adds web stack complexity for this existing Qt app. |
| PySide6 + Rust | Retain the tested Qt UI; first use independent Rust CLI/library, optionally PyO3 native bindings after profiling. | Existing Qt UI behavior and platform accessibility can be retained. FFI and wheel/ABI builds increase packaging complexity; avoid until measured. | Existing Qt licensing obligations remain; PyO3 is MIT OR Apache-2.0. Selected gradual route. |

Upstream documentation consulted on 2026-12-13:

* [egui repository](https://github.com/emilk/egui), [native accessibility](https://github.com/emilk/egui/blob/main/docs/accessibility.md)
* [iced repository](https://github.com/iced-rs/iced), [accessibility work](https://github.com/iced-rs/iced/pull/1849)
* [Slint licensing and platforms](https://slint.dev/faqs), [accessibility properties](https://docs.slint.dev/latest/docs/slint/reference/common/)
* [Tauri 2 prerequisites](https://v2.tauri.app/start/prerequisites/), [capabilities](https://v2.tauri.app/security/capabilities/)
* [PyO3 user guide](https://pyo3.rs/main/), [source and license](https://github.com/PyO3/pyo3)
* [jsonschema 0.33 validator](https://docs.rs/jsonschema/0.33.0/jsonschema/fn.validator_for.html), [feature flags](https://docs.rs/crate/jsonschema/0.33.0/features)

## Data and trust boundaries

The catalog uses the canonical JSON Schema embedded at build time; schema validation has external HTTP and file resolution disabled. The Rust static checks cover top-level and revision payloads, reserved IDs, duplicate IDs/URLs/hashes, pinned project release paths, HTTPS URLs, media extensions and SWF size bounds. They are not yet proven equivalent to every Python rule. In particular, URL normalization, duplicate JSON object keys, integer representations, Unicode handling and Windows device names need differential tests. Nothing is downloaded.

Existing settings and local metadata are retained as JSON values. The preview accepts the legacy game.swf or a digest-named movie and does not repair or rewrite anything. Settings are printed as provided, so keep private output local. Corrupt metadata fails explicitly. Unknown fields, saves, profiles and caches remain on disk untouched. Catalog and installed rows are separate; logical alias grouping is a later integration task.

File reads reject symbolic links and Windows reparse points along existing paths. These are best-effort path checks, not race-proof descriptor-relative traversal. Hard links and concurrent replacement are not excluded. The preview only reads regular files and never spawns an engine. The engine version and digest are read from local engine.json; an attacker who changes both can fool that consistency check. The dry-run plan is not an authorization to launch.

Future write operations must use validated identifiers, platform-safe archive extraction, per-profile locking, bounded transfers, atomic replacements and reviewed recovery semantics. Ruffle should retain deny flags for open URL, filesystem and TCP connections. HTTP access from SWFs is not necessarily blocked by those flags. Preserve the OpenH264 preference initialization and phase-specific save paths when real playback is implemented.

## Benchmark method

The comparison script uses the same bytes and row order, restricts search fields to ASCII to avoid casefold differences and checks match count and digest equality. Parsing is JSON decoding only. Sorting uses title and ID with missing-title ordering. Hashing includes path checks and a 64 KiB buffer in each implementation. It does not measure the entire Python launcher, full catalog validation, graphics or network speed. Hash backend, allocator, filesystem caching and OS-specific overhead can differ. Report machine, toolchain, OS, build mode, input and repetitions. The initial catalog has only two records and is not representative of a large library.

CI collected smoke timings on the two-entry catalog (see the handoff); there is no representative desktop performance result. A later benchmark should add larger deterministic fixtures, compare the full Python catalog validator and library join under equivalent conditions, and measure startup/RSS/CPU/package size with equivalent desktop functionality.
