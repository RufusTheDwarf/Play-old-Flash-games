<div align="center">

<img src="art/header.svg" width="100%" alt="Flash Archive"/>

# Phase 09 // Linux Edition

**Flash Archive / Desktop Edition**

[![Target](https://img.shields.io/badge/Linux-x86__64-FF6B35?style=flat&logo=linux)](#01--platform)
[![Ruffle](https://img.shields.io/badge/Ruffle-v0.8.0-E63946?style=flat)](https://github.com/ruffle-rs/ruffle/releases/tag/v0.8.0)
[![License](https://img.shields.io/badge/License-GPL--3.0-FFB703?style=flat)](../LICENSE)

[Platform](#01--platform) · [Run](#02--run-from-source) · [Build](#03--portable-build) · [Validation](#04--validation)

</div>

## 01 / Platform

The Linux edition uses the existing Qt launcher and a native Ruffle executable. It does not run the Windows build through Wine. The first target is Ubuntu 24.04 on x86_64, matching the upstream Ruffle Linux build environment. Compatibility with other distributions, older glibc versions, ARM and macOS is not established.

| Component | Windows | Linux |
| :--- | :--- | :--- |
| Ruffle | ruffle.exe in ZIP | ruffle in tar.gz |
| Game library | LOCALAPPDATA/FlashArchive | XDG_DATA_HOME/FlashArchive |
| Build | PowerShell and Inno Setup | Python and PyInstaller |
| Distribution | Setup and portable ZIP | Portable tar.gz |
| Launcher updates | Authenticode-gated installer | Manual replacement |
| Catalog and SWFs | Shared format | Shared format |

On Linux, XDG_DATA_HOME defaults to ~/.local/share when unset, empty or relative. Games, catalog snapshots, Ruffle configuration, saves and settings remain outside the application directory. Removing or replacing the portable directory does not remove the user profile.

The official Ruffle Linux archive for the pinned version is ruffle-0.8.0-linux-x86_64.tar.gz. Its published SHA-256 is:

```text
3b11e856b7676fd95ec96175e252675b9a0dfdf9fe4de802f5a4196a399bfb79
```

The launcher matches the platform and architecture before accepting an asset, checks its exact URL, size and SHA-256, and rejects unsafe archive members. Only regular files and directories are extracted, without restoring archive ownership or special permissions. The executable receives normal execute permission and the upstream license is retained. Engine updates continue to use the versioned runtime directory and activation pointer.

The Windows signing path is unchanged. Linux does not download or execute a Windows setup file. Future signed Linux update support is a separate task.

## 02 / Run from source

Use a regular user account, CPython 3.14 and the pinned requirements. Ubuntu 24.04 needs the usual Qt X11 libraries and graphics/audio runtime. On a minimal desktop installation, install the missing system packages with the distribution package manager.

```sh
sudo apt update
sudo apt install libgl1 libegl1 libxkbcommon-x11-0 libxcb-cursor0 \
  libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 \
  libxcb-xinerama0 libxcb-xinput0 libxcb-xfixes0 libasound2t64 \
  libfontconfig1 libgtk-3-0t64 libvulkan1 mesa-vulkan-drivers
```

The system packages may already be present. Python 3.14 must be installed separately if it is not provided by your distribution. Do not replace the system Python.

From the repository root:

```sh
cd launcher
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python tools/prepare_runtime.py
python main.py
```

Start the application from an ordinary graphical session. The preparation tool downloads and validates the official Linux engine. Select a catalog game or import a personal SWF, then launch it. No administrator permission is needed for normal playback.

## 03 / Portable build

From the activated Linux virtual environment in launcher:

```sh
python -m pip install -r requirements-build-linux.txt
python tools/build_linux.py
```

The build runs the catalog validator, repository tests and launcher tests, prepares the pinned Ruffle engine, packages the Qt application and runs the frozen application check. It does not install or publish anything.

```text
launcher/dist/linux/
    FlashArchive/
        FlashArchive
        _internal/
        runtime/
        licenses/
        LICENSE.txt
        THIRD_PARTY_NOTICES.md
        LINUX.md
        package-check.json
    FlashArchive-Linux-x86_64.tar.gz
    SHA256SUMS.txt
```

Verify and extract the archive before running it.

```sh
cd dist/linux
sha256sum -c SHA256SUMS.txt
tar -xzf FlashArchive-Linux-x86_64.tar.gz -C /path/to/new-directory
/path/to/new-directory/FlashArchive/FlashArchive
```

Create the destination directory first. Keep the entire FlashArchive directory together. A tar archive preserves the symbolic links required by the Linux frozen application. The SHA-256 file detects accidental changes; it is not an independent publisher signature. No release artifact is distributed until approved.

The Linux package includes the catalog schema rather than a static game manifest. A fresh offline profile may therefore show an empty library until synchronized. The original review metadata changes in phase 04.1 must be integrated separately.

## 04 / Validation

The Linux test suite checks platform asset selection, XDG paths, archive traversal, symbolic and hard links, duplicate names, executable permissions and the refusal to fetch a Windows installer on Linux. The existing Windows and Linux runtime tests cover version activation, rollback and launch arguments. The build check verifies the packaged Qt resources, schema and Ruffle binary, including its version output.

PyInstaller changes library lookup paths for frozen programs. Before starting Ruffle, the Linux launcher restores the original LD_LIBRARY_PATH, so Ruffle uses the system libraries rather than unrelated libraries bundled for Qt. See [PyInstaller subprocess guidance](https://pyinstaller.org/en/stable/common-issues-and-pitfalls.html#launching-external-programs-from-the-frozen-application). Linux portable builds depend on the host glibc; build and test on the oldest supported distribution before expanding compatibility.

The final graphical acceptance remains mandatory.

1. Start a fresh Ubuntu 24.04 desktop profile, synchronize the catalog and install the original demo games. Verify public images and local imports.
2. Play a game under X11 or XWayland with audio enabled. Repeat offline and with the previous engine version activated.
3. Replace the portable directory with a newer build and confirm that the game library and settings survive.
4. Test the existing Windows build after integrating the platform changes. Keep its Authenticode policy intact.

The automated offscreen test is not proof that gameplay, audio, Vulkan or Wayland work on every machine. Record the actual distribution, graphics backend and test results before claiming support.

<div align="center">

**Flash Archive / Onlyrutsuu**

[Back to Flash Archive](../README.md) · [Qt Linux requirements](https://doc.qt.io/qt-6/linux-requirements.html) · [Ruffle](https://ruffle.rs/)

</div>
