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


# ------------------------------------------------------------------------------------------------
# Dessins de circuits (petits graphes : une chaîne, un cycle, le voisinage d'un compte)
# ------------------------------------------------------------------------------------------------
GRIS_NOEUD = "#d9d9d9"


def _montant(x: float, devise: str = "$") -> str:
    """29 571 059 -> « 29,6 M$ » ; 14 546,79 -> « 14 546,79 $ » (petits montants au centime)."""
    if x >= 1e6:
        return f"{x / 1e6:.1f} M{devise}".replace(".", ",")
    if x >= 1e5:
        return f"{x:,.0f} {devise}".replace(",", " ")
    return f"{x:,.2f} {devise}".replace(",", " ").replace(".", ",")


def _ordre_comptes(t) -> list:
    """Comptes dans l'ordre où l'argent les atteint (émetteur puis destinataire de chaque virement)."""
    vus = {}
    for e, d in zip(t["compte_emetteur"], t["compte_destinataire"]):
        vus.setdefault(e, None)
        vus.setdefault(d, None)
    return list(vus)


def dessiner_circuit(ax, transactions, disposition: str = "chaine", centre: str | None = None,
                     suspects=(), titre: str | None = None, devise: str = "$",
                     nom_suspects: str = "classé suspect par le score du compte (04)"):
    """Dessine un petit circuit avec NetworkX : un point par compte, une flèche par virement.

    transactions : DataFrame (compte_emetteur, compte_destinataire, montant_ref, horodatage), déjà
                   extrait par lbc.circuits (une chaîne, un cycle, un voisinage) ; quelques dizaines
                   de lignes au plus.
    disposition  : « chaine » (de gauche à droite, dans l'ordre du temps), « cycle » (en cercle,
                   dans l'ordre du temps), « etoile » (le compte `centre` au milieu, ceux qui lui
                   envoient à gauche, ceux à qui il envoie à droite ; une flèche par contrepartie,
                   avec le nombre de virements et le total), « libre » (placement automatique de
                   NetworkX, pour un dossier de plusieurs comptes reliés).
    suspects     : comptes colorés en orange (par défaut : classés suspects par le score du 04).
    """
    import networkx as nx
    import numpy as np
    from matplotlib.lines import Line2D

    t = transactions.sort_values("horodatage")
    ordre = _ordre_comptes(t)
    G = nx.DiGraph()
    G.add_nodes_from(ordre)
    etiquettes = {}

    if disposition in ("chaine", "cycle"):
        for r in t.itertuples():
            G.add_edge(r.compte_emetteur, r.compte_destinataire)
            etiquettes[(r.compte_emetteur, r.compte_destinataire)] = (
                f"{_montant(r.montant_ref, devise)}\n{r.horodatage:%d/%m %Hh%M}")
        if disposition == "chaine":
            pos = {c: (float(i), 0.0) for i, c in enumerate(ordre)}
        else:
            a = np.pi / 2 - 2 * np.pi * np.arange(len(ordre)) / len(ordre)
            pos = {c: (float(np.cos(x)), float(np.sin(x))) for c, x in zip(ordre, a)}
    elif disposition == "etoile":
        if centre is None:
            raise ValueError("disposition « etoile » : préciser le compte `centre`")
        agg = t.groupby(["compte_emetteur", "compte_destinataire"])["montant_ref"].agg(["size", "sum"])
        for (e, d), r in agg.iterrows():
            G.add_edge(e, d)
            n = int(r["size"])
            etiquettes[(e, d)] = f"{n} virement{'s' if n > 1 else ''}, {_montant(r['sum'], devise)}"
        gauche = [c for c in ordre if G.has_edge(c, centre)]
        droite = [c for c in ordre if G.has_edge(centre, c) and c not in gauche]
        pos = {centre: (0.0, 0.0)}
        for cotes, x in ((gauche, -1.0), (droite, 1.0)):
            for i, c in enumerate(cotes):
                pos[c] = (x, ((len(cotes) - 1) / 2 - i) * 0.5)
        # deux lignes de texte par voisin : agrandir la figure s'il y a beaucoup de voisins
        hauteur = 0.42 * max(len(gauche), len(droite)) + 1.6
        largeur, actuelle = ax.figure.get_size_inches()
        if hauteur > actuelle:
            ax.figure.set_size_inches(largeur, hauteur)
        G.remove_nodes_from([c for c in list(G.nodes) if c not in pos])
    elif disposition == "libre":
        agg = t.groupby(["compte_emetteur", "compte_destinataire"]).agg(
            n=("montant_ref", "size"), total=("montant_ref", "sum"), premier=("horodatage", "min"))
        for (e, d), r in agg.iterrows():
            G.add_edge(e, d)
            etiquettes[(e, d)] = (f"{_montant(r['total'], devise)}\n{r['premier']:%d/%m %Hh%M}" if r["n"] == 1
                                  else f"{int(r['n'])} virements\n{_montant(r['total'], devise)}")
        pos = {c: (float(x), float(y)) for c, (x, y) in nx.kamada_kawai_layout(G).items()}
    else:
        raise ValueError(f"disposition inconnue : {disposition}")

    suspects = set(suspects)
    # le compte étudié reste bleu ; s'il est aussi suspect, il prend un anneau orange
    couleurs = [SERIE_1 if c == centre else (SERIE_2 if c in suspects else GRIS_NOEUD) for c in G.nodes]
    bords = [SERIE_2 if (c == centre and c in suspects) else ENCRE_2 for c in G.nodes]
    epaisseurs = [3.0 if (c == centre and c in suspects) else 0.6 for c in G.nodes]
    nx.draw_networkx_nodes(G, pos, ax=ax, node_color=couleurs, node_size=380, edgecolors=bords,
                           linewidths=epaisseurs)
    nx.draw_networkx_edges(G, pos, ax=ax, edge_color=ENCRE_2, arrows=True, arrowsize=13, width=1.2,
                           node_size=380, connectionstyle="arc3,rad=0.0")

    # Textes posés à la main pour qu'ils ne se chevauchent pas
    for c, (x, y) in pos.items():
        if disposition == "chaine":
            ax.text(x, y - 0.12, c, rotation=30, ha="right", va="top", fontsize=7.5, color=ENCRE)
        elif disposition == "libre":
            ax.text(x, y + 0.09, c, ha="center", va="bottom", fontsize=7.5, color=ENCRE,
                    fontweight="bold" if c == centre else "normal")
        elif disposition == "cycle":
            ha = "left" if x > 0.3 else ("right" if x < -0.3 else "center")
            ax.text(x * 1.18 + {"left": 0.05, "right": -0.05, "center": 0}[ha], y * 1.18, c, ha=ha,
                    va="center", fontsize=7.5, color=ENCRE)
        elif x == 0:
            ax.text(x, y - 0.2, c, ha="center", va="top", fontsize=7.5, color=ENCRE, fontweight="bold")
        else:
            # le compte d'en face : son nom, puis le nombre de virements et le total échangés
            arete = (c, centre) if x < 0 else (centre, c)
            ax.text(x + (0.07 if x > 0 else -0.07), y, f"{c}\n{etiquettes.get(arete, '')}",
                    ha="left" if x > 0 else "right", va="center", fontsize=7.5, color=ENCRE, linespacing=1.3)
    for (u, v), texte in (etiquettes.items() if disposition != "etoile" else []):
        if u not in pos or v not in pos:
            continue
        (x1, y1), (x2, y2) = pos[u], pos[v]
        if disposition == "chaine":
            xm, ym = (x1 + x2) / 2, 0.1
        elif disposition == "libre":
            if len(etiquettes) > 12:
                continue
            xm, ym = (x1 + x2) / 2, (y1 + y2) / 2
        elif disposition == "cycle":
            xm, ym = (x1 + x2) / 2 * 1.08, (y1 + y2) / 2 * 1.08
        ax.text(xm, ym, texte, ha="center", va="bottom" if disposition == "chaine" else "center",
                fontsize=7, color=ENCRE_2, bbox={"fc": "white", "ec": "none", "alpha": 0.85, "pad": 0.5})

    legende = [Line2D([], [], marker="o", ls="", ms=8, mfc=SERIE_2, mec=ENCRE_2, label=nom_suspects),
               Line2D([], [], marker="o", ls="", ms=8, mfc=GRIS_NOEUD, mec=ENCRE_2, label="autre compte")]
    if centre is not None:
        aussi = centre in suspects
        legende.insert(0, Line2D([], [], marker="o", ls="", ms=8, mfc=SERIE_1,
                                 mec=SERIE_2 if aussi else ENCRE_2, mew=2.5 if aussi else 0.6,
                                 label=f"compte étudié ({centre})" + (", lui aussi classé suspect" if aussi else "")))
    ax.legend(handles=legende, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=len(legende),
              fontsize=8, frameon=False)
    ax.set_axis_off()
    ax.margins(x=0.08, y=0.25)
    if disposition == "chaine":
        ax.set_ylim(-0.75, 0.42)
    if titre:
        ax.set_title(titre)
    return ax
