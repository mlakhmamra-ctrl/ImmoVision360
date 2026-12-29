"""
=============================================================================
ImmoVision 360 — Script 05 : Transform
=============================================================================
Mission   : Nettoyer le fichier filtré et l'enrichir avec des scores IA.
            - Feature 1 : Standardization_Score (1, 0 ou -1)
            - Feature 2 : Neighborhood_Impact   (1, 0 ou -1)
            Produit : data/processed/transformed_elysee.csv
Phase     : 2 — ETL (Transform)
Note      : Scores simulés (1, 0, -1), sans analyse réelle des images/textes,
            conformément aux consignes du professeur.
=============================================================================
"""

import os
import random
import logging
import argparse
import pandas as pd

# ---------------------------------------------------------------------------
# 0. CONFIGURATION
# ---------------------------------------------------------------------------

BASE_DIR   = os.path.dirname(os.path.abspath(__file__))
CSV_INPUT  = os.path.join(BASE_DIR, "..", "data", "processed", "filtered_elysee.csv")
CSV_OUTPUT = os.path.join(BASE_DIR, "..", "data", "processed", "transformed_elysee.csv")
CSV_SCORES = os.path.join(BASE_DIR, "..", "data", "DataWarehouse", "postgres", "elysee_tabular.csv")
GRAINE     = 42

# ---------------------------------------------------------------------------
# 1. LOGGING
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  [%(levelname)s]  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 2. FONCTIONS DE NETTOYAGE
# ---------------------------------------------------------------------------

def nettoyer_prix(df):
    """Prix non disponible dans ce fichier — nettoyage ignoré."""
    log.info("Nettoyage prix ignoré — colonne non disponible.")
    return df


def nettoyer_nan(df):
    """Gestion des valeurs manquantes par stratégie métier."""

    # Imputation par médiane (notes)
    cols_mediane = [
        "review_scores_rating",
        "review_scores_communication",
        "review_scores_checkin",
    ]
    for col in cols_mediane:
        if col in df.columns:
            df[col] = df[col].fillna(df[col].median())

    # Imputation logique : 0 si pas encore de commentaires
    if "reviews_per_month" in df.columns:
        df["reviews_per_month"] = df["reviews_per_month"].fillna(0)

    # "Inconnu" et non "N/A" : pandas relit "N/A" comme une valeur manquante
    for col in ["host_response_time", "host_response_rate", "host_is_superhost"]:
        if col in df.columns:
            df[col] = df[col].fillna("Inconnu")

    log.info("Valeurs manquantes traitées.")
    return df


# ---------------------------------------------------------------------------
# 3. SCORES IA SIMULÉS
# ---------------------------------------------------------------------------
# Codage unique dans tout le projet :
#   Standardization_Score :  1 = industrialisé | 0 = personnel         | -1 = autre
#   Neighborhood_Impact   :  1 = hôtélisé      | 0 = voisinage naturel | -1 = neutre

def ajouter_scores(df):
    """
    Reprend les scores simulés du Data Warehouse (elysee_tabular.csv), afin que
    CSV, base, notebook et rapport donnent les mêmes chiffres. Une annonce absente
    de ce fichier reçoit un tirage aléatoire à graine fixe (reproductible).
    En production : appels à un modèle de vision et de texte.
    """
    scores = pd.read_csv(CSV_SCORES).set_index("id")
    rng = random.Random(GRAINE)
    for cible, source in [("Standardization_Score", "standardization_score"),
                          ("Neighborhood_Impact", "neighborhood_impact_score")]:
        connus = scores[source].to_dict()
        df[cible] = [connus[i] if i in connus else rng.choice([1, 0, -1]) for i in df["id"]]
    return df


# ---------------------------------------------------------------------------
# 4. PIPELINE PRINCIPALE
# ---------------------------------------------------------------------------

def transformer(overwrite=False):

    # -- Idempotence
    if not overwrite and os.path.exists(CSV_OUTPUT):
        log.info("Fichier déjà présent — skip (idempotence).")
        log.info("Utilisez --overwrite pour forcer la re-transformation.")
        return

    # -- Chargement
    log.info(f"Chargement : {CSV_INPUT}")
    df = pd.read_csv(CSV_INPUT, low_memory=False)
    log.info(f"Lignes chargées : {len(df)}")

    # -- Nettoyage
    log.info("--- Nettoyage en cours ---")
    df = nettoyer_prix(df)
    df = nettoyer_nan(df)
    log.info(f"Lignes après nettoyage : {len(df)}")

    # -- Enrichissement IA
    log.info("--- Enrichissement IA en cours (simulation 1/0/-1) ---")

    df = ajouter_scores(df)

    # -- Sauvegarde
    df.to_csv(CSV_OUTPUT, index=False, encoding="utf-8-sig")
    log.info(f"Fichier Silver enrichi produit : {CSV_OUTPUT}")

    # -- Rapport final
    log.info("=" * 60)
    log.info("RAPPORT TRANSFORM")
    log.info(f"  Lignes traitées       : {len(df)}")
    log.info(f"  Standardization_Score : {df['Standardization_Score'].value_counts().to_dict()}")
    log.info(f"  Neighborhood_Impact   : {df['Neighborhood_Impact'].value_counts().to_dict()}")
    log.info("=" * 60)


# ---------------------------------------------------------------------------
# 5. POINT D'ENTREE
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    transformer(overwrite=args.overwrite)
