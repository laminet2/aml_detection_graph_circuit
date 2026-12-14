"""Tests du portrait des comptes (lbc.profils) et des méthodes de score (lbc.score)."""

import numpy as np
import pandas as pd
import pytest

from lbc import episodes as E
from lbc import profils as P
from lbc import score as S


def faire_tx(lignes):
    """lignes : (jour-heure 'JJ HH:MM', émetteur, destinataire, montant, famille)."""
    df = pd.DataFrame(lignes, columns=["quand", "compte_emetteur", "compte_destinataire", "montant_ref",
                                       "famille_paiement"])
    df["horodatage"] = pd.to_datetime("2022-09-" + df["quand"])
    df["id_tx"] = np.arange(len(df))
    df["auto_virement"] = df["compte_emetteur"] == df["compte_destinataire"]
    df["periode"] = "train"
    df["montant_paye"] = df["montant_ref"]
    df["devise_paiement"] = "US Dollar"
    df["change_devise"] = False
    df["transfrontalier"] = pd.array([pd.NA] * len(df), dtype="boolean")
    return df.drop(columns="quand")


# 01/09/2022 est un jeudi ; 03/09 un samedi.
TX = faire_tx([
    ("01 02:00", "A", "B", 1000.0, "especes"),     # nuit, rond
    ("01 03:00", "B", "C", 900.0, "virement"),     # nuit, rond
    ("01 03:30", "B", "D", 100.0, "virement"),     # nuit, rond
    ("03 12:00", "E", "B", 55.5, "carte"),         # week-end
    ("03 12:00", "B", "B", 999.0, "interne"),      # auto-virement : ignoré
])
REGLE = E.Passerelle(part_montant=1.0, part_ressortie=50, part_delai=1.0)


@pytest.fixture
def portrait():
    ep = E.construire_episodes(TX)
    return P.profil(TX, ep, "train", REGLE, E.seuils(ep, REGLE))


def test_profil_compte_b(portrait):
    b = portrait.loc["B"]
    assert b["n_entrees"] == 2 and b["n_sorties"] == 2
    assert b["montant_entrees"] == pytest.approx(1055.5)
    assert b["montant_sorties"] == pytest.approx(1000)
    assert b["equilibre"] == pytest.approx(1000 / 1055.5)
    assert b["n_emetteurs"] == 2 and b["n_destinataires"] == 2
    assert b["part_nuit"] == pytest.approx(3 / 4)
    assert b["part_weekend"] == pytest.approx(1 / 4)
    assert b["part_ronds"] == pytest.approx(3 / 4)
    assert b["part_especes"] == pytest.approx(1 / 4)
    assert b["max_par_heure"] == 2                                # 03h00 et 03h30
    assert b["n_moyens"] == 3
    assert b["part_ressortie"] == pytest.approx(1000 / 1055.5)
    assert b["delai_sortie_h"] == pytest.approx(1)              # 50 % des 1 000 $ ressortis à 03h00
    assert np.isnan(b["part_transfrontalier"])                    # non renseigné dans ce jeu


def test_queues_sens_suspect():
    p = pd.DataFrame({"n_emetteurs": [1, 2, 3, 10], "delai_sortie_h": [100, 50, np.nan, 1]},
                     index=list("wxyz"))
    q = S.queues(p)
    assert q.loc["z", "n_emetteurs"] == pytest.approx(0.25)       # seul à avoir 10 émetteurs
    assert q.loc["w", "n_emetteurs"] == pytest.approx(1.0)
    assert q.loc["z", "delai_sortie_h"] == pytest.approx(1 / 3)   # le plus rapide des 3 renseignés
    assert q.loc["y", "delai_sortie_h"] == 1.0                    # manquant = pas suspect
    score, contrib = S.score_queues(p)
    assert score.idxmax() == "z"
    assert contrib.loc["w"].sum() == 0                            # w : le moins extrême partout


def test_queues_par_pairs():
    p = pd.DataFrame({"n_emetteurs": [1, 5, 50, 100]}, index=list("abcd"))
    pairs = pd.Series(["petits", "petits", "gros", "gros"], index=p.index)
    q = S.queues(p, pairs)
    assert q.loc["b", "n_emetteurs"] == pytest.approx(0.5)        # le plus extrême des petits
    assert q.loc["c", "n_emetteurs"] == pytest.approx(1.0)        # le moins extrême des gros


def test_queues_trouvent_l_extreme():
    rng = np.random.default_rng(0)
    p = pd.DataFrame({"n_emetteurs": rng.poisson(3, 500).astype(float),
                      "part_nuit": rng.uniform(0, 0.2, 500)}, index=[f"c{i}" for i in range(500)])
    p.loc["c0"] = [40.0, 0.95]                                    # extrême sur les deux variables
    assert S.noter(p, "queues").idxmax() == "c0"


def test_distances_trouvent_la_combinaison_rare():
    # Deux variables très liées ; c0 casse le lien (beaucoup d'émetteurs, presque pas d'entrées).
    # Les queues orientées ne le voient pas forcément (aucune valeur n'est record) ; les trois autres oui.
    rng = np.random.default_rng(1)
    x = rng.uniform(0, 100, 1000)
    p = pd.DataFrame({"n_emetteurs": x, "n_entrees": x + rng.normal(0, 1, 1000)},
                     index=[f"c{i}" for i in range(1000)])
    p.loc["c0"] = [95.0, 5.0]
    for m in ("isolation_forest", "lof", "knn"):
        assert S.noter(p, m).rank(ascending=False)["c0"] <= 3, m


def test_raisons():
    p = pd.DataFrame({"n_emetteurs": [1.0, 2, 3, 14], "part_nuit": [0.0, 0, 0, 0.5]}, index=list("abcd"))
    q = S.queues(p)
    phrase = S.raisons("d", p, q)
    assert phrase.startswith("Classé suspect surtout parce qu'il ")
    assert "reçoit de 14 comptes différents (seuls 25 % de ses pairs en font autant)" in phrase
