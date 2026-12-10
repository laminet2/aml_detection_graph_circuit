"""Modèle pivot : le format commun des transactions, quel que soit le jeu d'origine.

Chaque jeu (AMLworld, SAML-D, plus tard le jeu UEMOA) passe par un « adaptateur »
(lbc/adaptateurs/) qui produit deux tableaux :

- les **transactions pivot** (COLONNES ci-dessous) : tout ce que le score a le droit de voir ;
- les **étiquettes** (ETIQUETTES) : ce qui sert seulement à mesurer, rangé à part.

Les deux tableaux se rejoignent par `id_tx` (numéro de ligne dans le fichier d'origine).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_PIVOT = RACINE / "donnees" / "pivot"

# nom -> (nature, obligatoire, description)
# nature : entier, reel, date, texte, categorie, booleen
COLONNES = {
    "id_tx":               ("entier",    True,  "numéro de ligne dans le fichier d'origine (lien avec les étiquettes)"),
    "horodatage":          ("date",      True,  "date et heure de la transaction"),
    "compte_emetteur":     ("texte",     True,  "identifiant du compte qui paie"),
    "compte_destinataire": ("texte",     True,  "identifiant du compte qui reçoit"),
    "banque_emetteur":     ("texte",     False, "banque du compte qui paie (vide si inconnue)"),
    "banque_destinataire": ("texte",     False, "banque du compte qui reçoit (vide si inconnue)"),
    "pays_emetteur":       ("categorie", False, "pays de la banque côté émetteur, pour CETTE transaction"),
    "pays_destinataire":   ("categorie", False, "pays de la banque côté destinataire, pour CETTE transaction"),
    "montant_paye":        ("reel",      False, "montant payé, dans la devise de paiement (vide si le jeu ne donne qu'un montant)"),
    "devise_paiement":     ("categorie", True,  "devise de paiement"),
    "montant_recu":        ("reel",      False, "montant reçu, dans la devise de réception (vide si le jeu ne donne qu'un montant)"),
    "devise_reception":    ("categorie", True,  "devise de réception"),
    "montant_ref":         ("reel",      True,  "montant converti dans la devise de référence du jeu"),
    "format_paiement":     ("categorie", True,  "format de paiement, tel qu'écrit dans le jeu d'origine"),
    "famille_paiement":    ("categorie", True,  "famille commune : virement, carte, cheque, especes, crypto, interne"),
    "auto_virement":       ("booleen",   True,  "le compte se paie lui-même (pas un flux entre comptes)"),
    "change_devise":       ("booleen",   True,  "devise de paiement différente de la devise de réception"),
    "transfrontalier":     ("booleen",   False, "pays émetteur différent du pays destinataire (vide si pays inconnus)"),
    "periode":             ("categorie", True,  "train / test / hors_periode (découpage temporel)"),
}

ETIQUETTES = {
    "id_tx":        ("entier",    True,  "lien avec la transaction pivot"),
    "blanchiment":  ("booleen",   True,  "transaction étiquetée blanchiment"),
    "tentative_id": ("entier",    False, "tentative de blanchiment (AMLworld, fichier des schémas), vide sinon"),
    "typologie":    ("categorie", False, "schéma de la tentative (AMLworld) ou Laundering_type (SAML-D)"),
}

FAMILLES = ["virement", "carte", "cheque", "especes", "crypto", "interne"]
PERIODES = ["train", "test", "hors_periode"]


def periode(horodatage: pd.Series, coupure: str, fin: str | None = None) -> pd.Series:
    """Range chaque transaction dans une période.

    - avant `coupure`            -> « train » (on y choisit seuils et poids)
    - de `coupure` à `fin` exclu -> « test »  (on y annonce les résultats)
    - à partir de `fin`          -> « hors_periode » (écarté des deux)
    """
    p = np.where(horodatage < pd.Timestamp(coupure), "train", "test").astype(object)
    if fin is not None:
        p[(horodatage >= pd.Timestamp(fin)).to_numpy()] = "hors_periode"
    return pd.Series(pd.Categorical(p, categories=PERIODES), index=horodatage.index, name="periode")


def _nature(serie: pd.Series) -> str:
    t = serie.dtype
    if isinstance(t, pd.CategoricalDtype):
        return "categorie"
    if pd.api.types.is_bool_dtype(t):
        return "booleen"
    if pd.api.types.is_integer_dtype(t):
        return "entier"
    if pd.api.types.is_float_dtype(t):
        return "reel"
    if pd.api.types.is_datetime64_any_dtype(t):
        return "date"
    if pd.api.types.is_string_dtype(t):
        return "texte"
    return str(t)


def verifier(df: pd.DataFrame, schema: dict = COLONNES) -> list[str]:
    """Contrôle un tableau par rapport au schéma. Renvoie la liste des problèmes (vide = conforme)."""
    problemes = []
    manquantes = [c for c in schema if c not in df.columns]
    en_trop = [c for c in df.columns if c not in schema]
    if manquantes:
        problemes.append(f"colonnes manquantes : {manquantes}")
    if en_trop:
        problemes.append(f"colonnes non prévues : {en_trop}")
    for col, (nature, obligatoire, _) in schema.items():
        if col not in df.columns:
            continue
        vide = df[col].isna().all()
        if not vide and _nature(df[col]) != nature:
            problemes.append(f"{col} : type {_nature(df[col])}, attendu {nature}")
        if obligatoire and df[col].isna().any():
            problemes.append(f"{col} : {int(df[col].isna().sum())} valeurs manquantes (colonne obligatoire)")
    if "id_tx" in df.columns and not df["id_tx"].is_unique and schema is COLONNES:
        problemes.append("id_tx : identifiants en double")
    for col in ("montant_paye", "montant_recu", "montant_ref"):
        if col in df.columns:
            m = df[col].dropna()
            mauvais = ~np.isfinite(m) | (m <= 0)
            if mauvais.any():
                problemes.append(f"{col} : {int(mauvais.sum())} montants nuls, négatifs ou non finis")
    return problemes


def ordonner(df: pd.DataFrame, schema: dict = COLONNES) -> pd.DataFrame:
    """Met les colonnes dans l'ordre du schéma."""
    return df[[c for c in schema if c in df.columns]]


