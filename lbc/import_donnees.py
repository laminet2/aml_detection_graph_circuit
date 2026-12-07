"""Import des jeux publics : téléchargement depuis Kaggle et conversion en Parquet.

Le Parquet produit ici est une copie fidèle du fichier d'origine : mêmes lignes,
mêmes colonnes, seulement des noms de colonnes rendus uniques et des types
explicites. La mise au format commun (« modèle pivot ») vient plus tard.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import polars as pl

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_BRUT = RACINE / "donnees" / "brut"


# --------------------------------------------------------------------------
# Description des sources
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class FichierCSV:
    """Un fichier CSV d'origine et la façon de le lire sans ambiguïté."""

    nom: str
    entete_attendu: list[str]          # en-tête exact du fichier d'origine
    schema: dict[str, pl.DataType]     # noms uniques et types, dans l'ordre
    dates: dict[str, str] = field(default_factory=dict)  # colonne -> format strptime


@dataclass(frozen=True)
class Source:
    jeu: str            # nom court, aussi nom du dossier dans donnees/brut
    titre: str
    handle: str         # identifiant Kaggle « auteur/jeu »
    fichiers: list[str]
    csv: list[FichierCSV]

    @property
    def url(self) -> str:
        return f"https://www.kaggle.com/datasets/{self.handle}"

    @property
    def dossier(self) -> Path:
        return DOSSIER_BRUT / self.jeu


# Les identifiants de banque d'AMLworld ont des zéros en tête (« 010 ») : on les
# garde en texte. Le fichier a deux colonnes « Account » : on les renomme.
_AMLWORLD_TRANS = FichierCSV(
    nom="HI-Small_Trans.csv",
    entete_attendu=[
        "Timestamp", "From Bank", "Account", "To Bank", "Account",
        "Amount Received", "Receiving Currency", "Amount Paid",
        "Payment Currency", "Payment Format", "Is Laundering",
    ],
    schema={
        "Timestamp": pl.String,
        "From Bank": pl.String,
        "From Account": pl.String,
        "To Bank": pl.String,
        "To Account": pl.String,
        "Amount Received": pl.Float64,
        "Receiving Currency": pl.String,
        "Amount Paid": pl.Float64,
        "Payment Currency": pl.String,
        "Payment Format": pl.String,
        "Is Laundering": pl.Int8,
    },
    dates={"Timestamp": "%Y/%m/%d %H:%M"},
)

_SAML_D = FichierCSV(
    nom="SAML-D.csv",
    entete_attendu=[
        "Time", "Date", "Sender_account", "Receiver_account", "Amount",
        "Payment_currency", "Received_currency", "Sender_bank_location",
        "Receiver_bank_location", "Payment_type", "Is_laundering",
        "Laundering_type",
    ],
    schema={
        "Time": pl.String,
        "Date": pl.String,
        "Sender_account": pl.String,
        "Receiver_account": pl.String,
        "Amount": pl.Float64,
        "Payment_currency": pl.String,
        "Received_currency": pl.String,
        "Sender_bank_location": pl.String,
        "Receiver_bank_location": pl.String,
        "Payment_type": pl.String,
        "Is_laundering": pl.Int8,
        "Laundering_type": pl.String,
    },
    dates={"Date": "%Y-%m-%d"},
)

SOURCES: dict[str, Source] = {
    "amlworld": Source(
        jeu="amlworld",
        titre="IBM Transactions for Anti Money Laundering (AMLworld), sous-ensemble HI-Small",
        handle="ealtman2019/ibm-transactions-for-anti-money-laundering-aml",
        fichiers=["HI-Small_Trans.csv", "HI-Small_Patterns.txt"],
        csv=[_AMLWORLD_TRANS],
    ),
    "saml_d": Source(
        jeu="saml_d",
        titre="SAML-D : Synthetic Transaction Monitoring Dataset for AML",
        handle="berkanoztas/synthetic-transaction-monitoring-dataset-aml",
        fichiers=["SAML-D.csv"],
        csv=[_SAML_D],
    ),
}


def tableau_sources() -> pl.DataFrame:
    """Les sources sous forme de tableau, pour l'affichage."""
    return pl.DataFrame(
        [
            {"jeu": s.jeu, "titre": s.titre, "fichiers": ", ".join(s.fichiers), "url": s.url}
            for s in SOURCES.values()
        ]
    )


# --------------------------------------------------------------------------
# Téléchargement
# --------------------------------------------------------------------------

