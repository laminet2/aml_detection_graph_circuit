"""Calculs descriptifs communs aux deux jeux, en pandas.

Les fonctions reçoivent des DataFrame ou des colonnes (Series) : elles
s'appliquent telles quelles à AMLworld et à SAML-D, dont les colonnes
n'ont pas les mêmes noms.
"""

from __future__ import annotations

import pandas as pd


def compte_amlworld(df: pd.DataFrame, cote: str) -> pd.Series:
    """Identifiant de compte AMLworld : banque + numéro (« 010/8000EBD30 »).

    cote : « From » (émetteur) ou « To » (destinataire).
    Le numéro seul ne suffit pas : deux banques peuvent avoir le même numéro.
    """
    return df[f"{cote} Bank"] + "/" + df[f"{cote} Account"]


def taux_par(df: pd.DataFrame, colonne: str | pd.Series, etiquette: str) -> pd.DataFrame:
    """Tableau croisé : pour chaque modalité de `colonne`, volume et place du blanchiment.

    colonne : un nom de colonne (« Payment Format ») ou une Series calculée
              (par exemple « pays émetteur ≠ pays destinataire »).
    """
    cle = df[colonne] if isinstance(colonne, str) else colonne

    # 1. Regrouper par modalité : nombre de lignes, et somme des étiquettes (0/1),
    #    c'est-à-dire le nombre de transactions de blanchiment.
    t = df.groupby(cle)[etiquette].agg(transactions="size", blanchiment="sum")

    # 2. Ajouter les pourcentages.
    #    t["x"].sum() est le total de toute la colonne ; t["x"] la valeur de la ligne.
    t["part_volume_%"] = (t["transactions"] / t["transactions"].sum() * 100).round(2)
    t["taux_pour_mille"] = (t["blanchiment"] / t["transactions"] * 1000).round(2)
    t["part_blanchiment_%"] = (t["blanchiment"] / t["blanchiment"].sum() * 100).round(1)

    return t.sort_values("transactions", ascending=False).reset_index()


def transactions_par_compte(
    emetteur: pd.Series, destinataire: pd.Series, etiquette: pd.Series
) -> pd.DataFrame:
    """Passe de « une ligne par transaction » à « une ligne par compte ».

    Chaque transaction est vue deux fois : chez son émetteur et chez son
    destinataire. On fabrique donc deux tableaux, on les empile, puis on
    additionne par compte.

    Cas particulier : une transaction d'un compte vers lui-même. Elle est vue
    deux fois chez le même compte ; on ne la compte qu'une fois dans « total »
    et dans « blanchiment » (côté émission).
    """
    # Économie de mémoire : les identifiants de compte sont du texte, lourd à copier et
    # à regrouper. On donne d'abord à chaque compte un numéro (0, 1, 2…) :
    # « comptes » est la liste triée de tous les comptes, et get_indexer donne,
    # pour chaque transaction, la position de son compte dans cette liste.
    comptes = pd.Index(emetteur.unique()).union(pd.Index(destinataire.unique()))
    num_emetteur = comptes.get_indexer(emetteur)
    num_destinataire = comptes.get_indexer(destinataire)

    lab = etiquette.to_numpy().astype("int32")
    pas_auto = (num_emetteur != num_destinataire).astype("int32")

    # Vu par l'émetteur : 1 transaction émise, qui compte dans le total.
    emissions = pd.DataFrame({
        "compte": num_emetteur,
        "emises": 1,
        "recues": 0,
        "total": 1,
        "blanchiment": lab,
    })
    # Vu par le destinataire : 1 transaction reçue, qui ne compte dans le total
    # (et dans le blanchiment) que si ce n'est pas un virement vers soi-même.
    receptions = pd.DataFrame({
        "compte": num_destinataire,
        "emises": 0,
        "recues": 1,
        "total": pas_auto,
        "blanchiment": lab * pas_auto,
    })

    par_compte = (
        pd.concat([emissions, receptions], ignore_index=True)
        .groupby("compte")
        .sum()
        .reset_index()
    )
    # On remet les vrais identifiants à la place des numéros.
    par_compte["compte"] = comptes[par_compte["compte"]]
    par_compte["suspect"] = par_compte["blanchiment"] > 0
    return par_compte


def resume_comptes(par_compte: pd.DataFrame) -> dict:
    """Chiffres clés au niveau compte (l'unité évaluée dans le projet)."""
    suspects = par_compte[par_compte["suspect"]]
    return {
        "comptes": len(par_compte),
        "comptes_suspects": len(suspects),
        "part_suspects_%": round(len(suspects) / len(par_compte) * 100, 3),
        # « a fait autre chose que du blanchiment » : total > blanchiment
        "suspects_avec_operations_normales_%": round(
            float((suspects["total"] > suspects["blanchiment"]).mean()) * 100, 1
        ),
        "transactions_par_compte_mediane": float(par_compte["total"].median()),
        "transactions_par_compte_max": int(par_compte["total"].max()),
    }
