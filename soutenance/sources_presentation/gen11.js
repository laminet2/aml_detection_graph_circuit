// Présentation du jour J, version 3 (base v1) : « Du compte au circuit »
const pptxgen = require("pptxgenjs");
const path = require("path");
const { applyTheme } = require("./apply_theme.js");

const FIG = "C:/Users/latraore/projets/detection_blanchiment/rapport/figures/";
const OUT = "C:/Users/latraore/projets/detection_blanchiment/rapport/presentation_du_compte_au_circuit_v11.pptx";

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
    { placeholder: { options: { name: "title", type: "title", x: 0.8, y: 2.15, w: 6.6, h: 2.0, fontSize: 40, bold: true, color: C.background1, valign: "top", align: "left", margin: 0, fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.8, y: 4.4, w: 6.6, h: 0.5, fontSize: 18, color: C.accent1, valign: "top", align: "left", margin: 0 }, text: "" } },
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
let ANIM = null;
const anim = (step, mode, eff, order = 0) => { ANIM = step == null ? null : `A|${step}|${mode}|${eff}|${order}`; };
const nom = (s) => ANIM ? `${ANIM}|${s}-${++n}` : `${s}-${++n}`;
const T = (slide, text, o) => slide.addText(text, { isTextBox: true, fontSize: 16, color: C.text1, valign: "top", objectName: nom("texte"), ...o });
// motif : un « compte », cercle numéroté
const pastille = (slide, x, y, label, fill = C.accent1, d = 0.55) => {
  slide.addShape(pres.shapes.OVAL, { x, y, w: d, h: d, fill: { color: fill }, line: { color: fill }, objectName: nom("pastille") });
  slide.addText(label, { isTextBox: true, x, y, w: d, h: d, align: "center", valign: "middle", fontSize: 16, bold: true, color: C.background1, margin: 0, objectName: nom("pastille-texte") });
};
const carte = (slide, x, y, w, h, fill = C.background2) =>
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, shadow: { type: "outer", color: "14213D", opacity: 0.14, blur: 10, offset: 3, angle: 90 }, objectName: nom("carte") });
const stat = (slide, x, y, w, chiffre, legende, couleur = C.accent1) => {
  T(slide, chiffre, { x, y, w, h: 1.0, fontSize: 54, bold: true, color: couleur, fontFace: THEME.headFontFace, margin: 0 });
  T(slide, legende, { x, y: y + 1.05, w, h: 0.9, fontSize: 15, color: C.text1, margin: 0 });
};
const image = (slide, f, x, y, w, ratio, alt) => slide.addImage({ path: FIG + f, x, y, w, h: w * ratio, altText: alt, objectName: nom("figure") });
const contenu = (section, titre) => { const s = pres.addSlide({ masterName: "CONTENU", sectionTitle: section }); s.addText(titre, { placeholder: "title" }); return s; };
pres.defineSlideMaster({
  title: "CONCLUSION_SOMBRE",
  background: { color: HEX.navy },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: 0.7, y: 0.7, w: 6.3, h: 2.5, fontSize: 34, bold: true, color: C.background1, valign: "bottom", align: "left", fontFace: THEME.headFontFace }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: 0.7, y: 3.45, w: 6.3, h: 2.9, fontSize: 18, color: C.background2, valign: "top", align: "left" }, text: "" } },
  ],
});
const fleche = (slide, x, y, w) => slide.addShape(pres.shapes.LINE, { x, y, w, h: 0, line: { color: C.accent3, width: 2, endArrowType: "triangle" }, objectName: nom("fleche") });

// ---------- 1. Titre ----------
pres.addSection({ title: "Ouverture" });
let s = pres.addSlide({ masterName: "TITRE_SOMBRE", sectionTitle: "Ouverture" });
s.addImage({ path: path.join(__dirname, "logo_dit_officiel.png"), x: 0.8, y: 0.55, w: 3.0, h: 3.0 * 91 / 320, altText: "Logo officiel du Dakar Institute of Technology", objectName: nom("logo-dit") });
T(s, "CERTIFICAT EN DATA SCIENCE", { x: 0.8, y: 1.7, w: 6.6, h: 0.4, fontSize: 13, bold: true, color: C.accent1, charSpacing: 3, margin: 0, valign: "middle" });
s.addText([
  { text: "Du compte au circuit", options: { fontSize: 46, breakLine: true } },
  { text: "Détecter le blanchiment d'argent sans exemples étiquetés", options: { fontSize: 26, bold: false, color: C.background2 } },
], { placeholder: "title" });
s.addText("Application aux établissements financiers de l'UEMOA", { placeholder: "body" });
T(s, "Présenté par", { x: 0.8, y: 5.45, w: 6.6, h: 0.35, fontSize: 13, color: C.accent3, margin: 0 });
T(s, [
  { text: "Mouhamed Dia", options: { bold: true } },
  { text: "   ·   ", options: { color: C.accent1, bold: true } },
  { text: "Lamine Traore", options: { bold: true } },
], { x: 0.8, y: 5.8, w: 6.6, h: 0.5, fontSize: 22, color: C.background1, margin: 0, fontFace: THEME.headFontFace });
T(s, "Décembre 2026", { x: 0.8, y: 6.55, w: 6.6, h: 0.35, fontSize: 13, color: C.accent3, margin: 0 });

// Illustration : un réseau de comptes, dont un circuit qui revient à son point de départ
const seg = (x1, y1, x2, y2, o) => {
  const flipH = x2 < x1, flipV = y2 < y1;
  s.addShape(pres.shapes.LINE, { x: Math.min(x1, x2), y: Math.min(y1, y2), w: Math.max(Math.abs(x2 - x1), 0.001), h: Math.max(Math.abs(y2 - y1), 0.001),
    flipH: flipH !== flipV ? (flipH && !flipV) : flipH, flipV: flipH !== flipV ? (!flipH && flipV) : flipV, line: o, objectName: nom("lien") });
};
const raccourcir = (a, b, r1, r2) => {
  const dx = b[0] - a[0], dy = b[1] - a[1], L = Math.hypot(dx, dy);
  return [a[0] + dx * r1 / L, a[1] + dy * r1 / L, b[0] - dx * r2 / L, b[1] - dy * r2 / L];
};
const G = { A: [8.1, 1.2], B: [9.4, 0.8], C: [11.0, 1.1], D: [12.4, 0.9], E: [8.3, 2.5], F: [12.0, 2.2], Gg: [7.9, 4.3],
  H: [12.5, 3.8], I: [8.5, 5.9], J: [10.2, 6.4], K: [11.9, 5.7], M: [12.6, 6.6] };
