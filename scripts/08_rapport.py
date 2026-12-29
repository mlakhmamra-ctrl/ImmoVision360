"""
ImmoVision 360 — Script 08 : génère rapport_final_Mairie.pdf.
Tous les chiffres sont calculés depuis transformed_elysee.csv.
"""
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
PDF        = os.path.join(BASE_DIR, "rapport_final_Mairie.pdf")

BLEU = colors.HexColor("#1A237E")
_s = getSampleStyleSheet()
TITRE  = ParagraphStyle("t", parent=_s["Title"], textColor=BLEU, fontSize=22, leading=28)
SOUS   = ParagraphStyle("s", parent=_s["Normal"], alignment=1, fontSize=13, spaceAfter=18)
H1     = ParagraphStyle("h1", parent=_s["Heading1"], textColor=BLEU, fontSize=15)
H2     = ParagraphStyle("h2", parent=_s["Heading2"], fontSize=12)
TEXTE  = ParagraphStyle("p", parent=_s["Normal"], fontSize=10, leading=14, spaceAfter=6)
ALERTE = ParagraphStyle("a", parent=TEXTE, backColor=colors.HexColor("#FFF3E0"),
                        borderColor=colors.HexColor("#EF6C00"), borderWidth=1,
                        borderPadding=6, spaceBefore=8, spaceAfter=12)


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


def main():
    df = pd.read_csv(CSV_SILVER)
    k = indicateurs(df)
    P = lambda t, s=TEXTE: Paragraph(t, s)

    def repartition(col, libelles):
        lignes = [["Catégorie (score simulé)", "Annonces"]]
        for code, nom in libelles.items():
            n = (df[col] == code).sum()
            lignes.append([nom, f"{nb(n)} ({pct(n / len(df))})"])
        return tableau(lignes)

    contenu = [
        P("RAPPORT D'ANALYSE", TITRE),
        P("ImmoVision 360 — Gentrification du quartier de l'Élysée", SOUS),
        tableau([["Quartier analysé", "Élysée (Paris 8e)"],
                 ["Source", "Inside Airbnb, septembre 2025 (CC BY 4.0)"],
                 ["Annonces analysées", nb(k["total"])],
                 ["Date", "Avril 2026, corrigé en décembre 2026"]],
                (6 * cm, 10 * cm), entete=False),
        P("L'essentiel", H1),
        P(f"L'offre est concentrée : {k['top5']} hôtes, soit 5 % des {nb(k['hotes'])} hôtes du quartier, "
          f"détiennent {pct(k['part_top5'])} des annonces. {pct(k['entiers'])} des annonces portent sur "
          "un logement entier."),
        P("La standardisation des logements (H1) et la perte de lien social (H2) n'ont pas pu être "
          "testées : leurs scores sont simulés."),
        P("1. Contexte et questions", H1),
        P("La Mairie de Paris s'interroge sur l'effet des locations de courte durée sur la vie du quartier."),
        P("<b>H1 — Standardisation :</b> les logements deviennent-ils des produits visuellement uniformes ?"),
        P("<b>H2 — Déshumanisation :</b> le lien social recule-t-il au profit de processus automatisés ?"),
        P("<b>H3 — Concentration :</b> une poignée d'acteurs concentre-t-elle l'offre ?"),
        P("2. Résultat établi : la concentration de l'offre (H3)", H1),
        tableau([["Indicateur", "Valeur"],
                 ["Hôtes distincts dans le quartier", nb(k["hotes"])],
                 [f"Part des annonces détenue par les 5 % plus gros hôtes ({k['top5']})", pct(k["part_top5"])],
                 ["Plus gros hôte : annonces dans le quartier", nb(k["max_quartier"])],
                 ["Plus gros hôte : annonces dans tout Paris", nb(k["max_paris"])],
                 ["Annonces d'hôtes ayant 10 biens ou plus dans le quartier", pct(k["dix_quartier"])],
                 ["Annonces d'hôtes ayant 10 biens ou plus dans Paris", pct(k["dix_paris"])],
                 ["Disponibilité moyenne", f"{k['dispo']:.0f} jours/an"]]),
        Image(os.path.join(GRAPHIQUES, "06_top20_hotes.png"), width=11 * cm, height=11 * 6 / 11 * cm),
        KeepTogether([
            P("3. Hypothèses non testées : H1 et H2", H1),
            P("Les chiffres ci-dessous illustrent la chaîne de traitement. Ils proviennent de scores "
              "simulés, et non de l'analyse des photos ou des commentaires. <b>Ils ne doivent pas "
              "appuyer une décision.</b>", ALERTE),
            P("H1 — Standardisation visuelle", H2),
            repartition("Standardization_Score", {1: "Industrialisé", 0: "Personnel", -1: "Autre"}),
            P("H2 — Lien social", H2),
            repartition("Neighborhood_Impact", {1: "Hôtélisé", 0: "Voisinage naturel", -1: "Neutre"}),
        ]),
        KeepTogether([
            P("4. Limites", H1),
            P("• Les prix sont absents du fichier source : la hausse des prix n'a pas pu être étudiée."),
            P("• Les données couvrent Airbnb à une seule date, sans les autres plateformes ni l'évolution."),
            P("• Un jour « disponible » est un jour ouvert à la réservation, pas un jour loué."),
            P("• Un hôte peut être une conciergerie : gérer une annonce ne signifie pas posséder le bien."),
        ]),
        KeepTogether([
            P("5. Conclusion", H1),
            P("Une part notable de l'offre Airbnb de l'Élysée est gérée par un petit nombre d'hôtes. "
              "Ces données ne permettent pas de mesurer l'effet sur les loyers ni sur le départ des habitants."),
            P("Prochaines étapes : analyser réellement les photos et les commentaires, ajouter les prix, "
              "puis comparer plusieurs dates."),
        ]),
    ]
    SimpleDocTemplate(PDF, pagesize=A4, title="ImmoVision 360 — Rapport d'analyse",
                      leftMargin=2.3 * cm, rightMargin=2.3 * cm).build(contenu)
    print(f"Rapport généré : {os.path.normpath(PDF)}")
    print(k)


if __name__ == "__main__":
    main()
