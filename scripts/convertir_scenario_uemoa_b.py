"""Convertit la sortie d'AMLGentex du 08b (donnees/scenario_uemoa_b/temporal/tx_log.parquet) au modèle pivot.

Écrit donnees/pivot/uemoa_b_transactions.parquet, uemoa_b_etiquettes.parquet et uemoa_b_comptes_exclus.parquet.
Usage : env/Scripts/python.exe scripts/convertir_scenario_uemoa_b.py
"""
import pandas as pd

from lbc import pivot
from lbc.adaptateurs import amlgentex_b as A
from lbc.gel import RACINE

brut = pd.read_parquet(RACINE / "donnees" / "scenario_uemoa_b" / "temporal" / "tx_log.parquet")
infos = pivot.enregistrer(A.transactions_pivot(brut), A.etiquettes(brut), A.JEU, A.infos_manifeste())
A.comptes_exclus().to_parquet(pivot.DOSSIER_PIVOT / f"{A.JEU}_comptes_exclus.parquet", index=False)
print(infos)
