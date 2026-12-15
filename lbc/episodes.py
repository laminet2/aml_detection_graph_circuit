"""Épisodes (une entrée d'argent = un épisode) et règle passerelle.

Chaque **entrée** d'argent sur un compte devient un **épisode** : combien en est ressorti, en combien
de temps, vers combien de comptes. Pour savoir de quelle entrée vient l'argent qui sort, deux
conventions (« attribution ») :
- « fifo », premier entré, premier sorti : l'argent sort de l'entrée **la plus ancienne** encore présente ;
- « lifo », dernier entré, premier sorti : l'argent sort de l'entrée **la plus récente** encore présente.

Avec 10 jours d'observation, on ignore ce que chaque compte avait avant. En FIFO, ce solde inconnu
est en tête de file et absorbe les premières sorties ; en LIFO, il est au fond de la pile et n'est
touché que si toutes les entrées observées sont vidées.

FIFO, méthode de calcul (sans boucle sur les comptes)
------------------------------------------------------
On aligne, pour chaque compte, les entrées bout à bout sur une « règle graduée » en centimes :
la 1re entrée occupe [0, m1), la 2e [m1, m1+m2), etc. On fait de même pour les sorties. Avec le
premier entré, premier sorti, la sortie qui occupe [a, b) a été payée exactement par les entrées
qui recouvrent [a, b) : il suffit de chercher ces recouvrements (np.searchsorted).

Le **solde de départ** est inconnu : si un compte envoie plus qu'il n'a reçu jusque-là, c'est
qu'il avait déjà de l'argent. On place en tête une entrée fictive « solde de départ », juste assez
grande pour que le compte ne soit jamais à découvert ; elle n'est jamais comptée comme épisode.
À la même minute, une entrée est rangée **avant** une sortie (l'argent arrive, puis repart).

LIFO : une pile par compte, parcourue dans le temps (boucle Python, quelques minutes).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

PARTS_DELAI = (50, 80, 90)   # délais calculés : temps pour que 50 %, 80 %, 90 % de l'entrée ressorte


def _debuts_de_groupe(cles: np.ndarray) -> np.ndarray:
    """Positions où commence chaque groupe dans un tableau déjà trié par groupe."""
    return np.flatnonzero(np.r_[True, cles[1:] != cles[:-1]])


def _cumul_par_groupe(valeurs: np.ndarray, groupe: np.ndarray, debuts: np.ndarray) -> np.ndarray:
    """Somme cumulée qui repart de zéro au début de chaque groupe."""
    cs = np.cumsum(valeurs)
    avant = cs[debuts] - valeurs[debuts]
    return cs - avant[groupe]


def construire_episodes(tx: pd.DataFrame, attribution: str = "fifo") -> pd.DataFrame:
    """Un épisode par entrée d'argent sur un compte (transactions entre comptes, hors période exclue).

    tx : transactions pivot (colonnes compte_emetteur, compte_destinataire, horodatage, montant_ref,
         id_tx, periode, auto_virement).
    attribution : « fifo » (premier entré, premier sorti) ou « lifo » (dernier entré, premier sorti) :
         de quelle entrée vient l'argent qui sort.
    """
    f = _flux(tx)
    paires = _paires(f, attribution)
    return _resumer(paires, f["compte"], f["contrepartie"], f["t"], f["cents"], f["id_tx"], f["periode"],
                    f["entree"], f["comptes"], f["fin_observation"])


def construire_liens(tx: pd.DataFrame, attribution: str = "fifo") -> pd.DataFrame:
    """Les liens « telle entrée a payé telle sortie » : le suivi de l'argent d'un compte au suivant.

    Une ligne par morceau d'entrée parti dans une sortie : la transaction qui a apporté l'argent
    (id_tx_entree, sur le compte relais), la transaction qui l'a fait repartir (id_tx_sortie) et le
    montant concerné. Même convention que les épisodes (le solde de départ ne crée aucun lien).
    """
    f = _flux(tx)
    return _liens(f, _paires(f, attribution))


def construire_episodes_et_liens(tx: pd.DataFrame, attribution: str = "fifo") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Les épisodes et les liens d'un seul passage (utile en LIFO, dont le calcul est lent)."""
    f = _flux(tx)
    paires = _paires(f, attribution)
    liens = _liens(f, paires)
    episodes = _resumer(paires, f["compte"], f["contrepartie"], f["t"], f["cents"], f["id_tx"], f["periode"],
                        f["entree"], f["comptes"], f["fin_observation"])
    return episodes, liens


