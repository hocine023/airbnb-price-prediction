# De l’annonce à l’estimation

## Organisation du dépôt

Le prix affiché en euros par nuit est la cible. Une ligne correspond à une annonce pour la période de collecte. Le projet relie une préparation commune à deux usages. Le tableau de bord décrit les annonces observées et le modèle estime le prix d’un logement sans historique.

```mermaid
flowchart TD
    A["Quatre exports détaillés"] --> B["01 · Contrôles et préparation"]
    B --> C["Table locale des annonces"]
    B --> D["Bilan des exclusions"]
    C --> E["02 · Analyse descriptive"]
    D --> E
    C --> F["03 · Validation par hôte"]
    E --> G["Statistiques du marché"]
    F --> H["Modèle et métadonnées"]
    G --> I["Service FastAPI"]
    H --> I
    I --> J["Estimation et résultats"]
    I --> K["Marché interactif"]
```

| Chemin | Fonction | Responsable |
|---|---|---|
| `sources.json`, `src/collecte.py`, `notebooks/01_…` | Manifeste, lecture, contrôles et recodage | Houcine |
| `src/visuels.py`, `notebooks/02_…` | Tableaux, figures, export JSON | Nassim |
| `src/apprentissage.py`, `notebooks/03_…` | Partitions, pipelines, choix et contrôle du modèle | Baptiste |
| `src/graphiques.py` | Mise en page commune aux deux derniers notebooks | Anass pour le socle initial |
| `reports/data`, `reports/eda`, `reports/ml` | Bilans, résultats et figures de chaque étape | Chaque auteur dans son dossier |
| `models` | Modèle retenu et catalogue du formulaire | Baptiste |
| `backend`, `frontend` | Routes, validation, service et écrans | Anass |
| `tests` | Contrôles par domaine et parcours web | Chaque auteur dans son fichier |
| `docs`, `slides` | Documentation, captures et supports de présentation | Selon les [fiches](GITHUB.md) |

Les notebooks orchestrent les calculs et exposent le raisonnement. Les modules regroupent les fonctions réutilisables et testables. Le script `lancer.py` lance une application ou exécute les fichiers Jupyter dans des processus distincts. Il ne contient pas de deuxième implémentation du traitement. Une modification de modèle ne demande aucune compilation du frontend.

## Collecte et contrat de nettoyage

