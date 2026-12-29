"""Tests rapides : python -m pytest tests"""
import importlib.util
import io
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent.parent


def charger(nom):
    spec = importlib.util.spec_from_file_location("module_teste", RACINE / "scripts" / nom)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


STANDARD = (
    "listing_id,id,date,reviewer_id,reviewer_name,comments\n"
    "1,10,2020-01-01,5,Ana,Parfait\n"
    '2,11,2020-01-02,6,Bob,"Bien, ""calme""; propre\n<br/>à refaire"\n'
)
EXCEL = (
    "listing_id,id,date,reviewer_id,reviewer_name,comments;;;\r\n"
    "1,10,2020-01-01,5,Ana,Parfait;;;\r\n"
    '"2,11,2020-01-02,6,Bob,""Bien, """"calme""""";" propre";;\r\n'
    '"<br/>à refaire""";;;\r\n'
)


def test_reviews_standard_et_excel_donnent_le_meme_resultat():
    m = charger("02_ingestion_textes.py")
    attendu = [("1", "Parfait"), ("2", 'Bien, "calme"; propre\n<br/>à refaire')]
    for contenu in (STANDARD, EXCEL):
        flux = io.StringIO(contenu, newline="")
        avis = [(i, m.decoder(bloc)) for i, bloc in m.lire_avis(m.lignes_reparees(flux))]
        assert avis == attendu


def test_scores_identiques_entre_silver_et_warehouse():
    silver = pd.read_csv(RACINE / "data/processed/transformed_elysee.csv").set_index("id")
    dw = pd.read_csv(RACINE / "data/DataWarehouse/postgres/elysee_tabular.csv").set_index("id")
    dw = dw.loc[silver.index]
    assert (silver["Standardization_Score"] == dw["standardization_score"]).all()
    assert (silver["Neighborhood_Impact"] == dw["neighborhood_impact_score"]).all()


def test_valeurs_inconnues_survivent_a_la_relecture():
    silver = pd.read_csv(RACINE / "data/processed/transformed_elysee.csv")
    colonnes = ["host_response_time", "host_response_rate", "host_is_superhost"]
    assert silver[colonnes].notna().all().all()


def test_libelles_eda_couvrent_tous_les_scores():
    eda = charger("07_eda_visualisation.py")
    df = eda.charger_donnees()
    assert df[["Standardisation", "Impact_Social"]].notna().all().all()


def test_classement_accueil():
    m = charger("09_analyse_accueil.py")
    assert m.classer('["Wifi", "Lockbox"]') == 1
    assert m.classer('["Host greets you"]') == 0
    assert m.classer('["Wifi"]') == -1


def test_part_top5():
    m = charger("10_comparaison_evolution.py")
    hotes = pd.Series([0] * 21 + list(range(1, 20)))  # 20 hôtes : le plus gros a 21 annonces sur 40
    assert m.part_top5(hotes) == 21 / 40


def test_photos_de_test_absentes_de_l_apprentissage():
    notes = pd.read_csv(RACINE / "data/processed/annotations_photos.csv")
    assert notes["id"].is_unique
    assert notes["lot"].value_counts().to_dict() == {"entrainement": 180, "test": 180}


def test_contexte_couvre_les_20_arrondissements():
    t = pd.read_csv(RACINE / "data/processed/contexte_quartiers.csv")
    assert len(t) == 20 and t.notna().all().all()
    assert t["part_residences_secondaires_2023"].between(0, 1).all()
