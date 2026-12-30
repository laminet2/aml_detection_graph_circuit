# Sources de la présentation « Du compte au circuit »

Chaque version du PowerPoint de `rapport/` est produite par un script :
`gen.js` → v1, `gen2.js` → v2, … `gen11.js` → v11, `gen12.js` → v12 (la plus récente).

## Régénérer la v12

```
cd soutenance/sources_presentation
npm install                      # installe pptxgenjs (une seule fois)
node gen12.js                    # écrit rapport/presentation_du_compte_au_circuit_v12.pptx
python anim.py ../../rapport/presentation_du_compte_au_circuit_v12.pptx ../../rapport/presentation_du_compte_au_circuit_v12.pptx
```

`anim.py` ajoute les animations : toute forme dont le nom commence par
`A|étape|clic-ou-auto|effet|ordre|` est animée (effets « fondu » ou « monte »),
et chaque diapo reçoit une transition en fondu. Le fichier doit être fermé dans PowerPoint.

## Fichiers
- `logo_dit_officiel.png` : logo officiel du DIT tel quel, avec son fond vert (https://dit.sn/wp-content/uploads/2023/10/Logo.png, 320 × 91, seule taille publiée), utilisé depuis la v9. `logo_dit.png` : ancienne version détourée (v4 à v8).
- `iso/svg/` : calques de l'illustration isométrique, exportés de Figma
  (fichier « Du compte au circuit — illustrations »).
- `iso/crop/` : les mêmes calques en PNG transparent, recadrés, utilisés par `gen7.js`.
- Les figures de données viennent de `rapport/figures/`.
- Logos de financeurs (AI Hub Sénégal, SENHUB) : retirés à la demande des auteurs en v9 ; seuls restent les fichiers dans `origine_logo/`.
- Effet `boucle~…` d'`anim.py` : une pièce qui fait le tour d'un circuit en continu (trajet de mouvement PowerPoint).
