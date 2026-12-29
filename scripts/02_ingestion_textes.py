

import argparse
import csv
import io
import os
import re
import logging
import pandas as pd

# ══════════════════════════════════════════════════════════════
# 1. CONFIGURATION
# ══════════════════════════════════════════════════════════════

BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
CSV_REVIEWS  = os.path.join(BASE_DIR, "data", "raw", "tabular", "reviews.csv")
CSV_LISTINGS = os.path.join(BASE_DIR, "data", "raw", "tabular", "listings.csv")
OUTPUT_DIR   = os.path.join(BASE_DIR, "data", "raw", "texts")
LOG_FILE     = os.path.join(BASE_DIR, "data", "raw", "ingestion_textes.log")

QUARTIER_CIBLE = "Élysée"

# Début d'un avis : listing_id,id,date,reviewer_id,
DEBUT_AVIS = re.compile(r"\d+,\d+,\d{4}-\d{2}-\d{2},\d+,")
LIMITE_EXCEL = 1_048_576

# ══════════════════════════════════════════════════════════════
# 2. LOGGER
# ══════════════════════════════════════════════════════════════

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(LOG_FILE, encoding="utf-8")
    ]
)
log = logging.getLogger(__name__)

# ══════════════════════════════════════════════════════════════
# 3. FONCTIONS
# ══════════════════════════════════════════════════════════════

def nettoyer_texte(texte):
    """Nettoyage léger du texte."""
    if not isinstance(texte, str):
        return ""
    texte = re.sub(r"<[^>]+>", " ", texte)
    texte = re.sub(r"\s+", " ", texte).strip()
    return texte


def charger_ids_elysee(csv_listings, quartier):
    """Retourne les IDs des annonces du quartier cible."""
    log.info(f"Lecture de listings.csv pour filtrer le quartier '{quartier}'...")

    try:
        df = pd.read_csv(csv_listings, low_memory=False)
    except FileNotFoundError:
        log.error(f"Fichier introuvable : {csv_listings}")
        raise

    # Trouver la colonne quartier
    col_quartier = None
    for candidate in ["neighbourhood_cleansed", "neighbourhood"]:
        if candidate in df.columns:
            col_quartier = candidate
            break

    if col_quartier is None:
        raise ValueError("Colonne quartier introuvable dans listings.csv")

    df_filtre = df[df[col_quartier].str.contains(quartier, case=False, na=False)]
    ids = set(df_filtre["id"].astype(str).str.strip().tolist())
    log.info(f"  {len(ids)} annonces trouvées dans '{quartier}'")
    return ids


def lignes_reparees(flux):
    """
    Rend les lignes d'origine d'un reviews.csv standard ou réenregistré par Excel.

    Excel (séparateur ';') a mis chaque ligne dans une seule cellule : guillemets
    doublés et suite de ';' en fin de ligne. On annule cette transformation.
    """
    entete = flux.readline().rstrip("\r\n")
    if not entete.endswith(";"):
        for ligne in flux:
            yield ligne.rstrip("\r\n")
        return

    log.warning("  reviews.csv a été réenregistré par Excel : réparation des lignes.")
    nb_lignes = 1
    for cellules in csv.reader(flux, delimiter=";"):
        nb_lignes += 1
        yield from ";".join(cellules).rstrip(";").splitlines()
    if nb_lignes >= LIMITE_EXCEL:
        log.warning("  Fichier TRONQUÉ à la limite d'Excel (1 048 576 lignes) :")
        log.warning("  retélécharge reviews.csv.gz sur Inside Airbnb pour avoir tous les avis.")


def decoder(bloc):
    """Extrait le commentaire d'un avis (liste de lignes CSV)."""
    champs = next(csv.reader(io.StringIO("\n".join(bloc), newline="")))
    return ",".join(champs[5:])


def lire_avis(lignes):
    """Produit (listing_id, lignes de l'avis) ; un avis peut couvrir plusieurs lignes."""
    bloc = []
    for ligne in lignes:
        if DEBUT_AVIS.match(ligne):
            if bloc:
                yield bloc[0].split(",", 1)[0], bloc
            bloc = [ligne]
        elif bloc:
            bloc.append(ligne)
    if bloc:
        yield bloc[0].split(",", 1)[0], bloc


