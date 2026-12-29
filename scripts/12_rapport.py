"""
ImmoVision 360 — Script 12 : génère rapport_final_Mairie.pdf.
Tous les chiffres viennent de transformed_elysee.csv et de resultats.json (scripts 08 à 11).
"""
import json
import os

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

BASE_DIR   = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CSV_SILVER = os.path.join(BASE_DIR, "data", "processed", "transformed_elysee.csv")
GRAPHIQUES = os.path.join(BASE_DIR, "data", "processed", "visualisations")
RESULTATS  = os.path.join(BASE_DIR, "data", "processed", "resultats.json")
PDF        = os.path.join(BASE_DIR, "rapport_final_Mairie.pdf")

BLEU = colors.HexColor("#1A237E")
_s = getSampleStyleSheet()
TITRE  = ParagraphStyle("t", parent=_s["Title"], textColor=BLEU, fontSize=22, leading=28)
SOUS   = ParagraphStyle("s", parent=_s["Normal"], alignment=1, fontSize=13, spaceAfter=18)
H1     = ParagraphStyle("h1", parent=_s["Heading1"], textColor=BLEU, fontSize=15)
H2     = ParagraphStyle("h2", parent=_s["Heading2"], fontSize=12)
TEXTE  = ParagraphStyle("p", parent=_s["Normal"], fontSize=10, leading=14, spaceAfter=6)


def nb(n):
    return f"{int(n):,}".replace(",", " ")


def pct(x):
    return f"{x * 100:.1f} %".replace(".", ",")


