# Flash Archive / Reprise du launcher

## Windows Desktop / Dynamic Store & Installer

Priorité actuelle : terminer Windows avant Linux et Web. Consulter [WINDOWS_DESKTOP.md](../docs/WINDOWS_DESKTOP.md). Le correctif de compatibilité Windows part du squash af15051 de main sur fix/windows-long-paths. Le nouveau timer de catalogue est indépendant des mises à jour Ruffle et launcher. Les tests synthétiques couvrent le Store; le workflow Windows installer acceptance vérifie le paquet et une installation sur runner jetable. Vérifier le résultat exact de CI, puis exécuter la recette Windows 11 standard-user avec les deux jeux approuvés. Aucun binaire publié ni signature fictive. Les phases suivantes restent séparées.

## Compatibilité Windows

Lire [WINDOWS_COMPATIBILITY.md](../docs/WINDOWS_COMPATIBILITY.md) et [SAVES.md](../docs/SAVES.md). Les jeux et le catalogue gardent leurs identifiants. Le dossier `saves/v2/<clé>/so` fait foi après une migration complète, même vide après réinitialisation. Ne pas réinjecter les anciens alias. La présence du marqueur v1 protège aussi une ancienne réinitialisation.

Pour reproduire, lancer `powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause` et contrôler le résultat de la sonde Windows dans le journal. Le workflow d’installation utilise un ZIP sans métadonnées Git. Réserver la désinstallation au runner jetable ou à une VM dédiée. Garder les artefacts de branche séparés de la distribution publique. Après autorisation du mainteneur, vérifier le squash signé, les workflows de main, puis refaire le build et la revue des notices.

## Phases 04.1 et 05 / branche de développement

Le catalogue public et la file de révision proviennent de GitHub. Le build n’embarque plus les manifestes. Le module saves.py isole les SharedObjects par jeu et gère leur migration, export, import et réinitialisation avec copie de récupération. Voir [les critères de recette](../docs/SAVES.md). Les tests synthétiques ne remplacent pas une recette Ruffle et Windows. Ne pas publier sans validation et autorisation.

## Phase 04 / 12 décembre 2026

La collection stable 0.1.1 est en ligne et le manifeste GitHub approuve Orbit Scout et Summit Sums. Le commit public 4d6e028 est limité à ce manifeste. Le reste de la phase 04 est local. La publication du launcher attend l'autorisation du mainteneur. Consulter le [rapport de recette](TEST_REPORT.md) et la [procédure par lots](../docs/RELEASES.md). Utiliser un profil NTFS vierge et un jeton Windows normal pour la prochaine recette. Les tests isolent leur catalogue de référence pour rester indépendants des versions publiées.

Le correctif de droits se trouve dans storage.py et core.py. Ne pas déplacer un fichier à conserver depuis un TemporaryDirectory créé sous élévation. Ne pas réinitialiser les permissions du profil complet. L'outil de réparation ciblée fonctionne en lecture seule sauf demande explicite avec --apply.

La Desktop Edition 0.1.0 a été compilée localement et a passé le parcours installation, mise à niveau et désinstallation sous Windows 11 x64. Lire [AGENTS.md](../AGENTS.md), le [guide Windows](BUILD_FR.md) et le [rapport de tests](TEST_REPORT.md) avant de reprendre.

Le projet est publié par Onlyrutsuu et développé sous le nom RufusTheDwarf. Le launcher est en anglais. Le wizard est disponible en anglais et en français. L’AppId Inno Setup est stable. L’application et le moteur distribués sont installés par utilisateur. Les jeux et les sauvegardes résident dans un dossier distinct du profil Windows.

Le dossier Ruffle historique reste dans le clone. Le build utilise le ZIP officiel Ruffle v0.8.0 épinglé et en conserve la licence. Le catalogue 0.1.1 approuve les deux jeux originaux de démonstration. Le fichier review-queue.json décrit Bloons Tower Defense, dont les droits de redistribution sont encore à vérifier. Les tests utilisent la copie locale du mainteneur ou une fixture originale.

Les binaires actuels sont non signés. Avant une publication autorisée, faire la recette Windows 10 et multi-DPI, vérifier les notices et sources des composants livrés et préparer la première version signée. Inscrire la vraie empreinte éditeur pour déverrouiller la chaîne de téléchargement et de lancement des mises à jour du launcher. Recalculer les empreintes après signature.

## Phase 02

Le catalogue local utilise le schéma 2 et la synchronisation accepte le schéma 1 distant. collections.py indexe les assets des releases stables. library_view.py rapproche catalogue, bibliothèque locale et découvertes. Ne pas accorder les droits d’installation à partir de la liste des assets. Le CLI de maintenance est scripts/prepare_game.py. L’installateur de distribution se prépare via **-BuildOnly -NoPause** et le même AppId.

## Phase 03 / 12 décembre 2026

Le build Windows produit ensemble le setup et le portable de la version 0.1.0. Le binaire est non signé. Le profil utilisateur conserve l'index privé sous `catalog/local-artwork/games.json`, avec deux rôles par empreinte SWF. L'ancien descripteur unique sert de miniature. Les blobs restent adressés par SHA-256, avec verrou d'écriture et remplacement atomique de l'index. Le pack et le rapport détaillé du mainteneur sont exclus de Git.

Pour ajouter des images, lire [Packs privés](../docs/RELEASES.md#packs-privés), puis utiliser `scripts/prepare_artwork.py` et **Library → Import artwork pack…**. Continuer à employer `scripts/prepare_game.py` pour les jeux. La vérification visuelle d'une image reste indépendante de la preuve des droits de diffusion.

Le [rapport de phase 03](TEST_REPORT.md#phase-03--12-décembre-2026) donne les résultats et limites. Les [notes anglaises](../docs/RELEASE-v0.1.0.md) et la [procédure de publication](../docs/RELEASES.md) sont préparées. Toute nouvelle compilation nécessite de réactualiser les sources jointes et leurs empreintes. L'autorisation de publication reste à obtenir.

## Phase 15

Continue from [the integration record](../docs/INTEGRATION.md). The combined historical tree is only a conflict-resolution reference; the original independent phase commits remain the merge parents. Do not release before fresh CI and real playback acceptance.
