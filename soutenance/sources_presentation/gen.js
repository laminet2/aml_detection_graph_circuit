// Présentation du jour J : « Du compte au circuit »
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require("./apply_theme.js");

const FIG = "C:/Users/latraore/projets/detection_blanchiment/rapport/figures/";
const OUT = "C:/Users/latraore/projets/detection_blanchiment/rapport/presentation_du_compte_au_circuit.pptx";

const THEME = {
  name: "Du compte au circuit",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2333", lt1: "FFFFFF", dk2: "14213D", lt2: "EEF2F7",
    accent1: "E8702A", accent2: "2A6FDB", accent3: "8A94A6", accent4: "2E9E6B",
    accent5: "C0392B", accent6: "F2B134", hlink: "2A6FDB", folHlink: "6B4FA0",
  },
};
const HEX = { navy: "14213D", ink: "1B2333", orange: "E8702A", blue: "2A6FDB", grey: "8A94A6", pale: "EEF2F7", white: "FFFFFF", green: "2E9E6B", red: "C0392B" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Du compte au circuit : détecter le blanchiment d'argent sans exemples étiquetés";
const C = pres.SchemeColor;
const W = 13.333;

// ---------- Layouts ----------
pres.defineSlideMaster({
  title: "TITRE_SOMBRE",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.0, w: 11.7, h: 1.9, fontSize: 40, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.05, w: 11.7, h: 1.6, fontSize: 20, color: C.background2, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: HEX.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.35, w: 12.1, h: 0.95, fontSize: 32, bold: true, color: C.text2, valign: "middle", fontFace: THEME.headFontFace }, text: "" } },
    { text: { text: "Du compte au circuit", options: { x: 0.6, y: 7.0, w: 6, h: 0.3, fontSize: 10, color: C.accent3 } } },
  ],
  slideNumber: { x: 12.2, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
});

let n = 0;
const nom = (s) => `${s}-${++n}`;
const T = (slide, text, o) => slide.addText(text, { isTextBox: true, fontSize: 16, color: C.text1, valign: "top", objectName: nom("texte"), ...o });
// motif : un « compte », cercle numéroté
const pastille = (slide, x, y, label, fill = C.accent1, d = 0.55) => {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: nom("pastille") });
  slide.addText(label, { isTextBox: true, x, y, w: d, h: d, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, margin: 0, objectName: nom("pastille-texte") });
};
const carte = (slide, x, y, w, h, fill = C.background2) =>
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: nom("carte") });
const stat = (slide, x, y, w, chiffre, legende, couleur = C.accent1) => {
  T(slide, chiffre, { x, y, w, h: 1.0, fontSize: 54, bold: true, color: couleur, fontFace: THEME.headFontFace, margin: 0 });
  T(slide, legende, { x, y: y + 1.05, w, h: 0.9, fontSize: 15, color: C.text1, margin: 0 });
};
const image = (slide, f, x, y, w, ratio, alt) => slide.addImage({ path: FIG + f, x, y, w, h: w * ratio, altText: alt, objectName: nom("figure") });
const contenu = (section, titre) => { const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section }); s.addText(titre, { placeholder: "title" }); return s; };

// ---------- 1. Titre ----------
pres.addSection({ title: "Ouverture" });
let s = pres.addSlide({ masterName: "TITRE_SOMBRE", sectionTitle: "Ouverture" });
s.addText("Du compte au circuit : détecter le blanchiment d'argent sans exemples étiquetés", { placeholder: "title" });
s.addText("Application aux établissements financiers de l'UEMOA\nCertificat en data science · décembre 2026", { placeholder: "body" });
[[0.8, 0.9], [1.6, 0.6], [2.4, 0.9], [3.2, 0.6]].forEach(([x, y], i) => {
  s.addShape(pres.shapes.OVAL, { x, y, w: 0.42, h: 0.42, fill: { color: i === 3 ? C.accent1 : C.accent3 }, line: { color: i === 3 ? C.accent1 : C.accent3 }, objectName: nom("noeud") });
  if (i < 3) s.addShape(pres.shapes.LINE, { x: x + 0.42, y: 0.81, w: 0.38, h: 0.3, flipV: i % 2 === 0, line: { color: C.accent3, width: 1.5, endArrowType: "triangle" }, objectName: nom("lien") });
});
s.addNotes("Bonjour. Mon projet porte sur une question simple : peut-on repérer le blanchiment d'argent quand on n'a presque aucun exemple confirmé pour apprendre ? C'est la situation de la plupart des établissements de l'UEMOA. Ma réponse tient en une idée : regarder non seulement le compte, mais le circuit de l'argent qui passe par lui.");

