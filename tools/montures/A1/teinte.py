"""Teinte des montures de l'équipe A1 (1.50.3) : cheval, raptor et sanglier.

`Modele` est un `montlib.Model` dont la texture est peinte avec les mêmes peintres, mais :

- les palettes sont remplacées par des teintes plus claires relevées sur les photos (acier gris clair à moyen, cuir brun
  chaud, laiton doré franc) ; les palettes ajoutées ne vivent que le temps de la peinture, montlib n'est pas modifié ;
- le bruit est atténué : chaque face devient un aplat qui suit son dégradé vertical, dont les petits écarts sont réduits et
  les détails francs (rivets, bords, coutures) gardés ; reflet sur la rangée du haut des faces de côté ;
- la rouille est réduite ;
- la luminance est calée par bandes de hauteur (bas, milieu, haut) : un gain par cube selon la hauteur de son centre,
  appliqué en entier à la fourrure et au cuir, à moitié (racine) à l'acier, au laiton et à l'ivoire.

Les lueurs ne sont pas touchées.
"""
import colorsys

import numpy as np

import montlib
from rond_v1 import p_peint  # (enregistre aussi les peintres « peint » et « uni » dans montlib, sans le modifier)

# palettes (du clair au sombre)
PALETTES = {
    "a1_acier": ["#c9c5bd", "#b0aba2", "#96918a", "#7c7872", "#625f5a"],
    "a1_acier_sombre": ["#a29d95", "#8a857e", "#736f69", "#5e5b56", "#4a4844"],
    "a1_acier_clair": ["#dedad2", "#c6c1b8", "#aca79e", "#928d85", "#78746d"],
    "a1_fer": ["#8a857e", "#726e68", "#5d5a55", "#4b4844", "#3a3835"],
    "a1_cuir": ["#b8743f", "#9c6034", "#834f2b", "#6b4023", "#52311b"],
    "a1_cuir_rouge": ["#b65a33", "#9a4a2b", "#803d24", "#68311d", "#4e2516"],
    "a1_laiton": ["#ffe582", "#f7c64e", "#e2a636", "#b98027", "#80581b"],
    "a1_bronze": ["#c98f48", "#ab7539", "#8c5d2f", "#6d4724", "#50331a"],
    "a1_bronze_sombre": ["#9a6a3c", "#805731", "#684628", "#52371f", "#3d2917"],   # articulations des jambes (1.51)
    "a1_bois": ["#b07a4a", "#97663d", "#7f5533", "#68452a", "#513520"],
    "a1_noir": ["#5e5650", "#4c4540", "#3c3632", "#2e2926", "#221e1c"],
    "a1_toile": ["#e2cfa8", "#cfb991", "#b8a17a", "#9d8865", "#806e51"],
    "a1_ivoire": ["#fff6dc", "#f8eac8", "#eedab0", "#dcc496", "#c2a87a"],
    # cheval : robe brun chaud, crinière en plaques gris acier, museau de bois
    "a1_cheval_cou": ["#8e623e", "#7a5233", "#66442a", "#533722", "#412a1a"],
    "a1_cheval_encolure": ["#986a44", "#835939", "#6f4a2f", "#5b3c26", "#472e1d"],
    "a1_cheval_gorge": ["#ae8058", "#986e4a", "#825c3d", "#6b4b31", "#553b26"],
    "a1_crin": ["#b6b3ad", "#9e9b95", "#87847e", "#716e69", "#5b5955"],
    "a1_museau_bois": ["#bc8c5c", "#a4784e", "#8c6542", "#735237", "#5a402b"],
    # sanglier : fourrure brun moyen, tête brun gris, groin beige rosé
    "a1_sanglier_brun": ["#a77a52", "#8f6745", "#79573a", "#64472f", "#503825"],
    "a1_sanglier": ["#a48b72", "#8e765f", "#79644f", "#655340", "#514233"],
    "a1_sanglier_patte": ["#987757", "#826449", "#6d533c", "#5a4330", "#463425"],
    "a1_groin": ["#e4b89a", "#d3a588", "#be9175", "#a47b62", "#86634f"],
    "a1_groin_rose": ["#f0c3b2", "#e2af9d", "#ce9988", "#b48372", "#966b5d"],
    "a1_oreille": ["#dcae88", "#c89a74", "#b08462", "#966e51", "#785740"],
    "a1_oreille_rose": ["#ecc0a8", "#ddab93", "#c8957e", "#ae7e68", "#906654"],
    "a1_oreille_grise": ["#aaa49b", "#948d85", "#7e7870", "#69645d", "#55504b"],   # oreilles grises (1.52, photo)
    "a1_sabot": ["#5c4c40", "#4b3d33", "#3d312a", "#302621", "#241d19"],
    # raptor : peau gris moyen, ventre et gorge beige orangé, tête gris clair, langue rouge sombre
    "a1_raptor_gris": ["#aaa59d", "#938e86", "#7d7871", "#68645e", "#54514c"],
    "a1_raptor_tete": ["#cbc7bf", "#b4afa7", "#9c978f", "#85817a", "#6e6a64"],
    "a1_raptor_brun": ["#9c7a55", "#866848", "#71573c", "#5d4731", "#493726"],
    "a1_raptor_ventre": ["#e6bc8c", "#d5a778", "#c09165", "#a67a53", "#896243"],
    "a1_langue": ["#a03e35", "#8a332c", "#742a24", "#5e211d", "#491a16"],
    "a1_raptor_bras": ["#a3927f", "#8c7c6a", "#776858", "#625648", "#4f4539"],
    "a1_raptor_doigt": ["#7d746b", "#685f57", "#544c45", "#423b35", "#322c27"],   # doigts gris sombre (1.51)
}

