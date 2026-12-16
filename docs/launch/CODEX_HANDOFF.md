# Codex handoff / Phase 16

Snapshot 2026-12-14. Account and repository owner confirmed RufusTheDwarf. Branch phase-16-public-launch is stacked on exact phase 15 head 165af6d41eb932eee6961c538731eeb3a3bd8a0b (PR #14). Draft phase 16 PR: https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/15 (base phase-15-integration-release). Main observed at 797aef92326566840686358e929d3ce76af64cbf. Do not treat the stack as integrated main.

Observed CI at phase 15 head: push Launcher validation 49231804226 SUCCESS; PR Internationalization validation 49231811822, Launcher validation 49231811880 and Internationalization tests 49231811840 SUCCESS. The earlier integrated code checkpoint is 22bf66de037584c4a8088d16b5ac8f9420902bd0. The phase 15 handoff records detailed source SHAs, failures and next merge instructions. CI does not prove manual acceptance.

Current releases observed: catalog-0.1.1 (two original SWFs, four PNGs, generator/license) and catalog-0.1.0 (bloons_td.swf, rights unverified). No launcher release observed. Historical CI captures and validation artifacts exist on separate branches; no final distribution build verified here. SignPath acceptance unknown; no production deployment.

## Resume
```sh
git fetch origin
git switch phase-15-integration-release
git status --short --branch
git log --oneline -10
```
If the branch is not local, use git switch --track origin/phase-15-integration-release. Preserve local work. Follow [phase 15 handoff](../PHASE_15_HANDOFF.md): integrate 08, 09, 11, 12, 13, 14 in dependency order, resolve and test each; leave 06/10 separate. Investigate OTP failures without bypassing checks. Reconcile phase 16 against final phase 15 via a normal reviewed merge on the phase 16 branch; avoid replaying shared history. If phase 15 is squash-merged into main, inspect the diff and choose a reviewed retarget/rebase or new integration PR with maintainer approval; never force push automatically.

Read [launch checklist](RELEASE_CHECKLIST.md), [signing](SIGNING.md), [Cloudflare](CLOUDFLARE.md), [rights](CREATOR_PERMISSIONS.md) and [media kit](MEDIA_KIT.md). Use the actual validated components' build commands and test outputs. Run python scripts/validate_launch_docs.py from the root (PyYAML dependency), then the existing catalog and launcher checks. Test GitHub form rendering, internal links and real candidate captures. Update docs after each gate. No merge to main, tag, release, deployment, contact, paid resource or external archive without explicit separate approval. Preserve all historical branches and main protections.

## Validation limits
Phase 16 is documentation and form preparation. No GUI, Ruffle, browser or production runtime tests performed by this phase. No signature, binary SBOM or final artifact bytes verified. GitHub Actions evidence above applies to the parent revision. Run and record new checks at the actual phase 16 head. Existing logo files are identified in MEDIA_KIT.md. Public contact, final screenshots and GitHub settings await maintainer approval.
