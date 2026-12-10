"""Rapport de complétude et bilan du découpage temporel, sur les tableaux pivot.

Les fonctions travaillent sur les transactions pivot (et, pour ce qui touche au blanchiment,
sur les étiquettes rangées à part). Elles ne modifient rien : elles comptent.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from lbc import pivot


def doublons_exacts(chemin_parquet: Path) -> int:
    """Nombre de lignes du fichier d'origine qui ont au moins une copie strictement identique.

    Calcul confié à Polars : sur 9,5 millions de lignes, il compare toutes les colonnes en
    quelques secondes, là où pandas met plus d'une minute.
    """
    import polars as pl

    return int(pl.scan_parquet(chemin_parquet).select(pl.struct(pl.all()).is_duplicated().sum()).collect().item())


def codes_comptes(tx: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, pd.Index]:
    """Remplace chaque identifiant de compte par un entier (0, 1, 2…), plus rapide à compter.

    Renvoie (codes émetteurs, codes destinataires, comptes) avec comptes[code] = identifiant.
    """
    codes, comptes = pd.factorize(pd.concat([tx["compte_emetteur"], tx["compte_destinataire"]],
                                            ignore_index=True))
    n = len(tx)
    return codes[:n], codes[n:], pd.Index(comptes)


def activite_comptes(tx: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par compte : transactions émises, reçues, total (un auto-virement compte une fois)."""
    em, de, comptes = codes_comptes(tx)
    auto = tx["auto_virement"].to_numpy()
    emises = np.bincount(em, minlength=len(comptes))
    recues = np.bincount(de, minlength=len(comptes))
    auto_n = np.bincount(em[auto], minlength=len(comptes))
    return pd.DataFrame({"compte": comptes, "emises": emises, "recues": recues,
                         "total": emises + recues - auto_n})


def completude(tx: pd.DataFrame, etiq: pd.DataFrame, doublons: int) -> pd.Series:
    """Rapport de complétude d'un jeu : une valeur par contrôle (texte prêt à afficher)."""
    def nb(x):
        return f"{x:,}".replace(",", " ")

    def pc(x):
        return f"{x:.2%}".replace(".", ",")

    n = len(tx)
    obligatoires = [c for c, (_, oblig, _) in pivot.COLONNES.items() if oblig]
    facultatives_vides = [c for c, (_, oblig, _) in pivot.COLONNES.items() if not oblig and tx[c].isna().all()]
    _, _, comptes = codes_comptes(tx)
    montants = tx["montant_ref"]
    lav = etiq["blanchiment"]
    conforme = pivot.verifier(tx)
    return pd.Series({
        "transactions": nb(n),
        "début": f"{tx['horodatage'].min():%d/%m/%Y %H:%M}",
        "fin": f"{tx['horodatage'].max():%d/%m/%Y %H:%M}",
        "comptes": nb(len(comptes)),
        "conforme au schéma pivot": "oui" if not conforme else "; ".join(conforme),
        "valeurs manquantes (colonnes obligatoires)": nb(int(tx[obligatoires].isna().sum().sum())),
        "colonnes facultatives vides (info absente du jeu)": ", ".join(facultatives_vides) or "aucune",
        "lignes en double exact (fichier d'origine)": nb(doublons),
        "montants nuls, négatifs ou non finis": nb(int((~np.isfinite(montants) | (montants <= 0)).sum())),
        "montant_ref : médiane": f"{montants.median():,.2f}".replace(",", " ").replace(".", ","),
        "montant_ref : maximum": f"{montants.max():,.0f}".replace(",", " "),
        "auto-virements": f"{nb(int(tx['auto_virement'].sum()))} ({pc(tx['auto_virement'].mean())})",
        "change de devise": pc(tx["change_devise"].mean()),
        "transfrontalier": "inconnu" if tx["transfrontalier"].isna().all() else pc(tx["transfrontalier"].mean()),
        "transactions hors période": nb(int((tx["periode"] == "hors_periode").sum())),
        "transactions de blanchiment": f"{nb(int(lav.sum()))} ({pc(lav.mean())})",
        "… rattachées à une tentative": (nb(int(etiq["tentative_id"].notna().sum()))
                                         if etiq["tentative_id"].notna().any() else "sans objet"),
        "typologie renseignée": pc(etiq["typologie"].notna().mean()),
    }, name="valeur")


def comptes_suspects(tx: pd.DataFrame, etiq: pd.DataFrame) -> pd.DataFrame:
    """Pour chaque compte suspect : dans quelle(s) période(s) il touche une transaction de blanchiment.

    Une ligne par compte suspect, une colonne vrai/faux par période.
    """
    lav = tx[tx["id_tx"].isin(etiq.loc[etiq["blanchiment"], "id_tx"])]
    pile = pd.concat([
        lav[["compte_emetteur", "periode"]].set_axis(["compte", "periode"], axis=1),
        lav[["compte_destinataire", "periode"]].set_axis(["compte", "periode"], axis=1),
    ])
    return (pd.crosstab(pile["compte"], pile["periode"]).reindex(columns=pivot.PERIODES, fill_value=0) > 0)


def bilan_periodes(tx: pd.DataFrame, etiq: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par période : volume, dates, blanchiment, comptes actifs et comptes suspects."""
    em, de, comptes = codes_comptes(tx)
    lav = tx["id_tx"].isin(etiq.loc[etiq["blanchiment"], "id_tx"]).to_numpy()
    suspects = comptes_suspects(tx, etiq)
    lignes = []
    for p in pivot.PERIODES:
        m = (tx["periode"] == p).to_numpy()
        actifs = np.zeros(len(comptes), dtype=bool)
        actifs[em[m]] = True
        actifs[de[m]] = True
        lignes.append({
            "periode": p,
            "transactions": int(m.sum()),
            "debut": tx.loc[m, "horodatage"].min(),
            "fin": tx.loc[m, "horodatage"].max(),
            "tx_blanchiment": int(lav[m].sum()),
            "comptes_actifs": int(actifs.sum()),
            "comptes_suspects": int(suspects[p].sum()),
        })
    b = pd.DataFrame(lignes).set_index("periode")
    b["part_suspects_%"] = (b["comptes_suspects"] / b["comptes_actifs"] * 100).round(3)
    return b


def tentatives_par_periode(tx: pd.DataFrame, etiq: pd.DataFrame) -> pd.DataFrame:
    """Pour chaque tentative : nombre de ses transactions dans chaque période, et si la coupure la traverse."""
    e = etiq.loc[etiq["tentative_id"].notna(), ["id_tx", "tentative_id", "typologie"]]
    e = e.merge(tx[["id_tx", "periode"]], on="id_tx")
    t = pd.crosstab([e["tentative_id"], e["typologie"]], e["periode"]).reindex(columns=pivot.PERIODES,
                                                                            fill_value=0)
    t["periodes_touchees"] = (t[pivot.PERIODES] > 0).sum(axis=1)
    return t.reset_index()
