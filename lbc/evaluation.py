"""Évaluation d'un classement de comptes, selon les règles fixées au notebook 02.

- population d'une période : comptes actifs dans la période ; au test, on retire les comptes
  « ambigus » (suspects au train seulement) ;
- positif : compte qui touche au moins une transaction de blanchiment dans la période ;
- indicateurs : aire sous la courbe précision-rappel, précision sur les 100 / 500 premiers,
  rappel dans le haut du classement ;
- tentatives (AMLworld) : retrouvée si au moins un de ses comptes est dans le haut du classement.
  Note principale = tentatives présentes dans la période ; note de contrôle = entièrement dedans.

Seul ce module lit les étiquettes.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score


def _comptes_de(tx: pd.DataFrame) -> pd.Index:
    return pd.Index(pd.concat([tx["compte_emetteur"], tx["compte_destinataire"]]).unique())


def population(tx: pd.DataFrame, etiq: pd.DataFrame, periode: str) -> pd.DataFrame:
    """Comptes évalués dans une période, avec leur statut positif / négatif.

    Au test, les comptes suspects au train seulement sont retirés (ni positifs ni négatifs).
    """
    lav_ids = etiq.loc[etiq["blanchiment"], "id_tx"]
    dans = tx[tx["periode"] == periode]
    actifs = _comptes_de(dans)
    positifs = _comptes_de(dans[dans["id_tx"].isin(lav_ids)])
    pop = pd.DataFrame({"positif": actifs.isin(positifs)}, index=actifs)
    pop.index.name = "compte"
    if periode == "test":
        train = tx[tx["periode"] == "train"]
        suspects_train = _comptes_de(train[train["id_tx"].isin(lav_ids)])
        ambigus = suspects_train.difference(positifs)
        pop = pop[~pop.index.isin(ambigus)]
    return pop


def classement(score: pd.Series, pop: pd.DataFrame) -> pd.DataFrame:
    """Score de chaque compte de la population (0 si absent), trié du plus suspect au moins suspect."""
    c = pop.copy()
    c["score"] = score.reindex(c.index).fillna(0.0).to_numpy()
    return c.sort_values("score", ascending=False, kind="stable")


def metriques(score: pd.Series, pop: pd.DataFrame, part_haut: float = 0.01) -> dict:
    """Indicateurs d'un classement. `part_haut` : taille du « haut du classement » (1 % des comptes)."""
    c = classement(score, pop)
    y = c["positif"].to_numpy()
    s = c["score"].to_numpy()
    n_haut = max(1, int(round(len(c) * part_haut)))
    signales = s > 0
    def prec(k):
        top = slice(0, k)
        return float((y[top] & signales[top]).sum() / k)
    return {
        "comptes": len(c),
        "positifs": int(y.sum()),
        "hasard (part de positifs)": float(y.mean()),
        "aire précision-rappel": float(average_precision_score(y, s)) if y.any() else np.nan,
        "précision 100 premiers": prec(100),
        "précision 500 premiers": prec(500),
        f"rappel dans le top {part_haut:.0%}": float((y[:n_haut] & signales[:n_haut]).sum() / max(y.sum(), 1)),
        "comptes signalés (score > 0)": int(signales.sum()),
    }


def haut_du_classement(score: pd.Series, pop: pd.DataFrame, part_haut: float = 0.01) -> pd.Index:
    """Comptes du haut du classement (1 % par défaut) ayant un score strictement positif."""
    c = classement(score, pop)
    n_haut = max(1, int(round(len(c) * part_haut)))
    haut = c.iloc[:n_haut]
    return haut.index[haut["score"] > 0]


def tentatives(tx: pd.DataFrame, etiq: pd.DataFrame, periode: str) -> pd.DataFrame:
    """Tentatives présentes dans la période : leurs comptes (dans la période) et si elles y sont entièrement."""
    e = etiq.loc[etiq["tentative_id"].notna(), ["id_tx", "tentative_id", "typologie"]]
    e = e.merge(tx[["id_tx", "periode", "compte_emetteur", "compte_destinataire"]], on="id_tx")
    presentes = e.loc[e["periode"] == periode, "tentative_id"].unique()
    e = e[e["tentative_id"].isin(presentes)]
    entiere = e.groupby("tentative_id")["periode"].apply(lambda p: (p == periode).all())
    dans = e[e["periode"] == periode]
    comptes = pd.concat([
        dans[["tentative_id", "compte_emetteur"]].set_axis(["tentative_id", "compte"], axis=1),
        dans[["tentative_id", "compte_destinataire"]].set_axis(["tentative_id", "compte"], axis=1),
    ]).drop_duplicates()
    typo = e.drop_duplicates("tentative_id").set_index("tentative_id")["typologie"].astype(str)
    return pd.DataFrame({"typologie": typo, "entiere": entiere,
                         "comptes": comptes.groupby("tentative_id")["compte"].agg(list)})


