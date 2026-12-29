"""
ImmoVision 360 — Script 08 : H1, standardisation visuelle mesurée sur les photos.

1. Chaque photo est résumée par un modèle de vision local (CLIP ViT-B/32).
2. Une régression logistique apprend 3 classes sur 180 photos annotées à l'aveugle
   par une IA, sans connaître la taille de l'hôte :
   1 = industrialisé | 0 = personnel | -1 = pas un intérieur.
3. Elle est évaluée sur 180 autres photos, jamais utilisées pour l'apprentissage.

Le résumé des photos est fourni ; --recalculer le refait depuis data/raw/images/
(nécessite requirements-ia.txt).
"""
import argparse
import glob
import os
import warnings

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from commun import (BASE_DIR, CSV_SILVER, GRAPHIQUES, GROUPES, PROCESSED,
                    ecart_bootstrap, enregistrer, groupe_hote)

EMBEDDINGS  = os.path.join(PROCESSED, "embeddings_photos.npz")
ANNOTATIONS = os.path.join(PROCESSED, "annotations_photos.csv")
HUMAINES    = os.path.join(PROCESSED, "annotations_humaines.csv")
SORTIE      = os.path.join(PROCESSED, "scores_photos.csv")
MODELE      = "openai/clip-vit-base-patch32"


def calculer_embeddings():
    from concurrent.futures import ThreadPoolExecutor

    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor

    modele = CLIPModel.from_pretrained(MODELE).eval()
    processeur = CLIPProcessor.from_pretrained(MODELE).image_processor

    def lire(chemin):
        try:
            image = Image.open(chemin).convert("RGB")
        except OSError:
            print(f"Image illisible ignorée : {os.path.basename(chemin)}")
            return None
        return processeur(image, return_tensors="pt")["pixel_values"][0]

    fichiers = sorted(glob.glob(os.path.join(BASE_DIR, "data", "raw", "images", "*.jpg")))
    ids, vecteurs = [], []
    with ThreadPoolExecutor(8) as pool, torch.inference_mode():
        for i in range(0, len(fichiers), 64):
            lot = fichiers[i:i + 64]
            lus = [(f, x) for f, x in zip(lot, pool.map(lire, lot)) if x is not None]
            sortie = modele.vision_model(pixel_values=torch.stack([x for _, x in lus]))
            v = modele.visual_projection(sortie.pooler_output)
            vecteurs.append((v / v.norm(dim=-1, keepdim=True)).numpy())
            ids += [os.path.basename(f)[:-4] for f, _ in lus]
    np.savez_compressed(EMBEDDINGS, ids=np.array(ids), emb=np.concatenate(vecteurs).astype("float16"))


def intervalle(taux, n):
    """Intervalle de Wilson à 95 % pour une proportion."""
    z = 1.96
    centre = (taux + z**2 / (2 * n)) / (1 + z**2 / n)
    marge = z * np.sqrt(taux * (1 - taux) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return [centre - marge, centre + marge]


def comparer_humain(notes, scores):
    """Accord de l'IA et du modèle avec la vérification humaine, si elle existe."""
    if not os.path.exists(HUMAINES):
        return None
    humain = pd.read_csv(HUMAINES).set_index("id")["annotation"]
    return {"photos": len(humain),
            "accord_annotations": (notes.loc[humain.index, "annotation"] == humain).mean(),
            "precision_modele": (scores.set_index("id").loc[humain.index, "standardisation_photo"] == humain).mean()}


def main(recalculer=False):
    if recalculer:
        calculer_embeddings()
    fichier = np.load(EMBEDDINGS)
    photos = pd.DataFrame(fichier["emb"].astype("float32"), index=fichier["ids"].astype("int64"))
    notes = pd.read_csv(ANNOTATIONS).set_index("id")
    appr, test = notes[notes["lot"] == "entrainement"], notes[notes["lot"] == "test"]

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        modele = LogisticRegression(C=30, max_iter=3000).fit(photos.loc[appr.index], appr["annotation"])
    prevu = modele.predict(photos.loc[test.index])
    precision = (prevu == test["annotation"]).mean()
    dedans = (test["annotation"] >= 0).to_numpy()
    precision_interieurs = (prevu == test["annotation"])[dedans].mean()

    scores = pd.DataFrame({"id": photos.index, "standardisation_photo": modele.predict(photos)})
    scores.to_csv(SORTIE, index=False, lineterminator="\n")

    silver = pd.read_csv(CSV_SILVER)
    silver["groupe"] = groupe_hote(silver["calculated_host_listings_count"])
    df = silver.merge(scores, on="id")
    interieurs = df[df["standardisation_photo"] >= 0]
    parts = interieurs.groupby("groupe", observed=False)["standardisation_photo"].mean()
    entiers = interieurs[interieurs["room_type"] == "Entire home/apt"]
    annotees = silver.merge(notes.reset_index(), on="id").query("annotation >= 0")
    parts_annotees = annotees.groupby("groupe", observed=False)["annotation"].mean()

    enregistrer("photos", {
        "photos": len(df), "interieurs": len(interieurs), "precision_test": precision,
        "precision_test_interieurs": precision_interieurs, "photos_test": len(test),
        "precision_test_intervalle": intervalle(precision, len(test)),
        "verification_humaine": comparer_humain(notes, scores), "photos_apprentissage": len(appr),
        "classe_majoritaire_test": test["annotation"].value_counts(normalize=True).max(),
        "part_industrialise": interieurs["standardisation_photo"].mean(),
        "par_groupe": parts.to_dict(), "par_groupe_annotations": parts_annotees.to_dict(),
        "ecart": ecart_bootstrap(interieurs, "standardisation_photo"),
        "ecart_logements_entiers": ecart_bootstrap(entiers, "standardisation_photo"),
    })

    fig, ax = plt.subplots(figsize=(9, 5))
    barres = ax.bar(GROUPES, parts[GROUPES] * 100, color=["#90CAF9", "#42A5F5", "#1565C0"])
    ax.bar_label(barres, fmt="%.0f %%", padding=3, fontweight="bold")
    ax.set_title("Plus l'hôte gère de biens, plus les intérieurs sont standardisés", fontweight="bold")
    ax.set_xlabel("Annonces de l'hôte dans Paris")
    ax.set_ylabel("% d'intérieurs classés « industrialisés »")
    ax.set_ylim(0, 100)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(GRAPHIQUES, "09_standardisation_photos.png"), dpi=150)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--recalculer", action="store_true", help="Refait le résumé des photos avec CLIP.")
    main(parser.parse_args().recalculer)
