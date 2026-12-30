"""Écrit les réglages du second scénario « inspiré de l'UEMOA », corrigé (notebook 08b).

Part des réglages du scénario 08 (donnees/scenario_uemoa/config, gelés) et ne change que les
valeurs listées ici ; chaque changement est justifié dans donnees/resultats/scenario_uemoa_b_a_priori.json.
Nécessite le correctif « espèces » d'AMLGentex (outils_externes/correctif_especes.patch), désactivé
par défaut : sans les trois clés prob_retrait_especes*, taille_min_agent, le générateur se comporte
comme pour le scénario 08.

Usage : env/Scripts/python.exe scripts/creer_scenario_uemoa_b.py
"""

import shutil
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
BASE = RACINE / "donnees" / "scenario_uemoa" / "config"
SORTIE = RACINE / "donnees" / "scenario_uemoa_b" / "config"


def main():
    if SORTIE.exists() and any(SORTIE.iterdir()):
        raise SystemExit(f"{SORTIE} existe déjà : les réglages du 08b ne s'écrivent qu'une fois.")
    SORTIE.mkdir(parents=True, exist_ok=True)
    for f in BASE.iterdir():
        if f.name != "data.yaml":
            shutil.copy2(f, SORTIE / f.name)

    conf = yaml.safe_load((BASE / "data.yaml").read_text(encoding="utf-8"))
    conf["general"]["simulation_name"] = "scenario_uemoa_b"        # même graine (0), même durée
    d = conf["default"]
    # Correction 3 : montants du blanchiment réglés comme ceux des clients normaux
    d.update({"mean_amount_sar": d["mean_amount"], "std_amount_sar": d["std_amount"],
              "mean_outcome_sar": d["mean_outcome"], "std_outcome_sar": d["std_outcome"]})
    # Correction 2 : retraits en espèces pour tous, au même taux que celui que le générateur
    # donnait aux seuls blanchisseurs ; plus fréquents chez les agents de mobile money
    d.update({"prob_retrait_especes": d["prob_spend_cash"],
              "prob_retrait_especes_agent": 0.9,
              "taille_min_agent": 20})
    (SORTIE / "data.yaml").write_text(yaml.safe_dump(conf, sort_keys=False, allow_unicode=True), encoding="utf-8")
    print("réglages du 08b écrits dans", SORTIE)


if __name__ == "__main__":
    main()
