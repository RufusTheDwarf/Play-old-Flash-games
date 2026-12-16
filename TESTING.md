# Flash Archive // Community Testing Program

Help improve the Windows Desktop Edition by testing ordinary workflows, documenting compatibility, reviewing code or responsibly reporting security issues. No programming experience is required.

## Start here

1. Choose the published [v0.1.0 release](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/tag/v0.1.0), Windows 10 or 11 x64. The portable and installer editions share a user profile on the same account. Use a separate test account or disposable VM and back up existing saves before testing.
2. Download FlashArchive-Portable.zip or FlashArchive-Setup.exe and SHA256SUMS.txt from the same release. Verify the matching digest before extraction or execution.
3. The executables are unsigned. A matching digest does not establish publisher identity or prove safety. Keep antivirus and OS protections enabled; stop on a mismatch or security warning you cannot independently resolve. Never run as administrator just for testing.
4. Use the [installation guide in French](docs/INSTALLATION_FR.md) or [release guide](docs/RELEASE-v0.1.0.md).
5. Choose one or more [test cases](docs/testing/TEST_CASES.md). Record PASS, FAIL, BLOCKED, NOT TESTED or N/A. A report of successful tests is also useful.

In PowerShell, from the download directory:

```powershell
Get-FileHash -LiteralPath .\FlashArchive-Portable.zip -Algorithm SHA256
Get-FileHash -LiteralPath .\FlashArchive-Setup.exe -Algorithm SHA256
Get-Content -LiteralPath .\SHA256SUMS.txt
```

Run only the hash command for the package downloaded. Compare the complete hexadecimal digest with the corresponding filename. Stop if different.

## Send results

| Report | Destination |
| --- | --- |
| Reproducible defect | [Bug report](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues/new?template=bug-report.yml) |
| Game compatibility | [Compatibility report](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues/new?template=compatibility-report.yml) |
| Test results, including successful tests | [Testing report](https://github.com/RufusTheDwarf/Play-old-Flash-games/issues/new?template=testing-report.yml) |
| Suggestions and usability feedback | [Discussions](https://github.com/RufusTheDwarf/Play-old-Flash-games/discussions) |
| Security issue | [Private reporting](SECURITY.md) |

Include version or commit, installer/portable/source, Windows version and architecture, test IDs, exact steps, expected/actual result, reproducibility and redacted evidence. Do not upload SWFs, private saves, credentials or personal paths.

## Limits

Read [known limitations](docs/testing/KNOWN_ISSUES.md) and [security scope](docs/testing/SECURITY_SCOPE.md). This program covers the existing release, not an approval of Phase 15/16 or future Linux, Web, accounts or friends releases. Use only original or lawfully obtained and authorized test content; do not download or redistribute unverified library assets for this campaign.

Participation is voluntary and unpaid. English and French reports are welcome.