// ---------- 2. Le problème ----------
pres.addSection({ title: "Le problème" });
s = contenu("Le problème", "Il faut déclarer, mais on n'a presque pas d'exemples");
T(s, "Dans l'UEMOA, chaque établissement doit repérer les opérations suspectes et les déclarer à la CENTIF de son pays. Mais une déclaration n'est pas une condamnation, et l'issue judiciaire revient rarement à l'établissement.", { x: 0.6, y: 1.45, w: 12.1, h: 0.9, fontSize: 18 });
const st = [["1,59 M", "points de service de mobile money, dont 1,54 M de sous-distributeurs"], ["88 %", "des dépôts de monnaie électronique sont retirés"], ["56,8 %", "de la valeur des transactions e-money vient des dépôts et retraits d'espèces"]];
st.forEach(([c, l], i) => { const x = 0.6 + i * 4.15; carte(s, x, 2.75, 3.85, 2.75); stat(s, x + 0.3, 3.0, 3.3, c, l, i === 0 ? C.accent1 : C.text2); });
T(s, "Source : BCEAO, rapport annuel sur les services financiers numériques dans l'UEMOA, 2024", { x: 0.6, y: 5.75, w: 12.1, h: 0.35, fontSize: 11, color: C.accent3, italic: true });
T(s, "Conséquence : les méthodes qui apprennent à partir d'exemples étiquetés sont difficiles à appliquer.", { x: 0.6, y: 6.2, w: 12.1, h: 0.5, fontSize: 18, bold: true, color: C.text2 });
s.addNotes("Le contexte : la zone vit beaucoup d'espèces et de mobile money, avec un très grand nombre de points de service. L'argent y circule vite : 88 % des dépôts sont retirés. Et surtout, les établissements n'ont presque pas d'exemples confirmés de blanchiment. Une méthode supervisée, qui apprend sur des exemples, n'a donc rien pour apprendre.");

