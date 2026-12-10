"""SAML-D (Oztas et al., 2023) -> modèle pivot.

Décisions (voir notebook 02) :
- compte = numéro seul : le jeu ne donne pas de banque. Le pays n'entre pas dans la clé :
  c'est un attribut de la **transaction** (un même compte apparaît « UK » pour ses espèces et
  « Morocco » pour ses envois transfrontaliers) ;
- un seul montant, déjà exprimé en livres sterling quelle que soit la devise (même médiane
  pour toutes les devises) : montant_ref = Amount, montants payé / reçu laissés vides ;
- `Laundering_type` est une étiquette déguisée : rangée avec les étiquettes, jamais dans le pivot ;
- découpage : train avant le 1er mars 2023, test ensuite (part de blanchiment stable).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from lbc import pivot
from lbc.import_donnees import DOSSIER_BRUT

JEU = "saml_d"
DEVISE_REF = "UK pounds"
COUPURE = "2023-03-01"
FIN = None

FAMILLE = {
    "ACH": "virement", "Cross-border": "virement", "Cheque": "cheque",
    "Credit card": "carte", "Debit card": "carte",
    "Cash Deposit": "especes", "Cash Withdrawal": "especes",
}


def lire_brut() -> pd.DataFrame:
    return pd.read_parquet(DOSSIER_BRUT / JEU / "SAML-D.parquet")


def horodatage(date: pd.Series, heure: pd.Series) -> pd.Series:
    """Date (jour) + heure « HH:MM:SS » écrite en texte -> date-heure.

    On découpe le texte en heures, minutes, secondes plutôt que d'appeler pd.to_timedelta,
    cinq fois plus lent sur 9,5 millions de lignes.
    """
    secondes = (heure.str.slice(0, 2).astype("int32") * 3600
                + heure.str.slice(3, 5).astype("int32") * 60
                + heure.str.slice(6, 8).astype("int32"))
    return pd.to_datetime(date).astype("datetime64[us]") + pd.to_timedelta(secondes, unit="s")


def transactions_pivot(brut: pd.DataFrame) -> pd.DataFrame:
    """Transactions SAML-D au format pivot, triées dans le temps. Aucune étiquette ici."""
    n = len(brut)
    vide_texte = pd.Series(pd.NA, index=brut.index, dtype="str")
    vide_reel = np.full(n, np.nan)
    tx = pd.DataFrame({
        "id_tx": np.arange(n, dtype="int64"),
        "horodatage": horodatage(brut["Date"], brut["Time"]),
        "compte_emetteur": brut["Sender_account"],
        "compte_destinataire": brut["Receiver_account"],
        "banque_emetteur": vide_texte,
        "banque_destinataire": vide_texte,
        "pays_emetteur": brut["Sender_bank_location"].astype("category"),
        "pays_destinataire": brut["Receiver_bank_location"].astype("category"),
        "montant_paye": vide_reel,
        "devise_paiement": brut["Payment_currency"].astype("category"),
        "montant_recu": vide_reel,
        "devise_reception": brut["Received_currency"].astype("category"),
        "montant_ref": brut["Amount"],
        "format_paiement": brut["Payment_type"].astype("category"),
        "famille_paiement": pd.Categorical(brut["Payment_type"].map(FAMILLE), categories=pivot.FAMILLES),
        "auto_virement": (brut["Sender_account"] == brut["Receiver_account"]).to_numpy(),
        "change_devise": (brut["Payment_currency"] != brut["Received_currency"]).to_numpy(),
        "transfrontalier": (brut["Sender_bank_location"] != brut["Receiver_bank_location"]).astype("boolean"),
    })
    tx["periode"] = pivot.periode(tx["horodatage"], COUPURE, FIN)
    tx = tx.sort_values(["horodatage", "id_tx"], kind="stable", ignore_index=True)
    return pivot.ordonner(tx)


def etiquettes(brut: pd.DataFrame) -> pd.DataFrame:
    """Étiquettes : blanchiment oui/non et typologie (normale ou non). Pas de tentatives dans ce jeu."""
    return pd.DataFrame({
        "id_tx": np.arange(len(brut), dtype="int64"),
        "blanchiment": brut["Is_laundering"].to_numpy() == 1,
        "tentative_id": pd.array([pd.NA] * len(brut), dtype="Int32"),
        "typologie": brut["Laundering_type"].astype("category"),
    })


def infos_manifeste() -> dict:
    return {
        "source": "SAML-D (Kaggle, Oztas et al. 2023)",
        "cle_compte": "numéro seul (pas de banque ; le pays est un attribut de la transaction)",
        "devise_ref": DEVISE_REF,
        "montant": "un seul montant, déjà en livres sterling ; montant_paye / montant_recu vides",
        "decoupage": {"train": f"< {COUPURE}", "test": f">= {COUPURE}", "hors_periode": "aucune"},
    }
