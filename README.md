# Nuitée · Estimer le prix d’une nuit sur Airbnb

Quel prix afficher pour un logement qui n’a encore reçu aucun avis ? Nuitée estime un tarif par nuit en euros et le situe parmi les annonces du secteur. Le service couvre Paris, Lyon, Bordeaux Métropole et le Pays basque. Les données décrivent les prix affichés entre le 17 et le 24 septembre 2026.

[Présentation PDF](slides/Nuitee_V2.pdf) · [PowerPoint avec notes](slides/Nuitee_V2.pptx) · [Audit de départ](docs/AUDIT.md) · [Architecture et données](docs/ARCHITECTURE.md) · [Soutenance](docs/SOUTENANCE.md)

![Accueil de Nuitée avec accès à l’estimation et aux médianes de marché](docs/captures/accueil.png)

## Lancer l’application dans VS Code sous Windows

Installer Python 3.12 en 64 bits avec le lanceur Python. Extraire l’archive, ouvrir dans VS Code le dossier qui contient `lancer.py`, puis choisir Terminal → Nouveau terminal. Dans PowerShell, exécuter la commande suivante.

```powershell
.\demarrer.cmd
```

Ce fichier crée un environnement virtuel au premier lancement, installe les dépendances et démarre FastAPI. Une connexion Internet est nécessaire pour installer les paquets. Garder le terminal ouvert et accéder à [Nuitée](http://127.0.0.1:8000). Appuyer sur Ctrl+C pour arrêter le serveur. Le frontend, le modèle et les agrégats sont fournis. Le site et les prédictions fonctionnent localement, sans Node.js, sans clé et sans nouvelle phase d’apprentissage.

Pour exécuter les étapes séparément, utiliser ces commandes à la place du lanceur.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe lancer.py web
```

Si la commande `py` est introuvable, vérifier `python --version`. Avec Python 3.12, remplacer `py -3.12` par `python`. Si le port est occupé, lancer `.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001` et ouvrir le port 8001. Le fichier HTML utilise l’API du serveur et doit être ouvert par cette adresse.

## Essayer une estimation

Ouvrir Estimation et garder l’appartement entier à Popincourt pour deux voyageurs. Les valeurs du [formulaire de référence](docs/exemple.json) donnent 176,75 € par nuit. Le secteur compte 2 706 logements entiers avec une médiane de 221 €. Parmi les 1 157 logements entiers prévus pour deux, elle atteint 171,33 €. La capacité change donc la référence la plus pertinente. Le minimum de deux nuits ne multiplie pas le tarif retourné.

| Formulaire | Résultat | Exploration du marché |
|---|---|---|
| ![Saisie](docs/captures/estimation.png) | ![Estimation](docs/captures/resultats.png) | ![Marché](docs/captures/marche.png) |

[Documentation Swagger](http://127.0.0.1:8000/docs) · [Santé](http://127.0.0.1:8000/api/health) · [Territoires et quartiers](http://127.0.0.1:8000/api/zones) · [Schéma OpenAPI](http://127.0.0.1:8000/openapi.json)

Dans un deuxième terminal PowerShell, le même exemple peut être envoyé à l’API.

```powershell
$corps = Get-Content .\docs\exemple.json -Raw -Encoding UTF8
$reponse = Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/api/predict" -ContentType "application/json; charset=utf-8" -Body $corps
$reponse | Select-Object prix, devise, perimetre, medae_zone
$reponse.reference
```

## Reproduire les analyses

Les trois notebooks contiennent déjà les tableaux, les interprétations et 19 figures. Ils se consultent directement sur GitHub ou dans VS Code. Pour les exécuter, installer les extensions Python et Jupyter, installer les dépendances du laboratoire et choisir `.venv\Scripts\python.exe` dans « Sélectionner le noyau ». Utiliser « Tout exécuter » dans l’ordre indiqué. Les sorties de chaque notebook sont enregistrées avec le fichier.

| Responsable | Travail | Sortie |
|---|---|---|
| [Houcine](docs/Houcine.md) | [01 · Nettoyage](notebooks/01_data_cleaning.ipynb) | Table locale et bilan des exclusions |
| [Nassim](docs/Nassim.md) | [02 · Analyse descriptive](notebooks/02_eda.ipynb) | 13 figures et 413 sélections de marché |
| [Baptiste](docs/Baptiste.md) | [03 · Apprentissage](notebooks/03_machine_learning.ipynb) | 13 candidats, comparaison, modèle et métadonnées |
| [Anass](docs/Anass.md) | [FastAPI](backend/) et [interface](frontend/) | Quatre vues, documentation et tests |

Les quatre fichiers Inside Airbnb détaillés restent en dehors de Git. La [liste des noms exacts et des colonnes](docs/ARCHITECTURE.md) permet de les replacer dans `data/raw/`. Le lancement complet réécrit les sorties, les statistiques et le modèle. Arrêter le serveur avant l’opération et le relancer ensuite.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lab.txt
.\.venv\Scripts\python.exe lancer.py build --raw ".\data\raw"
```

Pour une exécution partielle, remplacer `build` par `01`, `02` ou `03`. Si seule la table nettoyée est disponible, la placer, encore compressée, sous `data/processed/annonces.csv.gz`. Conserver les bilans `reports/data/` fournis. Les commandes suivantes reproduisent alors l’analyse et l’apprentissage sans les CSV bruts.

```powershell
New-Item -ItemType Directory -Force .\data\processed | Out-Null
Copy-Item "$HOME\Downloads\annonces.csv.gz" .\data\processed\
.\.venv\Scripts\python.exe lancer.py 02
.\.venv\Scripts\python.exe lancer.py 03
```

## Résultats sur des hôtes tenus à l’écart

Sur 110 198 annonces, 57 072 présentent un prix de nuit vérifiable. La validation croisée compare 13 candidats sur 34 326 annonces. Les chiffres ci-dessous portent sur les 22 746 autres annonces. La V1 a été réajustée sur le même découpage pour rendre la comparaison équitable.

| Modèle | MAE | MedAE | RMSE | R² | MAPE |
|---|---:|---:|---:|---:|---:|
| Régression simple | 163,47 € | 83,33 € | 645,45 € | 0,100 | 55,12 % |
| Multiple avec avis | 163,59 € | 84,69 € | 644,05 € | 0,103 | 55,93 % |
| Multiple sans avis | 162,93 € | 88,18 € | 635,91 € | 0,126 | 63,47 % |
| Méthode de la V1 | 126,87 € | 44,87 € | 631,06 € | 0,139 | 30,94 % |
| Boosting global sur le logarithme du prix | 123,47 € | 44,54 € | 618,74 € | 0,173 | 31,18 % |

La MAE baisse de 2,68 % par rapport à la méthode initiale. La MAPE augmente de 0,23 point avant arrondi. Le R² reste faible et l’erreur absolue dépasse 207,99 € dans environ un cas sur dix. L’outil donne un repère de départ. Le montant payé, le remplissage et l’effet d’une date future restent inconnus.

[Scores complets](reports/ml/test.csv) · [Validation](reports/ml/validation.csv) · [Coefficients](reports/ml/coefficients.csv) · [Documentation du modèle](docs/ARCHITECTURE.md#modèle-et-évaluation)

## Vérifier le projet

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

La suite contient 18 tests. Le contrôle des véritables hôtes requiert la table locale et est ignoré en son absence. Le test de navigation facultatif lance son propre serveur sur le port 8765, parcourt les quatre vues sur quatre largeurs et actualise les captures. Ne conserver les nouvelles captures dans Git qu’après relecture.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright==1.62.0
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe tests\navigateur.py
```

## Travail en équipe et remise

Suivre le [planning GitHub et les commandes PowerShell](docs/GITHUB.md). Chaque membre relit, adapte et vérifie son lot avant de l’envoyer depuis son compte. Après validation collective et contrôle de l’accès du professeur, un membre dépose dans Teams le lien vers la racine du dépôt.

Les données brutes et les observations individuelles sont exclues par `.gitignore`. Le dépôt contient les agrégats de marché, les sorties des notebooks et le modèle de démonstration. La photographie d’accueil est une illustration de synthèse indépendante des annonces. Les chiffres proviennent des quatre exports [Inside Airbnb](https://insideairbnb.com/get-the-data/) fournis au groupe.
