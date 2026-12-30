"""Second scénario « inspiré de l'UEMOA », corrigé (notebook 08b) -> modèle pivot.

Même passage au modèle pivot que le scénario 08 (lbc/adaptateurs/amlgentex.py, gelé), sauf l'heure.

Heure (correction d'une erreur du 08, où toutes les opérations étaient datées à midi, ce qui faisait
de « opérations en une heure » un « opérations dans la journée » favorable aux blanchisseurs) :
1. chaque opération reçoit une heure tirée au hasard, selon la même loi pour tous (HEURES) ;
2. puis l'ordre réel du simulateur est respecté : une opération ne peut pas partir d'un compte avant
   l'argent que ce compte a reçu plus tôt dans la même journée (elle est alors placée 1 minute après,
   au plus tard à 23 h 59). Sans cela, des heures au hasard casseraient le suivi « premier entré,
   premier sorti » ; avec des heures croissantes dans l'ordre du fichier, le blanchiment (écrit en
   dernier chaque jour par le simulateur) tomberait toujours le soir.
Aucune étiquette n'est utilisée.
"""

import numpy as np
import pandas as pd

from lbc.adaptateurs import amlgentex as _A
from lbc.adaptateurs.amlgentex import (BASE_DATE, COUPURE, comptes_exclus, etiquettes,  # noqa: F401
                                       infos_manifeste as _infos)

JEU = "uemoa_b"
GRAINE_HEURES = 0
# Loi des heures, choix des auteurs SANS SOURCE chiffrée : 90 % des opérations entre 7 h et 21 h,
# 10 % le reste du temps (soir et nuit), uniformément dans chaque plage.
PART_JOURNEE = 0.90


def minutes_dans_la_journee(brut: pd.DataFrame, garde: pd.Series) -> np.ndarray:
    """Minute de la journée (0 à 1439) de chaque ligne gardée, dans l'ordre du fichier."""
    b = brut[garde]
    rng = np.random.default_rng(GRAINE_HEURES)
    n = len(b)
    jour = rng.random(n) < PART_JOURNEE
    m = np.where(jour, rng.integers(7 * 60, 21 * 60, n), (21 * 60 + rng.integers(0, 10 * 60, n)) % 1440)
    step = b["step"].to_numpy()
    orig = b["nameOrig"].to_numpy()
    dest = b["nameDest"].to_numpy()
    dernier_recu = {}                                    # (compte, jour) -> minute du dernier argent reçu
    for i in range(n):                                   # ordre du fichier = ordre du simulateur
        if orig[i] >= 0:
            r = dernier_recu.get((orig[i], step[i]))
            if r is not None and m[i] <= r:
                m[i] = min(r + 1, 1439)
        if dest[i] >= 0:
            cle = (dest[i], step[i])
            if m[i] > dernier_recu.get(cle, -1):
                dernier_recu[cle] = m[i]
    return m


def transactions_pivot(brut: pd.DataFrame) -> pd.DataFrame:
    garde = _A._garder(brut)
    minutes = pd.Series(minutes_dans_la_journee(brut, garde), index=brut.index[garde])
    tx = _A.transactions_pivot(brut)                     # heure à midi, triée ; on remplace l'heure
    jour_midi = tx["horodatage"].dt.normalize()
    tx["horodatage"] = (jour_midi + pd.to_timedelta(minutes.loc[tx["id_tx"]].to_numpy(), unit="min")
                        ).astype("datetime64[us]")
    tx = tx.sort_values(["horodatage", "id_tx"], kind="stable", ignore_index=True)
    return tx


def infos_manifeste() -> dict:
    infos = _infos()
    infos["source"] = ("second scénario synthétique « inspiré de l'UEMOA », corrigé après coup, généré avec "
                       "AMLGentex + correctif espèces (voir scenario_uemoa_b_a_priori.json)")
    infos["dates"] = (f"jour = {BASE_DATE} + step ; minute tirée au hasard (90 % entre 7 h et 21 h), "
                      "puis jamais avant l'argent reçu le même jour par l'émetteur")
    return infos
