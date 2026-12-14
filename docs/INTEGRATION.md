# Phase 15 // Integration, Security & Release Preparation

Release gate: CLOSED. This is an integration branch, not a release.

## First integration checkpoint

Base main: 797aef92326566840686358e929d3ce76af64cbf.
Phase 04.1: ab961614ab5c0d695733906d1b3548dc977b3575 (PR #3).
Phase 05: 5cbdca470f12f43e7d22662c9662fdc7c4dcbdc3 (PR #4).

The superseded combined PR #2 at cbea0d570b08170df51b9d88f26de66d7844a442 is used only as an existing resolution reference. Tree comparison confirmed that the non-overlapping implementation files match the separate phases byte for byte. Added and removed unique UI lines were compared against main; the existing combined UI retains the phase-specific changes. This is not a semantic or runtime proof. The separate catalog and save documentation is restored. Both independent phase heads remain merge parents; the obsolete combined branch is not merged again.

Phase 05 historical Windows CI run 49040493451 failed on the invalid backup filename fixture. Python ZipInfo normalizes separators on Windows when creating ZIP entries. The regression now writes raw ZIP header names rather than relying on platform-dependent archive creation. The importer explicitly rejects noncanonical and encrypted names before reading the manifest or changing progress. A local isolated Python experiment confirmed raw names are retained in orig_filename with both separator settings; it did not execute the launcher suite.

Fresh integrated CI and manual native-save tests remain mandatory. No subsequent phase may be accepted on the strength of earlier isolated CI.

## Next checkpoints

07, 08 and 09 share launcher UI/runtime/state files. Resolve each merge against the current integration tree and run its relevant tests before proceeding. Phase 11 adds original games, but its draft catalog must not become an approved distribution manifest. Phase 12, 13 and 14 form a stacked chain; integrate only once, preserving separate gates. Phase 13 email OTP and Phase 14 overall CI failures block release. Keep phases 06 and 10 experimental and out of the production launcher.

No merge to main, release, deployment, tag or signature assertion is authorized.

## Checkpoint 02 / Internationalization

Phase 07: 4084bb9829f2b815c2b09c5e31e9472dcd97bdb9, PR #6. The preceding integrated push CI 49230565931 completed successfully. Resolved the single overlapping library-menu hunk by keeping translated artwork actions and all save actions. Added French save labels, formatted messages and localized confirmation buttons without changing internal action keys. The offscreen regression now checks the save menu in both languages. Fresh integrated CI remains required.