# remplacement des palettes de montlib, commun aux trois animaux
REMAP = {
    "acier": "a1_acier", "acier_sombre": "a1_acier_sombre", "acier_clair": "a1_acier_clair", "fer": "a1_fer",
    "cuir": "a1_cuir", "cuir_rouge": "a1_cuir_rouge", "laiton": "a1_laiton", "bronze": "a1_bronze", "bois": "a1_bois",
    "toile": "a1_toile", "ivoire": "a1_ivoire", "ivoire_blanc": "a1_ivoire",
    "cheval_cou": "a1_cheval_cou", "cheval_encolure": "a1_cheval_encolure", "cheval_gorge": "a1_cheval_gorge",
    "crin_gris": "a1_crin", "museau_bois": "a1_museau_bois",
    "sanglier": "a1_sanglier", "sanglier_patte": "a1_sanglier_patte", "sanglier_groin": "a1_groin",
    "groin_rose": "a1_groin_rose", "peau_oreille": "a1_oreille",
    "raptor_gris": "a1_raptor_gris", "raptor_brun": "a1_raptor_brun",
}


# textures peintes (1.51) : peintre « peint » de rond_v1 (5 tons affinés en 9 demi-tons, taches douces, traits de poil,
# liseré clair sur l'arête haute, plus sombre vers le bas) ; ton de base par face et réglages par famille de matière
PEINT_STYLE = {
    "fur": dict(tons={"up": 0.9, "north": 1.5, "south": 2.2, "west": 1.8, "east": 1.8, "down": 2.8},
                tache=0.5, cellule=9, grain=0.35, grad=0.8, biseau=1.0, poils=1 / 40.0, details=None),
    "leather": dict(tons={"up": 1.0, "north": 1.6, "south": 2.2, "west": 1.8, "east": 1.8, "down": 2.8},
                    tache=0.3, cellule=6, grain=0.3, grad=0.6, biseau=1.0, poils=0, details=34.0),
    "wood": dict(tons={"up": 1.0, "north": 1.6, "south": 2.2, "west": 1.8, "east": 1.8, "down": 2.8},
                 tache=0.3, cellule=6, grain=0.3, grad=0.6, biseau=1.0, poils=1 / 30.0, details=34.0),
    "cloth": dict(tons={"up": 0.9, "north": 1.4, "south": 2.0, "west": 1.7, "east": 1.7, "down": 2.6},
                  tache=0.25, cellule=6, grain=0.3, grad=0.6, biseau=1.0, poils=0, details=None),
    "metal": dict(tons={"up": 0.7, "north": 1.3, "south": 2.0, "west": 1.6, "east": 1.6, "down": 2.6},
                  tache=0.2, cellule=12, grain=0.2, grad=0.5, biseau=1.2, poils=0, details=36.0),
    "brass": dict(tons={"up": 0.8, "north": 1.3, "south": 2.0, "west": 1.5, "east": 1.5, "down": 2.6},
                  tache=0.2, cellule=8, grain=0.3, grad=0.5, biseau=1.0, poils=0, details=None, reflet=True),
    "ivory": dict(tons={"up": 0.4, "north": 0.8, "south": 1.4, "west": 1.0, "east": 1.0, "down": 2.0},
                  tache=0.2, cellule=6, grain=0.3, grad=1.0, biseau=0.6, poils=0, details=None),
}
DEFAUT_PAL = {"fur": "a1_cuir", "leather": "a1_cuir", "wood": "a1_bois", "cloth": "a1_toile", "metal": "a1_acier",
              "brass": "a1_laiton", "ivory": "a1_ivoire"}