def _liens(f: dict, paires: pd.DataFrame) -> pd.DataFrame:
    e = np.flatnonzero(f["entree"])
    pos_e = e[paires["entree"].to_numpy()]
    pos_s = paires["sortie"].to_numpy()
    return pd.DataFrame({
        "id_tx_entree": f["id_tx"][pos_e],
        "id_tx_sortie": f["id_tx"][pos_s],
        "relais": f["comptes"][f["compte"][pos_e]],
        "montant": paires["cents"].to_numpy() / 100,
        "delai_h": (f["t"][pos_s] - f["t"][pos_e]) / 3600,
    })


def _paires(f: dict, attribution: str) -> pd.DataFrame:
    if attribution == "fifo":
        return _paires_fifo(f["compte"], f["sens"], f["t"], f["cents"], f["contrepartie"], f["debuts"],
                            f["groupe"], f["entree"])
    if attribution == "lifo":
        return _paires_lifo(f["compte"], f["sens"], f["t"], f["cents"], f["contrepartie"])
    raise ValueError(f"attribution inconnue : {attribution}")


def _flux(tx: pd.DataFrame) -> dict:
    """Chaque transaction deux fois (entrée du destinataire, sortie de l'émetteur), triée par compte et temps."""
    tx = tx[(tx["periode"] != "hors_periode") & ~tx["auto_virement"]]
    n = len(tx)
    fin_observation = tx["horodatage"].max()

    # --- 1. Un seul « flux » : chaque transaction y figure deux fois -----------------------------
    #   comme ENTRÉE sur le compte destinataire, et comme SORTIE sur le compte émetteur.
    codes, comptes = pd.factorize(pd.concat([tx["compte_destinataire"], tx["compte_emetteur"]],
                                            ignore_index=True))
    compte = codes                                         # n entrées puis n sorties
    contrepartie = np.concatenate([codes[n:], codes[:n]])  # qui a payé / qui a reçu
    sens = np.r_[np.zeros(n, np.int8), np.ones(n, np.int8)]  # 0 = entrée, 1 = sortie
    t = np.tile(tx["horodatage"].to_numpy().astype("datetime64[s]").astype(np.int64), 2)
    cents = np.tile(np.round(tx["montant_ref"].to_numpy() * 100).astype(np.int64), 2)
    id_tx = np.tile(tx["id_tx"].to_numpy(), 2)
    periode = np.tile(tx["periode"].astype(str).to_numpy(), 2)

    # Montants inférieurs à un demi-centime : ignorés (ils n'occupent aucune place sur la règle)
    garde = cents > 0
    compte, contrepartie, sens, t, cents, id_tx, periode = (
        x[garde] for x in (compte, contrepartie, sens, t, cents, id_tx, periode))

    # Tri : par compte, puis dans le temps, entrée avant sortie à la même minute
    ordre = np.lexsort((id_tx, sens, t, compte))
    compte, contrepartie, sens, t, cents, id_tx, periode = (
        x[ordre] for x in (compte, contrepartie, sens, t, cents, id_tx, periode))

    debuts = _debuts_de_groupe(compte)
    groupe = np.repeat(np.arange(len(debuts)), np.diff(np.r_[debuts, len(compte)]))
    entree = sens == 0
    return {"compte": compte, "contrepartie": contrepartie, "sens": sens, "t": t, "cents": cents,
            "id_tx": id_tx, "periode": periode, "debuts": debuts, "groupe": groupe, "entree": entree,
            "comptes": comptes, "fin_observation": fin_observation}


