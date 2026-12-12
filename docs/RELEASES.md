# Releases // Première publication

## Collection publique et publication par lots

La [collection 0.1.1](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/tag/catalog-0.1.1) contient Orbit Scout et Summit Sums, quatre PNG, leur générateur et le texte de la licence. Les jeux et leurs images résident dans les assets. Le fichier Git `catalog/games.json` contient uniquement les métadonnées approuvées. Le tag de collection désigne le commit préparatoire. Le [commit de catalogue](https://github.com/RufusTheDwarf/Play-old-Flash-games/commit/4d6e028fe34859b3aa5f0a9b09ee037a2ccd2dc1) vient après le contrôle des assets publics.

### Préparer une nouvelle collection

Les commandes suivantes utilisent le Python du build, depuis la racine du dépôt. Le tag 0.1.2 sert d'exemple. Vérifier qu'il est libre et que le catalogue local concorde avec main.

```powershell
$py = '.\launcher\.venv\Scripts\python.exe'
$work = '.flash-archive-work\collection-0.1.2'
New-Item -ItemType Directory -Path $work
& $py scripts\prepare_collection.py worksheet "$work\review.csv"
```

1. Conserver les fichiers sources sous ce dossier privé. Utiliser `scripts/prepare_game.py` pour préparer une contribution individuelle et `scripts/prepare_artwork.py` pour vérifier un pack. La commande batch réutilise les mêmes contrôles d'image, la construction des URL et la conservation des révisions. Le ZIP privé ne donne aucune autorisation de diffusion.
2. Compléter le CSV UTF-8, séparateur point-virgule, une ligne par jeu. Indiquer un ID stable, les chemins relatifs du SWF et des deux images sous le dossier du CSV, les trois SHA-256 en minuscules, le titre, le développeur, la provenance HTTPS et les autres champs connus. Mesurer les empreintes sur les fichiers effectivement examinés avec `(Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash.ToLowerInvariant()`. Ne pas déduire l'identité d'une version de son nom.
3. Après essai dans Ruffle, renseigner `compatibility` avec `playable` ou `partial`, `ruffle_version`, `platform`, `notes`, les contributeurs et `offline` avec `confirmed`, `partial`, `requires network` ou `unknown`. Pour des contenus tiers, vérifier séparément les droits du SWF, des deux images et des textes. Indiquer `authorized` pour `swf_status` et `image_status` seulement après accord documenté. Renseigner `swf_evidence`, `thumbnail_evidence` et `gameplay_evidence` avec des références publiables. Conserver les échanges et données personnelles en privé.
4. Générer le lot dans un dossier neuf. Les lignes non approuvées vont dans `pending.json`. Toute incohérence de fichier approuvé interrompt le lot. Contrôler le contenu de `assets`, le plan, les licences et les nouvelles révisions. Seuls les fichiers de `assets` sont destinés à la release. Le CSV, les rapports et `preview.json` restent privés.

```powershell
& $py scripts\prepare_collection.py stage "$work\review.csv" catalog-0.1.2 "$work\ready"
& $py scripts\validate_catalog.py --catalog "$work\ready\preview.json"
Get-ChildItem "$work\ready\assets" -File
```

Le générateur des deux démos s'exécute avec `& $py scripts\build_demo.py "$work\demo"`. Il produit une fiche batch JSON unique et des SWF et PNG originaux. La compatibilité initiale est inconnue. Documenter les essais, le lien de provenance et les contributeurs avant d'utiliser le batch avec `stage` et `--demo`. Cette option inclut le générateur et la licence. Un rendu de police différent peut changer les empreintes. Ne jamais remplacer les octets d'une collection existante.

### Publier la collection après autorisation explicite

1. Obtenir l'accord sur le tag, les fichiers et la mise à jour de main. Vérifier l'archive automatique du commit choisi, y compris les exclusions historiques de `.gitattributes`. Sur [GitHub Releases](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/new), créer un brouillon sur ce commit, tag `catalog-0.1.2`. Ajouter exactement le contenu de `ready/assets`, avec ses noms d'origine. Une licence qui impose des sources ou des notices supplémentaires doit être satisfaite avant publication. Adapter le plan pour ces fichiers si nécessaire.
2. Contrôler les empreintes du brouillon. Publier une collection stable, sans préversion ni désignation comme dernière version du logiciel. Attendre la disponibilité publique des assets. Le script suivant consulte les pages GitHub, vérifie les URL, tailles et digests de tous les assets, les retélécharge, puis ajoute les identifiants des SWF à un candidat local. Une erreur doit être résolue avant de poursuivre.

```powershell
& $py scripts\prepare_collection.py verify "$work\ready"
if ($LASTEXITCODE -ne 0) { throw 'Vérification interrompue' }
& $py scripts\validate_catalog.py --catalog "$work\ready\games.json"
if ($LASTEXITCODE -ne 0) { throw 'Catalogue invalide' }
git diff --no-index -- catalog/games.json "$work/ready/games.json"
```

3. Après relecture du diff, vérifier que `catalog/games.json` ne contient pas de changements locaux non intégrés. Copier le candidat, exécuter les tests et examiner le résultat avant tout commit. Utiliser le chemin unique du manifeste et vérifier que la branche ne contient aucun autre commit à pousser.

```powershell
Copy-Item -LiteralPath "$work\ready\games.json" -Destination catalog/games.json
& $py scripts\validate_catalog.py
& $py -m unittest discover -s tests
Push-Location launcher
try { & .\.venv\Scripts\python.exe -m unittest discover -s tests } finally { Pop-Location }
git diff -- catalog/games.json
git status --short --branch
```

4. Si les tests passent et que la publication est autorisée, exécuter `git commit --only -m "Catalog 0.1.2" -- catalog/games.json`, contrôler `git log --stat origin/main..HEAD` puis `git push origin HEAD:main`. Ouvrir un profil de test vierge, vérifier **Available**, les deux images, **Download**, **Play**, le redémarrage et le jeu hors ligne. Contrôler également **Refresh catalog** sur un client déjà distribué. Aucune recompilation du launcher n'est requise.
5. En cas de retrait, publier un nouveau manifeste de version supérieure, conserver l'historique et suivre la procédure de retrait du dépôt. Un fichier retiré ne supprime pas la copie de l'utilisateur.

Les anciennes étapes de test binaire ci-dessous restent disponibles pour un essai d'infrastructure séparé. Elles ne sont pas nécessaires pour la publication par lots.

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

Le catalogue local de cette phase utilise le schéma 2. Le launcher accepte aussi les anciens catalogues de schéma 1. Le mainteneur peut publier un nouveau catalogue approuvé après vérification en suivant la même procédure. La collection historique Bloons reste une découverte sans accès Install.

## Packs privés

Le format des packs privés possède sa propre version. Le launcher identifie le jeu par le SHA-256 exact du SWF. La présence d'une image laisse les autorisations de téléchargement sous le contrôle de `catalog/games.json`.

1. Créer un répertoire de travail sous `.flash-archive-work/`. Placer les images originales ou autorisées dans `catalog/images/<id>/` sous ce répertoire. Les noms acceptés sont `thumbnail` et `gameplay` avec extension `.png`, `.jpg` ou `.jpeg`. Un seul rôle suffit. Chaque fichier est limité à 4 Mio et 12 millions de pixels.
2. Contrôler l'épisode, le développeur, la plateforme Flash, le titre alternatif, le nom du fichier et la scène représentée. Mesurer l'empreinte du SWF avec `Get-FileHash -Algorithm SHA256`. Inscrire uniquement les versions identifiées, en hexadécimal minuscule. Une liste vide suspend le rapprochement. Si plusieurs identifiants revendiquent la même empreinte, l'import les signale.
3. Placer `image-manifest.json` à côté de `catalog/`. Exemple de fiche en attente de rapprochement, à compléter avec les sources réelles des deux images.

```json
{
  "schema_version": 1,
  "games": [{
    "id": "example",
    "title": "Example",
    "developer": "",
    "swf_files": ["example.swf"],
    "swf_sha256": [],
    "reuse_rights": "unverified",
    "images": {
      "thumbnail": {"path": "catalog/images/example/thumbnail.png", "source": "Local capture, title screen"},
      "gameplay": {"path": "catalog/images/example/gameplay.png", "source": "Local capture, first level"}
    }
  }]
}
```

4. Depuis la racine du clone, utiliser le Python du build. Le script complète les dimensions, le nombre d'octets et le SHA-256 de chaque image dans le ZIP. Il vérifie les valeurs déjà renseignées et demande un nom de sortie libre.

```powershell
.\launcher\.venv\Scripts\python.exe scripts\prepare_artwork.py .flash-archive-work\pack\image-manifest.json .flash-archive-work\pack-v1.zip
```

5. Ouvrir **Library → Import artwork pack…**. L'application contrôle les membres du ZIP, les empreintes, les dimensions et le décodage avant de valider l'index. Les noms du ZIP servent à la lecture. Seules les empreintes vérifiées servent de noms de stockage. Un nouvel import complète les rôles manquants et conserve les remplacements manuels. Le rapport `catalog/local-artwork/import-report.json` dans **File → Open local storage** distingue les ajouts, les images déjà présentes, les choix conservés, les conflits et les fiches sans empreinte. Un ancien visuel unique devient une miniature à la lecture.

Les champs descriptifs privés facultatifs de `details` sont `year`, `category`, `tags`, `publisher` et `description`. Ils complètent les imports locaux. Les fichiers restent dans le profil Windows. Lorsque la diffusion publique d'une image est autorisée, utiliser les champs du schéma public 2, notamment `thumbnail` et `media` avec `kind` égal à `gameplay`, accompagnés des URL HTTPS, tailles, empreintes et justificatifs. Valider le catalogue et synchroniser sa version. Le client récupère ces ressources à la demande.

## Publication de Desktop Edition 0.1.0

1. Après accord explicite du mainteneur, contrôler le diff et le contenu du futur commit. Garder les jeux historiques et les fichiers privés hors des archives de distribution. Vérifier les notices et l'accès aux sources du build. Les règles `export-ignore` écartent les dossiers historiques `games` et `Ruffle` des exports Git compatibles. Contrôler aussi les archives automatiques du tag avant diffusion.
2. Valider le commit, le pousser sur la branche prévue et noter son SHA. Si le contenu du paquet évolue, refaire le build et la recette. En cas de signature, signer le launcher avant l'assemblage du portable et du setup, puis signer le setup et recalculer toutes les empreintes.
3. Dans [GitHub Releases](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/new), préparer un brouillon. Choisir le commit vérifié et le tag `v0.1.0`. Saisir **Flash Archive // Desktop Edition 0.1.0** et copier le contenu des [notes anglaises](RELEASE-v0.1.0.md).
4. Joindre les cinq fichiers présents sous `launcher/dist/` indiqués ci-dessous. Le rapport de build et les journaux restent locaux. Le manifeste d'empreintes inclut aussi le fichier interne `FlashArchive/FlashArchive.exe` à contrôler après extraction.

| Fichier | Contenu |
| --- | --- |
| `FlashArchive-Setup.exe` | Installation autonome pour l'utilisateur Windows |
| `FlashArchive-Portable.zip` | Même application et moteur, à extraire ensemble |
| `FlashArchive-Source.zip` | Code du launcher, tests, scripts, schémas et notices |
| `FlashArchive-Dependency-Sources.zip` | Sources amont et index de provenance avec empreintes |
| `SHA256SUMS.txt` | Empreintes finales |

5. Vérifier le brouillon, les actifs, le tag, les liens et le statut de signature affiché. Après autorisation de publication, publier la release stable, puis télécharger les actifs publiés pour comparer leurs tailles et empreintes. Les collections utilisent exclusivement des tags `catalog-X.Y.Z`. [Guide GitHub](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
