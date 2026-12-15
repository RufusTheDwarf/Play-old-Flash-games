<div align="center">

<img src="docs/art/header.svg" width="100%" alt="Flash Archive"/>

<img src="https://readme-typing-svg.demolab.com?font=Press+Start+2P&size=12&duration=3000&pause=1200&color=FF6B35&center=true&vCenter=true&width=720&height=48&lines=INSERT+COIN+TO+CONTINUE;THE+GAMES+ARE+STILL+HERE.;PRESS+START." alt="Animated arcade welcome"/>

<br>

**Flash Archive // Play Old Flash Games**

An independent digital preservation project for the games we grew up with.

[![Status](https://img.shields.io/badge/LAUNCHER-0.1.0-FF6B35?style=flat-square)](#03--the-launcher)
[![Platform](https://img.shields.io/badge/WINDOWS-10%2F11_x64-333333?style=flat-square&logo=windows)](#03--the-launcher)
[![Ruffle](https://img.shields.io/badge/EMULATOR-RUFFLE-E63946?style=flat-square)](https://ruffle.rs/)
[![License](https://img.shields.io/badge/PROJECT_LICENSE-GPL_3.0-FFB703?style=flat-square)](LICENSE)

[![Releases](https://img.shields.io/github/v/release/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=E63946&label=Release)](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases)
[![Stars](https://img.shields.io/github/stars/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=FFB703)](https://github.com/RufusTheDwarf/Play-old-Flash-games/stargazers)
[![Last commit](https://img.shields.io/github/last-commit/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=FF6B35)](https://github.com/RufusTheDwarf/Play-old-Flash-games/commits/main)

[![Forks](https://img.shields.io/github/forks/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=FF6B35)](https://github.com/RufusTheDwarf/Play-old-Flash-games/forks)
[![Watchers](https://img.shields.io/github/watchers/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=FFB703)](https://github.com/RufusTheDwarf/Play-old-Flash-games/watchers)
[![Issues](https://img.shields.io/github/issues/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=E63946)](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues)
[![Repository size](https://img.shields.io/github/repo-size/RufusTheDwarf/Play-old-Flash-games?style=flat-square&color=8D1010)](https://github.com/RufusTheDwarf/Play-old-Flash-games)
[![Format](https://img.shields.io/badge/FORMAT-SWF-E63946?style=flat-square)](https://en.wikipedia.org/wiki/SWF)
[![Preservation](https://img.shields.io/badge/MISSION-DIGITAL_PRESERVATION-7B2CBF?style=flat-square)](https://archive.org/)

<br>
<img src="https://api.iconify.design/game-icons/joystick.svg?color=%23FF6B35" width="58" alt="Arcade joystick"/>
<img src="https://api.iconify.design/game-icons/gamepad.svg?color=%23FFB703" width="58" alt="Gamepad"/>
<img src="https://api.iconify.design/mdi/flash.svg?color=%23FF6B35" width="58" alt="Flash symbol"/>
<br>

[**Game library**](#02--game-library) · [**Launcher**](#03--the-launcher) · [**Downloads**](#04--downloads) · [**How to play**](#05--how-to-play-today) · [**Copyright**](#09--preservation-and-copyright)

</div>

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 01 / About the project

Flash games were once a part of everyday life on the Internet. A browser was all you needed to discover a new adventure, play a tower defense game or spend an afternoon trying to beat a high score.

Flash Archive is a personal project created to preserve that experience and make classic browser games easier to access on modern computers, without installing Adobe Flash Player.

Flash Archive Launcher is a free, open source Windows desktop application with a curated catalog and a personal library. Browse games from GitHub, choose **Download** and play compatible titles through [Ruffle](https://ruffle.rs/).

This project has no commercial purpose. There are no plans for advertising, subscriptions, paid access or monetization of third party games. The original developers remain at the heart of the project.

> [!NOTE]
> Desktop Edition 0.1.0 can be built locally. The original manual archive and its bundled Ruffle files are preserved as part of the project history. The launcher uses its own pinned upstream Ruffle release.

### Phase 07 / Internationalization

The launcher offers an English and French interface, with a language preference stored locally. See [Phase 07 // Internationalization](docs/INTERNATIONALIZATION.md) for the implementation and test instructions.

### Phase 07 / Internationalization

The [language settings](docs/i18n/README.md) add an English and French interface. The selected language is applied on restart, independently of the game catalog.

### Windows Desktop / Dynamic Store & Installer

The Windows launcher refreshes the approved GitHub catalog in the background without replacing installed games or saves. See [Windows Desktop finalization](docs/WINDOWS_DESKTOP.md) for the store architecture, setup build and acceptance checklist. The current integration branch is not a new published release.

### The Flash era

Flash made it possible for independent creators to publish interactive experiences directly in a browser. Small games could spread across portals and communities without requiring a conventional installation. Racing, strategy, puzzle, platform and tower defense games were only a few examples of the variety of projects that emerged during this period.

| Year | Event |
| :--- | :--- |
| 1996 | FutureSplash technology evolves into Macromedia Flash |
| 2000s | Browser games and animations become a major part of Internet culture |
| 2005 | Adobe acquires Macromedia |
| 2017 | Adobe announces the planned end of Flash Player |
| December 31, 2020 | Adobe ends support for Flash Player |
| January 12, 2021 | Adobe begins blocking Flash content in Flash Player |
| Today | Emulation and digital preservation projects continue the work |

The loss of a browser plugin did not make the original games less valuable. Flash Archive aims to document their origins and help users play compatible games on modern systems.

Source: [Adobe Flash Player End of Life](https://www.adobe.com/products/flashplayer/end-of-life.html).

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 02 / Game library

<div align="center">
<img src="games/Road_Of_Fury/roadoffury1-menu.png" width="85%" alt="Original Road of Fury main menu"/>
<br>
<sub>ROAD OF FURY // Original Flash game menu</sub>
</div>

### Current archive inventory

| Title or archived build | Creator | File | Approx. size |
| :--- | :--- | :--- | ---: |
| Road of Fury | IriySoft | `Road_of_Fury.swf` | 3.62 MB |
| Road of Fury 2 | IriySoft | `roadoffury2.swf` | 6.49 MB |
| Road of Fury 2 (December build) | IriySoft | `RoF2_23Dec.swf` | 6.52 MB |
| RoadZ | Unconfirmed | `RoadZ.swf` | 4.98 MB |

The inventory records files already present in `games/Road_Of_Fury/`. Their inclusion here does not establish redistribution permission or confirmed Ruffle compatibility. Two additional files, `551cfce133e26222247814.swf` and `56f50cd631cef330693067.swf`, are duplicates of the first two games respectively, according to the existing archive documentation.

Source: [Road of Fury Flash Game Series on Internet Archive](https://archive.org/details/road-of-fury-flash-game-series). The original metadata identifies IriySoft as the creator of the collection.

### Original game gallery

<div align="center">

<img src="games/Road_Of_Fury/__ia_thumb.jpg" width="82%" alt="Road of Fury archive collection thumbnail"/>

<sub>ROAD OF FURY // Archived collection thumbnail</sub>

<h3>ROAD OF FURY</h3>

<img src="games/Road_Of_Fury/roadoffury1-menu.png" width="92%" alt="Original Road of Fury menu"/>

<table>
<tr>
<td align="center" width="50%"><img src="games/Road_Of_Fury/roadoffury1-gameplay1.png" width="100%" alt="Road of Fury gameplay 01"/><br/><strong>Gameplay 01</strong></td>
<td align="center" width="50%"><img src="games/Road_Of_Fury/roadoffury1-gameplay2.jpg" width="100%" alt="Road of Fury gameplay 02"/><br/><strong>Gameplay 02</strong></td>
</tr>
</table>

<h3>ROAD OF FURY 2</h3>

<img src="games/Road_Of_Fury/roadoffury2-menu.png" width="92%" alt="Original Road of Fury 2 menu"/>

<img src="games/Road_Of_Fury/roadoffury2-gameplay1.png" width="92%" alt="Road of Fury 2 gameplay"/>

<img src="games/Road_Of_Fury/roadoffury2-z-Credits.png" width="80%" alt="Road of Fury 2 original credits"/>

<sub>Original screenshots and credits already present in the repository. All third party images remain subject to the rights of their respective owners.</sub>

</div>

### Archive metadata and file identity

| Field | Recorded information |
| :--- | :--- |
| Collection title | Road of Fury - Flash Game Series |
| Creator | IriySoft |
| Internet Archive identifier | `road-of-fury-flash-game-series` |
| Recorded archive date | December 29, 2014 |
| Internet Archive public date | August 1, 2022 |
| Media type | Software |
| File format | SWF |

| Original archive filename | Corresponding file |
| :--- | :--- |
| `551cfce133e26222247814.swf` | `Road_of_Fury.swf` |
| `56f50cd631cef330693067.swf` | `roadoffury2.swf` |

The earlier inventory identified each pair as byte-identical. Duplicate copies do not need to become separate downloadable entries. The identity of RoadZ remains unconfirmed. Keep original metadata and source references when reviewing the collection.

### Future catalog

[Collection 0.1.1](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/tag/catalog-0.1.1) includes **Orbit Scout** and **Summit Sums**. These two original mini-games have separate thumbnails and gameplay images. On a fresh installation, open **All Games** or **Available**, select a title, choose **Download**, then **Play**. No personal SWFs, Flashpoint installation or private artwork packs are needed.

The collection will grow as games are identified, tested and reviewed. Jacksmith, Rogue Soul, and Fireboy & Watergirl remain candidates for investigation. The historical catalog-0.1.0 release includes Bloons Tower Defense, whose redistribution rights remain under review. The launcher excludes it from public downloads and supports importing a local copy. Commercial titles and other third party games are subject to their respective rights and distribution conditions.

Each catalog entry is intended to document the game title, developer, original source, version, file size, SHA-256 checksum, rights status and compatibility with a specific Ruffle build.

A game that opens successfully is not necessarily fully playable. Controls, sound, progression, saving and external dependencies also need to be checked.

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 03 / The launcher

<div align="center">
<img src="https://api.iconify.design/game-icons/joystick.svg?color=%23FF6B35" width="56" alt="Arcade joystick"/>
<br>
<b>One application. Your own game library.</b>
</div>

Flash Archive Launcher, `FlashArchive.exe`, provides a Windows desktop interface for browsing, installing and playing classic Flash games. Desktop Edition was created and published by Onlyrutsuu, with development under the name RufusTheDwarf.

| Feature | Desktop Edition behavior |
| :--- | :--- |
| Game library | Browse the catalog, search by title or developer, filter by category and keep favorites |
| Downloads | Choose eligible games and track one transfer at a time |
| Local library | See installed games and manage local files |
| Play | Launch compatible SWF files with Ruffle |
| Offline mode | Play installed games that do not require external services |
| Catalog synchronization | Discover new games without replacing the launcher |
| File integrity | Validate downloads against recorded SHA-256 checksums |
| Local import | Add SWF files already available on the user's computer |
| Updates | Keep the launcher and catalog versioned separately |

The launcher downloads the games selected by the user from the approved catalog. Browsing and local play require no account. Read the [French build guide](launcher/BUILD_FR.md) for the Windows installer, portable ZIP, checksums, and source build commands. The [test report](launcher/TEST_REPORT.md) describes the local Windows run. On Windows, open [Build Flash Archive.cmd](launcher/Build%20Flash%20Archive.cmd) to build, verify and install the desktop application for your user. The console keeps the result visible and records diagnostics under launcher/logs.

### Desktop architecture

```mermaid
flowchart TD
    A[GitHub repository] --> B[Versioned game catalog]
    A --> C[GitHub Releases]
    D[Authorized external sources] --> E[Download manager]
    B --> F[Flash Archive launcher]
    F --> E
    C --> E
    E --> G[File integrity verification]
    G --> H[Local game library]
    F --> I[Local SWF import]
    I --> H
    H --> J[Ruffle desktop player]
    J --> K[Play]
```

GitHub is the primary distribution infrastructure for the project's software and game files whose redistribution is permitted. Authorized external sources can complement the catalog. The catalog will not depend on the availability of a single archive for every game.

On Windows, local storage is under `%LOCALAPPDATA%\FlashArchive\`. Downloaded files, settings and local library data are stored outside the source repository.

Each game has a compact save folder. On first use, the launcher verifies copies of older saves and keeps the originals. See [Saved progress](docs/SAVES.md) for backup and recovery, and [Windows compatibility](docs/WINDOWS_COMPATIBILITY.md) for path limits and build instructions.

### User experience

The desktop interface takes inspiration from classic browser game menus and arcade libraries. Its focus is a quick path from discovery to play, rather than an account system or a storefront.

| View | Purpose |
| :--- | :--- |
| All Games | Browse and filter the approved catalog and local collection |
| Game details | View original credits, source, size and compatibility notes |
| Downloads | Track size, progress, speed, errors and cancellations |
| Available | Download approved games verified against their release |
| Installed | Play an installed game or choose Update for a new build |
| Favorites | Find starred titles |
| Local Imports | Browse personal SWFs added with File → Import SWF |
| Settings | Configure the local player, storage and display preferences |
| Discoveries | Inspect GitHub SWFs that are unreviewed, unlisted duplicates or inconsistent with the catalog |

### Desktop technology stack

| Component | Proposed implementation |
| :--- | :--- |
| Windows desktop interface | Python and PySide6 Essentials |
| Executable build | PyInstaller |
| Flash playback | Separately versioned Ruffle Desktop |
| Catalog | JSON validated against a versioned schema |
| Distribution | GitHub Releases and authorized external sources |
| Integrity | SHA-256 and exact file size validation |
| Local storage | Windows per-user application data directory |

The first edition uses a compact game list and details panel, a dark Qt stylesheet and a classic Inno Setup wizard. Launcher and emulator update checks have separate startup controls. Launcher installers require a trusted publisher and explicit confirmation to run.

See the [launcher technical guide](docs/LAUNCHER.md) for module boundaries and file handling.

### GitHub collection discovery

At startup and on **Refresh catalog**, the launcher loads the approved catalog and paginates the releases and assets of this repository. Stable collections use tags such as catalog-0.2.0. A GitHub SWF appears as installable only when the approved catalog and release asset agree on its URL, SHA-256 and size, and on its asset ID when recorded. The Discoveries view lists files that need attention. Bloons Tower Defense appears there with unverified redistribution rights.

The library shows a thumbnail beside each title and a separate gameplay screenshot in the details panel. The launcher loads visible artwork on demand, checks the files and caches them for offline browsing. A missing image shows the Flash Archive icon. You can still play the game.

Use **Library → Set local artwork** to replace either image. **Library → Import artwork pack…** applies a reviewed ZIP to matching SWF checksums, including games imported later. The launcher keeps existing images and reports conflicts in local storage. See [Preparing artwork](docs/RELEASES.md#packs-privés) for the manifest format.

An unsuccessful refresh leaves the previous library available. A confirmed asset removal disables fresh installations. Installed files and metadata remain usable offline. Multiple authorized builds share a stable game ID. A change to the selected catalog build offers an explicit update and keeps the existing file and saves.

Maintainers can use `scripts/prepare_game.py` for one game and `scripts/prepare_collection.py` for batches with a CSV worksheet. See the [catalog format](catalog/README.md) and [release workflow](docs/RELEASES.md).


### Windows 11 captures

<img src="docs/screenshots/launcher.png" width="96%" alt="Flash Archive Launcher showing the public library on a clean profile"/>

<img src="docs/screenshots/discoveries.png" width="96%" alt="A discovered collection entry awaiting redistribution review"/>

<img src="docs/screenshots/setup.png" width="70%" alt="Flash Archive Setup showing the illustrated welcome page"/>


<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 04 / Downloads

<div align="center">

[![Open GitHub Releases](https://img.shields.io/badge/GITHUB-RELEASES-E63946?style=flat-square&logo=github&logoColor=white)](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases)

</div>

GitHub Releases hosts game files separately from the Git catalog. The launcher uses an independent release channel. This keeps the source repository easier to clone and lets the launcher download only what it needs.

### Proposed release organization

| Tag example | Purpose | Planned assets |
| :--- | :--- | :--- |
| `v0.1.0` | First launcher version | `FlashArchive-Setup.exe`, `FlashArchive-Portable.zip`, source archives and `SHA256SUMS.txt` |
| `catalog-0.1.1` | Published demo collection | Two original SWFs, four images, generator and license |
| `test-0.0.1` | Infrastructure test | Non copyrighted test asset or an original test game |

Launcher releases and catalog releases follow separate version sequences. The public catalog points to specific assets. The Windows launcher release is still pending.

### Download workflow

```text
Browse catalog
    ↓
Select game
    ↓
Download selected file
    ↓
Verify checksum
    ↓
Add to local library
    ↓
Launch with Ruffle
```

Build the launcher locally using the guide above, or use Ruffle directly as explained below.

### Why Releases instead of Git commits?

The source repository should be easy to clone and review. Large binary files do not need to become part of its commit history simply because they are distributed with an application. Release assets give the launcher stable, versioned file references while allowing users to download games individually.

The catalog references specific published assets. New approved game entries can appear without a new application build. If the network is unavailable, the launcher should preserve the last valid catalog and continue to open compatible local games.

### First distribution test

A clean Windows installation retrieved collection 0.1.1 from GitHub, displayed remote images, downloaded Orbit Scout and played it with Ruffle without elevation. It reopened the game with the launcher network requests blocked.

Read [GitHub Releases preparation](docs/RELEASES.md) for the step-by-step instructions.

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 05 / How to play today

### Install or download Ruffle

1. Visit the [official Ruffle downloads page](https://ruffle.rs/downloads/).
2. Choose the desktop build for Windows, macOS or Linux.
3. Extract the archive or follow the installation instructions for your platform.
4. Open Ruffle and select a local SWF file you are entitled to use.
5. Start playing.

The repository currently contains two Windows Ruffle files:

| File | Description |
| :--- | :--- |
| `Ruffle/ruffle.exe` | Portable desktop executable (25.97 MB) |
| `Ruffle/setup.msi` | Windows installer (9.89 MB) |

Their exact upstream build version is not identified in the existing documentation. Prefer an official current Ruffle build when testing compatibility. See [bundled Ruffle documentation](Ruffle/README-RUFFLE.md) and [license information](Ruffle/LICENSE.md).

### Launch a game from PowerShell

From the repository root, using the existing bundled player and an authorized local SWF:

```powershell
.\Ruffle\ruffle.exe "C:\Path\To\Game.swf"
```

Replace the example path with your own file location. Command line support can vary by Ruffle build. Alternatively, open the file from Ruffle's interface or try the [Ruffle web demo](https://ruffle.rs/demo/).

### Existing Windows files

The original repository includes a portable Ruffle executable and an MSI installer. The preferred option for new tests is to obtain an official current Ruffle build rather than rely on an unidentified bundled version.

For a trusted portable build, open the application and select a local SWF. For the installer, follow the installation wizard after checking the source and version. No administrator privileges should be granted to an unverified file.

### macOS and Linux

Ruffle can also run independently of the Windows launcher. Visit the upstream download page, select the appropriate platform and architecture, and follow the upstream installation instructions. Then open a compatible SWF from local storage.

### Drag and drop or browser playback

Depending on the desktop build, drag a local SWF into the Ruffle window or open it through the file picker. The [Ruffle web demo](https://ruffle.rs/demo/) is another way to test a compatible local SWF without installing the old Adobe plugin.

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 06 / Why Ruffle?

<div align="center">
<a href="https://ruffle.rs/"><img src="https://ruffle.rs/logo.svg" width="160" alt="Ruffle logo"/></a>
<br>

[![Ruffle releases](https://img.shields.io/github/v/release/ruffle-rs/ruffle?style=flat-square&color=FF6B35&label=Upstream%20Ruffle)](https://github.com/ruffle-rs/ruffle/releases)

</div>

Adobe ended support for Flash Player on December 31, 2020, and began blocking Flash content on January 12, 2021. The original player no longer receives security updates.

[Ruffle](https://github.com/ruffle-rs/ruffle) is an independent, open source Flash emulator written in Rust. It supports desktop platforms and the web through WebAssembly. Its ActionScript 1, 2 and 3 compatibility continues to improve, but some games may still have missing features or fail to run.

Some SWF files require additional assets, network services or specific game versions. A downloaded SWF alone may not be enough to reproduce the original experience. Emulation also does not guarantee that untrusted files are safe.

| Problem | Suggested action |
| :--- | :--- |
| Black screen or game not loading | Try an official recent Ruffle build and check compatibility |
| Missing graphics or audio | Check whether required external files are missing |
| Keyboard input not working | Focus the player window |
| Saving not working | Test save behavior and retain local game data |
| Multiplayer not working | Check whether the original game service still exists |

References: [Adobe Flash Player EOL](https://www.adobe.com/products/flashplayer/end-of-life.html) · [Ruffle compatibility](https://ruffle.rs/compatibility) · [Ruffle issue tracker](https://github.com/ruffle-rs/ruffle/issues)

### Ruffle features and limitations

| Feature | Explanation |
| :--- | :--- |
| Open source | The emulator source is available for review and contributions |
| Rust | The desktop emulator is implemented in Rust |
| Desktop support | Upstream builds support Windows, Linux and macOS |
| WebAssembly | The web player runs in modern browser environments |
| ActionScript | Compatibility covers different generations of Flash content with remaining limitations |
| Original plugin | No installation of the discontinued Adobe Flash Player is required |

[![Rust](https://img.shields.io/badge/BUILT_WITH-RUST-CE422B?style=flat-square&logo=rust)](https://www.rust-lang.org/)
[![WASM](https://img.shields.io/badge/WEB-WEBASSEMBLY-654FF0?style=flat-square&logo=webassembly)](https://webassembly.org/)
[![Ruffle source](https://img.shields.io/badge/OPEN_SOURCE-RUFFLE-2E8B57?style=flat-square&logo=github)](https://github.com/ruffle-rs/ruffle)

### Compatibility testing checklist

| Check | What to record |
| :--- | :--- |
| Startup | Whether the menu and initial level load |
| Controls | Keyboard and mouse input, focus and shortcuts |
| Graphics | Missing assets, rendering problems and animation glitches |
| Audio | Music, effects and volume controls |
| Gameplay | Progression, level transitions and game completion where practical |
| Saving | Whether progress can be restored after restarting the player |
| Dependencies | External files, site restrictions or network requirements |
| Environment | Operating system, game file hash and exact Ruffle version |

A test result applies to the particular file and emulator version that were tested. It must not be presented as a guarantee that every build of the game works.

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 07 / Development roadmap

| Phase | Goal | Status |
| :--- | :--- | :--- |
| 01 | Original archive, metadata and manual Ruffle playback | Existing repository |
| 02 | GitHub Releases download test | Planned |
| 03 | Catalog schema and validation tools | Implemented; rights review remains open |
| 04 | First Windows launcher | Implemented in Desktop Edition 0.1.0 |
| 05 | Download manager, checksums and local library | Implemented; preview coverage in the test report |
| 06 | Windows packaging and public launcher release | Local build script available; publication pending |
| 07 | Expanded catalog and community contributions | Planned |

The initial target is Windows. Support for other operating systems may be considered later. Ruffle itself already supports Windows, macOS and Linux.

### Repository structure today

```text
Play-old-Flash-games/
├── README.md
├── LICENSE
├── Ruffle/
│   ├── README-RUFFLE.md
│   ├── LICENSE.md
│   ├── ruffle.exe
│   └── setup.msi
└── games/
    ├── Road_Of_Fury/
    │   ├── SWF files
    │   ├── Screenshots
    │   └── Internet Archive metadata
    └── Un autre jeu/
        └── jeu
```

The last folder contains a placeholder, not a playable game. The diagram groups existing archive files for readability.

### Launcher source layout

```text
Play-old-Flash-games/
├── README.md
├── LICENSE
├── catalog/
│   ├── games.json
│   └── games.schema.json
├── launcher/
│   ├── main.py
│   ├── flasharchive/
│   │   └── assets/
│   ├── installer/
│   ├── tools/
│   ├── tests/
│   └── build.ps1
├── docs/
├── tests/
└── .github/
    └── workflows/
```

This tree shows the Desktop Edition sources alongside the original archive. The local build outputs stay under launcher/dist. The repository retains the game inventory, historical archive metadata, and third party notices for rights review.

### Preparation pack

The following documentation and validation files originated in the preparation pack. Desktop Edition builds on the existing catalog and validation workflow.

```text
catalog/
├── README.md
├── games.json
├── games.schema.json
└── review-queue.json
docs/
├── INSTALLATION_FR.md
├── LAUNCHER.md
└── RELEASES.md
scripts/
├── release_test.py
└── validate_catalog.py
tests/
└── test_preparation.py
.github/
└── ISSUE_TEMPLATE/
    └── game-suggestion.yml
COPYRIGHT.md
TAKEDOWN.md
THIRD_PARTY_NOTICES.md
CONTRIBUTING.md
requirements-dev.txt
.gitignore
```

| File | Purpose |
| :--- | :--- |
| [Public catalog](catalog/games.json) | Approved downloads and checksums for the live library |
| [Review queue](catalog/review-queue.json) | Titles to investigate, not download instructions |
| [Catalog schema](catalog/games.schema.json) | Structure of public entries |
| [Installation guide](docs/INSTALLATION_FR.md) | French setup instructions |
| [Release guide](docs/RELEASES.md) | Test release and validation workflow |
| [Contribution guide](CONTRIBUTING.md) | How to propose games and improvements |

From the repository root, prepare the Python validation environment and run the checks:

```powershell
python -m pip install -r requirements-dev.txt
python scripts/validate_catalog.py
python -m unittest discover -s tests
```

The validator checks the catalog format, not the actual availability, legal status or playability of every game.

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 08 / Contributing

Anyone interested in Flash games, software development or digital preservation is welcome to contribute.

A game suggestion should include its original title, creator, original publication source, version, available rights or licensing information, and any known compatibility issues. If you have tested it, record the Ruffle version and what worked or failed. Screenshots may be included where appropriate and permitted.

| Contribution | How to help |
| :--- | :--- |
| Suggest a game | Open an issue with the original source and rights information |
| Report a problem | Include game version, Ruffle version and reproduction steps |
| Improve documentation | Submit a pull request |
| Help with the launcher | Discuss a feature or fix before implementing it |
| Report a rights concern | Contact the maintainer privately where possible |

Do not upload third party game binaries as attachments or pull requests unless their redistribution is authorized. A public download link, a free original release or a successful compatibility test does not establish permission to redistribute a game.

[Open an issue](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues/new) · [View pull requests](https://github.com/RufusTheDwarf/Play-old-Flash-games/pulls)

### From a game suggestion to an approved entry

1. Identify the original developer, game title and publication source.
2. Record the original filename and version information.
3. Review the license and retain evidence of redistribution permission if applicable.
4. Test a legitimate local copy using a recorded Ruffle version.
5. Calculate its SHA-256 and size and record any required external resources.
6. Publish an eligible asset or reference an authorized external source.
7. Validate the catalog entry and submit it for review.

The public catalog and review queue have separate purposes. A proposed game does not become publicly downloadable until the necessary checks are complete.

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 09 / Preservation and copyright

Flash Archive is an independent, free and open source digital preservation project. Its purpose is to document the history of Flash gaming and make legitimate access to classic games easier, not to profit from the work of their creators.

All third party games, characters, artwork, sounds and trademarks remain subject to their respective rights holders and applicable licenses. The project's GPL-3.0-or-later license does not apply to third party content simply because it appears in the repository or catalog.
### Distribution policy

The project aims to host game files only where redistribution is permitted. Games with unclear rights may be documented in the catalog, linked to legitimate sources or made available through local import without being hosted by Flash Archive. Existing archive files are subject to review; their current presence is not a claim of authorization.

We respect the decisions of original developers, including developers who continue to distribute, sell or maintain their games. Flash Archive is not affiliated with Adobe, Ruffle, Flashpoint Archive, Internet Archive or the original game studios.

### Rights holders and removal requests

If you are a developer, publisher or authorized representative and believe material in Flash Archive infringes your rights, or wish to request its removal, please contact the maintainer through [the project owner's GitHub profile](https://github.com/RufusTheDwarf). If you cannot reach the maintainer privately, you can open an issue containing only a non-sensitive summary or use [GitHub's copyright reporting process](https://docs.github.com/en/site-policy/content-removal-policies/dmca-takedown-policy).

Please identify the game or material, the relevant repository, catalog or release URL, and your relationship to the work. Please do not post private contact details or identity documents in public issues.

We will review requests promptly and remove or disable access to the affected material when appropriate, including relevant release assets and catalog entries. Where necessary, we will also review repository history and other copies under our control. We cannot remotely remove files already downloaded by users or control independent forks and external archives.

A removal procedure complements, but does not replace, the need for permission to distribute copyrighted material.

### Licensing

The original Flash Archive software is licensed under the [GNU General Public License v3.0 or later](LICENSE) (GPL-3.0-or-later). Previously published material under CC0 1.0 retains its original permissions. Ruffle and other dependencies retain their own licenses. Ruffle is distributed under MIT or Apache 2.0 terms, with bundled notices available in `Ruffle/LICENSE.md`.

Related documents: [Copyright policy](COPYRIGHT.md) · [Removal requests](TAKEDOWN.md) · [Third party notices](THIRD_PARTY_NOTICES.md).

<p align="center"><img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:8D1010,50:FF6B35,100:FFB703" width="85%" alt="Arcade section divider"/></p>

## 10 / Acknowledgements

| Project or creator | Contribution |
| :--- | :--- |
| [Ruffle](https://ruffle.rs/) | Modern Flash emulation |
| [Flashpoint Archive](https://flashpointarchive.org/) | Preservation of web games and animations |
| [Internet Archive](https://archive.org/details/softwarelibrary_flash) | Historical software collections and archival metadata |
| [Newgrounds](https://www.newgrounds.com/) | An enduring community of independent creators |
| IriySoft | Original Road of Fury series, as credited in the archive metadata |
| Original game developers | The games and memories that inspired this project |

### Other preservation initiatives

| Project | Role |
| :--- | :--- |
| [Internet Archive](https://archive.org/details/softwarelibrary_flash) | Historical software and Flash collections |
| [Flashpoint Archive](https://flashpointarchive.org/) | Preservation and playback of web games and interactive content |
| [Newgrounds](https://www.newgrounds.com/) | Original browser games, animations and creator communities |
| [Ruffle](https://ruffle.rs/) | Independent Flash emulation |

Ruffle and Flashpoint have complementary purposes. Ruffle recreates the Flash runtime, while Flashpoint organizes and preserves web content, including games that may need additional resources. Flash Archive is an independent project inspired by this wider preservation community, not a replacement for it.

Original credits: [IriySoft](https://iriysoft.com/) and [Road of Fury archive metadata](https://archive.org/details/road-of-fury-flash-game-series). The rights and creative contributions of original game developers remain central to the collection.

Technical references: [Ruffle Wiki](https://github.com/ruffle-rs/ruffle/wiki) · [Ruffle releases](https://github.com/ruffle-rs/ruffle/releases) · [GitHub Releases documentation](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

Visual resources: [Capsule Render](https://github.com/kyechan99/capsule-render), [Readme Typing SVG](https://github.com/DenverCoder1/readme-typing-svg), [Iconify](https://iconify.design/) and [Shields.io](https://shields.io/).

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=rect&height=4&color=0:FFB703,50:FF6B35,100:E63946" width="100%" alt="Arcade divider"/>

## THANK YOU FOR PLAYING

<img src="https://api.iconify.design/game-icons/joystick.svg?color=%23FF6B35" width="48" alt="Arcade joystick"/>
<img src="https://api.iconify.design/game-icons/gamepad.svg?color=%23FFB703" width="48" alt="Gamepad"/>
<img src="https://api.iconify.design/mdi/flash.svg?color=%23FF6B35" width="48" alt="Flash symbol"/>

**The golden age of browser gaming deserves to be remembered.**

**Created and published by Onlyrutsuu. Developed and maintained by RufusTheDwarf.**

# [RufusTheDwarf](https://github.com/RufusTheDwarf)

[![GitHub](https://img.shields.io/badge/GITHUB-RUFUSTHEDWARF-181717?style=flat-square&logo=github)](https://github.com/RufusTheDwarf)
[![GPL-3.0](https://img.shields.io/badge/PROJECT_LICENSE-GPL_3.0-FFB703?style=flat-square)](LICENSE)
[![Ruffle](https://img.shields.io/badge/EMULATOR-RUFFLE-FF6B35?style=flat-square)](https://ruffle.rs/)

[![Star](https://img.shields.io/badge/STAR_THE_PROJECT-FFB703?style=flat-square&logo=github&logoColor=181717)](https://github.com/RufusTheDwarf/Play-old-Flash-games/stargazers)
[![Issues](https://img.shields.io/badge/REPORT_AN_ISSUE-E63946?style=flat-square&logo=github&logoColor=white)](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues)

**INSERT COIN. PRESS START. PLAY AGAIN.**

<img src="https://readme-typing-svg.demolab.com?font=Press+Start+2P&size=11&duration=3200&pause=1200&color=FFB703&center=true&vCenter=true&width=700&height=44&lines=GAME+OVER%3F+NOT+YET.;SEE+YOU+IN+THE+NEXT+LEVEL." alt="Animated arcade footer"/>

<img src="docs/art/footer.svg" width="100%" alt="Flash Archive footer"/>

</div>