Les données proviennent des exports détaillés [Inside Airbnb](https://insideairbnb.com/get-the-data/) fournis avec le projet. Un nouvel export du site peut décrire une autre date ou un autre schéma. Les empreintes SHA-256, dates exactes et effectifs attendus sont conservés dans [nettoyage.csv](../reports/data/nettoyage.csv).

| Territoire | Nom dans `data/raw` | Repère de vérification | Collecte en septembre 2026 | Lignes | Retenues |
|---|---|---|---|---:|---:|
| Lyon | `listings.csv` | 3e Arrondissement | 19 | 9 201 | 4 606 |
| Paris | `listings (2).csv.gz` | Popincourt | 17 au 24 | 77 149 | 37 056 |
| Bordeaux Métropole | `listings(1).csv` | Centre ville (Bordeaux) | 19 | 12 063 | 7 246 |
| Pays basque | `listings(2).csv` | Biarritz | 19 et 20 | 11 785 | 8 164 |

Chaque export contient 90 colonnes. Les 22 champs lus sont définis dans `src/collecte.py`. Les identifiants sont lus comme du texte pour éviter les arrondis. Un fichier manquant, une colonne requise absente, un secteur témoin introuvable, un identifiant manquant ou une annonce partagée entre deux territoires arrête le traitement. Pour changer le nom d’un fichier, modifier le manifeste. Pour changer de collecte, vérifier d’abord les unités et le schéma, puis revoir les tests de référence et les bornes du formulaire.

1. Trier par date et conserver la dernière version de chaque couple territoire et identifiant. Le lot fourni ne contient aucun doublon.
2. Lire le format monétaire avec point décimal et virgule de milliers. Le symbole seul ne certifie pas la devise. Le devis JSON doit indiquer EUR et une tarification non mensuelle. Vérifier la concordance avec le montant de nuit du devis.
3. Attribuer un seul motif d’exclusion par ligne, dans l’ordre du contrôle. Les 45 512 prix absents ou invalides, les 534 devis sans confirmation EUR et les 7 080 tarifs mensuels ou non vérifiables expliquent les 53 126 exclusions. Le filtre de capacité n’écarte aucune autre ligne.
4. Compléter les salles de bains par leur description lorsque la valeur numérique manque. Les demi-bains valent 0,5. Les valeurs impossibles des champs descriptifs restent manquantes. Les huit équipements proviennent de la liste déclarée dans `amenities`. Une liste vide signifie zéro mention. Une liste illisible reste inconnue.
5. Conserver les extrêmes dont l’invalidité n’est pas établie. Décrire les valeurs au-delà de Q3 + 1,5 × (Q3 − Q1) dans chaque territoire. Les bornes utilisées pour le diagnostic du test sont recalculées sur l’apprentissage.

### Table locale

`data/processed/annonces.csv.gz` est un CSV UTF-8 compressé en gzip, séparé par des virgules, sans index. Il contient 57 072 lignes et 27 colonnes. Les champs absents restent vides. Les valeurs numériques utilisent un point décimal.

| Champs | Signification et usage |
|---|---|
| `price` | Cible positive en euros par nuit. Jamais utilisée dans les entrées de l’application. |
| `zone`, `quartier` | Territoire configuré et secteur issu de `neighbourhood_cleansed`. Selon la source, il s’agit d’un arrondissement, d’un quartier ou d’une commune. |
| `room_type`, `famille` | Type de location en français et famille de propriété dérivée de `property_type`. L’export brut conserve 86 libellés différents dans la population retenue. |
| `accommodates`, `bedrooms`, `beds`, `bathrooms`, `minimum_nights` | Personnes, chambres, lits, salles de bains et minimum de séjour en nuits. |
| `wifi`, `cuisine`, `ascenseur`, `climatisation`, `parking`, `piscine`, `balcon`, `travail` | Huit indicateurs 0 ou 1. Le stationnement est gratuit sur place, le balcon inclut une terrasse et le poste de travail est dédié. L’absence de mention ne prouve pas l’absence physique. |
| `groupe` | Code d’hôte factorisé à l’échelle des quatre exports. Réservé à la séparation et au bootstrap. Le code est propre à ce lot et ne permet pas de suivre les hôtes entre plusieurs collectes. |
| `last_scraped`, `latitude`, `longitude`, `property_type` | Date, coordonnées pour la carte et l’essai de clustering, libellé original de propriété. |
| `review_scores_rating`, `reviews_per_month` | Note sur cinq et avis mensuels pour les graphiques et la régression multiple du cours. |
| `dispo`, `availability_365` | Disponibilité déclarée et jours disponibles sur 365. Un jour bloqué ne prouve pas une réservation. |

Les identifiants directs, profils, noms, URL et devis sont écartés. La table reste pseudonymisée et géolocalisée. La conserver hors des commits et la partager uniquement dans l’espace de travail restreint du groupe. Les libellés accentués manquants de certains secteurs bordelais sont corrigés à l’affichage. Les clés des échanges restent celles du fichier.

## Modèle et évaluation

Le découpage commun `GroupShuffleSplit` utilise la graine 173 et réserve 40 % des hôtes. Il évite que les annonces d’une même personne apparaissent des deux côtés, y compris pour les 89 hôtes présents sur plusieurs marchés.

| Échantillon | Hôtes | Annonces | Utilisation |
|---|---:|---:|---|
| Développement | 24 136 | 34 326 | Choix et entraînement final |
| Test | 16 092 | 22 746 | Évaluation figée et diagnostics |
| Ensemble | 40 228 | 57 072 | Analyse descriptive et comparaison de marché |

La moyenne des MAE des trois plis `GroupKFold` sert au choix. Les médianes numériques, modalités fréquentes, minimums, maximums, catégories et éventuels centres géographiques sont appris dans chaque pli. Les régressions simple et multiple du sujet sont ajustées dans les quatre territoires. Les coefficients sont reconvertis en unités d’origine. La multiple avec avis sert exclusivement à la comparaison pédagogique.

Parmi les 13 variantes, le modèle global sans historique minimise la MAE de validation des candidats compatibles avec le formulaire. Le boosting à 31 feuilles atteint 110,64 €, celui à 15 feuilles 110,66 € et quatre modèles locaux 111,67 €. L’écart de deux centimes entre les deux premiers reste faible au regard des écarts entre plis. La MAE d’entraînement de 99,48 € laisse apparaître un écart de généralisation de 11,16 €.

KMeans ajoute une catégorie parmi douze groupes appris par territoire, après projection locale des coordonnées en kilomètres. Sa MAE de 110,00 € représente un gain de 0,58 %. Le seuil de 1 % choisi par l’équipe pour envisager la collecte de coordonnées n’est pas atteint. Le formulaire conserve le secteur. Il n’existe aucune optimisation supplémentaire sur le test. La recherche reste volontairement limitée à une grille courte afin de pouvoir refaire les calculs dans la journée.

Le modèle livré associe `SimpleImputer`, `MinMaxScaler` et `OrdinalEncoder` à `HistGradientBoostingRegressor`. Les quatre codes catégoriels sont traités comme des catégories. La cible passe par `log1p`, puis `expm1` rétablit les euros. Le boosting utilise 160 itérations, un taux de 0,07, au plus 31 feuilles, 20 observations par feuille au minimum, une pénalité L2 de 1 et la graine 42. Aucune séparation aléatoire interne pour arrêt anticipé ne vient couper les groupes.

| Territoire | Annonces de test | MAE | MedAE | RMSE | R² | MAPE |
|---|---:|---:|---:|---:|---:|---:|
| Bordeaux Métropole | 2 891 | 42,01 € | 22,02 € | 87,10 € | 0,625 | 26,16 % |
| Lyon | 1 780 | 43,32 € | 24,11 € | 78,29 € | 0,474 | 28,18 % |
| Paris | 14 767 | 160,79 € | 58,45 € | 757,62 € | 0,145 | 32,89 % |
| Pays basque | 3 308 | 71,20 € | 33,13 € | 245,33 € | 0,349 | 29,51 % |

À Paris, 1 305 prix du test dépassent la borne haute établie sur l’entraînement. La MAE de ce groupe atteint 1 020,91 €, contre 77,41 € pour les autres annonces de Paris. L’évaluation conserve toutes les lignes. Le gain moyen sur la méthode V1 réentraînée est de 3,40 €. Un bootstrap apparié de 1 000 tirages d’hôtes fournit un intervalle percentile à 95 % de 2,31 à 4,61 € pour ce gain, conditionnellement au modèle ajusté.

Les trois permutations par variable et par territoire quantifient l’augmentation moyenne de MAE quand une information est brouillée. Elles décrivent une sensibilité globale. Elles ne chiffrent pas le prix d’ajout d’un équipement. Le jeu entier a déjà servi à la description et à l’étude initiale. Un relevé ultérieur indépendant sera nécessaire pour évaluer la dérive temporelle, la saison et les décisions prises à partir de ces résultats.

## Contrats de publication et API

- Le notebook 02 calcule `reports/eda/marche.json` directement sur les données retenues. Il conserve les combinaisons de territoire, secteur et type à partir de dix annonces. Les groupes de capacité de six personnes et plus sont réunis. Chaque sélection contient effectif, moyenne, quartiles et dix classes de prix. Les groupes de filtres se recouvrent. Seules les lignes par territoire seul peuvent être additionnées pour retrouver les 57 072 annonces.
- Le notebook 03 exporte `models/nuitee.joblib` et `models/meta.json` ensemble. Le premier contient le pipeline testé. Le second fournit les 17 champs ordonnés, les modalités connues à l’entraînement, les erreurs locales, les importances et l’empreinte SHA-256. L’application compare les schémas et l’empreinte au démarrage. N’utiliser que des fichiers Joblib de provenance maîtrisée.
- Le navigateur reçoit des agrégats et des estimations. Les quantiles de marché utilisent les annonces observées et n’entrent jamais dans les variables du modèle. La comparaison porte d’abord sur le secteur et le type. Si moins de 30 annonces sont disponibles, le service élargit la référence au territoire et au type, puis au territoire entier. La réponse indique le périmètre et signale le repli.

| Requête | Contrat |
|---|---|
| `GET /api/health` | État, version du modèle et période des agrégats. |
| `GET /api/zones` | Territoires et listes de secteurs, types de location et familles possibles. |
| `GET /api/market` | Catalogue agrégé. Avec `zone` et éventuellement `quartier` et `room_type`, une seule sélection. Erreur 404 si elle est absente ou sous le seuil. |
| `POST /api/predict` | [Objet JSON de référence](exemple.json). Réponse en euros, repère territorial, MedAE, avertissement et importance globale. Erreur 422 pour saisie invalide, 503 si le calcul ne renvoie pas de prix exploitable. |
| `GET /docs` et `GET /openapi.json` | Documentation interactive et schéma lisible par machine. Swagger peut nécessiter Internet pour ses ressources visuelles. |

Les 17 champs sont requis. Les catégories doivent appartenir au catalogue du territoire. Le formulaire accepte 1 à 16 voyageurs, 0 à 33 chambres, 0 à 32 lits, 0 à 42 salles de bains par demi-unité et 1 à 30 nuits minimum. Les équipements sont des booléens JSON. Les champs supplémentaires, notamment la note ou l’identifiant d’un hôte, sont refusés. Une combinaison rare peut rester peu fiable, même si les champs pris isolément sont valides.

La démonstration utilise un serveur local unique et des fichiers statiques. Une exposition publique demanderait un hébergement adapté, des limites d’usage, des journaux expurgés et un suivi des erreurs par période. Aucun service externe de prédiction n’est nécessaire.


