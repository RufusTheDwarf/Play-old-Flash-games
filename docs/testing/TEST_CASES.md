# Test cases // Windows Desktop v0.1.0

Use a standard-user disposable VM or separate Windows test account. Keep a baseline snapshot and original backups. Use original synthetic or explicitly authorized local SWFs and mock download fixtures. Do not use unverified catalog payloads. Record Windows build, CPU/RAM, exact version, package type, test ID, result, elapsed time where relevant and redacted evidence. Mark unavailable scenarios BLOCKED or N/A; do not invent results.

| ID | Procedure | Expected |
| --- | --- | --- |
| T-001 | Install as ordinary user in a clean VM, launch from Start | Application starts without unnecessary elevation |
| T-002 | Extract the whole portable ZIP to a fresh directory and launch | Starts with bundled dependencies intact |
| T-003 | Inspect Store refresh and test download integrity with an authorized fixture in a local test library | Valid bytes accepted; invalid or incomplete bytes rejected |
| T-004 | Launch an installed self-contained authorized game offline | Play works where game supports offline; failure is handled clearly |
| T-005 | Save progress, close game, export backup, restore in disposable profile | Expected progress returns; original backup retained |
| T-006 | Open harmless truncated or malformed test file in a VM | Graceful error; no damage to existing data |
| T-007 | Import original test SWF using File > Import SWF; exercise controls and audio | Supported functions behave; limitations documented |
| T-008 | Review archive/path handling and run existing regression tests using synthetic files | Inputs cannot write outside designated test directories |
| T-009 | Review source dependencies and build metadata | Findings identify package, version, evidence and affected component |
| T-010 | Measure startup, idle RAM/CPU and representative gameplay via Task Manager | Record measurements and environment; no invented performance threshold |
| T-011 | Observe antivirus and SmartScreen with default protections | Record exact warning; never bypass or disable protections |
| T-012 | Uninstall in disposable account after backing up saves | Removal behavior and user-data retention match documented choices |
| T-013 | Disconnect network during refresh or fixture transfer, then reconnect | Previous valid state retained; retry or clear error |
| T-014 | Switch EN/FR and restart; keyboard navigation, text scaling and contrast | Readable UI and functional controls; document defects |
| T-015 | Test menu, input, audio, rendering, level progression and restart with authorized game | Compatibility report distinguishes startup from gameplay |
| T-016 | Use spaces, accents and longer supported paths in test account | No silent loss; unsupported paths produce actionable errors |

For T-003, T-008 and T-013 use source tests or a local fixture only if the published binary does not expose a safe way to exercise the scenario. Never modify remote manifests or production assets. See [Windows compatibility](../WINDOWS_COMPATIBILITY.md), [save guide](../SAVES.md), [personal library guide](../PERSONAL_LIBRARY.md) and [security scope](SECURITY_SCOPE.md).

## Report example

Version: v0.1.0 / Portable / Windows 11 x64 (example only)

| Test | Result | Evidence |
| --- | --- | --- |
| T-001 | N/A | Portable edition |
| T-002 | NOT TESTED | Awaiting clean VM |

Replace this example with actual observations. Do not claim PASS without evidence.