const P = [[9.1, 3.55], [10.2, 2.45], [11.3, 3.35], [11.0, 4.75], [9.7, 4.95]];
const gris = [["A","B"],["B","C"],["C","D"],["D","F"],["A","E"],["E","Gg"],["Gg","I"],["I","J"],["J","K"],["K","H"],["H","F"],["K","M"]];
const versP = [["B",1],["C",1],["F",2],["H",2],["E",0],["I",4],["J",4],["K",3]];
anim(1, "auto", "fondu", 0);
gris.forEach(([a, b]) => seg(...G[a], ...G[b], { color: HEX.grey, width: 1, transparency: 55 }));
versP.forEach(([a, i]) => seg(...G[a], ...P[i], { color: HEX.grey, width: 1, transparency: 55 }));
P.forEach((p, i) => {
  anim(2, "auto", "fondu", i + 1);
  const q = P[(i + 1) % P.length];
  const r1 = i === 0 ? 0.25 : 0.17, r2 = (i + 1) % P.length === 0 ? 0.3 : 0.22;
  seg(...raccourcir(p, q, r1, r2), { color: HEX.orange, width: 2.75, endArrowType: "triangle" });
});
anim(1, "auto", "fondu", 0);
Object.values(G).forEach(([x, y]) => s.addShape(pres.shapes.OVAL, { x: x - 0.11, y: y - 0.11, w: 0.22, h: 0.22, fill: { color: C.accent3, transparency: 25 }, line: { color: C.accent3, transparency: 25 }, objectName: nom("compte") }));
P.forEach(([x, y], i) => {
  anim(2, "auto", "fondu", i);
  const d = i === 0 ? 0.42 : 0.3;
  s.addShape(pres.shapes.OVAL, { x: x - d / 2, y: y - d / 2, w: d, h: d, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: nom("compte-circuit") });
});
anim(2, "auto", "fondu", 0);
s.addShape(pres.shapes.OVAL, { x: P[0][0] - 0.4, y: P[0][1] - 0.4, w: 0.8, h: 0.8, fill: { color: C.accent1, transparency: 100 }, line: { color: C.accent1, width: 1.25, transparency: 40 }, objectName: nom("anneau") });
T(s, "un compte", { x: 7.95, y: 3.98, w: 1.0, h: 0.3, fontSize: 12, italic: true, color: C.accent3, margin: 0, align: "right" });
anim(2, "auto", "fondu", 6);
T(s, "le circuit", { x: 9.6, y: 3.5, w: 1.3, h: 0.35, fontSize: 13, italic: true, bold: true, color: C.accent1, margin: 0, align: "center" });
const chemin = (pts) => pts.map(([x, y]) => `${((x - pts[0][0]) / W).toFixed(4)},${((y - pts[0][1]) / 7.5).toFixed(4)}`).join(";");
anim(3, "auto", "boucle~" + chemin([...P, P[0]]), 0);
s.addShape(pres.shapes.OVAL, { x: P[0][0] - 0.12, y: P[0][1] - 0.12, w: 0.24, h: 0.24, fill: { color: "F2B134" }, line: { color: C.background1, width: 1.5 }, objectName: nom("piece") });
anim(null);
s.addNotes("Bonjour. Nous sommes Mouhamed Dia et Lamine Traore, et notre projet de certificat au Dakar Institute of Technology porte sur une question simple : peut-on repérer le blanchiment d'argent quand on n'a presque aucun exemple confirmé pour apprendre ? C'est la situation de la plupart des établissements de l'UEMOA. Notre réponse tient dans l'image à droite : un compte, seul, paraît ordinaire ; c'est le circuit de l'argent qui passe par lui, ici une boucle qui revient à son point de départ, qui le trahit.");

// ---------- 2. Le problème ----------
pres.addSection({ title: "Le problème" });
s = contenu("Le problème", "Il faut déclarer, sans presque aucun exemple étiqueté");
const chaine = [["Opération suspecte", "repérée par l'établissement"], ["Déclaration de soupçon", "envoyée à la CENTIF"], ["Enquête, justice", "hors de l'établissement"], ["Blanchiment confirmé ?", "issue rarement connue"]];
chaine.forEach(([t, d], i) => {
  anim(1, "auto", "fondu", i * 2);
  const x = 0.6 + i * 3.12, fin = i === 3;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y: 1.7, w: 2.75, h: 1.6, rectRadius: 0.12, fill: { color: fin ? C.background1 : C.background2 }, line: { color: fin ? C.accent1 : C.background2, width: fin ? 2 : 1, dashType: fin ? "dash" : "solid" }, objectName: nom("etape") });
  T(s, t, { x: x + 0.2, y: 1.85, w: 2.35, h: 0.7, fontSize: 19, bold: true, color: fin ? C.accent1 : C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: x + 0.2, y: 2.6, w: 2.35, h: 0.55, fontSize: 15, margin: 0 });
  anim(1, "auto", "fondu", i * 2 + 1);
  if (i < 3) fleche(s, x + 2.8, 2.5, 0.27);
});
anim(2, "clic", "fondu", 0);
T(s, "Déclarations rares, issue rarement connue : une méthode supervisée n'a presque rien pour apprendre.", { x: 0.6, y: 3.75, w: 12.1, h: 0.6, fontSize: 19, color: C.text1, margin: 0, valign: "middle" });
anim(3, "clic", "monte", 0);
carte(s, 0.6, 4.75, 12.1, 1.95, C.text2);
T(s, "LA QUESTION DU PROJET", { x: 1.0, y: 4.98, w: 11.3, h: 0.35, fontSize: 13, bold: true, color: C.accent1, charSpacing: 3, margin: 0 });
T(s, "Peut-on classer les comptes, du plus suspect au moins suspect, sans exemples étiquetés ?", { x: 1.0, y: 5.38, w: 11.3, h: 1.1, fontSize: 26, bold: true, color: C.background1, fontFace: THEME.headFontFace, margin: 0, valign: "top" });
anim(null);
s.addNotes("Dans l'UEMOA, chaque établissement doit repérer les opérations suspectes et les déclarer à la CENTIF. Mais la chaîne s'arrête avant l'étiquette : l'établissement déclare, l'enquête se passe ailleurs, et il apprend rarement si c'était vraiment du blanchiment. Les déclarations sont rares, une déclaration n'est pas une condamnation, et les cas confirmés sont trop peu nombreux. Une méthode supervisée, qui apprend sur des exemples confirmés, n'a donc presque rien pour apprendre. D'où notre question : peut-on classer les comptes sans ces exemples ?");

