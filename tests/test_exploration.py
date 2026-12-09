"""Tests des calculs descriptifs sur un mini-jeu écrit à la main."""

import pandas as pd

from lbc import exploration as ex

# A -> B (blanchiment), B -> C (blanchiment), C -> C (virement vers soi-même), D -> A
MINI = pd.DataFrame({
    "de": ["A", "B", "C", "D"],
    "vers": ["B", "C", "C", "A"],
    "format": ["ACH", "ACH", "Cheque", "Cheque"],
    "lab": [1, 1, 0, 0],
})


def par_compte():
    return ex.transactions_par_compte(MINI["de"], MINI["vers"], MINI["lab"]).set_index("compte")


def test_taux_par_modalite():
    t = ex.taux_par(MINI, "format", "lab").set_index("format")
    assert t.loc["ACH", "transactions"] == 2
    assert t.loc["ACH", "blanchiment"] == 2
    assert t.loc["ACH", "taux_pour_mille"] == 1000.0
    assert t.loc["ACH", "part_blanchiment_%"] == 100.0
    assert t.loc["Cheque", "blanchiment"] == 0


def test_taux_par_avec_une_condition():
    meme_format = (MINI["format"] == "ACH").rename("est_ach")
    t = ex.taux_par(MINI, meme_format, "lab").set_index("est_ach")
    assert t.loc[True, "blanchiment"] == 2


def test_transactions_par_compte_auto_virement_compte_une_fois():
    p = par_compte()
    c = p.loc["C"]
    assert (c["emises"], c["recues"], c["total"], c["blanchiment"]) == (1, 2, 2, 1)
    assert p["suspect"].to_dict() == {"A": True, "B": True, "C": True, "D": False}


def test_resume_comptes():
    r = ex.resume_comptes(par_compte().reset_index())
    assert r["comptes"] == 4 and r["comptes_suspects"] == 3
    # A (avec D -> A) et C (avec C -> C) ont aussi des opérations normales, pas B
    assert r["suspects_avec_operations_normales_%"] == round(2 / 3 * 100, 1)


def test_compte_amlworld_garde_la_banque():
    df = pd.DataFrame({"From Bank": ["010"], "From Account": ["8000EBD30"]})
    assert ex.compte_amlworld(df, "From").iloc[0] == "010/8000EBD30"
