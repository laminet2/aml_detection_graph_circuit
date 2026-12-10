"""Tests des épisodes « premier entré, premier sorti », de la règle passerelle et de l'évaluation."""

import numpy as np
import pandas as pd
import pytest

from lbc import episodes as ep_
from lbc import evaluation as ev


def faire_tx(lignes):
    """lignes : (heure 'JJ HH:MM', émetteur, destinataire, montant)."""
    df = pd.DataFrame(lignes, columns=["quand", "compte_emetteur", "compte_destinataire", "montant_ref"])
    df["horodatage"] = pd.to_datetime("2022-09-" + df["quand"])
    df["id_tx"] = np.arange(len(df))
    df["auto_virement"] = df["compte_emetteur"] == df["compte_destinataire"]
    df["periode"] = np.where(df["horodatage"] < "2022-09-06", "train", "test")
    return df.drop(columns="quand")


# Compte B :
#   01 10:00  reçoit 100 de A        -> entrée 1
#   01 11:00  reçoit  50 de A        -> entrée 2
#   01 12:00  envoie  80 à C         -> 80 pris sur l'entrée 1
#   01 15:00  envoie  40 à D         -> 20 sur l'entrée 1 (soldée), 20 sur l'entrée 2
#   01 16:00  se paie lui-même 999   -> ignoré (auto-virement)
TX = faire_tx([
    ("01 10:00", "A", "B", 100.0),
    ("01 11:00", "A", "B", 50.0),
    ("01 12:00", "B", "C", 80.0),
    ("01 15:00", "B", "D", 40.0),
    ("01 16:00", "B", "B", 999.0),
])


def test_premier_entre_premier_sorti():
    ep = ep_.construire_episodes(TX)
    b = ep[ep["compte"] == "B"].set_index("id_tx")
    assert b.loc[0, "montant_ressorti"] == pytest.approx(100)
    assert b.loc[0, "part_ressortie"] == pytest.approx(1.0)
    assert b.loc[0, "delai_premiere_sortie_h"] == pytest.approx(2)    # 10h -> 12h
    assert b.loc[0, "delai_80_h"] == pytest.approx(2)                 # 80 sur 100 dès 12h
    assert b.loc[0, "delai_90_h"] == pytest.approx(5)                 # 90 atteint à 15h
    assert b.loc[0, "nb_destinataires"] == 2
    assert b.loc[1, "montant_ressorti"] == pytest.approx(20)
    assert b.loc[1, "part_ressortie"] == pytest.approx(0.4)
    assert np.isnan(b.loc[1, "delai_50_h"])                           # jamais 50 % ressortis
    assert b.loc[1, "nb_destinataires"] == 1
    assert len(ep) == 4                                               # 4 entrées : B×2, C, D (pas l'auto-virement)


def test_solde_de_depart_inconnu():
    # E envoie 70 avant de recevoir quoi que ce soit : ces 70 viennent du solde de départ.
    tx = faire_tx([
        ("01 09:00", "E", "F", 70.0),
        ("01 10:00", "G", "E", 100.0),
        ("01 11:00", "E", "H", 30.0),
    ])
    e = ep_.construire_episodes(tx)
    e = e[e["compte"] == "E"].iloc[0]
    assert e["montant"] == 100
    assert e["montant_ressorti"] == pytest.approx(30)                # les 70 du début ne comptent pas
    assert e["delai_premiere_sortie_h"] == pytest.approx(1)


def test_meme_minute_entree_avant_sortie():
    tx = faire_tx([("01 10:00", "B", "C", 60.0), ("01 10:00", "A", "B", 60.0)])
    e = ep_.construire_episodes(tx).set_index("compte")
    assert e.loc["B", "part_ressortie"] == pytest.approx(1.0)
    assert e.loc["B", "delai_premiere_sortie_h"] == 0


# Compte X (l'exemple discuté) :
#   01 08:00  reçoit  1 000   01 12:00  envoie    900
#   02 08:00  reçoit  3 000   03 08:00  reçoit 20 000
#   03 20:00  envoie 19 500   04 08:00  reçoit    500
TX_X = faire_tx([
    ("01 08:00", "P1", "X", 1000.0),
    ("01 12:00", "X", "D1", 900.0),
    ("02 08:00", "P2", "X", 3000.0),
    ("03 08:00", "P3", "X", 20000.0),
    ("03 20:00", "X", "D2", 19500.0),
    ("04 08:00", "P4", "X", 500.0),
])


