"""
ImmoVision 360 — Vérification humaine des annotations de photos.

1. python scripts/verifier_photos.py      crée data/raw/verification_photos.html
2. Ouvrir cette page, classer les 60 photos, cliquer sur « Télécharger ».
3. Placer annotations_humaines.csv dans data/processed/
4. Relancer 08_analyse_photos.py puis 12_rapport.py

La réponse de l'IA n'est pas affichée, pour ne pas influencer la personne.
"""
import json
import os

import pandas as pd

from commun import BASE_DIR, PROCESSED

SORTIE = os.path.join(BASE_DIR, "data", "raw", "verification_photos.html")

PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Vérification des photos</title>
<style>
body{font-family:system-ui,sans-serif;max-width:640px;margin:24px auto;padding:0 16px;text-align:center}
img{width:100%;max-width:480px;border-radius:8px}
button{font-size:16px;padding:12px 16px;margin:6px;cursor:pointer}
.aide{text-align:left;font-size:15px;line-height:1.5}
</style></head><body>
<h1>Vérification des photos</h1>
<div class="aide"><b>1 – Industrialisé</b> : neutre, style catalogue ou hôtel, peu d'objets personnels.<br>
<b>2 – Personnel</b> : objets de vie, livres, décoration hétéroclite.<br>
<b>3 – Pas un intérieur</b> : façade, rue, vue, monument, terrasse.</div>
<p id="compteur"></p><img id="photo" alt="Photo à classer">
<div id="choix"><button data-v="1">1 – Industrialisé</button><button data-v="0">2 – Personnel</button>
<button data-v="-1">3 – Pas un intérieur</button></div>
<button id="retour">Photo précédente</button><button id="export" hidden>Télécharger annotations_humaines.csv</button>
<script>
const ids = __IDS__, cle = "immovision-verification";
const rep = JSON.parse(localStorage.getItem(cle) || "{}");
let i = ids.findIndex(id => !(id in rep)); if (i < 0) i = ids.length;
const $ = id => document.getElementById(id);
function afficher() {
  const fini = i >= ids.length;
  $("compteur").textContent = fini ? "Terminé, merci !" : `Photo ${i + 1} sur ${ids.length}`;
  $("photo").hidden = $("choix").hidden = fini; $("export").hidden = !fini; $("retour").disabled = i === 0;
  if (!fini) $("photo").src = `images/${ids[i]}.jpg`;
}
function repondre(v) { if (i < ids.length) { rep[ids[i]] = v; localStorage.setItem(cle, JSON.stringify(rep)); i++; afficher(); } }
document.querySelectorAll("#choix button").forEach(b => b.onclick = () => repondre(b.dataset.v));
document.onkeydown = e => { const v = {1: "1", 2: "0", 3: "-1"}[e.key]; if (v !== undefined) repondre(v); };
$("retour").onclick = () => { i--; afficher(); };
$("export").onclick = () => {
  const csv = "id,annotation\\n" + ids.map(id => `${id},${rep[id]}`).join("\\n") + "\\n";
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([csv], {type: "text/csv"}));
  a.download = "annotations_humaines.csv"; a.click();
};
afficher();
</script></body></html>
"""


def main():
    notes = pd.read_csv(os.path.join(PROCESSED, "annotations_photos.csv"), dtype={"id": str})
    ids = notes.loc[notes["lot"] == "test", "id"].sample(60, random_state=42).tolist()
    # Identifiants en texte : JavaScript arrondit les entiers de plus de 16 chiffres
    with open(SORTIE, "w", encoding="utf-8", newline="\n") as f:
        f.write(PAGE.replace("__IDS__", json.dumps(ids)))
    print(f"Page créée : {SORTIE}")


if __name__ == "__main__":
    main()