def peint_face(nom, f, w, h, face, rng, o):
    """Face peinte : base du peintre « peint » (palette et ton de la face), détails francs du peintre d'origine (rivets,
    bords, coutures, joints de planches) recopiés par-dessus, sans rouille."""
    st = dict(PEINT_STYLE[nom])
    st.update(o.get("peint", {}) or {})
    tons = st.pop("tons")
    seuil = st.pop("details", None)
    reflet = st.pop("reflet", False)
    if nom in ("fur", "leather", "wood", "cloth"):
        dec = 6.0 * float(o.get("bias", 0.0))
    else:
        dec = 0.6 * (float(o.get("tone", 2)) - 2.0)
    po = dict(st)
    po["pal"] = o.get("pal") or DEFAUT_PAL[nom]
    po["tone"] = float(np.clip(tons.get(face, 1.6) + dec + float(o.get("ton", 0.0)), 0.0, 4.0))
    if reflet and face in ("north", "south", "east", "west") and h >= 5:
        po["reflets"] = [(0.0, 0.0, 1.0, 1.0 / h)]
    arr = p_peint(w, h, face, rng, po)
    if seuil is not None and w * h >= 9:
        od = dict(o)
        od["rust"] = 0.0
        det = f(w, h, face, rng, od)
        d = det[..., :3] - det[..., :3].mean(axis=1, keepdims=True)
        keep = np.abs(_luma(d)) > seuil
        arr[keep] = det[keep]
    return arr


def teinter(pal, teinte, sat):
    """Palette retouchée à la teinte (degrés) et à la saturation mesurées sur la photo : chaque ton garde sa clarté (V),
    les tons sombres un peu plus saturés."""
    out = []
    for i, c in enumerate(pal):
        r, g, b = (int(c[k:k + 2], 16) / 255.0 for k in (1, 3, 5))
        v = max(r, g, b)
        rr, gg, bb = colorsys.hsv_to_rgb((teinte / 360.0) % 1.0, min(1.0, sat * (0.9 + 0.05 * i)), v)
        out.append("#%02x%02x%02x" % (int(round(rr * 255)), int(round(gg * 255)), int(round(bb * 255))))
    return out


def _luma(a):
    return a[..., 0] * 0.299 + a[..., 1] * 0.587 + a[..., 2] * 0.114


def lisser(arr, face, seuil=16.0, garde=0.3, reflet=1.1):
    """Aplat qui suit le dégradé vertical de la face : écarts à la moyenne de chaque rangée réduits à `garde` sous `seuil`
    (en luma 0-255), gardés au-dessus de 2 × seuil (rivets, bords, coutures) ; reflet sur la rangée du haut."""
    out = arr.copy()
    rgb = out[..., :3]
    h, w = rgb.shape[:2]
    if w * h >= 4:
        base = rgb.mean(axis=1, keepdims=True)
        d = rgb - base
        mag = np.abs(_luma(d))[..., None]
        k = garde + (1.0 - garde) * np.clip((mag - seuil) / seuil, 0, 1)
        rgb = base + d * k
    if face in ("north", "south", "east", "west") and h >= 4:
        rgb[0] = rgb[0] * reflet
    out[..., :3] = np.clip(rgb, 0, 255)
    return out