def test_fifo_compte_x():
    x = ep_.construire_episodes(TX_X, "fifo").query("compte == 'X'").set_index("montant")
    assert list(x["montant_ressorti"]) == pytest.approx([1000, 3000, 16400, 0])
    assert x.loc[3000, "delai_50_h"] == pytest.approx(36)          # vidée par la sortie du 03 à 20h


def test_lifo_compte_x():
    x = ep_.construire_episodes(TX_X, "lifo").query("compte == 'X'").set_index("montant")
    assert list(x["montant_ressorti"]) == pytest.approx([900, 0, 19500, 0])
    assert x.loc[20000, "delai_50_h"] == pytest.approx(12)
    assert x.loc[1000, "delai_premiere_sortie_h"] == pytest.approx(4)
    assert np.isnan(x.loc[3000, "delai_premiere_sortie_h"])         # les 3 000 restent


def test_lifo_solde_de_depart_sans_effet():
    # E envoie 70 avant toute entrée (solde de départ), puis reçoit 100 et en renvoie 30.
    tx = faire_tx([("01 09:00", "E", "F", 70.0), ("01 10:00", "G", "E", 100.0), ("01 11:00", "E", "H", 30.0),
                   ("01 12:00", "E", "H", 200.0)])                  # 200 : vide l'entrée (100), le reste = solde
    e = ep_.construire_episodes(tx, "lifo").query("compte == 'E'").iloc[0]
    assert e["montant_ressorti"] == pytest.approx(100)
    assert e["delai_90_h"] == pytest.approx(2)


def test_fifo_et_lifo_identiques_sans_chevauchement():
    # Chaque entrée est entièrement ressortie avant la suivante : les deux conventions coïncident.
    tx = faire_tx([("01 08:00", "A", "B", 100.0), ("01 09:00", "B", "C", 100.0),
                   ("01 10:00", "A", "B", 50.0), ("01 11:00", "B", "C", 30.0), ("01 12:00", "B", "D", 20.0)])
    f = ep_.construire_episodes(tx, "fifo").sort_values("id_tx").reset_index(drop=True)
    l = ep_.construire_episodes(tx, "lifo").sort_values("id_tx").reset_index(drop=True)
    pd.testing.assert_frame_equal(f, l)


def test_attribution_inconnue():
    with pytest.raises(ValueError):
        ep_.construire_episodes(TX, "au_hasard")


def test_hors_periode_exclu():
    tx = TX.copy()
    tx.loc[0, "periode"] = "hors_periode"
    ep = ep_.construire_episodes(tx)
    assert 0 not in set(ep["id_tx"])


def test_regle_passerelle_et_raison():
    ep = ep_.construire_episodes(TX)
    regle = ep_.Passerelle(part_montant=0.5, part_ressortie=80, part_delai=1.0)
    s = ep_.seuils(ep, regle)
    marque = ep_.marquer(ep, regle, s)
    assert marque[ep["id_tx"] == 0].all() and not marque[ep["id_tx"] == 1].any()
    score = ep_.score_comptes(ep, marque, "nombre")
    assert list(score.index) == ["B"] and 1 <= score["B"] < 2
    part = ep_.score_comptes(ep, marque, "part")
    assert part["B"] == pytest.approx(0.5, abs=1e-5)                  # 1 entrée passerelle sur 2
    assert ep_.score_comptes(ep, marque, "plus_gros")["B"] == pytest.approx(100)
    phrase = ep_.raison(ep[ep["id_tx"] == 0].iloc[0], regle)
    assert phrase.startswith("Le 01/09 à 10h00, a reçu 100 $ de A") and "(80 % en 2 h)" in phrase and "2 comptes" in phrase


def test_evaluation():
    etiq = pd.DataFrame({"id_tx": TX["id_tx"], "blanchiment": [True, False, True, False, False],
                         "tentative_id": pd.array([1, pd.NA, 1, pd.NA, pd.NA], dtype="Int32"),
                         "typologie": ["FAN-OUT", None, "FAN-OUT", None, None]})
    pop = ev.population(TX, etiq, "train")
    assert set(pop.index[pop["positif"]]) == {"A", "B", "C"}
    m = ev.metriques(pd.Series({"B": 2.0, "D": 1.0}), pop, part_haut=0.5)
    assert m["comptes"] == 4 and m["positifs"] == 3
    assert m["rappel dans le top 50%"] == pytest.approx(1 / 3)       # top 2 = B (positif), D (négatif)
    tent = ev.tentatives(TX, etiq, "train")
    r = ev.rappel_tentatives(tent, pd.Index(["C"]))
    assert r.loc["TOUTES", ("principale", "retrouvées")] == 1