def _paires_fifo(compte, sens, t, cents, contrepartie, debuts, groupe, entree) -> pd.DataFrame:
    """Premier entré, premier sorti : (entrée, instant de sortie, centimes, destinataire), rangées par entrée."""
    # --- 2. Solde de départ minimal (pour ne jamais être à découvert) -----------------------------
    solde = _cumul_par_groupe(np.where(entree, cents, -cents), groupe, debuts)
    depart = np.maximum(0, -np.minimum.reduceat(solde, debuts))

    # --- 3. Positions sur la règle graduée ------------------------------------------------------
    total_entrees = np.add.reduceat(np.where(entree, cents, 0), debuts)
    longueur = depart + total_entrees
    decalage = np.r_[0, np.cumsum(longueur)[:-1]]          # chaque compte a sa portion de règle
    cum_in = _cumul_par_groupe(np.where(entree, cents, 0), groupe, debuts)
    cum_out = _cumul_par_groupe(np.where(entree, 0, cents), groupe, debuts)

    e = np.flatnonzero(entree)
    s = np.flatnonzero(~entree)
    fin_e = decalage[groupe[e]] + depart[groupe[e]] + cum_in[e]
    fin_s = decalage[groupe[s]] + cum_out[s]
    deb_s = fin_s - cents[s]

    # Entrées fictives « solde de départ », placées en tête de chaque compte qui en a besoin
    g_dep = np.flatnonzero(depart > 0)
    deb_tranches = np.r_[decalage[g_dep], fin_e - cents[e]]
    fin_tranches = np.r_[decalage[g_dep] + depart[g_dep], fin_e]
    quelle_entree = np.r_[np.full(len(g_dep), -1), np.arange(len(e))]   # -1 = solde de départ
    o = np.argsort(deb_tranches, kind="stable")
    deb_tranches, fin_tranches, quelle_entree = deb_tranches[o], fin_tranches[o], quelle_entree[o]

    # --- 4. Recouvrements : quelle(s) entrée(s) ont payé chaque sortie --------------------------
    premiere = np.searchsorted(fin_tranches, deb_s, side="right")
    apres_derniere = np.searchsorted(deb_tranches, fin_s, side="left")
    nb = apres_derniere - premiere
    k = np.repeat(np.arange(len(s)), nb)                                  # sortie concernée
    j = np.repeat(premiere, nb) + (np.arange(nb.sum()) - np.repeat(np.cumsum(nb) - nb, nb))
    part = np.minimum(fin_s[k], fin_tranches[j]) - np.maximum(deb_s[k], deb_tranches[j])
    ok = (part > 0) & (quelle_entree[j] >= 0)
    k, j, part = k[ok], j[ok], part[ok]
    i_ent = quelle_entree[j]                                              # n° d'entrée (dans e)

    # Les paires sont rangées par entrée puis dans le temps : on peut cumuler par entrée.
    return pd.DataFrame({"entree": i_ent, "t_sortie": t[s[k]], "cents": part,
                         "destinataire": contrepartie[s[k]], "sortie": s[k]})