def rappel_tentatives(tent: pd.DataFrame, haut: pd.Index) -> pd.DataFrame:
    """Rappel par schéma : note principale (toutes les tentatives de la période) et note de contrôle
    (entièrement dans la période). Une tentative est retrouvée si un de ses comptes est dans `haut`."""
    haut = set(haut)
    t = tent.assign(retrouvee=tent["comptes"].apply(lambda cs: any(c in haut for c in cs)))
    def resume(d):
        return pd.Series({"tentatives": len(d), "retrouvées": int(d["retrouvee"].sum()),
                          "rappel": d["retrouvee"].mean() if len(d) else np.nan})
    principal = t.groupby("typologie").apply(resume, include_groups=False)
    principal.loc["TOUTES"] = resume(t)
    controle = t[t["entiere"]].groupby("typologie").apply(resume, include_groups=False)
    controle.loc["TOUTES"] = resume(t[t["entiere"]])
    return pd.concat({"principale": principal, "contrôle (entièrement dans la période)": controle}, axis=1)


def roles_positifs(tx: pd.DataFrame, etiq: pd.DataFrame, periode: str, pop: pd.DataFrame) -> pd.Series:
    """Rôle de chaque compte positif dans le blanchiment de la période : relais (reçoit et envoie de
    l'argent sale), reçoit seulement, envoie seulement."""
    t = tx[(tx["periode"] == periode) & ~tx["auto_virement"]]
    lav = t[t["id_tx"].isin(etiq.loc[etiq["blanchiment"], "id_tx"])]
    recoit, envoie = set(lav["compte_destinataire"]), set(lav["compte_emetteur"])
    positifs = pop.index[pop["positif"]]
    est_r, est_e = positifs.isin(list(recoit)), positifs.isin(list(envoie))
    return pd.Series(np.select([est_r & est_e, est_r], ["relais (reçoit et renvoie)", "reçoit seulement"],
                               "envoie seulement"), index=positifs, name="rôle")


def rappel_par_role(roles: pd.Series, haut: pd.Index) -> pd.DataFrame:
    """Part des comptes positifs de chaque rôle présents dans le haut du classement."""
    r = pd.DataFrame({"comptes positifs": roles.value_counts(),
                      "retrouvés": roles[roles.index.isin(haut)].value_counts()}).fillna(0).astype(int)
    r["rappel"] = r["retrouvés"] / r["comptes positifs"]
    return r


def rappel_typologies(tx: pd.DataFrame, etiq: pd.DataFrame, periode: str, haut: pd.Index,
                      pop: pd.DataFrame) -> pd.DataFrame:
    """Rappel par typologie au niveau du compte : part des comptes positifs de chaque typologie
    (ou « hors schéma ») présents dans le haut du classement."""
    lav = etiq.loc[etiq["blanchiment"], ["id_tx", "typologie"]].merge(
        tx.loc[tx["periode"] == periode, ["id_tx", "compte_emetteur", "compte_destinataire"]], on="id_tx")
    lav["typologie"] = lav["typologie"].astype(object).fillna("hors schéma")
    comptes = pd.concat([
        lav[["typologie", "compte_emetteur"]].set_axis(["typologie", "compte"], axis=1),
        lav[["typologie", "compte_destinataire"]].set_axis(["typologie", "compte"], axis=1),
    ]).drop_duplicates()
    comptes = comptes[comptes["compte"].isin(pop.index)]
    comptes["retrouve"] = comptes["compte"].isin(set(haut))
    r = comptes.groupby("typologie")["retrouve"].agg(comptes="size", retrouvés="sum")
    r["rappel"] = r["retrouvés"] / r["comptes"]
    return r.sort_values("comptes", ascending=False)
