// Présentation du jour J, version 2 : « Du compte au circuit »
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");

const FIG = "C:/Users/latraore/projets/detection_blanchiment/rapport/figures/";
const OUT = "C:/Users/latraore/projets/detection_blanchiment/rapport/presentation_du_compte_au_circuit_v2.pptx";

const THEME = {
  name: "Du compte au circuit v2",
  headFontFace: "Georgia",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "1B2333", lt1: "FFFFFF", dk2: "0F1B33", lt2: "F1F4F9",
    accent1: "E8702A", accent2: "2A6FDB", accent3: "8A94A6", accent4: "C9D1DE",
    accent5: "26344F", accent6: "F2B134", hlink: "2A6FDB", folHlink: "6B4FA0",
  },
};
const H = { ink: "1B2333", navy: "0F1B33", orange: "E8702A", blue: "2A6FDB", grey: "8A94A6", light: "C9D1DE", pale: "F1F4F9", mid: "26344F", white: "FFFFFF" };

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13,33 x 7,5
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Du compte au circuit : détecter le blanchiment d'argent sans exemples étiquetés";
const C = pres.SchemeColor;

// ---------- Layouts ----------
pres.defineSlideMaster({
  title: "SOMBRE",
  background: { color: H.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 1.6, w: 7.2, h: 2.6, fontSize: 38, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 4.4, w: 7.2, h: 2.2, fontSize: 18, color: C.accent4, valign: "top", align: "left" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENU",
  background: { color: H.white },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.6, y: 0.72, w: 12.1, h: 0.85, fontSize: 28, bold: true, color: C.text2, valign: "top", align: "left", fontFace: THEME.headFontFace, margin: 0 }, text: "" } },
    { text: { text: "Du compte au circuit · détection du blanchiment sans exemples étiquetés", options: { x: 0.6, y: 7.05, w: 8, h: 0.3, fontSize: 10, color: C.accent3, margin: 0 } } },
  ],
  slideNumber: { x: 12.2, y: 7.05, w: 0.5, h: 0.3, fontSize: 10, color: C.accent3, align: "right" },
});

let n = 0;
const nom = (s) => `${s}-${++n}`;
const nb = (t) => t.replace(/ ([%×])/g, "\u00A0$1");
const T = (slide, text, o) => slide.addText(typeof text === "string" ? nb(text) : text.map((r) => ({ ...r, text: nb(r.text) })), { isTextBox: true, fontSize: 16, color: C.text1, valign: "top", objectName: nom("texte"), ...o });
const rect = (slide, x, y, w, h, fill, r = 0.1) =>
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: r, fill: { color: fill }, line: { color: fill }, objectName: nom("carte") });
const rond = (slide, cx, cy, r, fill, label, o = {}) => {
  slide.addShape(pres.shapes.OVAL, { x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, fill: { color: fill }, line: { color: o.line || fill, width: o.lw || 1 }, objectName: nom("noeud") });
  if (label !== undefined) slide.addText(label, { isTextBox: true, x: cx - r, y: cy - r, w: 2 * r, h: 2 * r, align: "center", valign: "middle", fontSize: o.fs || 16, bold: true, color: o.color || C.background1, margin: 0, objectName: nom("noeud-texte") });
};
// flèche de (x1,y1) à (x2,y2), raccourcie de r1 au départ et r2 à l'arrivée
const fleche = (slide, x1, y1, x2, y2, color, width = 2, r1 = 0, r2 = 0, tete = true) => {
  const d = Math.hypot(x2 - x1, y2 - y1), ux = (x2 - x1) / d, uy = (y2 - y1) / d;
  const a = [x1 + ux * r1, y1 + uy * r1], b = [x2 - ux * r2, y2 - uy * r2];
  slide.addShape(pres.shapes.LINE, {
    x: Math.min(a[0], b[0]), y: Math.min(a[1], b[1]), w: Math.max(Math.abs(b[0] - a[0]), 0.001), h: Math.max(Math.abs(b[1] - a[1]), 0.001),
    flipH: b[0] < a[0], flipV: b[1] < a[1],
    line: { color, width, endArrowType: tete ? "triangle" : undefined }, objectName: nom("lien"),
  });
};
// cycle de k comptes : le motif du circuit
const cycle = (slide, cx, cy, R, r, k, o = {}) => {
  const pts = [...Array(k)].map((_, i) => { const a = -Math.PI / 2 + (2 * Math.PI * i) / k; return [cx + R * Math.cos(a), cy + R * Math.sin(a)]; });
  pts.forEach((p, i) => { const q = pts[(i + 1) % k]; fleche(slide, p[0], p[1], q[0], q[1], o.lien || C.accent1, o.lw || 2.25, r + 0.04, r + 0.06); });
  pts.forEach((p, i) => rond(slide, p[0], p[1], r, i === 0 ? (o.premier || C.accent1) : (o.noeud || C.accent3), o.labels ? o.labels[i] : undefined, { fs: o.fs || 14 }));
  return pts;
};
// fil d'Ariane : 4 étapes reliées, l'étape courante en orange
const ETAPES = ["Problème", "Méthode", "Résultats", "Conclusion"];
const ariane = (slide, k) => {
  const x0 = 9.2, dx = 1.12, y = 0.42;
  for (let i = 0; i < 3; i++) slide.addShape(pres.shapes.LINE, { x: x0 + i * dx + 0.08, y, w: dx - 0.16, h: 0, line: { color: C.accent4, width: 1.25 }, objectName: nom("ariane-lien") });
  ETAPES.forEach((e, i) => {
    rond(slide, x0 + i * dx, y, i === k ? 0.09 : 0.065, i === k ? C.accent1 : C.accent4);
    T(slide, e, { x: x0 + i * dx - 0.55, y: y + 0.13, w: 1.1, h: 0.25, fontSize: 10, align: "center", color: i === k ? C.accent1 : C.accent3, bold: i === k, margin: 0 });
  });
};
const contenu = (section, k, titre) => {
  const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section });
  T(s, k < 0 ? "RÉSERVE" : ETAPES[k].toUpperCase(), { x: 0.6, y: 0.33, w: 4, h: 0.3, fontSize: 12, bold: true, color: C.accent1, charSpacing: 2, margin: 0 });
  if (k >= 0) ariane(s, k);
  s.addText(titre, { placeholder: "title" });
  return s;
};
const stat = (slide, x, y, w, chiffre, legende, couleur = C.accent1, taille = 54, fondSombre = false) => {
  T(slide, chiffre, { x, y, w, h: taille / 60, fontSize: taille, bold: true, color: couleur, fontFace: THEME.headFontFace, margin: 0, valign: "bottom" });
  T(slide, legende, { x, y: y + taille / 60 + 0.08, w, h: 0.9, fontSize: 15, color: fondSombre ? C.accent4 : C.text1, margin: 0 });
};
const AX = { catAxisLabelColor: H.ink, catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelColor: H.ink, dataLabelFontFace: "+mn-lt", legendFontFace: "+mn-lt", titleFontFace: "+mn-lt" };

