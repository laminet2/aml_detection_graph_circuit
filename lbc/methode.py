"""La méthode complète, sans étiquettes : portrait du compte (04) + circuit (05) = score combiné (06).

Une seule fonction, `noter_periode`, enchaîne toutes les étapes pour une période. Elle sert à la
version principale (réglages fixés à l'avance) et aux variantes de sensibilité (un réglage changé
à la fois), et servira telle quelle sur SAML-D (07) et le jeu UEMOA (08).

Aucune étiquette n'est lue ici.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lbc import circuits as C
from lbc import episodes as E
from lbc import profils as P
from lbc import score as S


def noter_periode(tx: pd.DataFrame, episodes: pd.DataFrame, liens: pd.DataFrame, periode: str,
                  regle: E.Passerelle, seuils: dict, exclus=(), part_suspects: float = 0.01,
                  n_classes: int = 5, etapes_max: int = 6) -> dict:
    """Tous les scores sans étiquette d'une période.

    tx       : transactions pivot (colonnes du portrait : voir lbc.profils.profil)
    episodes : épisodes (lbc.episodes.construire_episodes), avec id_tx
    liens    : liens entrée → sortie (lbc.episodes.construire_liens), même convention que les épisodes
    regle, seuils : règle passerelle fixée à la main (variables de passage et entrées relais)
    exclus   : comptes écartés du graphe (les géants)
    Renvoie un dictionnaire : portrait, pairs, q_compte, score_compte, t, l, circuit, q_circuit,
    score_circuit, score_combine (q_… : part des pairs au moins aussi extrêmes, variable par variable).
    """
    portrait = P.profil(tx, episodes, periode, regle, seuils)
    pairs = P.classes_de_pairs(portrait, n_classes)
    q_compte = S.queues(portrait, pairs)                     # part des pairs au moins aussi extrêmes
    score_compte = (-np.log(q_compte)).sum(axis=1).rename("score")
    relais = episodes.loc[E.marquer(episodes, regle, seuils), "id_tx"]
    t = C.transactions_du_graphe(tx, periode, exclus)
    l = C.liens_du_graphe(liens, relais, t)
    circuit = C.variables(t, l, score_compte, part_suspects, etapes_max)
    q_circuit = S.queues(circuit, pairs)
    score_circuit = (-np.log(q_circuit)).sum(axis=1).rename("score")
    return {
        "portrait": portrait, "pairs": pairs, "q_compte": q_compte, "score_compte": score_compte,
        "t": t, "l": l, "circuit": circuit, "q_circuit": q_circuit, "score_circuit": score_circuit,
        "score_combine": S.combiner(score_compte, score_circuit),
    }


def raisons_combinees(compte: str, r: dict, n: int = 3, devise: str = "$") -> str:
    """Les `n` variables (portrait ou circuit) où le compte est le plus extrême par rapport à ses pairs."""
    p = r["portrait"].loc[[compte]].join(r["circuit"].reindex([compte]))
    q = r["q_compte"].loc[[compte]].join(r["q_circuit"].reindex([compte]).fillna(1.0))
    return S.raisons(compte, p, q, n=n, devise=devise)
