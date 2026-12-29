# README — Data Lake (Zone Bronze)

## Objectif
Stocker toutes les données brutes du projet ImmoVision 360 dans leur format natif,
sans transformation, pour garantir la reproductibilité et la traçabilité.

---

## Architecture

```
data/raw/
├── tabular/
│   ├── listings.csv     # Annonces Airbnb (81 853 lignes, 79 colonnes)
│   └── reviews.csv      # Commentaires voyageurs
├── images/              # Photos des appartements [ID].jpg (320x320 px)
└── texts/               # Commentaires agrégés par annonce [ID].txt
```

---

## Conventions de nommage

| Type | Format | Exemple |
|------|--------|---------|
| Image | `<ID>.jpg` | `785412.jpg` |
| Texte | `<ID>.txt` | `785412.txt` |
| Tabulaire | nom original | `listings.csv` |

---

## Principes appliqués

### Schema-on-Read
Contrairement à une base SQL, le Data Lake accepte tout sans contrainte de schéma.
La structure est définie au moment de la lecture (Phase 2).

### Partitionnement
Les données sont organisées par type (tabular / images / texts) pour faciliter
le traitement sélectif en Phase 2.

### Idempotence
Les scripts d'ingestion vérifient si le fichier existe déjà avant de le télécharger.
Relancer un script ne crée pas de doublons.

---

## Complétude

| Élément | Présents | Attendus | Taux |
|---------|----------|----------|------|
| Images | 2 497, dont 1 illisible | 2 625 annonces | 95,1 % |
| Textes | 309 | 1 965 annonces ayant des avis | 15,7 % |

`reviews.csv` a été ouvert puis enregistré avec Excel, qui coupe à 1 048 576 lignes et modifie
les guillemets. Le script 02 répare les guillemets, mais les lignes coupées sont perdues.
Le relevé de 2025 n'est plus téléchargeable librement. L'analyse H2 utilise donc les commentaires
complets du relevé de septembre 2026 (`data/raw/tabular/2026-09-16/reviews.csv.gz`).

---

## Sources

| Fichier | Source | Licence |
|---------|--------|---------|
| listings.csv | Inside Airbnb | CC BY 4.0 |
| reviews.csv | Inside Airbnb | CC BY 4.0 |
| images/ | URLs dans listings.csv | Usage académique |
