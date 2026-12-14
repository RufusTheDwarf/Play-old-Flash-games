<div align="center">

<img src="../art/header.svg" width="100%" alt="Flash Archive"/>

# Phase 07 // Internationalization

**English and French interface**

</div>

## What this branch adds

Flash Archive can now display its interface in English or French. Open Settings, choose the interface language and restart the application. The preference is stored in the existing settings.json file. Older profiles retain their settings and default to English.

The translation layer is independent of the game library. Game titles, descriptions, filenames, identifiers, hashes and release metadata are preserved. Sorting uses the original keys rather than the translated labels. Searches accept both the original and translated status.

## Implementation

| File | Purpose |
| :--- | :--- |
| launcher/flasharchive/i18n.py | Language selection, French messages and English fallback |
| launcher/flasharchive/state.py | Validate and persist the language preference |
| launcher/flasharchive/ui.py | Localize the main window, menus and game details |
| launcher/flasharchive/widgets.py | Localize settings and downloads |
| launcher/flasharchive/library_view.py | Include localized statuses in searches |
| launcher/tests/test_i18n.py | Settings, formatting and interface regression tests |

Changing the language does not interrupt downloads or running games. The new language is applied at the next startup. No external translation service is required.

## Validation

From the launcher directory with the pinned dependencies installed:

```sh
python -m unittest discover -s tests -v
```

Check both languages on Windows at the minimum window size and at 125% and 150% display scaling. Verify sorting, favorites, imports, download completion, update confirmations and language persistence after restart. Confirm the original game metadata is unchanged.

Native Windows dialogs, upstream error messages and the Ruffle interface may still follow their own locale. The application does not translate third party content. Extend the message table when integrating later feature branches, including the save system.

<div align="center">

**Flash Archive / Onlyrutsuu**

[Back to the project](../../README.md)

</div>
