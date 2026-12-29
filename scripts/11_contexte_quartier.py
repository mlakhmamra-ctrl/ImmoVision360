"""
ImmoVision 360 — Script 11 : population, logements, loyers et prix de vente.

Compare les 20 arrondissements pour savoir si ceux où Airbnb est le plus présent
évoluent différemment. Les sources publiques manquantes sont téléchargées dans
data/raw/open_data/ :
- INSEE, recensement 2023 (API Melodi) ;
- Ville de Paris, loyers de référence de l'encadrement ;
- Demandes de valeurs foncières (DVF), ventes de 2021 et de 2025.
"""
import glob
import os
from concurrent.futures import ThreadPoolExecutor

import matplotlib.pyplot as plt
import pandas as pd
import requests

from commun import BASE_DIR, GRAPHIQUES, LISTINGS_2025, PROCESSED, QUARTIER, enregistrer

OPEN_DATA = os.path.join(BASE_DIR, "data", "raw", "open_data")
ARRONDISSEMENTS = ["Louvre", "Bourse", "Temple", "Hôtel-de-Ville", "Panthéon", "Luxembourg",
                   "Palais-Bourbon", "Élysée", "Opéra", "Entrepôt", "Popincourt", "Reuilly",
                   "Gobelins", "Observatoire", "Vaugirard", "Passy", "Batignolles-Monceau",
                   "Buttes-Montmartre", "Buttes-Chaumont", "Ménilmontant"]
CODES = {75101 + i: nom for i, nom in enumerate(ARRONDISSEMENTS)}


URL_INSEE = "https://api.insee.fr/melodi/data/DS_RP_SERIE_HISTORIQUE?GEO=ARM-{code}&maxResult=1000"
URL_LOYERS = ("https://opendata.paris.fr/api/explore/v2.1/catalog/datasets/logement-encadrement-des-loyers"
              "/exports/csv?select=annee,piece,epoque,meuble_txt,ref,code_grand_quartier")
URL_DVF = "https://files.data.gouv.fr/geo-dvf/latest/csv/{annee}/communes/75/{code}.csv"


def telecharger():
    """Télécharge les sources absentes du disque."""
    os.makedirs(os.path.join(OPEN_DATA, "dvf"), exist_ok=True)
    fichiers = {os.path.join(OPEN_DATA, "loyers_reference.csv"): URL_LOYERS}
    for code in CODES:
        for annee in (2021, 2025):
            chemin = os.path.join(OPEN_DATA, "dvf", f"{annee}_{code}.csv")
            fichiers[chemin] = URL_DVF.format(annee=annee, code=code)

    def recuperer(element):
        chemin, url = element
        if not os.path.exists(chemin):
            reponse = requests.get(url, timeout=60)
            reponse.raise_for_status()
            with open(chemin, "wb") as f:
                f.write(reponse.content)

    with ThreadPoolExecutor(4) as pool:
        list(pool.map(recuperer, fichiers.items()))

    recensement = os.path.join(OPEN_DATA, "insee_recensement.csv")
    if not os.path.exists(recensement):
        def interroger(code):
            reponse = requests.get(URL_INSEE.format(code=code), timeout=60)
            reponse.raise_for_status()
            return [{"code": code, "annee": int(o["dimensions"]["TIME_PERIOD"]),
                     "mesure": o["dimensions"]["RP_MEASURE"], "categorie": o["dimensions"]["OCS"],
                     "valeur": o["measures"]["OBS_VALUE_NIVEAU"]["value"]}
                    for o in reponse.json()["observations"]]
        with ThreadPoolExecutor(4) as pool:
            lignes = [ligne for lot in pool.map(interroger, CODES) for ligne in lot]
        pd.DataFrame(lignes).to_csv(recensement, index=False)


def recensement(mesure, categorie, annee):
    d = pd.read_csv(os.path.join(OPEN_DATA, "insee_recensement.csv"))
    d = d[(d["mesure"] == mesure) & (d["categorie"] == categorie) & (d["annee"] == annee)]
    return d.set_index(d["code"].map(CODES))["valeur"]