// ======================================================================
// 1. Titre
pres.addSection({ title: "Ouverture" });
let s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: "Ouverture" });
T(s, "CERTIFICAT EN DATA SCIENCE · DÉCEMBRE 2026", { x: 0.7, y: 1.0, w: 7.2, h: 0.35, fontSize: 13, bold: true, color: C.accent1, charSpacing: 2, margin: 0 });
s.addText("Du compte au circuit : détecter le blanchiment d'argent sans exemples étiquetés", { placeholder: "title" });
s.addText("Application aux établissements financiers de l'UEMOA", { placeholder: "body" });
cycle(s, 10.35, 3.75, 1.75, 0.38, 5, { noeud: C.accent5, lw: 2.5 });
T(s, "l'argent fait le tour\net revient", { x: 9.35, y: 3.4, w: 2.0, h: 0.75, fontSize: 14, italic: true, align: "center", valign: "middle", color: C.accent4, margin: 0 });
s.addNotes("Bonjour. Mon projet porte sur une question simple : peut-on repérer le blanchiment d'argent quand on n'a presque aucun exemple confirmé pour apprendre ? C'est la situation de la plupart des établissements de l'UEMOA. Ma réponse tient en une idée : regarder non seulement le compte, mais le circuit de l'argent qui passe par lui.");

// 2. En bref
pres.addSection({ title: "Le problème" });
s = contenu("Le problème", 0, "En bref : sans un seul exemple étiqueté, la méthode trie les comptes bien mieux que le hasard");
const bref = [
  ["0", "exemple étiqueté utilisé pour calculer un score : les étiquettes servent seulement à noter", C.text2],
  ["13 ×", "mieux que le hasard sur SAML-D, un jeu que la méthode, gelée, n'avait jamais vu", C.accent1],
  ["52 / 100", "vrais blanchisseurs dans les 100 premières alertes grâce au circuit, contre 19 avec le compte seul", C.accent2],
];
bref.forEach(([c, l, col], i) => {
  const x = 0.6 + i * 4.15;
  rect(s, x, 2.2, 3.85, 3.0, C.background2);
  stat(s, x + 0.35, 2.45, 3.3, c, l, col, 50);
});
T(s, "Un outil de tri pour l'analyste, pas un verdict : la décision de déclarer reste à l'établissement.", { x: 0.6, y: 5.65, w: 12.1, h: 0.5, fontSize: 18, bold: true, color: C.text2, margin: 0 });
s.addNotes("Je commence par la fin, en trois chiffres. Zéro : aucun exemple étiqueté n'a servi à calculer un score. Treize fois mieux que le hasard, sur un jeu que la méthode n'avait jamais vu. Et en haut de la liste, là où l'analyste travaille, 52 vrais blanchisseurs sur les 100 premières alertes. La suite explique comment, et ce qui ne marche pas encore.");

// 3. Le problème
s = contenu("Le problème", 0, "Il faut déclarer les opérations suspectes, mais on n'a presque pas d'exemples pour apprendre");
T(s, [
  { text: "Chaque établissement de l'UEMOA doit repérer les opérations suspectes et les déclarer à la CENTIF de son pays.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Mais une déclaration n'est pas une condamnation, et l'issue judiciaire revient rarement à l'établissement.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Les méthodes qui apprennent sur des exemples confirmés n'ont donc rien pour apprendre.", options: { bold: true, color: C.text2 } },
], { x: 0.6, y: 2.0, w: 5.2, h: 4.0, fontSize: 18, margin: 0 });
rect(s, 6.3, 1.85, 6.4, 4.85, C.text2);
const pb = [["1,59 M", "points de service de mobile money"], ["88 %", "des dépôts de monnaie électronique sont retirés"], ["56,8 %", "de la valeur e-money vient des dépôts et retraits d'espèces"]];
pb.forEach(([c, l], i) => {
  const y = 2.1 + i * 1.4;
  T(s, c, { x: 6.7, y, w: 2.4, h: 1.0, fontSize: 40, bold: true, color: i === 2 ? C.accent1 : C.background1, fontFace: THEME.headFontFace, margin: 0, valign: "middle" });
  T(s, l, { x: 9.2, y, w: 3.3, h: 1.0, fontSize: 16, color: C.accent4, margin: 0, valign: "middle" });
});
T(s, "Source : BCEAO, services financiers numériques dans l'UEMOA, 2024", { x: 6.7, y: 6.25, w: 5.8, h: 0.3, fontSize: 11, italic: true, color: C.accent3, margin: 0 });
s.addNotes("Le contexte : la zone vit beaucoup d'espèces et de mobile money, avec un très grand nombre de points de service. L'argent y circule vite : 88 % des dépôts sont retirés. Et surtout, les établissements n'ont presque pas d'exemples confirmés de blanchiment. Une méthode supervisée, qui apprend sur des exemples, n'a donc rien pour apprendre.");