def utiliser_certificats_systeme() -> None:
    """Fait vérifier les certificats HTTPS par le magasin du système (Windows).

    Sur un réseau d'entreprise qui inspecte le HTTPS, le certificat présenté est
    signé par l'autorité interne de l'entreprise, connue de Windows mais pas de la
    liste embarquée par Python : sans cela, le téléchargement échoue avec
    « CERTIFICATE_VERIFY_FAILED ». La vérification reste active.
    """
    try:
        import truststore
    except ImportError:
        return
    truststore.inject_into_ssl()


def telecharger(jeu: str, force: bool = False) -> list[Path]:
    """Télécharge les fichiers d'un jeu directement dans donnees/brut/<jeu>/.

    kagglehub affiche sa barre de progression. Un fichier déjà présent n'est pas
    téléchargé de nouveau, sauf avec force=True.
    """
    import kagglehub  # importé ici : inutile pour le reste du module

    utiliser_certificats_systeme()
    source = SOURCES[jeu]
    source.dossier.mkdir(parents=True, exist_ok=True)
    chemins = []
    for nom in source.fichiers:
        cible = source.dossier / nom
        if cible.exists() and not force:
            print(f"[déjà présent] {nom} ({taille_lisible(cible)})")
        else:
            print(f"[téléchargement] {nom} depuis {source.url}")
            debut = time.perf_counter()
            kagglehub.dataset_download(
                source.handle, path=nom, output_dir=str(source.dossier), force_download=force
            )
            print(f"   -> {taille_lisible(cible)} en {time.perf_counter() - debut:.0f} s")
        if not cible.exists():
            raise FileNotFoundError(f"{nom} introuvable après téléchargement dans {source.dossier}")
        chemins.append(cible)
    return chemins


# --------------------------------------------------------------------------
# Petits outils
# --------------------------------------------------------------------------

def taille_lisible(chemin: Path) -> str:
    octets = chemin.stat().st_size
    for unite in ("o", "Ko", "Mo", "Go"):
        if octets < 1024 or unite == "Go":
            return f"{octets:.1f} {unite}" if unite != "o" else f"{octets} o"
        octets /= 1024
    return ""


def premieres_lignes(chemin: Path, n: int = 5) -> list[str]:
    """Les n premières lignes du fichier, telles quelles."""
    with open(chemin, encoding="utf-8", errors="replace") as f:
        return [next(f).rstrip("\n") for _ in range(n)]


def compter_lignes(chemin: Path) -> int:
    """Nombre de lignes du fichier (lecture par blocs, sans tout charger)."""
    n = 0
    dernier = b"\n"
    with open(chemin, "rb") as f:
        while bloc := f.read(1 << 24):
            n += bloc.count(b"\n")
            dernier = bloc[-1:]
    return n + (dernier != b"\n")


