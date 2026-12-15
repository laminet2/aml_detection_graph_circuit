"""Gel de la méthode : empreintes (sha256) du code et des fichiers « fixés à l'avance ».

Avant SAML-D (07) et le jeu UEMOA (08), la méthode est gelée : on enregistre l'empreinte de chaque
fichier qui la définit dans `donnees/resultats/methode_gelee.json`. Chaque notebook de preuve
vérifie au démarrage que rien n'a changé ; sinon il s'arrête.

Une empreinte est une sorte de signature du fichier : si un seul caractère change, elle change.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
FICHIER_GEL = RACINE / "donnees" / "resultats" / "methode_gelee.json"

# Ce qui définit la méthode et sa note (les dessins et l'exploration n'en font pas partie)
FICHIERS_METHODE = [
    "lbc/pivot.py", "lbc/episodes.py", "lbc/profils.py", "lbc/circuits.py", "lbc/score.py",
    "lbc/methode.py", "lbc/evaluation.py", "lbc/gel.py",
    "donnees/resultats/regle_passerelle.json",
    "donnees/resultats/score_comptes_a_priori.json",
    "donnees/resultats/score_circuits_a_priori.json",
    "donnees/resultats/score_combine_a_priori.json",
]


def empreinte(chemin: Path) -> str:
    """sha256 d'un fichier, lu par blocs (fonctionne aussi pour les gros fichiers de données).

    Les fins de ligne des fichiers texte sont ramenées à « \\n » pour que l'empreinte ne dépende pas
    de la façon dont le système enregistre les fichiers.
    """
    h = hashlib.sha256()
    texte = chemin.suffix in {".py", ".json", ".md"}
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc.replace(b"\r\n", b"\n") if texte else bloc)
    return h.hexdigest()


def empreintes(fichiers) -> dict:
    return {f: empreinte(RACINE / f) for f in fichiers}


def verifier(fichiers_jeu=()) -> dict:
    """Compare les empreintes actuelles à celles du gel. Lève une erreur au moindre écart.

    fichiers_jeu : fichiers propres au jeu testé (données pivot, fichier a priori du notebook),
                   qui doivent aussi figurer dans le gel.
    """
    gel = json.loads(FICHIER_GEL.read_text(encoding="utf-8"))
    attendu = gel["empreintes"]
    a_verifier = list(FICHIERS_METHODE) + list(fichiers_jeu)
    absents = [f for f in a_verifier if f not in attendu]
    differents = [f for f in a_verifier if f in attendu and empreinte(RACINE / f) != attendu[f]]
    if absents or differents:
        raise RuntimeError(f"La méthode a changé depuis le gel du {gel['gele_le']} : "
                           f"fichiers modifiés {differents}, fichiers absents du gel {absents}")
    return gel
