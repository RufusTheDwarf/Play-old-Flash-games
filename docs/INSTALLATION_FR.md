# Installation // FR

Pour installer la Desktop Edition, lancer le setup créé par [le build Windows](../launcher/BUILD_FR.md). La licence GPL, le dossier d’installation et le raccourci Bureau sont accessibles dans l’assistant. Le dossier du menu Démarrer contient le lanceur et son raccourci de désinstallation.

## Premier téléchargement

Apr?s synchronisation, les jeux autoris?s apparaissent dans **Available**. Utiliser **Download**, puis **Play** dans **Installed**. F5 actualise les m?tadonn?es. Le menu **File ? Import SWF?** permet aussi de charger une copie personnelle.

## Archive du pack de préparation

Ce ZIP est un patch de préparation, pas un clone complet du dépôt. Il n'inclut ni les anciens jeux, ni Ruffle, ni un launcher compilé. Il doit être extrait à la racine du dépôt existant. La licence actuelle et les dossiers `Ruffle/` et `games/` sont à conserver pendant l'audit, sans republication automatique des fichiers tiers.

1. Dans le dépôt local, exécute `git status --short` et sauvegarde tes modifications locales.
2. Extrais les fichiers du ZIP dans la racine du dépôt. Remplace `README.md` après avoir conservé une copie si nécessaire. Ne remplace pas un fichier personnalisé sans comparer son contenu.
3. Ouvre le README dans VS Code puis vérifie `git diff -- README.md`.
4. Installe les dépendances de validation et exécute les tests :

```powershell
python -m pip install -r requirements-dev.txt
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
```

5. Ajoute uniquement les fichiers de ce pack, pas les jeux téléchargés localement :

```powershell
git add -- .gitignore README.md COPYRIGHT.md TAKEDOWN.md THIRD_PARTY_NOTICES.md CONTRIBUTING.md catalog docs scripts tests requirements-dev.txt .github/ISSUE_TEMPLATE/game-suggestion.yml
git diff --cached --stat
git diff --cached --name-only
```

Vérifie que rien d'autre n'est déjà dans l'index avant le commit. Si tout est correct :

```powershell
git commit -m "Prepare Flash Archive catalog and release documentation"
git push
```

6. Suis [RELEASES.md](RELEASES.md) pour la première release de test.

Les fichiers historiques d?j? suivis restent en place. Les jeux en attente restent exclus du catalogue public.
