# Flash Archive Desktop Edition / Build Windows

## Actualisation automatique du Store

Le catalogue GitHub se met à jour au démarrage puis, par défaut, toutes les cinq minutes après la précédente synchronisation. Dans Paramètres, choisir une fréquence de 5 à 60 minutes ou une actualisation manuelle après le démarrage. F5 actualise manuellement le Store hors période de limitation GitHub. Le cache et les jeux installés restent intacts en cas de panne. Une nouvelle révision de SWF nécessite une confirmation. Voir [Windows Desktop // Dynamic Store & Installer](../docs/WINDOWS_DESKTOP.md) pour la recette de la VM et le workflow de compilation, réinstallation et désinstallation.

## Accès aux jeux sur NTFS

Lancer Flash Archive en session normale. Les SWF sont préparés à côté de leur destination, puis rouverts avant l'enregistrement du jeu. Si le processus possède un jeton élevé scindé, Windows vérifie aussi la lecture avec le jeton standard lié. Les caches, images et JSON sont écrits dans leurs dossiers de destination. L'extraction temporaire du moteur hérite des droits du dossier du profil. Voir le [signalement CPython 157876](https://github.com/python/cpython/issues/157876).

Pour un ancien profil affecté, fermer le launcher. Depuis la racine, préparer un rapport en lecture seule avec `.\launcher\.venv\Scripts\python.exe scripts\repair_game_access.py .flash-archive-work\audit-ntfs.json`. Le dossier de rapport doit exister. La lecture des fichiers déjà verrouillés peut demander une intervention ponctuelle du mainteneur avec élévation sur le même compte. L'outil cible uniquement les SWF référencés par game.json qui ont la signature exacte de l'ancienne DACL et la taille et l'empreinte attendues. Il écarte les liens. Après examen et accord sur les fichiers concernés, choisir un autre nom de sauvegarde et ajouter `--expected N --apply` avec le nombre contrôlé. La sauvegarde privée des descripteurs précède l'ajout du droit de modification au seul SID de l'utilisateur. Vérifier ensuite les empreintes depuis une session normale. Cette intervention ponctuelle est indépendante du démarrage de l'application.

Flash Archive Launcher 0.1.0 est créé et publié par Onlyrutsuu. Le code source original est sous GPL-3.0-or-later.

## Compiler et installer

Double-cliquer sur [Build Flash Archive.cmd](Build%20Flash%20Archive.cmd), ou exécuter depuis la racine du clone.

~~~powershell
powershell.exe -NoProfile -File .\launcher\build.ps1
~~~

Le build vérifie Windows x64, réutilise CPython 3.14 x64 et Inno Setup 6.7.x quand ils sont disponibles, et installe les prérequis manquants dans le profil utilisateur. L’amorçage utilise CPython 3.14.11 et Inno Setup 6.7.4, téléchargés chez les éditeurs et vérifiés par SHA-256 et Authenticode. Le build utilise un environnement Python isolé dans launcher/.venv ou dans le dossier temporaire du build. Le premier build demande Internet.

Après les tests, le script compile le setup, vérifie le démarrage de l’exécutable assemblé, installe Flash Archive dans **%LOCALAPPDATA%\Programs\FlashArchive** et vérifie également le démarrage depuis l’emplacement installé. Le dossier d’une installation existante reste utilisé. L’installation est par utilisateur. Le raccourci Flash Archive se trouve dans le menu Démarrer.

La console attend une validation à la fin, en cas de succès comme d’échec. **launcher/logs/dernier-build.txt** contient le chemin du dernier journal. Le journal principal contient les étapes, sorties standard et erreurs des outils et codes de retour. Les fichiers adjacents détaillent pip, les installateurs et les sondes de démarrage.

Pour les builds lancés par une automatisation, ajouter **-NoPause**. **-BuildOnly** compile et vérifie l’installateur sans l’appliquer. **-PythonPath** et **-IsccPath** permettent de désigner des outils installés ailleurs. **-SkipInstaller** garde la sortie portable complète de développement à titre d’option. Le build normal produit d’abord l’application installable.

## Lancer les sources

Depuis la racine du dépôt, ouvrir PowerShell et exécuter les commandes suivantes.

~~~powershell
Set-Location launcher
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe tools\prepare_runtime.py
.\.venv\Scripts\python.exe main.py
~~~

Ouvrir **All Games** ou **Available**. Une fois le catalogue synchronisé, choisir un jeu disponible que vous avez le droit d’utiliser, puis **Download** et **Play**. Le catalogue public et la file de révision sont récupérés depuis GitHub. Un profil neuf hors ligne ne contient pas de catalogue préchargé. Les installations GitHub attendent la vérification des assets. Le menu **File → Import SWF…** reste disponible pour les copies personnelles et **Local Imports** permet de les retrouver. Les titres en révision restent dans catalog/review-queue.json. Les jeux installés restent accessibles hors connexion.

## Artefacts et diagnostics

| Sortie dans launcher/dist | Usage |
| --- | --- |
| FlashArchive/FlashArchive.exe | Paquet de test assemblé à utiliser avec tout son dossier, dont _internal et runtime. |
| FlashArchive-Setup.exe | Assistant anglais ou français avec raccourci Bureau facultatif pour une installation manuelle. |
| SHA256SUMS.txt | Empreintes des artefacts produits par le build courant. |
| BUILD_REPORT.txt | Environnement, versions, moteur, statut Authenticode et chemin de l’installation vérifiée. |
| FlashArchive-Portable.zip | Archive complète du même dossier vérifié que le setup, produite à chaque build. |

PyInstaller utilise normalement launcher/.build-cache/pyinstaller. Si le chemin absolu de launcher dépasse 95 unités UTF-16, le build crée un dossier court et unique sous TEMP ou LocalApplicationData pour le venv, PyInstaller, les téléchargements et le cache du moteur. Il le nettoie en fin de build. Les sorties et journaux restent dans launcher/dist et launcher/logs. Au-delà de 154 unités pour launcher, extraire le ZIP dans un dossier accessible en écriture plus proche de la racine pour laisser la place au paquet complet.

Le fichier CMD respecte la politique PowerShell. En cas de refus, lire `Get-ExecutionPolicy -List` et utiliser une copie autorisée par l’organisation ou son environnement de compilation approuvé. Ne pas modifier la politique ni le registre. La sonde `tools/check_windows_paths.py` lit le réglage et tente de créer un dossier temporaire de 254 unités. Le journal distingue un refus réel WinError 206 d’un environnement permissif. Voir [la compatibilité Windows](../docs/WINDOWS_COMPATIBILITY.md).

Un ancien EXE de travail dans launcher/build ne contient pas les DLL Python. Exécuter Flash Archive depuis le menu Démarrer ou garder ensemble tous les fichiers d’un paquet assemblé.

Pour choisir un autre Ruffle stable, fournir ensemble **-RuffleTag** et **-RuffleSha256**. Le script compare cette empreinte au digest officiel et vérifie le ZIP lui-même. Le build épingle Ruffle v0.8.0. Son archive upstream a pour SHA-256 7833834077b76700dd69e01c0dbd8e7fce735235da555a59f9e83f27793bcf82. Le paquet inclut les notices et le README upstream. Les roues du build sont verrouillées en version. Les sorties peuvent différer d’une machine ou d’une date à l’autre.

## Comportement et mises à jour

- **Catalogue**. Le JSON est identifié par le dépôt, la branche main, son chemin et ses versions de schéma et de contenu. Le cache survit à une réponse invalide, à une régression de version ou à une panne. Les adresses GitHub des jeux sont figées sur un tag catalog-X.Y.Z. Un jeu HTTPS externe autorisé peut rediriger sur son propre hôte.
- **Téléchargements**. Un transfert de fichier à la fois. Les interruptions réseau transitoires peuvent être retentées deux fois. La taille et le SHA-256 sont vérifiés avant installation. La reprise partielle n'est pas proposée.
- **Ruffle**. Settings permet de trouver les versions officielles, d’en installer une et de réactiver un moteur local antérieur ou le moteur fourni. La bascule concerne les prochains lancements. Le processus déjà ouvert continue avec son moteur. Les préversions suivent les tags alpha, beta et rc. Les builds nightly datés restent hors de ce canal.
- **Launcher**. Check for Updates lit les releases vX.Y.Z et éventuellement leurs préversions. Le setup doit posséder un digest GitHub, une signature Authenticode valide et un certificat éditeur dont l’empreinte est inscrite dans releases.py. L’utilisateur confirme le téléchargement, puis le lancement. Le build local 0.1.0 est sans signature et sans certificat épinglé. Il affiche les releases admissibles et dirige vers GitHub.
- **Fréquence**. Les deux vérifications au démarrage sont configurables indépendamment et répétées par défaut toutes les six heures. L’installation automatique de Ruffle est désactivée par défaut. Les programmes de mise à jour du launcher exigent toujours une confirmation.

L’empreinte publiée par GitHub protège contre les transferts corrompus. Une compromission du canal en amont peut remplacer ensemble jeu ou moteur et empreinte. Pour le launcher, épingler les certificats réels avant de publier, utiliser une signature horodatée, prévoir le renouvellement en gardant temporairement les anciens et nouveaux certificats et générer les empreintes après signature. La provenance du moteur et du catalogue reste liée aux comptes GitHub upstream et projet. Les propriétés Windows et la mention Onlyrutsuu sont des métadonnées d’éditeur.

## Données

Le programme par défaut se trouve dans %LOCALAPPDATA%\Programs\FlashArchive. Le dossier %LOCALAPPDATA%\FlashArchive contient games, runtime, catalog, downloads, saves, ruffle-config, ruffle-cache, logs et settings.json. Le launcher lit les anciens emplacements de cache et moteur du pack. Une configuration JSON illisible est conservée sous un nouveau nom et signalée. Les mises à niveau et la désinstallation ne retirent que les fichiers du programme enregistrés par Inno Setup et ses raccourcis.

Ruffle utilise une URL stable et un dossier court sous `saves/v2/<clé>/so`. La migration automatique vérifie le SHA-256 des copies avant activation et garde les originaux. En cas de conflit, fermer le jeu et conserver les deux copies séparément avant de réessayer. Le menu **Library → Saved progress** permet d’ouvrir, exporter, importer et réinitialiser la progression. La réactivation d’un moteur conserve les arguments de stockage. La compatibilité des sauvegardes dépend toujours du SWF. Voir [le système de sauvegardes](../docs/SAVES.md). Le launcher demande à Ruffle de refuser les liens externes, les connexions TCP Flash et les accès locaux non interactifs. Les accès réseau HTTP des SWF restent possibles. Le profil Ruffle initial désactive OpenH264, ce qui évite le téléchargement automatique du codec. Les préférences existantes de Ruffle sont conservées. La compatibilité hors ligne est confirmée seulement lorsqu’elle a été testée.

## Vérifier et distribuer

Consulter le [rapport de tests](TEST_REPORT.md) et les [notices tierces](../THIRD_PARTY_NOTICES.md). Avant distribution publique, joindre le code source correspondant et les informations de reconstruction, et vérifier les notices et sources des dépendances effectivement livrées selon leurs licences. Les binaires historiques du dossier Ruffle et les jeux tiers restent en dehors du paquet.

Références officielles [compatibilité Windows de Qt](https://doc.qt.io/qt-6/windows.html), [Inno Setup 6.7.4](https://github.com/jrsoftware/issrc/releases/tag/is-6_7_4), [Ruffle v0.8.0](https://github.com/ruffle-rs/ruffle/releases/tag/v0.8.0), [assets GitHub](https://docs.github.com/en/rest/releases/assets) et [PyInstaller](https://pyinstaller.org/en/stable/usage.html).

## Fabriquer l’installateur autonome

Depuis la racine du clone, lancer un build de distribution pour conserver l’installation existante.

~~~powershell
powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause
~~~

Distribuer **launcher/dist/FlashArchive-Setup.exe** et ses empreintes après autorisation. Le setup installe Python embarqué, Qt, les ressources, le schéma du catalogue et Ruffle vérifié. Le clone et les outils de compilation sont utilisés pour le build. Le programme installé se lance depuis le menu Démarrer.

À l’ouverture, le launcher actualise les métadonnées de GitHub. Une panne de réseau conserve la bibliothèque et sa dernière image de synchronisation. Les nouveaux jeux approuvés apparaissent sans recompilation dès que le catalogue et les assets correspondants sont publiés.

## Images privées

Choisir **Library → Import artwork pack…** et ouvrir le ZIP révisé. Le pack peut être importé avant ou après les jeux. **File → Import SWF…** copie le jeu dans la bibliothèque personnelle. Son SHA-256 détermine les images affichées. **Library → Set local artwork** permet de remplacer la miniature ou la capture séparément. Le rapport détaillé du dernier import réussi se trouve dans `%LOCALAPPDATA%\FlashArchive\catalog\local-artwork\import-report.json`. La procédure de préparation et le format sont décrits dans le [guide de collection](../docs/RELEASES.md).
