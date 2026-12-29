"""Chemins et fonctions partagés par les scripts d'analyse 08 à 11."""
import json
import os

import numpy as np
import pandas as pd

BASE_DIR    = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
PROCESSED   = os.path.join(BASE_DIR, "data", "processed")
GRAPHIQUES  = os.path.join(PROCESSED, "visualisations")
CSV_SILVER  = os.path.join(PROCESSED, "transformed_elysee.csv")
RESULTATS   = os.path.join(PROCESSED, "resultats.json")
LISTINGS_2025 = os.path.join(BASE_DIR, "data", "raw", "tabular", "listings.csv")
DOSSIER_2026  = os.path.join(BASE_DIR, "data", "raw", "tabular", "2026-09-16")
LISTINGS_2026 = os.path.join(DOSSIER_2026, "listings.csv.gz")
REVIEWS_2026  = os.path.join(DOSSIER_2026, "reviews.csv.gz")

QUARTIER = "Élysée"
GROUPES  = ["1 bien", "2 à 9 biens", "10 biens ou plus"]


def groupe_hote(nb_annonces_paris):
    """Taille de l'hôte, d'après son nombre d'annonces dans tout Paris."""
    return pd.cut(nb_annonces_paris, [0, 1, 9, np.inf], labels=GROUPES)


def part_top5(host_ids):
    """Part des annonces détenue par les 5 % d'hôtes les plus gros."""
    par_hote = host_ids.value_counts()
    return par_hote.head(max(1, int(len(par_hote) * 0.05))).sum() / len(host_ids)


def ecart_bootstrap(df, colonne, tirages=2000, graine=42):
    """
    Écart (10 biens ou plus) - (1 bien) avec intervalle à 95 %.
    On rééchantillonne les HÔTES, car les annonces d'un même hôte se ressemblent.
    """
    rng = np.random.default_rng(graine)
    moyennes = []
    for groupe in (GROUPES[2], GROUPES[0]):
        h = df[df["groupe"] == groupe].groupby("host_id")[colonne].agg(["sum", "count"]).to_numpy(float)
        tirage = h[rng.integers(0, len(h), (tirages, len(h)))].sum(axis=1)
        moyennes.append((h[:, 0].sum() / h[:, 1].sum(), tirage[:, 0] / tirage[:, 1]))
    (gros, t_gros), (petit, t_petit) = moyennes
    bas, haut = np.percentile(t_gros - t_petit, [2.5, 97.5])
    return {"ecart": gros - petit, "bas": bas, "haut": haut}


def enregistrer(section, valeurs):
    """Met à jour une section de resultats.json, lu par 11_rapport.py."""
    resultats = {}
    if os.path.exists(RESULTATS):
        with open(RESULTATS, encoding="utf-8") as f:
            resultats = json.load(f)
    resultats[section] = valeurs
    with open(RESULTATS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(resultats, f, ensure_ascii=False, indent=2, sort_keys=True, default=float)
        f.write("\n")
    print(json.dumps({section: valeurs}, ensure_ascii=False, indent=1, default=float))
