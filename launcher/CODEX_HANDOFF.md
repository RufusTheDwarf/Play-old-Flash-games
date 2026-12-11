# Flash Archive / Reprise du launcher

La Desktop Edition 0.1.0 a été compilée localement et a passé le parcours installation, mise à niveau et désinstallation sous Windows 11 x64. Lire [AGENTS.md](../AGENTS.md), le [guide Windows](BUILD_FR.md) et le [rapport de tests](TEST_REPORT.md) avant de reprendre.

Le projet est publié par Onlyrutsuu et développé sous le nom RufusTheDwarf. Le launcher est en anglais. Le wizard est disponible en anglais et en français. L’AppId Inno Setup est stable. L’application et le moteur distribués sont installés par utilisateur. Les jeux et les sauvegardes résident dans un dossier distinct du profil Windows.

Le dossier Ruffle historique reste dans le clone. Le build utilise le ZIP officiel Ruffle v0.8.0 épinglé et en conserve la licence. Le catalogue approuvé est vide. Le fichier review-queue.json décrit Bloons Tower Defense, dont les droits de redistribution sont encore à vérifier. Les tests utilisent la copie locale du mainteneur ou une fixture originale.

Les binaires actuels sont non signés. Avant une publication autorisée, faire la recette Windows 10 et multi-DPI, vérifier les notices et sources des composants livrés et préparer la première version signée. Inscrire la vraie empreinte éditeur pour déverrouiller la chaîne de téléchargement et de lancement des mises à jour du launcher. Recalculer les empreintes après signature.

## Phase 02

Le catalogue local utilise le schéma 2 et la synchronisation accepte le schéma 1 distant. collections.py indexe les assets des releases stables. library_view.py rapproche catalogue, bibliothèque locale et découvertes. Ne pas accorder les droits d’installation à partir de la liste des assets. Le CLI de maintenance est scripts/prepare_game.py. L’installateur de distribution se prépare via **-BuildOnly -NoPause** et le même AppId.
