# Launch plan

The target is a trustworthy, maintainable project, not a launch date. The existing [integration record](../INTEGRATION.md) remains authoritative for implementation. Review scope per edition rather than assuming all branches are production ready.

| Gate | Exit criteria | Audience |
| --- | --- | --- |
| Internal | Integrated code, automated checks, disposable profiles | Maintainer |
| Closed alpha | Manual real-engine smoke tests, rollback, rights review | Invited testers |
| Public beta | Signed or explicitly approved distribution policy, documented limitations and support | Volunteers |
| RC | All scope-specific security, build, usability and recovery gates pass | Public after approval |
| Stable | Reproducible process, final hashes, approvals and monitored rollout | Public after approval |

Windows Python/PySide6 is the current implementation. Linux, Web, originals beyond the historical two, accounts and friends have independent gates. Keep optional social services disabled until security and infrastructure acceptance. Anonymous browsing and local play must not require an account. Rust and universal states are Labs.

## Distribution
Use GitHub releases for reviewed launcher packages, with launcher tags vX.Y.Z and independent catalog tags catalog-X.Y.Z. Web hosting has a separate approval. Provide checksums and corresponding sources with the actual release. No link to a nonexistent artifact. Candidate version 0.2.0-alpha.1 is a proposal from phase 15, not a version decision.

## Onboarding acceptance
Using a new standard-user profile, verify the download page, installer/portable choice, language selection, catalog loading, controls, game launch, save/reopen where supported, local SWF import and uninstall without loss of data. Repeat in English and French. Web acceptance must include anonymous access and browser storage behavior. Only record results after observing them.

## GitHub settings proposal (approval required)
Description: Independent open source Flash game preservation project and Ruffle-powered launcher.
Topics: flash, flash-games, actionscript, swf, ruffle, game-preservation, digital-preservation, game-launcher, retro-gaming, open-source, windows, linux, webassembly. Remove platform topics if the scope changes. GitHub supports up to 20 topics with at most 50 characters each ([docs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/classifying-your-repository-with-topics)).
- [ ] Confirm description, topics and official website URL (no URL yet).
- [ ] Decide whether to enable Discussions and assign moderation ownership.
- [ ] Enable and test private vulnerability reporting before stable launch.
- [ ] Verify issue chooser on the default branch, PR template and support contacts.
- [ ] Review the root README and every historical release link; do not change main protections.
- [ ] Approve publication of each edition, communication channel and any external service separately.
