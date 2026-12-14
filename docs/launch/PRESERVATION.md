# Preserve Flash Archive itself

Keep historical branches, architecture decisions, phase docs, catalog versions, original game sources, lockfiles, toolchain versions, build reports, rights-cleared artifacts and SHA-256. Preserve third-party notices and corresponding-source obligations. Keep private evidence, secrets and user profiles outside public archives.

For a private backup on trusted storage:
```sh
git clone --mirror https://github.com/RufusTheDwarf/Play-old-Flash-games.git flash-archive.git
git -C flash-archive.git fsck --full
git -C flash-archive.git bundle create ../flash-archive.bundle --all
git -C flash-archive.git bundle verify ../flash-archive.bundle
```
Protect the backup with restricted access; do not redistribute historical objects with unverified rights. Mirror does not capture GitHub release binaries, LFS content, issues or settings; inventory them separately, export permitted data, and test restore to a separate local directory. Retain two independent copies of rights-cleared material.

Software Heritage archives public source and history; Save Code Now can request ingestion. Audit history first, because external copies may be difficult to remove. See https://www.softwareheritage.org/legal/content-policy/ and https://www.softwareheritage.org/how-to-archive-reference-code/ . Zenodo can archive releases and assign a DOI; review archive content, metadata and license before connecting or depositing: https://help.zenodo.org/docs/vcs/archive-software/vcs-upload/ . Neither service is a private backup or a substitute for permission. No external submission authorized.