def _paires_lifo(compte, sens, t, cents, contrepartie) -> pd.DataFrame:
    """Dernier entré, premier sorti : chaque sortie est prise sur l'entrée la plus récente encore présente.

    Une pile par compte. Le solde de départ est au fond de la pile : on n'y touche que si toutes les
    entrées observées sont vidées, et sa taille (inconnue) ne change donc rien au calcul.
    Boucle Python sur les mouvements (déjà triés par compte, temps, entrée avant sortie).
    """
    num_entree = (np.cumsum(sens == 0) - 1).tolist()      # n° de l'entrée (dans l'ordre des entrées)
    compte_l, sens_l, t_l = compte.tolist(), sens.tolist(), t.tolist()
    cents_l, cp_l = cents.tolist(), contrepartie.tolist()
    o_e, o_t, o_c, o_d, o_s = [], [], [], [], []
    pile_i, pile_r = [], []                               # entrées présentes et ce qu'il en reste
    precedent = -1
    for x in range(len(compte_l)):
        if compte_l[x] != precedent:                      # nouveau compte : pile vide
            pile_i, pile_r, precedent = [], [], compte_l[x]
        if sens_l[x] == 0:
            pile_i.append(num_entree[x])
            pile_r.append(cents_l[x])
            continue
        reste = cents_l[x]
        while reste > 0 and pile_i:
            r = pile_r[-1]
            pris = r if r <= reste else reste
            o_e.append(pile_i[-1]); o_t.append(t_l[x]); o_c.append(pris); o_d.append(cp_l[x]); o_s.append(x)
            reste -= pris
            if pris == r:
                pile_i.pop(); pile_r.pop()
            else:
                pile_r[-1] = r - pris
        # ce qui reste éventuellement est payé par le solde de départ (aucun épisode)
    paires = pd.DataFrame({"entree": np.array(o_e, dtype=np.int64), "t_sortie": np.array(o_t, dtype=np.int64),
                           "cents": np.array(o_c, dtype=np.int64), "destinataire": np.array(o_d, dtype=np.int64),
                           "sortie": np.array(o_s, dtype=np.int64)})
    return paires.sort_values(["entree", "t_sortie"], kind="stable", ignore_index=True)


def _resumer(paires, compte, contrepartie, t, cents, id_tx, periode, entree, comptes, fin_observation):
    """Une ligne par entrée (= épisode) à partir des paires (entrée, sortie), rangées par entrée puis temps."""
    e = np.flatnonzero(entree)
    paires["cumul"] = paires.groupby("entree")["cents"].cumsum()

    # --- 5. Résumé par entrée = épisode ---------------------------------------------------------
    ep = pd.DataFrame({
        "compte": comptes[compte[e]],
        "id_tx": id_tx[e],
        "horodatage": pd.to_datetime(t[e], unit="s"),
        "periode": periode[e],
        "emetteur": comptes[contrepartie[e]],
        "montant": cents[e] / 100,
    })
    ressorti = np.bincount(paires["entree"], weights=paires["cents"], minlength=len(e))
    ep["montant_ressorti"] = ressorti / 100
    ep["part_ressortie"] = ressorti / cents[e]
    premiere_sortie = paires.drop_duplicates("entree")
    ep["delai_premiere_sortie_h"] = np.nan
    ep.loc[premiere_sortie["entree"].to_numpy(), "delai_premiere_sortie_h"] = (
        (premiere_sortie["t_sortie"].to_numpy() - t[e][premiere_sortie["entree"].to_numpy()]) / 3600)
    for p in PARTS_DELAI:
        seuil = np.ceil(cents[e] * p / 100)
        atteint = paires[paires["cumul"].to_numpy() >= seuil[paires["entree"].to_numpy()]].drop_duplicates("entree")
        col = f"delai_{p}_h"
        ep[col] = np.nan
        ep.loc[atteint["entree"].to_numpy(), col] = (
            (atteint["t_sortie"].to_numpy() - t[e][atteint["entree"].to_numpy()]) / 3600)
    dest = paires[["entree", "destinataire"]].drop_duplicates()
    ep["nb_destinataires"] = np.bincount(dest["entree"], minlength=len(e))
    ep["duree_observee_h"] = (fin_observation - ep["horodatage"]).dt.total_seconds() / 3600
    ep["periode"] = pd.Categorical(ep["periode"], categories=["train", "test"])
    return ep


# ------------------------------------------------------------------------------------------------
# Règle passerelle
# ------------------------------------------------------------------------------------------------
SCORES = ("part", "nombre", "plus_gros", "total")


