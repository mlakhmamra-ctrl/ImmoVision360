# README — Transform (Script 05)

## Objectif
Nettoyer le fichier filtré et l'enrichir avec 2 nouvelles colonnes IA
pour répondre aux hypothèses H1 et H2 de la Maire de Paris.

---

## A. Nettoyage

### Prix (price)
- **Problème** : Colonne vide dans le fichier visualisation d'Inside Airbnb
- **Décision** : Nettoyage ignoré — colonne non disponible dans cette version du CSV
- **Solution future** : Utiliser un relevé Inside Airbnb où les prix sont renseignés

### Valeurs manquantes (NaN)

| Colonne | Stratégie | Justification |
|---------|-----------|---------------|
| `review_scores_*` | Laissées vides | Une médiane inventerait une note aux 660 annonces sans avis |
| `reviews_per_month` | Remplacement par 0 | Logement neuf = 0 avis |
| `host_response_time` | Remplacement par "Inconnu" | Absence d'information explicite |
| `host_response_rate` | Remplacement par "Inconnu" | Absence d'information explicite |
| `host_is_superhost` | Remplacement par "Inconnu" | Absence d'information explicite |

---

## B. Enrichissement IA

### Feature 1 — Standardization_Score (Hypothèse H1)

| Valeur | Signification |
|--------|---------------|
| `1` — Industrialisé | Déco minimaliste, style catalogue, murs blancs |
| `0` — Personnel | Objets de vie, décoration hétéroclite, chaleureux |
| `-1` — Autre | Image ne montrant pas l'intérieur |

**Méthode prévue** : analyse de chaque image `[ID].jpg` par Google Gemini Vision
**État actuel** : scores simulés, repris de `elysee_tabular.csv`. Mesure réelle : scripts 08 et 09.

### Feature 2 — Neighborhood_Impact (Hypothèse H2)

| Valeur | Signification |
|--------|---------------|
| `1` — Hôtélisé | Boîte à clés, check-in impersonnel, peu de contact |
| `0` — Voisinage naturel | Rencontre hôte, conseils locaux, accueil chaleureux |
| `-1` — Neutre | Pas assez d'informations pour trancher |

**Méthode prévue** : analyse des commentaires `[ID].txt` par Google Gemini NLP
**État actuel** : scores simulés, repris de `elysee_tabular.csv`. Mesure réelle : scripts 08 et 09.

---

## C. Règle d'or appliquée

Les colonnes brutes originales sont conservées intactes.
Les nouvelles colonnes IA sont ajoutées en fin de fichier sans écraser l'existant.

---

## Résultat

- **Input** : filtered_elysee.csv — 2 625 lignes × 20 colonnes
- **Output** : transformed_elysee.csv — 2 625 lignes × 22 colonnes
- **Nouvelles colonnes** : `Standardization_Score`, `Neighborhood_Impact`