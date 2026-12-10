"""Tests du modèle pivot, des adaptateurs et des contrôles qualité, sur de petits cas faits à la main."""

import pandas as pd
import pytest

from lbc import pivot, qualite
from lbc.adaptateurs import amlworld, saml_d

# --- AMLworld miniature ------------------------------------------------------------------
# 4 transactions, dans le désordre :
#   0 : A paie B en euros, reçu en dollars   (5 sept, train)     blanchiment, tentative 7
#   1 : B se paie lui-même en dollars         (1 sept, train)  
#   2 : B paie C en dollars                   (8 sept, test)      blanchiment, tentative 7
#   3 : même numéro « 1 » que A, autre banque (12 sept, hors période)
TRANS = pd.DataFrame({
    "Timestamp": pd.to_datetime(["2022-09-05 10:00", "2022-09-01 08:00", "2022-09-08 09:00", "2022-09-12 00:00"]),
    "From Bank": ["010", "020", "020", "030"],
    "From Account": ["1", "2", "2", "1"],
    "To Bank": ["020", "020", "030", "010"],
    "To Account": ["2", "2", "3", "1"],
    "Amount Received": [120.0, 50.0, 80.0, 10.0],
    "Receiving Currency": ["US Dollar"] * 4,
    "Amount Paid": [100.0, 50.0, 80.0, 10.0],
    "Payment Currency": ["Euro", "US Dollar", "US Dollar", "US Dollar"],
    "Payment Format": ["ACH", "Reinvestment", "Wire", "Cash"],
    "Is Laundering": [1, 0, 1, 0],
})
TENTATIVES = TRANS.iloc[[0, 2]].assign(tentative_id=7, schema="CYCLE", detail="")


def test_periode():
    h = pd.Series(pd.to_datetime(["2022-09-05 23:59", "2022-09-06 00:00", "2022-09-10 23:59", "2022-09-11 00:00"]))
    assert pivot.periode(h, "2022-09-06", "2022-09-11").tolist() == ["train", "test", "test", "hors_periode"]
    assert pivot.periode(h, "2022-09-06").tolist() == ["train", "test", "test", "test"]


def test_taux_de_change_dans_les_deux_sens():
    t = pd.DataFrame({
        "Payment Currency": ["Euro", "US Dollar", "US Dollar"],
        "Receiving Currency": ["US Dollar", "Euro", "US Dollar"],
        "Amount Paid": [100.0, 120.0, 5.0],
        "Amount Received": [120.0, 100.0, 5.0],
    })
    taux = amlworld.taux_de_change(t)
    assert taux["Euro"] == pytest.approx(1.2)
    assert taux["US Dollar"] == 1.0


def test_taux_de_change_devise_sans_observation():
    t = pd.DataFrame({"Payment Currency": ["Yen"], "Receiving Currency": ["Yen"],
                      "Amount Paid": [1.0], "Amount Received": [1.0]})
    with pytest.raises(ValueError):
        amlworld.taux_de_change(t)


def test_amlworld_pivot():
    tx = amlworld.transactions_pivot(TRANS, amlworld.taux_de_change(TRANS))
    assert pivot.verifier(tx) == []
    # trié dans le temps, id_tx garde la ligne d'origine
    assert tx["id_tx"].tolist() == [1, 0, 2, 3]
    premiere = tx.iloc[1]
    assert premiere["compte_emetteur"] == "010/1" and premiere["compte_destinataire"] == "020/2"
    assert premiere["montant_ref"] == pytest.approx(120.0)       # 100 EUR à 1,2 USD
    assert bool(premiere["change_devise"])
    assert tx["auto_virement"].tolist() == [True, False, False, False]
    assert tx["periode"].tolist() == ["train", "train", "test", "hors_periode"]
    assert tx["famille_paiement"].tolist() == ["interne", "virement", "virement", "especes"]
    # même numéro, banques différentes : deux comptes distincts
    assert tx.iloc[3]["compte_emetteur"] == "030/1"
    assert tx["transfrontalier"].isna().all()