class Modele(montlib.Model):
    """Model à la teinte A1 1.50.3.

    gains : [(hauteur en px, gain), ...] interpolés selon la hauteur du centre de chaque cube ;
    remap : remplacements de palettes propres à l'animal, par-dessus REMAP ;
    rouille : facteur sur la rouille de l'acier.
    Un cube dont les options portent gain_fixe garde ce gain (groin, défenses, griffes, dents : couleur franche).
    peint (1.51) : textures peintes (peint_face) au lieu des aplats lissés ; un cube peut garder l'ancien rendu (non_peint)
    ou régler le peintre (peint = {tache, poils, marques...}, ton = décalage du ton de base)."""

    def __init__(self, ident, gains=((0.0, 1.0),), remap=None, rouille=0.3, seuil=16.0, garde=0.3, peint=False, photo=None,
                 **kw):
        super().__init__(ident, **kw)
        self.peint = peint
        self.photo = dict(photo or {})
        self.gains = sorted(gains)
        self.remap = dict(REMAP)
        self.remap.update(remap or {})
        self.rouille = rouille
        self.seuil, self.garde = seuil, garde

    def build_texture(self):
        hs = [g[0] for g in self.gains]
        gs = [g[1] for g in self.gains]
        for e in self.elements:
            e.opts["_gain"] = e.opts.get("gain_fixe", float(np.interp((e.frm[1] + e.to[1]) / 2, hs, gs)))
        peintres = dict(montlib.PAINTERS)
        ajout = [k for k in PALETTES if k not in montlib.PAL]
        for k in ajout:
            montlib.PAL[k] = PALETTES[k]
        photo = {}  # palettes retouchées aux teintes de la photo (1.51), le temps de la peinture
        for k, (hh, ss) in self.photo.items():
            nk = "%s@%s" % (k, self.id)
            montlib.PAL[nk] = teinter(montlib.PAL[k] if k in montlib.PAL else PALETTES[k], hh, ss)
            ajout.append(nk)
            photo[k] = nk
        remap, rouille, seuil, garde, peint = self.remap, self.rouille, self.seuil, self.garde, self.peint

        def enrober(nom, f):
            def peindre(w, h, face, rng, o):
                o = dict(o)
                gain = o.pop("_gain", 1.0)
                o.pop("gain_fixe", None)
                if o.get("pal") in remap:
                    o["pal"] = remap[o["pal"]]
                if nom == "metal" and "pal" not in o:
                    o["pal"] = remap["acier"]
                if nom in DEFAUT_PAL and "pal" not in o:
                    o["pal"] = DEFAUT_PAL[nom]
                if o.get("pal") in photo:
                    o["pal"] = photo[o["pal"]]
                if isinstance(o.get("border"), tuple) and o["border"][0] in remap:
                    b0 = remap[o["border"][0]]
                    o["border"] = (photo.get(b0, b0),) + tuple(o["border"][1:])
                if "rust" in o:
                    o["rust"] = o["rust"] * rouille
                if peint and nom in PEINT_STYLE and not o.get("non_peint"):
                    arr = peint_face(nom, f, w, h, face, rng, o)
                else:
                    arr = f(w, h, face, rng, o)
                    arr = lisser(arr, face, seuil, garde)
                if nom in ("metal", "brass", "ivory"):  # l'acier, le laiton et l'ivoire gardent leur éclat
                    gain = gain ** 0.5
                arr[..., :3] = np.clip(arr[..., :3] * gain, 0, 255)
                return arr
            return peindre
        try:
            for nom, f in peintres.items():
                if nom != "glow":
                    montlib.PAINTERS[nom] = enrober(nom, f)
            return super().build_texture()
        finally:
            montlib.PAINTERS.clear()
            montlib.PAINTERS.update(peintres)
            for k in ajout:
                del montlib.PAL[k]
            for e in self.elements:
                e.opts.pop("_gain", None)
