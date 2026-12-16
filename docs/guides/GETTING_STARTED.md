# Getting started / Players

This is a pre-launch guide for the integrated candidate. There is no verified public launcher package at the phase 16 snapshot. Do not download executables from unofficial mirrors. The [Windows build guide](../../launcher/BUILD_FR.md) is for developers and testers.

## Desktop Edition (Windows)
After an authorized launcher release, choose the installer for a normal Start menu installation, or the portable ZIP to run the complete extracted folder. Do not run the EXE alone from inside a ZIP. Historical Windows build targets x64; Windows 10/11 support must be confirmed for the new release. Linux is not yet an approved download.

Compare the downloaded file's SHA-256 with the maintainer-approved checksum, before opening it:
```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\FlashArchive-Setup.exe
Get-AuthenticodeSignature -LiteralPath .\FlashArchive-Setup.exe | Format-List Status,StatusMessage,SignerCertificate
```
Use the actual downloaded filename. A valid signature must match the approved signer in the [signing policy](../launch/SIGNING.md). Checksums detect mismatches, not a compromised publication channel. If the hash or signer differs, stop. An unsigned executable may trigger Windows warnings; do not bypass SmartScreen or disable protection.

Open Flash Archive from the Start menu or the extracted portable folder. Let the catalog refresh. In Available, select an eligible title, read its description and controls (which vary by game), select Download then Play. The historical catalog includes Orbit Scout and Summit Sums. For a personal SWF you lawfully possess, use File / Import SWF, then Local Imports. No account is required for this flow.

The Windows profile is %LOCALAPPDATA%\FlashArchive. Use Library / Saved progress for native save export and import. Close the game first and keep a backup outside the profile. Not every SWF supports saves. Uninstall via Windows Installed apps for a setup installation; remove the extracted program folder for portable use after verifying your data location. Do not delete the profile unless you intend to erase local data.

## Web Edition
Not approved for public deployment. After its independent acceptance, use the official URL listed in the README, select a reviewed game, check controls and play without an account. Browser storage can be cleared or restricted; do not assume sync or cross-device saves. Optional accounts must not be required to play.

## Premiers pas / FR
Après publication autorisée, choisir le setup Windows x64 pour installer, ou le ZIP portable à extraire entièrement. Comparer le SHA-256 et vérifier le signataire avec les commandes ci-dessus. En cas d'erreur ou d'avertissement, ne pas désactiver les protections. Ouvrir le launcher, attendre le catalogue, choisir un jeu disponible, lire les commandes, Télécharger puis Jouer. Importer un SWF personnel autorisé depuis le menu Fichier. Exporter les sauvegardes natives avant de désinstaller, puis utiliser les applications installées de Windows ou supprimer uniquement le dossier du programme portable. Le profil reste distinct. La Web Edition et les services de compte ne sont pas encore validés pour publication. Voir [installation FR historique](../INSTALLATION_FR.md).
