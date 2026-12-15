"""Tests du suivi de l'argent d'un compte au suivant (lbc.episodes.construire_liens, lbc.circuits)."""

import numpy as np
import pandas as pd
import pytest

from lbc import circuits as C
from lbc import episodes as E
from lbc import score as S


def faire_tx(lignes):
    """lignes : (heure 'JJ HH:MM', émetteur, destinataire, montant)."""
    df = pd.DataFrame(lignes, columns=["quand", "compte_emetteur", "compte_destinataire", "montant_ref"])
    df["horodatage"] = pd.to_datetime("2022-09-" + df["quand"])
    df["id_tx"] = np.arange(len(df))
    df["auto_virement"] = df["compte_emetteur"] == df["compte_destinataire"]
    df["periode"] = "train"
    return df.drop(columns="quand")


def test_liens_premier_entre_premier_sorti():
    # B reçoit 100 puis 50 ; envoie 80 (payés par les 100) puis 40 (20 sur les 100, 20 sur les 50)
    tx = faire_tx([("01 10:00", "A", "B", 100.0), ("01 11:00", "A", "B", 50.0),
                   ("01 12:00", "B", "C", 80.0), ("01 15:00", "B", "D", 40.0)])
    l = E.construire_liens(tx).sort_values(["id_tx_entree", "id_tx_sortie"]).reset_index(drop=True)
    assert l[["id_tx_entree", "id_tx_sortie"]].values.tolist() == [[0, 2], [0, 3], [1, 3]]
    assert l["montant"].tolist() == pytest.approx([80, 20, 20])
    assert l["delai_h"].tolist() == pytest.approx([2, 5, 4])
    assert (l["relais"] == "B").all()


# Un circuit A -> B -> C -> D -> A : chaque compte fait repasser l'argent reçu, A le récupère.
# E -> F est un paiement isolé.
CIRCUIT = faire_tx([
    ("01 10:00", "A", "B", 100.0),
    ("01 11:00", "B", "C", 90.0),     # B fait ressortir 90 % des 100 reçus : relais
    ("01 12:00", "C", "D", 85.0),     # C : 94 % : relais
    ("01 13:00", "D", "A", 80.0),     # D : 94 % : relais ; A récupère l'argent
    ("01 10:00", "E", "F", 50.0),
])
REGLE = E.Passerelle(part_montant=1.0, part_ressortie=80, part_delai=1.0)


@pytest.fixture
def graphe():
    ep = E.construire_episodes(CIRCUIT)
    relais = ep.loc[E.marquer(ep, REGLE, E.seuils(ep, REGLE)), "id_tx"]
    t = C.transactions_du_graphe(CIRCUIT, "train")
    l = C.liens_du_graphe(E.construire_liens(CIRCUIT), relais, t)
    return t, l


def test_liens_du_circuit(graphe):
    t, l = graphe
    assert sorted(zip(l["origine"], l["relais"], l["arrivee"])) == [
        ("A", "B", "C"), ("B", "C", "D"), ("C", "D", "A")]


def test_chemins_amont_aval(graphe):
    t, l = graphe
    ch = C.chemins(len(t), l)
    assert ch["amont"].tolist() == [0, 1, 2, 3, 0]     # A->B, B->C, C->D, D->A, E->F
    assert ch["aval"].tolist() == [3, 2, 1, 0, 0]
    assert ch.attrs["converge"]


def test_variables_du_circuit(graphe):
    t, l = graphe
    score_04 = pd.Series({"A": 1.0, "B": 1.0, "C": 1.0, "D": 10.0, "E": 1.0, "F": 1.0})   # seul D est suspect
    v = C.variables(t, l, score_04)
    assert v.loc[["A", "B", "C", "D", "F"], "relais_en_amont"].tolist() == [3, 0, 1, 2, 0]
    assert v.loc[["A", "B", "C", "D", "E"], "relais_en_aval"].tolist() == [3, 2, 1, 0, 0]
    assert v.loc[["A", "B", "C", "D", "E", "F"], "longueur_chaine"].tolist() == [4, 4, 4, 4, 0, 0]
    assert v.loc[["A", "B", "C", "D"], "n_emetteurs_relais"].tolist() == [1, 0, 1, 1]
    assert v.loc[["A", "B", "C", "D"], "n_destinataires_relais"].tolist() == [1, 1, 1, 0]
    assert v.loc["A", "n_cycles"] == 1 and v["n_cycles"].sum() == 1      # 4 virements, retour à A
    assert v.loc["A", "n_emetteurs_suspects"] == 1 and v.loc["A", "part_recue_de_suspects"] == pytest.approx(1)
    assert v.loc["C", "n_destinataires_suspects"] == 1 and v.loc["C", "part_envoyee_a_suspects"] == pytest.approx(1)
    assert v.loc["B", "part_recue_de_suspects"] == 0
    assert np.isnan(v.loc["E", "part_recue_de_suspects"])                 # E ne reçoit rien


