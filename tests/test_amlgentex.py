import pandas as pd

from lbc import pivot
from lbc.adaptateurs import amlgentex as A


def _brut():
    return pd.DataFrame({
        "step": [0, 0, 3, 60, 60, 61],
        "type": pd.Categorical(["INITALBALANCE", "TRANSFER", "TRANSFER", "TRANSFER", "CASH", "TRANSFER"]),
        "amount": [5000.0, 18000.0, 0.0, 20000.0, 9000.0, 25000.0],
        "nameOrig": [-2, 1, 1, 2, 3, -2],
        "nameDest": [1, 2, 3, 3, -1, 4],
        "bankOrig": pd.Categorical(["source", "eme", "eme", "eme", "banque", "source"]),
        "bankDest": pd.Categorical(["eme", "eme", "eme", "banque", "sink", "eme"]),
        "isSAR": [0, 0, 0, 1, 0, 0],
        "patternID": [-1, -1, -1, 7, -1, -1],
        "modelType": [0, 10, 10, 3, 0, 0],
    })


def test_pivot_conforme_et_lignes_ecartees():
    tx = A.transactions_pivot(_brut())
    assert pivot.verifier(tx) == []
    assert sorted(tx["id_tx"]) == [1, 3, 4, 5]           # solde initial et montant nul écartés
    assert set(tx["compte_emetteur"]) >= {"SOURCE_EXTERIEURE"}
    assert "PUITS_EXTERIEUR" in set(tx["compte_destinataire"])


def test_dates_periodes_et_familles():
    tx = A.transactions_pivot(_brut()).set_index("id_tx")
    assert tx.loc[1, "horodatage"] == pd.Timestamp("2025-01-06 12:00")
    assert tx.loc[1, "periode"] == "train" and tx.loc[3, "periode"] == "test"
    assert tx.loc[4, "famille_paiement"] == "especes" and tx.loc[1, "famille_paiement"] == "virement"


def test_etiquettes():
    e = A.etiquettes(_brut()).set_index("id_tx")
    assert pivot.verifier(e.reset_index(), pivot.ETIQUETTES) == []
    assert e.loc[3, "blanchiment"] and e.loc[3, "tentative_id"] == 7 and e.loc[3, "typologie"] == "cycle"
    assert not e.loc[1, "blanchiment"] and pd.isna(e.loc[1, "tentative_id"]) and pd.isna(e.loc[1, "typologie"])