// 4. L'idée
s = contenu("Le problème", 0, "L'idée : un compte relais semble banal, c'est le circuit de l'argent qui le trahit");
rect(s, 0.6, 1.95, 5.6, 2.1, C.background2);
T(s, "Vu compte par compte", { x: 0.9, y: 2.15, w: 5.0, h: 0.4, fontSize: 18, bold: true, color: C.accent3, margin: 0 });
T(s, "chacun reçoit, puis envoie : rien d'anormal, pris seul.", { x: 0.9, y: 2.6, w: 5.0, h: 1.2, fontSize: 17, margin: 0 });
rect(s, 0.6, 4.3, 5.6, 2.1, C.text2);
T(s, "Vu comme un circuit", { x: 0.9, y: 4.5, w: 5.0, h: 0.4, fontSize: 18, bold: true, color: C.accent1, margin: 0 });
T(s, "l'argent passe de compte en compte et revient à son point de départ.", { x: 0.9, y: 4.95, w: 5.0, h: 1.2, fontSize: 17, color: C.background1, margin: 0 });
cycle(s, 9.55, 4.0, 1.85, 0.42, 5, { labels: ["1", "2", "3", "4", "5"], fs: 16, noeud: C.accent3, lw: 2.75 });
T(s, "14 546,79 $\nen 2 jours", { x: 8.45, y: 3.55, w: 2.2, h: 0.9, fontSize: 18, bold: true, align: "center", valign: "middle", color: C.text2, margin: 0, fontFace: THEME.headFontFace });
T(s, "Cas réel d'AMLworld : le même montant fait le tour de 5 comptes", { x: 7.0, y: 6.3, w: 5.7, h: 0.35, fontSize: 12, italic: true, align: "center", color: C.accent3, margin: 0 });
s.addNotes("Voici un exemple réel tiré des données : le même montant, 14 546,79 dollars, passe par cinq comptes et revient à son point de départ en deux jours. Chaque compte, pris seul, a l'air ordinaire. C'est le circuit qui est suspect. D'où le titre : du compte au circuit.");

