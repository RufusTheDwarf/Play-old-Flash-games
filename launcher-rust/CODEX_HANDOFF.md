# Phase 10 / Codex handoff

## Source base and status

Base: main, `797aef92326566840686358e929d3ce76af64cbf` (tree `de611c85f3a000c318d0900d908f0151bb45ae17`). The commit was Verified. PRs #3, #4, #5, #6, #8 and #7 were all open and unmerged at inspection. This branch starts from that main commit; none of their changes was imported.

Read AGENTS.md, the Windows build guide, the existing launcher handoff, catalog rules, runtime, state and library view. The Python app is unchanged. No local checkout was available: repository reads and writes use the authenticated GitHub connection. No local git status or execution is claimed.

## Files and dependencies

| File | Purpose |
| :--- | :--- |
| Cargo.toml | One package, Rust edition 2021, GPL-3.0-or-later |
| src/lib.rs | Reusable safe-Rust API |
| src/catalog.rs | Embedded schema, URL/payload checks, ID rules |
| src/storage.rs | Bounded reads, path checks, hashing, SWF header |
| src/library.rs | Settings, local game metadata, search/filter/sort |
| src/runtime.rs | Active pointer, metadata digest check, non-executing argument plan |
| src/main.rs | Independent CLI, JSON output and timing harness |
| benchmarks/compare.py | Equivalent subset microbenchmark |
| docs/DECISIONS.md | Feasibility, GUI tradeoffs and security |
| docs/header.svg, README.md | Phase documentation and visuals |
| ../.github/workflows/phase-10-rust.yml | Windows and Linux CI |
| ../README.md | One added link; existing gallery and sections preserved |

Cargo requirements: jsonschema 0.33 (default features disabled), serde_json 1.0, regex 1.11, sha2 0.10, url 2.5, percent-encoding 2.3; tempfile 3 for tests. These are compatible version requirements, not a resolved lock. The authoring environment has no cargo/rustc/rustfmt and cannot access GitHub or crates.io from a shell. Generate Cargo.lock in a trusted Rust environment, inspect all resolved versions and licenses, then commit it. Pin an accepted toolchain and change CI to --locked before distribution. Do not claim a reproducible release build until this is done.

## First local validation

From the clone:

~~~sh
git status --short
git switch phase-10-rust-migration
cd launcher-rust
cargo generate-lockfile
cargo fmt --all
cargo fmt --all --check
cargo clippy --all-targets --all-features -- -D warnings
cargo test --all
cargo build --release
cargo run --release -- catalog ../catalog/games.json
~~~

Inspect any formatting/compiler/lint errors and fix before marking ready. The code was reviewed as source only; rustfmt output has not been generated, compilation and tests have not been executed locally, and benchmark results are not available. The CI result must be checked on the actual PR head. A failing format gate must not be treated as a successful build.

Tests exercise the real checked-in catalog, invalid URLs and rights, Windows filenames, known SHA-256 and read limits, Unix symlinks, temporary local profile and favorites, corrupt SWF, malicious movie path, sorting and category filtering, and engine digest/dry-run behavior. Fixtures are not real executable engines. Add Windows junction tests and differential Python fixtures, including revision records and malformed types.

Check the Python baseline separately from the repository root: install its declared development dependencies, run scripts/validate_catalog.py and the root tests; from launcher run its existing unittest suite according to BUILD_FR.md. Do not reuse a real profile for destructive tests.

## Integration order

| PR | Integration work |
| :--- | :--- |
| #3 / 04.1 | Adopt the authoritative transactional remote catalog/cache and release asset matching. Never enable download from static schema validation alone. |
| #4 / 05 | Read the final per-game save paths and migration rules. Test SharedObjects, backup/restore, reset and rollback before adding write support. |
| #5 / 06 | Keep universal snapshots experimental. Capture and restore are not implemented; no claims of compatibility. |
| #6 / 07 | Retain stable untranslated IDs, locale-independent sort semantics and existing language preference. Match UI strings and restart behavior when a UI is added. |
| #8 / 08 | Port validated graphics profiles, per-game overrides, idle optimizations and artwork behavior with regression tests. Do not invent FPS overrides. |
| #7 / 09 | Integrate XDG profile lookup, platform-specific executable names, safe tar extraction, sanitized external environment and Linux packaging. Runtime names/flags were inspected for comparison; the branch was not merged. |

## Known limits and next work

* This is a CLI, not a replacement for the GUI. No PyO3 bridge, network client, installer, active runtime switching, logging system or actual playback.
* Local library view does not merge catalog aliases, approved revisions, availability or favorites across aliases. Search uses lowercase title/creator only.
* The explicit profile must exist. Linked paths are rejected, even legitimate symlink-based profiles. UTF-8 CLI paths only. Missing/invalid active pointers require an explicit engine directory. No automatic bundled fallback.
* Only v0.8.0 metadata is accepted for planning. The local digest does not verify provenance, executable architecture or CLI compatibility. Do not execute the output. Full SWF decoding, race-proof file access, archive processing, Authenticode and dependency auditing are outstanding.
* The current parser cannot guarantee Python parity for every valid or invalid manifest. Run differential cases before moving authorization logic.
* No benchmark claims. Run the comparison on Windows and Linux with repeated representative workloads, then profile the same full UI behavior before choosing a GUI.

## Before any release

Resolve and commit the dependency graph, review RustSec advisories and licenses, get green CI on both platforms, validate an original demo profile plus a copied real profile, prove data preservation and runtime argument parity, test normal-user NTFS and Linux XDG permissions, provide equivalent GUI functionality and accessibility, preserve Authenticode verification and sign authorized release artifacts with the real publisher certificate. Recompute checksums after signing. Preserve third-party notices and corresponding source availability. Do not include private SWFs or saves.

Keep the PR in draft until the maintainer authorizes review. Do not merge or release from this phase. If later approved, use only squash-and-merge via GitHub and verify the resulting commit signature. Git commit verification is separate from Authenticode.