def tableau(lignes, largeurs=(11 * cm, 5 * cm), entete=True):
    style = [("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
             ("FONTSIZE", (0, 0), (-1, -1), 9),
             ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]
    if entete:
        style += [("BACKGROUND", (0, 0), (-1, 0), BLEU),
                  ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                  ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold")]
    return Table(lignes, colWidths=largeurs, style=TableStyle(style), spaceAfter=10)


def indicateurs(df):
    par_hote = df.groupby("host_id")["id"].count().sort_values(ascending=False)
    local = df["host_id"].map(par_hote)
    top5 = max(1, int(len(par_hote) * 0.05))
    return {
        "total": len(df), "hotes": len(par_hote), "top5": top5,
        "part_top5": par_hote.head(top5).sum() / len(df),
        "max_quartier": par_hote.iloc[0],
        "max_paris": df["calculated_host_listings_count"].max(),
        "dix_quartier": (local >= 10).mean(),
        "dix_paris": (df["calculated_host_listings_count"] >= 10).mean(),
        "entiers": (df["room_type"] == "Entire home/apt").mean(),
        "dispo": df["availability_365"].mean(),
    }


def points(e):
    """Écart en points, avec son intervalle de confiance à 95 %."""
    return (f"{e['ecart'] * 100:.0f} points d'écart "
            f"(intervalle à 95 % : {e['bas'] * 100:.0f} à {e['haut'] * 100:.0f})")


def decimal(x):
    return f"{x:.2f}".replace(".", ",")


def euros(x):
    return f"{nb(round(x))} €"


def figure(nom, largeur, ratio):
    return Image(os.path.join(GRAPHIQUES, nom), width=largeur * cm, height=largeur * ratio * cm)


def main():
    k = indicateurs(pd.read_csv(CSV_SILVER))
    with open(RESULTATS, encoding="utf-8") as f:
        r = json.load(f)
    ph, ac, co, cx = r["photos"], r["accueil"], r["comparaison"], r["contexte"]
    ely, med, lien = cx["elysee"], cx["mediane"], cx["correlation_avec_airbnb"]
    humain = ph["verification_humaine"]
    verification = ("une vérification humaine reste à faire." if humain is None else
                    f"une personne en a vérifié {humain['photos']} et donne la même réponse dans "
                    f"{pct(humain['accord_annotations'])} des cas.")
    un, moyen, gros = "1 bien", "2 à 9 biens", "10 biens ou plus"
    mentions = ac["mention_accueil_par_an"]
    P = lambda t, s=TEXTE: Paragraph(t, s)

    contenu = [
        P("RAPPORT D'ANALYSE", TITRE),
        P("ImmoVision 360 — Airbnb dans le quartier de l'Élysée", SOUS),
        P("L'essentiel", H1),
        P(f"<b>Les gros hôtes proposent une offre plus proche de l'hôtellerie.</b> Chez les hôtes de 10 biens "
          f"ou plus, {pct(ph['par_groupe'][gros])} des intérieurs sont standardisés, contre "
          f"{pct(ph['par_groupe'][un])} chez les hôtes d'un seul bien. L'arrivée autonome y est aussi plus "
          f"fréquente : {pct(ac['par_groupe'][gros])} contre {pct(ac['par_groupe'][un])}."),
        P(f"<b>L'offre est concentrée, mais ne l'est pas davantage qu'il y a un an.</b> Les 5 % plus gros hôtes "
          f"détiennent {pct(co['top5_2025'])} des annonces en 2025 et {pct(co['top5_2026'])} en 2026."),
        P(f"<b>Le quartier n'évolue pas plus vite que le reste de Paris.</b> Sa population a baissé de "
          f"{pct(-ely['evolution_population'])} entre 2017 et 2023, contre {pct(-med['evolution_population'])} pour "
          "l'arrondissement médian. Ces données ne montrent donc pas de gentrification propre à l'Élysée."),
        tableau([["Hypothèse", "Réponse"],
                 ["H1 — Des logements standardisés ?", "Oui, surtout chez les gros hôtes"],
                 ["H2 — Un lien social qui recule ?", "Indices convergents, preuve partielle"],
                 ["H3 — Une offre concentrée ?", "Oui, mais stable sur un an"]], (8 * cm, 8 * cm)),
        P("Données : Inside Airbnb (CC BY 4.0), relevés de septembre 2025 "
          f"({nb(co['annonces_2025'])} annonces) et de septembre 2026 ({nb(co['annonces_2026'])}). "
          "« Gros hôte » désigne un hôte ayant 10 annonces ou plus dans tout Paris."),
        KeepTogether([
            P("1. H1 — Des intérieurs plus standardisés chez les gros hôtes", H1),
            P(f"{nb(ph['photos'])} photos principales ont été classées par un modèle de vision, dont "
              f"{nb(ph['interieurs'])} montrent un intérieur. Entre gros hôtes et hôtes d'un seul bien : "
              f"{points(ph['ecart'])}. L'écart reste de {ph['ecart_logements_entiers']['ecart'] * 100:.0f} points "
              "en ne comparant que des logements entiers."),
            figure("09_standardisation_photos.png", 12.5, 5 / 9),
            P(f"<b>Fiabilité :</b> le modèle donne la bonne classe pour {pct(ph['precision_test'])} des "
              f"{ph['photos_test']} photos de test (intervalle à 95 % : "
              f"{ph['precision_test_intervalle'][0] * 100:.0f} à {ph['precision_test_intervalle'][1] * 100:.0f} %). Les photos de référence ont été annotées par une IA, sans "
              f"connaître la taille de l'hôte ; {verification}"),
        ]),
        KeepTogether([
            P("2. H2 — L'accueil est plus souvent automatisé chez les gros hôtes", H1),
            P(f"{pct(ac['part_autonome_2025'])} des annonces proposent une arrivée autonome en 2025 et "
              f"{pct(ac['part_autonome_2026'])} en 2026. Entre gros hôtes et hôtes d'un seul bien : "
              f"{points(ac['ecart'])}."),
            P(f"Dans {nb(ac['avis_analyses'])} commentaires, la mention d'un accueil en personne passe de "
              f"{pct(mentions['2017'])} en 2017 à {pct(mentions['2026'])} en 2026, à longueur de commentaire égale."),
            figure("10_accueil.png", 16, 5 / 13),
            P(f"<b>Fiabilité :</b> {pct(ac['part_non_precise_2025'])} des annonces ne précisent pas le mode "
              "d'arrivée. Les commentaires ne couvrent que les annonces encore en ligne en 2026, et la recherche "
              "de mots-clés porte sur l'anglais, le français et l'espagnol."),
        ]),
        KeepTogether([
            P("3. Prix : le quartier est cher, pas particulièrement les gros hôtes", H1),
            P(f"En 2026, le prix médian affiché est de {euros(co['prix_median'])} par nuit, contre "
              f"{euros(co['prix_median_paris'])} dans l'ensemble de Paris : le plus élevé des {co['quartiers']} "
              "quartiers. Pour un logement entier de 2 à 4 voyageurs, les prix sont proches selon la taille de l'hôte."),
            tableau([["Hôte (annonces dans Paris)", "Prix médian par nuit", "Annonces"]] +
                    [[g, euros(co["prix_comparable_par_groupe"][g]), nb(co["prix_comparable_effectifs"][g])]
                     for g in (un, moyen, gros)], (7 * cm, 5 * cm, 4 * cm)),
            P(f"Prix disponible pour {nb(co['prix_disponibles'])} des {nb(co['annonces_2026'])} annonces. "
              "Il manque pour 2025 : l'évolution des prix ne peut pas être calculée."),
        ]),
        KeepTogether([
            P("4. H3 — Une offre parmi les plus concentrées de Paris", H1),
            P(f"L'Élysée est au {co['rang_top5_2025']:.0f}e rang des {co['quartiers']} quartiers en 2025 et au "
              f"{co['rang_top5_2026']:.0f}e en 2026. La médiane des quartiers était de "
              f"{pct(co['top5_mediane_quartiers_2025'])} en 2025."),
            figure("11_comparaison_quartiers.png", 12, 7 / 9),
            tableau([["Indicateur (Élysée)", "2025", "2026"],
                     ["Annonces", nb(co["annonces_2025"]), nb(co["annonces_2026"])],
                     ["Hôtes", nb(co["hotes_2025"]), nb(co["hotes_2026"])],
                     ["Part des 5 % plus gros hôtes", pct(co["top5_2025"]), pct(co["top5_2026"])],
                     ["Part des annonces de gros hôtes", pct(co["part_gros_hotes_2025"]), pct(co["part_gros_hotes_2026"])]],
                    (9 * cm, 3.5 * cm, 3.5 * cm)),
            P(f"Le plus gros hôte de 2025 a {k['max_quartier']} annonces dans le quartier et {k['max_paris']} dans "
              f"tout Paris. Le renouvellement est rapide : {pct(1 - co['part_encore_presente'])} des annonces de "
              "2025 ont disparu du relevé de 2026."),
        ]),
        KeepTogether([
            P("5. Contexte : population, logements et prix", H1),
            tableau([["Indicateur", "Élysée", "Médiane des 20"],
                     ["Logements entiers sur Airbnb pour 100 logements",
                      f"{ely['airbnb_pour_100_logements']:.1f}".replace(".", ","),
                      f"{med['airbnb_pour_100_logements']:.1f}".replace(".", ",")]] +
                    [[nom, pct(ely[c]), pct(med[c])] for nom, c in [
                        ("Population, 2017-2023", "evolution_population"),
                        ("Résidences secondaires, 2023", "part_residences_secondaires_2023"),
                        ("Logements vacants, 2023", "part_vacants_2023"),
                        ("Loyers de référence, 2019-2025", "evolution_loyer"),
                        ("Prix de vente au m², 2021-2025", "evolution_vente")]],
                    (9 * cm, 3.5 * cm, 3.5 * cm)),
            figure("12_contexte_quartiers.png", 15.5, 5.5 / 13),
            P(f"Dans les arrondissements où Airbnb est le plus présent, les résidences secondaires sont plus "
              f"nombreuses (corrélation de {decimal(lien['part_residences_secondaires_2023'])}) et la population baisse "
              f"un peu plus ({decimal(lien['evolution_population'])}). Le lien avec la hausse des loyers est faible "
              f"({decimal(lien['evolution_loyer'])}). Avec 20 arrondissements, ces liens restent fragiles et ne disent "
              "pas ce qui cause quoi."),
            P("Sources : INSEE (recensement), Ville de Paris (loyers de référence de l'encadrement), DVF (ventes)."),
        ]),
        KeepTogether([
            P("6. Limites et suites", H1),
            P("• Ces écarts sont des corrélations : ils ne montrent pas que la gestion multi-biens cause la standardisation."),
            P("• Un hôte peut être une conciergerie : gérer une annonce ne signifie pas posséder le bien."),
            P("• Seules les annonces Airbnb sont étudiées, à deux dates."),
            P("• Les loyers de référence encadrent le marché : ils ne mesurent pas tous les loyers réellement payés."),
            P("• Pour conclure sur la gentrification, il faudrait suivre les revenus et les métiers des habitants, "
              "à l'échelle des rues et sur une plus longue période."),
        ]),
    ]
    SimpleDocTemplate(PDF, pagesize=A4, title="ImmoVision 360 — Rapport d'analyse",
                      topMargin=2 * cm, bottomMargin=2 * cm,
                      leftMargin=2.3 * cm, rightMargin=2.3 * cm).build(contenu)
    print(f"Rapport généré : {os.path.normpath(PDF)}")


if __name__ == "__main__":
    main()