// ---------- 3. L'idée ----------
s = contenu("Le problème", "L'idée : le circuit trahit ce qu'un compte cache");
anim(1, "clic", "fondu", 0);
carte(s, 0.6, 1.5, 5.75, 2.35);
T(s, "En regardant un seul compte", { x: 0.85, y: 1.65, w: 5.3, h: 0.4, fontSize: 18, bold: true, color: C.accent3, margin: 0 });
T(s, [
  { text: "on voit ses entrées, ses sorties, ses montants, son rythme", options: { bullet: true, breakLine: true } },
  { text: "un relais ressemble à un client ordinaire : il reçoit, puis il envoie", options: { bullet: true, breakLine: true } },
  { text: "on ne sait ni d'où vient l'argent, ni où il finit", options: { bullet: true } },
], { x: 0.85, y: 2.1, w: 5.3, h: 1.65, fontSize: 15, paraSpaceAfter: 4, margin: 0 });
anim(2, "clic", "fondu", 0);
carte(s, 0.6, 4.05, 5.75, 2.35, C.text2);
T(s, "En suivant le circuit", { x: 0.85, y: 4.2, w: 5.3, h: 0.4, fontSize: 18, bold: true, color: C.accent1, margin: 0 });
T(s, [
  { text: "on voit le trajet : d'où vient l'argent, par où il passe, s'il revient", options: { bullet: true, breakLine: true } },
  { text: "le même montant qui traverse plusieurs comptes ressort, même si chaque compte paraît banal", options: { bullet: true } },
], { x: 0.85, y: 4.65, w: 5.3, h: 1.65, fontSize: 15, paraSpaceAfter: 4, color: C.background1, margin: 0 });
image(s, "05_premiere_alerte.png", 6.65, 1.45, 6.1, 746 / 1054, "Cycle de cinq comptes sur AMLworld");
T(s, "AMLworld : 14 546,79 $ font le tour de 5 comptes en deux jours", { x: 6.65, y: 5.85, w: 6.1, h: 0.4, fontSize: 12, color: C.accent3, italic: true });
anim(3, "clic", "monte", 0);
T(s, "D'où la méthode : d'abord le compte, puis le circuit.", { x: 0.6, y: 6.5, w: 12.1, h: 0.4, fontSize: 16, bold: true, color: C.text2, margin: 0 });
anim(null);
s.addNotes("Pourquoi le circuit ? Quand on regarde un compte seul, on voit ses entrées et ses sorties. Un compte relais, lui, reçoit puis envoie, comme beaucoup de clients ordinaires : pris seul, il passe inaperçu. Ce qu'on ne voit pas, c'est d'où vient l'argent et où il finit. Le circuit, lui, le montre. Voici un exemple réel tiré des données : le même montant, 14 546,79 dollars, passe par cinq comptes et revient à son point de départ en deux jours. Chaque compte a l'air ordinaire ; le circuit, non.");

