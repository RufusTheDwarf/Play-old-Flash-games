# Phase 15 // Integration handoff and release gates

## Current Windows-only checkpoint

The maintainer has prioritized the Windows launcher, dynamic store and standalone setup before Linux and Web. See [WINDOWS_DESKTOP.md](WINDOWS_DESKTOP.md). Periodic conditional synchronization and the isolated frozen store/installer acceptance tests supersede the immediate Phase 08 merge recommendation below. Review the exact current CI results and finish Windows 11 standard-user acceptance before further integrations. No new release approval is granted; the overall release remains NO-GO.

Snapshot: 2026-12-14. Maintainer: RufusTheDwarf. Publisher: Onlyrutsuu.
License: GPL-3.0-or-later for project code; archived works retain their own rights.
**Release decision: NO-GO.** This is an unfinished integration, not a release candidate.
Draft pull request: [#14](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/14).
The tested code checkpoint is 22bf66de037584c4a8088d16b5ac8f9420902bd0. Subsequent documentation-only commits need their own CI status checked.

## Source inventory

All SHAs below were observed on GitHub before integration. Use these immutable references, not mutable branch names. Historical CI conclusions are evidence for the original revisions only. PASS on a workflow is not a comprehensive manual acceptance result.

| Phase | Branch | Original SHA | PR | Historical CI run IDs and result |
| --- | --- | --- | --- | --- |
| 01-04 | main | 797aef92326566840686358e929d3ce76af64cbf | base | Desktop 0.1.0 historical; full regression pending |
| 04.1 | phase-04.1-local-independence | ab961614ab5c0d695733906d1b3548dc977b3575 | 3 | 49040489284 PASS |
| 05 | phase-05-save-system | 5cbdca470f12f43e7d22662c9662fdc7c4dcbdc3 | 4 | 49040493451 FAIL; corrected in integration |
| 06 | feature/universal-save-states | fe0d9545457b320ab07b6d983f2f1c78617c830e | 5 | 49041869483, 49041863753 PASS; research only |
| 07 | phase-07-internationalization | 4084bb9829f2b815c2b09c5e31e9472dcd97bdb9 | 6 | 49144603777, 49144603662, 49144596406, 49144596271 PASS |
| 08 | phase-08-performance-optimization | a9d13e3cc04afaf07fc821af8bbf84bcf7452aa9 | 8 | 49145538901, 49145533273 PASS |
| 09 | phase-09-linux-edition | fbbc8e3d402d6c80ccc18f48ebeddb1e7e6eca97 | 7 | 49144639781 PASS; 49144633959 FAIL (Linux build) |
| 10 | phase-10-rust-migration | 137fd5ebebf687e77a87d63c0107a3703a8aec30 | 9 | 49147255252, 49147249041 PASS; preview only |
| 11 | phase-11-original-flash-games | 5c544d9feea01fcf1b7b5ff5f8f6fb13800f5964 | 10 | 49159637201, 49159633068 PASS |
| 12 | phase-12-web-edition | cdcb7918a18fdc8581563a2d72732e097d3d773d | 11 | 49161349624 PASS; 49161345913 FAIL (build on Chromium/WebKit jobs) |
| 13 | phase-13-user-accounts | 1a44e178e2df337b186c0f3d622f4c385d6f48c6 | 12 | 49163563261, 49163558560 FAIL; web 49163563244 PASS |
| 14 | phase-14-friends-system | 5f488fb8c994a51cabc96ec0baa81d3f964d6241 | 13 | 49166052843, 49166046734 FAIL (authenticated suite) |

Historical combined branch phase-04.1-05: cbea0d570b08170df51b9d88f26de66d7844a442, PR #2 closed without merge. It served as a reference for conflict resolution, not an additional phase to merge. Signature test branches: test/github-api-signature fb268c4f7e2113229d3be02c90ec692c9825fc38 and test/github-api-squash-base 2dd868b0ec32840b40cd5eab627634642b0df584. PR #1 merged only into the test branch. Keep all historical branches.

Main ruleset 29384375 is active: signed commits, pull requests, deletion and non-fast-forward protections, no bypass. No settings were changed. The legacy branch protection endpoint returned HTTP 403; the ruleset itself was readable.

## Completed integration

- 72d1e479409ab7d53779976de685e626bc00b837 integrates 04.1 and 05 with both original phase parents. CI 49230565931 passed.
- 22bf66de037584c4a8088d16b5ac8f9420902bd0 integrates phase 07. CI 49230932256, 49230937599, 49230937667 and 49230937901 all passed.
- Save ZIP import now rejects noncanonical member paths and encrypted members before parsing the manifest. The regression fixture writes raw ZIP names in both headers to avoid platform-dependent ZipInfo normalization. No validation was weakened.
- Save actions, confirmation and recovery messages coexist with the French and English launcher UI. Qt tests cover both languages.
- See INTEGRATION.md, CATALOG_SYNC.md, SAVES.md and launcher/CODEX_HANDOFF.md for additional context.

The execution container could not resolve github.com for a normal Git clone; the GitHub API was used instead. No desktop application, SWF player or production deployment was executed here. A subsequent API-based Phase 08 merge attempt exceeded the per-execution tool call limit before it could update the branch. No Phase 08 merge was committed.

## Local continuation

Use a fresh clone or a clean worktree, with no local profile or credentials inside the source tree.

```sh
git clone https://github.com/RufusTheDwarf/Play-old-Flash-games.git
cd Play-old-Flash-games
git fetch origin
git switch --track origin/phase-15-integration-release
git status --short
git log --graph --oneline --decorate -25
git merge-base --is-ancestor 22bf66de037584c4a8088d16b5ac8f9420902bd0 HEAD
git show --stat 22bf66de037584c4a8088d16b5ac8f9420902bd0
```

If the branch has advanced, inspect the new commits first. Read AGENTS.md wherever present and the relevant phase documentation. Use a normal merge, not a force push or history rewrite. Start the next phase with:

```sh
git merge --no-ff --no-commit a9d13e3cc04afaf07fc821af8bbf84bcf7452aa9
git status
git diff --name-only --diff-filter=U
```

Phase 08 conflict decisions (review actual hunks before applying):

| File | Preserve / reconcile |
| --- | --- |
| launcher/flasharchive/runtime.py | Both save_id and profile keyword arguments. Resolve engine version before building graphics arguments. Preserve canonical save directory and spoof URL, storage mode, argument list and existing network/filesystem denial flags. Validate graphics options before save preparation. |
| launcher/flasharchive/state.py | Preserve language, performance defaults, imports and both normalization paths. |
| launcher/flasharchive/library_view.py | Retain translated status_label support and Phase 08 empty-query fast path. |
| launcher/flasharchive/ui.py | Preserve saves and performance imports, translated window/title/status, performance timing, optimized startup/navigation, both menu action sets, optimized table with translated labels, preview cache and translated placeholder. Pass both save_id and profile to play(). |
| README.md | Preserve both phase descriptions without duplicate headings; leave stable release claims unchanged. |

Translate profile controls, confirmation text and errors. Add cross-phase tests exercising profile arguments together with the canonical save identifier, denied access options, locale changes and filtering. Inspect the final diff and run the launcher-validation, internationalization and performance workflows plus the existing local tests using their actual documented commands. A successful historical Phase 08 test does not validate these conflict resolutions.

If tests pass, commit the merge. Otherwise fix the failures or abort the in-progress merge with git merge --abort before starting unrelated work. Push only the integration branch, without force. Repeat with phase 09, then 11, then 12. Phase 13 is based on 12; Phase 14 is based on 13. Integrate the chain in order, validating each intermediate checkpoint; do not replay the common commits twice. Use git merge-base --is-ancestor before each merge. Do not integrate 06 or 10 into the product.

## Experimental decisions

Rust is a separate prototype without demonstrated functional parity or comparable measured startup/RSS/installer data. Keep Python/PySide6 as the product implementation. Benchmark both with identical workloads, hardware, runtime build and measurement protocol before any migration decision.

Universal Save States lacks proven full VM capture and restoration in a new process. SharedObject backup is native game persistence, not a universal save state. Validate AVM1, AVM2, object references, timers, events, rendering and Ruffle version compatibility before changing its experimental status.

## Acceptance matrix

| Domain | Status at tested checkpoint | Evidence still required |
| --- | --- | --- |
| 04.1 / 05 / 07 automated integration | PASS | Rerun at final head |
| Windows graphical launcher/install/update/uninstall | NOT TESTED | Standard user, Unicode/spaces, online/offline, real engine, retained profile |
| Linux | BLOCKED | Merge 09, reconcile failing build, Ubuntu 24.04 x86_64, X11/Wayland |
| Ruffle and native saves | NOT TESTED | Actual game save/restart/export/restore, engine rollback |
| Universal states / Rust | EXPERIMENTAL | Independent research; not release scope |
| Catalog structure | PASS (historical/current CI checks only) | Full final validator and payload verification |
| Catalog redistribution | BLOCKED | Review historical unauthorized or unverified assets |
| FR/EN automated | PASS | Visual and accessibility checks; translate later phases |
| Performance | NOT TESTED | Integrated benchmark and baselines |
| Six original games | BLOCKED | Integrate, reproduce SWFs, individual desktop/web gameplay |
| Web Edition | BLOCKED | Merge and run real Ruffle in Chromium, Firefox, WebKit |
| Accounts | FAIL (historical) | Actual OTP delivery and verification, all account operations |
| Friends | FAIL (historical) | Real authenticated suite, three independent accounts |
| Security | NOT TESTED (complete audit) | Review all integrated components, resolve blocking findings |
| Dependency / license audit, SBOM | NOT TESTED | Actual resolved dependencies and distributed binaries |
| Windows signing | BLOCKED | Approved identity, actual signature and verification |
| Production deployment | NOT TESTED | Local staging and approval; no provisioning |

## Catalog and release inventory

Only two published releases/tags were observed: catalog-0.1.0 (0ee25b119eab2dab631417c32ef3533e26b7f860) and catalog-0.1.1 (83ed0259eebec5a753ceb33ea823947aef56b8a4). No launcher release/tag was observed. The schema 2 catalog version 0.1.1 has two authorized entries, Orbit Scout and Summit Sums. Their SWF, thumbnail and gameplay metadata match the GitHub release asset URL, size and digest fields; the actual bytes were not downloaded in this execution. Bloons Tower Defense remains a public historical release asset with unverified redistribution status and is excluded from the authorized download catalog. Do not reproduce it in any new artifact. Maintainer must review removal or restricted distribution of the existing asset, without rewriting history or silently deleting anything.

## Security and dependency release gates

The original phase 05 Windows CI failure was corrected and the integrated automated tests passed. This does not constitute a full security audit. Do not publish exploit details for unresolved production issues; use a private security advisory or a maintainer-approved private channel.

Historical accounts and friends failures: tests/api.test.mjs polls the fictional local mail inbox and receives HTTP 404 instead of 200. The subsequent actual authenticated social/browser tests are blocked. The signed-fixture integration, social tests and three browser jobs passed separately in 49166052843. Investigate Worker outbound access to the loopback mail sink, OTP callback completion and redacted logs. Do not bypass real OTP, session validation, CSRF, isolation or rate limits. No root cause has been established. Use disposable data and three fictional accounts; test blocking, invisible presence, notification/cache leakage, deletion and revocation across every endpoint.

Audit priorities after merging: URL allowlists and redirects, archive path and symlink handling, size/digest validation, process arguments, update trust, save isolation; Web CSP, origin validation, XSS, CSRF, service workers and untrusted WASM/SWF; API authorization/IDOR, session lifecycle, abuse controls, SQL binding, concurrency and secret handling. Track each actual finding by ID, severity, component, impact, reproduction (private where needed), fix, regression test and verification status. A known failed test is not automatically a confirmed exploitable vulnerability.

Use the resolved lock files, not automatic major-version upgrades. In the relevant environments run python -m pip check, pip-audit, npm ci and npm audit; Rust preview separately with cargo audit and cargo deny check if installed and configured. Record versions, advisory evidence and false-positive decisions. Generate an SPDX or CycloneDX SBOM from actual resolved packages and reconcile it with the binary distribution, Ruffle, Qt/PySide6, fonts, artwork and games. A source dependency manifest is not a complete binary SBOM. Preserve GPL, Ruffle and third-party notices and corresponding-source obligations as applicable.

CI: keep tests separate from publication, default permissions contents: read, avoid untrusted pull_request_target checkout and shell interpolation of untrusted data, pin reviewed external action commits, update deprecated Node 20 actions after compatibility testing. Current workflows still require a consolidated audit; no publication secrets should be accessible to PRs. Do not change main protections.

References:
- https://owasp.org/www-project-application-security-verification-standard/
- https://docs.github.com/en/actions/security-for-github-actions/security-guides/security-hardening-for-github-actions

## Build, signing and distribution

Proposed candidate naming only: 0.2.0-alpha.1 after integration and acceptance of an alpha scope. No version bump or tag authorized. Do not advertise a stable version or release candidate until all required gates pass.

Use the build commands and pinned toolchains documented in each integrated phase. Preserve lockfiles. Record OS/architecture, compiler/runtime versions, source SHA, exact commands, tests and output hashes in BUILD_REPORT.txt. Build Windows installer and portable archive, Linux x86_64 archive and web/dist only after their corresponding gates pass. Inspect extracted archives and exclude secrets, local profiles, tests with private fixtures, user saves and unverified SWFs. Keep generated artifacts local until authorized. Create THIRD_PARTY_NOTICES.md, actual SBOM and release notes with Added, Changed, Fixed, Security and Known issues.

SignPath Foundation is a potential open source signing route, not approved for this project. Its eligibility terms include an already released, actively maintained open source product in the form to be signed and verifiable build provenance. The launcher release requirement is not yet established. Confirm eligibility directly; prepare repository ownership, license, build workflow and audited artifact origin, MFA, roles and manual signing approval. Never invent certificate fingerprints or re-sign upstream executables as project authors. Obtain approval before adding any production signer. Sign project executables and installer as applicable, timestamp and verify every final file, then produce hashes.

Windows checks (run only on actual build artifacts):
```powershell
Get-AuthenticodeSignature .\FlashArchive.exe | Format-List Status,StatusMessage,SignerCertificate,TimeStamperCertificate
signtool verify /pa /v .\FlashArchive.exe
signtool verify /pa /v .\FlashArchive-Setup.exe
Get-FileHash -Algorithm SHA256 .\FlashArchive.exe, .\FlashArchive-Setup.exe
```
Use actual output names; SignTool comes from the Windows SDK. Require trusted valid signatures from the approved publisher and compare the final post-signing SHA-256. Do not treat an unsigned file as signed.

References: https://signpath.org/terms and https://learn.microsoft.com/en-us/windows/win32/seccrypto/signtool

## Cloudflare and rollback

Inspect the existing web Pages and accounts Worker configuration after integration. Use local Wrangler and disposable D1 state, not a live binding. Review migrations and test from an empty DB and a copy of an older schema containing fictional data. Keep production approval and secrets disabled. Never commit real tokens, email credentials, account data or database dumps. Keep anonymous/offline play independent of account availability. Verify quotas and cost limits before provisioning; do not enable paid services.

Rollback: retain verified previous launcher/engine artifacts and profile backups; preserve the last known-good catalog snapshot. Test save restore before destructive changes. Pages/Workers rollback must retain compatibility with the current schema; code rollback does not restore D1. Prefer corrective forward migrations for data preservation. A point-in-time DB restore can discard newer data; document backup, write freeze, recovery point, new-write reconciliation and verification with fictional data. Cloudflare D1 Time Travel currently documents seven days on Free and thirty days on Paid; confirm actual plan and limits when deploying.

References: https://developers.cloudflare.com/d1/reference/time-travel/ and https://developers.cloudflare.com/workers/configuration/versions-and-deployments/rollbacks/

## Privacy and accessibility

The Swiss FADP and, where its territorial scope applies, GDPR require a real operational assessment. The maintainer must approve controller identity/contact, purposes and legal bases, retention periods, processor agreements and international transfers, data rights process, security incident notification, age policy and report handling. Provide account export/deletion and actual session revocation; default to minimum data and opt-in history/presence where applicable. Do not assert legal compliance without review. Test keyboard focus, screen readers, contrast, text scaling, reduced motion and non-audio equivalents for important notifications.

References:
- https://www.edoeb.admin.ch/
- https://eur-lex.europa.eu/eli/reg/2016/679/oj

## Final release checklist

- [ ] All required phase merges are tested at final HEAD.
- [ ] Automated suites pass at final HEAD; graphical desktop and browser acceptance recorded.
- [ ] Actual games run and native saves survive updates and restoration.
- [ ] Catalog payload digests and redistribution rights are verified.
- [ ] All critical/high blocking vulnerabilities resolved and verified.
- [ ] Dependencies, licenses, notices and actual SBOM verified.
- [ ] Build report, artifacts and post-signing SHA-256 recorded.
- [ ] Windows signatures satisfy approved policy.
- [ ] Privacy/terms and operational decisions approved.
- [ ] Local staging, rollback and recovery tested.
- [ ] README/gallery, changelog, release notes and documentation finalized.
- [ ] Maintainer explicitly authorizes squash merge.
- [ ] Final squash commit is Verified.
- [ ] Maintainer separately authorizes release/publication.

Do not merge, tag, publish, provision or deploy as part of this handoff. The current scope is integration and preparation only.
