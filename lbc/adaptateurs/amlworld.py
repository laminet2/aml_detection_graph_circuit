"""AMLworld (IBM, HI-Small) -> modèle pivot.

Décisions (voir notebook 02) :
- compte = « banque/numéro » : 8 numéros existent dans deux banques différentes ;
- pas de pays dans ce jeu : pays et transfrontalier restent vides ;
- devise de référence : le dollar US. Les taux sont **lus dans les données** : le simulateur
  applique un taux fixe par devise, visible sur les transactions avec change ;
- découpage : train du 1er au 5 septembre, test du 6 au 10, jours 11-18 hors période
  (il n'y reste que des fins de tentatives, constat A1 du notebook 01).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lbc import pivot
from lbc.import_donnees import DOSSIER_BRUT

JEU = "amlworld"
DEVISE_REF = "US Dollar"
COUPURE = "2022-09-06"   # début de la période de mesure
FIN = "2022-09-11"       # début de la période écartée

FAMILLE = {
    "ACH": "virement", "Wire": "virement", "Cheque": "cheque", "Credit Card": "carte",
    "Cash": "especes", "Bitcoin": "crypto", "Reinvestment": "interne",
}

# Colonnes qui identifient une transaction (pour retrouver les tentatives du fichier des schémas)
CLES = ["Timestamp", "From Bank", "From Account", "To Bank", "To Account", "Amount Paid", "Payment Currency"]


def lire_brut() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Transactions et fichier des schémas, tels que convertis au notebook 00."""
    trans = pd.read_parquet(DOSSIER_BRUT / JEU / "HI-Small_Trans.parquet")
    tentatives = pd.read_parquet(DOSSIER_BRUT / JEU / "HI-Small_Patterns.parquet")
    return trans, tentatives


def taux_de_change(trans: pd.DataFrame, reference: str = DEVISE_REF) -> pd.Series:
    """Valeur d'une unité de chaque devise, en devise de référence, lue dans les transactions avec change.

    Une transaction payée en euros et reçue en dollars donne « reçu / payé » dollars pour un euro ;
    une transaction payée en dollars et reçue en euros donne « payé / reçu ». On prend la **médiane**
    de toutes ces observations : les petits montants arrondis ne la déplacent pas.
    """
    ch = trans[trans["Payment Currency"] != trans["Receiving Currency"]]
    vers_ref = ch[ch["Receiving Currency"] == reference]
    depuis_ref = ch[ch["Payment Currency"] == reference]
    observations = pd.concat([
        pd.DataFrame({"devise": vers_ref["Payment Currency"].astype(str),
                      "taux": vers_ref["Amount Received"] / vers_ref["Amount Paid"]}),
        pd.DataFrame({"devise": depuis_ref["Receiving Currency"].astype(str),
                      "taux": depuis_ref["Amount Paid"] / depuis_ref["Amount Received"]}),
    ])
    taux = observations.groupby("devise")["taux"].median()
    taux[reference] = 1.0
    devises = set(trans["Payment Currency"].unique()) | set(trans["Receiving Currency"].unique())
    sans_taux = devises - set(taux.index)
    if sans_taux:
        raise ValueError(f"aucun taux observé pour : {sorted(sans_taux)}")
    return taux.sort_values(ascending=False).rename("valeur_en_" + reference.replace(" ", "_"))


def transactions_pivot(trans: pd.DataFrame, taux: pd.Series) -> pd.DataFrame:
    """Transactions AMLworld au format pivot, triées dans le temps. Aucune étiquette ici."""
    n = len(trans)
    tx = pd.DataFrame({
        "id_tx": np.arange(n, dtype="int64"),            # ligne du fichier d'origine
        "horodatage": trans["Timestamp"].to_numpy(),
        "compte_emetteur": trans["From Bank"] + "/" + trans["From Account"],
        "compte_destinataire": trans["To Bank"] + "/" + trans["To Account"],
        "banque_emetteur": trans["From Bank"],
        "banque_destinataire": trans["To Bank"],
        "pays_emetteur": pd.Categorical([None] * n, categories=[]),
        "pays_destinataire": pd.Categorical([None] * n, categories=[]),
        "montant_paye": trans["Amount Paid"],
        "devise_paiement": trans["Payment Currency"].astype("category"),
        "montant_recu": trans["Amount Received"],
        "devise_reception": trans["Receiving Currency"].astype("category"),
        "montant_ref": trans["Amount Paid"] * trans["Payment Currency"].map(taux).astype(float),
        "format_paiement": trans["Payment Format"].astype("category"),
        "famille_paiement": pd.Categorical(trans["Payment Format"].map(FAMILLE), categories=pivot.FAMILLES),
        "transfrontalier": pd.Series(pd.NA, index=trans.index, dtype="boolean"),
    })
    tx["auto_virement"] = tx["compte_emetteur"] == tx["compte_destinataire"]
    tx["change_devise"] = trans["Payment Currency"] != trans["Receiving Currency"]
    tx["periode"] = pivot.periode(tx["horodatage"], COUPURE, FIN)
    tx = tx.sort_values(["horodatage", "id_tx"], kind="stable", ignore_index=True)
    return pivot.ordonner(tx)


def etiquettes(trans: pd.DataFrame, tentatives: pd.DataFrame) -> pd.DataFrame:
    """Étiquettes rangées à part : blanchiment oui/non, et tentative + schéma quand elle est connue."""
    lav = trans.loc[trans["Is Laundering"] == 1, CLES].reset_index(names="id_tx")
    lien = lav.merge(tentatives[CLES + ["tentative_id", "schema"]], on=CLES, how="inner")
    if lien["id_tx"].duplicated().any():
        raise ValueError("une transaction rattachée à deux tentatives")
    e = pd.DataFrame({
        "id_tx": np.arange(len(trans), dtype="int64"),
        "blanchiment": trans["Is Laundering"].to_numpy() == 1,
    })
    e["tentative_id"] = pd.array(pd.Series(lien["tentative_id"].to_numpy(), index=lien["id_tx"])
                                 .reindex(e["id_tx"]).to_numpy(), dtype="Int32")
    e["typologie"] = pd.Categorical(pd.Series(lien["schema"].astype(str).to_numpy(), index=lien["id_tx"])
                                    .reindex(e["id_tx"]).to_numpy())
    return e


def infos_manifeste(taux: pd.Series) -> dict:
    return {
        "source": "IBM AMLworld HI-Small (Kaggle)",
        "cle_compte": "banque/numéro",
        "devise_ref": DEVISE_REF,
        "taux_vers_ref": {k: round(float(v), 8) for k, v in taux.items()},
        "decoupage": {"train": f"< {COUPURE}", "test": f"{COUPURE} -> {FIN} exclu", "hors_periode": f">= {FIN}"},
        "pays": "inconnus (non fournis par le jeu)",
    }
