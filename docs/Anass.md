# Anass · Application et intégration

Branche `feature/app` après création du socle sur `main`. Diapositives 12, 13 et 15. Baptiste revoit la cohérence du formulaire et de l’inférence.

## Entrées et remise

Initialiser le dépôt avec le dossier Socle et les commandes de [GITHUB.md](GITHUB.md). Définir les écrans et le contrat de saisie avec [exemple.json](exemple.json). Après fusion des autres branches, récupérer le manifeste et les modules communs de Houcine, les statistiques de Nassim et les deux fichiers de modèle de Baptiste.

Créer ou adapter `backend/`, `frontend/`, `tests/test_api.py`, `tests/navigateur.py`, `docs/exemple.json`, `docs/captures/`, `.github/workflows/tests.yml` et cette fiche. Transmettre au groupe l’application, les captures et la procédure de lancement. Aucun CSV individuel n’est requis pour la démonstration.

## Travail et validation

1. Contrôler le chargement du modèle au démarrage, son empreinte et la cohérence des champs. Vérifier les quatre routes et la documentation Swagger.
2. Parcourir accueil, estimation, résultat et marché. Vérifier la mise à jour des quartiers, le repli sous 30 références et les erreurs 422 pour les données invalides.
3. Retrouver 176,75 € pour le profil de référence de Popincourt. Montrer la différence entre la médiane de marché et une prédiction. Préparer les captures comme solution de secours.
4. Vérifier l’intégration avant envoi du lien. Seul Houcine effectue le dépôt Teams dans le planning proposé.

## Commandes PowerShell

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe tests\navigateur.py
.\.venv\Scripts\python.exe lancer.py web
```

Installer Playwright selon le README pour le test navigateur. Arrêter le serveur avec Ctrl+C avant les commandes Git.

```powershell
git add backend frontend tests/test_api.py tests/navigateur.py docs/exemple.json docs/captures docs/Anass.md .github/workflows/tests.yml
git diff --cached --stat
git commit -m "feat: intégrer la prédiction et le tableau de bord dans FastAPI"
git push -u origin feature/app
```

À l’oral, expliquer le serveur local unique, la validation Pydantic, la différence entre prédiction et requête de marché, et le choix d’un frontend sans étape de compilation. Présenter les limites d’une démonstration locale avant toute mise en ligne.
