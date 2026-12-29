# README — Data Profiling (Bloc B & C)

## Objectif
Décrire chaque variable du jeu de données `elysee_tabular` avant tout graphique,
puis croiser les variables pour répondre aux hypothèses de la Maire.

---

## Table utilisée
- **Base** : `immovision_db` (PostgreSQL)
- **Table** : `elysee_tabular`
- **Lignes** : 2 625 annonces du quartier Élysée

---

## Traitement des valeurs manquantes
Les valeurs NULL restent manquantes et sont exclues des moyennes.
Les remplacer par -1 ferait passer le taux de réponse moyen de 92,1 % à 68,0 %.
La valeur -1 est réservée aux scores simulés : "autre" ou "neutre".

---

## Description univariée (Bloc B)

| Colonne | Nature | Min | Max | Moyenne | Notes |
|---------|--------|-----|-----|---------|-------|
| `id` | Identifiant | — | — | — | Pas de calcul |
| `calculated_host_listings_count` | Quantitative | 1 | 816 | 52.2 | Annonces de l'hôte dans tout Paris (80 au maximum dans le quartier) |
| `availability_365` | Quantitative | 0 | 365 | 174.7 | Moyenne = 175 jours/an |
| `host_response_rate_num` | Quantitative | 0 | 100 | 92.1 | 681 valeurs manquantes (25,9 %) |
| `room_type_code` | Nominale | 1 | 3 | — | 2 = logement entier (majoritaire) |
| `host_response_time_code` | Ordinale | 0 | 3 | — | 0 = moins d'1 h, 3 = plusieurs jours ; 681 manquantes |
| `standardization_score` | Ordinale | -1 | 1 | — | 1=industrialisé, 0=personnel, -1=autre |
| `neighborhood_impact_score` | Ordinale | -1 | 1 | — | 1=hôtélisé, 0=voisinage, -1=neutre |

---

## Croisements (Bloc C)

| Croisement | Variables | Graphique | Observation |
|-----------|-----------|-----------|-------------|
| Disponibilité vs Concentration | `availability_365` × `calculated_host_listings_count` | Nuage de points | 220 jours en moyenne pour les hôtes de 10 biens ou plus, 141 pour ceux d'un seul bien |
| Standardisation par type | `room_type_code` × `standardization_score` | Barres empilées | Aucune conclusion : score simulé |
| Impact social par disponibilité | `availability_365` × `neighborhood_impact_score` | Barres empilées par classe | Aucune conclusion : score simulé |
| Réactivité par type | `room_type_code` × `host_response_time_code` | Barres groupées | Réponse en moins d'1 h : chambres privées 75,7 %, logements entiers 69,2 % (hors inconnus) |

---

## Limites
- Scores H1/H2 simulés — résultats non représentatifs de la réalité
- Corrélation observée ≠ causalité
- Prix absent — impossible d'analyser la hausse des loyers
