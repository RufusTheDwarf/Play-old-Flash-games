# Flash Archive Desktop Edition 0.1.0 / Rapport de validation

## Phase 04 / 12 décembre 2026

### Distribution GitHub

- [Collection publique 0.1.1](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/tag/catalog-0.1.1) publiée après accord. Deux jeux originaux, deux miniatures, deux captures, générateur et licence. Les huit assets ont été retéléchargés et vérifiés par taille et SHA-256. Le [commit 4d6e028](https://github.com/RufusTheDwarf/Play-old-Flash-games/commit/4d6e028fe34859b3aa5f0a9b09ee037a2ccd2dc1) modifie uniquement le manifeste. Aucun binaire du launcher publié.
- Le CDN de l'ancienne URL brute a temporairement renvoyé 0.1.0. La vérification de version a refusé la régression. Le nouveau client interroge le chemin `catalog/games.json` sur main via l'API Contents avec le média brut. L'ancien portable, qui embarquait un catalogue vide, a ensuite reçu les deux entrées sans recompilation.
- Un premier profil vierge a installé les deux jeux par les actions Qt sur le réseau public. Vérification de quatre images avec leurs SHA-256, des favoris, du rafraîchissement manuel et du blocage du fichier tiers dans Discoveries. Aucun import privé. Chaque démo a été parcourue jusqu'à la victoire et au redémarrage sous Ruffle 0.8.0 lors de la préparation.

### Recette de l'installateur

1. Windows 11 x64, NTFS, jeton utilisateur non élevé, dossier de données neuf défini par LOCALAPPDATA. Aucun jeu, cache, réglage ni média privé. Aucune consultation d'une base Flashpoint. Assistant anglais lancé depuis le setup final. Les deux jeux et leurs miniatures sont apparus avant installation. La capture de gameplay et la description du jeu de test ont été affichées.
2. Téléchargement réel depuis GitHub Releases en cliquant sur **Download**. L'asset 871882698 mesure 168 912 octets. SHA-256 du fichier installé `22b75dd1189e92f79bb2d8bd5d8bb62308237ded2e7018d387d7876e89217d8d`. Lecture et empreinte vérifiées en session normale. Aucun fichier partiel.
3. **Play** a ouvert Ruffle. Vérification des chemins et jetons non élevés des deux processus. Le jeu a atteint le deuxième niveau. Comparaison du rendu du titre et de ce niveau avec les deux PNG publiés.
4. Fermeture puis réouverture du programme avec un proxy HTTP et HTTPS inaccessible pour ce processus. Les échecs réseau ont été journalisés. Le cache et l'empreinte du jeu sont restés intacts. Même parcours jusqu'au deuxième niveau. Le test simule la panne réseau au redémarrage, sans désactiver le réseau Windows. Le téléchargement initial utilisait les véritables serveurs GitHub.
5. Réinstallation française, contrôle des écrans du wizard, comparaison des 239 fichiers installés au paquet et sonde de démarrage réussie. Désinstallation de la seule installation de recette. Les six fichiers de référence du profil, dont un témoin de sauvegarde, sont restés identiques.

### Permissions et régression

Avant correction, import et installation de test sous Python 3.14.11 élevé sur NTFS ont reproduit le refus d'accès depuis un processus Windows non élevé. Le fichier créé dans TemporaryDirectory avait une DACL protégée associée au propriétaire Administrateurs, au système et au groupe Administrateurs. Le déplacement conservait cette DACL. Les métadonnées écrites directement à côté du fichier final restaient lisibles. Le correctif crée les fichiers temporaires à côté de la destination, vérifie l'accès avant et après remplacement, et applique la même stratégie d'héritage à l'extraction de Ruffle. Les anciens fichiers témoins protégés sont refusés par le nouveau contrôle. Les deux parcours corrigés restent lisibles après élévation.

### Tests et limites

- Validateur du catalogue réussi avec deux entrées. 52 tests launcher et 14 tests dépôt réussis avec et sans élévation. Les tests utilisent des fichiers originaux ou simulés, en complément de la recette publique.
- Les tests de régression couvrent le refus NTFS, la conservation d'une révision antérieure, l'annulation, l'intégrité des SWF et leurs balises de fin, les métadonnées de collection, le filtrage et les lots CSV incomplets.
- Les jeux tiers et images privées restent hors des distributions. Le test reproduit un profil applicatif neuf sur le même compte Windows avec jeton standard. Aucun essai sur une autre machine, Windows 10 ou wizard natif à 150 % et 200 %. L'assistant et l'application 0.1.0 restent non signés. Le verrou Authenticode est conservé.

## Phase 03 / 12 décembre 2026

Le build final utilise Windows 11 x64 26200, Python 3.14.11, PySide6 6.12.1, PyInstaller 6.22.3, Ruffle 0.8.0 et Inno Setup 6.7.4. La commande `powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause` a réussi. Le setup et le launcher sont non signés.

### Tests automatisés

- 45 tests launcher et 10 tests à la racine réussis. Le validateur du catalogue accepte zéro téléchargement. Les tests couvrent notamment l'intégrité, les chemins ZIP, l'annulation, le cache hors ligne, la migration, les deux remplacements indépendants, les conflits, les erreurs d'image, la pagination et la conservation du dernier instantané complet.
- Le pack privé final contient 87 fiches, 87 miniatures et 84 captures. Sur un profil vide, le premier import a créé 156 associations pour 78 SHA-256 de jeux. Le deuxième a retrouvé ces 156 associations avec zéro ajout. Neuf fiches sans empreinte approuvée sont restées en attente. Deux imports via l'action du menu Qt ont aussi réussi avec le dialogue de fichier piloté par le test.
- Le test de charge hors écran a utilisé 2 000 lignes simulées, des images synthétiques de 640 × 420, un délai de chargement ramené à 5 ms pour remplir le cache et trois tailles de fenêtre de 900 × 560 à 1 300 × 800. La dernière sélection s'est affichée après défilement rapide. Le cache s'est limité à 64 entrées. La mémoire résidente finale du processus de test a atteint respectivement 167,0, 176,9 et 180,8 Mio aux facteurs Qt 1, 1,5 et 2. Ces mesures ponctuelles incluent Python et les données de test.
- Les 239 fichiers du portable et ceux installés par le setup ont été comparés au paquet assemblé par SHA-256. Les sondes de démarrage du dossier assemblé, du ZIP extrait et de l'application installée ont réussi. Le schéma embarqué correspond à la copie canonique. Les sources de dépendances contiennent 22 archives vérifiées contre leur index.

### Vérifications sur le bureau Windows

- La synchronisation réelle GitHub a renvoyé un asset SWF et zéro jeu approuvé. La vue Discoveries indique **Rights unverified** et empêche l'installation. Les captures destinées au dépôt utilisent un profil sans images tierces.
- Avec un proxy de test local inaccessible, le launcher compilé a affiché la miniature et une scène de jeu distincte pour Bloons Tower Defense. Le bouton **Play** a ouvert le SWF de référence dans Ruffle. Une tour a été placée et la première manche a démarré. Les images successives montrent le déplacement des ballons. Ce test simule une panne HTTP sans désactiver la carte réseau. Une vérification distincte a lancé Ruffle avec son option de proxy explicite.
- Installation du précédent build 0.1.0 dans un dossier réservé, mise à niveau avec le setup final anglais, réinstallation française, contrôle des fichiers puis désinstallation. Le raccourci et l'entrée de désinstallation ont été créés puis retirés. Les sept fichiers contrôlés du profil de test, dont le SWF, les images, la configuration et un témoin de sauvegarde, ont conservé leurs empreintes. Le premier essai de contrôle cherchait le mauvais nom de groupe du menu Démarrer. Le parcours complet a été rejoué avec le groupe réel.
- Les écrans d'accueil et de fin du wizard anglais et français sont exempts du crédit visuel. Les illustrations existantes ont été régénérées à l'identique. Le haut du launcher indique Desktop Edition. Le test About vérifie Onlyrutsuu et RufusTheDwarf.

### Limites

Le rendu natif Windows a été observé à 96 DPI. Windows 10 et le wizard à 150 % et 200 % restent à vérifier. Le parcours a porté sur deux builds de même version. Les tests de téléchargement autorisé utilisent des données de test. Le refus des mises à jour sans certificat épinglé est couvert. Le parcours avec un véritable installateur signé reste à vérifier. La jouabilité des 77 autres jeux associés et la restauration d'une progression réelle de Bloons restent à vérifier. Les recettes précédentes figurent ci-dessous pour historique.

## Historique du 11 décembre 2026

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


## Phase 02 / Distribution et bibliothèque

Le travail a commencé sur main au commit 90b50ad, avec le remote RufusTheDwarf/Play-old-Flash-games et une copie de travail propre. Les 32 tests de départ ont réussi. La version inscrite dans les artefacts reste 0.1.0.

| Vérification de phase 02 | Résultat |
| --- | --- |
| Suites automatisées | 33 tests du launcher et 9 tests du dépôt réussis. |
| Releases et assets | Plusieurs collections et plusieurs SWF, pagination sur les deux endpoints, rejet des doublons de pagination, brouillons, préversions de collection, tags logiciels, extension et digest, vérifiés avec des réponses de test. |
| Synchronisation | Réponse 304, panne, HTTP 403 et 429, relance après 503, catalogue invalide, et retrait confirmé d’un asset. Le dernier instantané valide et les jeux locaux sont préservés. |
| API officielle | catalog-0.1.0 contient l’asset 864746205, bloons_td.swf, de 530813 octets. SHA-256 identique à la copie locale. Le catalogue distant lu est encore au schéma 1 et contient zéro jeu approuvé. La fiche Discoveries indique Rights unverified. |
| Bibliothèque et téléchargements | Recherche, tri et catégories, favoris, rapprochement par SHA-256, révisions, crédits multiples, installation d’une fixture SWF originale et blocage sans rapprochement. Tests de taille, empreinte, URL, redirection, annulation et nettoyage. |
| Outil mainteneur | Révision par défaut, rejet d’une autorisation sans preuve, validation puis écriture locale d’une entrée approuvée sur fixture originale. |
| Qt natif | Vue compacte, en-tête sans le crédit permanent et About avec les crédits. Collection réelle dans Discoveries, bibliothèque locale et lancement Ruffle après une panne réseau simulée. |
| Bloons local | Lecture de l’en-tête SWF 8, 640 × 480 et 40 FPS, puis lancement dans Ruffle. Le test de la phase 01 avait confirmé le menu. Une partie complète reste à vérifier. |
| Paquet de distribution | BuildOnly sous Windows 11 x64, exécutable onedir et setup autonome. La sonde a chargé Python, Qt Windows, le catalogue embarqué et Ruffle. L’accueil du setup de distribution a été vérifié dans les deux langues. |
| Wizard complet | Pages anglaises et françaises sous Windows à 96 DPI, avec GPL intégrale, emplacement, choix du raccourci, résumé, progression réelle et illustration de fin. |
| Cycle d’installation | Une identité de recette isolée a permis l’installation propre, la mise à niveau d’un setup de référence 0.0.9 vers 0.1.0, une réinstallation et une désinstallation sans agir sur l’installation existante. Les fichiers du programme mis à niveau correspondaient au paquet. |
| Indépendance du clone | Le raccourci Démarrer de recette ciblait le programme installé et son exécution depuis un dossier hors clone a ouvert la fenêtre principale. Le profil de test a conservé les empreintes du SWF, des réglages, des métadonnées et d’une fixture de sauvegarde après désinstallation. |

Le package de recette utilise le même payload et les mêmes pages. Son identité Inno et son groupe Démarrer sont isolés pour protéger l’installation de développement. Le setup de distribution conserve l’AppId 3DD94C25-AD7E-44FA-8B13-EF0B615D1B5D. L’upgrade de recette vérifie le remplacement des fichiers du programme et la version Inno avec une version de référence de test.

Les captures [bibliothèque](../docs/screenshots/launcher.png), [découvertes](../docs/screenshots/discoveries.png) et [assistant de distribution](../docs/screenshots/setup.png) proviennent du launcher et du setup exécutés. Les captures de toutes les pages et les journaux détaillés sont conservés localement sous .flash-archive-work/phase2-captures et .flash-archive-work/phase2-wizard-qa.

### Changements

- Créés. collections.py, library_view.py, swf.py, scripts/prepare_game.py, wizard-finish.bmp, les tests de découverte, les tests Qt et les tests du parcours mainteneur.
- Modifiés. Fenêtre Qt, validation et manifeste du catalogue, file de révision, client GitHub, stockage et installation des SWF, détection des préversions du launcher, génération du wizard, script de build et documentation. Le launcher de phase 02 accepte les manifestes de versions 1 et 2. Le build synchronise la copie embarquée du schéma canonique.
- Décisions. Le catalogue approuvé définit le build que l’utilisateur peut installer. La découverte vérifie le fichier publié et garde les autres assets visibles en lecture seule. La synchronisation écrit un seul instantané complet. Les préversions de collection sont exclues, indépendamment des préférences de mises à jour logicielles. L’illustration de fin reprend l’identité de l’accueil avec un dessin différent.

### Reproduire et limites

~~~powershell
powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause
~~~

Artefacts sous launcher/dist. FlashArchive-Setup.exe, FlashArchive/FlashArchive.exe et son dossier complet, SHA256SUMS.txt et BUILD_REPORT.txt. Le ZIP portable antérieur n’a pas été régénéré pour cette phase. La liste Authenticode reste vide. Aucune release, publication ou mise à jour distante n’a été effectuée.

Windows 10 et le rendu natif à 150 % et 200 % restent à vérifier. La distribution finale n’a pas été appliquée à l’installation de développement. L’installation authentique complète s’appuie ici sur la recette isolée, de même payload. Les téléchargements de jeux testés utilisaient des fixtures originales. La recette d’un téléchargement public autorisé attend un premier asset approuvé.


## Recette finale 0.1.0 / Miniatures et wizard

- **47 tests automatisés réussis**. 37 côté launcher et 10 côté dépôt. Les nouvelles vérifications couvrent le champ thumbnail, la saisie des droits dans le CLI, la réutilisation hors ligne, le rejet d’un cache corrompu, l’artwork privé et le chargement limité à la zone visible sur une liste de 120 jeux.
- L’exécutable compilé a affiché la capture 640 × 480 du menu de Bloons Tower Defense en miniature et en aperçu complet, depuis un profil de test hors ligne. La capture a été faite dans Ruffle à partir du SWF local au SHA-256 attendu. Elle est associée en privé au profil utilisateur. Le statut Rights unverified a été vérifié dans Discoveries.
- Les accueils anglais et français du setup final et les pages de fin équivalentes dans le wizard de recette ont été contrôlés sous Windows 11 à 96 DPI. La comparaison des BMP situe toutes les différences de pixels dans la zone du crédit supprimé. La bannière et le petit bitmap du wizard correspondent aux originaux.
- FlashArchive.exe et FlashArchive-Setup.exe ont conservé le numéro de version 0.1.0, l’éditeur Onlyrutsuu et le copyright. Le test About couvre Onlyrutsuu et RufusTheDwarf.
- Build relancé avec -BuildOnly -NoPause. Les empreintes des deux exécutables correspondent au nouveau SHA256SUMS.txt. Le BUILD_REPORT.txt documente l’environnement et la sonde de démarrage. Les nouvelles captures sans artwork tiers sont sous docs/screenshots. Le rendu privé de Bloons et les captures du wizard sont sous .flash-archive-work/final-captures.
