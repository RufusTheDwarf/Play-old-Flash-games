# Flash Archive Desktop Edition 0.1.0 / Rapport de validation

Validation locale le 11 décembre 2026 sur Windows 11 Éducation x64 build 26200. Le bureau utilisé pour les captures était à l’échelle habituelle de la machine. Les captures sont issues de fenêtres exécutées sous Windows.

## Audit initial

Le remote origin est RufusTheDwarf/Play-old-Flash-games. Le clone sur D: ne signale pas de propriétaire à Git. Les commandes Git ont utilisé safe.directory limité à ce clone. Le pack launcher était présent sous forme de fichiers locaux non suivis et contenait un prototype PySide6, des tests, un script de build et un wizard. Aucun exécutable du launcher n’était présent. Le script attendait Python 3.12, alors que la machine disposait de Python 3.14.7 x64. Inno Setup 6.7.4 a été préparé en mode portable dans le dossier de travail après contrôle de son SHA-256 et de sa signature Authenticode Pyrsys B.V.

## Fonctions livrées

- Bibliothèque locale, recherche par titre et développeur, catégories, favoris, import SWF, désinstallation des jeux et lancement Ruffle. Le catalogue affiche les informations disponibles et charge les captures approuvées à la demande.
- Catalogue dynamique à schéma versionné, cache atomique et secours embarqué. Le catalogue public actuel comporte zéro jeu approuvé. Les droits de redistribution de Bloons Tower Defense restent non vérifiés.
- Transfert asynchrone d’un fichier à la fois avec progression, volume, vitesse, annulation, relances limitées, vérification d’intégrité et nettoyage des fichiers temporaires.
- Moteur Ruffle fourni et mises à jour indépendantes, activation de version et retour à une version locale. Les installations du moteur restent versionnées.
- Mise à jour du launcher par releases vX.Y.Z, préversions optionnelles, réglages indépendants et intervalle configurable. L’exécution d’un futur installateur par le launcher exige une signature Authenticode valide, un certificat approuvé et une confirmation.
- Identité visuelle originale, interface sombre et assistant Inno Setup classique bilingue avec licence GPL, emplacement, raccourcis, résumé, étapes réelles et lancement final. Le launcher, le setup et les paramètres Windows affichent Onlyrutsuu comme éditeur.

## Tests effectivement exécutés

| Vérification | Résultat |
| --- | --- |
| Tests du launcher | 24 réussis. Ils couvrent catalogue et cache, versions préliminaires, réponses GitHub invalides, absence de réseau, SHA-256, annulation et nettoyage, traversée de chemins et collisions Windows, configuration, import SWF, intégrité de Ruffle et rollback. |
| Tests du dépôt et validation du catalogue | 8 réussis. Le test de corruption produit volontairement un échec de comparaison SHA-256, puis la suite se termine avec succès. |
| GitHub réel | Catalogue public 0.1.0 reçu et validé. Aucune release de launcher avec un setup admissible détectée. Le moteur stable v0.8.0, son digest et la liste des versions stables ont été reçus. |
| Ruffle officiel | ZIP 0.8.0 vérifié, notices conservées et options de lancement confirmées avec --help. Version 0.7.0 téléchargée via le gestionnaire, activée, puis 0.8.0 réactivée en conservant 0.7.0. |
| Launcher depuis les sources | Démarrage normal de main.py, fenêtre Qt, import, reconnaissance de Bloons par empreinte, recherche, favoris, vues Downloads et Settings, fenêtre About et lancement dans un processus Ruffle distinct. Les erreurs réseau du launcher ont été simulées pour comparer le comportement hors ligne. |
| Bloons local | Le fichier du mainteneur fait 530813 octets et correspond au SHA-256 catalogué en révision. L’écran principal du jeu s’affiche dans Ruffle 0.8.0 avec un proxy HTTP dirigé vers un port local fermé. Le déroulement d’une partie complète n’a pas été validé. |
| Écriture de sauvegarde | Une fixture SWF originale utilisant SharedObject a produit un fichier .sol de 57 octets dans le dossier saves du profil de test court. Le test a aussi exposé une limitation upstream avec des chemins trop longs ou des dossiers commençant par un point. |
| Exécutable et archive portable | Build PyInstaller onedir, vérification des trois SHA-256 et de l’intégrité complète du ZIP. Le launcher extrait a démarré dans un dossier contenant des espaces et un caractère accentué. |
| Setup et désinstallation | Parcours anglais interactif et lancement depuis Finish. Licence, emplacement, tâches, écran Ready et fin vérifiés visuellement. La page de bienvenue française du build final a également été vérifiée. Le registre HKCU et le menu Démarrer affichaient le produit. Les journaux confirment les phases de copie, Ruffle, raccourcis et finalisation. |
| Mise à niveau | Un paquet de test portant le numéro 0.0.9 a été remplacé par 0.1.0 avec le même AppId. La version enregistrée est passée à 0.1.0, le binaire installé correspondait à l’artefact et le raccourci Bureau sélectionné a été créé. Cette opération teste la mécanique Inno Setup avec une version de test, sans exiger une release publique antérieure. |
| Préservation | Après les désinstallations de test, l’EXE, les raccourcis et l’entrée de désinstallation avaient disparu. Les deux SWF, leurs deux métadonnées, settings.json et la sauvegarde .sol conservaient leurs empreintes initiales. |

