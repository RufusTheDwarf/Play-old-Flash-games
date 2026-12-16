# Flash Archive // Fil rouge et passation

État de référence : 16 décembre 2026. Ce document permet de reprendre le projet dans un nouveau chat ou une nouvelle session Codex sans recommencer le cycle Windows.

## 01 / Identité et point de départ

- Dépôt : https://github.com/RufusTheDwarf/Play-old-Flash-games
- Développeur et mainteneur : RufusTheDwarf
- Éditeur du projet : Onlyrutsuu
- Licence du code original : GPL-3.0-or-later
- Version stable : [v0.1.0](https://github.com/RufusTheDwarf/Play-old-Flash-games/releases/tag/v0.1.0), publiée le 16 décembre 2026 à 10h48 (Europe/Zurich).
- Commit de `main` et du tag `v0.1.0` vérifié : `c2f4920e2dd2b031e7b4c1072c33d6cd1db3461f`.
- Arbre Git : `3879bbf14adcf3340eab1e6a936685184c12d32c`.
- [PR 17](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/17) : intégration finale fusionnée, commit signé Verified.

Le premier cycle Windows est clôturé. Ne pas refaire la v0.1.0 ni remplacer ses fichiers. Le launcher Python/PySide6 constitue la référence stable. Les phases suivantes doivent améliorer cette base, pas la déstabiliser.

## 02 / Ce qui fonctionne déjà

- Windows 10/11 x64, Python 3.14.11, PySide6-Essentials 6.12.1, PyInstaller 6.22.3, Inno Setup 6.7.4.
- Ruffle v0.8.0 intégré, digest de l'archive : `7833834077b76700dd69e01c0dbd8e7fce735235da555a59f9e83f27793bcf82`.
- Store dynamique : 298 titres, 312 builds, 545 SWF (ressources incluses), environ 1,40 Go de collection distante.
- `personal-library/manifest.json` sur `main` : bibliothèque distante par défaut ; `catalog/games.json` : catalogue approuvé distinct, vide à cette version. Aucun jeu IA dans les catalogues actifs.
- Chargement à la demande, révision Git épinglée pendant le téléchargement, vérification tailles/SHA-256, ressources multifichiers, miniatures et captures, cache hors ligne.
- Ajout de jeux sans nouvelle compilation, rafraîchissement automatique et F5. Mode local via `FLASH_ARCHIVE_LIBRARY`.
- Sauvegardes persistantes, export/import, chemin compact et migration non destructive, interface EN/FR.
- 89 tests launcher + 18 tests dépôt réussis selon le rapport du build. [CI launcher](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49763406930) et [CI Windows](https://github.com/RufusTheDwarf/Play-old-Flash-games/actions/runs/49763407114) réussies.
- Installation, jeu et désinstallation confirmés par le mainteneur. Le rapport atteste la vérification structurelle de 238 fichiers du portable ; le test manuel indépendant du ZIP extrait n'est pas documenté dans la conversation.
- La compatibilité des 312 builds n'est pas intégralement vérifiée : manifeste à la livraison, 311 unknown et 1 playable. Ne pas confondre validation structurelle, démarrage et jouabilité.

### Artefacts publiés (SHA-256 comparés aux résultats locaux)

| Fichier | Octets | SHA-256 |
|---|---:|---|
| FlashArchive-Setup.exe | 37240518 | `af03188a6f8c821820e121c8aed84f0973c4c1c5f23c7ac85ef17a5eb22b897b` |
| FlashArchive-Portable.zip | 52984508 | `48ed719973ad6e94dde3d001395d5b11a0b8514f722bb0254eece7b42157d8d0` |
| SHA256SUMS.txt | 280 | `a0df9fdc9dc12a25036350f28bb2d4981d16af786545673a0b417f64ffe52c38` |
| BUILD_REPORT.txt | 1133 | `494df383709f1470f1732389cc4ebf1b2ed8bb05ce5db73553c7d2352e80f6d7` |

La signature des commits est Verified ; les exécutables de v0.1.0 sont NotSigned (Authenticode).

## 03 / Priorité immédiate : signature Windows

- [ ] Déposer la candidature SignPath Foundation : https://signpath.org/apply.html
- [ ] Lire les conditions : https://signpath.org/terms
- [ ] Vérifier l'admissibilité du projet et des composants, la réputation vérifiable, la MFA, les rôles d'auteur/reviewer/approbateur, la politique de signature et la politique de confidentialité réelle. Ne pas prétendre à une affiliation avant acceptation.
- [ ] Après acceptation, préparer une branche dédiée, p. ex. `security/authenticode-signing` (nom proposé, non créé).
- [ ] Mettre en place un build CI traçable depuis le dépôt, les restrictions de métadonnées et l'approbation manuelle des demandes de signature.
- [ ] Signer le launcher produit par le projet avant de fabriquer le ZIP et le setup ; signer ensuite le setup et les autres exécutables propres au projet si la politique l'exige. Vérifier la désinstallation Inno Setup. Ne pas signer les binaires upstream Ruffle avec le certificat du projet ni les SWF.
- [ ] Vérifier signatures, horodatage, chaîne de confiance, empreintes, installateur, portable, mises à jour et sauvegardes. Régénérer les sommes après signature.
- [ ] Adapter la vérification du certificat de mise à jour dans `launcher/flasharchive/releases.py` selon l'identité réelle du signataire et le renouvellement du certificat. Ne pas affaiblir la vérification pour accepter un binaire non signé.
- [ ] Préparer une nouvelle release corrective (v0.1.1 proposée, à valider). Le mainteneur crée le tag et publie la release lui-même.

Un certificat auto-signé peut servir à des essais locaux, mais il ne sera pas reconnu par défaut sur les postes des utilisateurs. Ne pas leur demander d'ajouter une racine de confiance ou de désactiver SmartScreen. SignPath fournit un certificat au nom de SignPath Foundation, pas au nom d'Onlyrutsuu. La signature reconnue ne garantit pas la réputation SmartScreen immédiate. La candidature n'a pas été envoyée ni acceptée au moment de cette passation.

Documentation Microsoft : https://learn.microsoft.com/en-us/windows/apps/package-and-deploy/smartscreen-reputation

## 04 / Fil rouge historique et ordre de reprise

Ordre de développement prévu avant la publication : 04.1 + 05, 07, 08, 09, 10, 11, 12, 13, 14, puis 15 et 16. La phase 06 est restée expérimentale. L'ordre des branches créées ne signifie pas qu'elles doivent toutes être fusionnées.

Décision de recette : Python/PySide6 reste la référence ; les phases 06 et 10 restent hors du stable tant que leurs résultats ne prouvent pas la parité et la fiabilité. Le mainteneur ne veut plus de jeux générés par IA. La chaîne Web -> Accounts -> Friends est dépendante.

Reprise proposée après v0.1.0 : signature et stabilisation, Phase 08, Phase 09, évaluation Rust (10), décision sur les vrais jeux originaux (11), Phase 12, Phase 13, Phase 14. Réconcilier la Phase 16 avec le lancement déjà effectué sans attendre les extensions multiplateformes et sociales. Phase 06 à réévaluer séparément. Cette priorisation post-publication est une proposition de continuité, pas une autorisation de merge ou une promesse de version.

## 05 / Inventaire des branches et PR vérifié le 16 décembre 2026

Toutes les PR ci-dessous indiquées ouvertes sont encore des brouillons à cette date. Une branche peut contenir du code déjà intégré autrement. Ne pas fusionner aveuglément les anciennes PR, particulièrement après les squash merges.

| Phase | Branche | PR | État / décision |
|---|---|---|---|
| 04.1 Local Independence | `phase-04.1-local-independence` | [#3](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/3) | Fonctionnalité intégrée via PR 14 ; ancien brouillon à réconcilier |
| 05 Save System | `phase-05-save-system` | [#4](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/4) | Fonctionnalité intégrée via PR 14 ; ne pas refaire |
| 04.1 + 05 | `phase-04.1-05` | - | Branche historique de regroupement |
| 06 Universal Save States | `feature/universal-save-states` | [#5](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/5) | Expérimentale, hors stable |
| 07 Internationalization | `phase-07-internationalization` | [#6](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/6) | EN/FR intégré via PR 14 |
| 08 Performance | `phase-08-performance-optimization` | [#8](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/8) | À réévaluer en premier parmi les phases restantes |
| 09 Linux Edition | `phase-09-linux-edition` | [#7](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/7) | Non intégrée |
| 10 Rust Migration | `phase-10-rust-migration` | [#9](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/9) | Expérimentale, non intégrée |
| 11 Original Flash Games | `phase-11-original-flash-games` | [#10](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/10) | Non intégrée ; ne pas réintroduire les jeux IA |
| 12 Web Edition | `phase-12-web-edition` | [#11](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/11) | Non intégrée, non déployée dans le cadre de cette livraison |
| 13 User Accounts | `phase-13-user-accounts` | [#12](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/12) | Non intégrée ; base phase 12 |
| 14 Friends System | `phase-14-friends-system` | [#13](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/13) | Non intégrée ; base phase 13 |
| 15 Integration & Security | `phase-15-integration-release` | [#14](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/14) | Fusionnée ; intégration Windows du périmètre retenu |
| 16 Public Launch | `phase-16-public-launch` | [#15](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/15) | Brouillon, base phase 15 ; à réconcilier avec la release publique |
| Windows long paths | `fix/windows-long-paths` | [#16](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/16) | Fusionnée |
| Bibliothèque distante | `catalog/personal-games` | [#17](https://github.com/RufusTheDwarf/Play-old-Flash-games/pull/17) | Fusionnée ; v0.1.0 |
| Tests de signature Git | `test/github-api-signature`, `test/github-api-squash-base` | - | Branches techniques historiques, pas des fonctionnalités |

## 06 / Objectifs des phases restantes

### 08 / Performance & Optimization
Mesurer la base stable avec les 312 builds : démarrage, rafraîchissement, mémoire, recherche, scroll, images et téléchargements. Comparer avant/après et ne conserver que les améliorations démontrées. Préserver le cache, les sauvegardes, l'UI réactive, les téléchargements à la demande et l'absence de collecte de tous les SWF au démarrage. Ne pas remplacer le moteur ni migrer vers Rust pour optimiser sans mesures.

### 09 / Linux Edition
Porter et tester le launcher sur Linux sans régression Windows. Vérifier chemins XDG, permissions, Ruffle natif, stockage des sauvegardes, accès hors ligne, installation et distribution. Préserver le format de données compatible lorsque possible. Ne pas annoncer une distribution Linux avant un vrai test natif. Windows reste la référence.

### 10 / Rust Migration
Étudier la branche existante, comparer au Python stable. Vérifier la parité du catalogue, des téléchargements, de l'interface, de Ruffle, des sauvegardes, des mises à jour et des builds. Mesurer les gains et coûts de maintenance. Aucune migration forcée. Garder Rust expérimental si la parité n'est pas démontrée.

### 11 / Original Flash Games
Le projet doit privilégier les vrais jeux historiques. Les jeux générés par IA sont refusés par le mainteneur. Ne pas réintroduire Orbit Scout, Summit Sums ou les autres démos IA. Ne pas supprimer les anciennes branches/tags sans accord. Si une création originale humaine est envisagée plus tard, faire valider son périmètre séparément. La phase peut rester en attente.

### 12 / Web Edition
Reprendre la branche Web existante, vérifier les fichiers et limites avant de choisir son intégration. Ruffle Web n'est pas Ruffle Desktop : tester compatibilité, ressources et sauvegardes navigateur. Réutiliser le catalogue lorsque pertinent ; respecter les contraintes réseau et navigateur, conserver l'indépendance du launcher desktop. Pas de déploiement Cloudflare sans autorisation. Ne pas présenter la version Web comme déjà publique.

### 13 / User Accounts
Dépend de la phase 12. Définir l'identité, l'authentification, les sessions et la confidentialité. Le launcher doit rester utilisable localement sans compte ; aucun compte obligatoire pour jouer. Synchronisation des sauvegardes non acquise, à valider séparément. Ne pas inventer un backend ou des comptes existants. Pas de secret commité ni de service payant sans accord.

### 14 / Friends System
Dépend de la phase 13. Évaluer le code déjà développé et les besoins réels : relations, demandes, contrôle d'accès, blocage et confidentialité. Ne pas annoncer multijoueur, chat ou présence temps réel si non implémentés. Ne pas déstabiliser la bibliothèque locale.

### 06 / Universal Save States (à part)
Les sauvegardes persistantes actuelles sont distinctes d'un snapshot complet d'exécution. Une capture/restauration universelle de l'état Ruffle n'a pas été démontrée. Rester expérimental, avec test de restauration effectif sur processus redémarré et préservation des données originales avant toute intégration stable.

### 16 / Public Launch & Community
La release v0.1.0 existe déjà. Adapter les anciens documents de lancement et les critères devenus obsolètes ; ne pas recréer la release. Préparer la présentation sur le site Rufus Terminal, les instructions d'installation, le suivi des bugs, les contributions, la roadmap et les retours de compatibilité. Réévaluer le brouillon PR 15 et sa base historique. Ne pas fusionner tout son ancien contenu sans revue.

## 07 / Méthode de reprise dans Codex

1. Vérifier le compte GitHub RufusTheDwarf, le dépôt, `git status -sb` et le commit actuel de main. Lire AGENTS.md et les documents de la phase concernée.
2. Examiner le diff réel de la branche historique par rapport au main actuel ; distinguer code utile et code obsolète. Un squash merge peut avoir intégré des fonctionnalités sans intégrer les SHA historiques.
3. Créer si nécessaire une nouvelle branche ciblée depuis le main actuel, en préservant les branches originales et les changements locaux. Ne pas reprendre aveuglément une ancienne base.
4. Une fonctionnalité à la fois : tests, corrections, documentation, build et recette réelle. Ne pas imposer une refonte globale.
5. Commits signés Verified ; PR ciblée, checks verts, aucune protection contournée. Fusion uniquement sur autorisation explicite du mainteneur.
6. Aucun tag/release/déploiement Cloudflare, push forcé, suppression de branche, réécriture d'historique ou ressource payante sans accord. Le mainteneur publie les releases.
7. Ne pas réévaluer toute la collection à chaque tâche. Préserver les hashes des jeux, l'identité des sauvegardes, les chemins compacts, les notices et la licence. Ne pas inventer de données de compatibilité.
8. README anglais naturel, SVG originaux animés sans GIF, badges horizontaux utiles, pas de tirets cadratins ni d'emojis décoratifs. Livrer les fichiers complets et les instructions adaptées.

## 08 / Repères locaux et documentation

- Clone Windows utilisé : `D:\Rufus\Games\FLASHARCHIVE\Play-old-Flash-games`.
- Dossier de compilation historique v0.1.0 : `.flash-archive-work\win-c2f4920e\launcher\dist`.
- Dossier de release préparé : `D:\Rufus\Games\FLASHARCHIVE\RELEASE-v0.1.0` (la publication des quatre assets est confirmée sur GitHub).
- Build normal autorisé : `powershell.exe -NoProfile -File .\launcher\build.ps1 -BuildOnly -NoPause`.
- Le poste scolaire avait une politique effective Restricted. Codex a exécuté directement les étapes de build avec les dépendances épinglées. Pour la suite utiliser un environnement de compilation approuvé ; ne pas contourner les restrictions du poste.
- Données utilisateur : `%LOCALAPPDATA%\FlashArchive` ; installation habituelle `%LOCALAPPDATA%\Programs\FlashArchive`.
- `launcher/flasharchive/personal.py` : bibliothèque locale et GitHub ; `core.py` : mécanismes Store ; `releases.py` : mises à jour ; `launcher/build.ps1` : build ; `launcher/installer/FlashArchive.iss` : setup.
- Documentation : [Library](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/main/docs/PERSONAL_LIBRARY.md), [Build Windows](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/main/launcher/BUILD_FR.md), [Saves](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/main/docs/SAVES.md), [Release notes](https://github.com/RufusTheDwarf/Play-old-Flash-games/blob/main/docs/RELEASE-v0.1.0.md).

## 09 / Première instruction au prochain chat

Reprends ce fichier comme contexte de passation. La v0.1.0 Windows est déjà publiée. Vérifie uniquement les informations nécessaires à la tâche en cours et l'état actuel de GitHub. La priorité immédiate est la signature Authenticode, puis la phase 08. Les autres branches sont des travaux à réévaluer et non une autorisation de fusionner. Attends ma demande précise avant de modifier le dépôt. Ne recrée pas le launcher, la bibliothèque ou la release existante.
