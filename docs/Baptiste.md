# Baptiste · Modèles et évaluation

Branche `feature/ml`. Diapositives 9 à 11 et 14. Houcine revoit la séparation et les résultats.

## Entrées et remise

Utiliser la table de Houcine dans `data/processed/` après fusion du nettoyage. Le socle fournit les fonctions graphiques communes. L’analyse de Nassim peut avancer en parallèle.

Créer ou adapter `src/apprentissage.py`, `notebooks/03_machine_learning.ipynb`, `reports/ml/`, `models/nuitee.joblib`, `models/meta.json`, `tests/test_ml.py` et cette fiche. Transmettre ensemble le modèle et ses métadonnées à Anass. Envoyer les scores de validation et de test à Houcine pour les diapositives.

## Travail et validation

1. Vérifier l’absence d’hôte commun, y compris les 89 hôtes présents sur plusieurs territoires. Conserver 34 326 annonces pour le développement et 22 746 pour le test.
2. Comparer les 13 variantes sur les mêmes plis. Distinguer les deux régressions du professeur des variables disponibles à la première publication. Documenter les coefficients et l’impact du logarithme.
3. Justifier le choix sans GPS. Un gain de 0,58 % en validation ne franchit pas le seuil opérationnel de 1 %. Ne pas sélectionner sur le test.
4. Vérifier la prédiction après rechargement du modèle et la concordance des 17 champs avec le formulaire. Expliquer les erreurs sur les prix élevés, la MAE de 123,47 €, la MedAE de 44,54 € et le R² de 0,173.

## Commandes PowerShell

```powershell
.\.venv\Scripts\python.exe lancer.py 03
.\.venv\Scripts\python.exe -m unittest discover -s tests -p test_ml.py -v
git add src/apprentissage.py notebooks/03_machine_learning.ipynb reports/ml models tests/test_ml.py docs/Baptiste.md
git diff --cached --stat
git commit -m "feat: comparer les modèles par hôte et exporter le pipeline retenu"
git push -u origin feature/ml
```

À l’oral, expliquer le gain de 2,68 % à découpage identique, la MAPE légèrement moins favorable, la différence entre les erreurs médianes et moyennes et les limites du bootstrap par hôte. L’importance par permutation mesure une dépendance du modèle à une information.
