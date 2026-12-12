# Installation // FR

Pour installer la Desktop Edition, lancer le setup créé par [le build Windows](../launcher/BUILD_FR.md). La licence GPL, le dossier d’installation et le raccourci Bureau sont accessibles dans l’assistant. Le dossier du menu Démarrer contient le lanceur et son raccourci de désinstallation.

## Premier téléchargement

Au premier lancement, attendre la connexion au catalogue. Dans **Available**, sélectionner Orbit Scout ou Summit Sums, puis **Download**. Après contrôle du jeu, la vue **Installed** affiche **Play**. Les images se chargent automatiquement. Pour vérifier une nouvelle collection, choisir **Refresh catalog** ou F5. **Discoveries** affiche les fichiers encore en révision. **File → Import SWF…** et **Local Imports** concernent les copies personnelles.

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

Le pack ne modifie pas le fichier LICENSE existant. Il ne retire pas les SWF déjà suivis dans Git. Le catalogue public contient les deux démos originales de la collection 0.1.1. Les jeux tiers en attente restent exclus.
