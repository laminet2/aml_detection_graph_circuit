"""Portrait de chaque compte sur une période, calculé sans étiquettes.

Une ligne par compte, une colonne par variable. Chaque variable a un **sens suspect** :
« haut » (une grande valeur est suspecte) ou « bas » (une petite valeur est suspecte). Ce sens
est fixé ici, à l'avance, d'après la connaissance du métier, pas d'après les étiquettes.

Les virements d'un compte vers lui-même et la période « hors_periode » sont exclus.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lbc import episodes as E

# nom : (famille, sens suspect, morceau de phrase, format de la valeur, comparatif)
#   format : « n » nombre, « m » montant, « p » pourcentage, « h » durée en heures, « r » rapport
VARIABLES = {
    "n_entrees":         ("activité", "haut", "a reçu {v} paiements", "n", "plus que"),
    "n_sorties":         ("activité", "haut", "a envoyé {v} paiements", "n", "plus que"),
    "montant_entrees":   ("activité", "haut", "a reçu {v} au total", "m", "plus que"),
    "montant_sorties":   ("activité", "haut", "a envoyé {v} au total", "m", "plus que"),
    "montant_max":       ("activité", "haut", "a fait une opération de {v}", "m", "plus que"),
    "equilibre":         ("activité", "haut", "fait sortir presque autant qu'il reçoit, rapport {v}", "r", "plus que"),
    "part_passerelle":   ("passage", "haut", "fait repasser {v} de ses entrées (règle passerelle)", "p", "plus que"),
    "part_ressortie":    ("passage", "haut", "a fait ressortir {v} de l'argent reçu", "p", "plus que"),
    "delai_sortie_h":    ("passage", "bas", "fait ressortir l'argent reçu en {v} en médiane", "h", "plus vite que"),
    "n_emetteurs":       ("contreparties", "haut", "reçoit de {v} comptes différents", "n", "plus que"),
    "n_destinataires":   ("contreparties", "haut", "envoie à {v} comptes différents", "n", "plus que"),
    "part_ronds":        ("montants", "haut", "utilise des montants ronds dans {v} des cas", "p", "plus que"),
    "dispersion_montants": ("montants", "bas", "fait des montants très semblables, dispersion {v}", "r", "moins que"),
    "part_nuit":         ("temps", "haut", "opère la nuit (0 h-6 h) dans {v} des cas", "p", "plus que"),
    "part_weekend":      ("temps", "haut", "opère le week-end dans {v} des cas", "p", "plus que"),
    "max_par_heure":     ("temps", "haut", "fait jusqu'à {v} opérations en une heure", "n", "plus que"),
    "part_especes":      ("moyens", "haut", "utilise les espèces dans {v} des cas", "p", "plus que"),
    "part_crypto":       ("moyens", "haut", "utilise la cryptomonnaie dans {v} des cas", "p", "plus que"),
    "part_change":       ("moyens", "haut", "change de devise dans {v} des cas", "p", "plus que"),
    "part_transfrontalier": ("moyens", "haut", "opère avec l'étranger dans {v} des cas", "p", "plus que"),
    "n_devises":         ("moyens", "haut", "utilise {v} devises", "n", "plus que"),
    "n_moyens":          ("moyens", "haut", "utilise {v} moyens de paiement", "n", "plus que"),
}


def tableau_variables() -> pd.DataFrame:
    """Les variables du portrait, lisibles (pour le notebook et le rapport)."""
    return pd.DataFrame(
        [(nom, f, s, p.replace("{v}", "…")) for nom, (f, s, p, _, _) in VARIABLES.items()],
        columns=["variable", "famille", "sens suspect", "en phrase"]).set_index("variable")


def _mouvements(tx: pd.DataFrame) -> tuple[pd.DataFrame, pd.Index]:
    """Chaque transaction deux fois : comme entrée du destinataire et comme sortie de l'émetteur.

    Les comptes sont remplacés par des codes entiers (et les indicateurs calculés avant le
    doublement) pour tenir en mémoire sur un PC de 8 Go.
    """
    n = len(tx)
    codes, comptes = pd.factorize(pd.concat([tx["compte_destinataire"], tx["compte_emetteur"]], ignore_index=True))
    codes = codes.astype(np.int32)
    h = tx["horodatage"]
    mo = tx["montant_paye"].fillna(tx["montant_ref"]).to_numpy()
    famille = tx["famille_paiement"].astype(str)
    commun = {
        "montant": tx["montant_ref"].to_numpy(),
        "rond": (mo >= 100) & (np.round(mo, 2) % 100 == 0),
        "nuit": (h.dt.hour < 6).to_numpy(),
        "weekend": (h.dt.day_of_week >= 5).to_numpy(),
        "heure": (h.to_numpy().astype("datetime64[h]").astype(np.int64)).astype(np.int32),
        "especes": (famille == "especes").to_numpy(),
        "crypto": (famille == "crypto").to_numpy(),
        "change": tx["change_devise"].to_numpy(dtype=bool),
        "etranger": tx["transfrontalier"].astype("float32").to_numpy(),
        "famille": pd.factorize(famille)[0].astype(np.int8),
        "devise": pd.factorize(tx["devise_paiement"].astype(str))[0].astype(np.int16),
    }
    m = pd.DataFrame({
        "compte": codes,
        "contrepartie": np.concatenate([codes[n:], codes[:n]]),
        "sens": np.r_[np.zeros(n, np.int8), np.ones(n, np.int8)],
        **{k: np.concatenate([v, v]) for k, v in commun.items()},
    })
    return m, comptes


def profil(tx: pd.DataFrame, episodes: pd.DataFrame, periode: str,
           regle: E.Passerelle, seuils: dict) -> pd.DataFrame:
    """Portrait des comptes actifs dans `periode` (« train » ou « test »).

    tx       : transactions pivot (toutes périodes ; seule `periode` est utilisée)
    episodes : épisodes du notebook 03 (convention gelée) ; on garde ceux dont l'entrée est dans `periode`
    regle, seuils : règle passerelle gelée (pour la variable part_passerelle)
    """
    t = tx[(tx["periode"] == periode) & ~tx["auto_virement"]]
    m, comptes = _mouvements(t)
    del t
    g = m.groupby("compte", sort=True)
    entree = m["sens"].to_numpy() == 0
    ge, gs = m[entree].groupby("compte"), m[~entree].groupby("compte")

    p = pd.DataFrame(index=g.size().index)
    p["n_entrees"] = ge.size()
    p["n_sorties"] = gs.size()
    p["montant_entrees"] = ge["montant"].sum()
    p["montant_sorties"] = gs["montant"].sum()
    p["n_emetteurs"] = ge["contrepartie"].nunique()
    p["n_destinataires"] = gs["contrepartie"].nunique()
    del ge, gs
    zero = ["n_entrees", "n_sorties", "montant_entrees", "montant_sorties", "n_emetteurs", "n_destinataires"]
    p[zero] = p[zero].fillna(0)
    grand = p[["montant_entrees", "montant_sorties"]].max(axis=1)
    p["equilibre"] = np.where(grand > 0, p[["montant_entrees", "montant_sorties"]].min(axis=1) / grand, 0.0)

    stats = g["montant"].agg(["max", "std", "mean", "size"])
    p["montant_max"] = stats["max"]
    p["dispersion_montants"] = (stats["std"] / stats["mean"]).where(stats["size"] >= 3)
    moyennes = g[["rond", "nuit", "weekend", "especes", "crypto", "change", "etranger"]].mean()
    p["part_ronds"] = moyennes["rond"]
    p["part_nuit"] = moyennes["nuit"]
    p["part_weekend"] = moyennes["weekend"]
    p["part_especes"] = moyennes["especes"]
    p["part_crypto"] = moyennes["crypto"]
    p["part_change"] = moyennes["change"]
    p["part_transfrontalier"] = moyennes["etranger"]          # vide si le jeu ne le renseigne pas
    p["n_devises"] = g["devise"].nunique()
    p["n_moyens"] = g["famille"].nunique()
    p["max_par_heure"] = m.groupby(["compte", "heure"]).size().groupby(level=0).max()
    del m, g

    p.index = comptes[p.index]
    p.index.name = "compte"

    # Passage : épisodes dont l'entrée a lieu dans la période
    ep = episodes[episodes["periode"] == periode]
    marque = E.marquer(ep, regle, seuils)
    ge_ep = ep.assign(passerelle=marque.to_numpy()).groupby("compte")
    p["part_passerelle"] = ge_ep["passerelle"].mean()
    p["part_ressortie"] = ge_ep["montant_ressorti"].sum() / ge_ep["montant"].sum()
    p["delai_sortie_h"] = ge_ep[f"delai_{regle.part_ressortie}_h"].median()
    return p[list(VARIABLES)]


def classes_de_pairs(p: pd.DataFrame, n_classes: int = 5) -> pd.Series:
    """Groupe de pairs : comptes de taille d'activité semblable (quantiles du nombre d'opérations)."""
    taille = p["n_entrees"] + p["n_sorties"]
    rang = taille.rank(method="first", pct=True)
    classe = np.minimum((rang * n_classes).astype(int), n_classes - 1)
    bornes = taille.groupby(classe).agg(["min", "max"])
    noms = {c: f"{c + 1}. {int(b['min'])} à {int(b['max'])} opérations" for c, b in bornes.iterrows()}
    return classe.map(noms).rename("pairs")
