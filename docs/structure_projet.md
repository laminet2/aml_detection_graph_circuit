# Structure du projet : du compte au circuit, détecter le blanchiment d'argent sans exemples étiquetés

> *Application aux établissements financiers de l'UEMOA.*
> Projet de certificat en data science. Données **publiques uniquement** (IBM AMLworld, SAML-D, puis un jeu
> synthétique calibré UEMOA généré avec AMLGentex — voir `reports/Données LBC zone UEMOA.md`).
> Aucune donnée d'entreprise. Rédigé le 27/11/2026.

---

## 1. La question

> **Regarder le circuit de l'argent améliore-t-il la détection du blanchiment,
> par rapport à l'analyse compte par compte, sans étiquettes pour apprendre ?**

Sous-questions :
1. Une méthode **non supervisée et explicable** retrouve-t-elle les comptes impliqués dans du blanchiment ?
2. Quels **schémas** (éventail, cycle, dispersion-regroupement, relais…) retrouve-t-elle, lesquels rate-t-elle ?
3. Que **gagne-t-on** en ajoutant les informations du graphe (chemins, formes, voisinage) ?
4. À quelle distance est-on d'un modèle **supervisé** (plafond de comparaison) ?
5. La méthode est-elle **transposable** d'un jeu de données à l'autre sans réécriture ?

## 2. Les données

| Jeu | Rôle | Étiquettes utilisées pour |
|---|---|---|
| **IBM AMLworld HI-Small** (~5 M transactions) | jeu principal du graphe : schémas décrits tentative par tentative | évaluation seulement |
| **SAML-D** (~9,5 M transactions, typologies nommées) | second jeu : vérifier la transposabilité, détail par typologie | évaluation seulement |
| *Berka (option)* | données réelles sans étiquettes, injection de cas synthétiques | — |

**Règle d'or : les étiquettes ne servent jamais à construire le score**, uniquement à le mesurer
(sauf le modèle supervisé de comparaison, présenté à part).

## 3. Les deux axes

```
            Transactions (format commun, « modèle pivot »)
                         │
        ┌────────────────┴────────────────┐
        ▼                                 ▼
  AXE 1 : LE COMPTE                 AXE 2 : LE CIRCUIT
  suivi de chaque entrée            suivi de l'argent de compte en compte
  (premier entré, premier sorti)    chemins A → B → C (délai, montant conservé)
  règle passerelle                  formes : cycles, éventails, relais
  profil lisible + pairs            groupes de comptes (option)
  score non supervisé               variables de graphe par compte
        │                                 │
        └──────────────┬──────────────────┘
                       ▼
         SCORE COMBINÉ  (compte + graphe)
                       ▼
         ÉVALUATION : avec / sans graphe, par schéma, stabilité, sensibilité
                       ▼
         EXPLICATIONS en phrases  +  plafond supervisé (option : GNN)
```

## 4. Organisation du code

```
detection_blanchiment/
  lbc/
    import_donnees.py  téléchargement Kaggle, conversion CSV → Parquet, manifeste
    exploration.py     taux par modalité, activité et étiquettes par compte
    pivot.py           schéma commun (colonnes, types, contrôles)
    adaptateurs/
      amlworld.py      AMLworld → pivot (+ lecture du fichier des schémas)
      saml_d.py        SAML-D → pivot
    qualite.py         rapport de complétude, bilan des périodes, comptes et tentatives par période
    episodes.py        épisodes par entrée (FIFO ou LIFO), règle passerelle
    circuits.py        liens entre comptes, chemins de relais, formes (rassemblement, dispersion, cycles), voisinage
    profils.py         variables par compte, groupes de pairs
    score.py           queues orientées (type ECOD), Isolation Forest, LOF, kNN, combinaison
    evaluation.py      étiquettes compte / tentative, métriques, stabilité, sensibilité
    explications.py    raisons en phrases
    graphiques.py      style commun des figures
  notebooks/           un notebook = une étape (ci-dessous)
  tests/               tests unitaires sur petits cas faits à la main
  donnees/             brut / pivot / resultats (jamais versionné)
  rapport/  soutenance/
```

