"""
ImmoVision 360 — Script 09 : H2, accueil humain ou automatisé.

Deux mesures indépendantes :
- équipements déclarés dans l'annonce : arrivée autonome ou accueil par l'hôte ;
- commentaires des voyageurs mentionnant un accueil en personne, par année.
"""
import json
import os

import matplotlib.pyplot as plt
import pandas as pd

from commun import (GRAPHIQUES, GROUPES, LISTINGS_2025, LISTINGS_2026, PROCESSED, QUARTIER,
                    REVIEWS_2026, ecart_bootstrap, enregistrer, groupe_hote)

SORTIE = os.path.join(PROCESSED, "scores_accueil.csv")
AUTONOME = {"Self check-in", "Lockbox", "Smart lock", "Keypad"}
HUMAIN = "Host greets you"
# Anglais, français et espagnol : les autres langues ne sont pas détectées
ACCUEIL = (r"\bmet (?:us|me)\b|greeted (?:us|me)|welcomed (?:us|me)"
           r"|(?:nous|m)['’ ]?a(?:vons)? (?:été )?(?:très bien )?accueilli"
           r"|accueil (?:chaleureux|sympathique)|warm welcome|showed (?:us|me) around"
           r"|nos recibi|nos esperaba")


# Avant 2017, moins de 150 annonces du quartier ont des commentaires
PREMIERE_ANNEE = 2017


def classer(amenities):
    """1 = arrivée autonome | 0 = accueil par l'hôte | -1 = non précisé."""
    equipements = set(json.loads(amenities))
    if equipements & AUTONOME:
        return 1
    return 0 if HUMAIN in equipements else -1


def charger(chemin):
    colonnes = ["id", "host_id", "neighbourhood_cleansed", "room_type", "amenities",
                "calculated_host_listings_count"]
    df = pd.read_csv(chemin, usecols=colonnes)
    df = df[df["neighbourhood_cleansed"] == QUARTIER].copy()
    df["accueil"] = df["amenities"].map(classer)
    df["autonome"] = (df["accueil"] == 1).astype(int)
    df["groupe"] = groupe_hote(df["calculated_host_listings_count"])
    return df


def main():
    a, b = charger(LISTINGS_2025), charger(LISTINGS_2026)
    a[["id", "accueil"]].to_csv(SORTIE, index=False, lineterminator="\n")
    parts = a.groupby("groupe", observed=False)["autonome"].mean()

    avis = pd.read_csv(REVIEWS_2026, usecols=["listing_id", "date", "comments"])
    avis = avis[avis["listing_id"].isin(b["id"])].dropna(subset=["comments"])
    avis["annee"] = avis["date"].str[:4].astype(int)
    avis = avis[avis["annee"] >= PREMIERE_ANNEE].copy()
    avis["accueil"] = avis["comments"].str.lower().str.contains(ACCUEIL)
    # Un commentaire long mentionne plus souvent l'accueil, et les commentaires
    # raccourcissent : on compare les années à répartition de longueurs égale.
    avis["longueur"] = pd.cut(avis["comments"].str.len(), [0, 100, 300, 600, float("inf")])
    poids = avis["longueur"].value_counts(normalize=True)
    par_an = avis.pivot_table(index="annee", columns="longueur", values="accueil", observed=False)
    par_an = (par_an * poids).sum(axis=1)

    enregistrer("accueil", {
        "part_autonome_2025": a["autonome"].mean(), "part_autonome_2026": b["autonome"].mean(),
        "part_humain_2025": (a["accueil"] == 0).mean(), "part_non_precise_2025": (a["accueil"] == -1).mean(),
        "par_groupe": parts.to_dict(), "ecart": ecart_bootstrap(a, "autonome"),
        "ecart_logements_entiers": ecart_bootstrap(a[a["room_type"] == "Entire home/apt"], "autonome"),
        "avis_analyses": len(avis),
        "mention_accueil_par_an": {str(k): v for k, v in par_an.items()},
    })

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    barres = axes[0].bar(GROUPES, parts[GROUPES] * 100, color=["#90CAF9", "#42A5F5", "#1565C0"])
    axes[0].bar_label(barres, fmt="%.0f %%", padding=3, fontweight="bold")
    axes[0].set_title("L'arrivée autonome est surtout proposée\npar les hôtes de plusieurs biens", fontweight="bold")
    axes[0].set_xlabel("Annonces de l'hôte dans Paris")
    axes[0].set_ylabel("% d'annonces avec arrivée autonome")
    axes[1].plot(par_an.index, par_an * 100, marker="o", color="#C62828")
    axes[1].set_title("Les voyageurs mentionnent moins souvent\nun accueil en personne", fontweight="bold")
    axes[1].set_xlabel("Année du commentaire")
    axes[1].set_ylabel("% de commentaires (à longueur égale)")
    axes[1].set_ylim(0)
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(GRAPHIQUES, "10_accueil.png"), dpi=150)


if __name__ == "__main__":
    main()
