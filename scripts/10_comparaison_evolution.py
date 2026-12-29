"""
ImmoVision 360 — Script 10 : l'Élysée face aux autres quartiers, évolution et prix.
Relevés Inside Airbnb de septembre 2025 et de septembre 2026.
"""
import os

import matplotlib.pyplot as plt
import pandas as pd

from commun import (GRAPHIQUES, GROUPES, LISTINGS_2025, LISTINGS_2026, PROCESSED, QUARTIER,
                    enregistrer, groupe_hote, part_top5)

COLONNES = ["id", "host_id", "neighbourhood_cleansed", "room_type", "accommodates",
            "price", "calculated_host_listings_count"]


def par_quartier(df):
    return df.groupby("neighbourhood_cleansed").agg(
        annonces=("id", "size"), hotes=("host_id", "nunique"),
        part_top5=("host_id", part_top5), prix_median=("price", "median"))


def main():
    a = pd.read_csv(LISTINGS_2025, usecols=COLONNES)
    b = pd.read_csv(LISTINGS_2026, usecols=COLONNES)
    # Le relevé affiche « $ », mais ses devis détaillés sont en euros
    b["price"] = pd.to_numeric(b["price"].str.replace(r"[$,]", "", regex=True))
    qa, qb = par_quartier(a), par_quartier(b)
    qa.drop(columns="prix_median").add_suffix("_2025").join(qb.add_suffix("_2026")).round(4).to_csv(
        os.path.join(PROCESSED, "comparaison_quartiers.csv"), lineterminator="\n")

    ea = a[a["neighbourhood_cleansed"] == QUARTIER].copy()
    eb = b[b["neighbourhood_cleansed"] == QUARTIER].copy()
    ea["groupe"] = groupe_hote(ea["calculated_host_listings_count"])
    eb["groupe"] = groupe_hote(eb["calculated_host_listings_count"])
    ea["presente_2026"] = ea["id"].isin(b["id"])
    # À taille comparable : logements entiers pour 2 à 4 voyageurs
    prix = eb[eb["price"].notna() & (eb["room_type"] == "Entire home/apt") & eb["accommodates"].between(2, 4)]
    prix_groupe = prix.groupby("groupe", observed=False)["price"].agg(["median", "size"])

    enregistrer("comparaison", {
        "quartiers": len(qa),
        "top5_2025": qa.loc[QUARTIER, "part_top5"], "top5_2026": qb.loc[QUARTIER, "part_top5"],
        "top5_mediane_quartiers_2025": qa["part_top5"].median(),
        "rang_top5_2025": qa["part_top5"].rank(ascending=False)[QUARTIER],
        "rang_top5_2026": qb["part_top5"].rank(ascending=False)[QUARTIER],
        "annonces_2025": len(ea), "annonces_2026": len(eb),
        "hotes_2025": ea["host_id"].nunique(), "hotes_2026": eb["host_id"].nunique(),
        "nouvelles_2026": (~eb["id"].isin(a["id"])).sum(),
        "part_encore_presente": ea["presente_2026"].mean(),
        "encore_presente_par_groupe": ea.groupby("groupe", observed=False)["presente_2026"].mean().to_dict(),
        "part_gros_hotes_2025": (ea["groupe"] == GROUPES[2]).mean(),
        "part_gros_hotes_2026": (eb["groupe"] == GROUPES[2]).mean(),
        "prix_disponibles": eb["price"].notna().sum(),
        "prix_median": eb["price"].median(), "prix_median_paris": b["price"].median(),
        "rang_prix": qb["prix_median"].rank(ascending=False)[QUARTIER],
        "prix_comparable_par_groupe": prix_groupe["median"].to_dict(),
        "prix_comparable_effectifs": prix_groupe["size"].to_dict(),
    })

    tri = qa["part_top5"].sort_values() * 100
    fig, ax = plt.subplots(figsize=(9, 7))
    barres = ax.barh(tri.index, tri, color=["#C62828" if q == QUARTIER else "#B0BEC5" for q in tri.index])
    ax.bar_label(barres, fmt="%.0f %%", padding=3)
    ax.set_title("L'offre de l'Élysée est parmi les plus concentrées de Paris", fontweight="bold")
    ax.set_xlabel("Part des annonces détenue par les 5 % plus gros hôtes (septembre 2025)")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(GRAPHIQUES, "11_comparaison_quartiers.png"), dpi=150)


if __name__ == "__main__":
    main()
