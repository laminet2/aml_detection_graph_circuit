"""Le circuit de l'argent (axe 2) : chemins, formes et voisinage de chaque compte, sans étiquettes.

On suit l'argent **d'un compte au suivant** grâce aux liens du notebook 03 (premier entré, premier
sorti) : quand B renvoie de l'argent, on sait de quelle entrée il vient. Une entrée est un
**relais** si elle ressort en grande partie (règle passerelle fixée à la main). Un **lien** relie
la transaction qui a apporté l'argent sur un relais (A → B) à une transaction qu'elle a payée
(B → C). Enchaîner les liens donne des **chemins** A → B → C → D…

Trois familles de variables par compte, toutes avec le sens suspect « haut » :
- chemins : combien de relais l'argent a traversés avant d'arriver, après être parti, en tout ;
- formes : rassemblement venant de relais, dispersion vers des relais, cycles (l'argent revient) ;
- voisinage : de combien de comptes **déjà classés suspects** par le score du compte (04) il
  reçoit, ou à combien il envoie, et quelle part de l'argent cela représente.

Aucune étiquette n'est lue ici.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# nom : (famille, sens suspect, morceau de phrase, format, comparatif) — même forme que lbc.profils
VARIABLES_CIRCUIT = {
    "relais_en_amont":   ("chemins", "haut", "reçoit de l'argent qui a déjà traversé {v} relais", "n", "plus que"),
    "relais_en_aval":    ("chemins", "haut", "envoie de l'argent qui traverse ensuite {v} relais", "n", "plus que"),
    "longueur_chaine":   ("chemins", "haut", "fait partie d'une chaîne de {v} virements de relais en relais", "n",
                          "plus que"),
    "n_emetteurs_relais": ("formes", "haut", "reçoit de {v} comptes qui font eux-mêmes passer l'argent", "n",
                           "plus que"),
    "n_destinataires_relais": ("formes", "haut", "envoie à {v} comptes qui font ensuite passer l'argent", "n",
                               "plus que"),
    "n_cycles":          ("formes", "haut", "voit revenir son argent après un circuit ({v} fois)", "n", "plus que"),
    "n_emetteurs_suspects": ("voisinage", "haut", "reçoit de {v} comptes eux-mêmes classés suspects", "n",
                             "plus que"),
    "part_recue_de_suspects": ("voisinage", "haut", "reçoit {v} de son argent de comptes classés suspects", "p",
                               "plus que"),
    "n_destinataires_suspects": ("voisinage", "haut", "envoie à {v} comptes classés suspects", "n", "plus que"),
    "part_envoyee_a_suspects": ("voisinage", "haut", "envoie {v} de son argent à des comptes classés suspects",
                                "p", "plus que"),
}


def tableau_variables() -> pd.DataFrame:
    return pd.DataFrame(
        [(nom, f, s, p.replace("{v}", "…")) for nom, (f, s, p, _, _) in VARIABLES_CIRCUIT.items()],
        columns=["variable", "famille", "sens suspect", "en phrase"]).set_index("variable")


def transactions_du_graphe(tx: pd.DataFrame, periode: str, exclus=()) -> pd.DataFrame:
    """Transactions de la période, sans virement vers soi-même ni compte exclu (les géants)."""
    exclus = set(exclus)
    t = tx[(tx["periode"] == periode) & ~tx["auto_virement"]]
    if exclus:
        t = t[~t["compte_emetteur"].isin(exclus) & ~t["compte_destinataire"].isin(exclus)]
    return t[["id_tx", "horodatage", "compte_emetteur", "compte_destinataire", "montant_ref"]].reset_index(drop=True)


def liens_du_graphe(liens: pd.DataFrame, relais_ids, t: pd.DataFrame) -> pd.DataFrame:
    """Liens partant d'une entrée relais, dont les deux transactions sont dans `t`.

    Ajoute l'émetteur de l'entrée (d'où vient l'argent) et le destinataire de la sortie (où il va).
    """
    l = liens[liens["id_tx_entree"].isin(relais_ids)]
    ids = pd.Index(t["id_tx"])
    pe, ps = ids.get_indexer(l["id_tx_entree"]), ids.get_indexer(l["id_tx_sortie"])
    garde = (pe >= 0) & (ps >= 0)
    pe, ps = pe[garde], ps[garde]
    return pd.DataFrame({
        "entree": pe,                                         # position dans t
        "sortie": ps,
        "origine": t["compte_emetteur"].to_numpy()[pe],
        "relais": t["compte_destinataire"].to_numpy()[pe],
        "arrivee": t["compte_destinataire"].to_numpy()[ps],
        "montant": l["montant"].to_numpy()[garde],
    })


def chemins(n_tx: int, l: pd.DataFrame, iter_max: int = 100) -> pd.DataFrame:
    """Pour chaque transaction : nombre de relais traversés **avant** (amont) et **après** (aval).

    amont(B → C) = 1 + amont(A → B) si l'argent de A → B a payé B → C (longueur du plus long chemin).
    Calcul par itérations : à l'étape k, tous les chemins de k liens sont connus.
    """
    src, dst = l["entree"].to_numpy(), l["sortie"].to_numpy()
    amont = np.zeros(n_tx, np.int32)
    aval = np.zeros(n_tx, np.int32)
    converge = False
    for _ in range(iter_max):
        a2, v2 = amont.copy(), aval.copy()
        np.maximum.at(a2, dst, amont[src] + 1)
        np.maximum.at(v2, src, aval[dst] + 1)
        if np.array_equal(a2, amont) and np.array_equal(v2, aval):
            converge = True
            break
        amont, aval = a2, v2
    res = pd.DataFrame({"amont": amont, "aval": aval})
    res.attrs["converge"] = converge
    return res


def cycles(l: pd.DataFrame, etapes_max: int = 6, lignes_max: int = 20_000_000) -> pd.Series:
    """Nombre de retours de l'argent à son point de départ, par compte d'origine.

    On part de chaque lien (A → B payé, puis B → C) avec l'origine A et on suit les liens suivants ;
    un cycle est trouvé quand l'argent arrive sur A en au plus `etapes_max` virements.
    """
    suivants = l[["entree", "sortie", "arrivee"]].rename(columns={"entree": "tx"})
    front = pd.DataFrame({"tx": l["sortie"].to_numpy(), "origine": l["origine"].to_numpy(),
                          "arrivee": l["arrivee"].to_numpy()}).drop_duplicates(["tx", "origine"])
    trouves = []
    for _ in range(2, etapes_max + 1):
        fermes = front["arrivee"] == front["origine"]
        trouves.append(front.loc[fermes, ["tx", "origine"]])
        front = front[~fermes]
        if front.empty or len(front) > lignes_max:
            break
        front = (front[["tx", "origine"]].merge(suivants, on="tx")
                 [["sortie", "origine", "arrivee"]].rename(columns={"sortie": "tx"})
                 .drop_duplicates(["tx", "origine"]))
    t = pd.concat(trouves).drop_duplicates()
    return t.groupby("origine").size().rename("n_cycles")


def variables(t: pd.DataFrame, l: pd.DataFrame, score_compte: pd.Series, part_suspects: float = 0.01,
              etapes_max: int = 6) -> pd.DataFrame:
    """Les variables de circuit de chaque compte actif dans `t` (voir VARIABLES_CIRCUIT).

    score_compte : score sans étiquette du notebook 04 sur la même période (pour le voisinage).
    """
    ch = chemins(len(t), l)
    em, de = t["compte_emetteur"], t["compte_destinataire"]
    amont, aval = ch["amont"].to_numpy(), ch["aval"].to_numpy()
    longueur = np.where((amont + aval) > 0, amont + aval + 1, 0)

    comptes = pd.Index(pd.concat([em, de]).unique(), name="compte")
    v = pd.DataFrame(index=comptes)
    v["relais_en_amont"] = pd.Series(amont).groupby(de.to_numpy()).max()
    v["relais_en_aval"] = pd.Series(aval).groupby(em.to_numpy()).max()
    v["longueur_chaine"] = pd.concat([pd.Series(longueur, index=em.to_numpy()),
                                      pd.Series(longueur, index=de.to_numpy())]).groupby(level=0).max()
    v["n_emetteurs_relais"] = em[amont > 0].groupby(de[amont > 0].to_numpy()).nunique()
    v["n_destinataires_relais"] = de[aval > 0].groupby(em[aval > 0].to_numpy()).nunique()
    v["n_cycles"] = cycles(l, etapes_max)

    # Voisinage : comptes du top `part_suspects` du score du compte (04), sur la même période
    seuil = score_compte.quantile(1 - part_suspects)
    suspects = set(score_compte.index[score_compte >= seuil])
    em_s, de_s = em.isin(suspects).to_numpy(), de.isin(suspects).to_numpy()
    m = t["montant_ref"].to_numpy()
    v["n_emetteurs_suspects"] = em[em_s].groupby(de[em_s].to_numpy()).nunique()
    v["part_recue_de_suspects"] = (pd.Series(np.where(em_s, m, 0.0)).groupby(de.to_numpy()).sum()
                                   / pd.Series(m).groupby(de.to_numpy()).sum())
    v["n_destinataires_suspects"] = de[de_s].groupby(em[de_s].to_numpy()).nunique()
    v["part_envoyee_a_suspects"] = (pd.Series(np.where(de_s, m, 0.0)).groupby(em.to_numpy()).sum()
                                    / pd.Series(m).groupby(em.to_numpy()).sum())

    compteurs = [c for c in v.columns if not c.startswith("part_")]
    v[compteurs] = v[compteurs].fillna(0).astype(np.int64)
    v.attrs["chemins_converges"] = ch.attrs["converge"]
    v.attrs["seuil_suspect"] = float(seuil)
    return v[list(VARIABLES_CIRCUIT)]


def dossiers(comptes, t: pd.DataFrame) -> pd.Series:
    """Regroupe des comptes (le haut d'un classement) en dossiers : deux comptes de la liste reliés
    par au moins un virement de `t` sont dans le même dossier (composantes connexes).

    Renvoie, pour chaque compte, le numéro de son dossier (0, 1, 2… dans l'ordre de `comptes`).
    """
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components

    comptes = pd.Index(comptes)
    i, j = comptes.get_indexer(t["compte_emetteur"]), comptes.get_indexer(t["compte_destinataire"])
    garde = (i >= 0) & (j >= 0) & (i != j)
    n = len(comptes)
    m = coo_matrix((np.ones(garde.sum()), (i[garde], j[garde])), shape=(n, n))
    _, etiq = connected_components(m, directed=False)
    premier = pd.Series(np.arange(n)).groupby(etiq).min()          # numéroter dans l'ordre de la liste
    ordre = pd.Series(np.arange(len(premier)), index=premier.sort_values().index)
    return pd.Series(ordre.loc[etiq].to_numpy(), index=comptes, name="dossier")


def chaine_exemple(t: pd.DataFrame, l: pd.DataFrame, compte: str, longueur_max: int = 8) -> pd.DataFrame:
    """Une chaîne passant par `compte` : on remonte puis on descend le lien le plus gros à chaque étape."""
    ch = chemins(len(t), l)
    amont, aval = ch["amont"].to_numpy(), ch["aval"].to_numpy()
    touche = np.flatnonzero(((t["compte_emetteur"] == compte) | (t["compte_destinataire"] == compte)).to_numpy())
    if len(touche) == 0:
        return t.iloc[[]]
    depart = touche[np.argmax((amont + aval)[touche])]
    par_sortie = l.sort_values("montant", ascending=False).drop_duplicates("sortie").set_index("sortie")["entree"]
    par_entree = l.sort_values("montant", ascending=False).drop_duplicates("entree").set_index("entree")["sortie"]
    avant, x = [], depart
    while x in par_sortie.index and len(avant) < longueur_max:
        x = par_sortie[x]
        avant.append(x)
    apres, x = [], depart
    while x in par_entree.index and len(apres) < longueur_max:
        x = par_entree[x]
        apres.append(x)
    ordre = avant[::-1] + [depart] + apres
    return t.iloc[ordre].reset_index(drop=True)
