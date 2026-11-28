# Détection du blanchiment d'argent sur données publiques

Projet de certificat en science des données.

**Objet** : détecter, sans étiquettes (approche non supervisée), les **comptes passerelle**
(comptes de transit qui reçoivent puis réexpédient rapidement des fonds) et **suivre le circuit
de l'argent** d'un compte à l'autre. Les étiquettes des jeux synthétiques servent uniquement à
évaluer les résultats, jamais à entraîner.

Seules des données **publiques et synthétiques** sont utilisées : IBM AMLworld et SAML-D.

## Installation (Windows)

```powershell
py -3.12 -m venv env
env\Scripts\python.exe -m pip install -r requirements.txt
env\Scripts\python.exe -m ipykernel install --user --name detection_blanchiment --display-name "Python 3 (detection_blanchiment)"
env\Scripts\jupyter-lab.exe
```

Téléchargement des données (accès anonyme aux jeux publics Kaggle, via `kagglehub`) : voir
`docs/examen_donnees.md` pour les fichiers retenus et leur description.

## Organisation des dossiers

| Dossier | Contenu |
|---|---|
| `donnees/brut/amlworld/` | fichiers d'origine IBM AMLworld (HI-Small) — non versionnés |
| `donnees/brut/saml_d/` | fichier d'origine SAML-D — non versionné |
| `donnees/pivot/` | données converties au format commun (Parquet) — non versionnées |
| `donnees/resultats/` | scores, listes de comptes suspects, circuits — non versionnés |
| `lbc/` | code Python réutilisable ; `lbc/adaptateurs/` : lecture de chaque jeu vers le format pivot |
| `notebooks/` | carnets d'exploration et d'expérimentation |
| `outils/` | scripts utilitaires (téléchargement, conversion) |
| `tests/` | tests `pytest` |
| `docs/` | documentation (structure du projet, examen des données) |
| `rapport/` | rapport écrit du certificat |
| `soutenance/` | support de soutenance |

## Sources des données

- **IBM Transactions for Anti Money Laundering (AMLworld)** — Altman et al., IBM, 2023 :
  <https://www.kaggle.com/datasets/ealtman2019/ibm-transactions-for-anti-money-laundering-aml>
  (seul le sous-ensemble **HI-Small** est utilisé).
- **SAML-D — Synthetic Transaction Monitoring Dataset for AML** — Oztas et al., 2023 :
  <https://www.kaggle.com/datasets/berkanoztas/synthetic-transaction-monitoring-dataset-aml>

Les données ne sont pas versionnées (voir `.gitignore`).