// ---------- 4. Les données ----------
pres.addSection({ title: "La méthode" });
s = contenu("La méthode", "Trois jeux de données, dont un scénario calé sur l'UEMOA");
const jeux = [
  ["1", "AMLworld (IBM)", "Construire", "5,1 M de virements simulés", C.accent3],
  ["2", "SAML-D", "Prouver", "9,5 M de transactions, 17 schémas", C.accent2],
  ["3", "Scénario UEMOA", "Éprouver", "1,2 M d'opérations en FCFA", C.accent1],
];
jeux.forEach(([k, nomj, role, txt, col], i) => {
  const y = 1.55 + i * 1.5;
  carte(s, 0.6, y, 5.5, 1.3);
  pastille(s, 0.85, y + 0.33, k, col, 0.62);
  T(s, [{ text: nomj + "  ", options: { bold: true, color: C.text2 } }, { text: role, options: { bold: true, color: col } }], { x: 1.7, y: y + 0.2, w: 4.2, h: 0.4, fontSize: 19, margin: 0 });
  T(s, txt, { x: 1.7, y: y + 0.68, w: 4.2, h: 0.4, fontSize: 15, margin: 0 });
});
T(s, "Données publiques uniquement.\nLes étiquettes servent à mesurer, jamais à scorer.", { x: 0.6, y: 6.1, w: 5.5, h: 0.65, fontSize: 14, bold: true, color: C.text2, margin: 0 });
carte(s, 6.45, 1.55, 6.25, 5.2, C.text2);
T(s, "Le scénario UEMOA, calibré sur des chiffres publics", { x: 6.75, y: 1.75, w: 5.7, h: 0.45, fontSize: 19, bold: true, color: C.accent1, margin: 0 });
const calib = [
  ["30 000 comptes", "70,9 % en e-money (BCEAO)"],
  ["75 000 FCFA", "salaire médian = SMIG (OIT)"],
  ["18 220 FCFA", "virement moyen (BCEAO)"],
  ["4 M FCFA", "plafond d'un portefeuille (BCEAO)"],
  ["300 agents", "de mobile money, 2 500 commerçants"],
  ["60 réseaux", "de blanchiment, cas CENTIF et GIABA"],
];
calib.forEach(([v, l], i) => {
  const x = 6.75 + (i % 2) * 2.95, y = 2.55 + Math.floor(i / 2) * 1.38;
  T(s, v, { x, y, w: 2.8, h: 0.5, fontSize: 24, bold: true, color: C.background1, fontFace: THEME.headFontFace, margin: 0 });
  T(s, l, { x, y: y + 0.52, w: 2.8, h: 0.7, fontSize: 15, color: C.background2, margin: 0 });
});
s.addNotes("Aucun jeu réel de transactions de l'UEMOA n'est public. Nous avons donc utilisé trois jeux, chacun avec un rôle : AMLworld pour construire, SAML-D, jamais vu, pour prouver, et un scénario inspiré de l'UEMOA pour éprouver. Ce scénario, nous l'avons généré avec un outil public, AMLGentex, en le calant sur des chiffres publics : 30 000 comptes dont 71 % en monnaie électronique, un salaire médian égal au SMIG ivoirien, un virement moyen de 18 220 FCFA selon la BCEAO, le plafond de 4 millions d'un portefeuille. Nous y avons mis des agents de mobile money, des commerçants et des versements réguliers, qui ressemblent à du blanchiment sans en être. Et 60 réseaux de blanchiment, copiés de cas publiés par les CENTIF et le GIABA. Le tout sur 112 jours simulés, et chaque réglage a été écrit, avec sa source, avant la génération. AMLworld a été regardé à chaque étape de la construction ; SAML-D n'a jamais été vu avant le gel de la méthode.");
// ---------- 4 bis. La scène UEMOA (illustration isométrique, Figma) ----------
s = contenu("La méthode", "Le scénario UEMOA : une petite économie simulée");
const ISO = path.join(__dirname, "iso", "crop");
const scene = (f, step, mode, eff, order) => { anim(step, mode, eff, order); s.addImage({ path: path.join(ISO, f), x: 0.45, y: 1.45, w: 7.7, h: 7.7 / 1.415, altText: "Scène isométrique : " + f.replace(".png", ""), objectName: nom("scene") }); };
scene("01-sol.png", 1, "auto", "fondu", 0);
const legende = [
  ["02-banque.png", HEX.navy, "8 736 comptes bancaires", "29 % des comptes"],
  ["03-agent.png", HEX.orange, "300 agents de mobile money", "faux suspects : très nombreux clients"],
  ["04-commerce.png", "8FB1EA", "2 500 commerçants", "reçoivent de nombreux clients"],
  ["05-portefeuilles.png", HEX.blue, "21 264 portefeuilles électroniques", "71 % des comptes (BCEAO)"],
];
legende.forEach(([f, col, t, d], i) => {
  const step = i + 2, y = 1.55 + i * 1.02;
  scene(f, step, "clic", "monte", 0);
  anim(step, "clic", "fondu", 1);
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.55, y: y + 0.08, w: 0.34, h: 0.34, rectRadius: 0.06, fill: { color: col }, line: { color: col }, objectName: nom("pastille") });
  T(s, t, { x: 9.05, y, w: 3.75, h: 0.45, fontSize: 17, bold: true, color: C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: 9.05, y: y + 0.45, w: 3.75, h: 0.45, fontSize: 14, color: C.text1, margin: 0 });
});
for (let i = 1; i <= 5; i++) scene(`06-fleche-${i}.png`, 6, "clic", "fondu", i);
scene("07-noeuds.png", 6, "clic", "fondu", 0);
const isoPt = ([x, y]) => { const X = 720 + (x - y) * 52 * 0.866, Y = 150 + (x + y) * 26 - 0.02 * 52 + 70; return [0.45 + (1.5 * X - 358) / 1681 * 7.7, 1.45 + (1.5 * Y - 146) / 1188 * (7.7 / 1.415)]; };
const routeIso = [[3.7, 7.3], [5.9, 4.6], [9.4, 4.1], [10.2, 6.5], [6.6, 8.3]].map(isoPt);
anim(7, "auto", "boucle~" + chemin([...routeIso, routeIso[0]]), 0);
s.addShape(pres.shapes.OVAL, { x: routeIso[0][0] - 0.11, y: routeIso[0][1] - 0.11, w: 0.22, h: 0.22, fill: { color: "F2B134" }, line: { color: C.background1, width: 1.5 }, objectName: nom("piece") });
anim(6, "clic", "fondu", 6);
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 8.45, y: 5.72, w: 4.35, h: 1.0, rectRadius: 0.1, fill: { color: C.text2 }, line: { color: C.text2 }, objectName: nom("carte") });
T(s, "60 réseaux de blanchiment", { x: 8.7, y: 5.8, w: 3.95, h: 0.42, fontSize: 17, bold: true, color: C.accent1, margin: 0, valign: "middle" });
T(s, "cachés parmi eux, copiés de cas CENTIF et GIABA", { x: 8.7, y: 6.22, w: 3.95, h: 0.42, fontSize: 14, color: C.background1, margin: 0 });
anim(null);
s.addNotes("Voici, en image, ce que nous avons simulé. Une petite économie en FCFA : des comptes bancaires, et surtout des portefeuilles électroniques, 71 % des comptes comme dans les chiffres de la BCEAO. Des agents de mobile money, qui reçoivent et versent de l'argent à de très nombreux clients : ils ressemblent à des blanchisseurs sans en être, c'est un piège volontaire. Des commerçants, qui reçoivent de nombreux clients. Et cachés parmi tous ces comptes, 60 réseaux de blanchiment, dont les formes sont copiées de cas publiés par les CENTIF et le GIABA, comme cette boucle où l'argent revient à son point de départ. Nous avons choisi les formes et leur nombre ; le générateur, AMLGentex, a construit les circuits.");