def charger_reviews(csv_reviews, ids_cibles):
    """
    Lit reviews.csv et retourne un dictionnaire
    { listing_id : [commentaire1, commentaire2, ...] }
    """
    log.info("Lecture de reviews.csv...")
    groupes = {}
    total = retenus = 0

    try:
        with open(csv_reviews, encoding="utf-8-sig", errors="replace", newline="") as f:
            for listing_id, bloc in lire_avis(lignes_reparees(f)):
                total += 1
                if listing_id not in ids_cibles:
                    continue
                commentaire = nettoyer_texte(decoder(bloc))
                if commentaire:
                    retenus += 1
                    groupes.setdefault(listing_id, []).append(commentaire)
    except FileNotFoundError:
        log.error(f"Fichier introuvable : {csv_reviews}")
        raise

    log.info(f"  Total commentaires dans le CSV : {total}")
    log.info(f"  Commentaires pour l'Élysée : {retenus}")
    log.info(f"  Annonces avec commentaires : {len(groupes)}")
    return groupes


def ecrire_fichier_texte(listing_id, commentaires, output_dir, overwrite):
    """Crée le fichier <ID>.txt avec tous les commentaires."""
    dest_path = os.path.join(output_dir, f"{listing_id}.txt")

    # IDEMPOTENCE
    if os.path.exists(dest_path) and not overwrite:
        return "skip"

    try:
        with open(dest_path, "w", encoding="utf-8") as f:
            f.write(f"Commentaires pour l'annonce {listing_id}:\n")
            f.write("=" * 50 + "\n\n")
            for i, commentaire in enumerate(commentaires, 1):
                f.write(f"• Avis {i} :\n{commentaire}\n\n")
        return "succes"
    except Exception as e:
        log.warning(f"  Erreur pour l'ID {listing_id} : {e}")
        return "erreur"


# ══════════════════════════════════════════════════════════════
# 4. PROGRAMME PRINCIPAL
# ══════════════════════════════════════════════════════════════

def main(overwrite=False):
    log.info("=" * 60)
    log.info("  ImmoVision 360 — Ingestion des textes (Phase 1)")
    log.info(f"  Quartier cible : {QUARTIER_CIBLE}")
    log.info(f"  Mode overwrite : {overwrite}")
    log.info("=" * 60)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    ids_elysee = charger_ids_elysee(CSV_LISTINGS, QUARTIER_CIBLE)
    groupes = charger_reviews(CSV_REVIEWS, ids_elysee)

    if not groupes:
        log.error("Aucun commentaire à traiter. Arrêt du script.")
        return

    nb_succes  = 0
    nb_skips   = 0
    nb_erreurs = 0
    total      = len(groupes)

    log.info(f"\nCréation de {total} fichiers texte...\n")

    for i, (listing_id, commentaires) in enumerate(groupes.items(), 1):
        log.info(f"  [{i}/{total}] ID {listing_id} — {len(commentaires)} commentaire(s)")

        resultat = ecrire_fichier_texte(listing_id, commentaires, OUTPUT_DIR, overwrite)

        if resultat == "succes":
            nb_succes += 1
        elif resultat == "skip":
            nb_skips += 1
            log.info(f"    Skip (déjà présent)")
        else:
            nb_erreurs += 1

    # RAPPORT FINAL
    taux = round((nb_succes + nb_skips) / total * 100, 1) if total > 0 else 0

    log.info("\n" + "=" * 60)
    log.info("  RAPPORT D'AUDIT — Ingestion Textes")
    log.info("=" * 60)
    log.info(f"  Total annonces avec commentaires : {total}")
    log.info(f"  Fichiers créés                   : {nb_succes}")
    log.info(f"  Fichiers déjà présents (skip)    : {nb_skips}")
    log.info(f"  Erreurs                          : {nb_erreurs}")
    log.info(f"  Taux de complétion               : {taux} %")
    log.info(f"\n  Log sauvegardé dans : {os.path.relpath(LOG_FILE, BASE_DIR)}")
    log.info("=" * 60)
    log.info("  Script terminé. Prochaine étape : 03_sanity_check.py")
    log.info("=" * 60)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--overwrite", action="store_true",
                        help="Réécrit les fichiers texte déjà présents.")
    main(overwrite=parser.parse_args().overwrite)
