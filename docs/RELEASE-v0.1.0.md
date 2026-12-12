<div align="center">
<img src="https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/v0.1.0/docs/art/header.svg" width="100%" alt="Flash Archive"/>

![Desktop Edition](https://img.shields.io/badge/DESKTOP_EDITION-0.1.0-FF6B35?style=flat-square)
![Platform](https://img.shields.io/badge/WINDOWS-x64-333333?style=flat-square)
![Player](https://img.shields.io/badge/RUFFLE-0.8.0-E63946?style=flat-square)
![License](https://img.shields.io/badge/LAUNCHER-GPL--3.0--or--later-FFB703?style=flat-square)
</div>

## Flash Archive // Desktop Edition 0.1.0

Bring your local Flash games into one Windows library. Import a SWF, find it by title, mark it as a favorite and press **Play**. The first desktop release includes Ruffle 0.8.0 and a classic English and French setup wizard. The launcher interface is in English.

### Getting started

1. Download **FlashArchive-Setup.exe** and follow the wizard. For portable use, extract **FlashArchive-Portable.zip** into a new folder and open **FlashArchive.exe** there. Both packages include the player and desktop dependencies.
2. Select **File → Import SWF…** and choose a local game. The launcher keeps a private copy and checks its SHA-256 before playback.
3. Choose **Library → Set local artwork** to attach a thumbnail or gameplay capture. Use **Import artwork pack…** for a reviewed collection of images. The example screenshots show the built-in placeholder.

<img src="https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/v0.1.0/docs/screenshots/launcher.png" width="100%" alt="Local games in Flash Archive on Windows 11"/>

### What's included

- Search, categories, sorting, favorites, installed games and per-game details. Artwork loads on demand and remains available from the local cache.
- Separate catalog and launcher updates. **Refresh catalog** checks stable collection releases. **Discoveries** lists files awaiting review. Approved downloads require matching metadata, size and SHA-256.
- One transfer at a time with progress and cancellation. Compatible installed games work offline. An interrupted catalog refresh keeps the previous snapshot.
- Independent Ruffle update checks and a choice of installed player versions. The launcher checks for application updates separately.

<img src="https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/v0.1.0/docs/screenshots/setup.png" width="75%" alt="Flash Archive setup welcome screen"/>

### Compatibility and verification

This build was tested on Windows 11 x64. Windows 10 and native high-DPI installer layouts still need verification. Ruffle compatibility and online requirements vary by game. The packages contain the launcher and player only. The initial catalog has zero approved game downloads. Third-party games and private artwork require their own permissions.

The Windows binaries are **unsigned**. Use PowerShell `Get-FileHash .\FlashArchive-Setup.exe -Algorithm SHA256` and compare the result with **SHA256SUMS.txt**. Launcher updates require manual installation in this release. The installed and portable editions both keep games, artwork, settings and saves in `%LOCALAPPDATA%\FlashArchive`.

**FlashArchive-Source.zip** contains the launcher source, build instructions and notices. **FlashArchive-Dependency-Sources.zip** contains upstream source archives with a checksum index. The launcher is GPL-3.0-or-later. See the [third-party notices](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/v0.1.0/THIRD_PARTY_NOTICES.md) and [Ruffle source](https://github.com/ruffle-rs/ruffle/tree/v0.8.0).

Created and published by Onlyrutsuu. Developed by RufusTheDwarf.

Thank you to the original game creators, the Ruffle team, archivists and everyone keeping browser games playable.

<img src="https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/v0.1.0/docs/art/footer.svg" width="100%" alt="Thank you for playing"/>
