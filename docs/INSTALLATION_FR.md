# Installer Flash Archive 0.1.0 sur Windows

Les deux éditions pour Windows 10 et 11 x64 incluent Ruffle 0.8.0. Vous pouvez les utiliser avec un compte Windows standard. La première consultation de la bibliothèque GitHub nécessite une connexion Internet. Les jeux se téléchargent à la demande.

## Choisir et vérifier le téléchargement

Sur la page [Flash Archive v0.1.0](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/tag/v0.1.0), téléchargez `SHA256SUMS.txt` et le fichier de votre choix.

| Fichier | Utilisation |
| --- | --- |
| `FlashArchive-Setup.exe` | Installation pour votre compte Windows, avec raccourci dans le menu Démarrer |
| `FlashArchive-Portable.zip` | Lancement depuis un dossier, sans installation |

Les exécutables de cette version ne sont pas signés avec Authenticode. Dans PowerShell, ouvrez le dossier de téléchargement et exécutez la commande correspondant à votre fichier.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath .\FlashArchive-Setup.exe
Get-FileHash -Algorithm SHA256 -LiteralPath .\FlashArchive-Portable.zip
```

Comparez l’empreinte complète à celle du même fichier dans `SHA256SUMS.txt`. Si elle diffère, ne lancez pas le programme.

## Démarrer

- **Installation classique**. Lancez `FlashArchive-Setup.exe`, suivez les étapes de l’assistant puis ouvrez Flash Archive depuis le menu Démarrer.
- **Édition portable**. Extrayez toute l’archive dans un nouveau dossier, puis ouvrez `FlashArchive.exe`. Conservez les autres fichiers à côté de l’exécutable.

L’interface s’ouvre en anglais sur un nouveau profil. Choisissez **Français** dans **Settings** puis redémarrez l’application.

## Télécharger un premier jeu

1. Attendez la première synchronisation. Ouvrez **Disponibles** et cherchez un titre ou un créateur.
2. Sélectionnez un jeu que vous avez le droit d’utiliser et cliquez sur **Télécharger**. Le launcher vérifie la taille et l’empreinte SHA-256 du jeu et de chaque ressource avant l’installation.
3. Dans **Installés**, sélectionnez le jeu et cliquez sur **Jouer**. Ruffle ouvre le fichier local.

La bibliothèque s’actualise au démarrage, puis toutes les cinq minutes par défaut. **F5** lance une actualisation manuelle. Si le réseau est indisponible, le launcher conserve le dernier index valide et les images en cache. Les jeux déjà installés restent jouables si leur fonctionnement est autonome. Certains titres dépendent encore de services en ligne.

Pour ajouter un SWF isolé, choisissez **Fichier → Importer un SWF**. Pour une collection sur disque ou un jeu avec des fichiers annexes, consultez le [guide des bibliothèques](PERSONAL_LIBRARY.md#play-and-synchronize).

## Conserver sa progression

Les deux éditions partagent le dossier `%LOCALAPPDATA%\FlashArchive` du compte Windows. L’édition portable utilise elle aussi ce dossier. Les sauvegardes restent locales.

Fermez le jeu, sélectionnez-le dans **Installés** puis ouvrez **Bibliothèque → Progression sauvegardée**. Choisissez **Exporter une sauvegarde** pour créer un ZIP, ou **Importer une sauvegarde** pour le restaurer. La progression disponible dépend du jeu.

Pour désinstaller la version classique, utilisez les paramètres des applications Windows. La désinstallation conserve les données du profil. Pour l’édition portable, fermez le launcher et retirez uniquement le dossier que vous avez extrait.

[Compilation depuis les sources](../launcher/BUILD_FR.md) · [Gestion des sauvegardes](SAVES.md) · [Dépannage de la synchronisation](CATALOG_SYNC.md)
