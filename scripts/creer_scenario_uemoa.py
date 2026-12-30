"""Écrit les fichiers de réglage AMLGentex du scénario « inspiré de l'UEMOA » (notebook 08).

Chaque valeur est justifiée dans donnees/resultats/scenario_uemoa_a_priori.json. Ce script part
des fichiers de l'exemple d'AMLGentex (experiments/template_experiment/config) et ne change que
les valeurs listées ici ; tout le reste garde la valeur d'origine du générateur.

Usage : env/Scripts/python.exe scripts/creer_scenario_uemoa.py
"""

from pathlib import Path

import pandas as pd
import yaml

RACINE = Path(__file__).resolve().parents[1]
MODELE = RACINE.parent / "outils_externes" / "AMLGentex" / "experiments" / "template_experiment" / "config"
SORTIE = RACINE / "donnees" / "scenario_uemoa" / "config"

N_COMPTES = 30_000
PART_EME = 0.7088                 # BCEAO SFN 2024, p. 9 : 70,88 % des comptes e-money chez les EME
SMIG_MENSUEL = 75_000             # SMIG Côte d'Ivoire (décret 2022-986), FCFA par mois


def main():
    SORTIE.mkdir(parents=True, exist_ok=True)
    conf = yaml.safe_load((MODELE / "data.yaml").read_text(encoding="utf-8"))

    conf["general"].update({"simulation_name": "scenario_uemoa", "random_seed": 0,
                            "total_steps": 112, "base_date": "2025-01-06"})
    d = conf["default"]
    # Virements entre comptes : montant moyen d'un transfert de personne à personne (BCEAO p. 22).
    # Écart type : même coefficient de variation que le modèle d'origine (250 / 600), faute de source.
    d.update({"min_amount": 100, "max_amount": 4_000_000,          # plafond d'un portefeuille (BCEAO 2026)
              "mean_amount": 18_220, "std_amount": round(18_220 * 250 / 600),
              # Blanchiment : mêmes rapports au normal que le modèle d'origine (667/600, 207/250)
              "mean_amount_sar": round(18_220 * 667 / 600), "std_amount_sar": round(18_220 * 250 / 600 * 207 / 250),
              # Dépenses vers l'extérieur (retraits, paiements) : valeur moyenne d'une transaction e-money
              # (BCEAO p. 33) ; rapports du modèle d'origine (100/500, 469/500, 199/500)
              "mean_outcome": 13_828, "std_outcome": round(13_828 * 100 / 500),
              "mean_outcome_sar": round(13_828 * 469 / 500), "std_outcome_sar": round(13_828 * 199 / 500)})
    (SORTIE / "data.yaml").write_text(yaml.safe_dump(conf, sort_keys=False, allow_unicode=True), encoding="utf-8")

    # Deux établissements : un émetteur de monnaie électronique et une banque (part BCEAO)
    n_eme = round(N_COMPTES * PART_EME)
    pd.DataFrame({"count": [n_eme, N_COMPTES - n_eme], "bank_id": ["eme", "banque"]}).to_csv(
        SORTIE / "accounts.csv", index=False)

    # Revenus : forme par âge du modèle d'origine, remise à l'échelle pour que la médiane pondérée
    # vaille 12 SMIG par an (en milliers de FCFA, l'unité « tkr » du fichier)
    demo = pd.read_csv(MODELE / "demographics.csv", skipinitialspace=True)
    pop = demo["population size"]
    cumul = pop.cumsum() / pop.sum()
    mediane = demo.loc[cumul >= 0.5, "median year income (tkr)"].iloc[0]
    facteur = 12 * SMIG_MENSUEL / 1000 / mediane
    for col in ("average year income (tkr)", "median year income (tkr)"):
        demo[col] = (demo[col] * facteur).round(1)
    demo.to_csv(SORTIE / "demographics.csv", index=False)

    # Comportements normaux (counts pour 30 000 comptes ; voir le fichier a priori)
    pd.DataFrame([
        (3000, "single", 2, 2, ""),          # virement ponctuel entre deux personnes
        (3000, "forward", 3, 3, ""),         # argent qui transite (88 % des dépôts ressortent)
        (2000, "mutual", 2, 2, ""),          # échanges dans les deux sens (famille, entraide)
        (3000, "periodical", 2, 2, ""),      # versements réguliers (cotisation, tontine à deux)
        (2500, "fan_in", 5, 15, ""),         # commerçant qui reçoit de ses clients
        (1500, "fan_out", 5, 15, ""),        # employeur, envoi familial à plusieurs proches
        (150, "fan_in", 20, 50, ""),         # « agent » : reçoit de très nombreux clients
        (150, "fan_out", 20, 50, ""),        # « agent » : verse à très nombreux clients
    ], columns=["count", "type", "min_accounts", "max_accounts", "bank_id"]).to_csv(
        SORTIE / "normalModels.csv", index=False)

    # Schémas de blanchiment, rattachés aux cas publiés (voir le fichier a priori)
    pd.DataFrame([
        (10, "gather_scatter", 5, 15, "", "true", "TRANSFER"),   # Ponzi e-money (CENTIF-SN 2025, cas 3)
        (10, "fan_in", 5, 15, "", "true", "TRANSFER"),           # petits versements centralisés (CENTIF-SN, cas 6)
        (10, "scatter_gather", 5, 15, "", "true", "CASH"),       # espèces fractionnées puis regroupées (CENTIF-CI, cas 3)
        (8, "stack", 4, 12, "", "true", "TRANSFER"),             # couches de comptes vidés (CENTIF-CI, cas 4)
        (8, "cycle", 3, 8, "", "true", "TRANSFER"),              # chaîne circulaire familiale (CENTIF-CI, cas 2)
        (8, "fan_out", 5, 15, "", "true", "CASH"),               # sous-agent / terminal : dispersion (GIABA 2025, cas 12)
        (6, "bipartite", 4, 12, "", "true", "TRANSFER"),         # sociétés liées (GIABA 2025, personnes morales)
    ], columns=["count", "type", "min_accounts", "max_accounts", "bank_id", "is_sar", "source_type"]).to_csv(
        SORTIE / "alertPatterns.csv", index=False)

    for nom in ("transactionType.csv", "degree.csv", "schema.json"):
        if (MODELE / nom).exists():
            (SORTIE / nom).write_bytes((MODELE / nom).read_bytes())
    print("scénario écrit dans", SORTIE, "; facteur des revenus :", round(facteur, 3))


if __name__ == "__main__":
    main()