// ---------- 3. L'idée ----------
s = contenu("Le problème", "L'idée : le blanchiment est un circuit");
T(s, [
  { text: "Un compte relais, pris seul, peut sembler banal.", options: { breakLine: true } },
  { text: "Ce qui le trahit, c'est sa place dans le trajet de l'argent : l'argent entre, transite, ressort, parfois revient à son point de départ.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "Donc on regarde deux choses :", options: { bold: true, breakLine: true } },
  { text: "le compte : est-il rare parmi ses pairs ?", options: { bullet: true, breakLine: true } },
  { text: "le circuit : l'argent qui passe par lui part-il en relais, en chaîne, en cycle ?", options: { bullet: true } },
], { x: 0.6, y: 1.6, w: 5.6, h: 4.6, fontSize: 18, paraSpaceAfter: 6 });
image(s, "05_premiere_alerte.png", 6.5, 1.45, 6.3, 746 / 1054, "Cycle de cinq comptes sur AMLworld");
T(s, "AMLworld : 14 546,79 $ font le tour de 5 comptes en deux jours", { x: 6.5, y: 6.3, w: 6.3, h: 0.4, fontSize: 12, color: C.accent3, italic: true });
s.addNotes("Voici un exemple réel tiré des données : le même montant, 14 546,79 dollars, passe par cinq comptes et revient à son point de départ en deux jours. Chaque compte, pris seul, a l'air ordinaire. C'est le circuit qui est suspect. D'où le titre : du compte au circuit.");

// ---------- 4. Les données ----------
pres.addSection({ title: "La méthode" });
s = contenu("La méthode", "Trois jeux de données, trois rôles");
const jeux = [
  ["1", "AMLworld (IBM)", "Construire", "5,1 M de virements simulés, en dollars. Test sur 5 jours. Regardé à chaque étape : ses chiffres sont un peu optimistes.", C.accent3],
  ["2", "SAML-D", "Prouver", "9,5 M de transactions d'une banque britannique simulée. 17 schémas de blanchiment. Jamais vu avant le gel de la méthode.", C.accent2],
  ["3", "Scénario UEMOA", "Éprouver", "1,2 M d'opérations en FCFA, généré avec AMLGentex à partir de sources BCEAO, CENTIF et GIABA. Agents, commerçants, tontines.", C.accent1],
];
jeux.forEach(([k, nomj, role, txt, col], i) => {
  const x = 0.6 + i * 4.15;
  carte(s, x, 1.6, 3.85, 3.7);
  pastille(s, x + 0.3, 1.9, k, col, 0.65);
  T(s, nomj, { x: x + 1.1, y: 1.9, w: 2.6, h: 0.4, fontSize: 20, bold: true, color: C.text2, margin: 0 });
  T(s, role, { x: x + 1.1, y: 2.3, w: 2.6, h: 0.35, fontSize: 16, color: col, bold: true, margin: 0 });
  T(s, txt, { x: x + 0.3, y: 2.95, w: 3.3, h: 2.2, fontSize: 17, margin: 0 });
});
T(s, "Données publiques uniquement. Les étiquettes servent à mesurer, jamais à calculer un score.", { x: 0.6, y: 5.65, w: 12.1, h: 0.45, fontSize: 18, bold: true, color: C.text2 });
s.addNotes("Aucun jeu réel de transactions de l'UEMOA n'est public. J'ai donc utilisé trois jeux, chacun avec un rôle. AMLworld pour construire la méthode. SAML-D, que la méthode n'avait jamais vu, pour la prouver. Et un scénario inspiré de l'UEMOA, que j'ai généré, pour l'éprouver sur des comportements de la zone. Les étiquettes ne servent qu'à noter.");

// ---------- 5. Suivre l'argent ----------
s = contenu("La méthode", "Étape 1 : suivre l'argent de compte en compte");
T(s, [
  { text: "Premier entré, premier sorti", options: { bold: true, breakLine: true, color: C.text2 } },
  { text: "Chaque compte est une file d'attente : l'argent qui sort est d'abord le plus ancien entré. Chaque sortie est reliée aux entrées qu'elle vide.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "La règle passerelle (03)", options: { bold: true, breakLine: true, color: C.text2 } },
  { text: "Une entrée est un « relais » si au moins 50 % ressort dans le délai médian (120 h sur AMLworld). C'est la règle qu'un analyste écrirait à la main : notre point de comparaison.", options: {} },
], { x: 0.6, y: 1.6, w: 5.4, h: 4.8, fontSize: 17, paraSpaceAfter: 6 });
image(s, "03_part_ressortie.png", 6.3, 2.0, 6.5, 440 / 1052, "Part de chaque entrée qui ressort");
T(s, "72,7 % des entrées ne ressortent pas du tout ; 25,4 % ressortent en entier", { x: 6.3, y: 4.85, w: 6.5, h: 0.4, fontSize: 12, color: C.accent3, italic: true });
s.addNotes("Première étape : relier les sorties aux entrées. On traite chaque compte comme une file d'attente, premier entré premier sorti. On sait alors, pour chaque somme reçue, quelle part ressort et en combien de temps. La règle passerelle dit : une entrée dont au moins la moitié ressort dans le délai médian est un relais. C'est simple, c'est notre point de comparaison.");

// ---------- 6. Score du compte ----------
s = contenu("La méthode", "Étape 2 : ce compte est-il rare parmi ses pairs ?");
const fam = [["Activité", "nombre et montants"], ["Passage", "part qui ressort, délai"], ["Contreparties", "combien de comptes"], ["Montants", "ronds, très semblables"], ["Temps", "nuit, week-end, rafales"], ["Moyens", "espèces, devises, étranger"]];
fam.forEach(([t, d], i) => {
  const x = 0.6 + (i % 3) * 2.75, y = 1.6 + Math.floor(i / 3) * 1.55;
  carte(s, x, y, 2.55, 1.35);
  T(s, t, { x: x + 0.2, y: y + 0.2, w: 2.2, h: 0.4, fontSize: 17, bold: true, color: C.text2, margin: 0 });
  T(s, d, { x: x + 0.2, y: y + 0.65, w: 2.2, h: 0.6, fontSize: 14, margin: 0 });
});
T(s, "21 variables, 6 familles. Pour chacune : la part des pairs au moins aussi extrêmes. Un compte rare sur plusieurs variables à la fois monte en tête.", { x: 0.6, y: 4.85, w: 8.1, h: 1.0, fontSize: 16 });
carte(s, 9.1, 1.6, 3.6, 3.0, C.text2);
T(s, "Une raison écrite en clair", { x: 9.35, y: 1.8, w: 3.1, h: 0.4, fontSize: 16, bold: true, color: C.accent1, margin: 0 });
T(s, "« voit revenir son argent après un circuit (2 fois) : moins de 0,01 % de ses pairs en font autant ; reçoit de 14 comptes qui font eux-mêmes passer l'argent : seuls 0,04 % de ses pairs en font autant »", { x: 9.35, y: 2.3, w: 3.1, h: 2.1, fontSize: 14, italic: true, color: C.background1, margin: 0 });
s.addNotes("Deuxième étape : un portrait de chaque compte, 21 variables en six familles. Pour chaque variable, on regarde quelle part des comptes semblables fait au moins autant. Un compte exceptionnel sur plusieurs points à la fois monte en tête. Et chaque alerte vient avec ses raisons écrites en clair, comme celle-ci, tirée des données.");

// ---------- 7. Circuit + combinaison ----------
s = contenu("La méthode", "Étapes 3 et 4 : le circuit, puis la somme des deux scores");
const flux = [["Suivre l'argent", "liens entrée → sortie"], ["Score du compte", "21 variables"], ["Score du circuit", "chemins, cycles, voisinage"], ["Score combiné", "compte + circuit"], ["Top 1 %", "avec ses raisons"], ["Dossiers", "comptes reliés"]];
flux.forEach(([t, d], i) => {
  const x = 0.6 + i * 2.05, accent = i === 3;
  carte(s, x, 1.75, 1.8, 1.55, accent ? C.accent1 : C.background2);
  T(s, t, { x: x + 0.1, y: 1.9, w: 1.6, h: 0.65, fontSize: 15, bold: true, align: "center", color: accent ? C.background1 : C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: x + 0.1, y: 2.6, w: 1.6, h: 0.6, fontSize: 12, align: "center", color: accent ? C.background1 : C.text1, margin: 0 });
  if (i < 5) s.addShape(pres.shapes.LINE, { x: x + 1.82, y: 2.52, w: 0.21, h: 0, line: { color: C.accent3, width: 1.5, endArrowType: "triangle" }, objectName: nom("fleche") });
});
const circ = [["Chemins", "relais en amont et en aval, longueur de la chaîne"], ["Formes", "contreparties relais, cycles qui ramènent l'argent (jusqu'à 6 étapes)"], ["Voisinage", "échanges avec des comptes déjà classés suspects"]];
circ.forEach(([t, d], i) => {
  const x = 0.6 + i * 4.15;
  pastille(s, x, 3.85, String(i + 1), C.accent2, 0.5);
  T(s, t, { x: x + 0.65, y: 3.85, w: 3.3, h: 0.5, fontSize: 18, bold: true, color: C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: x + 0.65, y: 4.4, w: 3.3, h: 0.9, fontSize: 15, margin: 0 });
});
T(s, "Le haut de la liste (1 % des comptes) est regroupé en dossiers : un outil de tri pour l'analyste, pas un verdict.", { x: 0.6, y: 5.75, w: 12.1, h: 0.6, fontSize: 17, bold: true, color: C.text2 });
s.addNotes("Troisième étape, le circuit : 10 variables sur le graphe des liens. Les chemins, les formes comme les cycles, et le voisinage : est-ce que ce compte échange avec des comptes déjà suspects ? Quatrième étape : on additionne les deux scores, on classe tous les comptes, et le premier pour cent devient des dossiers à examiner.");

// ---------- 8. Ne pas tricher ----------
s = contenu("La méthode", "Ne pas tricher : écrire avant, geler, puis tester");
const etapes = [["Écrire avant", "chaque choix dans un fichier daté, avant de voir la note"], ["Construire", "AMLworld, notebooks 03 à 06"], ["Geler", "14/12/2026 : empreinte sha256 de chaque fichier de la méthode"], ["Prouver", "SAML-D, une seule fois, sans retouche"], ["Éprouver", "scénario UEMOA, généré une seule fois"]];
s.addShape(pres.shapes.LINE, { x: 1.0, y: 2.6, w: 11.3, h: 0, line: { color: C.accent3, width: 2 }, objectName: nom("frise") });
etapes.forEach(([t, d], i) => {
  const x = 0.6 + i * 2.55, gel = i === 2;
  pastille(s, x + 0.55, 2.25, String(i + 1), gel ? C.accent1 : C.text2, 0.7);
  T(s, t, { x, y: 3.15, w: 1.8 + 0.25, h: 0.45, fontSize: 17, bold: true, align: "center", color: gel ? C.accent1 : C.text2, margin: 0 });
  T(s, d, { x, y: 3.65, w: 2.05, h: 1.4, fontSize: 14, align: "center", margin: 0 });
});
carte(s, 0.6, 5.3, 12.1, 1.2);
T(s, "Trois critères annoncés à l'avance : le score combiné bat le hasard ; il fait au moins aussi bien que le compte seul ; il bat la règle du 03. Un échec aurait été rapporté tel quel.", { x: 0.85, y: 5.45, w: 11.6, h: 0.95, fontSize: 16, valign: "middle", margin: 0 });
s.addNotes("Un point de méthode important. Pour éviter de retoucher la méthode jusqu'à obtenir une bonne note, chaque choix a été écrit avant de voir le résultat. Puis la méthode a été gelée le 14 décembre : chaque fichier a une empreinte numérique, et les notebooks de preuve s'arrêtent si un seul caractère a changé. Les critères de réussite étaient annoncés d'avance.");

// ---------- 9. AMLworld ----------
pres.addSection({ title: "Résultats" });
s = contenu("Résultats", "AMLworld : la combinaison est la meilleure partout");
stat(s, 0.6, 1.6, 3.6, "7,4 ×", "le hasard (aire précision-rappel 0,067, contre 0,050 pour le compte seul)");
stat(s, 0.6, 3.5, 3.6, "58,7 %", "des tentatives de blanchiment touchées (48,9 % avec le compte seul)", C.text2);
image(s, "06_rappel_par_schema.png", 4.6, 1.55, 8.2, 584 / 1258, "Tentatives retrouvées par schéma sur AMLworld");
T(s, "Jeu de construction : son test a été regardé pendant la conception, ses chiffres sont un peu optimistes.", { x: 4.6, y: 5.5, w: 8.2, h: 0.7, fontSize: 14, color: C.accent3, italic: true });
s.addNotes("Sur AMLworld, la combinaison fait mieux que chaque score seul : 7,4 fois le hasard, et 41 vrais blanchisseurs dans les 100 premières alertes. Le graphique montre que le circuit aide sur presque tous les schémas. Mais j'insiste : c'est le jeu sur lequel j'ai construit la méthode. La vraie preuve, c'est la diapositive suivante.");

// ---------- 10. SAML-D ----------
s = contenu("Résultats", "La preuve : sur SAML-D, jamais vu, la méthode tient");
s.addChart(pres.charts.BAR, [
  { name: "AMLworld (construction)", labels: ["Règle passerelle (03)", "Score du compte (04)", "Score du circuit (05)", "Score combiné (06)"], values: [1.8, 5.5, 5.1, 7.5] },
  { name: "SAML-D (jamais vu)", labels: ["Règle passerelle (03)", "Score du compte (04)", "Score du circuit (05)", "Score combiné (06)"], values: [4.4, 13.3, 5.3, 13.4] },
], {
  x: 0.6, y: 1.5, w: 7.6, h: 5.2, barDir: "bar", barGrouping: "clustered", chartColors: ["B8C0CC", "2A6FDB"],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFormatCode: "0.0\" ×\"", dataLabelColor: "1B2333", dataLabelFontFace: "+mn-lt",
  catAxisLabelFontSize: 13, catAxisLabelColor: "1B2333", catAxisLabelFontFace: "+mn-lt", catAxisOrientation: "maxMin",
  valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 12, legendFontFace: "+mn-lt",
  showTitle: true, title: "Aire précision-rappel au test, en multiple du hasard", titleFontSize: 14, titleColor: "1B2333", titleFontFace: "+mn-lt",
});
stat(s, 8.7, 1.6, 4.0, "52 / 100", "vrais blanchisseurs dans les 100 premières alertes, contre 19 avec le compte seul");
stat(s, 8.7, 3.6, 4.0, "9 / 10", "premières alertes justes", C.text2);
T(s, "Les 3 critères sont atteints. Sur le classement d'ensemble, le combiné égale le compte seul (0,0975 contre 0,0972) : le circuit améliore surtout le haut de la liste.", { x: 8.7, y: 5.55, w: 4.0, h: 1.2, fontSize: 14, color: C.text1, margin: 0 });
s.addNotes("Voici la preuve. SAML-D, la méthode ne l'avait jamais vu, elle y a tourné une seule fois, gelée. Résultat : 13,4 fois le hasard. Et surtout, en haut de la liste, là où l'analyste travaille : 52 vrais blanchisseurs sur les 100 premières alertes, contre 19 avec le compte seul. Honnêtement : sur le classement d'ensemble, la combinaison égale seulement le compte seul ; son apport est en haut de la liste.");

// ---------- 11. Ce qui échappe ----------
s = contenu("Résultats", "Ce qui échappe : ce qui ne laisse pas de virement");
image(s, "07_rappel_par_schema.png", 0.6, 1.45, 7.6, 815 / 1298, "Comptes retrouvés par schéma sur SAML-D");
stat(s, 8.7, 1.6, 4.0, "2 %", "des comptes du fractionnement en espèces (smurfing) retrouvés");
stat(s, 8.7, 3.4, 4.0, "0,7 %", "des comptes de retraits d'espèces retrouvés");
T(s, "Pas de virement à suivre, pas de circuit à voir. Or les espèces dominent dans l'UEMOA.", { x: 8.7, y: 5.35, w: 4.0, h: 1.2, fontSize: 16, bold: true, color: C.text2, margin: 0 });
s.addNotes("La limite principale, je la montre franchement. Le fractionnement en espèces et les retraits sont presque invisibles : 2 % et 0,7 %. C'est logique : sans virement, il n'y a pas de circuit à suivre. Et c'est justement ce qui domine dans l'UEMOA. C'est le premier chantier pour une application réelle.");

// ---------- 12. Scénario UEMOA ----------
s = contenu("Résultats", "Scénario UEMOA : un score trop beau, une vraie leçon");
carte(s, 0.6, 1.55, 5.9, 5.1);
T(s, "134 × le hasard", { x: 0.9, y: 1.75, w: 5.3, h: 0.8, fontSize: 40, bold: true, color: C.accent3, fontFace: THEME.headFontFace, margin: 0 });
T(s, "… mais le générateur trahit les blanchisseurs :", { x: 0.9, y: 2.6, w: 5.3, h: 0.45, fontSize: 16, bold: true, color: C.text2, margin: 0 });
T(s, [
  { text: "Montants : 19 636 FCFA en médiane contre 4 257 pour un virement normal", options: { bullet: true, breakLine: true } },
  { text: "Espèces : utilisées uniquement par les blanchisseurs", options: { bullet: true, breakLine: true } },
  { text: "Heure : tout est daté à midi, les journées chargées se voient", options: { bullet: true } },
], { x: 0.9, y: 3.15, w: 5.3, h: 2.4, fontSize: 15, paraSpaceAfter: 8, margin: 0 });
T(s, "Rapporté tel quel, sans retouche : ce chiffre ne prouve rien sur la zone.", { x: 0.9, y: 5.65, w: 5.3, h: 0.8, fontSize: 14, italic: true, color: C.accent3, margin: 0 });
stat(s, 7.0, 1.6, 5.7, "12 ×", "plus de fausses alertes sur les agents de mobile money que sur un client ordinaire (9,7 % dans le top 1 %, contre 0,8 %)");
T(s, "La règle du 03 seule fait moins bien que le hasard (0,6 ×) : quand tout le monde fait ressortir son argent dans la semaine, elle ne distingue plus rien. Le score combiné, lui, résiste.", { x: 7.0, y: 3.9, w: 5.7, h: 1.6, fontSize: 16, margin: 0 });
s.addNotes("Le scénario UEMOA donne 134 fois le hasard. Je ne le présente pas comme un succès : en vérifiant, j'ai trouvé trois défauts du générateur qui trahissent les blanchisseurs. Je ne les ai pas corrigés après coup, c'était la règle. Mais le scénario apprend deux choses. Les agents de mobile money ressortent douze fois plus souvent en fausse alerte. Et une règle simple ne suffit pas quand tout le monde fait circuler l'argent vite.");

// ---------- 13. Recommandations ----------
pres.addSection({ title: "Conclusion" });
s = contenu("Conclusion", "Pour un établissement de l'UEMOA");
const reco = [["Commencer par le haut de la liste", "c'est là que la méthode est la plus utile ; l'analyste vérifie avec le KYC"], ["Traiter à part agents et commerçants", "l'établissement connaît leur liste : les comparer entre eux"], ["Ajouter les opérations d'espèces", "relier dépôts et retraits à l'agent et au client"], ["Garder les raisons en clair", "pour juger vite et appuyer la déclaration à la CENTIF"], ["Conserver l'issue des alertes", "chaque dossier examiné devient un exemple étiqueté"]];
reco.forEach(([t, d], i) => {
  const y = 1.55 + i * 1.0;
  pastille(s, 0.6, y + 0.05, String(i + 1), i < 3 ? C.accent1 : C.text2, 0.6);
  T(s, t, { x: 1.45, y, w: 4.6, h: 0.7, fontSize: 18, bold: true, color: C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: 6.1, y, w: 6.6, h: 0.7, fontSize: 16, margin: 0, valign: "middle" });
});
s.addNotes("Concrètement, pour un établissement de la zone : utiliser la méthode comme premier filtre, en commençant par le haut de la liste. Traiter à part les agents et les commerçants, que l'établissement connaît. Ajouter les espèces, qui sont l'angle mort actuel. Et garder l'issue de chaque alerte : avec le temps, l'établissement disposera des exemples qui lui manquent aujourd'hui.");

// ---------- 14. Conclusion ----------
s = pres.addSlide({ masterName: "TITRE_SOMBRE", sectionTitle: "Conclusion" });
s.addText("Le compte repère les suspects, le circuit les fait monter en tête de liste", { placeholder: "title" });
s.addText([
  { text: "Sur SAML-D, jamais vu, sans étiquette : 13 fois mieux que le hasard ; avec le circuit, 52 vrais blanchisseurs dans les 100 premières alertes, contre 19.", options: { breakLine: true } },
  { text: "Un outil de tri pour l'analyste, pas un verdict.", options: { breakLine: true } },
  { text: "À venir : mesurer le plafond d'un modèle supervisé, un second scénario UEMOA corrigé, un essai sur données réelles.", options: {} },
], { placeholder: "body" });
s.addNotes("Pour conclure : sans un seul exemple étiqueté, sur un jeu que la méthode n'avait jamais vu, on classe les blanchisseurs 13 fois mieux que le hasard. Ce chiffre vient surtout du portrait du compte ; l'apport du circuit, c'est le haut de la liste : de 19 à 52 vrais blanchisseurs dans les 100 premières alertes, là où l'analyste travaille. C'est un outil de tri, pas un verdict. Les suites : mesurer ce qu'on perd sans étiquettes, corriger le scénario UEMOA, et surtout un essai avec un établissement volontaire. Merci, je suis prêt pour vos questions.");

// ---------- Réserve ----------
pres.addSection({ title: "Réserve" });
s = contenu("Réserve", "Réserve : les indicateurs");
const ind = [["Aire précision-rappel", "qualité du classement entier ; comparée au hasard (part de positifs : 0,9 % AMLworld, 0,73 % SAML-D, 0,29 % UEMOA)"], ["Précision des 100 et 500 premiers", "part de vrais positifs dans les premières alertes, celles qu'un analyste ouvre"], ["Rappel dans le top 1 %", "part des comptes positifs retrouvés en haut de la liste"], ["Tentatives retrouvées", "part des opérations de blanchiment dont au moins un compte est dans le top 1 %"]];
ind.forEach(([t, d], i) => {
  const y = 1.6 + i * 1.25;
  carte(s, 0.6, y, 12.1, 1.05);
  T(s, t, { x: 0.85, y: y + 0.15, w: 3.9, h: 0.75, fontSize: 17, bold: true, color: C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: 4.9, y: y + 0.15, w: 7.6, h: 0.75, fontSize: 15, margin: 0, valign: "middle" });
});
s.addNotes("Diapositive de réserve, en cas de question sur les mesures. Les comparaisons se font toujours à longueur de liste égale, sur la même population ; un compte suspect seulement pendant l'entraînement est retiré du test.");

s = contenu("Réserve", "Réserve : un dossier d'alertes sur AMLworld");
image(s, "06_dossier_2.png", 0.6, 1.4, 6.9, 1099 / 1425, "Dossier 2 sur AMLworld");
T(s, [
  { text: "Dossier 2 : 26 comptes du top 1 %, dont 21 réellement impliqués.", options: { bold: true, breakLine: true, color: C.text2 } },
  { text: " ", options: { breakLine: true } },
  { text: "Mais la règle « reliés par un virement » est trop large : le premier dossier d'AMLworld compte 496 comptes, dont 74 positifs.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true } },
  { text: "Perspective : regrouper seulement les comptes reliés par un circuit relais.", options: {} },
], { x: 7.9, y: 1.6, w: 4.8, h: 4.8, fontSize: 16 });
s.addNotes("En cas de question sur les dossiers. Un bon exemple : 21 comptes impliqués sur 26. Une limite : la règle de regroupement fait aussi un dossier géant de 496 comptes, inutilisable tel quel.");

s = contenu("Réserve", "Réserve : sources");
T(s, [
  { text: "Données et outils", options: { bold: true, breakLine: true, color: C.text2 } },
  { text: "IBM AMLworld HI-Small (Kaggle) ; Altman et al., 2023", options: { bullet: true, breakLine: true } },
  { text: "SAML-D (Kaggle) ; Oztas et al., 2023", options: { bullet: true, breakLine: true } },
  { text: "AMLGentex (github.com/aidotse/AMLGentex) ; Östman et al., 2025", options: { bullet: true, breakLine: true } },
  { text: "Calibrage et cas de la zone", options: { bold: true, breakLine: true, color: C.text2 } },
  { text: "BCEAO, rapport annuel sur les services financiers numériques dans l'UEMOA, 2024", options: { bullet: true, breakLine: true } },
  { text: "CENTIF Sénégal, rapport d'activité 2025 ; CENTIF Côte d'Ivoire, rapport annuel 2025", options: { bullet: true, breakLine: true } },
  { text: "GIABA, blanchiment par l'usage abusif des personnes morales en Afrique de l'Ouest", options: { bullet: true, breakLine: true } },
  { text: "OIT, salaire minimum en Côte d'Ivoire (SMIG 75 000 FCFA) ; Banque mondiale, Global Findex", options: { bullet: true } },
], { x: 0.6, y: 1.55, w: 12.1, h: 5.2, fontSize: 16, paraSpaceAfter: 6 });
s.addNotes("Liste des sources, pour référence. Les liens complets sont dans le rapport écrit.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("écrit", OUT);
})();
