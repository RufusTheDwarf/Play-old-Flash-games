# Known limitations and testing boundaries

- Published target: v0.1.0, Windows 10/11 x64, installer and portable, Ruffle 0.8.0. Release notes describe the packages; this document is not independent binary verification.
- Executables are unsigned. SHA-256 comparison checks integrity relative to the published checksum file, not publisher identity. Keep security protections enabled.
- Installer and portable share the Windows user profile; separate accounts or VM snapshots prevent test collisions.
- Offline playback and save compatibility vary by game. Some SWFs rely on external resources or unsupported runtime behavior.
- The personal-library redistribution status is unverified. Use authorized local fixtures; do not attach or distribute games or artwork without permission.
- Linux/Web and accounts/friends are not included in this published test target.
- Windows long-path restrictions can affect older save locations; see [Windows compatibility](../WINDOWS_COMPATIBILITY.md).
- A current issue list is available in [GitHub Issues](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues). Search before filing a duplicate.

These are documented limitations, not newly reproduced defects. See [release notes](../RELEASE-v0.1.0.md).