def test_cycle_limite_en_etapes(graphe):
    t, l = graphe
    assert C.cycles(l, etapes_max=3).empty            # le cycle fait 4 virements
    assert C.cycles(l, etapes_max=4).to_dict() == {"A": 1}


def test_chaine_exemple(graphe):
    t, l = graphe
    ch = C.chaine_exemple(t, l, "C")
    assert list(zip(ch["compte_emetteur"], ch["compte_destinataire"])) == [
        ("A", "B"), ("B", "C"), ("C", "D"), ("D", "A")]


def test_raisons_circuit(graphe):
    t, l = graphe
    v = C.variables(t, l, pd.Series({"A": 1.0, "B": 1.0, "C": 1.0, "D": 10.0, "E": 1.0, "F": 1.0}))
    q = S.queues(v)
    phrase = S.raisons("A", v, q)
    assert phrase.startswith("Classé suspect surtout parce qu'il ")
    assert "reçoit de l'argent qui a déjà traversé 3 relais" in phrase


def test_dessins_des_trois_dispositions(graphe):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lbc import graphiques as g

    t, l = graphe
    cycle = C.chaine_exemple(t, l, "A")
    for disposition, centre in (("chaine", None), ("cycle", "A"), ("etoile", "B")):
        fig, ax = plt.subplots()
        g.dessiner_circuit(ax, cycle if disposition != "etoile" else t, disposition, centre=centre, suspects={"D"})
        textes = " ".join(x.get_text() for x in ax.texts)
        if disposition == "etoile":                                  # voisins directs de B : A et C
            assert "A\n1 virement, 100,00 $" in textes and "C\n1 virement, 90,00 $" in textes
            assert "D" not in textes
        else:
            assert all(c in textes for c in "ABCD") and "100,00 $" in textes
        plt.close(fig)
    with pytest.raises(ValueError):
        g.dessiner_circuit(plt.subplots()[1], t, "etoile")       # centre manquant


def test_episodes_et_liens_en_un_passage():
    ep1 = E.construire_episodes(CIRCUIT, "lifo")
    l1 = E.construire_liens(CIRCUIT, "lifo")
    ep2, l2 = E.construire_episodes_et_liens(CIRCUIT, "lifo")
    pd.testing.assert_frame_equal(ep1, ep2)
    pd.testing.assert_frame_equal(l1, l2)


def test_combiner_et_meilleur_rang():
    a = pd.Series({"x": 3.0, "y": 1.0})
    b = pd.Series({"y": 5.0, "z": 2.0})
    assert S.combiner(a, b).to_dict() == {"x": 3.0, "y": 6.0, "z": 2.0}       # absent = 0 point
    r = S.meilleur_rang(a, b)
    assert r["x"] == 1.0 and r["y"] == 1.0 and r["z"] == 0.5


def test_dossiers(graphe):
    t, l = graphe
    # A, B, D sont dans la liste ; A-B (virement direct) et D-A (virement direct) : un dossier ; F seul
    d = C.dossiers(["B", "F", "A", "D"], t)
    assert d["B"] == d["A"] == d["D"] == 0
    assert d["F"] == 1


def test_dessin_libre(graphe):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from lbc import graphiques as g

    t, l = graphe
    fig, ax = plt.subplots()
    g.dessiner_circuit(ax, t, "libre", suspects={"D"})
    assert "100,00 $" in " ".join(x.get_text() for x in ax.texts)
    plt.close(fig)


def test_methode_complete():
    from lbc import methode as M

    tx = CIRCUIT.assign(montant_paye=CIRCUIT["montant_ref"], famille_paiement="virement",
                        devise_paiement="US Dollar", change_devise=False,
                        transfrontalier=pd.array([pd.NA] * len(CIRCUIT), dtype="boolean"))
    ep, liens = E.construire_episodes_et_liens(tx)
    r = M.noter_periode(tx, ep, liens, "train", REGLE, E.seuils(ep, REGLE), n_classes=1)
    assert r["score_combine"].to_dict() == pytest.approx(
        (r["score_compte"] + r["score_circuit"].reindex(r["score_compte"].index).fillna(0)).to_dict())
    assert r["circuit"].loc["A", "n_cycles"] == 1
    assert M.raisons_combinees("A", r).startswith("Classé suspect surtout parce qu'il ")
