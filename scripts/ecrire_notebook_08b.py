"""Écrit notebooks/08b_scenario_uemoa_corrige.ipynb à partir du 08 : mêmes calculs, autre jeu.

Usage : env/Scripts/python.exe scripts/ecrire_notebook_08b.py
"""
import copy
import json
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
nb = json.loads((RACINE / "notebooks" / "08_scenario_uemoa.ipynb").read_text(encoding="utf-8"))
cellules = nb["cells"]


def md(texte):
    return {"cell_type": "markdown", "metadata": {}, "source": texte.splitlines(keepends=True)}


def code(texte):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [],
            "source": texte.splitlines(keepends=True)}


def reprise(i, *remplacements):
    c = copy.deepcopy(cellules[i])
    t = "".join(c["source"])
    for old, new in remplacements:
        assert old in t, (i, old[:60])
        t = t.replace(old, new)
    c["source"] = t.splitlines(keepends=True)
    if c["cell_type"] == "code":
        c["outputs"], c["execution_count"] = [], None
    return c


JEU = [('"uemoa"', '"uemoa_b"')]

nouvelles = [
    md("""# 08b — La méthode gelée, sur un second scénario UEMOA, corrigé après coup

**Question.** Au 08, la note était trop belle (134 fois le hasard), à cause de **trois erreurs de notre part** dans la construction du scénario : montants du blanchiment trop gros, espèces réservées aux blanchisseurs, toutes les opérations datées à midi. La note tient-elle quand on corrige ces erreurs ?

**Ce que ce notebook est, et ce qu'il n'est pas.**
- C'est un **test de sensibilité**, pas une preuve indépendante : les corrections ont été choisies **après** avoir vu la note du 08. Le 08 reste tel quel ; la preuve principale reste SAML-D (07).
- Les corrections sont écrites dans `scenario_uemoa_b_a_priori.json`, validé et figé **avant la génération**. Même graine, mêmes réglages que le 08 pour tout le reste. Le jeu a été généré une fois (une première tentative s'est arrêtée au début faute de mémoire, avant toute transaction : `donnees/scenario_uemoa_b/echec_generation_1.txt`).
- La méthode est **gelée** (`methode_gelee.json`), sans aucune retouche. La première cellule vérifie les empreintes de la méthode et du 08b.
- **Une erreur n'est corrigée qu'en partie : les montants.** Les contrôles, faits avant la note, montrent que les virements de blanchiment restent 4,1 fois plus gros que les normaux (médianes), contre 4,6 fois au 08 (section 2)."""),
    reprise(1),
    reprise(2, ("""FICHIERS_UEMOA = ["donnees/resultats/scenario_uemoa_a_priori.json", "lbc/adaptateurs/amlgentex.py",
                  "scripts/creer_scenario_uemoa.py", "donnees/scenario_uemoa/temporal/tx_log.parquet",
                  "donnees/pivot/uemoa_transactions.parquet", "donnees/pivot/uemoa_etiquettes.parquet",
                  "donnees/pivot/uemoa_comptes_exclus.parquet"]""",
                """FICHIERS_UEMOA = ["donnees/resultats/scenario_uemoa_b_a_priori.json", "lbc/adaptateurs/amlgentex_b.py",
                  "scripts/creer_scenario_uemoa_b.py", "donnees/scenario_uemoa_b/temporal/tx_log.parquet",
                  "donnees/pivot/uemoa_b_transactions.parquet", "donnees/pivot/uemoa_b_etiquettes.parquet",
                  "donnees/pivot/uemoa_b_comptes_exclus.parquet", "donnees/resultats/scenario_uemoa_b_controles.json"]""")),
    reprise(3, ('lire_json("scenario_uemoa_a_priori.json")', 'lire_json("scenario_uemoa_b_a_priori.json")'),
            ('"uemoa_comptes_exclus.parquet"', '"uemoa_b_comptes_exclus.parquet"')),
    md("## 2. Les corrections, et ce qui n'est pas corrigé\n\nÉcrit à l'avance (`scenario_uemoa_b_a_priori.json`) :"),
    code("""print(a_priori["nos_erreurs_au_08"], "\\n")
for nom, c in a_priori["corrections"].items():
    print(f"{nom} : {c['correction']}\\n")
print("Non corrigé :")
for nom, c in a_priori["non_corrige"].items():
    print(f"- {nom} : {c if isinstance(c, str) else c['decision']}")"""),
    md("""### Contrôles faits après la génération et avant tout calcul de la méthode

Ils lisent les étiquettes (qui blanchit) **seulement** pour vérifier que les corrections ont pris ; ils ne calculent aucune note. Rapportés tels quels (`scenario_uemoa_b_controles.json`)."""),
    code("""controles = lire_json("scenario_uemoa_b_controles.json")
esp, mt, hr = controles["especes"], controles["montants_entre_clients"], controles["heures"]
print(f"Opérations en espèces : {milliers(esp['operations_en_especes'])} sur {milliers(esp['lignes'])} lignes (08 : 256, toutes chez des blanchisseurs)")
pd.DataFrame({"part des dépenses vers l'extérieur en espèces": esp["part_des_sorties_en_especes_par_groupe"],
              "part des opérations la nuit (0-6 h)": hr["part_nuit_0_6h_par_groupe"],
              "heure moyenne": hr["heure_moyenne_par_groupe"]})"""),
    code("""pd.DataFrame({k: mt[k] for k in ("blanchiment", "normaux")}).T.rename_axis("virements entre clients")"""),
    reprise(12, *JEU),
    md("""**Avertissement avant les résultats : les montants trahissent encore les blanchisseurs.** Médiane d'un virement entre clients : 17 551 FCFA pour le blanchiment, 4 270 FCFA pour le normal, soit 4,1 fois plus (4,6 fois au 08). Remettre notre réglage à égalité n'a presque rien changé : l'essentiel vient du générateur, qui remplit le solde des blanchisseurs avant chaque virement alors que les virements normaux sont plafonnés à 90 % de petits soldes. Ce mécanisme n'a pas été corrigé (`scenario_uemoa_b_a_priori.json`, « non corrigé »). Les variables de montant du score gardent donc un avantage facile, et la note qui suit est à lire avec cette réserve."""),
    reprise(14, ("Les dates n'ont pas d'heure (le générateur donne le jour) : les délais sont donc des multiples de 24 h.",
                 "Les heures sont tirées au hasard, en respectant l'ordre réel du simulateur dans la journée (correction 3)."),
            ("## 3. Le suivi de l'argent et les seuils traduits pour le scénario", "## 3. Le suivi de l'argent et les seuils traduits pour le scénario 08b")),
]
for i in range(15, 41):
    c = cellules[i]
    t = "".join(c["source"])
    rempl = [(a, b) for a, b in JEU if a in t]
    for a, b in (('"scenario_uemoa" / "spatial"', '"scenario_uemoa_b" / "spatial"'),
                 ('"08_rappel_par_schema"', '"08b_rappel_par_schema"'), ('"08_trois_jeux"', '"08b_quatre_jeux"'),
                 ('"Scénario UEMOA, test : tentatives retrouvées par schéma"', '"Scénario UEMOA corrigé (08b), test : tentatives retrouvées par schéma"'),
                 ('"La méthode gelée sur trois jeux (test)"', '"La méthode gelée sur les quatre jeux (test)"')):
        if a in t:
            rempl.append((a, b))
    if i == 34:
        rempl += [('comp["scénario UEMOA (jamais vu)"]',
                   'comp["scénario UEMOA 08, nos erreurs"] = {"règle passerelle (03)": 0.573, "compte (04)": 77.723,\n'
                   '                                          "circuit (05)": 62.049, "compte + circuit (06)": 134.270}\n'
                   'comp["scénario UEMOA 08b, corrigé"]')]
    if i == 35:
        rempl += [("color=[g.GRIS_NOEUD, g.SERIE_1, g.SERIE_2]", 'color=[g.GRIS_NOEUD, g.SERIE_1, g.SERIE_2, "#7f8c8d"]'),
                  ("ncol=3", "ncol=4")]
    if i == 33:
        rempl += [("## 8. Les trois jeux côte à côte", "## 8. Les quatre jeux côte à côte"),
                  ("SAML-D : notebook 07 (test).", "SAML-D : notebook 07 (test). Scénario 08 : notebook 08 (test).")]
    if i == 41:
        continue
    if i == 20:
        rempl += [('critere = a_priori["evaluation"]["critere_de_reussite_annonce"]',
                   'critere = lire_json("scenario_uemoa_a_priori.json")["evaluation"]["critere_de_reussite_annonce"]   # mêmes critères qu\'au 08')]
    nouvelles.append(reprise(i, *rempl) if rempl else reprise(i))
nouvelles.append(md("---\n# Constats\n\n*(écrits après lecture des résultats ci-dessus)*"))

nb["cells"] = nouvelles
sortie = RACINE / "notebooks" / "08b_scenario_uemoa_corrige.ipynb"
sortie.write_text(json.dumps(nb, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
print("écrit", sortie, len(nouvelles), "cellules")
