"""Quatre méthodes non supervisées pour noter les comptes à partir de leur portrait (lbc.profils)
ou de leurs variables de circuit (lbc.circuits).

- queues orientées (idée d'ECOD) : pour chaque variable, à quel point le compte est extrême **dans
  le sens suspect**, mesuré par la part des comptes (ou des pairs) au moins aussi extrêmes ;
  le score additionne -log(cette part). Explicable variable par variable.
- Isolation Forest : un compte anormal est isolé en peu de coupes au hasard.
- LOF : un compte anormal est dans une zone moins peuplée que celle de ses voisins.
- kNN : un compte anormal est loin de ses k plus proches voisins.

Aucune étiquette n'est lue ici. Plus le score est élevé, plus le compte est suspect.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.neighbors import LocalOutlierFactor, NearestNeighbors

from lbc.circuits import VARIABLES_CIRCUIT
from lbc.profils import VARIABLES as VARIABLES_COMPTE

# Sens suspect et phrase de chaque variable : portrait du compte (04) et circuit (05)
VARIABLES = {**VARIABLES_COMPTE, **VARIABLES_CIRCUIT}

METHODES = ("queues", "isolation_forest", "lof", "knn")


def _utiles(p: pd.DataFrame) -> list[str]:
    """Variables renseignées et non constantes."""
    return [c for c in p.columns if p[c].notna().any() and p[c].nunique(dropna=True) > 1]


def _groupes(p: pd.DataFrame, pairs: pd.Series | None) -> pd.Series:
    return pairs.reindex(p.index) if pairs is not None else pd.Series("tous", index=p.index)


def queues(p: pd.DataFrame, pairs: pd.Series | None = None) -> pd.DataFrame:
    """Part des comptes (du même groupe de pairs) au moins aussi extrêmes, dans le sens suspect.

    1 = pas extrême du tout ; 0,001 = seul 0,1 % des pairs fait autant. Valeur manquante = 1.
    """
    grp = _groupes(p, pairs)
    q = {}
    for c in _utiles(p):
        haut = VARIABLES[c][1] == "haut"
        x = p[c]
        r = x.groupby(grp).rank(ascending=not haut, method="max")    # nb de pairs au moins aussi extrêmes
        n = x.groupby(grp).transform("count")
        q[c] = (r / n).fillna(1.0)
    return pd.DataFrame(q, index=p.index)


def score_queues(p: pd.DataFrame, pairs: pd.Series | None = None) -> tuple[pd.Series, pd.DataFrame]:
    """Score = somme des -log(part des pairs au moins aussi extrêmes) ; et contribution de chaque variable."""
    q = queues(p, pairs)
    contrib = -np.log(q)
    return contrib.sum(axis=1).rename("score"), contrib


def preparer(p: pd.DataFrame, pairs: pd.Series | None = None) -> np.ndarray:
    """Matrice pour Isolation Forest, LOF et kNN : chaque variable devient son rang en pourcentage
    (dans le groupe de pairs), entre 0 et 1 ; une valeur manquante prend la valeur la moins suspecte."""
    grp = _groupes(p, pairs)
    cols = {}
    for c in _utiles(p):
        haut = VARIABLES[c][1] == "haut"
        cols[c] = p[c].groupby(grp).rank(pct=True).fillna(0.0 if haut else 1.0)
    return pd.DataFrame(cols, index=p.index).to_numpy(dtype=np.float32)


def score_isolation_forest(X: np.ndarray, index: pd.Index, graine: int = 0) -> pd.Series:
    modele = IsolationForest(n_estimators=200, random_state=graine, n_jobs=-1).fit(X)
    return pd.Series(-modele.score_samples(X), index=index, name="score")


def _reference(n: int, n_ref: int, graine: int) -> np.ndarray:
    """Échantillon de comptes servant de référence (LOF, kNN), pour tenir en mémoire et en temps."""
    rng = np.random.default_rng(graine)
    return np.sort(rng.choice(n, size=min(n_ref, n), replace=False))


def score_lof(X: np.ndarray, index: pd.Index, k: int = 20, n_ref: int = 20_000, graine: int = 0) -> pd.Series:
    ref = _reference(len(X), n_ref, graine)
    modele = LocalOutlierFactor(n_neighbors=k, novelty=True, algorithm="brute", n_jobs=-1).fit(X[ref])
    return pd.Series(-modele.score_samples(X), index=index, name="score")


def score_knn(X: np.ndarray, index: pd.Index, k: int = 20, n_ref: int = 20_000, graine: int = 0) -> pd.Series:
    """Distance moyenne aux k plus proches comptes de l'échantillon de référence (soi-même exclu)."""
    ref = _reference(len(X), n_ref, graine)
    nn = NearestNeighbors(n_neighbors=k + 1, algorithm="brute", n_jobs=-1).fit(X[ref])
    dist, _ = nn.kneighbors(X)
    dans_ref = np.zeros(len(X), dtype=bool)
    dans_ref[ref] = True
    d = np.where(dans_ref[:, None], dist[:, 1:], dist[:, :-1])     # un compte de la référence s'ignore lui-même
    return pd.Series(d.mean(axis=1), index=index, name="score")


