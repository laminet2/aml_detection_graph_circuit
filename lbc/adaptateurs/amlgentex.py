"""Scénario « inspiré de l'UEMOA » généré avec AMLGentex -> modèle pivot.

Décisions (fixées dans donnees/resultats/scenario_uemoa_a_priori.json, avant génération) :
- date = base_date + numéro du jour (step) ; heure fixée à midi : le générateur ne donne pas d'heure ;
- montant en FCFA (XOF) : montant_ref = amount ;
- les comptes fictifs « source » (-2, salaires) et « puits » (-1, dépenses et retraits) deviennent
  SOURCE_EXTERIEURE et PUITS_EXTERIEUR : leurs transactions sont gardées (ce sont des entrées et
  sorties d'argent réelles pour le client), mais ces deux pseudo-comptes sont écartés du graphe et
  de la population évaluée (liste enregistrée comme les comptes géants d'AMLworld) ;
- les lignes INITALBALANCE (solde de départ) et les montants nuls sont écartés : ce ne sont pas des
  opérations ;
- type CASH -> famille « especes », TRANSFER -> « virement » ;
- découpage : train = jours 0 à 55, test = jours 56 à 111.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lbc import pivot

JEU = "uemoa"
DEVISE_REF = "FCFA (XOF)"
BASE_DATE = "2025-01-06"
COUPURE = "2025-03-03"            # base_date + 56 jours
FIN = None
EXTERIEURS = {-2: "SOURCE_EXTERIEURE", -1: "PUITS_EXTERIEUR"}
FAMILLE = {"TRANSFER": "virement", "CASH": "especes"}
TYPOLOGIES = {1: "fan_out", 2: "fan_in", 3: "cycle", 4: "bipartite", 5: "stack", 6: "random",
              7: "scatter_gather", 8: "gather_scatter"}


def _compte(numeros: pd.Series) -> pd.Series:
    texte = numeros.astype("int64").astype(str)
    for n, nom in EXTERIEURS.items():
        texte = texte.mask(numeros == n, nom)
    return texte.astype("str")


def _garder(brut: pd.DataFrame) -> pd.Series:
    return (brut["type"].astype(str) != "INITALBALANCE") & (brut["amount"] > 0)


def transactions_pivot(brut: pd.DataFrame) -> pd.DataFrame:
    """Transactions du scénario au format pivot, triées dans le temps. Aucune étiquette ici.

    id_tx = numéro de ligne dans le fichier tx_log.parquet d'origine.
    """
    garde = _garder(brut)
    b = brut[garde]
    n = len(b)
    vide_texte = pd.Series(pd.NA, index=b.index, dtype="str")
    devise = pd.Categorical(["XOF"] * n)
    tx = pd.DataFrame({
        "id_tx": b.index.to_numpy().astype("int64"),
        "horodatage": (pd.Timestamp(BASE_DATE) + pd.to_timedelta(b["step"].astype("int64"), unit="D")
                       + pd.Timedelta(hours=12)).astype("datetime64[us]"),
        "compte_emetteur": _compte(b["nameOrig"]),
        "compte_destinataire": _compte(b["nameDest"]),
        "banque_emetteur": b["bankOrig"].astype(str).astype("str"),
        "banque_destinataire": b["bankDest"].astype(str).astype("str"),
        "pays_emetteur": pd.Categorical([pd.NA] * n),
        "pays_destinataire": pd.Categorical([pd.NA] * n),
        "montant_paye": np.full(n, np.nan),
        "devise_paiement": devise,
        "montant_recu": np.full(n, np.nan),
        "devise_reception": devise,
        "montant_ref": b["amount"].astype("float64"),
        "format_paiement": b["type"].astype(str).astype("category"),
        "famille_paiement": pd.Categorical(b["type"].astype(str).map(FAMILLE), categories=pivot.FAMILLES),
        "auto_virement": (b["nameOrig"] == b["nameDest"]).to_numpy(),
        "change_devise": np.zeros(n, dtype=bool),
        "transfrontalier": pd.array([pd.NA] * n, dtype="boolean"),
    })
    del vide_texte
    tx["periode"] = pivot.periode(tx["horodatage"], COUPURE, FIN)
    tx = tx.sort_values(["horodatage", "id_tx"], kind="stable", ignore_index=True)
    return pivot.ordonner(tx)


def etiquettes(brut: pd.DataFrame) -> pd.DataFrame:
    """Étiquettes : blanchiment (isSAR), tentative (patternID) et typologie (modelType 1 à 8)."""
    b = brut[_garder(brut)]
    sar = b["isSAR"].to_numpy() == 1
    tentative = pd.array(np.where(sar, b["patternID"].to_numpy(), -1), dtype="Int32")
    tentative[~sar] = pd.NA
    typo = pd.Series(b["modelType"].map(TYPOLOGIES).to_numpy(), dtype="object")
    typo[~sar] = None
    return pd.DataFrame({
        "id_tx": b.index.to_numpy().astype("int64"),
        "blanchiment": sar,
        "tentative_id": tentative,
        "typologie": typo.astype("category"),
    })


def comptes_exclus() -> pd.DataFrame:
    """Les deux pseudo-comptes extérieurs, à écarter du graphe et de la population évaluée."""
    return pd.DataFrame({"compte": list(EXTERIEURS.values())})


def infos_manifeste() -> dict:
    return {
        "source": "scénario synthétique « inspiré de l'UEMOA », généré avec AMLGentex (voir scenario_uemoa_a_priori.json)",
        "cle_compte": "numéro du générateur ; SOURCE_EXTERIEURE et PUITS_EXTERIEUR = contreparties hors système",
        "devise_ref": DEVISE_REF,
        "montant": "un seul montant, en FCFA ; montant_paye / montant_recu vides",
        "dates": f"jour = {BASE_DATE} + step, heure fixée à midi",
        "decoupage": {"train": f"< {COUPURE}", "test": f">= {COUPURE}", "hors_periode": "aucune"},
    }
