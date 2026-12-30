"""Contrôles du 08b, faits après la génération et la conversion, AVANT tout calcul de la méthode.

Annoncés dans donnees/resultats/scenario_uemoa_b_a_priori.json (« controles_apres_generation_avant_methode »).
Ils lisent les étiquettes (qui blanchit) pour vérifier que les corrections ont pris : ils ne calculent
aucune note et ne changent rien au scénario. Résultats rapportés tels quels dans
donnees/resultats/scenario_uemoa_b_controles.json.

Usage : env/Scripts/python.exe scripts/controler_scenario_uemoa_b.py
"""

import json
from datetime import date

import numpy as np
import pandas as pd

from lbc import pivot
from lbc.gel import RACINE

EXCLUS = {"SOURCE_EXTERIEURE", "PUITS_EXTERIEUR"}
arrondi = lambda x: round(float(x), 4)

tx = pivot.lire("uemoa_b", ["id_tx", "horodatage", "compte_emetteur", "compte_destinataire",
                            "montant_ref", "famille_paiement"])
etiq = pivot.lire_etiquettes("uemoa_b")
tx = tx.merge(etiq[["id_tx", "blanchiment"]], on="id_tx", how="left")

# Groupes de comptes : blanchisseurs (dans au moins une opération de blanchiment), agents (compte principal
# d'un fan_in / fan_out normal de 20 comptes ou plus), autres
sar = tx[tx["blanchiment"]]
blanchisseurs = set(sar["compte_emetteur"]) | set(sar["compte_destinataire"])
modeles = pd.read_csv(RACINE / "donnees" / "scenario_uemoa_b" / "spatial" / "normal_models.csv")
modeles["compte"] = modeles["accountID"].astype(str)
taille = modeles.groupby("modelID")["compte"].transform("size")
agents = set(modeles.loc[modeles["type"].isin(["fan_in", "fan_out"]) & (taille >= 20)
                         & modeles["isMain"].astype(bool), "compte"]) - blanchisseurs


def groupe(comptes: pd.Series) -> pd.Series:
    return np.select([comptes.isin(blanchisseurs), comptes.isin(agents)], ["blanchisseurs", "agents"], "autres")


# 1. Espèces : part des dépenses vers l'extérieur faites en espèces, par groupe de l'émetteur
sorties = tx[tx["compte_destinataire"] == "PUITS_EXTERIEUR"].copy()
sorties["groupe"] = groupe(sorties["compte_emetteur"])
sorties["especes"] = sorties["famille_paiement"] == "especes"
especes = {
    "operations_en_especes": int((tx["famille_paiement"] == "especes").sum()),
    "lignes": int(len(tx)),
    "part_des_sorties_en_especes_par_groupe": sorties.groupby("groupe")["especes"].mean().map(arrondi).to_dict(),
    "comptes_par_groupe": {"blanchisseurs": len(blanchisseurs), "agents": len(agents)},
    "comptes_utilisant_des_especes_par_groupe": sorties[sorties["especes"]].groupby("groupe")["compte_emetteur"]
                                                 .nunique().astype(int).to_dict(),
}

# 2. Montants des virements entre clients : blanchiment contre normal
entre = tx[~tx["compte_emetteur"].isin(EXCLUS) & ~tx["compte_destinataire"].isin(EXCLUS)]
montants = {}
for nom, m in (("blanchiment", entre[entre["blanchiment"]]), ("normaux", entre[~entre["blanchiment"]])):
    montants[nom] = {"nombre": int(len(m)), "moyenne": round(float(m["montant_ref"].mean())),
                     "mediane": round(float(m["montant_ref"].median())),
                     "part_10000_ou_plus": arrondi((m["montant_ref"] >= 10_000).mean())}
montants["rapport_des_medianes"] = round(montants["blanchiment"]["mediane"] / montants["normaux"]["mediane"], 2)
montants["au_08_pour_memoire"] = {"blanchiment_mediane": 19636, "normaux_mediane": 4257}

# 3. Heures : la règle ne doit pas placer le blanchiment à part
tx["groupe"] = groupe(tx["compte_emetteur"])
h = tx["horodatage"]
heures = {
    "part_nuit_0_6h_par_groupe": tx.assign(nuit=h.dt.hour < 6).groupby("groupe")["nuit"].mean().map(arrondi).to_dict(),
    "heure_moyenne_par_groupe": tx.assign(hm=h.dt.hour + h.dt.minute / 60).groupby("groupe")["hm"].mean()
                                  .map(lambda x: round(float(x), 2)).to_dict(),
    "operations_de_blanchiment_nuit": arrondi((sar["horodatage"].dt.hour < 6).mean()),
    "operations_normales_nuit": arrondi((tx.loc[~tx["blanchiment"], "horodatage"].dt.hour < 6).mean()),
}

sortie = {
    "objet": "Contrôles du 08b après génération et conversion, AVANT tout calcul de la méthode ; ils lisent les "
             "étiquettes seulement pour vérifier les corrections ; rapportés tels quels, aucune nouvelle génération.",
    "fait_le": str(date.today()),
    "especes": especes, "montants_entre_clients": montants, "heures": heures,
}
chemin = RACINE / "donnees" / "resultats" / "scenario_uemoa_b_controles.json"
chemin.write_text(json.dumps(sortie, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(sortie, ensure_ascii=False, indent=1))