Captures suivies dans le dépôt [launcher portable](../docs/screenshots/launcher.png) et [bienvenue du wizard](../docs/screenshots/setup.png). Les autres captures et les journaux Windows restent dans le dossier local .flash-archive-work.

## Artefacts et reproduction

Python 3.14.7, PySide6 Essentials et Shiboken 6.12.1, jsonschema 4.26.0, packaging 26.4, PyInstaller 6.22.3, Pillow 12.3.0, Inno Setup 6.7.4 et Ruffle v0.8.0. Les versions transitives figurent dans requirements-build.txt, requirements.txt et dist/BUILD_REPORT.txt.

Depuis la racine du clone.

~~~powershell
powershell.exe -NoProfile -File .\launcher\build.ps1
~~~

Pour reproduire avec le compilateur utilisé pendant cette session.

~~~powershell
powershell.exe -NoProfile -File .\launcher\build.ps1 -IsccPath .\.flash-archive-work\InnoSetup\ISCC.exe
~~~

Les artefacts locaux sous launcher/dist sont FlashArchive/FlashArchive.exe, FlashArchive-Setup.exe, FlashArchive-Portable.zip, SHA256SUMS.txt et BUILD_REPORT.txt. Les exécutables affichent la version 0.1.0 et les métadonnées Onlyrutsuu. Windows renvoie NotSigned pour le launcher et le setup. L’installateur vérifié par Authenticode reste à tester lorsque le projet disposera d’un certificat réel et d’une release de test admissible.

## Changements dans le clone

| Type | Éléments |
| --- | --- |
| Nouveaux fichiers | AGENTS.md, docs/art/header.svg, docs/art/footer.svg, docs/screenshots/launcher.png, docs/screenshots/setup.png, modules catalog_rules.py, releases.py, runtime.py, state.py et widgets.py, logo SVG, icônes de navigation, splash PNG, bannière du wizard, texte LGPL, scripts de notices et d’archive portable, tests Desktop Edition. |
| Pack launcher révisé | flasharchive/core.py, ui.py, identité, feuille QSS, logo PNG et ICO, copie du schéma, ressources du wizard, installateur, build.ps1, outils de génération, fichiers d’exigences, tests du pack et documentation de reprise. |
| Dépôt révisé | README.md avec toutes ses sections, COPYRIGHT.md, THIRD_PARTY_NOTICES.md, documentation et schéma du catalogue, file de révision, guides Windows et Releases, validateur et dépendances de validation. |

Le build a été adapté à Python 3.14 x64, au sous-ensemble Essentials de PySide6 et à Inno Setup 6.7.4. L’archiveur Python effectue des tentatives lors des verrous de fichiers transitoires observés avec l’archiveur PowerShell. La détection et l’exécution des mises à jour ont des contrôles distincts. OpenH264 est désactivé dans un nouveau profil Ruffle après observation du téléchargement automatique du codec par la configuration upstream.

## Périmètre restant

Valider Windows 10 dans une machine distincte et les mises à l’échelle 150 % et 200 %. Préparer un certificat et tester la chaîne complète de mise à jour signée. Confirmer les notices tierces et les sources correspondantes avant distribution publique. Le téléchargement SWF a été testé avec une fixture originale sur un transport simulé. La recette d’un téléchargement public attend un asset dont la redistribution est approuvée. Les tests de sauvegarde ne garantissent pas la portabilité des objets partagés entre différents chemins ou émulateurs.

Aucun commit, push ni changement de release GitHub n’a été effectué.


## Correction du parcours de build et d’installation

Le build sans argument de l’ancien script a reproduit l’échec « Install Inno Setup 6.7.4 or pass -IsccPath ». Le chemin montré dans la capture pointait vers l’EXE intermédiaire launcher/build/FlashArchive/FlashArchive.exe. Son dossier _internal et python314.dll étaient absents. Le build déplace son travail PyInstaller vers .build-cache et renomme l’ancien EXE intermédiaire généré.

Le script corrigé a téléchargé et installé Inno Setup 6.7.4 dans le profil utilisateur, réutilisé CPython 3.14.7 x64, exécuté les 32 tests et compilé le setup. Les vérifications de l’EXE dans dist et de l’EXE installé ont confirmé Python, Qt pour Windows, le catalogue embarqué et Ruffle 0.8.0. Le setup a enregistré Flash Archive 0.1.0 sous %LOCALAPPDATA%\Programs\FlashArchive avec son raccourci dans le menu Démarrer. La cible du raccourci a ouvert la fenêtre principale et quitté normalement. Le build courant produit l’installateur et le dossier assemblé. La version portable complète reste disponible via le mode -SkipInstaller.

Une erreur de chemin du compilateur a été injectée pour tester la trace, le code de sortie 1 et la pause du fichier de lancement interactif. Les traces détaillées sont sous launcher/logs. Le téléchargement de secours CPython 3.14.11 a été contrôlé par SHA-256 et signature. Aucun amorçage Python n’a été nécessaire sur cette machine.