def empreinte_sha256(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        while bloc := f.read(1 << 24):
            h.update(bloc)
    return h.hexdigest()


# --------------------------------------------------------------------------
# Conversion CSV -> Parquet
# --------------------------------------------------------------------------

def verifier_entete(chemin: Path, attendu: list[str]) -> None:
    """Arrête tout si l'en-tête n'est pas celui prévu (fichier modifié à la source)."""
    entete = premieres_lignes(chemin, 1)[0].lstrip("﻿").split(",")
    if entete != attendu:
        raise ValueError(
            f"En-tête inattendu pour {chemin.name}.\n  lu      : {entete}\n  attendu : {attendu}"
        )


def lire_csv(chemin: Path, spec: FichierCSV) -> pl.LazyFrame:
    """Lecture paresseuse du CSV avec des noms uniques et des types explicites."""
    lf = pl.scan_csv(chemin, has_header=False, skip_rows=1, schema=spec.schema)
    for colonne, fmt in spec.dates.items():
        type_cible = pl.Date if "%H" not in fmt else pl.Datetime("us")
        lf = lf.with_columns(pl.col(colonne).str.strptime(type_cible, fmt, strict=True))
    return lf


def convertir_csv(jeu: str, nom: str, force: bool = False) -> dict:
    """Convertit un CSV d'origine en Parquet, à côté de lui, et contrôle le résultat."""
    source = SOURCES[jeu]
    spec = next(c for c in source.csv if c.nom == nom)
    csv = source.dossier / nom
    parquet = csv.with_suffix(".parquet")

    verifier_entete(csv, spec.entete_attendu)
    debut = time.perf_counter()
    if force or not parquet.exists():
        lire_csv(csv, spec).sink_parquet(parquet, compression="zstd")
    duree = time.perf_counter() - debut

    lignes_csv = compter_lignes(csv) - 1  # sans l'en-tête
    lignes_parquet = pl.scan_parquet(parquet).select(pl.len()).collect().item()
    if lignes_csv != lignes_parquet:
        raise ValueError(f"{nom} : {lignes_csv} lignes dans le CSV, {lignes_parquet} dans le Parquet")

    return {
        "jeu": jeu,
        "fichier": nom,
        "lignes": lignes_parquet,
        "taille_csv_Mo": round(csv.stat().st_size / 2**20, 1),
        "taille_parquet_Mo": round(parquet.stat().st_size / 2**20, 1),
        "duree_s": round(duree, 1),
    }


# --------------------------------------------------------------------------
# Fichier des tentatives d'AMLworld (HI-Small_Patterns.txt)
# --------------------------------------------------------------------------

_DEBUT = re.compile(r"^BEGIN LAUNDERING ATTEMPT\s*-\s*(?P<schema>[^:]+?)\s*(?::\s*(?P<detail>.*))?$")
_FIN = re.compile(r"^END LAUNDERING ATTEMPT")


def lire_tentatives_amlworld(chemin: Path) -> pl.DataFrame:
    """Lit le fichier des tentatives : une ligne par transaction, avec son numéro
    de tentative et son schéma (FAN-OUT, CYCLE, ...).

    Format d'origine :
        BEGIN LAUNDERING ATTEMPT - FAN-OUT:  Max 16-degree Fan-Out
        2022/09/01 05:14,00952,8139F54E0,0111632,8062C56E0,5331.44,...,1
        END LAUNDERING ATTEMPT - FAN-OUT
    """
    colonnes = list(_AMLWORLD_TRANS.schema)
    lignes, tentative, schema, detail = [], 0, None, None
    with open(chemin, encoding="utf-8") as f:
        for numero, brut in enumerate(f, start=1):
            ligne = brut.strip()
            if not ligne:
                continue
            if m := _DEBUT.match(ligne):
                tentative += 1
                schema, detail = m["schema"].strip(), (m["detail"] or "").strip()
            elif _FIN.match(ligne):
                schema, detail = None, None
            else:
                if schema is None:
                    raise ValueError(f"Ligne {numero} hors d'une tentative : {ligne[:80]}")
                valeurs = ligne.split(",")
                if len(valeurs) != len(colonnes):
                    raise ValueError(f"Ligne {numero} : {len(valeurs)} champs au lieu de {len(colonnes)}")
                lignes.append([tentative, schema, detail, *valeurs])

    df = pl.DataFrame(
        lignes,
        schema=["tentative_id", "schema", "detail", *colonnes],
        orient="row",
    )
    types = {**_AMLWORLD_TRANS.schema, "tentative_id": pl.Int32}
    df = df.with_columns([pl.col(c).cast(t) for c, t in types.items() if t != pl.String])
    return df.with_columns(
        pl.col("Timestamp").str.strptime(pl.Datetime("us"), _AMLWORLD_TRANS.dates["Timestamp"])
    )


def convertir_tentatives_amlworld(force: bool = False) -> dict:
    source = SOURCES["amlworld"]
    txt = source.dossier / "HI-Small_Patterns.txt"
    parquet = source.dossier / "HI-Small_Patterns.parquet"
    debut = time.perf_counter()
    df = lire_tentatives_amlworld(txt)
    if force or not parquet.exists():
        df.write_parquet(parquet, compression="zstd")
    return {
        "jeu": "amlworld",
        "fichier": txt.name,
        "lignes": df.height,
        "taille_csv_Mo": round(txt.stat().st_size / 2**20, 1),
        "taille_parquet_Mo": round(parquet.stat().st_size / 2**20, 1),
        "duree_s": round(time.perf_counter() - debut, 1),
    }


# --------------------------------------------------------------------------
# Manifeste : trace de ce qui a été importé
# --------------------------------------------------------------------------

def ecrire_manifeste(chemin: Path | None = None) -> Path:
    """Écrit donnees/brut/manifeste_import.json : pour chaque fichier, sa source,
    sa taille, son nombre de lignes et son empreinte SHA-256. Cela permet de
    vérifier plus tard que l'on travaille bien sur les mêmes fichiers."""
    chemin = chemin or DOSSIER_BRUT / "manifeste_import.json"
    entrees = []
    for source in SOURCES.values():
        for nom in source.fichiers:
            f = source.dossier / nom
            if f.exists():
                entrees.append({
                    "jeu": source.jeu,
                    "fichier": nom,
                    "source": source.url,
                    "taille_octets": f.stat().st_size,
                    "lignes": compter_lignes(f),
                    "sha256": empreinte_sha256(f),
                    "modifie_le": datetime.fromtimestamp(f.stat().st_mtime).isoformat(timespec="seconds"),
                })
    contenu = {"genere_le": datetime.now().isoformat(timespec="seconds"), "fichiers": entrees}
    chemin.write_text(json.dumps(contenu, ensure_ascii=False, indent=2), encoding="utf-8")
    return chemin
