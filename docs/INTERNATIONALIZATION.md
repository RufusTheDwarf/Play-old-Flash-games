<div align="center">

<img src="art/header.svg" width="100%" alt="Flash Archive"/>

# Phase 07 // Internationalization

**English and French / Desktop Edition**

[![English](https://img.shields.io/badge/English-Default-FF6B35?style=flat)](#01--language)
[![French](https://img.shields.io/badge/Français-Disponible-FFB703?style=flat)](#01--language)

[Language](#01--language) · [Implementation](#02--implementation) · [Tests](#03--validation)

</div>

## 01 / Language

Flash Archive now offers two interface languages. English remains the default for existing and new profiles. Open **Settings / Language**, select **Français**, then close and reopen the launcher. The selected language is stored in settings.json, alongside the existing preferences.

The restart is deliberate. A language change must not restart Ruffle, interrupt a download or rebuild a window while a background operation is active. No Internet connection or language pack download is needed.

The navigation, menus, library headings, game details, transfer controls, settings, update prompts and common statuses are translated. Game titles, developer names, original descriptions, filenames, release notes and technical diagnostics retain their original content. Native operating system file dialogs and Ruffle itself follow their own locale.

## 02 / Implementation

The translation layer lives in launcher/flasharchive/i18n.py. The English source string is the lookup key. An unsupported language or missing translation falls back to English. Format placeholders are preserved so that names, counts and paths are inserted after translation.

| File | Responsibility |
| :--- | :--- |
| i18n.py | Language identifiers and message lookup |
| state.py | Validate and preserve the language preference |
| ui.py | Translate launcher text at presentation boundaries |
| widgets.py | Translate settings and download controls |
| library_view.py | Search original and translated status labels |
| test_i18n.py | Preference migration, formatting and UI checks |

Sorting uses the original keys stored as combo box item data. Catalog categories and game metadata remain untouched. Do not translate an internal status, game ID, hash, release tag or configuration key in place. The display label is never used to determine whether an asset is approved.

Adding a language requires a message table and a stable language code in LANGUAGES, a translator lookup, and tests for both the default and new locale. Keep translated placeholders identical to the source placeholders.

## 03 / Validation

From the repository root:

```sh
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
cd launcher
python -m unittest discover -s tests -v
```

Use the pinned dependencies in launcher/requirements.txt. The offscreen Qt tests exercise both languages, translated search, stable sort keys, transfer completion and persistence after reopening the window.

For the final Windows test, open the settings page at the minimum window size and with display scaling enabled. Switch to French, restart, browse the library, import a local SWF, check for updates, cancel a transfer and inspect the confirmation dialogs. Return to English and restart again. Verify that favorites, games and settings remain unchanged.

The UI strings introduced independently by phases 04.1 and 05 must also be translated when those branches are integrated. The experimental phase 06 does not introduce a production UI. The French translation does not alter the Inno Setup language selection or Ruffle's interface.

<div align="center">

**Flash Archive / Onlyrutsuu**

[Back to Flash Archive](../README.md)

</div>