// 5. Trois jeux
pres.addSection({ title: "La méthode" });
s = contenu("La méthode", 1, "Trois jeux de données publics, chacun avec un rôle précis");
const jeux = [
  ["Construire", "AMLworld (IBM)", "5,1 M de virements simulés, en dollars", "Regardé à chaque étape : ses chiffres sont un peu optimistes", C.accent3],
  ["Prouver", "SAML-D", "9,5 M de transactions, 17 schémas de blanchiment", "Jamais vu avant le gel de la méthode", C.accent2],
  ["Éprouver", "Scénario UEMOA", "1,2 M d'opérations en FCFA, calées sur la BCEAO, les CENTIF et le GIABA", "Agents de mobile money, commerçants, versements réguliers", C.accent1],
];
jeux.forEach(([role, nomj, a, b, col], i) => {
  const x = 0.6 + i * 4.15;
  rect(s, x, 1.95, 3.85, 3.6, C.background2);
  T(s, role, { x: x + 0.35, y: 2.2, w: 3.2, h: 0.7, fontSize: 32, bold: true, color: col, fontFace: THEME.headFontFace, margin: 0 });
  T(s, nomj, { x: x + 0.35, y: 2.95, w: 3.2, h: 0.4, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T(s, [{ text: a, options: { breakLine: true } }, { text: " ", options: { breakLine: true, fontSize: 6 } }, { text: b, options: { color: C.accent3 } }], { x: x + 0.35, y: 3.55, w: 3.2, h: 2.3, fontSize: 16, margin: 0 });
  if (i < 2) fleche(s, x + 3.88, 3.75, x + 4.12, 3.75, C.accent3, 1.75);
});
T(s, "Aucun jeu réel de transactions de l'UEMOA n'est public. Les étiquettes servent à mesurer, jamais à calculer un score.", { x: 0.6, y: 5.85, w: 12.1, h: 0.45, fontSize: 17, bold: true, color: C.text2, margin: 0 });
s.addNotes("Aucun jeu réel de transactions de l'UEMOA n'est public. J'ai donc utilisé trois jeux, chacun avec un rôle. AMLworld pour construire la méthode. SAML-D, que la méthode n'avait jamais vu, pour la prouver. Et un scénario inspiré de l'UEMOA, que j'ai généré, pour l'éprouver sur des comportements de la zone. Les étiquettes ne servent qu'à noter.");

// 6. Suivre l'argent
s = contenu("La méthode", 1, "Étape 1 : suivre l'argent, premier entré, premier sorti");
T(s, "Chaque compte est une file d'attente : une sortie vide d'abord l'entrée la plus ancienne.", { x: 0.6, y: 1.85, w: 6.0, h: 0.75, fontSize: 17, margin: 0 });
// schéma de file : trois entrées, une sortie
const ent = [["1re entrée", C.accent1], ["2e entrée", C.accent1], ["3e entrée", C.accent4]];
ent.forEach(([l, col], i) => {
  const x = 0.6 + i * 1.55;
  rect(s, x, 2.9, 1.4, 0.8, col, 0.08);
  T(s, l, { x, y: 2.9, w: 1.4, h: 0.8, fontSize: 14, bold: true, align: "center", valign: "middle", color: i < 2 ? C.background1 : C.text2, margin: 0 });
});
fleche(s, 5.25, 3.3, 5.95, 3.3, C.accent1, 2.5);
T(s, "sortie", { x: 5.0, y: 3.75, w: 1.2, h: 0.3, fontSize: 14, bold: true, align: "center", color: C.accent1, margin: 0 });
T(s, "la sortie vide la 1re entrée, puis entame la 2e", { x: 0.6, y: 3.8, w: 4.5, h: 0.3, fontSize: 14, italic: true, color: C.accent3, margin: 0 });
rect(s, 0.6, 4.55, 6.0, 1.95, C.background2);
T(s, "La règle passerelle (notebook 03)", { x: 0.85, y: 4.7, w: 5.5, h: 0.4, fontSize: 17, bold: true, color: C.text2, margin: 0 });
T(s, "Une entrée est un « relais » si au moins 50 % ressort dans le délai médian (120 h sur AMLworld). C'est la règle qu'un analyste écrirait à la main : notre point de comparaison.", { x: 0.85, y: 5.12, w: 5.5, h: 1.3, fontSize: 15, margin: 0 });
s.addChart(pres.charts.DOUGHNUT, [{ name: "Entrées", labels: ["ne ressort pas", "ressort en entier", "ressort en partie"], values: [72.7, 25.4, 1.9] }], {
  x: 7.0, y: 1.75, w: 5.7, h: 4.9, holeSize: 58, chartColors: [H.light, H.orange, H.blue],
  showPercent: false, showValue: true, dataLabelFormatCode: "0.0\" %\"", dataLabelColor: H.ink, dataLabelFontSize: 14, dataLabelFontBold: true, dataLabelPosition: "outEnd", dataLabelFontFace: "+mn-lt",
  showLegend: true, legendPos: "b", legendFontSize: 14, legendFontFace: "+mn-lt", legendColor: H.ink,
  showTitle: true, title: "Part de chaque entrée qui ressort du compte (AMLworld)", titleFontSize: 14, titleColor: H.ink, titleFontFace: "+mn-lt",
});
s.addNotes("Première étape : relier les sorties aux entrées. On traite chaque compte comme une file d'attente, premier entré premier sorti. On sait alors, pour chaque somme reçue, quelle part ressort et en combien de temps. Sur AMLworld, près des trois quarts des entrées ne ressortent pas du tout, un quart ressort en entier. La règle passerelle dit : une entrée dont au moins la moitié ressort dans le délai médian est un relais. C'est simple, c'est notre point de comparaison.");

// 7. Score du compte
s = contenu("La méthode", 1, "Étape 2 : plus un compte est rare parmi ses pairs, plus il gagne de points");
T(s, "Pour chaque variable : quelle part des comptes de même taille fait au moins autant ?", { x: 0.6, y: 1.85, w: 7.6, h: 0.45, fontSize: 17, margin: 0 });
const pts = [["50 % des pairs", 0.7, "banal"], ["1 % des pairs", 4.6, "rare"], ["0,01 % des pairs", 9.2, "très rare"]];
pts.forEach(([l, v, q], i) => {
  const y = 2.55 + i * 0.75;
  T(s, l, { x: 0.6, y, w: 2.1, h: 0.55, fontSize: 15, bold: true, color: C.text2, margin: 0, valign: "middle" });
  rect(s, 2.8, y + 0.08, Math.max(0.12, v * 0.35), 0.4, i === 2 ? C.accent1 : i === 1 ? C.accent2 : C.accent4, 0.05);
  T(s, `${String(v).replace(".", ",")} point${v >= 2 ? "s" : ""} · ${q}`, { x: 2.9 + v * 0.35, y, w: 2.4, h: 0.55, fontSize: 14, color: C.text1, margin: 0, valign: "middle" });
});
T(s, "Score = somme des points sur 21 variables, en 6 familles :", { x: 0.6, y: 4.95, w: 7.6, h: 0.4, fontSize: 15, bold: true, color: C.text2, margin: 0 });
const fam = ["Activité", "Passage", "Contreparties", "Montants", "Temps", "Moyens"];
fam.forEach((f, i) => {
  const x = 0.6 + (i % 3) * 2.55, y = 5.45 + Math.floor(i / 3) * 0.6;
  rect(s, x, y, 2.4, 0.48, C.background2, 0.24);
  T(s, f, { x, y, w: 2.4, h: 0.48, fontSize: 14, bold: true, align: "center", valign: "middle", color: C.text2, margin: 0 });
});
rect(s, 8.7, 1.85, 4.0, 4.85, C.text2);
T(s, "LA RAISON, ÉCRITE EN CLAIR", { x: 9.0, y: 2.1, w: 3.4, h: 0.35, fontSize: 12, bold: true, color: C.accent1, charSpacing: 1.5, margin: 0 });
T(s, "« voit revenir son argent après un circuit (2 fois) : moins de 0,01 % de ses pairs en font autant ; reçoit de 14 comptes qui font eux-mêmes passer l'argent : seuls 0,04 % de ses pairs en font autant »", { x: 9.0, y: 2.6, w: 3.4, h: 3.0, fontSize: 16, italic: true, color: C.background1, margin: 0, fontFace: THEME.headFontFace });
T(s, "Compte classé 9e sur AMLworld", { x: 9.0, y: 6.1, w: 3.4, h: 0.35, fontSize: 12, color: C.accent3, margin: 0 });
s.addNotes("Deuxième étape : un portrait de chaque compte, 21 variables en six familles. Pour chaque variable, on regarde quelle part des comptes semblables fait au moins autant. Si la moitié des pairs fait autant, c'est banal : moins d'un point. Si un pair sur dix mille, c'est très rare : plus de neuf points. On additionne. Et chaque alerte vient avec ses raisons écrites en clair, comme celle-ci, tirée des données.");

// 8. Circuit + combinaison
s = contenu("La méthode", 1, "Étapes 3 et 4 : regarder le circuit, puis additionner les deux scores");
const flux = ["Suivre l'argent", "Score du compte", "Score du circuit", "Score combiné", "Top 1 %", "Dossiers"];
flux.forEach((t, i) => {
  const x = 0.6 + i * 2.0, acc = i === 3;
  s.addShape(i === 0 ? pres.shapes.PENTAGON : pres.shapes.CHEVRON, { x, y: 1.95, w: 2.1, h: 0.95, fill: { color: acc ? C.accent1 : i < 3 ? C.text2 : C.accent5 }, line: { color: H.white, width: 1 }, objectName: nom("etape") });
  T(s, t, { x: x + (i === 0 ? 0.1 : 0.4), y: 1.95, w: 1.55, h: 0.95, fontSize: 14, bold: true, align: "center", valign: "middle", color: C.background1, margin: 0 });
});
const circ = [
  ["Chemins", "relais en amont et en aval, longueur de la chaîne", "chaine"],
  ["Formes", "cycles qui ramènent l'argent, jusqu'à 6 étapes", "cycle"],
  ["Voisinage", "échanges avec des comptes déjà classés suspects", "voisin"],
];
circ.forEach(([t, d, k], i) => {
  const x = 0.6 + i * 4.15, y = 3.35;
  rect(s, x, y, 3.85, 3.25, C.background2);
  const cx = x + 1.92, cy = y + 0.85;
  if (k === "chaine") { [-1, 0, 1].forEach((j) => rond(s, cx + j * 0.95, cy, 0.2, j === 0 ? C.accent1 : C.accent3)); fleche(s, cx - 0.95, cy, cx, cy, C.text2, 1.75, 0.22, 0.24); fleche(s, cx, cy, cx + 0.95, cy, C.text2, 1.75, 0.22, 0.24); }
  if (k === "cycle") cycle(s, cx, cy, 0.5, 0.17, 3, { lien: C.text2, lw: 1.75, noeud: C.accent3 });
  if (k === "voisin") { [[-0.85, -0.35, 1], [0.85, -0.35, 0], [-0.7, 0.45, 0], [0.75, 0.45, 1]].forEach(([dx, dy, susp]) => { fleche(s, cx, cy, cx + dx, cy + dy, C.accent3, 1.25, 0.2, 0.17, false); rond(s, cx + dx, cy + dy, 0.15, susp ? C.accent1 : C.accent4); }); rond(s, cx, cy, 0.2, C.text2); }
  T(s, t, { x: x + 0.3, y: y + 1.6, w: 3.25, h: 0.45, fontSize: 19, bold: true, color: C.text2, margin: 0 });
  T(s, d, { x: x + 0.3, y: y + 2.1, w: 3.25, h: 1.0, fontSize: 15, margin: 0 });
});
s.addNotes("Troisième étape, le circuit : 10 variables sur le graphe des liens. Les chemins : ce compte est-il au milieu d'une chaîne de relais ? Les formes : l'argent revient-il en cycle ? Le voisinage : ce compte échange-t-il avec des comptes déjà suspects ? Quatrième étape : on additionne les deux scores, on classe tous les comptes, et le premier pour cent devient des dossiers à examiner.");

// 9. Ne pas tricher
s = contenu("La méthode", 1, "Ne pas tricher : écrire avant, geler, puis tester une seule fois");
const et = [["Écrire avant", "chaque choix dans un fichier daté, avant de voir la note"], ["Construire", "sur AMLworld, notebooks 03 à 06"], ["Geler", "14/12/2026 : empreinte numérique de chaque fichier"], ["Prouver", "SAML-D, une seule fois, sans retouche"], ["Éprouver", "scénario UEMOA, généré une seule fois"]];
s.addShape(pres.shapes.LINE, { x: 1.2, y: 2.55, w: 10.2, h: 0, line: { color: C.accent4, width: 3 }, objectName: nom("frise") });
et.forEach(([t, d], i) => {
  const cx = 1.2 + i * 2.55, gel = i === 2;
  rond(s, cx, 2.55, gel ? 0.45 : 0.36, gel ? C.accent1 : C.text2, String(i + 1), { fs: gel ? 20 : 16, line: H.white, lw: 3 });
  T(s, t, { x: cx - 1.15, y: 3.2, w: 2.3, h: 0.45, fontSize: 18, bold: true, align: "center", color: gel ? C.accent1 : C.text2, margin: 0 });
  T(s, d, { x: cx - 1.15, y: 3.7, w: 2.3, h: 1.1, fontSize: 15, align: "center", margin: 0 });
});
rect(s, 0.6, 5.1, 12.1, 1.5, C.text2);
T(s, "3 critères annoncés à l'avance", { x: 0.9, y: 5.25, w: 4.0, h: 1.2, fontSize: 20, bold: true, color: C.accent1, margin: 0, valign: "middle", fontFace: THEME.headFontFace });
T(s, "Le score combiné bat le hasard · il fait au moins aussi bien que le compte seul · il bat la règle du 03. Un échec aurait été rapporté tel quel.", { x: 5.0, y: 5.25, w: 7.4, h: 1.2, fontSize: 16, color: C.background1, margin: 0, valign: "middle" });
s.addNotes("Un point de méthode important. Pour éviter de retoucher la méthode jusqu'à obtenir une bonne note, chaque choix a été écrit avant de voir le résultat. Puis la méthode a été gelée le 14 décembre : chaque fichier a une empreinte numérique, et les notebooks de preuve s'arrêtent si un seul caractère a changé. Les critères de réussite étaient annoncés d'avance.");

// 10. AMLworld
pres.addSection({ title: "Résultats" });
s = contenu("Résultats", 2, "Sur AMLworld, ajouter le circuit fait mieux sur presque tous les schémas");
stat(s, 0.6, 1.95, 3.4, "7,4 ×", "le hasard, contre 5,6 × pour le compte seul (aire précision-rappel)", C.accent1, 54);
stat(s, 0.6, 4.0, 3.4, "58,7 %", "des tentatives de blanchiment touchées, contre 48,9 % avec le compte seul", C.text2, 54);
const sch = ["Stack", "Scatter-gather", "Gather-scatter", "Random", "Cycle", "Fan-out", "Bipartite", "Fan-in"];
s.addChart(pres.charts.BAR, [
  { name: "Compte seul (04)", labels: sch, values: [72.7, 43.6, 55.8, 48.5, 48.7, 48.5, 45.8, 25.0] },
  { name: "Compte + circuit (06)", labels: sch, values: [75.8, 69.2, 62.8, 60.6, 59.0, 57.6, 45.8, 31.2] },
], {
  x: 4.4, y: 1.8, w: 8.3, h: 4.7, barDir: "bar", barGrouping: "clustered", barGapWidthPct: 60, chartColors: [H.light, H.orange], ...AX,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelFormatCode: "0\" %\"",
  catAxisLabelFontSize: 13, catAxisOrientation: "maxMin", valAxisHidden: true, valAxisMaxVal: 90, valAxisMinVal: 0, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "t", legendFontSize: 13,
  showTitle: true, title: "Tentatives touchées dans le top 1 %, par schéma (test)", titleFontSize: 14, titleColor: H.ink,
});
T(s, "Jeu de construction : son test a été regardé pendant la conception, ces chiffres sont un peu optimistes.", { x: 4.5, y: 6.5, w: 8.2, h: 0.35, fontSize: 12, italic: true, color: C.accent3, margin: 0 });
s.addNotes("Sur AMLworld, la combinaison fait mieux que le compte seul : 7,4 fois le hasard au lieu de 5,6. Le graphique le montre schéma par schéma : le circuit aide surtout sur le scatter-gather, le cycle et le random. Mais j'insiste : c'est le jeu sur lequel j'ai construit la méthode. La vraie preuve, c'est la diapositive suivante.");

// 11. SAML-D
s = contenu("Résultats", 2, "La preuve : sur SAML-D, jamais vu, le circuit fait monter les vrais blanchisseurs en tête");
s.addChart(pres.charts.BAR, [{ name: "Vrais blanchisseurs dans les 100 premières alertes", labels: ["Compte seul (04)", "Compte + circuit (06)"], values: [19, 52] }], {
  x: 0.6, y: 1.8, w: 6.2, h: 4.9, barDir: "col", barGapWidthPct: 45, chartColors: [H.light, H.orange], ...AX,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 28, dataLabelFontBold: true,
  catAxisLabelFontSize: 15, valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 60, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: false, showTitle: true, title: "Vrais blanchisseurs dans les 100 premières alertes", titleFontSize: 15, titleColor: H.ink,
});
stat(s, 7.4, 1.95, 5.3, "13,4 ×", "le hasard sur le classement d'ensemble (13,3 × avec le compte seul : là, le circuit n'ajoute presque rien)", C.text2, 48);
stat(s, 7.4, 3.85, 5.3, "9 / 10", "premières alertes justes", C.accent1, 48);
rect(s, 7.4, 5.55, 5.3, 1.05, C.background2);
T(s, "✓  Les 3 critères annoncés à l'avance sont atteints, sans aucune retouche.", { x: 7.65, y: 5.55, w: 4.9, h: 1.05, fontSize: 16, bold: true, color: C.text2, margin: 0, valign: "middle" });
s.addNotes("Voici la preuve. SAML-D, la méthode ne l'avait jamais vu, elle y a tourné une seule fois, gelée. Résultat : 13,4 fois le hasard. Et surtout, en haut de la liste, là où l'analyste travaille : 52 vrais blanchisseurs sur les 100 premières alertes, contre 19 avec le compte seul. Honnêtement : sur le classement d'ensemble, la combinaison égale seulement le compte seul ; son apport est en haut de la liste.");

// 12. Ce qui échappe
s = contenu("Résultats", 2, "Ce qui échappe : les schémas en espèces, sans virement à suivre");
const sd = [["Over-Invoicing", 41.7], ["Behavioural_Change_2", 14.7], ["Stacked Bipartite", 11.8], ["Behavioural_Change_1", 11.8], ["Cycle", 11.7], ["Single_large", 11.0], ["Structuring", 9.2], ["Gather-Scatter", 8.6], ["Deposit-Send", 8.1], ["Fan_Out", 7.7], ["Layered_Fan_In", 7.5], ["Fan_In", 6.4], ["Scatter-Gather", 6.3], ["Bipartite", 6.0], ["Layered_Fan_Out", 5.1], ["Smurfing", 2.0], ["Cash_Withdrawal", 0.7]];
s.addChart(pres.charts.BAR, [{ name: "Comptes retrouvés", labels: sd.map((d) => d[0]), values: sd.map((d) => d[1]) }], {
  x: 0.6, y: 1.75, w: 7.4, h: 5.0, barDir: "bar", barGapWidthPct: 35, chartColors: sd.map((d) => (d[1] < 3 ? H.orange : H.light)), ...AX,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 11, dataLabelFormatCode: "0.0\" %\"",
  catAxisLabelFontSize: 11, catAxisOrientation: "maxMin", valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 50, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: false, showTitle: true, title: "SAML-D : comptes positifs retrouvés dans le top 1 %, par schéma", titleFontSize: 13, titleColor: H.ink,
});
stat(s, 8.6, 1.95, 4.1, "2 %", "des comptes du fractionnement en espèces (smurfing) retrouvés", C.accent1, 54);
stat(s, 8.6, 3.75, 4.1, "0,7 %", "des comptes de retraits d'espèces retrouvés", C.accent1, 54);
rect(s, 8.6, 5.5, 4.1, 1.1, C.text2);
T(s, "Pas de virement, pas de circuit à suivre. Or les espèces dominent dans l'UEMOA.", { x: 8.85, y: 5.5, w: 3.7, h: 1.1, fontSize: 15, bold: true, color: C.background1, margin: 0, valign: "middle" });
s.addNotes("La limite principale, je la montre franchement. Le fractionnement en espèces et les retraits sont presque invisibles : 2 % et 0,7 %. C'est logique : sans virement, il n'y a pas de circuit à suivre. Et c'est justement ce qui domine dans l'UEMOA. C'est le premier chantier pour une application réelle.");

// 13. Scénario UEMOA
s = contenu("Résultats", 2, "Scénario UEMOA : un score trop beau, mais une vraie leçon sur les agents");
rect(s, 0.6, 1.8, 5.6, 4.85, C.text2);
T(s, "134 ×", { x: 0.9, y: 1.95, w: 2.6, h: 1.0, fontSize: 54, bold: true, color: C.accent4, fontFace: THEME.headFontFace, margin: 0, valign: "middle" });
T(s, "le hasard… mais le générateur trahit les blanchisseurs", { x: 3.45, y: 2.0, w: 2.55, h: 0.95, fontSize: 15, color: C.accent4, margin: 0, valign: "middle" });
const def = [["Montants", "19 636 FCFA en médiane, contre 4 257 pour un virement normal"], ["Espèces", "utilisées uniquement par les blanchisseurs"], ["Heure", "tout est daté à midi"]];
def.forEach(([t, d], i) => {
  const y = 3.25 + i * 0.92;
  rond(s, 1.15, y + 0.3, 0.25, C.accent1, "!", { fs: 16 });
  T(s, t, { x: 1.6, y, w: 4.3, h: 0.32, fontSize: 16, bold: true, color: C.background1, margin: 0 });
  T(s, d, { x: 1.6, y: y + 0.33, w: 4.3, h: 0.5, fontSize: 14, color: C.accent4, margin: 0 });
});
T(s, "Rapporté tel quel : ce chiffre ne prouve rien sur la zone.", { x: 0.9, y: 6.1, w: 5.1, h: 0.4, fontSize: 13, italic: true, color: C.accent3, margin: 0 });
const ag = [["Agents de mobile money", 9.7], ["Commerçants", 2.3], ["Employeurs, envois familiaux", 2.0], ["Argent qui transite", 1.8], ["Versements réguliers", 1.8], ["Tous les comptes normaux", 0.8]];
s.addChart(pres.charts.BAR, [{ name: "Fausses alertes", labels: ag.map((d) => d[0]), values: ag.map((d) => d[1]) }], {
  x: 6.6, y: 1.75, w: 6.1, h: 3.9, barDir: "bar", barGapWidthPct: 40, chartColors: ag.map((d, i) => (i === 0 ? H.orange : H.light)), ...AX,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFormatCode: "0.0\" %\"",
  catAxisLabelFontSize: 13, catAxisOrientation: "maxMin", valAxisHidden: true, valAxisMinVal: 0, valAxisMaxVal: 12, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: false, showTitle: true, title: "Comptes normaux classés dans le top 1 % (fausses alertes)", titleFontSize: 13, titleColor: H.ink,
});
T(s, [
  { text: "12 × plus de fausses alertes sur les agents", options: { bold: true, color: C.accent1, breakLine: true } },
  { text: "La règle du 03 seule fait moins bien que le hasard (0,6 ×) quand tout le monde fait ressortir son argent dans la semaine. Le score combiné résiste.", options: {} },
], { x: 6.7, y: 5.7, w: 6.0, h: 1.0, fontSize: 14, margin: 0 });
s.addNotes("Le scénario UEMOA donne 134 fois le hasard. Je ne le présente pas comme un succès : en vérifiant, j'ai trouvé trois défauts du générateur qui trahissent les blanchisseurs. Je ne les ai pas corrigés après coup, c'était la règle. Mais le scénario apprend deux choses. Les agents de mobile money ressortent douze fois plus souvent en fausse alerte qu'un compte normal moyen. Et une règle simple ne suffit pas quand tout le monde fait circuler l'argent vite.");

// 14. Recommandations
pres.addSection({ title: "Conclusion" });
s = contenu("Conclusion", 3, "Pour un établissement de l'UEMOA : cinq gestes concrets");
const reco = [["Commencer par le haut de la liste", "c'est là que la méthode est la plus utile"], ["Traiter à part agents et commerçants", "l'établissement connaît leur liste : les comparer entre eux"], ["Ajouter les opérations d'espèces", "relier dépôts et retraits à l'agent et au client"], ["Garder les raisons en clair", "pour juger vite et appuyer la déclaration à la CENTIF"], ["Conserver l'issue des alertes", "chaque dossier examiné devient un exemple étiqueté"]];
s.addShape(pres.shapes.LINE, { x: 0.95, y: 2.15, w: 0, h: 4.0, line: { color: C.accent4, width: 2.5 }, objectName: nom("fil") });
reco.forEach(([t, d], i) => {
  const y = 2.15 + i * 1.0;
  rond(s, 0.95, y, 0.3, i === 4 ? C.accent1 : C.text2, String(i + 1), { fs: 16, line: H.white, lw: 3 });
  T(s, t, { x: 1.5, y: y - 0.4, w: 6.3, h: 0.42, fontSize: 19, bold: true, color: C.text2, margin: 0, valign: "bottom" });
  T(s, d, { x: 1.5, y: y + 0.03, w: 6.3, h: 0.4, fontSize: 15, margin: 0 });
});
rect(s, 8.4, 1.85, 4.3, 3.9, C.background2);
T(s, "Ce que la méthode ne remplace pas", { x: 8.7, y: 2.1, w: 3.7, h: 0.8, fontSize: 19, bold: true, color: C.text2, margin: 0, fontFace: THEME.headFontFace });
T(s, [
  { text: "La connaissance du client (KYC), que nous n'avions pas.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Le jugement de l'analyste, qui vérifie chaque alerte.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Elle dit où regarder en premier, pas qui est coupable.", options: { bold: true, color: C.accent1 } },
], { x: 8.7, y: 3.05, w: 3.7, h: 3.4, fontSize: 16, margin: 0 });
s.addNotes("Concrètement, pour un établissement de la zone : utiliser la méthode comme premier filtre, en commençant par le haut de la liste. Traiter à part les agents et les commerçants, que l'établissement connaît. Ajouter les espèces, qui sont l'angle mort actuel. Et garder l'issue de chaque alerte : avec le temps, l'établissement disposera des exemples qui lui manquent aujourd'hui. La méthode ne remplace ni le KYC ni l'analyste : elle dit où regarder en premier.");

// 15. Conclusion
s = pres.addSlide({ masterName: "SOMBRE", sectionTitle: "Conclusion" });
T(s, "CONCLUSION", { x: 0.7, y: 1.0, w: 7.2, h: 0.35, fontSize: 13, bold: true, color: C.accent1, charSpacing: 2, margin: 0 });
s.addText("Le compte repère les suspects, le circuit les fait monter en tête de liste", { placeholder: "title" });
s.addText([
  { text: "Un outil de tri pour l'analyste, pas un verdict.", options: { breakLine: true } },
  { text: "À venir : le plafond d'un modèle supervisé, un scénario UEMOA corrigé, un essai sur données réelles.", options: { fontSize: 16 } },
], { placeholder: "body" });
rect(s, 8.7, 1.6, 4.0, 2.0, C.accent5);
stat(s, 9.0, 1.75, 3.5, "13 ×", "mieux que le hasard, sur un jeu jamais vu", C.background1, 44, true);
rect(s, 8.7, 3.85, 4.0, 2.0, C.accent5);
stat(s, 9.0, 4.0, 3.5, "19 → 52", "vrais blanchisseurs dans les 100 premières alertes", C.accent1, 44, true);
T(s, "Merci. Questions ?", { x: 8.7, y: 6.2, w: 4.0, h: 0.5, fontSize: 20, bold: true, color: C.background1, margin: 0, fontFace: THEME.headFontFace });
s.addNotes("Pour conclure : sans un seul exemple étiqueté, sur un jeu que la méthode n'avait jamais vu, on classe les blanchisseurs 13 fois mieux que le hasard. Ce chiffre vient surtout du portrait du compte ; l'apport du circuit, c'est le haut de la liste : de 19 à 52 vrais blanchisseurs dans les 100 premières alertes, là où l'analyste travaille. C'est un outil de tri, pas un verdict. Les suites : mesurer ce qu'on perd sans étiquettes, corriger le scénario UEMOA, et surtout un essai avec un établissement volontaire. Merci, je suis prêt pour vos questions.");

// ---------- Réserve ----------
pres.addSection({ title: "Réserve" });
s = contenu("Réserve", -1, "Réserve : les indicateurs utilisés");
const ind = [["Aire précision-rappel", "qualité du classement entier, comparée au hasard (part de positifs : 0,9 % AMLworld, 0,73 % SAML-D, 0,29 % UEMOA)"], ["Précision des 100 et 500 premiers", "part de vrais positifs dans les premières alertes, celles qu'un analyste ouvre"], ["Rappel dans le top 1 %", "part des comptes positifs retrouvés en haut de la liste"], ["Tentatives retrouvées", "part des opérations de blanchiment dont au moins un compte est dans le top 1 %"]];
ind.forEach(([t, d], i) => {
  const y = 1.9 + i * 1.18;
  rect(s, 0.6, y, 12.1, 1.0, C.background2);
  T(s, t, { x: 0.9, y, w: 3.9, h: 1.0, fontSize: 17, bold: true, color: C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: 4.9, y, w: 7.6, h: 1.0, fontSize: 15, margin: 0, valign: "middle" });
});
s.addNotes("Diapositive de réserve, en cas de question sur les mesures. Les comparaisons se font toujours à longueur de liste égale, sur la même population ; un compte suspect seulement pendant l'entraînement est retiré du test.");

s = contenu("Réserve", -1, "Réserve : les quatre scores sur les trois jeux, en multiple du hasard");
const lab = ["Règle passerelle (03)", "Score du compte (04)", "Score du circuit (05)", "Score combiné (06)"];
s.addChart(pres.charts.BAR, [
  { name: "AMLworld (construction)", labels: lab, values: [1.8, 5.6, 5.1, 7.4] },
  { name: "SAML-D (jamais vu)", labels: lab, values: [4.4, 13.3, 5.3, 13.4] },
], {
  x: 0.6, y: 1.8, w: 7.6, h: 4.9, barDir: "bar", barGrouping: "clustered", chartColors: [H.light, H.blue], ...AX,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFontSize: 12, dataLabelFormatCode: "0.0\" ×\"",
  catAxisLabelFontSize: 13, catAxisOrientation: "maxMin", valAxisHidden: true, valGridLine: { style: "none" }, catGridLine: { style: "none" },
  showLegend: true, legendPos: "b", legendFontSize: 12,
  showTitle: true, title: "Aire précision-rappel au test, en multiple du hasard", titleFontSize: 14, titleColor: H.ink,
});
rect(s, 8.7, 1.95, 4.0, 2.9, C.background2);
T(s, [
  { text: "Scénario UEMOA, à part :", options: { bold: true, color: C.text2, breakLine: true } },
  { text: "règle 0,6 × · compte 78 × · circuit 62 × · combiné 134 ×", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Ces chiffres sont gonflés par les trois défauts du générateur ; ils ne se comparent pas aux deux autres jeux.", options: { color: C.accent3, italic: true } },
], { x: 9.0, y: 2.2, w: 3.4, h: 4.2, fontSize: 15, margin: 0 });
s.addNotes("En cas de question sur la comparaison entre jeux. Le combiné est le meilleur sur AMLworld ; sur SAML-D, il égale le compte seul sur le classement d'ensemble. Le scénario UEMOA est mis à part : ses chiffres sont gonflés par les défauts du générateur.");

s = contenu("Réserve", -1, "Réserve : un dossier d'alertes sur AMLworld");
s.addImage({ path: FIG + "06_dossier_2.png", x: 0.6, y: 1.7, w: 6.4, h: 6.4 * 1099 / 1425, altText: "Dossier 2 sur AMLworld", objectName: nom("figure") });
rect(s, 7.5, 1.85, 5.2, 3.6, C.background2);
T(s, [
  { text: "Dossier 2 : 26 comptes du top 1 %, dont 21 réellement impliqués.", options: { bold: true, color: C.text2, breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Mais la règle « reliés par un virement » est trop large : le premier dossier d'AMLworld compte 496 comptes, dont 74 positifs.", options: { breakLine: true } },
  { text: " ", options: { breakLine: true, fontSize: 8 } },
  { text: "Perspective : regrouper seulement les comptes reliés par un circuit relais.", options: { color: C.accent1, bold: true } },
], { x: 7.8, y: 2.15, w: 4.6, h: 4.3, fontSize: 16, margin: 0 });
s.addNotes("En cas de question sur les dossiers. Un bon exemple : 21 comptes impliqués sur 26. Une limite : la règle de regroupement fait aussi un dossier géant de 496 comptes, inutilisable tel quel.");

s = contenu("Réserve", -1, "Réserve : sources");
const src = [
  ["Données et outils", ["IBM AMLworld HI-Small (Kaggle) ; Altman et al., 2023", "SAML-D (Kaggle) ; Oztas et al., 2023", "AMLGentex (github.com/aidotse/AMLGentex) ; Östman et al., 2025"]],
  ["Calibrage et cas de la zone", ["BCEAO, rapport annuel sur les services financiers numériques dans l'UEMOA, 2024", "CENTIF Sénégal, rapport d'activité 2025 ; CENTIF Côte d'Ivoire, rapport annuel 2025", "GIABA, usage abusif des personnes morales en Afrique de l'Ouest", "OIT, salaire minimum en Côte d'Ivoire ; Banque mondiale, Global Findex"]],
];
src.forEach(([t, items], i) => {
  const x = 0.6 + i * 6.2;
  rect(s, x, 1.9, 5.9, 3.5, C.background2);
  T(s, t, { x: x + 0.3, y: 2.1, w: 5.3, h: 0.45, fontSize: 18, bold: true, color: C.text2, margin: 0 });
  T(s, items.map((it, j) => ({ text: it, options: { bullet: true, breakLine: j < items.length - 1 } })), { x: x + 0.3, y: 2.7, w: 5.3, h: 3.7, fontSize: 15, paraSpaceAfter: 8, margin: 0 });
});
s.addNotes("Liste des sources, pour référence. Les liens complets sont dans le rapport écrit.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("écrit", OUT);
})();