// ---------- 5. Suivre l'argent ----------
s = contenu("La méthode", "Étape 1 : suivre l'argent de compte en compte");
const fcfa = (m) => m.toLocaleString("fr-FR").replace(/\u202f|\u00a0/g, " ");
T(s, "Exemple schématique, montants en FCFA", { x: 8.2, y: 1.52, w: 4.5, h: 0.35, fontSize: 12, italic: true, color: C.accent3, align: "right", margin: 0 });
T(s, "Premier entré, premier sorti : chaque compte est une file d'attente.", { x: 0.6, y: 1.5, w: 8.0, h: 0.45, fontSize: 19, bold: true, color: C.text2, margin: 0 });
const tx0 = 1.7, tx1 = 9.3, ty = 2.6, th = 1.1, sc = (tx1 - tx0) / 180000;
anim(1, "auto", "fondu", 0);
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: tx0 - 0.12, y: ty - 0.14, w: tx1 - tx0 + 0.24, h: th + 0.28, rectRadius: 0.16, fill: { color: C.background2 }, line: { color: C.accent3, width: 1.25 }, objectName: nom("compte") });
T(s, "Compte B", { x: tx0 - 0.12, y: ty + th + 0.22, w: 2.0, h: 0.35, fontSize: 14, bold: true, color: C.accent3, margin: 0 });
anim(2, "clic", "fondu", 0);
s.addShape(pres.shapes.LINE, { x: 0.6, y: ty + th / 2, w: tx0 - 0.85, h: 0, line: { color: C.accent3, width: 2, endArrowType: "triangle" }, objectName: nom("fleche") });
T(s, "entrées", { x: 0.55, y: ty + th / 2 - 0.42, w: 1.0, h: 0.3, fontSize: 13, color: C.accent3, margin: 0 });
let xr = tx1;
[["lundi", 100000, C.accent2], ["mardi", 50000, "5B8FE3"], ["mercredi", 30000, "8FB1EA"]].forEach(([jour, m, col], i) => {
  const w = m * sc; xr -= w;
  anim(2, "clic", "monte", 1 + i * 2);
  s.addShape(pres.shapes.RECTANGLE, { x: xr, y: ty, w: w - 0.05, h: th, fill: { color: col }, line: { color: C.background1, width: 1.5 }, objectName: nom("depot") });
  const wl = jour === "mardi" ? (tx1 - 120000 * sc) - xr - 0.08 : w - 0.05;
  T(s, [{ text: fcfa(m), options: { bold: true, breakLine: true } }, { text: jour }], { x: xr, y: ty, w: wl, h: th, fontSize: 15, color: C.background1, align: "center", valign: "middle", margin: 0 });
});
anim(3, "clic", "fondu", 0);
const xs = tx1 - 120000 * sc;
s.addShape(pres.shapes.RECTANGLE, { x: xs - 0.03, y: ty - 0.07, w: tx1 - xs + 0.03, h: th + 0.14, fill: { color: C.accent1, transparency: 100 }, line: { color: C.accent1, width: 3 }, objectName: nom("cadre-sortie") });
s.addShape(pres.shapes.LINE, { x: tx1 + 0.2, y: ty + th / 2, w: 1.75, h: 0, line: { color: C.accent1, width: 3, endArrowType: "triangle" }, objectName: nom("fleche-sortie") });
T(s, [{ text: "Sortie jeudi", options: { breakLine: true } }, { text: fcfa(120000), options: { bold: true } }], { x: tx1 + 0.2, y: ty - 0.55, w: 2.4, h: 0.7, fontSize: 15, color: C.accent1, margin: 0 });
anim(3, "clic", "fondu", 2);
T(s, "reliée à 100 000 de lundi + 20 000 de mardi", { x: xs, y: ty + th + 0.22, w: tx1 - xs, h: 0.35, fontSize: 15, bold: true, color: C.accent1, align: "right", margin: 0 });
anim(4, "clic", "monte", 0);
carte(s, 0.6, 4.85, 12.1, 1.35, C.text2);
T(s, "LA RÈGLE PASSERELLE (NOTEBOOK 03)", { x: 0.9, y: 4.98, w: 11.5, h: 0.32, fontSize: 12, bold: true, color: C.accent1, charSpacing: 2, margin: 0 });
T(s, "Une entrée est un « relais » si au moins 50 % ressort dans le délai médian (120 h sur AMLworld). C'est la règle qu'un analyste écrirait à la main : notre point de comparaison.", { x: 0.9, y: 5.32, w: 11.5, h: 0.8, fontSize: 16, color: C.background1, margin: 0 });
anim(4, "clic", "fondu", 2);
T(s, "Sur AMLworld : 72,7 % des entrées ne ressortent pas du tout ; 25,4 % ressortent en entier.", { x: 0.6, y: 6.35, w: 12.1, h: 0.4, fontSize: 14, italic: true, color: C.accent3, margin: 0 });
anim(null);
s.addNotes("Première étape : relier les sorties aux entrées. On traite chaque compte comme une file d'attente : premier entré, premier sorti. Sur ce schéma, le compte B reçoit 100 000 lundi, 50 000 mardi et 30 000 mercredi. Jeudi, il envoie 120 000. Cette sortie vide d'abord l'entrée la plus ancienne, les 100 000 de lundi, puis prend 20 000 sur celle de mardi. On sait donc, pour chaque somme reçue, quelle part ressort et en combien de temps. La règle passerelle dit : une entrée dont au moins la moitié ressort dans le délai médian est un relais. C'est la règle qu'un analyste écrirait à la main ; c'est notre point de comparaison. Sur AMLworld, près des trois quarts des entrées ne ressortent pas du tout.");