def prix_vente():
    """Prix médian au m² des ventes d'un seul appartement, par année."""
    morceaux = []
    for chemin in glob.glob(os.path.join(OPEN_DATA, "dvf", "*.csv")):
        d = pd.read_csv(chemin, low_memory=False,
                        usecols=["id_mutation", "nature_mutation", "valeur_fonciere", "code_commune",
                                 "type_local", "surface_reelle_bati"])
        d["annee"] = int(os.path.basename(chemin)[:4])
        morceaux.append(d[d["nature_mutation"] == "Vente"])
    d = pd.concat(morceaux)
    d["appartement"] = d["type_local"] == "Appartement"
    d["autre"] = d["type_local"].isin(["Maison", "Local industriel. commercial ou assimilé"])
    ventes = d.groupby(["annee", "code_commune", "id_mutation"]).agg(
        prix=("valeur_fonciere", "first"), appartements=("appartement", "sum"),
        autres=("autre", "sum"), surface=("surface_reelle_bati", "sum")).reset_index()
    ventes = ventes[(ventes["appartements"] == 1) & (ventes["autres"] == 0) & (ventes["surface"] >= 9)]
    ventes["m2"] = ventes["prix"] / ventes["surface"]
    ventes = ventes[ventes["m2"].between(2000, 40000)]  # écarte ventes symboliques et erreurs
    table = ventes.pivot_table(index="code_commune", columns="annee", values="m2", aggfunc="median")
    return table.rename(index=CODES)


def loyers():
    """Loyer de référence moyen (€/m²), même poids pour chaque type de logement."""
    d = pd.read_csv(os.path.join(OPEN_DATA, "loyers_reference.csv"), sep=";", encoding="utf-8-sig")
    d["code"] = 75100 + d["code_grand_quartier"] // 100 % 100
    return d.pivot_table(index="code", columns="annee", values="ref").rename(index=CODES)


def main():
    telecharger()
    pop = {an: recensement("POP", "_T", an) for an in (2017, 2023)}
    total = {an: recensement("DWELLINGS", "_T", an) for an in (2017, 2023)}
    secondaires = {an: recensement("DWELLINGS", "DW_SEC_DW_OCC", an) / total[an] for an in (2017, 2023)}
    vacants = recensement("DWELLINGS", "DW_VAC", 2023) / total[2023]
    vente, loyer = prix_vente(), loyers()
    airbnb = pd.read_csv(LISTINGS_2025, usecols=["neighbourhood_cleansed", "room_type"])
    entiers = airbnb[airbnb["room_type"] == "Entire home/apt"]["neighbourhood_cleansed"].value_counts()

    t = pd.DataFrame(index=ARRONDISSEMENTS)
    t["airbnb_pour_100_logements"] = entiers / total[2023] * 100
    t["population_2017"], t["population_2023"] = pop[2017], pop[2023]
    t["evolution_population"] = pop[2023] / pop[2017] - 1
    t["part_residences_secondaires_2023"] = secondaires[2023]
    t["evolution_residences_secondaires"] = secondaires[2023] - secondaires[2017]
    t["part_vacants_2023"] = vacants
    t["loyer_2019"], t["loyer_2025"] = loyer[2019], loyer[2025]
    t["evolution_loyer"] = loyer[2025] / loyer[2019] - 1
    t["vente_m2_2021"], t["vente_m2_2025"] = vente[2021], vente[2025]
    t["evolution_vente"] = vente[2025] / vente[2021] - 1
    assert t.notna().all().all()
    t.round(4).to_csv(os.path.join(PROCESSED, "contexte_quartiers.csv"),
                      index_label="quartier", lineterminator="\n")

    mesures = ["airbnb_pour_100_logements", "evolution_population", "part_residences_secondaires_2023",
               "evolution_residences_secondaires", "part_vacants_2023", "evolution_loyer", "evolution_vente"]
    liens = t[mesures].corr(method="spearman")["airbnb_pour_100_logements"].drop("airbnb_pour_100_logements")
    enregistrer("contexte", {
        "elysee": t.loc[QUARTIER].to_dict(), "mediane": t.median().to_dict(),
        "rang": t[mesures].rank(ascending=False).loc[QUARTIER].to_dict(),
        "correlation_avec_airbnb": liens.to_dict()})

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
    for ax, colonne, titre in [
            (axes[0], "evolution_population", "Évolution de la population, 2017-2023 (%)"),
            (axes[1], "part_residences_secondaires_2023", "Résidences secondaires, 2023 (% des logements)")]:
        couleurs = ["#C62828" if q == QUARTIER else "#78909C" for q in t.index]
        ax.scatter(t["airbnb_pour_100_logements"], t[colonne] * 100, c=couleurs, s=55)
        x, y = t.loc[QUARTIER, ["airbnb_pour_100_logements", colonne]]
        ax.annotate(QUARTIER, (x, y * 100), xytext=(7, 7), textcoords="offset points",
                    color="#C62828", fontweight="bold")
        ax.set_title(titre, fontweight="bold")
        ax.set_xlabel("Logements entiers sur Airbnb pour 100 logements")
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("Présence d'Airbnb et logement dans les 20 arrondissements")
    fig.tight_layout()
    fig.savefig(os.path.join(GRAPHIQUES, "12_contexte_quartiers.png"), dpi=150)


if __name__ == "__main__":
    main()
