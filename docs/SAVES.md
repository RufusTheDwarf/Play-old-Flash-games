# Phase 05 / Saved progress

## Saved progress

Ruffle 0.8.0 supports disk-backed SharedObjects. Flash Archive forces disk storage and gives each logical game an isolated directory and a stable file URL:

- Windows: %LOCALAPPDATA%\FlashArchive\saves\games\<game-id>\shared-objects
- Save URL: file:///FlashArchive/games/<game-id>/game.swf

A compatible game writes its own SOL files. Flash Archive does not invent progress for games that never call SharedObject, and this is not a full emulator memory snapshot. The stable URL avoids changing the default SharedObject key when an approved revision changes filename. Games with custom URL checks or hard-coded localPath values still require individual compatibility testing.

Close running games, select the game, then open Library > Saved progress:

- Open save folder: inspect the local files.
- Export backup: create a portable ZIP archive tied to the logical game ID.
- Import backup: validate the archive and replace the selected game's saved progress. A recovery ZIP of previous progress is created first.
- Reset progress: clear the selected game's active saves only after confirmation; retain a recovery ZIP.

Recovery archives remain under saves/backups/<game-id>. Game uninstall, engine activation and launcher upgrades do not remove these directories. An interrupted replacement retains the previous directory or restores it on the next access. The launcher refuses to close normally while its tracked games are running, so management cannot race a normal playback session. Close any orphaned Ruffle process after a crash before managing saves.

On first access, identifiable legacy SharedObjects under the game's old file or directory path are copied into the isolated store. Original legacy files are not deleted. Broadly scoped legacy keys (e.g. file URL root) are not automatically assigned to a game, because ownership is ambiguous. An already initialized game is not automatically remigrated after a reset. Local imports recognized by the catalog can have identifiable isolated saves copied into the logical ID on first access. Review any ambiguous or conflicting legacy save manually.

## Validation

Run the root catalog validation and test suite, then the launcher suite using the pinned Python dependencies:

    python scripts/validate_catalog.py
    python -m unittest discover -s tests -v
    cd launcher
    python -m unittest discover -s tests -v

Windows acceptance before publication:
1. Import an authorized SWF that actually writes a SharedObject. Play, save, close the game, restart the launcher and resume. Verify that two games cannot share save directories.
2. Export, alter progress, import and resume; reset and verify the recovery archive. Try a different game ID and a malformed archive.
3. Update the same game to a compatible revision, switch Ruffle version and reinstall the launcher and game. Confirm the save remains. Repeat with a legacy profile and a normal Windows token.
4. Validate the final installer and its Authenticode signature separately; no release is authorized by this document.

The automatic tests use synthetic data and do not constitute an actual Ruffle gameplay or Windows installer acceptance test.