Le code vit dans `lbc/` ; les notebooks l'appellent et racontent.

## 5. Les notebooks

| N° | Notebook | Contenu | Sortie |
|---|---|---|---|
| 00 | `00_import_donnees` ✅ | téléchargement Kaggle visible, conversion fidèle CSV → Parquet, contrôles, manifeste | `brut/*/*.parquet`, `brut/manifeste_import.json` |
| 01 | `01_exploration` ✅ | ce que contiennent les jeux : volumes, dates, formats de paiement, schémas, déséquilibre ; raccourcis repérés (ACH, jours 11-18, comptes géants) | constats, `rapport/figures/01_*.png` |
| 02 | `02_pivot_qualite` ✅ | adaptateurs → modèle pivot (étiquettes rangées à part) ; devise de référence ; rapport de complétude ; règles du découpage | `pivot/*.parquet`, `pivot/manifeste_pivot.json` |
| 03 | `03_episodes_passerelle` ✅ | devenir de chaque entrée (FIFO et LIFO comparés, FIFO retenu) ; règle passerelle réglée sur le train et gelée ; référence n° 1 | `resultats/amlworld_episodes.parquet`, `resultats/regle_passerelle.json` |
| 04 | `04_score_comptes` ✅ | portrait de 22 variables, pairs, 4 méthodes non supervisées ; version **fixée à l'avance sans étiquette** (queues orientées + pairs) et version réglée sur le train ; **mesure sans graphe** | `resultats/amlworld_profils_*.parquet`, `amlworld_scores_comptes_test.parquet`, `score_comptes_a_priori.json`, `score_comptes.json` |
| 05 | `05_circuits` ✅ | liens entrée → sortie (FIFO), chemins de relais en relais, formes (rassemblement, dispersion, cycles), voisinage (« reçoit de comptes classés suspects par le 04 ») ; version **fixée à l'avance sans étiquette** (queues + pairs) ; rôles, tentatives, schémas, chaînes ; groupes de comptes laissés en option | `resultats/score_circuits_a_priori.json` |
| 06 | `06_score_combine` ✅ | score du compte + score du circuit (somme, **fixée à l'avance**) ; méthode complète dans `lbc/methode.py` ; **mesure du gain** (test : 0,067 contre 0,050) ; contrôle sans voisinage ; stabilité sur le train ; 8 variantes de sensibilité ; dossiers (limite : un dossier de 496 comptes) ; cas raté, faux positif | `resultats/score_combine_a_priori.json`, `rapport/figures/06_*.png` |
| 07 | `07_transposition_saml_d` ✅ | méthode **gelée** (`lbc/gel.py`, empreintes vérifiées au démarrage) appliquée à SAML-D sans retouche ; 3 critères annoncés à l'avance, tous atteints (le 2e de justesse) ; rappel par schéma au niveau du compte ; comparaison AMLworld ↔ SAML-D | `resultats/methode_gelee.json`, `transposition_saml_d_a_priori.json`, `rapport/figures/07_*.png` |
| 08 | `08_scenario_uemoa` ✅ | scénario synthétique « inspiré de l'UEMOA » (AMLGentex, 30 000 comptes, FCFA), méthode gelée | test final |
| 09 | `09_plafond_supervise` *(option)* | modèle supervisé (gradient boosting) | plafond |
| 10 | `10_synthese` | figures et tableaux du rapport | rapport |

## 6. Protocole d'évaluation

**Unité évaluée**
- *Compte* : suspect s'il participe à au moins une transaction étiquetée blanchiment.
- *Tentative* (AMLworld) : retrouvée si au moins k de ses comptes sont dans le haut du classement.

**Découpage dans le temps** : les réglages (seuils, poids) sont choisis sur la première période,
les résultats annoncés sur la seconde. Cela évite de régler la méthode sur ce qu'on mesure.
*AMLworld* : l'activité normale s'arrête le 10/09 ; du 11 au 18, il ne reste que des fins de tentatives
(59 % de blanchiment, constat A1 du notebook 01) : train du 1er au 5/09, test du 6 au 10/09, jours 11-18 écartés.
*SAML-D* : train jusqu'au 28/02/2023, test ensuite.
Règles (notebook 02) : le score peut utiliser l'historique de la période train, jamais les étiquettes ;
positif au test = compte touchant du blanchiment pendant le test ; comptes suspects au train seulement
écartés de la population évaluée ; rappel par tentative sur les tentatives présentes au test (contrôle :
entièrement dans le test).

**Seuils relatifs, réglés une seule fois** : tout seuil est exprimé en relatif (quantile des montants
ou des délais du jeu, calculé sans étiquettes). Ses paramètres sont choisis **une fois**, sur le train d'AMLworld,
puis gelés. SAML-D et le jeu UEMOA reçoivent la méthode telle quelle : aucun réglage (question 5).

**Usage des étiquettes, à écrire tel quel dans le rapport** : le score d'un compte se calcule à partir de ses seules
transactions, sans étiquette. Les étiquettes du **train** servent uniquement à **choisir quelques réglages** (la formule
du score : seuils relatifs, façon de résumer, convention FIFO/LIFO), comme une banque le ferait avec ses anciens dossiers
déclarés à la CENTIF. Les étiquettes du test ne servent qu'à la note finale.

**Statut du test AMLworld, à écrire tel quel dans le rapport** : la période de test d'AMLworld (6-10/09) a été regardée à chaque notebook (03 à 06), et ses résultats ont orienté les étapes suivantes (par exemple, le voisinage du 05 a été ajouté parce que le 04 ratait les comptes qui reçoivent seulement). Chaque choix est daté dans les fichiers « fixés à l'avance », mais les chiffres AMLworld sont ceux du **jeu de construction** et sont sans doute un peu optimistes. Les preuves au sens strict sont **SAML-D (07)** et le **jeu UEMOA (08)** : la méthode (`lbc/methode.py` et les réglages des fichiers « a priori ») est gelée, avec une empreinte du code, avant tout calcul sur ces jeux.

**Dossiers d'alertes, à écrire tel quel dans le rapport** : la règle fixée à l'avance (comptes du top 1 % reliés par au moins un virement) donne 1 141 comptes isolés et un dossier de 496 comptes (74 positifs) ; la règle plus stricte (argent suivi) le ramène à 326. Les dossiers sont un **outil de tri** (par où commencer), **pas** des dossiers prêts pour une déclaration de soupçon. Le découpage plus fin (une chaîne ou un cycle par dossier) est une perspective.

**Résultat SAML-D (07), à écrire tel quel** : score combiné 13,4 fois le hasard (aire 0,097) ; précision des 100 premiers 52 % contre 19 % pour le compte seul ; mais sur l'aire, la combinaison ne fait qu'égaler le compte seul (0,0975 contre 0,0972) : le graphe améliore le haut de la liste, pas le classement d'ensemble. Limite majeure pour l'UEMOA : smurfing (2 %) et retraits d'espèces (0,7 %) presque invisibles, faute de virement à suivre. Le délai médian du relais vaut 2 864 h sur SAML-D (122 h sur AMLworld).

**Résultat du scénario UEMOA (08), à écrire tel quel** : les 3 critères sont atteints (score combiné 134 fois le hasard), mais ce chiffre **ne prouve rien** sur la zone : **trois erreurs de notre part** dans la construction du scénario : les montants de blanchiment sont plus gros (notre réglage +11 % et le remplissage des soldes par le générateur, non vérifié) (médiane 19 636 FCFA contre 4 257 pour un virement normal entre clients, vu avant la note) ; et, vus après la note, (seuls les blanchisseurs dépensent en espèces, limite du générateur que nous n'avions pas vérifiée ; toutes les opérations datées à midi par notre adaptateur, donc les « opérations par heure » mesurent les journées chargées des blanchisseurs). Ce qui reste instructif : les « agents » (centres de groupes de 20 à 50 clients) sont 12 fois plus souvent dans le top 1 % que les comptes normaux ; la règle seule du 03 fait moins bien que le hasard quand tout le monde fait ressortir l'argent vite. Écarts du scénario aux cibles BCEAO : `scenario_uemoa_controles.json`. Second scénario corrigé, déclaré comme fait après coup : 08b (`scenario_uemoa_b_a_priori.json`).

**Résultat du 08b (22/12/2026), test fait après coup** : espèces et heure corrigées, montants non (blanchiment encore 4,1 fois plus gros en médiane). Score combiné **49,7 fois le hasard** (08 : 134) ; le compte seul tombe de 77,7 à 10,7 fois, le circuit de 62 à 24,3 fois : c'est le compte qui profitait de nos erreurs, le circuit tient (combiné = 4,6 fois le compte seul). Agents toujours 11 fois plus souvent dans le top 1 %. Notebook `08b_scenario_uemoa_corrige.ipynb`.

**Vocabulaire à tenir dans le rapport** : les règles passerelle (03 : 50 % ressortis en au plus 119,7 h ; règle à la main des 04-05 : 80 % en moins de 121,8 h) acceptent presque toute la période de 5 jours. Écrire « fait ressortir 50 % (ou 80 %) d'une entrée dans la période », et non « ressort rapidement ».

**Métriques**
- aire sous la courbe précision-rappel (adaptée à ~0,1 % de positifs) ;
- précision et rappel sur les 100 / 500 premiers comptes (ce qu'un analyste peut réellement revoir) ;
- rappel **par schéma / typologie** ;
- part des tentatives retrouvées en entier.

**Références de comparaison** : hasard, règle passerelle seule, chaque méthode seule, combinaison.

**Robustesse** : stabilité selon la graine, sensibilité aux seuils (part des montants les plus élevés, 80 %, délai…),
intervalles de confiance par rééchantillonnage.

## 7. Résultats attendus pour la soutenance

1. Un tableau : *règle* / *score compte* / *score compte + graphe* / *supervisé*, sur les deux jeux.
2. Une figure : rappel par schéma, avec et sans graphe.
3. Trois cas commentés : un circuit bien retrouvé, un cas raté (et pourquoi), un faux positif.
4. Une alerte type avec ses raisons en phrases.
5. Les limites : données synthétiques, déséquilibre, ce qui ne se transposerait pas à une vraie institution.

## 8. Risques et parades

| Risque | Parade |
|---|---|
| Volumes (5 à 10 M lignes), PC de 8 Go | Parquet ; **pandas** pour l'exploration et tout ce qui est au niveau du compte ; **Polars** dans `lbc/` pour les calculs lourds sur les transactions (03 épisodes, 05 circuits), qui renvoient des tableaux pandas. Fermer Chrome avant d'exécuter. |
| L'axe 2 double le travail | socle obligatoire : chemins + formes + variables de graphe ; groupes et GNN en option |
| Données synthétiques « trop faciles » | le dire ; montrer les schémas ratés ; transposition sur un 2e jeu |
| Fuite d'information par les étiquettes | étiquettes hors du score ; découpage temporel |
| Solde de départ inconnu (10 jours observés : l'essentiel de l'argent sorti était là avant) | FIFO et LIFO (insensible à la taille du solde) comparés sur le train, FIFO retenu ; limite et test de robustesse dans le rapport |
| Monnaies multiples (USD, GBP, FCFA) | devise de référence par jeu ; seuils relatifs (quantiles), paramètres gelés après AMLworld |

## 9. Planning (en semaines, à caler sur la date de soutenance)

| Semaine | Travail |
|---|---|
| 1 | 00 import ✅, 01 exploration ✅, 02 pivot + qualité ✅ |
| 2 | 03 épisodes + règle, 04 score comptes et première mesure |
| 3 | 05 circuits |
| 4 | 06 score combiné, 07 transposition SAML-D, 08 test UEMOA |
| 5 | 09 option supervisée, 10 synthèse, rédaction du rapport |
| 6 | soutenance : diapositives, répétition |

## 10. Reprise du travail antérieur

La méthode (suivi des entrées, règle passerelle, pairs, queues orientées + Isolation Forest, raisons en phrases)
est reprise d'une étude interne antérieure, **réécrite ici** pour le modèle pivot.
Aucune donnée ni aucun résultat de cette étude n'est utilisé.