// ---------- 6. Score du compte ----------
s = contenu("La méthode", "Étape 2 : ce compte est-il rare parmi ses pairs ?");
const fam = [["Activité", "nombre, montants"], ["Passage", "part qui ressort, délai"], ["Contreparties", "combien de comptes"], ["Montants", "ronds, semblables"], ["Temps", "nuit, week-end"], ["Moyens", "espèces, devises"]];
fam.forEach(([t, d], i) => {
  const x = 0.6 + i * 2.03;
  anim(1, "auto", "fondu", i);
  carte(s, x, 1.5, 1.88, 1.05);
  T(s, t, { x: x + 0.15, y: 1.6, w: 1.6, h: 0.38, fontSize: 16, bold: true, color: C.text2, margin: 0 });
  T(s, d, { x: x + 0.15, y: 1.98, w: 1.6, h: 0.5, fontSize: 14, margin: 0 });
});
anim(1, "auto", "fondu", 6);
T(s, "21 variables en 6 familles. Pour chacune, on compare le compte à des comptes semblables : ses pairs.", { x: 0.6, y: 2.72, w: 12.1, h: 0.42, fontSize: 16, color: C.text1, margin: 0 });
// schéma : distribution des pairs pour une variable
const ax0 = 0.95, ax1 = 7.95, ay = 5.85, vx = (v) => ax0 + v * (ax1 - ax0) / 14, d = 0.2;
anim(2, "clic", "fondu", 0);
T(s, "Schéma : chaque point est un compte pair", { x: 0.6, y: 3.3, w: 5.0, h: 0.3, fontSize: 12, italic: true, color: C.accent3, margin: 0 });
s.addShape(pres.shapes.LINE, { x: ax0 - 0.2, y: ay, w: ax1 - ax0 + 0.45, h: 0, line: { color: C.accent3, width: 1.25 }, objectName: nom("axe") });
[0, 1, 2, 3, 4, 5, 14].forEach((v) => T(s, String(v), { x: vx(v) - 0.25, y: ay + 0.05, w: 0.5, h: 0.28, fontSize: 12, color: C.accent3, align: "center", margin: 0 }));
T(s, "nombre de comptes relais qui lui envoient de l'argent", { x: 0.6, y: ay + 0.32, w: 7.6, h: 0.3, fontSize: 12, color: C.accent3, margin: 0 });
[9, 7, 5, 3, 2, 1].forEach((nb, v) => {
  anim(2, "clic", "fondu", 1 + v);
  for (let k = 0; k < nb; k++) s.addShape(pres.shapes.OVAL, { x: vx(v) - d / 2, y: ay - 0.08 - d - k * 0.24, w: d, h: d, fill: { color: C.accent3, transparency: 20 }, line: { color: C.accent3, transparency: 20 }, objectName: nom("pair") });
});
anim(3, "clic", "monte", 0);
s.addShape(pres.shapes.OVAL, { x: vx(14) - 0.15, y: ay - 0.08 - 0.3, w: 0.3, h: 0.3, fill: { color: C.accent1 }, line: { color: C.accent1 }, objectName: nom("notre-compte") });
T(s, "notre compte : 14", { x: vx(14) - 1.6, y: ay - 0.85, w: 1.9, h: 0.35, fontSize: 14, bold: true, color: C.accent1, align: "right", margin: 0 });
anim(3, "clic", "fondu", 2);
T(s, [{ text: "0,04 %", options: { bold: true, fontSize: 30, fontFace: THEME.headFontFace, breakLine: true } }, { text: "de ses pairs en font autant", options: { fontSize: 15 } }], { x: 4.3, y: 3.55, w: 3.7, h: 1.05, color: C.accent1, align: "right", margin: 0 });
anim(3, "clic", "fondu", 3);
T(s, "Plus cette part est petite, plus le compte gagne de points de rareté.", { x: 0.6, y: 6.5, w: 7.6, h: 0.4, fontSize: 15, bold: true, color: C.text2, margin: 0 });
anim(4, "clic", "monte", 0);
carte(s, 8.75, 3.3, 3.95, 2.85, C.text2);
T(s, "Une raison écrite en clair", { x: 9.0, y: 3.5, w: 3.45, h: 0.4, fontSize: 16, bold: true, color: C.accent1, margin: 0 });
T(s, "« voit revenir son argent après un circuit (2 fois) : moins de 0,01 % de ses pairs en font autant ; reçoit de 14 comptes qui font eux-mêmes passer l'argent : seuls 0,04 % de ses pairs en font autant »", { x: 9.0, y: 3.95, w: 3.45, h: 2.05, fontSize: 15, italic: true, color: C.background1, margin: 0 });
anim(null);
s.addNotes("Deuxième étape : un portrait de chaque compte, 21 variables en six familles. Pour chaque variable, on compare le compte à des comptes semblables, ses pairs. Prenons une variable : le nombre de comptes relais qui lui envoient de l'argent. La plupart des pairs en ont zéro, un ou deux. Notre compte en a 14 : seuls 0,04 % de ses pairs en font autant. Plus cette part est petite, plus le compte gagne de points de rareté ; un compte rare sur plusieurs variables à la fois monte en tête. Et chaque alerte vient avec ses raisons écrites en clair, comme celle-ci, tirée des données. Le dessin des points est schématique ; le 14 et le 0,04 % sont réels.");

// ---------- 7. Étape 3 : le circuit ----------
s = contenu("La méthode", "Étape 3 : regarder le circuit qui passe par le compte");
image(s, "05_chaine_la_plus_longue.png", 1.65, 1.35, 10.0, 498 / 1541, "La plus longue chaîne de relais du test AMLworld");
T(s, "9 des 10 comptes de cette chaîne étaient déjà repérés un par un par le score du compte : le circuit les relie en un seul trajet.", { x: 0.6, y: 4.7, w: 12.1, h: 0.45, fontSize: 15, italic: true, color: C.accent3, margin: 0 });
const circ = [["Chemins", "relais en amont et en aval, longueur de la chaîne"], ["Formes", "contreparties relais, cycles qui ramènent l'argent (jusqu'à 6 étapes)"], ["Voisinage", "échanges avec des comptes déjà classés suspects"]];
circ.forEach(([t, d], i) => {
  const x = 0.6 + i * 4.15;
  carte(s, x, 5.25, 3.85, 1.5);
  pastille(s, x + 0.25, 5.45, String(i + 1), C.accent2, 0.5);
  T(s, t, { x: x + 0.9, y: 5.45, w: 2.8, h: 0.5, fontSize: 18, bold: true, color: C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: x + 0.25, y: 6.0, w: 3.45, h: 0.7, fontSize: 14, margin: 0 });
});
s.addNotes("Troisième étape : le circuit. Sur le graphe des virements, on calcule 10 variables en trois familles. Les chemins : ce compte est-il au milieu d'une chaîne de relais, et de quelle longueur ? Les formes : l'argent revient-il en cycle ? Le voisinage : ce compte échange-t-il avec des comptes déjà suspects ? Voici la plus longue chaîne du test : neuf virements de relais en relais, des dizaines de millions de dollars. Le score du compte avait repéré ces comptes un par un ; le circuit montre qu'ils forment un seul trajet.");