def combiner(*scores: pd.Series) -> pd.Series:
    """Somme des points de plusieurs scores « queues » (un compte absent d'un score y vaut 0)."""
    total = pd.concat(scores, axis=1).fillna(0.0).sum(axis=1)
    return total.rename("score")


def meilleur_rang(*scores: pd.Series) -> pd.Series:
    """Pour chaque compte, le meilleur de ses rangs en pourcentage (1 = le plus suspect de la liste)."""
    rangs = pd.concat([s.rank(pct=True) for s in scores], axis=1).fillna(0.0)
    return rangs.max(axis=1).rename("score")


def noter(p: pd.DataFrame, methode: str, pairs: pd.Series | None = None, graine: int = 0) -> pd.Series:
    """Score de chaque compte du portrait `p` avec la méthode demandée."""
    if methode == "queues":
        return score_queues(p, pairs)[0]
    X = preparer(p, pairs)
    if methode == "isolation_forest":
        return score_isolation_forest(X, p.index, graine)
    if methode == "lof":
        return score_lof(X, p.index, graine=graine)
    if methode == "knn":
        return score_knn(X, p.index, graine=graine)
    raise ValueError(f"méthode inconnue : {methode}")


# ------------------------------------------------------------------------------------------------
# Raisons en phrases
# ------------------------------------------------------------------------------------------------
def _valeur(x: float, fmt: str, devise: str) -> str:
    def nombre(v, dec=0):
        return f"{v:,.{dec}f}".replace(",", " ").replace(".", ",")
    if fmt == "n":
        return nombre(x)
    if fmt == "m":
        return f"{nombre(x)} {devise}"
    if fmt == "p":
        return f"{x:.0%}".replace("%", " %")
    if fmt == "h":
        return f"{x * 60:.0f} min" if x < 1 else (f"{nombre(x)} h" if x < 48 else f"{nombre(x / 24, 1)} jours")
    return nombre(x, 2)


def raisons(compte: str, p: pd.DataFrame, q: pd.DataFrame, n: int = 3, devise: str = "$") -> str:
    """Phrase à trous : les `n` variables où le compte est le plus extrême par rapport à ses pairs.

    p : portrait ; q : sortie de `queues` (part des pairs au moins aussi extrêmes).
    """
    qc = q.loc[compte].sort_values()
    morceaux = []
    for var, part in qc.head(n).items():
        if part >= 0.5:
            break
        _, _, phrase, fmt, comparatif = VARIABLES[var]
        x = part * 100                                   # % des pairs au moins aussi extrêmes (lui compris)
        pct = (f"{x:.0f}" if x >= 10 else f"{x:.1f}" if x >= 1 else f"{x:.2f}").replace(".", ",")
        rarete = (f"seuls {pct} % de ses pairs en font autant" if x >= 0.01
                  else "moins de 0,01 % de ses pairs en font autant")
        valeur = _valeur(p.at[compte, var], fmt, devise)
        morceaux.append(f"{phrase.format(v=valeur)} ({rarete})")
    if not morceaux:
        return "Aucune variable nettement extrême."
    return "Classé suspect surtout parce qu'il " + " ; ".join(morceaux) + "."
