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
import numpy as np

import montlib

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
    "a1_sabot": ["#5c4c40", "#4b3d33", "#3d312a", "#302621", "#241d19"],
    # raptor : peau gris moyen, ventre et gorge beige orangé, tête gris clair, langue rouge sombre
    "a1_raptor_gris": ["#aaa59d", "#938e86", "#7d7871", "#68645e", "#54514c"],
    "a1_raptor_tete": ["#cbc7bf", "#b4afa7", "#9c978f", "#85817a", "#6e6a64"],
    "a1_raptor_brun": ["#9c7a55", "#866848", "#71573c", "#5d4731", "#493726"],
    "a1_raptor_ventre": ["#e6bc8c", "#d5a778", "#c09165", "#a67a53", "#896243"],
    "a1_langue": ["#a03e35", "#8a332c", "#742a24", "#5e211d", "#491a16"],
    "a1_raptor_bras": ["#a3927f", "#8c7c6a", "#776858", "#625648", "#4f4539"],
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
    Un cube dont les options portent gain_fixe garde ce gain (groin, défenses, griffes, dents : couleur franche)."""

    def __init__(self, ident, gains=((0.0, 1.0),), remap=None, rouille=0.3, seuil=16.0, garde=0.3, **kw):
        super().__init__(ident, **kw)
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
        remap, rouille, seuil, garde = self.remap, self.rouille, self.seuil, self.garde

        def enrober(nom, f):
            def peindre(w, h, face, rng, o):
                o = dict(o)
                gain = o.pop("_gain", 1.0)
                o.pop("gain_fixe", None)
                if o.get("pal") in remap:
                    o["pal"] = remap[o["pal"]]
                if "rust" in o:
                    o["rust"] = o["rust"] * rouille
                if isinstance(o.get("border"), tuple) and o["border"][0] in remap:
                    o["border"] = (remap[o["border"][0]],) + tuple(o["border"][1:])
                if nom == "metal" and "pal" not in o:
                    o["pal"] = remap["acier"]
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