@dataclass(frozen=True)
class Passerelle:
    """Paramètres **relatifs** de la règle (choisis une fois sur le train d'AMLworld, puis gelés).

    part_montant   : l'entrée est parmi les `part_montant` montants les plus élevés (0,05 = 5 %)
    part_ressortie : au moins cette part de l'entrée est ressortie (en %, parmi 50, 80, 90)
    part_delai     : et elle est ressortie parmi les `part_delai` épisodes les plus rapides
    score          : comment résumer un compte (voir score_comptes)
    attribution    : convention des épisodes utilisée (« fifo » ou « lifo », voir construire_episodes)
    """
    part_montant: float = 0.05
    part_ressortie: int = 80
    part_delai: float = 0.25
    score: str = "part"
    attribution: str = "fifo"

    def dict(self) -> dict:
        return asdict(self)


def seuils(episodes_ref: pd.DataFrame, regle: Passerelle) -> dict:
    """Traduit les paramètres relatifs en valeurs (montant en devise, délai en heures).

    Calculé sur des épisodes de référence (le train du jeu), **sans étiquettes**.
    """
    col = f"delai_{regle.part_ressortie}_h"
    delais = episodes_ref[col].dropna()
    return {
        "montant_min": float(episodes_ref["montant"].quantile(1 - regle.part_montant)),
        "delai_max_h": float(delais.quantile(regle.part_delai)) if len(delais) else np.nan,
        "colonne_delai": col,
    }


def marquer(episodes: pd.DataFrame, regle: Passerelle, s: dict) -> pd.Series:
    """Vrai pour les épisodes « passerelle » : montant assez gros, part voulue ressortie dans le délai fixé."""
    return ((episodes["montant"] >= s["montant_min"])
            & (episodes[f"delai_{regle.part_ressortie}_h"] <= s["delai_max_h"]))   # NaN -> faux


def score_comptes(episodes: pd.DataFrame, passerelle: pd.Series, mode: str = "part") -> pd.Series:
    """Score des comptes qui ont au moins un épisode passerelle (les autres valent 0).

    mode :
      « part »      : part des entrées du compte qui sont des passerelles (1 = tout ce qui entre repasse)
      « nombre »    : nombre d'épisodes passerelle (favorise les comptes très actifs)
      « plus_gros » : plus gros montant passé en un épisode
      « total »     : montant total passé
    Pour « part » et « nombre », les ex aequo sont départagés par le montant total passé
    (ajout d'une fraction inférieure à l'écart entre deux valeurs).
    """
    if mode not in SCORES:
        raise ValueError(f"mode inconnu : {mode}")
    p = episodes[passerelle]
    if p.empty:
        return pd.Series(dtype=float, name="score")
    agg = p.groupby("compte").agg(n=("montant", "size"), passe=("montant_ressorti", "sum"),
                                  plus_gros=("montant_ressorti", "max"))
    departage = agg["passe"].rank(pct=True)
    if mode == "nombre":
        s = agg["n"] + departage * 0.999
    elif mode == "part":
        entrees = episodes.groupby("compte").size().reindex(agg.index)
        s = agg["n"] / entrees + departage * 1e-6
    elif mode == "plus_gros":
        s = agg["plus_gros"]
    else:
        s = agg["passe"]
    return s.rename("score")


def raison(ep: pd.Series, regle: Passerelle, devise: str = "$") -> str:
    """Phrase lisible par un analyste pour un épisode passerelle."""
    def nombre(x):
        return f"{x:,.0f}".replace(",", " ")
    delai = ep[f"delai_{regle.part_ressortie}_h"]
    duree = (f"{delai * 60:.0f} min" if delai < 1 else
             (f"{delai:.0f} h" if delai < 48 else f"{delai / 24:.1f} jours".replace(".", ",")))
    n = int(ep["nb_destinataires"])
    return (f"Le {ep['horodatage']:%d/%m à %Hh%M}, a reçu {nombre(ep['montant'])} {devise} de {ep['emetteur']} "
            f"et en a fait ressortir {ep['part_ressortie']:.0%} ({regle.part_ressortie} % en {duree}) "
            f"vers {n} compte{'s' if n > 1 else ''}.")
