<div align="center">
<img src="https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/v0.1.0/docs/art/header.svg" width="100%" alt="Flash Archive"/>
</div>

## Flash Archive v0.1.0

The first Windows desktop edition lets you browse **312 builds grouped under 298 titles** in the GitHub library. Search by title, creator or year, filter by category and save favorites. Flash Archive fetches a game and its supporting files when you select **Download**.

### Choose a Windows x64 package

| Asset | How to use it |
| --- | --- |
| **FlashArchive-Setup.exe** | Run the installer for your Windows account and open Flash Archive from the Start menu. |
| **FlashArchive-Portable.zip** | Extract the complete ZIP into a new folder and open **FlashArchive.exe** there. |
| **SHA256SUMS.txt** | Compare the SHA-256 hash of the downloaded package with its entry in this file. |
| **BUILD_REPORT.txt** | Check the build environment and component versions. |

Both packages include **Ruffle 0.8.0** and all desktop dependencies. Games are downloaded separately. The Windows executables are **unsigned**. Before opening the installer, run the following command in PowerShell from your download folder. For the portable edition, substitute the ZIP filename.

```powershell
Get-FileHash .\FlashArchive-Setup.exe -Algorithm SHA256
```

Stop if the hash differs from the matching entry in **SHA256SUMS.txt**.

### First launch

1. Connect to the Internet for the first library refresh. No account is required. To switch to French, select **Français** in **Settings** and restart the launcher.
2. Open **Available**, select a game you are entitled to use and choose **Download**. The launcher checks the size and SHA-256 of the game and each supporting file against a single Git revision.
3. Open **Installed**, select the title and choose **Play**. You can also add a local SWF through **File → Import SWF**.

### Updates, offline play and saves

The Store checks for library changes in the background. Press **F5** to refresh manually. The last valid library and cached artwork remain available offline. Installed games can run offline if they do not rely on external services.

The installed and portable editions share `%LOCALAPPDATA%\FlashArchive` on the same Windows account. Close a game before using **Library → Saved progress** to export or restore a backup. Support for progress and offline play varies by game.

The library count includes alternate builds. Some titles have provisional identifications. Redistribution rights for the archived games and images remain unverified. Inclusion in the library does not establish permission to redistribute them or guarantee compatibility.

[Installation en français](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/v0.1.0/docs/INSTALLATION_FR.md) · [Library guide](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/v0.1.0/docs/PERSONAL_LIBRARY.md) · [Source and license](https://github.com/RufusTheDwarf/Play-old-Flash-games/tree/v0.1.0) · [Third-party notices](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/v0.1.0/THIRD_PARTY_NOTICES.md)

Flash Archive is licensed under GPL-3.0-or-later. Created and published by Onlyrutsuu. Developed by RufusTheDwarf.

<img src="https://raw.githubusercontent.com/RufusTheDwarf/Play-old-Flash-games/v0.1.0/docs/art/footer.svg" width="100%" alt="Flash Archive footer"/>
