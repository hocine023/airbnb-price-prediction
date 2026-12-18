# Lot EDA — Nassim

Analyse descriptive du notebook [02_eda.ipynb](../notebooks/02_eda.ipynb) : 13 figures et 413 sélections de marché dans [`reports/eda/`](../reports/eda/). Le module [src/visuels.py](../src/visuels.py) regroupe les fonctions testées dans [tests/test_eda.py](../tests/test_eda.py).

## Préparation des diapositives 6 à 8

Les trois diapositives présentent l'analyse descriptive. Les figures sont celles de `reports/eda/` ; les chiffres sont ceux des sorties du notebook (57 072 annonces, collecte du 17 au 24 septembre 2026).

### Diapositive 6 — « Le prix affiché est très dispersé, surtout à Paris »

- **Figures** : `distribution_prix.png` et `dispersion_prix.png` (2×2 par territoire), éventuellement `descriptif.csv` en tableau.
- **Chiffres à citer** : médiane globale 195,50 € (moyenne 303,16 €) ; médianes par territoire — Bordeaux Métropole 111,68 €, Lyon 115,70 €, Pays basque 141,69 €, Paris 241,25 € ; 4 684 annonces au-dessus de la borne haute interquartile, conservées ; à Paris la moyenne 369,23 € dépasse largement la médiane à cause de quelques annonces à plus de 10 000 €.
- **Phrase d'oral** : « L'échelle logarithmique est nécessaire pour lire la masse des annonces : la distribution est étalée vers la droite dans les quatre territoires. Les extrêmes ne sont pas retirés, ils sont repérés. »

### Diapositive 7 — « La capacité explique le mieux le prix affiché »

- **Figures** : `prix_capacite.png` en pleine page, `prix_chambres.png` / `prix_lits.png` / `prix_bains.png` en vignettes, `equipements.png` pour les atouts rares.
- **Chiffres à citer** : médiane par capacité — 1 voyageur 77 €, 2 voyageurs 143,67 €, 4 voyageurs 225 €, 6+ 414 € ; Wi-Fi déclaré pour 94,2 % des annonces, cuisine 90,9 %, parking gratuit 19,4 %, piscine 5,8 % ; 84,9 % de logements entiers.
- **Exemple à l'oral** : à Popincourt (Paris), 2 706 logements entiers ont une médiane de 221 € ; pour deux voyageurs seulement, 1 157 annonces atteignent 171,33 € — la capacité change la référence de marché.
- **Phrase d'oral** : « Chambres, lits et salles de bains font monter le prix, mais la capacité d'accueil est le levier le plus régulier. »

### Diapositive 8 — « Un catalogue de 413 sélections alimente le tableau de bord »

- **Figures** : `carte_prix.png` et `types_logement.png` (ou `disponibilite.png`, `notes.png`), plus un extrait de `marche.json`.
- **Chiffres à citer** : 413 sélections — 4 territoires, 16 territoire × type, 149 territoire × secteur, 244 territoire × secteur × type — dès 10 annonces ; chaque sélection contient effectif, moyenne, quartiles, 10 classes de prix et le détail par capacité (6+ réunis) ; seules les 4 sélections par territoire seul sont additives (elles redonnent 57 072 annonces) ; 98,9 % des annonces déclarent une disponibilité, 87,3 % une note.
- **Phrase d'oral** : « Ce catalogue agrégé est lu par l'API pour situer une estimation dans son secteur : les quantiles de marché servent de repère, ils n'entrent jamais dans les variables du modèle. »
