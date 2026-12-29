# Feuille de Route EDA — ImmoVision 360

| # | Question | Variable(s) | Nature | Graphique |
|---|----------|-------------|--------|-----------|
| 1 | Peu d'acteurs concentrent-ils l'offre ? | `calculated_host_listings_count` | Quantitative | Histogramme |
| 2 | Les logements très disponibles ressemblent-ils à des catalogues ? | `availability_365` × `standardization_score` | Quantitative × Ordinale | Non réalisé |
| 3 | La réactivité "service client" est-elle visible ? | `host_response_rate_num`, `host_response_time_code` | Quantitative × Ordinale | Barres + Boxplot |
| 4 | Le type de logement influence-t-il la standardisation ? | `room_type_code` × `standardization_score` | Nominale × Ordinale | Barres empilées |
| 5 | L'impact social varie-t-il selon la disponibilité ? | `availability_365` × `neighborhood_impact_score` | Quantitative × Ordinale | Barres empilées |

## Limites
- `price` absent — impossible d'analyser les prix
- Scores simulés : les questions 2, 4 et 5 restent sans réponse
- Score `-1` = autre ou neutre ; les autres informations absentes restent vides
