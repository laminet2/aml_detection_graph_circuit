"""Style commun des figures du projet (notebooks et rapport).

Une seule palette, des marques fines, une grille discrète. Le texte reste en
encre neutre ; la couleur ne sert qu'à distinguer les séries.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

RACINE = Path(__file__).resolve().parents[1]
DOSSIER_FIGURES = RACINE / "rapport" / "figures"

# Couleurs : séries dans un ordre fixe (1 = normal / principal, 2 = blanchiment).
SERIE_1 = "#257de0"   # bleu
SERIE_2 = "#f47230"   # orange
ENCRE = "#191919"
ENCRE_2 = "#666666"
GRILLE = "#e7e7e7"
AXE = "#c2c2c2"


def appliquer_style() -> None:
    plt.rcParams.update({
        "figure.dpi": 110,
        "savefig.dpi": 150,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "font.family": ["Segoe UI", "DejaVu Sans"],
        "font.size": 10,
        "text.color": ENCRE,
        "axes.labelcolor": ENCRE_2,
        "axes.edgecolor": AXE,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlecolor": ENCRE,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRILLE,
        "grid.linewidth": 0.8,
        "axes.axisbelow": True,
        "xtick.color": ENCRE_2,
        "ytick.color": ENCRE_2,
        "legend.frameon": False,
        "lines.linewidth": 2,
    })


def milliers(x, _pos=None) -> str:
    """12345 -> « 12 345 » (séparateur de milliers français)."""
    return f"{x:,.0f}".replace(",", " ")


FORMAT_MILLIERS = FuncFormatter(milliers)


def barres_horizontales(ax, etiquettes, valeurs, couleur=SERIE_1, fmt="{:,.0f}", titre=None, xlabel=None):
    """Barres horizontales triées, la plus grande en haut, valeur écrite au bout."""
    paires = sorted(zip(etiquettes, valeurs), key=lambda p: p[1])
    noms, vals = [p[0] for p in paires], [p[1] for p in paires]
    ax.barh(noms, vals, color=couleur, height=0.6)
    ax.grid(axis="y", visible=False)
    vmax = max(vals) if vals else 0
    for y, v in enumerate(vals):
        ax.text(v + vmax * 0.01, y, fmt.format(v).replace(",", " "),
                va="center", fontsize=9, color=ENCRE_2)
    ax.set_xlim(0, vmax * 1.15 if vmax else 1)
    if titre:
        ax.set_title(titre)
    if xlabel:
        ax.set_xlabel(xlabel)
    return ax


def histogrammes_log(ax, series, bornes, xlabel, titre=None, log_y=False):
    """Compare des distributions sur une échelle logarithmique en x.

    series : liste de (valeurs, couleur, nom). La hauteur est la **part** des
    valeurs de chaque série tombant dans la tranche (en %), et non une densité :
    avec des tranches de largeurs inégales, la densité gonflerait les petites valeurs.
    """
    import numpy as np

    for valeurs, couleur, nom in series:
        v = np.asarray(valeurs, dtype=float)
        v = v[v > 0]
        ax.hist(v, bins=bornes, weights=np.full(len(v), 100 / max(len(v), 1)),
                histtype="step", color=couleur, lw=2, label=f"{nom} ({milliers(len(v))})")
    ax.set_xscale("log")
    if log_y:
        ax.set_yscale("log")
    ax.set_xlabel(xlabel)
    ax.set_ylabel("part de la série (%)")
    if titre:
        ax.set_title(titre)
    ax.legend()
    return ax


def sauver(fig, nom: str) -> Path:
    """Enregistre la figure dans rapport/figures/<nom>.png pour le rapport."""
    DOSSIER_FIGURES.mkdir(parents=True, exist_ok=True)
    chemin = DOSSIER_FIGURES / f"{nom}.png"
    fig.savefig(chemin, bbox_inches="tight")
    return chemin
