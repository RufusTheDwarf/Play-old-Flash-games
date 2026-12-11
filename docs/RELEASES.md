# Releases // Première publication

## 01 // Test sans jeu tiers

Prérequis : Python 3.10+, PowerShell, accès en écriture au dépôt GitHub. Le script crée un fichier aléatoire de 36 Mio et son SHA-256 dans `.flash-archive-work/`, sans accès réseau.

```powershell
python scripts/release_test.py generate
```

Ouvre [New release](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/new).

| Champ | Valeur |
| :--- | :--- |
| Tag | `test-0.0.1` |
| Target | `main` |
| Title | `Flash Archive // Download Test` |
| Pre-release | Oui |

Crée le tag si nécessaire. Dépose `.flash-archive-work/download-test.bin` et `.flash-archive-work/SHA256SUMS.txt` dans Assets. Publie la pre-release après vérification. Aucun jeu ne doit être ajouté à ce test.

## 02 // Vérifier le téléchargement

```powershell
$base = 'https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/download/test-0.0.1'
$dest = '.flash-archive-work/downloaded-test.bin'
curl.exe -fL --retry 2 --output $dest --write-out "`nTime: %{time_total}s | Speed: %{speed_download} bytes/s`n" "$base/download-test.bin"
if ($LASTEXITCODE -ne 0) { throw 'Download failed' }
python scripts/release_test.py verify --file $dest
```

La vérification utilise le checksum local généré avant l'upload, pas une empreinte récupérée depuis la même source. Le résultat mesure cette connexion à ce moment précis, pas le débit garanti de GitHub.

## 03 // Variante GitHub CLI

Si tu préfères le terminal :

```powershell
winget install --id GitHub.cli -e
```

Rouvre PowerShell après installation. Connecte-toi avec `gh auth login`, puis vérifie avec `gh auth status`.

En alternative à la création via le navigateur (ne pas exécuter si le tag existe déjà) :

```powershell
gh release create test-0.0.1 .flash-archive-work/download-test.bin .flash-archive-work/SHA256SUMS.txt --repo RufusTheDwarf/Play-old-Flash-games --target main --title 'Flash Archive // Download Test' --notes 'Infrastructure test; generated data only.' --prerelease
```

Vérifie la publication :

```powershell
gh release view test-0.0.1 --repo RufusTheDwarf/Play-old-Flash-games
```

## 04 // Futures collections

Utiliser des tags distincts pour le launcher (`v0.1.0`) et les collections (`catalog-0.1.0`). Ne pas remplacer silencieusement un asset déjà publié. Un changement de fichier doit avoir une nouvelle version et une nouvelle empreinte. Pour chaque jeu, conserver la preuve des droits, la source, le résultat des tests et le SHA-256. Préférer des liens de release figés à `latest` pour les jeux. GitHub documente une limite de 1 000 assets par release et une taille inférieure à 2 Gio par asset.

Ne pas utiliser `git add .` pour les payloads de test. Le dossier de travail possède son propre `.gitignore`. Si les releases immuables sont activées, vérifier tous les assets avant publication.

## Documentation officielle

[About releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) · [Managing releases](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) · [gh release create](https://cli.github.com/manual/gh_release_create) · [gh release view](https://cli.github.com/manual/gh_release_view)

## Desktop Edition

Les tags vX.Y.Z du launcher sont indépendants des tags catalog-X.Y.Z. Après autorisation, joindre FlashArchive-Setup.exe, FlashArchive-Portable.zip et SHA256SUMS.txt ainsi que le code source correspondant et les notices. Générer les empreintes après l’éventuelle signature. La validation des tags et des signatures est décrite dans [Build Windows](../launcher/BUILD_FR.md). La collection historique catalog-0.1.0 n’autorise pas le téléchargement de Bloons depuis le launcher.

## Préparer une collection pour la bibliothèque

Exécuter scripts/prepare_game.py sur le SWF local. L’outil calcule nom, taille, empreinte et en-tête, puis recueille les crédits, la compatibilité, la provenance, les contributions et les autorisations. Le mode par défaut prépare une fiche de révision. Le mode **--apply** peut mettre à jour les métadonnées locales, avec preuve écrite obligatoire pour une entrée approuvée.

Pour une publication autorisée, utiliser un tag stable catalog-X.Y.Z et vérifier browser_download_url, ID, digest et taille dans les métadonnées de GitHub après l’envoi. Reporter ces valeurs dans games.json. Un nouveau build du jeu garde le même ID et reçoit son propre emplacement de release. Le tag de collection reste indépendant des tags du launcher.

Le catalogue local de cette phase utilise le schéma 2. Le launcher accepte aussi le schéma 1 actuellement servi par GitHub. Le mainteneur peut publier un nouveau catalogue approuvé après vérification en suivant la même procédure. La collection historique Bloons reste une découverte sans accès Install.