// ---------- 8. Étape 4 : combiner ----------
s = contenu("La méthode", "Étape 4 : additionner les deux scores, puis trier");
const flux = [["Suivre l'argent", "liens entrée → sortie"], ["Score du compte", "21 variables"], ["Score du circuit", "10 variables"], ["Score combiné", "compte + circuit"], ["Top 1 %", "avec ses raisons"], ["Dossiers", "comptes reliés"]];
flux.forEach(([t, d], i) => {
  anim(1, "auto", "fondu", i);
  const x = 0.6 + i * 2.05, accent = i === 3;
  carte(s, x, 1.7, 1.8, 1.9, accent ? C.accent1 : C.background2);
  T(s, t, { x: x + 0.1, y: 1.9, w: 1.6, h: 0.8, fontSize: 17, bold: true, align: "center", color: accent ? C.background1 : C.text2, margin: 0, valign: "middle" });
  T(s, d, { x: x + 0.1, y: 2.8, w: 1.6, h: 0.6, fontSize: 14, align: "center", color: accent ? C.background1 : C.text1, margin: 0 });
  if (i < 5) fleche(s, x + 1.82, 2.65, 0.21);
});
anim(2, "clic", "monte", 0);
T(s, [
  { text: "Score combiné", options: { color: C.text2 } },
  { text: "  =  ", options: { color: C.accent1 } },
  { text: "score du compte", options: { color: C.text2 } },
  { text: "  +  ", options: { color: C.accent1 } },
  { text: "score du circuit", options: { color: C.text2 } },
], { x: 0.6, y: 4.3, w: 12.1, h: 0.7, fontSize: 30, bold: true, fontFace: THEME.headFontFace, margin: 0, valign: "middle" });
T(s, "Même unité, des points de rareté : aucun poids réglé sur des étiquettes.", { x: 0.6, y: 5.05, w: 12.1, h: 0.45, fontSize: 16, color: C.accent3, margin: 0 });
anim(3, "clic", "fondu", 0);
carte(s, 0.6, 5.95, 12.1, 0.8, C.text2);
T(s, "Le résultat : un outil de tri pour l'analyste, pas un verdict.", { x: 0.9, y: 5.95, w: 11.6, h: 0.8, fontSize: 18, bold: true, color: C.background1, margin: 0, valign: "middle" });
anim(null);
s.addNotes("Quatrième étape : on additionne les deux scores. Ils sont de même nature, des points de rareté, donc on les additionne simplement, sans régler de poids sur des étiquettes. Le compte est décrit par 21 variables, le circuit par 10. On classe tous les comptes ; l'analyste commence par le premier pour cent, avec les raisons écrites. Et les comptes du haut de la liste reliés par un virement forment des dossiers : on examine un réseau d'un coup. C'est un outil de tri, pas un verdict.");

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
s.addNotes("Sur AMLworld, la combinaison fait mieux que chaque score seul : 7,4 fois le hasard, et 41 vrais blanchisseurs dans les 100 premières alertes. Le graphique montre que le circuit aide sur presque tous les schémas. Mais nous insistons : c'est le jeu sur lequel nous avons construit la méthode. La vraie preuve, c'est la diapositive suivante.");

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

// ---------- 12. SAML-D schéma par schéma ----------
s = contenu("Résultats", "SAML-D : 16 schémas sur 17 au-dessus du hasard");
image(s, "07_rappel_par_schema.png", 0.6, 1.45, 7.6, 815 / 1298, "Comptes retrouvés par schéma sur SAML-D");
T(s, "Hasard : 1 % des comptes de chaque schéma dans le top 1 %", { x: 0.6, y: 6.3, w: 7.6, h: 0.4, fontSize: 12, color: C.accent3, italic: true });
carte(s, 8.6, 1.5, 4.1, 2.0);
T(s, "Bien vus", { x: 8.85, y: 1.65, w: 3.6, h: 0.4, fontSize: 18, bold: true, color: C.accent2, margin: 0 });
T(s, [
  { text: "Surfacturation : 42 %", options: { bullet: true, breakLine: true } },
  { text: "Changement de comportement : 15 %", options: { bullet: true, breakLine: true } },
  { text: "Couches bipartites, cycles : 12 %", options: { bullet: true } },
], { x: 8.85, y: 2.1, w: 3.6, h: 1.85, fontSize: 15, paraSpaceAfter: 6, margin: 0 });
carte(s, 8.6, 3.75, 4.1, 1.6, C.text2);
T(s, "Mal vus : les espèces", { x: 8.85, y: 3.9, w: 3.6, h: 0.4, fontSize: 18, bold: true, color: C.accent1, margin: 0 });
T(s, [
  { text: "Fractionnement (smurfing) : 2 %", options: { bullet: true, breakLine: true } },
  { text: "Retraits d'espèces : 0,7 %", options: { bullet: true } },
], { x: 8.85, y: 4.35, w: 3.6, h: 0.95, fontSize: 15, paraSpaceAfter: 6, color: C.background1, margin: 0 });
T(s, "Pour l'UEMOA : le premier chantier est de relier les espèces à l'agent et au client.", { x: 8.6, y: 5.6, w: 4.1, h: 0.9, fontSize: 16, bold: true, color: C.text2, margin: 0 });
s.addNotes("Regardons SAML-D schéma par schéma. Au hasard, on retrouverait 1 % des comptes de chaque schéma dans le haut de la liste. La méthode fait mieux sur 16 schémas sur 17. Elle voit bien la surfacturation, 42 %, les changements de comportement et les circuits en couches ou en cycle. Ce qui lui échappe, ce sont les espèces : le fractionnement, 2 %, et les retraits, 0,7 %. C'est logique : sans virement, il n'y a pas de circuit à suivre. Pour l'UEMOA, où les espèces dominent, c'est le premier chantier.");