def test_amlworld_etiquettes():
    e = amlworld.etiquettes(TRANS, TENTATIVES)
    assert pivot.verifier(e, pivot.ETIQUETTES) == []
    assert e["blanchiment"].tolist() == [True, False, True, False]
    assert e["tentative_id"].tolist() == [7, pd.NA, 7, pd.NA]
    assert e["typologie"].astype(object).where(e["typologie"].notna(), None).tolist() == ["CYCLE", None, "CYCLE", None]


# --- SAML-D miniature --------------------------------------------------------------------
BRUT_S = pd.DataFrame({
    "Time": ["10:35:19", "08:00:00"],
    "Date": pd.to_datetime(["2023-03-01", "2023-02-28"]).date,
    "Sender_account": ["9925811820", "111"],
    "Receiver_account": ["222", "9925811820"],
    "Amount": [500.0, 20.0],
    "Payment_currency": ["UK pounds", "UK pounds"],
    "Received_currency": ["Dirham", "UK pounds"],
    "Sender_bank_location": ["UK", "UK"],
    "Receiver_bank_location": ["UAE", "UK"],
    "Payment_type": ["Cross-border", "Cash Deposit"],
    "Is_laundering": [1, 0],
    "Laundering_type": ["Smurfing", "Normal_Cash_Deposits"],
})


def test_saml_d_horodatage():
    h = saml_d.horodatage(pd.Series(BRUT_S["Date"]), BRUT_S["Time"])
    assert h.iloc[0] == pd.Timestamp("2023-03-01 10:35:19")


def test_saml_d_pivot():
    tx = saml_d.transactions_pivot(BRUT_S)
    assert pivot.verifier(tx) == []
    assert tx["id_tx"].tolist() == [1, 0]
    assert tx["periode"].tolist() == ["train", "test"]
    assert tx["compte_destinataire"].iloc[0] == "9925811820"     # numéro seul, sans pays
    assert tx["transfrontalier"].tolist() == [False, True]
    assert tx["change_devise"].tolist() == [False, True]
    assert tx["montant_ref"].tolist() == [20.0, 500.0]
    assert tx["montant_paye"].isna().all()
    assert tx["famille_paiement"].tolist() == ["especes", "virement"]
    e = saml_d.etiquettes(BRUT_S)
    assert pivot.verifier(e, pivot.ETIQUETTES) == []
    assert e["typologie"].tolist() == ["Smurfing", "Normal_Cash_Deposits"]


def test_verifier_signale_les_problemes():
    tx = amlworld.transactions_pivot(TRANS, amlworld.taux_de_change(TRANS))
    abime = tx.drop(columns="periode").assign(montant_ref=-1.0)
    problemes = " | ".join(pivot.verifier(abime))
    assert "periode" in problemes and "montant_ref" in problemes


# --- Qualité -----------------------------------------------------------------------------
def test_activite_et_suspects_par_periode():
    tx = amlworld.transactions_pivot(TRANS, amlworld.taux_de_change(TRANS))
    e = amlworld.etiquettes(TRANS, TENTATIVES)
    act = qualite.activite_comptes(tx).set_index("compte")
    assert act.loc["020/2", "total"] == 3          # reçoit de A, se paie (compté une fois), paie C
    assert act.loc["020/2", "emises"] == 2 and act.loc["020/2", "recues"] == 2
    s = qualite.comptes_suspects(tx, e)
    assert s.loc["020/2"].tolist() == [True, True, False]   # suspect en train ET en test
    assert s.loc["010/1"].tolist() == [True, False, False]
    assert "030/1" not in s.index                     # même numéro, autre banque : pas suspect
    t = qualite.tentatives_par_periode(tx, e)
    assert t.loc[0, "train"] == 1 and t.loc[0, "test"] == 1 and t.loc[0, "periodes_touchees"] == 2
    b = qualite.bilan_periodes(tx, e)
    assert b.loc["train", "comptes_actifs"] == 2 and b.loc["test", "comptes_suspects"] == 2
