# Saved progress

Flash Archive gives each game its own Ruffle disk store. A game that calls `SharedObject.getLocal` can save progress in a SOL file. A game that never writes progress cannot be resumed this way.

## Storage

The public catalog ID remains stable across approved SWF revisions. A local import keeps its full `local-<SHA-256>` ID. The launcher still checks the SWF digest before play. Only the name of the save folder changes.

| Item | Location |
| --- | --- |
| Active store | `%LOCALAPPDATA%\FlashArchive\saves\v2\<key>\so` |
| Movie URL passed to Ruffle | `file:///FlashArchive/games/_/game.swf` |
| Typical file under the active store | `localhost\FlashArchive\games\_\game.swf\progress.sol` |
| Automatic recovery archives | `%LOCALAPPDATA%\FlashArchive\saves\backups\<key>\<random>.zip` |

Catalog keys start with `g-` followed by the full ID. Local keys start with `l` followed by the 52 lowercase Base32 characters of the complete digest, without padding. These namespaces cannot overlap, even on a case-insensitive volume. No mapping file needs repair or synchronization.

[Ruffle's SharedObject code](https://github.com/ruffle-rs/ruffle/blob/v0.8.0/core/src/shared_object.rs) derives the key from the movie URL or a valid ancestor selected by the game. Separate `--save-directory` arguments isolate even root-scoped objects. The constant URL keeps the same key after reinstall or an update. Games that depend on the old literal URL, a hard-coded local path or a particular version of their own data format need individual testing.

## Migration and conflicts

On first play or save management, the launcher looks for the game's old `saves/games/<id>/shared-objects` directory. It maps the old movie and game folder keys to the new URL and preserves broader keys within that isolated store. A single interrupted prior replacement can be read from its previous directory. An old `legacy-migrated.json` means this game already handled its earlier sources, even if the marker is unreadable. This prevents an older alias from reversing a reset.

For games without that marker, the launcher also looks for identifiable shared saves under the real movie folder and the isolated stores of recognized imports. It leaves unowned keys above the old shared game folder alone. The original files stay in place.

The launcher writes a separate staging tree, checks each copy against its source with SHA-256, then renames the tree into place. It checks for empty files and visibly truncated Flash headers. It cannot validate a game's private data. An interrupted copy is never active. Retry after closing the game and checking free space and access. If two sources disagree on a key, keep both originals and move the one you do not want to use to a safe folder outside the save tree before retrying.

A published `so` directory takes precedence over all older data, including when a reset left it empty. Subsequent launches never merge changes back from an older launcher. Avoid alternating versions. If multiple recovery directories remain after an interruption and the active directory is missing, keep all copies for manual recovery.

## Backups

Close running games, select a game and open **Library > Saved progress**.

- **Open save folder** shows the active store.
- **Export backup** writes a format 2 ZIP tied to the logical ID. Choose a location outside the saves tree.
- **Import backup** accepts formats 1 and 2 for that game. Older archives are remapped before extraction. The launcher rejects unsafe names, links, conflicting paths and oversized archives.
- **Reset progress** starts with an empty store. Both reset and restore require confirmation and create a verified recovery ZIP first when progress exists.

Game removal, engine changes and launcher uninstall leave the stores and recovery archives in the user profile. Older recovery ZIPs stay under `saves/backups/<game-id>`. Close any Ruffle process left running after a crash before managing saves.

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