def enregistrer(transactions: pd.DataFrame, etiquettes: pd.DataFrame, jeu: str, infos: dict) -> dict:
    """Écrit pivot/<jeu>_transactions.parquet, pivot/<jeu>_etiquettes.parquet et met à jour le manifeste."""
    for tableau, schema, nom in ((transactions, COLONNES, "transactions"), (etiquettes, ETIQUETTES, "etiquettes")):
        problemes = verifier(tableau, schema)
        if problemes:
            raise ValueError(f"{jeu} / {nom} non conforme : {problemes}")
    DOSSIER_PIVOT.mkdir(parents=True, exist_ok=True)
    chemins = {}
    for tableau, nom in ((transactions, "transactions"), (etiquettes, "etiquettes")):
        chemin = DOSSIER_PIVOT / f"{jeu}_{nom}.parquet"
        tableau.to_parquet(chemin, index=False)
        chemins[nom] = chemin.name
    manifeste_chemin = DOSSIER_PIVOT / "manifeste_pivot.json"
    manifeste = json.loads(manifeste_chemin.read_text(encoding="utf-8")) if manifeste_chemin.exists() else {}
    manifeste[jeu] = {"fichiers": chemins, "lignes": len(transactions), **infos}
    manifeste_chemin.write_text(json.dumps(manifeste, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    return manifeste[jeu]


def lire(jeu: str, colonnes: list[str] | None = None) -> pd.DataFrame:
    """Relit les transactions pivot d'un jeu (éventuellement quelques colonnes seulement)."""
    return pd.read_parquet(DOSSIER_PIVOT / f"{jeu}_transactions.parquet", columns=colonnes)


def lire_etiquettes(jeu: str) -> pd.DataFrame:
    """Relit les étiquettes d'un jeu. À n'utiliser que pour mesurer."""
    return pd.read_parquet(DOSSIER_PIVOT / f"{jeu}_etiquettes.parquet")
