# Release notes draft

Unpublished. Version undecided; 0.2.0-alpha.1 is a candidate naming proposal only. Do not copy this draft to a release until the checklist passes for the approved scope.

## Added
Candidate scope: local library, catalog synchronization, personal SWF imports, native save backup/restore and English/French UI. Confirm all on the final revision. The existing 0.1.1 catalog lists Orbit Scout and Summit Sums; this is not a new launcher release.

## Changed / Fixed
Phase 15 reports Windows ZIP filename validation and localized save actions corrected. Final regression pending.

## Security
Report completed audits and corrected issues only after verification. Do not expose private vulnerability details.

## Known limitations
Universal Save States and Rust are research; Linux, Web, expanded Originals and optional accounts/friends await integration or acceptance. No claim of full Flash compatibility. Windows signing unconfirmed; historical 0.1.0 builds unsigned.

## Asset manifest (expected names, not downloads)
| Candidate output | Gate |
| --- | --- |
| FlashArchive-Setup.exe | Windows build and signing |
| FlashArchive-Portable.zip | Windows build and signing |
| FlashArchive-Linux-x86_64.tar.gz | Linux build, actual filename confirmed |
| SHA256SUMS.txt | Generated after signing |
| BUILD_REPORT.txt | Final build provenance |
| SBOM | Actual resolved and shipped dependencies |
| THIRD_PARTY_NOTICES.md | Reconciled against package |
| Corresponding sources | Rights and license audit |

No launcher release was observed. Historical catalog releases remain separate. Use the actual names, links and hashes only after authorized publication.
