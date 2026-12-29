# ImmoVision 360 — Airbnb et gentrification dans le quartier de l'Élysée (Paris)

Projet académique de data science : un pipeline complet, des données brutes au rapport,
pour étudier l'effet des locations Airbnb sur le quartier de l'Élysée.
Données : [Inside Airbnb](https://insideairbnb.com/), relevés de septembre 2025 et 2026.

## Résultats

| Hypothèse | Réponse | Mesure principale |
|---|---|---|
| **H1 — Standardisation visuelle** | Oui, surtout chez les gros hôtes | Intérieurs standardisés : 74 % chez les hôtes de 10 biens ou plus, 36 % chez ceux d'un seul bien |
| **H2 — Recul du lien social** | Indices convergents | Arrivée autonome : 47 % contre 20 % |
| **H3 — Concentration de l'offre** | Oui, mais stable | 5 % des hôtes détiennent 30,9 % des annonces en 2025, 29,5 % en 2026 |

L'Élysée est le 2ᵉ quartier le plus concentré de Paris sur 20 en 2025, et le plus cher en 2026
(349 € la nuit en médiane).

**Et la gentrification ?** Les données ne montrent pas d'évolution propre à l'Élysée : sa population
baisse de 4,1 % entre 2017 et 2023 (médiane des arrondissements : 4,6 %) et ses loyers de référence
augmentent de 9,5 % entre 2019 et 2025 (médiane : 9,9 %). En revanche, 23 % de ses logements sont des
résidences secondaires, deux fois la médiane.

Le détail est dans le [rapport final](rapport_final_Mairie.pdf).

![Standardisation selon la taille de l'hôte](data/processed/visualisations/09_standardisation_photos.png)
![Concentration par quartier](data/processed/visualisations/11_comparaison_quartiers.png)
![Contexte des arrondissements](data/processed/visualisations/12_contexte_quartiers.png)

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
| | `EDA.ipynb` | Analyse univariée, croisements, scores simulés et mesurés |
| 4. Hypothèses | `08_analyse_photos.py` | H1 : `scores_photos.csv` |
| | `09_analyse_accueil.py` | H2 : `scores_accueil.csv` |
| | `10_comparaison_evolution.py` | H3 et prix : `comparaison_quartiers.csv` |
| | `11_contexte_quartier.py` | Population, logements, loyers, ventes : `contexte_quartiers.csv` |
| 5. Rapport | `12_rapport.py` | `rapport_final_Mairie.pdf` |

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

Les fichiers de `data/processed/` sont fournis : sans les données brutes, vous pouvez lancer
les scripts 05 à 08 et 12. Les autres demandent les fichiers
[Inside Airbnb](https://insideairbnb.com/get-the-data/) de Paris :

- `listings.csv` et `reviews.csv` (septembre 2025) dans `data/raw/tabular/` ;
- `listings.csv.gz` et `reviews.csv.gz` (16 septembre 2026) dans `data/raw/tabular/2026-09-16/`,
  sans les ouvrir dans Excel.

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

# Phase 4 — Hypothèses (l'une après l'autre : elles écrivent dans resultats.json)
python scripts/08_analyse_photos.py
python scripts/09_analyse_accueil.py
python scripts/10_comparaison_evolution.py
python scripts/11_contexte_quartier.py     # télécharge ses sources

# Phase 5 — Rapport
python scripts/12_rapport.py

# Tests
python -m pytest tests
```

Les scripts 02, 04 et 05 ne refont pas un fichier existant ; ajoutez `--overwrite` pour forcer.
La table `elysee_tabular` du notebook se charge avec les commandes de
`data/DataWarehouse/sql/postgres/CMD.txt`. Sans PostgreSQL, le notebook lit le CSV.

## Méthode et limites

- **H1** : les photos sont résumées par CLIP, puis classées par une régression logistique entraînée
  sur 180 photos. Précision de 78 % sur 180 photos de test (intervalle à 95 % : 71 à 83 % ; 50 % en
  répondant toujours la classe majoritaire). Les 360 annotations ont été faites par une IA, sans connaître la taille de
  l'hôte : elles sont dans `annotations_photos.csv` et **restent à vérifier par un humain**,
  avec `python scripts/verifier_photos.py`.
- **H2** : 46 % des annonces ne précisent pas le mode d'arrivée. Les commentaires ne couvrent que les
  annonces encore en ligne en 2026. Les années sont comparées à longueur de commentaire égale.
- **Contexte** : comparaison de 20 arrondissements seulement ; les corrélations ne prouvent aucune cause.
- **Prix** : absents en 2025, présents pour 1 857 annonces sur 2 604 en 2026.
- **Intervalles de confiance** : calculés en rééchantillonnant les hôtes, pas les annonces.
- **Scores simulés** : `Standardization_Score` et `Neighborhood_Impact` (scripts 05 à 07, blocs A à C du
  notebook) viennent de la première version du projet. Ils illustrent le pipeline et ne servent pas au rapport.

## Documentation

[Data Lake](README_DATALAKE.md) · [Extract](README_EXTRACT.md) · [Transform](README_TRANSFORM.md) ·
[Load](README_LOAD.md) · [Data profiling](README_DATAPROFILING.md) · [Feuille de route](feuille_de_route.md)

## Aperçu PostgreSQL

Captures d'une version antérieure : les scores et les valeurs manquantes ont changé depuis.

![Identifiants et disponibilité](image.png)
![Notes et avis](image-1.png)
![Scores simulés](image-2.png)

## Sources et licences

Inside Airbnb (Creative Commons CC BY 4.0), INSEE (recensement 2023), Ville de Paris (loyers de
référence) et DVF (ventes immobilières). Usage académique, non commercial.
