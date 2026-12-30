"""gen10.js -> gen11.js : diapo UEMOA avec les deux versions du scénario, réserve détaillée, conclusion."""
D = "C:/Users/latraore/projets/detection_blanchiment/soutenance/sources_presentation/"
s = open(D + "gen10.js", encoding="utf-8").read().replace("_v10.pptx", "_v11.pptx")

a = s.index("// ---------- 13. Scénario UEMOA ----------")
b = s.index("// ---------- 14. Conclusion ----------")
diapo = r'''// ---------- 13. Scénario UEMOA ----------
s = contenu("Résultats", "Scénario UEMOA : sans indices faciles, le circuit tient");
const VERSIONS = ["Score du compte (04)", "Score du circuit (05)", "Score combiné (06)"];
s.addChart(pres.charts.BAR, [
  { name: "Version 1 : espèces et heures simplifiées", labels: VERSIONS, values: [77.7, 62.0, 134.3] },
  { name: "Version 2 : espèces et heures réalistes", labels: VERSIONS, values: [10.7, 24.3, 49.7] },
], {
  x: 0.6, y: 1.5, w: 7.6, h: 4.45, barDir: "bar", barGrouping: "clustered", chartColors: ["B8C0CC", "E8702A"],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFormatCode: "0.0\" ×\"", dataLabelColor: "1B2333", dataLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 13, catAxisLabelColor: "1B2333", catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt",
  showTitle: true, title: "Aire précision-rappel au test, en multiple du hasard", titleFontSize: 14, titleColor: "1B2333", titleFontFace: "+mn-lt",
  objectName: nom("graphique-uemoa"),
});
[["4,6 ×", "le circuit multiplie la qualité du classement du compte seul (version 1 : 1,7 ×)", C.accent1],
 ["85 %", "des réseaux ont au moins un compte dans le top 1 % (compte seul : 76 %)", C.text2],
 ["11 ×", "plus de fausses alertes chez les agents de mobile money que chez les autres comptes", C.accent2]].forEach(([c, l, col], i) => {
  anim(i + 1, "clic", "monte", 0);
  const y = 1.45 + i * 1.5;
  T(s, c, { x: 8.6, y, w: 4.1, h: 0.75, fontSize: 40, bold: true, color: col, fontFace: THEME.headFontFace, margin: 0 });
  T(s, l, { x: 8.6, y: y + 0.75, w: 4.1, h: 0.65, fontSize: 14, margin: 0 });
});
anim(4, "clic", "fondu", 0);
carte(s, 0.6, 6.1, 12.1, 0.72);
T(s, [
  { text: "Encore optimiste : ", options: { bold: true, color: C.text2 } },
  { text: "les montants du blanchiment y restent 4 fois plus gros que les montants normaux. La preuve reste SAML-D.", options: { color: C.text1 } },
], { x: 0.85, y: 6.1, w: 11.6, h: 0.72, fontSize: 14, margin: 0, valign: "middle" });
anim(null);
s.addNotes("Le scénario UEMOA sert à vérifier que la méthode, gelée et sans retouche, tourne dans un décor proche de la zone : FCFA, monnaie électronique, agents de mobile money, commerçants. Il existe en deux versions. La première avait des indices trop faciles : les espèces y étaient réservées aux blanchisseurs, toutes les opérations étaient datées à midi, et les montants du blanchiment étaient trop gros. Elle donnait 134 fois le hasard, un chiffre trop beau. Nous avons donc construit une seconde version, après avoir vu ce résultat : espèces pour tout le monde, surtout chez les agents, et heures réalistes. Ses réglages ont été écrits et validés avant de la générer, et la méthode n'a pas bougé. Résultat : 50 fois le hasard. Et regardez ce qui se passe : le score du compte seul s'effondre, de 78 à 11 fois le hasard, parce qu'il vivait de ces indices faciles. Le circuit, lui, tient : 24 fois le hasard, et la combinaison fait 4,6 fois mieux que le compte seul. 85 % des réseaux ont au moins un compte dans le premier pour cent. Pour la zone, deux leçons : les agents de mobile money sont 11 fois plus souvent en fausse alerte, il faut les traiter à part ; et une règle simple, celle du notebook 03, ne retrouve rien. Mais restons prudents : les montants du blanchiment restent trop gros dans ce scénario, ces chiffres sont encore optimistes. La preuve principale reste SAML-D. Le détail des deux versions est en réserve.");

'''
s = s[:a] + diapo + s[b:]

for old, new in [
    ("À venir : plafond d'un modèle supervisé, scénario UEMOA corrigé, essai sur données réelles.",
     "À venir : plafond d'un modèle supervisé, montants réalistes dans le scénario UEMOA, essai sur données réelles."),
    ("mesurer ce qu'on perd sans étiquettes, corriger le scénario UEMOA, et un essai",
     "mesurer ce qu'on perd sans étiquettes, rendre réalistes les montants du scénario UEMOA, et un essai"),
]:
    assert s.count(old) == 1, old[:50]
    s = s.replace(old, new)

reserve = r'''s = contenu("Réserve", "Réserve : les deux versions du scénario UEMOA");
[["Version 1 (notebook 08)", [
   "Indices trop faciles, venus de la construction du scénario : espèces réservées aux blanchisseurs (limite du générateur, non vérifiée), toutes les opérations datées à midi (notre code), montants du blanchiment trop gros.",
   "Résultat : 134 fois le hasard, gardé tel quel dans le notebook 08."]],
 ["Version 2 (notebook 08b)", [
   "Construite APRÈS avoir vu le résultat de la version 1 : c'est un test de sensibilité, pas une preuve indépendante.",
   "Changements écrits et validés avant la génération (scenario_uemoa_b_a_priori.json) ; même graine ; une seule génération ; méthode gelée, sans retouche.",
   "Espèces pour tous (agents : 83 % de leurs sorties) ; heures tirées au hasard en respectant l'ordre des opérations.",
   "Pas corrigé : montants du blanchiment 4,1 fois plus gros (médianes), car le générateur remplit le solde des blanchisseurs.",
   "Résultat : 50 fois le hasard ; compte seul 10,7 ×, circuit 24,3 ×."]],
].forEach(([titre, points], i) => {
  const x = 0.6 + i * 6.15;
  carte(s, x, 1.5, 5.95, 5.2);
  T(s, titre, { x: x + 0.3, y: 1.7, w: 5.35, h: 0.45, fontSize: 18, bold: true, color: i ? C.accent1 : C.text2, margin: 0 });
  T(s, points.map((p, k) => ({ text: p, options: { bullet: true, breakLine: k < points.length - 1 } })),
    { x: x + 0.3, y: 2.3, w: 5.35, h: 4.25, fontSize: 14, paraSpaceAfter: 6, valign: "top", margin: 0 });
});
s.addNotes("Diapositive de réserve, si le jury demande d'où viennent les deux versions du scénario UEMOA. La première avait des indices trop faciles, qui venaient de la façon dont nous avions construit le scénario. Nous avons construit la seconde après avoir vu le résultat de la première : c'est donc un test de sensibilité, pas une preuve indépendante. Ses réglages ont été écrits et validés avant la génération, la méthode n'a pas bougé, et nous n'avons pas pu corriger les montants. Les deux notebooks, 08 et 08b, sont gardés tels quels.");

'''
ancre = 's = contenu("Réserve", "Réserve : sources");'
assert s.count(ancre) == 1
s = s.replace(ancre, reserve + ancre)
open(D + "gen11.js", "w", encoding="utf-8").write(s)
print("ok")