// ---------- 13. Scénario UEMOA ----------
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
 ["85 %", "des réseaux ont au moins un compte dans le top 1 % (compte seul : 76 %)", C.text2],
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

// ---------- 14. Conclusion ----------
pres.addSection({ title: "Conclusion" });
s = pres.addSlide({ masterName: "CONCLUSION_SOMBRE", sectionTitle: "Conclusion" });
s.addText("Le compte repère les suspects, le circuit les fait monter en tête de liste", { placeholder: "title" });
s.addText([
  { text: "Sur SAML-D, jamais vu, sans étiquette : 13 fois mieux que le hasard.", options: { bullet: true, breakLine: true } },
  { text: "Avec le circuit : 52 vrais blanchisseurs dans les 100 premières alertes, contre 19.", options: { bullet: true, breakLine: true } },
  { text: "Un outil de tri pour l'analyste, pas un verdict.", options: { bullet: true, breakLine: true } },
  { text: "À venir : plafond d'un modèle supervisé, montants réalistes dans le scénario UEMOA, essai sur données réelles.", options: { bullet: true, fontSize: 16, color: C.accent3 } },
], { placeholder: "body", paraSpaceAfter: 8 });
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.45, y: 0.7, w: 5.35, h: 5.25, rectRadius: 0.12, fill: { color: C.background1 }, line: { color: C.background1 }, objectName: nom("carte") });
s.addImage({ path: FIG + "06_dossier_2.png", x: 7.6, y: 0.85, w: 5.05, h: 5.05 * 1099 / 1425, altText: "Un dossier d'alertes sur AMLworld", objectName: nom("figure") });
T(s, "Un dossier d'alertes sur AMLworld : 26 comptes du top 1 %, dont 21 réellement impliqués", { x: 7.7, y: 4.85, w: 4.85, h: 0.95, fontSize: 14, bold: true, color: C.text2, margin: 0 });
T(s, "Merci. Questions ?", { x: 0.7, y: 6.4, w: 6.3, h: 0.5, fontSize: 22, bold: true, color: C.accent1, fontFace: THEME.headFontFace, margin: 0 });
s.addNotes("Pour conclure : sans un seul exemple étiqueté, sur un jeu que la méthode n'avait jamais vu, on classe les blanchisseurs 13 fois mieux que le hasard. Ce chiffre vient surtout du portrait du compte ; l'apport du circuit, c'est le haut de la liste : de 19 à 52 vrais blanchisseurs dans les 100 premières alertes. Et le résultat se présente ainsi, en dossiers : ici, 26 comptes reliés, dont 21 réellement impliqués. C'est un outil de tri : l'établissement vérifie avec son KYC et décide. Les suites : mesurer ce qu'on perd sans étiquettes, rendre réalistes les montants du scénario UEMOA, et un essai avec un établissement volontaire. Merci, nous sommes prêts pour vos questions.");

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

s = contenu("Réserve", "Réserve : le contexte de la zone en chiffres");
const st = [["1,59 M", "points de service de mobile money, dont 1,54 M de sous-distributeurs"], ["88 %", "des dépôts de monnaie électronique sont retirés"], ["56,8 %", "de la valeur des transactions e-money vient des dépôts et retraits d'espèces"]];
st.forEach(([c, l], i) => { const x = 0.6 + i * 4.15; carte(s, x, 1.7, 3.85, 2.4); stat(s, x + 0.3, 1.95, 3.3, c, l, i === 2 ? C.accent1 : C.text2); });
T(s, "Source : BCEAO, rapport annuel sur les services financiers numériques dans l'UEMOA, 2024", { x: 0.6, y: 4.3, w: 12.1, h: 0.35, fontSize: 11, color: C.accent3, italic: true });
T(s, "Beaucoup d'espèces, beaucoup d'intermédiaires, de l'argent qui ressort vite : un relais y ressemble à un client ordinaire, d'où l'intérêt de suivre le circuit.", { x: 0.6, y: 4.85, w: 12.1, h: 0.9, fontSize: 17, bold: true, color: C.text2 });
s.addNotes("En cas de question sur le contexte. Ces chiffres expliquent les pièges : de l'argent qui ressort vite et beaucoup d'intermédiaires, comme les agents de mobile money.");

s = contenu("Réserve", "Réserve : les deux versions du scénario UEMOA");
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
  carte(s, x, 1.5, 5.95, 4.2);
  T(s, titre, { x: x + 0.3, y: 1.7, w: 5.35, h: 0.45, fontSize: 18, bold: true, color: i ? C.accent1 : C.text2, margin: 0 });
  T(s, points.map((p, k) => ({ text: p, options: { bullet: true, breakLine: k < points.length - 1 } })),
    { x: x + 0.3, y: 2.3, w: 5.35, h: 3.25, fontSize: 14, paraSpaceAfter: 6, valign: "top", margin: 0 });
});
s.addNotes("Diapositive de réserve, si le jury demande d'où viennent les deux versions du scénario UEMOA. La première avait des indices trop faciles, qui venaient de la façon dont nous avions construit le scénario. Nous avons construit la seconde après avoir vu le résultat de la première : c'est donc un test de sensibilité, pas une preuve indépendante. Ses réglages ont été écrits et validés avant la génération, la méthode n'a pas bougé, et nous n'avons pas pu corriger les montants. Les deux notebooks, 08 et 08b, sont gardés tels quels.");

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
