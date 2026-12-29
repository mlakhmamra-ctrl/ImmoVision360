# ImmoVision 360 — Airbnb et gentrification dans le quartier de l'Élysée (Paris)

Projet académique de data science : un pipeline complet, des données brutes au rapport,
pour étudier l'effet des locations Airbnb sur le quartier de l'Élysée.
Données : [Inside Airbnb](https://insideairbnb.com/), relevé de septembre 2025.

## Résultats

| Hypothèse | Statut | Résultat |
|---|---|---|
| **H1 — Standardisation visuelle** | Non testée | Scores simulés, aucune conclusion possible |
| **H2 — Déshumanisation du lien social** | Non testée | Scores simulés, aucune conclusion possible |
| **H3 — Concentration de l'offre** | Testée | 5 % des hôtes (80 sur 1 619) détiennent 30,9 % des 2 625 annonces |

Le plus gros hôte a 80 annonces dans le quartier et 816 dans tout Paris.
Le détail est dans le [rapport final](rapport_final_Mairie.pdf).

![Top 20 des hôtes](data/processed/visualisations/06_top20_hotes.png)

## Pipeline

| Phase | Script | Produit |
|---|---|---|
| 1. Data Lake | `01_ingestion_images.py` | `data/raw/images/<ID>.jpg` |
| | `02_ingestion_textes.py` | `data/raw/texts/<ID>.txt` |
| | `03_sanity_check.py` | Audit de complétude |
| 2. ETL | `04_extract.py` | `filtered_elysee.csv` (20 colonnes sur 79) |
| | `05_transform.py` | `transformed_elysee.csv` (22 colonnes) |
| | `06_load.py` | Table PostgreSQL `elysee_listings_silver` |
| 3. Analyse | `07_eda_visualisation.py` | 8 graphiques |
| | `EDA.ipynb` | Analyse univariée et croisements |
| 4. Rapport | `08_rapport.py` | `rapport_final_Mairie.pdf` |

## Installation

Prérequis : Python 3.10+ et PostgreSQL 14+.

```bash
python -m venv .venv
.venv\Scripts\activate          # Linux/macOS : source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # Linux/macOS : cp .env.example .env
```

Renseignez ensuite vos identifiants PostgreSQL dans `.env`, puis créez la base :

```bash
psql -U postgres -c "CREATE DATABASE immovision_db"
```

## Exécution

Les CSV de `data/processed/` sont fournis : sans les données brutes, commencez à l'étape 05.
Pour la phase 1 et l'étape 04, placez `listings.csv` et `reviews.csv` dans `data/raw/tabular/`.

```bash
# Phase 1 — Data Lake
python scripts/01_ingestion_images.py
python scripts/02_ingestion_textes.py
python scripts/03_sanity_check.py

# Phase 2 — ETL
python scripts/04_extract.py
python scripts/05_transform.py
python scripts/06_load.py

# Phase 3 — Analyse
python scripts/07_eda_visualisation.py
jupyter notebook scripts/EDA.ipynb

# Phase 4 — Rapport
python scripts/08_rapport.py

# Tests
python -m pytest tests
```

Les scripts 02, 04 et 05 ne refont pas un fichier existant ; ajoutez `--overwrite` pour forcer.
La table `elysee_tabular` du notebook se charge avec les commandes de
`data/DataWarehouse/sql/postgres/CMD.txt`. Sans PostgreSQL, le notebook lit le CSV.

## Limites

- **Scores IA simulés** : aucune photo ni aucun commentaire n'a été analysé.
- **Commentaires incomplets** : `reviews.csv` a été tronqué par Excel. Il couvre 309 des
  1 965 annonces du quartier qui ont des avis (15,7 %).
- **Prix absents** du fichier source.
- **Images** : 2 497 sur 2 625 (95,1 %), les autres n'ayant pas pu être téléchargées.
- Une seule date et une seule plateforme : aucun effet causal ne peut être établi.

## Documentation

[Data Lake](README_DATALAKE.md) · [Extract](README_EXTRACT.md) · [Transform](README_TRANSFORM.md) ·
[Load](README_LOAD.md) · [Data profiling](README_DATAPROFILING.md) · [Feuille de route](feuille_de_route.md)

## Aperçu PostgreSQL

Captures d'une version antérieure : les scores et les valeurs manquantes ont changé depuis.

![Identifiants et disponibilité](image.png)
![Notes et avis](image-1.png)
![Scores simulés](image-2.png)

## Licence des données

Inside Airbnb, Creative Commons CC BY 4.0. Usage académique, non commercial.
