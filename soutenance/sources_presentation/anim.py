"""Ajoute des animations d'entrée et une transition en fondu à un .pptx produit par pptxgenjs.
Les formes à animer portent un nom « A|étape|clic-ou-auto|effet|ordre|… »."""
import re, sys, zipfile, shutil

GAP, DUR, BOUCLE = 300, 500, 7000  # ms entre deux éléments d'une même étape, durée d'un effet

class Ids:
    def __init__(self): self.n = 2
    def __call__(self): self.n += 1; return self.n

def effet(ids, spid, eff, delay, node_type):
    set_vis = (f'<p:set><p:cBhvr><p:cTn id="{ids()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
               f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr>'
               f'<p:to><p:strVal val="visible"/></p:to></p:set>')
    fade = (f'<p:animEffect transition="in" filter="fade"><p:cBhvr><p:cTn id="{ids()}" dur="{DUR}"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>')
    if eff == "monte":
        preset, sub = 42, 0
        corps = set_vis + fade + (
            f'<p:anim calcmode="lin" valueType="num"><p:cBhvr><p:cTn id="{ids()}" dur="{DUR}" fill="hold"/>'
            f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr>'
            f'<p:tavLst><p:tav tm="0"><p:val><p:strVal val="#ppt_y+.05"/></p:val></p:tav>'
            f'<p:tav tm="100000"><p:val><p:strVal val="#ppt_y"/></p:val></p:tav></p:tavLst></p:anim>')
    else:
        preset, sub = 10, 0
        corps = set_vis + fade
    if eff.startswith("boucle~"):
        pts = [tuple(map(float, q.split(","))) for q in eff.split("~", 1)[1].split(";")]
        chemin = "M 0 0 " + " ".join(f"L {x:.4f} {y:.4f}" for x, y in pts[1:]) + " E"
        motion = (f'<p:par><p:cTn id="{ids()}" presetID="0" presetClass="path" presetSubtype="0" repeatCount="indefinite" fill="hold" grpId="1" nodeType="withEffect">'
                  f'<p:stCondLst><p:cond delay="{delay + DUR}"/></p:stCondLst><p:childTnLst>'
                  f'<p:animMotion origin="layout" path="{chemin}" pathEditMode="relative" ptsTypes="">'
                  f'<p:cBhvr><p:cTn id="{ids()}" dur="{BOUCLE}" fill="hold"/><p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
                  f'<p:attrNameLst><p:attrName>ppt_x</p:attrName><p:attrName>ppt_y</p:attrName></p:attrNameLst></p:cBhvr>'
                  f'<p:rCtr x="0" y="0"/></p:animMotion></p:childTnLst></p:cTn></p:par>')
        entree = (f'<p:par><p:cTn id="{ids()}" presetID="10" presetClass="entr" presetSubtype="0" fill="hold" grpId="0" nodeType="{node_type}">'
                  f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{corps}</p:childTnLst></p:cTn></p:par>')
        return entree + motion
    return (f'<p:par><p:cTn id="{ids()}" presetID="{preset}" presetClass="entr" presetSubtype="{sub}" fill="hold" grpId="0" nodeType="{node_type}">'
            f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>{corps}</p:childTnLst></p:cTn></p:par>')

def timing(cibles):
    """cibles : liste de (étape, mode, effet, ordre, spid, est_forme)."""
    ids = Ids()
    etapes = {}
    for c in cibles: etapes.setdefault(c[0], []).append(c)
    groupes, courant = [], None  # un groupe = un clic (ou le départ automatique)
    for k in sorted(etapes):
        items = sorted(etapes[k], key=lambda c: c[3])
        mode = items[0][1]
        if mode == "clic" or courant is None:
            courant = {"auto_debut": mode == "auto", "sous": []}
            groupes.append(courant)
        courant["sous"].append(items)
    pars = []
    for g in groupes:
        t0, sous_xml = 0, []
        for j, items in enumerate(g["sous"]):
            fin, effets = 0, []
            for n, (k, mode, eff, ordre, spid, _) in enumerate(items):
                d = ordre * GAP
                if j == 0 and n == 0: nt = "afterEffect" if g["auto_debut"] else "clickEffect"
                elif n == 0: nt = "afterEffect"
                else: nt = "withEffect"
                effets.append(effet(ids, spid, eff, d, nt)); fin = max(fin, d + DUR)
            sous_xml.append(f'<p:par><p:cTn id="{ids()}" fill="hold"><p:stCondLst><p:cond delay="{t0}"/></p:stCondLst>'
                            f'<p:childTnLst>{"".join(effets)}</p:childTnLst></p:cTn></p:par>')
            t0 += fin
        cond = '<p:cond delay="indefinite"/>'
        if g["auto_debut"]: cond += '<p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
        pars.append(f'<p:par><p:cTn id="{ids()}" fill="hold"><p:stCondLst>{cond}</p:stCondLst>'
                    f'<p:childTnLst>{"".join(sous_xml)}</p:childTnLst></p:cTn></p:par>')
    bld = "".join(f'<p:bldP spid="{c[4]}" grpId="0" animBg="1"/>' + (f'<p:bldP spid="{c[4]}" grpId="1" animBg="1"/>' if c[2].startswith("boucle~") else "") for c in cibles if c[5])
    return ('<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
            '<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
            + "".join(pars) +
            '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
            '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
            '</p:childTnLst></p:cTn></p:par></p:tnLst>' + (f'<p:bldLst>{bld}</p:bldLst>' if bld else '') + '</p:timing>')

def traiter(xml):
    cibles = []
    for m in re.finditer(r'<p:(sp|pic|cxnSp)>(?:(?!</p:\1>).)*?<p:cNvPr id="(\d+)" name="A\|(\d+)\|(\w+)\|([^|"]+)\|(\d+)\|', xml, re.S):
        typ, spid, k, mode, eff, ordre = m.groups()
        cibles.append((int(k), mode, eff, int(ordre), spid, typ == "sp"))
    trans = '<p:transition spd="med"><p:fade/></p:transition>'
    ajout = trans + (timing(cibles) if cibles else "")
    xml = re.sub(r'<p:transition.*?</p:transition>|<p:timing>.*?</p:timing>', '', xml, flags=re.S)
    if "</p:clrMapOvr>" in xml: xml = xml.replace("</p:clrMapOvr>", "</p:clrMapOvr>" + ajout, 1)
    else: xml = xml.replace("</p:cSld>", "</p:cSld>" + ajout, 1)
    return xml, len(cibles)

src, dst = sys.argv[1], sys.argv[2]
tmp = dst + ".tmp"
with zipfile.ZipFile(src) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
    for it in zi.infolist():
        data = zi.read(it.filename)
        if re.fullmatch(r"ppt/slides/slide\d+\.xml", it.filename):
            xml, n = traiter(data.decode("utf-8"))
            if n: print(it.filename, n, "éléments animés")
            data = xml.encode("utf-8")
        zo.writestr(it, data)
shutil.move(tmp, dst)
