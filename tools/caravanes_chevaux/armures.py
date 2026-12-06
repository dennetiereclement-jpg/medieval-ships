#!/usr/bin/env python3
"""Les 10 armures de chevaux de caravane (1.42.0) : un .bbmodel + une texture par caravane.

    python3 tools/caravanes_chevaux/armures.py [id ...]

Écrit src/main/resources/assets/medievalships/models/entity/caravane_armure_<id>.bbmodel, sa copie
blockbench/caravane_armure_<id>.bbmodel et textures/entity/caravane_armure_<id>.png.

Contrat (docs/CARAVANES_CHEVAUX.md) : repère brut du cheval (pixels, le cheval regarde -X, sa gauche en -Z), au repos ;
chaque groupe de premier niveau porte le nom exact de l'os qu'il suit ; éléments en coordonnées absolues ; éléments
« glow* » émissifs. Les cotes ci-dessous sont nos choix de forme : chaque couche est placée hors de l'espace que le
corps balaie pendant les allures dans le repère de l'os qui la porte (mesuré en local sur le cheval externe, voir
rendu.py --verif) ; aucune géométrie du cheval externe n'est recopiée.

Silhouette (comme les chevaux de référence) : un grand caparaçon d'une pièce des épaules à la croupe, bordé d'or et
terminé en lambrequins ; un collier matelassé autour de la base de l'encolure (arc au garrot avec attelles et boules
d'or, bandes sur les épaules, grosse bossette hexagonale à la pointe de l'épaule, médaillons à gemme au poitrail, jupe
festonnée) ; un chanfrein bordé d'or ; le harnais (sellette à clefs, sangle, traits, avaloire).
"""
import math
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chevlib as cl  # noqa: E402
import motifs as mo  # noqa: E402
import squelette as sq  # noqa: E402

v3, hexc, mix = cl.v3, cl.hexc, cl.mix

# ---------------------------------------------------------------- repères locaux (cotes de forme, repère brut)
# visage (chanfrein) : incliné de 43,5 deg ; a = distance depuis le haut du front vers le bout du nez, b = hauteur
# au-dessus de la surface du chanfrein, z = côté (gauche négatif)
FACE_O, FACE_A = v3(-24.5, 39.87, 0.0), 43.5
# encolure : a = le long du dessus de l'encolure (de la nuque vers le garrot), b = au-dessus du bord supérieur
NECK_O, NECK_A = v3(-22.33, 40.45, 0.0), -30.0


class Frame:
    def __init__(self, origin, deg, flip_a=False):
        self.o = np.asarray(origin, float)
        self.R = cl.rz_axes(deg)
        self.deg = deg
        self.fa = -1.0 if flip_a else 1.0

    def p(self, a, b, z):
        return self.o + self.R @ v3(self.fa * a, b, z)

    def box(self, m, bone, name, lo, hi, mats, spin=0.0):
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        c = (lo + hi) / 2
        R = self.R @ cl.rz_axes(spin)
        center = self.o + self.R @ v3(self.fa * c[0], c[1], c[2])
        return m.oriented(bone, name, center, R, hi - lo, mats)

    def strap(self, m, bone, name, p0, p1, width, z0, z1, mats, extend=0.0):
        """Bande droite de p0 à p1 (coordonnées (a, b) du repère), largeur width, épaisseur de z0 à z1."""
        p0, p1 = v3(self.fa * p0[0], p0[1], 0), v3(self.fa * p1[0], p1[1], 0)
        d = p1 - p0
        L = float(np.linalg.norm(d))
        ang = math.degrees(math.atan2(d[1], d[0]))
        R = self.R @ cl.rz_axes(ang)
        c = (p0 + p1) / 2
        center = self.o + self.R @ v3(c[0], c[1], (z0 + z1) / 2)
        return m.oriented(bone, name, center, R, (L + 2 * extend, width, abs(z1 - z0)), mats)


FACE = Frame(FACE_O, FACE_A, flip_a=True)        # a = s (vers le nez)
NECK = Frame(NECK_O, NECK_A)
FLAT = Frame((0, 0, 0), 0.0)                    # plan de profil (x, y) du repère brut

# ---------------------------------------------------------------- couches (|z| en px) et cotes
# Chaque couche est hors de l'espace balayé, dans le repère de son os, par le reste du cheval (allures et autres
# animations) ; entre deux os, l'écart couvre leur mouvement relatif (Middle/Base : 0,3 px en z en haut, 2 px en x et y).
Z_DRAP_AV = (8.95, 9.25)        # Middle : caparaçon sur les épaules (les épaules balaient jusqu'à 8,9)
Z_DRAP = (8.65, 9.0)            # Middle : flanc et croupe (cuisses : 8,6)
X_DRAP = (-11.1, -2.0, 15.9)    # avant (la jupe du collier recule jusqu'à -11,3), marche sous la sangle, arrière
Y_DRAP = (16.4, 31.33)          # bas (au-dessus des genoux et des jarrets avec les lambrequins), haut
Y_DAGS = 14.0
Y_DESSUS = (31.03, 31.33)       # Middle : dessus du caparaçon entre garrot et rein
X_DESSUS = (-3.0, 3.0)
Z_HOUSSE = (9.36, 9.71)         # Base : housse de croupe par-dessus le caparaçon (2,7 px de recouvrement en y)
X_HOUSSE = (2.0, 15.9, 16.4)
Y_HOUSSE = (32.5, 32.85)
Y_HOUSSE_BAS = 28.6
Z_SANGLE = (9.25, 9.62)         # Middle : sangle et traits par-dessus le caparaçon
X_SANGLE = (-2.6, -1.4)
Y_TRAIT = (25.6, 26.8)
X_TRAIT = (-5.0, 13.4)
Z_COLLIER = (9.8, 10.5)         # épaules : collier par-dessus le caparaçon (+0,5 px de roulis relatif)
Y_POITRAIL = (24.4, 28.6)       # bande horizontale du collier
X_POITRAIL = -15.4
BOSSE = (-9.4, 26.7)            # pointe de l'épaule : bossette d'attelage
X_GARROT = (-6.6, -4.8)         # BaseFront : arc du collier au garrot

# ---------------------------------------------------------------- thèmes
THEMES = {
    "royale": dict(nom="Royale", cloth="203f8c", cloth2="15306a", trim="dcaa3a", leather="3b2617", metal="2e2f3a",
                   motif=mo.FLEUR, symbol=mo.LION, emblem=mo.LION, crinet=True, chanfrein="coiffe", glow="ffd77a",
                   gemme="d8283a", dags="round"),
    "guerrier": dict(nom="Guerrier", cloth="8e1c1c", cloth2="5e1212", trim="d8a23a", leather="2f1d12", metal="8a8f99",
                     motif=mo.FLEUR, symbol=mo.EPEES, emblem=mo.EPEES, crinet=False, chanfrein="coussin",
                     glow="ffb050", gemme="ff8a3a", dags="point"),
    "druide": dict(nom="Druide", cloth="3d6b2a", cloth2="2c4f1f", trim="c9a440", leather="5a3c22", metal="7a5a34",
                   motif=mo.FEUILLE, symbol=mo.ARBRE, emblem=mo.ARBRE, crinet=False, chanfrein="feuilles",
                   glow="c8f080", gemme="f0c040", dags="leaf"),
    "arcanique": dict(nom="Arcanique", cloth="5b2a8c", cloth2="3a1a5e", trim="c99a3a", leather="2a1a30", metal="4a2a6a",
                      motif=mo.ETINCELLE, symbol=mo.ROUE, emblem=mo.ETOILE, crinet=False, chanfrein="plaque",
                      glow="c070ff", gemme="d090ff", dags="point", plaque="5b2a8c"),
    "ingenieur": dict(nom="Ingénieur", cloth="4a2a5e", cloth2="33203f", trim="c08a3c", leather="2e1e16", metal="b07a3a",
                      motif=mo.ROUAGE, symbol=mo.ENGRENAGE, emblem=mo.ENGRENAGE, crinet=False, chanfrein="lunettes",
                      glow="ffb060", gemme="ffb040", dags="round", collier="2e2420", rouage="laiton"),
    "industrielle": dict(nom="Industrielle", cloth="1e1e22", cloth2="2a2a30", trim="d4a43c", leather="1a1614",
                         metal="26262c", motif=mo.ROUAGE, symbol=mo.FLAMME_ROUE, emblem=mo.ENGRENAGE, crinet=True,
                         chanfrein="plaque", glow="ff8a20", gemme="ff8a20", dags="square", rouage="gold",
                         style="plaques", collier="2a2a30", plaque="26262c"),
    "ruines": dict(nom="Ruines", cloth="8a6a44", cloth2="5c4a32", trim="2fb8a8", leather="5a3e24", metal="7d8578",
                   motif=mo.SPIRALE, symbol=mo.VISAGE, emblem=mo.VISAGE, crinet=False, chanfrein="tribal",
                   glow="40f0e0", gemme="40e0d0", dags="point", style="tribal"),
    "corsaire": dict(nom="Corsaire", cloth="1a1416", cloth2="7a1418", trim="d6a640", leather="1e1414", metal="2a2224",
                     motif=mo.LOSANGE, symbol=mo.CRANE, emblem=mo.CRANE, crinet=True, chanfrein="plaque",
                     glow="ff9040", gemme="d02030", dags="point", style="bandes", plaque="1a1416"),
    "archimage": dict(nom="Archimage", cloth="4b1f7a", cloth2="d2a23c", trim="e8b84a", leather="2a1640", metal="d9a83e",
                      motif=mo.ETOILE[2:5], symbol=mo.GRIMOIRE, emblem=mo.ETOILE, crinet=True, chanfrein="plaque",
                      glow="b860ff", gemme="d090ff", dags="round", plaque="4b1f7a"),
    "chasseur_dragons": dict(nom="Chasseur de dragons", cloth="7c1a12", cloth2="4a120c", trim="c88a3a",
                             leather="2a1a12", metal="9a2a1a", motif=mo.ECAILLE, symbol=mo.DRAGON, emblem=mo.DRAGON,
                             crinet=True, chanfrein="os", glow="ff7a2a", gemme="ff5a1a", dags="point", style="ecailles",
                             collier="9a2a1a"),
}


# ---------------------------------------------------------------- atlas d'une armure

def _style(a, th, key):
    """Variantes de drap des thèmes 6 à 10 (plaques rivetées, bandes, bande tribale, écailles)."""
    st = th.get("style")
    h, w = a.shape[:2]
    T = hexc(th["trim"])
    if st == "plaques":            # plaques noires rivetées, joints dorés
        for y in range(0, h - 6, 10):
            a[y, :, :3] = T * 0.75
            for x in range(3, w - 2, 6):
                a[y + 2, x, :3] = mix(T, [255, 245, 210], 0.4)
        for x in range(0, w, 16):
            a[:, x, :3] = mix(a[:, x, :3], T * 0.5, 0.6)
    elif st == "bandes":           # bandes verticales rouges et noires
        C2 = hexc(th["cloth2"])
        for x in range(w):
            if (x // 6) % 2:
                a[:h - 7, x, :3] = mix(a[:h - 7, x, :3] / max(1.0, hexc(th["cloth"]).mean()) * C2.mean(), C2, 0.7)
    elif st == "tribal":           # frise en zigzag turquoise au-dessus du galon
        y0 = h - 13
        for x in range(w):
            yy = y0 + abs((x % 8) - 4) // 2
            a[yy:yy + 2, x, :3] = T
        a[y0 - 2, :, :3] = hexc(th["cloth2"])
    elif st == "ecailles":         # écailles rouges sur tout le drap
        sc = cl.scales(w, h, hexc(th["cloth"]) * 1.05, key + "sc", edge=hexc("4a100a"))
        a[:h - 7, :, :3] = mix(a[:h - 7, :, :3], sc[:h - 7, :, :3], 0.75)
    return a


def build_atlas(aid, th):
    A = cl.Atlas(256, 256, density=2)
    C, C2, T, L, M = (hexc(th[k]) for k in ("cloth", "cloth2", "trim", "leather", "metal"))
    G, GEM = hexc(th["glow"]), hexc(th["gemme"])
    COL = hexc(th.get("collier", th["cloth"]))
    PL = hexc(th.get("plaque", th["cloth"]))
    mot = th["motif"]
    regs = [
        # nom, w, h, mode, densité, peintre
        ("drap", 76, 60, "full", 4, lambda: _style(cl.drape(76, 60, C, T, aid + "dr", mot, T, step=(12, 11),
                                                            border=(7, 1, 2, 2), folds=10), th, aid + "dr")),
        ("drap_av", 40, 60, "full", 4, lambda: _style(cl.drape(40, 60, C, T, aid + "da", mot, T, step=(12, 11),
                                                               border=(7, 1, 2, 2), folds=9), th, aid + "da")),
        ("housse_dessus", 44, 58, "full", 3, lambda: cl.drape(44, 58, C, T, aid + "hd", mot, T, step=(11, 10),
                                                              border=(3, 3, 3, 3), folds=11,
                                                              medal=(21.5, 28.5, 9), emblem=th["emblem"],
                                                              emblem_bg=C2)),
        ("cloth", 64, 32, "tile", 2, lambda: cl.cloth(64, 32, C, aid + "c", mot, T, step=(11, 10))),
        ("medaille", 24, 24, "full", 4, lambda: cl.emblem(24, 24, th["emblem"], C2 * 0.95, T, T, aid + "me")),
        ("chanfrein_b", 40, 24, "full", 4, lambda: chanfrein_tex(40, 24, PL, T, aid + "cb", th, nez=True)),
        ("chanfrein_h", 24, 24, "full", 4, lambda: chanfrein_tex(24, 24, PL, T, aid + "ch", th, nez=False)),
        ("crinet", 32, 24, "full", 2, lambda: crinet_tex(M, T, aid)),
        ("housse", 56, 17, "full", 4, lambda: _style(cl.drape(56, 17, C, T, aid + "hs", mot, T, step=(12, 9),
                                                              border=(4, 2, 2, 2), folds=8), th, aid + "hs")),
        ("jupe", 28, 16, "full", 4, lambda: cl.drape(28, 16, COL, T, aid + "ju", mot, T, step=(10, 8),
                                                     border=(3, 0, 2, 2), folds=6)),
        ("cloth2", 32, 16, "tile", 2, lambda: cl.cloth(32, 16, C2, aid + "c2", None, T)),
        ("metal", 48, 16, "tile", 2, lambda: cl.metal(48, 16, M, aid + "m", rivet=T * 0.9)),
        ("emblem", 16, 16, "full", 2, lambda: cl.emblem(16, 16, cl.scale_mask(mo.POINT, 1), C2 * 0.9, T, T, aid + "e")),
        ("collier", 48, 12, "full", 4, lambda: cl.pad(48, 12, COL, T, aid + "co", stud=T, stud_step=7)),
        ("collier_av", 32, 12, "full", 4, lambda: cl.pad(32, 12, COL, T, aid + "cv", stud=T, stud_step=8)),
        ("glow", 16, 16, "tile", 2, lambda: cl.glow(16, 16, G, aid + "w")),
        ("gold", 16, 16, "tile", 2, lambda: cl.gold(16, 16, T, aid + "g")),
        ("runes", 64, 16, "tile", 4, lambda: cl.runes(64, 16, G, aid + "r")),
        ("dags", 128, 10, "tile", 4, lambda: cl.dags(128, 10, C, T, aid + "dg", period=12, shape=th["dags"])),
        ("dags_col", 64, 8, "tile", 4, lambda: cl.dags(64, 8, COL, T, aid + "dc", period=10, shape=th["dags"])),
        ("trim", 64, 8, "tile", 2, lambda: cl.braid(64, 8, T, aid + "t")),
        ("leather", 64, 8, "tile", 2, lambda: cl.leather(64, 8, L, aid + "l", stitch=mix(T, L, 0.4))),
        ("gemme", 8, 8, "full", 4, lambda: cl.gem(8, 8, GEM, aid + "gm")),
        ("anneau", 8, 8, "full", 4, lambda: ring_tex(T, aid)),
        ("dark", 8, 8, "tile", 2, lambda: cl.flat(8, 8, L * 0.6, aid + "d")),
    ]
    extra = ATLAS_EXTRA.get(aid)
    if extra:
        regs += extra(th)
    regs.sort(key=lambda r: -r[2])
    for name, w, h, mode, dens, paint in regs:
        A.alloc(name, w, h, mode=mode, density=dens)
        A.paint(name, paint())
    return A


def chanfrein_tex(w, h, col, trim, key, th, nez):
    """Plaque de chanfrein : couleur du thème, large bordure d'or, motif ou emblème au centre."""
    a = cl.drape(w, h, col, trim, key, th["motif"] if nez else None, trim, step=(9, 8), border=(3, 3, 3, 3), folds=7)
    if not nez:
        c = (w - 1) / 2
        yy, xx = np.mgrid[0:h, 0:w]
        d = np.hypot(xx - c, yy - c)
        a[d < 6.5, :3] = trim
        a[d < 5.2, :3] = hexc(th["gemme"]) * 0.8
        a[(d < 3.5) & (xx + yy < 2 * c), :3] = mix(hexc(th["gemme"]), [255, 255, 255], 0.5)
    return a


def crinet_tex(M, T, aid):
    """Plaque de crinière : métal du thème bombé (reflet au centre), large bordure d'or cernée, rivets."""
    cr = cl.metal(32, 24, M, aid + "cr", rivet=T, rivet_step=6)
    yy = np.mgrid[0:24, 0:32][0]
    cr[..., :3] *= (1.18 - 0.4 * np.abs(yy - 11.5) / 11.5)[..., None]
    cl.gold_band(cr, 0, 4, 0, 32, T)
    cl.gold_band(cr, 20, 24, 0, 32, T)
    cl.gold_vband(cr, 0, 3, 0, 24, T)
    cl.gold_vband(cr, 29, 32, 0, 24, T)
    return cr


def ring_tex(T, aid):
    a = np.zeros((8, 8, 4))
    yy, xx = np.mgrid[0:8, 0:8]
    d = np.hypot(xx - 3.5, yy - 3.5)
    ring = (d > 1.6) & (d < 3.9)
    a[ring, :3] = T
    a[ring & (xx + yy < 7), :3] = mix(T, [255, 250, 225], 0.45)
    a[ring & (xx + yy > 8), :3] = T * 0.6
    a[ring, 3] = 255
    return a


def _extra_druide(th):
    return [("feuilles", 32, 32, "tile", 2, lambda: cl.leaves(32, 32, "fd")),
            ("bois", 32, 8, "tile", 2, lambda: cl.leather(32, 8, hexc("8a6238"), "bois", stitch=hexc("6a4628"))),
            ("fleur", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("e88ab8"), "fl1")),
            ("fleur2", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("f4f0e0"), "fl2"))]


def _extra_ingenieur(th):
    return [("verre", 16, 16, "full", 4, lambda: cl.lens(16, 16, "lv")),
            ("cuivre", 32, 8, "tile", 2, lambda: cl.metal(32, 8, hexc("b8683a"), "cu", rivet=None, edge=True)),
            ("laiton", 32, 16, "tile", 2, lambda: cl.gold(32, 16, hexc("c8963c"), "la"))]


def _extra_industrielle(th):
    def grille():
        g = cl.glow(16, 16, hexc("ff8a20"), "gr")
        g[::3, :, :3] = hexc("2a1a10")
        return g
    return [("cuivre", 32, 8, "tile", 2, lambda: cl.metal(32, 8, hexc("b8683a"), "cu2", rivet=None)),
            ("grille", 16, 16, "tile", 2, grille)]


def _extra_ruines(th):
    def plume():
        pl = cl.cloth(16, 16, hexc("e8e0c8"), "pl", None, None)
        pl[:, 7:9, :3] = hexc("5a4a3a")
        pl[10:, :, :3] = hexc("2fb8a8")
        return pl
    return [("pierre", 32, 32, "tile", 2, lambda: cl.metal(32, 32, hexc("8a8f84"), "pi", rivet=None, scratches=True)),
            ("mousse", 32, 16, "tile", 2, lambda: cl.leaves(32, 16, "mo", base="3f6a2a", light="6f9a3a",
                                                             flowers=("4fd8c8",))),
            ("plume", 16, 16, "tile", 2, plume),
            ("os_perle", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("e8dcc0"), "op"))]


def _extra_corsaire(th):
    return [("rouge", 32, 16, "tile", 2, lambda: cl.cloth(32, 16, hexc("8a1418"), "ro", mo.POINT, hexc("d6a640"),
                                                         step=(8, 8)))]


def _extra_archimage(th):
    return [("glowsym", 32, 32, "full", 4, lambda: glow_symbol(th["emblem"], hexc(th["glow"]))),
            ("cristal", 16, 16, "tile", 2, lambda: cl.glow(16, 16, hexc("d090ff"), "cr"))]


def _extra_chasseur(th):
    return [("os", 32, 32, "tile", 2, lambda: cl.bone_tex(32, 32, "os")),
            ("ecailles", 32, 16, "tile", 2, lambda: cl.scales(32, 16, hexc("9a2a1a"), "ec", edge=hexc("4a100a")))]


def _extra_arcanique(th):
    return [("glowsym", 32, 32, "full", 4, lambda: glow_symbol(th["symbol"], hexc(th["glow"]))),
            ("cristal", 16, 16, "tile", 2, lambda: cl.glow(16, 16, hexc("d090ff"), "cr"))]


ATLAS_EXTRA = {"druide": _extra_druide, "ingenieur": _extra_ingenieur, "industrielle": _extra_industrielle,
               "ruines": _extra_ruines, "corsaire": _extra_corsaire, "archimage": _extra_archimage,
               "chasseur_dragons": _extra_chasseur, "arcanique": _extra_arcanique}


def glow_symbol(sym, col, k=2, size=32):
    """Symbole lumineux sur fond transparent (décalque émissif)."""
    a = np.zeros((size, size, 4))
    mask = cl.scale_mask(sym, k) if k > 1 else sym
    mh, mw = len(mask), max(len(r) for r in mask)
    x0, y0 = (size - mw) // 2, (size - mh) // 2
    dil = []
    for j in range(mh):
        row = ""
        for i in range(mw):
            hit = any(0 <= j + dj < mh and 0 <= i + di < len(mask[j + dj]) and mask[j + dj][i + di] in "#+-"
                      for dj, di in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)))
            row += "#" if hit else "."
        dil.append(row)
    cl.stamp(a, dil, x0, y0, np.asarray(col, float) * 0.45)
    cl.stamp(a, mask, x0, y0, mix(col, [255, 255, 255], 0.25))
    return a


# ---------------------------------------------------------------- outils de pose

def sides(fn):
    """Appelle fn(sg, suffix) pour la gauche (sg = -1, z négatif) puis la droite (sg = +1)."""
    for sg, suf in ((-1, "_g"), (1, "_d")):
        fn(sg, suf)


def zr(sg, z0, z1):
    """Intervalle |z| [z0, z1] (z0, z1 >= 0, ou valeurs négatives données pour la gauche) -> côté sg."""
    a, b = abs(z0), abs(z1)
    lo, hi = min(a, b), max(a, b)
    return (-hi, -lo) if sg < 0 else (lo, hi)


def out_face(sg):
    return "north" if sg < 0 else "south"


def in_face(sg):
    return "south" if sg < 0 else "north"


def boxz(m, bone, name, x0, x1, y0, y1, sg, z0, z1, mats):
    a, b = zr(sg, z0, z1)
    return m.cube(bone, name, (x0, y0, a), (x1, y1, b), mats)


def side_mats(sg, out, inner=None, edge="trim", top=None):
    return {"all": edge, out_face(sg): out, in_face(sg): inner if inner is not None else out,
            "up": top if top is not None else edge}


class Armure:
    def __init__(self, aid):
        self.aid = aid
        self.th = THEMES[aid]
        self.atlas = build_atlas(aid, self.th)
        self.m = cl.Model("caravane_armure_" + aid, self.atlas, "caravane_armure_%s.png" % aid,
                          "../src/main/resources/assets/medievalships/textures/entity/caravane_armure_%s.png" % aid)
        self.m.rest = sq.rest_matrices()
        # groupes de premier niveau (os du cheval) ; origines = pivots approximatifs (indicatifs, sans effet)
        for bone, o in (("Skull", (-24.0, 35.0, 0)), ("MainNeck1", (-16.5, 26.5, 0)), ("BaseFront", (-8, 25, 0)),
                        ("FrontLeft", (-9, 30, -4)), ("FrontRight", (-9, 30, 4)), ("Middle", (0, 26, 0)),
                        ("Base", (7, 26, 0))):
            self.m.group(bone, o)

    def groupe(self, bone):
        if bone not in self.m.groups:
            self.m.group(bone, sq.BY[bone][2])

    # ------------------------------------------------------------ tête (os Skull)
    def tete(self):
        """Têtière de cuir (montants, muserolle, mors) + chanfrein : bloc frontal bordé d'or (qui couvre le toupet) et
        plaque de chanfrein jusqu'au bout du nez, rosettes d'or aux tempes, crête sur la nuque."""
        m, B = self.m, "Skull"
        lea = "leather"
        lun = self.th["chanfrein"] == "lunettes"

        def cote(sg, suf):
            # rosette dorée à la tempe, au bout du frontal (les lunettes la remplacent)
            if not lun:
                z0, z1 = zr(sg, 3.28, 3.62)
                FACE.box(m, B, "rosette" + suf, (0.55, -1.75, z0), (2.15, -0.15, z1), "gold")
                z0, z1 = zr(sg, 3.62, 3.95)
                FACE.box(m, B, "rosette_c" + suf, (0.95, -1.35, z0), (1.75, -0.55, z1),
                         {"all": "gold", out_face(sg): "gemme"})
            # montant de joue : le long du chanfrein au-dessus de l'oeil puis vers le mors
            z0, z1 = zr(sg, 3.2, 3.5)
            FACE.strap(m, B, "montant" + suf, (2.3, -0.8), (4.6, -0.8), 0.65, z0, z1, lea)
            FACE.strap(m, B, "montant_b" + suf, (4.5, -0.8), (9.0, -2.9), 0.65, z0, z1, lea, extend=0.2)
            # muserolle (côtés)
            z0, z1 = zr(sg, 3.2, 3.65)
            FACE.box(m, B, "muserolle" + suf, (8.0, -4.4, z0), (8.8, 0.55, z1), lea)
            # anneau de mors
            z0, z1 = zr(sg, 3.2, 3.85)
            FACE.box(m, B, "mors" + suf, (8.9, -3.55, z0), (10.0, -2.45, z1), "gold")
            # bord d'or du chanfrein (le long des joues)
            z0, z1 = zr(sg, 3.2, 3.45)
            FACE.box(m, B, "chanfrein_bord" + suf, (0.4, -0.25, z0), (10.6, 0.6, z1), "gold")

        sides(cote)
        getattr(self, "chanfrein_" + self.th["chanfrein"])()

    def chanfrein_base(self, haut="chanfrein_h", bas="chanfrein_b", epais=1.45, bord="trim"):
        """Bloc frontal (a 0,4..4,6, assez épais pour couvrir le toupet) + plaque jusqu'au bout du nez."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "chanfrein_front", (0.4, 0.05, -3.2), (4.6, epais, 3.2), {"all": bord, "up": haut})
        FACE.box(m, B, "chanfrein", (4.6, 0.05, -3.2), (10.6, 0.55, 3.2), {"all": bord, "up": bas})
        FACE.box(m, B, "chanfrein_nez", (10.2, 0.05, -3.3), (10.75, 0.75, 3.3), "gold")

    def crete(self, mat="gold", haut=1.6, plume=None):
        """Crête sur la nuque, au-dessus du bloc frontal."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "crete", (0.55, 1.45, -0.45), (2.4, 1.45 + haut, 0.45), mat)
        if plume:
            FACE.box(m, B, "crete_plume", (0.35, 1.45 + haut, -0.35), (1.6, 1.45 + haut + 1.4, 0.35), plume)

    def chanfrein_coiffe(self):
        """Coiffe bleue bordée d'or, crête dorée (caravane royale)."""
        self.chanfrein_base()
        self.crete("gold", 1.3)

    def chanfrein_coussin(self):
        """Frontal matelassé rouge à bossette dorée (guerrier)."""
        m, B = self.m, "Skull"
        self.chanfrein_base(epais=1.7)
        FACE.box(m, B, "coussin_bosse", (1.7, 1.7, -0.9), (3.3, 2.15, 0.9), "gold")
        FACE.box(m, B, "coussin_pointe", (2.15, 2.15, -0.4), (2.85, 2.7, 0.4), "gold")

    def chanfrein_feuilles(self):
        """Frontal de lierre fleuri et médaillon doré (druide)."""
        m, B = self.m, "Skull"
        self.chanfrein_base()
        FACE.box(m, B, "lierre", (0.5, 1.45, -3.3), (1.7, 1.95, 3.3), "feuilles")
        FACE.box(m, B, "lierre_fleur", (0.8, 1.95, -0.6), (1.4, 2.35, 0.6), "fleur")

    def chanfrein_plaque(self):
        """Chanfrein de plaques (arcanique, industrielle, corsaire, archimage) : arête dorée."""
        m, B = self.m, "Skull"
        self.chanfrein_base()
        FACE.box(m, B, "chanfrein_arete", (4.6, 0.55, -0.35), (10.2, 0.85, 0.35), "gold")
        self.crete("gold", 1.1)

    def chanfrein_lunettes(self):
        """Grosses lunettes de laiton sur les yeux, reliées par une bride sur le front (ingénieur)."""
        m, B = self.m, "Skull"
        self.chanfrein_base(epais=1.45)

        def lun(sg, suf):
            # tube octogonal (deux prismes croisés) dirigé vers l'extérieur, verre au bout, cerclage
            ca, cb = 2.6, -0.35
            for k, (spin, d) in enumerate(((0.0, 1.4), (45.0, 1.0))):
                z0, z1 = zr(sg, 3.25, 5.0)
                FACE.box(m, B, "lunette%d%s" % (k, suf), (ca - d, cb - d, z0), (ca + d, cb + d, z1),
                         {"all": "laiton", out_face(sg): "verre"}, spin=spin)
            z0, z1 = zr(sg, 4.75, 5.3)
            FACE.box(m, B, "lunette_cercle" + suf, (ca - 1.7, cb - 1.7, z0), (ca + 1.7, cb + 1.7, z1),
                     {"all": "laiton", out_face(sg): None, in_face(sg): None})
            z0, z1 = zr(sg, 5.0, 5.35)
            FACE.box(m, B, "lunette_vis" + suf, (ca - 0.3, cb + 1.25, z0), (ca + 0.3, cb + 1.85, z1), "gold")
        sides(lun)
        FACE.box(m, B, "lunettes_bride", (2.3, 1.45, -3.3), (3.3, 1.75, 3.3), "leather")
        FACE.box(m, B, "lunettes_rivet", (2.45, 1.75, -0.45), (3.15, 2.05, 0.45), "laiton")

    def chanfrein_tribal(self):
        m, B = self.m, "Skull"
        self.chanfrein_base(haut="pierre", bas="pierre", bord="pierre")
        FACE.box(m, B, "glow_rune_front", (5.0, 0.55, -1.6), (9.6, 0.62, 1.6), {"all": None, "up": "runes"})
        FACE.box(m, B, "frontal_perles", (0.6, 1.45, -3.1), (1.5, 1.85, 3.1), "trim")

    def chanfrein_os(self):
        m, B = self.m, "Skull"
        self.chanfrein_base(haut="os", bas="os", bord="os")
        FACE.box(m, B, "masque_arete", (4.6, 0.55, -0.5), (10.0, 0.95, 0.5), "os")

    # ------------------------------------------------------------ encolure (os MainNeck1)
    def encolure(self):
        m, B = self.m, "MainNeck1"
        if self.th["crinet"]:
            # plaques imbriquées : à gauche contre l'encolure, à droite à l'extérieur des crins
            plates = [(3.8, 6.2, -2.0), (5.8, 8.7, -3.6), (8.3, 10.8, -3.3)]
            for k, (a0, a1, b0) in enumerate(plates):
                dz = 0.1 * k
                NECK.box(m, B, "crinet_g%d" % k, (a0, b0, -3.6 - dz), (a1, -0.35, -3.25 - dz),
                         {"all": "metal", "north": "crinet"})
                NECK.box(m, B, "crinet_d%d" % k, (a0, b0, 5.0 + dz), (a1, -0.35, 5.35 + dz),
                         {"all": "metal", "south": "crinet"})

    # ------------------------------------------------------------ collier (épaules + garrot)
    def collier(self):
        """Collier matelassé autour de la base de l'encolure : arc au garrot (BaseFront) et, sur chaque épaule, la bande
        qui descend du garrot à la pointe de l'épaule puis fait le tour du poitrail (chaque moitié suit son épaule ; le
        milieu du poitrail est la gorge, qui descend quand la tête s'abaisse)."""
        m = self.m
        z0, z1 = Z_COLLIER
        y0, y1 = Y_POITRAIL
        xb, yb = BOSSE

        def epaule(sg, suf):
            B = "FrontLeft" if sg < 0 else "FrontRight"
            za, zb = zr(sg, z0, z1)
            # bande oblique : du garrot à la pointe de l'épaule
            FLAT.strap(m, B, "collier_oblique" + suf, (-5.5, 33.3), (-10.6, 26.6), 3.6, za, zb,
                       {"all": "trim", out_face(sg): "collier", in_face(sg): "collier"}, extend=0.2)
            # bande horizontale autour du poitrail
            boxz(m, B, "collier_flanc" + suf, X_POITRAIL, -8.0, y0, y1, sg, z0, z1, side_mats(sg, "collier"))
            # plaque de poitrail ; son coin bas intérieur est relevé : en virage sur place, le sein du cheval externe
            # monte jusqu'à y 25,3 et |z| 4,7 dans le repère de l'épaule
            boxz(m, B, "collier_poitrail" + suf, X_POITRAIL, X_POITRAIL + 0.55, y0, y1, sg, 4.85, z0,
                 {"all": "trim", "west": "collier_av", "east": "collier_av"})
            boxz(m, B, "collier_poitrail_int" + suf, X_POITRAIL, X_POITRAIL + 0.55, 25.45, y1, sg, 3.45, 4.85,
                 {"all": "trim", "west": "collier_av", "east": "collier_av"})
            # jupe festonnée sous le poitrail (devant l'épaule) et sur le côté
            boxz(m, B, "jupe_avant" + suf, X_POITRAIL + 0.05, X_POITRAIL + 0.4, 21.95, y0, sg, 6.3, z1 - 0.05,
                 {"all": "trim", "west": "jupe", "east": "jupe"})
            boxz(m, B, "jupe_flanc" + suf, X_POITRAIL + 0.4, -11.6, 21.95, y0, sg, z1 - 0.35, z1 - 0.05,
                 {"all": "trim", out_face(sg): "jupe", in_face(sg): "jupe"})
            boxz(m, B, "jupe_dags_avant" + suf, X_POITRAIL + 0.15, X_POITRAIL + 0.25, 20.6, 22.0, sg, 6.3, z1 - 0.05,
                 {"all": None, "west": "dags_col", "east": "dags_col"})
            boxz(m, B, "jupe_dags_flanc" + suf, X_POITRAIL + 0.4, -11.6, 20.6, 22.0, sg, z1 - 0.2, z1 - 0.15,
                 {"all": None, out_face(sg): "dags_col", in_face(sg): "dags_col"})
            # attelle (hame) dorée le long de la bande oblique, boule au sommet
            za, zb = zr(sg, z1, z1 + 0.45)
            FLAT.strap(m, B, "attelle" + suf, (-5.1, 34.3), (-9.0, 29.0), 1.0, za, zb, "gold")
            za, zb = zr(sg, z1 - 0.3, z1 + 0.95)
            m.cube(B, "attelle_boule" + suf, (-5.85, 34.0, za), (-4.45, 35.4, zb), "gold")
            # grand médaillon à gemme sur le devant du poitrail (octogone d'or, gemme au centre)
            mz, my, r = 7.0, (y0 + y1) / 2, 2.35
            for k, ang in enumerate((0.0, 45.0)):
                za, zb = zr(sg, mz - r * 0.93, mz + r * 0.93)
                zc = (za + zb) / 2
                m.cube(B, "medaillon%d%s" % (k, suf), (X_POITRAIL - 0.45, my - r * 0.93, za),
                       (X_POITRAIL, my + r * 0.93, zb), "gold", rotation=(ang, 0, 0),
                       origin=(X_POITRAIL - 0.225, my, zc))
            za, zb = zr(sg, mz - 0.95, mz + 0.95)
            m.cube(B, "medaillon_gemme" + suf, (X_POITRAIL - 0.8, my - 0.95, za), (X_POITRAIL - 0.45, my + 0.95, zb),
                   {"all": "gold", "west": "gemme"})
            # bossette d'attelage à la pointe de l'épaule : hexagone d'or et gemme, ou rouage
            if self.th.get("rouage"):
                self.rouage(B, (xb, yb, 0), sg, z1, 2.5, self.th["rouage"])
            else:
                self.bossette(B, (xb, yb), sg, z1, 4.2)

        sides(epaule)
        # arc du collier au garrot : côtés au-dessus des épaules, milieu au-dessus de la crinière
        x0, x1 = X_GARROT
        sides(lambda sg, suf: boxz(m, "BaseFront", "collier_garrot" + suf, x0, x1, 32.6, 33.85, sg, 4.0, 9.2,
                                   {"all": "trim", out_face(sg): "collier", "up": "collier"}))
        m.cube("BaseFront", "collier_garrot", (x0, 33.85, -4.2), (x1, 34.7, 4.2), {"all": "trim", "up": "collier"})
        m.cube("BaseFront", "collier_garrot_boucle", (x0 + 0.5, 34.7, -0.8), (x1 - 0.5, 35.05, 0.8), "gold")

    def bossette(self, bone, c, sg, z_in, f):
        """Bossette hexagonale (trois rectangles à 0, 60, 120 deg) + hexagone intérieur + gemme."""
        m = self.m
        suf = "_g" if sg < 0 else "_d"
        s = f / math.sqrt(3)
        for k, ang in enumerate((0.0, 60.0, 120.0)):
            za, zb = zr(sg, z_in, z_in + 0.55)
            m.cube(bone, "bossette%d%s" % (k, suf), (c[0] - s / 2, c[1] - f / 2, za), (c[0] + s / 2, c[1] + f / 2, zb),
                   "gold", rotation=(0, 0, ang), origin=(c[0], c[1], (za + zb) / 2))
        f2 = f * 0.62
        s2 = f2 / math.sqrt(3)
        for k, ang in enumerate((0.0, 60.0, 120.0)):
            za, zb = zr(sg, z_in + 0.55, z_in + 0.8)
            m.cube(bone, "bossette_c%d%s" % (k, suf), (c[0] - s2 / 2, c[1] - f2 / 2, za),
                   (c[0] + s2 / 2, c[1] + f2 / 2, zb), "dark", rotation=(0, 0, ang), origin=(c[0], c[1], (za + zb) / 2))
        za, zb = zr(sg, z_in + 0.8, z_in + 1.15)
        m.cube(bone, "bossette_gemme" + suf, (c[0] - 0.75, c[1] - 0.75, za), (c[0] + 0.75, c[1] + 0.75, zb),
               {"all": "gold", out_face(sg): "gemme"})

    def rouage(self, bone, c, sg, z_in, r, mat):
        """Rouage : deux carrés croisés (8 dents) + moyeu + axe, posé sur le flanc (face extérieure)."""
        m = self.m
        suf = "_g" if sg < 0 else "_d"
        za, zb = zr(sg, z_in, z_in + 0.5)
        for k, ang in enumerate((0.0, 45.0)):
            m.cube(bone, "rouage%d%s" % (k, suf), (c[0] - r * 0.72, c[1] - r * 0.72, za),
                   (c[0] + r * 0.72, c[1] + r * 0.72, zb), mat, rotation=(0, 0, ang), origin=(c[0], c[1], (za + zb) / 2))
        za, zb = zr(sg, z_in + 0.45, z_in + 0.85)
        m.cube(bone, "rouage_moyeu" + suf, (c[0] - r * 0.5, c[1] - r * 0.5, za), (c[0] + r * 0.5, c[1] + r * 0.5, zb),
               "gold")
        za, zb = zr(sg, z_in + 0.8, z_in + 1.15)
        m.cube(bone, "rouage_axe" + suf, (c[0] - 0.4, c[1] - 0.4, za), (c[0] + 0.4, c[1] + 0.4, zb),
               {"all": "gold", out_face(sg): "gemme"})

    # ------------------------------------------------------------ caparaçon (Middle)
    def caparacon(self):
        """Caparaçon d'une pièce (os Middle) : des épaules à la croupe, dessus fermé entre garrot et rein, large galon
        d'or et lambrequins en bas, grand médaillon sur chaque flanc."""
        m = self.m
        xa, xm, xr = X_DRAP
        y0, y1 = Y_DRAP

        def flanc(sg, suf):
            a0, a1 = Z_DRAP_AV
            boxz(m, "Middle", "caparacon_avant" + suf, xa, xm, y0, y1, sg, a0, a1,
                 side_mats(sg, "drap_av", "cloth2", top="cloth"))
            p0, p1 = Z_DRAP
            boxz(m, "Middle", "caparacon" + suf, xm, xr, y0, y1, sg, p0, p1, side_mats(sg, "drap", "cloth2", top="cloth"))
            boxz(m, "Middle", "lambrequins_avant" + suf, xa, xm, Y_DAGS, y0 + 0.05, sg, a1 - 0.05, a1,
                 {"all": None, out_face(sg): "dags", in_face(sg): "dags"})
            boxz(m, "Middle", "lambrequins" + suf, xm, xr, Y_DAGS, y0 + 0.05, sg, p1 - 0.05, p1,
                 {"all": None, out_face(sg): "dags", in_face(sg): "dags"})
            # grand médaillon du flanc : disque d'or (octogone) et emblème
            cx, cy, r = 5.4, 21.9, 3.1
            for k, ang in enumerate((0.0, 45.0)):
                za, zb = zr(sg, p1, p1 + 0.3)
                m.cube("Middle", "medaillon_flanc%d%s" % (k, suf), (cx - r * 0.93, cy - r * 0.93, za),
                       (cx + r * 0.93, cy + r * 0.93, zb), "gold", rotation=(0, 0, ang), origin=(cx, cy, (za + zb) / 2))
            boxz(m, "Middle", "medaillon_flanc_embleme" + suf, cx - r * 0.85, cx + r * 0.85, cy - r * 0.85, cy + r * 0.85,
                 sg, p1 + 0.3, p1 + 0.36, {"all": None, out_face(sg): "medaille"})

        sides(flanc)
        z = Z_DRAP[1]
        m.cube("Middle", "caparacon_dessus", (X_DESSUS[0], Y_DESSUS[0], -z), (X_DESSUS[1], Y_DESSUS[1], z),
               {"all": "trim", "up": "cloth", "down": "cloth2"})

    # ------------------------------------------------------------ harnais (Middle)
    def harnais(self):
        """Sellette à clefs d'or, sangle, traits le long des flancs, avaloire autour de la croupe."""
        m = self.m
        s0, s1 = Z_SANGLE
        xs0, xs1 = X_SANGLE
        lea = "leather"
        # sellette (coussin de dos) et son rembourrage au-dessus du dessus du caparaçon
        m.cube("Middle", "sellette", (-2.9, 32.4, -5.0), (-0.45, 33.4, 5.0), {"all": lea, "up": "collier"})
        m.cube("Middle", "sellette_dessous", (-2.9, Y_DESSUS[1], -4.6), (-0.45, 32.4, 4.6), lea)
        for sg, suf in ((-1, "_g"), (1, "_d")):
            za, zb = zr(sg, 2.4, 2.8)
            m.cube("Middle", "clef" + suf, (-2.7, 33.4, za), (-1.2, 34.9, zb),
                   {"all": None, "north": "anneau", "south": "anneau"})
        m.cube("Middle", "sellette_bouton", (-2.4, 33.4, -0.7), (-1.5, 34.0, 0.7), "gold")

        def cote(sg, suf):
            # sangle : du bord de la sellette, par-dessus le caparaçon, jusque sous le ventre (boucle d'or)
            boxz(m, "Middle", "sangle_dessus" + suf, xs0, xs1, Y_DESSUS[1], Y_DESSUS[1] + 0.35, sg, 4.6, s1, lea)
            boxz(m, "Middle", "sangle" + suf, xs0, xs1, 15.0, Y_DESSUS[1] + 0.35, sg, s0, s1, lea)
            boxz(m, "Middle", "sangle_boucle" + suf, xs0 - 0.15, xs1 + 0.15, 17.6, 18.8, sg, s1, s1 + 0.2, "gold")
            # trait : de la bossette de l'épaule vers l'arrière, crochet rond à l'avant
            t0, t1 = Y_TRAIT
            boxz(m, "Middle", "trait" + suf, X_TRAIT[0], X_TRAIT[1], t0, t1, sg, s0, s1 - 0.05, lea)
            boxz(m, "Middle", "trait_crochet" + suf, X_TRAIT[0] - 0.9, X_TRAIT[0] + 0.3, t0 - 0.25, t1 + 0.25, sg, s0,
                 s1 + 0.15, {"all": "gold", out_face(sg): "gemme"})
            # avaloire : autour de la croupe, sur le caparaçon, avec sa barre de hanche
            p1 = Z_DRAP[1]
            boxz(m, "Middle", "avaloire" + suf, 9.0, X_DRAP[2], 22.9, 24.1, sg, p1, p1 + 0.3, lea)
            boxz(m, "Middle", "avaloire_hanche" + suf, 12.6, 13.6, 24.1, 26.8, sg, p1, p1 + 0.25, lea)
            boxz(m, "Middle", "avaloire_anneau" + suf, 12.3, 13.9, 22.7, 24.3, sg, p1 + 0.3, p1 + 0.5, "gold")

        sides(cote)

    # ------------------------------------------------------------ housse de croupe (Base)
    def housse(self):
        """Housse de croupe (os Base) : dessus galonné à grand emblème, pans par-dessus le caparaçon, lambrequins."""
        m = self.m
        x0, x1, xt = X_HOUSSE
        h0, h1 = Y_HOUSSE
        z0, z1 = Z_HOUSSE

        def pan(sg, suf):
            boxz(m, "Base", "housse" + suf, x0, x1, Y_HOUSSE_BAS, h1, sg, z0, z1, side_mats(sg, "housse", "cloth2"))
            boxz(m, "Base", "housse_lambrequins" + suf, x0, x1, Y_HOUSSE_BAS - 0.7, Y_HOUSSE_BAS + 0.05, sg, z1 - 0.05,
                 z1, {"all": None, out_face(sg): "dags", in_face(sg): "dags"})

        sides(pan)
        m.cube("Base", "housse_dessus", (x0, h0, -z1), (xt, h1, z1), {"all": "trim", "up": "housse_dessus",
                                                                      "down": "cloth2"})
        m.cube("Base", "croupiere", (x0 + 0.4, h1, -0.45), (xt, h1 + 0.3, 0.45), "leather")
        m.cube("Base", "croupiere_medaillon", (8.4, h1 + 0.3, -1.9), (12.2, h1 + 0.6, 1.9), {"all": "gold",
                                                                                              "up": "medaille"})

    def build(self):
        self.tete()
        self.encolure()
        self.collier()
        self.caparacon()
        self.harnais()
        self.housse()
        extra = EXTRAS.get(self.aid)
        if extra:
            extra(self)
        return self

    def save(self):
        aid = self.aid
        png = os.path.join(cl.ASSETS, "textures/entity/caravane_armure_%s.png" % aid)
        self.atlas.save(png)
        path = os.path.join(cl.ASSETS, "models/entity/caravane_armure_%s.bbmodel" % aid)
        self.m.save(path)
        bb = os.path.join(cl.ROOT, "blockbench/caravane_armure_%s.bbmodel" % aid)
        shutil.copyfile(path, bb)
        return self.m.count()


# ---------------------------------------------------------------- accessoires de thème

# canons (os, x0, x1, z0, z1) et sabots : cotes de forme des protections (le jeu est ajouté autour)
CANONS = {"FrontLeftShin": (-10.0, -7.0, -5.25, -2.25), "FrontRightShin": (-10.0, -7.0, 2.25, 5.25),
          "Bone6": (12.5, 15.5, -5.0, -2.0), "Bone13": (12.5, 15.5, 2.0, 5.0)}
SABOTS = {"HoofFrontLeft": (-11.25, -7.75, -5.5, -2.0), "HoofFrontRight": (-11.25, -7.75, 2.0, 5.5),
          "HoofBackLeft": (11.25, 14.75, -5.25, -1.75), "HooftBackRight": (11.25, 14.75, 1.75, 5.25)}
NOM_JAMBE = {"FrontLeftShin": "av_g", "FrontRightShin": "av_d", "Bone6": "ar_g", "Bone13": "ar_d",
             "HoofFrontLeft": "av_g", "HoofFrontRight": "av_d", "HoofBackLeft": "ar_g", "HooftBackRight": "ar_d"}


def _armure_methods():
    def jambieres(self, mat, bord=None, avant=(5.0, 6.9), arriere=(5.2, 7.6), c=0.3, t=0.35):
        """Protections de canon : quatre plaques autour de chaque canon (avec jeu), bords."""
        m = self.m
        for bone, (x0, x1, z0, z1) in CANONS.items():
            self.groupe(bone)
            y0, y1 = avant if bone.startswith("Front") else arriere
            n = NOM_JAMBE[bone]
            X0, X1, Z0, Z1 = x0 - c, x1 + c, z0 - c, z1 + c
            m.cube(bone, "jambiere_devant_" + n, (X0 - t, y0, Z0 - t), (X0, y1, Z1 + t), mat)
            m.cube(bone, "jambiere_derriere_" + n, (X1, y0, Z0 - t), (X1 + t, y1 - 0.8, Z1 + t), mat)
            m.cube(bone, "jambiere_gauche_" + n, (X0, y0, Z0 - t), (X1, y1, Z0), mat)
            m.cube(bone, "jambiere_droite_" + n, (X0, y0, Z1), (X1, y1, Z1 + t), mat)
            if bord:
                ext = (Z0 - t - 0.2, Z0 - t) if z0 < 0 else (Z1 + t, Z1 + t + 0.2)
                m.cube(bone, "jambiere_bord_ext_" + n, (X0 - t, y1 - 0.7, ext[0]), (X1 + t, y1, ext[1]), bord)
                m.cube(bone, "jambiere_bord_av_" + n, (X0 - t - 0.2, y1 - 0.7, Z0 - t), (X0 - t, y1, Z1 + t), bord)
                m.cube(bone, "jambiere_bord_bas_" + n, (X0 - t - 0.2, y0 + 0.4, Z0 - t), (X0 - t, y0 + 0.9, Z1 + t), bord)

    def sabots_glow(self, y=(0.05, 0.6), c=0.08, t=0.2):
        """Cerclage lumineux des sabots (devant et côtés : l'arrière du sabot frôle le canon quand il se plie)."""
        m = self.m
        for bone, (x0, x1, z0, z1) in SABOTS.items():
            self.groupe(bone)
            n = NOM_JAMBE[bone]
            X0, X1, Z0, Z1 = x0 - c, x1 + c, z0 - c, z1 + c
            m.cube(bone, "glow_sabot_devant_" + n, (X0 - t, y[0], Z0 - t), (X0, y[1], Z1 + t), "glow")
            m.cube(bone, "glow_sabot_gauche_" + n, (X0, y[0], Z0 - t), (X1 - 0.6, y[1], Z0), "glow")
            m.cube(bone, "glow_sabot_droite_" + n, (X0, y[0], Z1), (X1 - 0.6, y[1], Z1 + t), "glow")

    def yeux_glow(self, taille=1.0):
        """Yeux lumineux : décalques émissifs posés sur l'oeil (os Skull)."""
        m = self.m
        d = (1.0 - taille) / 2

        def oeil(sg, suf):
            z0, z1 = zr(sg, 3.14, 3.24)
            FACE.box(m, "Skull", "glow_oeil" + suf, (2.35 + d, -2.6 + d, z0), (3.15 - d, -1.6 - d, z1),
                     {"all": None, out_face(sg): "glow"})
        sides(oeil)

    def runes_encolure(self, droite=True):
        """Runes lumineuses sur les côtés de l'encolure (décalques émissifs, os MainNeck1)."""
        m = self.m
        NECK.box(m, "MainNeck1", "glow_runes_encolure_g", (7.4, -3.6, -3.2), (11.0, -0.9, -3.08),
                 {"all": None, "north": "runes"})
        if droite:
            NECK.box(m, "MainNeck1", "glow_runes_encolure_d", (7.4, -5.2, 3.08), (10.6, -3.2, 3.2),
                     {"all": None, "south": "runes"})

    def symboles_glow(self):
        """Symbole lumineux sur chaque médaillon de flanc et sur la croupe."""
        m = self.m
        p1 = Z_DRAP[1]
        cx, cy, r = 5.4, 21.9, 3.1

        def flanc(sg, suf):
            boxz(m, "Middle", "glow_symbole" + suf, cx - r * 0.85, cx + r * 0.85, cy - r * 0.85, cy + r * 0.85, sg,
                 p1 + 0.36, p1 + 0.4, {"all": None, out_face(sg): "glowsym"})
        sides(flanc)
        h1 = Y_HOUSSE[1]
        m.cube("Base", "glow_symbole_croupe", (8.6, h1 + 0.6, -1.7), (12.0, h1 + 0.64, 1.7), {"all": None,
                                                                                               "up": "glowsym"})

    def runes_drap(self):
        """Frise de runes lumineuses le long du bas du caparaçon (au-dessus du galon)."""
        m = self.m

        def flanc(sg, suf):
            a1, p1 = Z_DRAP_AV[1], Z_DRAP[1]
            boxz(m, "Middle", "glow_runes_drap_avant" + suf, X_DRAP[0] + 0.6, X_DRAP[1] - 0.6, 18.4, 19.4, sg, a1,
                 a1 + 0.03, {"all": None, out_face(sg): "runes"})
            boxz(m, "Middle", "glow_runes_drap" + suf, X_DRAP[1] + 1.3, X_DRAP[2] - 0.6, 18.4, 19.4, sg, p1,
                 p1 + 0.03, {"all": None, out_face(sg): "runes"})
        sides(flanc)

    def ornements_crins(self, mats, pas=(2.5, 5.0, 7.5, 10.0), taille=0.8):
        """Petits ornements (perles, fleurs) sur le dessus gauche de l'encolure (les crins tombent à droite)."""
        m = self.m
        for k, a in enumerate(pas):
            NECK.box(m, "MainNeck1", "ornement_crins%d" % k, (a, 0.05, -2.3), (a + taille, 0.05 + taille, -2.3 + taille),
                     mats[k % len(mats)])

    for f in (jambieres, sabots_glow, yeux_glow, runes_encolure, symboles_glow, runes_drap, ornements_crins):
        setattr(Armure, f.__name__, f)


_armure_methods()


def extra_royale(a):
    pass


def extra_guerrier(a):
    pass


def extra_druide(a):
    m = a.m
    a.ornements_crins(["fleur", "fleur2", "trim"], pas=(4.8, 6.8, 8.8, 10.8, 12.6), taille=0.9)
    z1 = Z_COLLIER[1]

    def lierre(sg, suf):
        # guirlande de lierre fleuri sur la bande oblique du collier
        B = "FrontLeft" if sg < 0 else "FrontRight"
        za, zb = zr(sg, z1, z1 + 0.45)
        FLAT.strap(m, B, "lierre_collier" + suf, (-6.2, 31.6), (-8.6, 28.6), 1.1, za, zb, "feuilles")
        za, zb = zr(sg, z1 + 0.45, z1 + 0.75)
        m.cube(B, "fleur_collier" + suf, (-7.8, 29.9, za), (-7.0, 30.7, zb), "fleur")
    sides(lierre)
    h1 = Y_HOUSSE[1]
    m.cube("Base", "feuilles_croupe", (13.0, h1 + 0.3, -1.4), (14.8, h1 + 0.9, 1.4), "feuilles")
    m.cube("Base", "fleur_croupe", (13.5, h1 + 0.9, -0.4), (14.3, h1 + 1.3, 0.4), "fleur")


def extra_arcanique(a):
    m = a.m
    a.yeux_glow(0.8)
    a.runes_encolure()
    a.symboles_glow()
    a.runes_drap()
    # cristaux sur le dessus de l'encolure (côté gauche, hors des crins)
    for k, (a0, hgt) in enumerate(((5.0, 1.6), (7.6, 2.2), (10.2, 1.8))):
        NECK.box(m, "MainNeck1", "glow_cristal_crins%d" % k, (a0, 0.4, -2.2), (a0 + 0.9, hgt + 0.4, -1.3), "cristal",
                 spin=-18.0)
    # runes lumineuses sur la plaque du chanfrein et gemme du front
    FACE.box(m, "Skull", "glow_runes_chanfrein", (5.0, 0.55, -2.4), (10.0, 0.6, 2.4), {"all": None, "up": "runes"})
    FACE.box(m, "Skull", "glow_gemme", (2.0, 1.45, -0.55), (3.1, 1.95, 0.55), "cristal")


def extra_ingenieur(a):
    m = a.m
    h1 = Y_HOUSSE[1]
    # tuyaux de cuivre en arceau sur la housse et manomètre
    for sg, suf in ((-1, "_g"), (1, "_d")):
        z0, z1 = zr(sg, 2.2, 3.0)
        m.cube("Base", "tuyau" + suf, (4.6, h1, z0), (5.4, h1 + 2.2, z1), "cuivre")
        z0, z1 = zr(sg, 2.05, 3.15)
        m.cube("Base", "tuyau_bague" + suf, (4.45, h1 + 1.0, z0), (5.55, h1 + 1.4, z1), "laiton")
    m.cube("Base", "tuyau_traverse", (4.6, h1 + 2.2, -3.0), (5.4, h1 + 3.0, 3.0), "cuivre")
    m.cube("Base", "tuyau_vanne", (4.4, h1 + 3.0, -0.9), (5.6, h1 + 3.3, 0.9), "laiton")
    m.cube("Base", "manometre", (13.0, h1 + 0.3, -1.2), (15.4, h1 + 1.0, 1.2), {"all": "laiton", "up": "verre"})
    a.jambieres("laiton", bord="cuivre")


def extra_industrielle(a):
    m = a.m
    z1 = Z_COLLIER[1]
    hz = Z_HOUSSE[1]

    def piston(sg, suf):
        B = "FrontLeft" if sg < 0 else "FrontRight"
        za, zb = zr(sg, z1, z1 + 1.1)
        m.cube(B, "piston_cylindre" + suf, (-7.6, 29.0, za), (-6.4, 31.6, zb), "metal")
        za, zb = zr(sg, z1, z1 + 1.25)
        m.cube(B, "piston_bague" + suf, (-7.75, 30.9, za), (-6.25, 31.3, zb), "gold")
        za, zb = zr(sg, z1 + 0.3, z1 + 0.8)
        m.cube(B, "piston_tige" + suf, (-7.25, 28.4, za), (-6.75, 29.0, zb), "cuivre")
        # évents lumineux sur la housse de croupe
        boxz(m, "Base", "glow_event" + suf, 9.4, 13.6, 29.7, 31.5, sg, hz, hz + 0.25, {"all": "metal",
                                                                                      out_face(sg): "grille"})
        boxz(m, "Base", "event_cadre" + suf, 9.1, 13.9, 29.4, 29.7, sg, hz, hz + 0.3, "gold")
    sides(piston)
    a.jambieres("metal", bord="gold")


def extra_ruines(a):
    m = a.m
    a.runes_encolure()
    a.ornements_crins(["trim", "os_perle", "trim", "os_perle"], pas=(4.8, 7.0, 9.2, 11.4), taille=0.7)
    hz = Z_HOUSSE[1]
    h1 = Y_HOUSSE[1]

    def plumes(sg, suf):
        z0, z1 = zr(sg, 3.7, 4.0)
        FACE.box(m, "Skull", "plume" + suf, (0.55, -0.4, z0), (1.45, 3.0, z1), "plume")
        # bande de runes lumineuses sur la housse
        boxz(m, "Base", "glow_runes_housse" + suf, 3.0, 15.0, 29.6, 31.4, sg, hz, hz + 0.03,
             {"all": None, out_face(sg): "runes"})
    sides(plumes)
    m.cube("Base", "mousse_croupe", (4.0, h1, -2.6), (5.2, h1 + 0.45, 2.6), "mousse")
    m.cube("Base", "glow_cristal_croupe", (13.6, h1 + 0.2, -0.45), (14.5, h1 + 1.6, 0.45), "glow", rotation=(0, 45, 0))
    m.cube("Base", "glow_cristal_croupe2", (14.6, h1 + 0.2, -1.6), (15.3, h1 + 1.1, -0.9), "glow", rotation=(0, 30, 0))


def extra_corsaire(a):
    m = a.m
    z1 = Z_COLLIER[1]
    y0 = Y_POITRAIL[0]

    def chaine(sg, suf):
        B = "FrontLeft" if sg < 0 else "FrontRight"
        # chaîne d'or en guirlande sous la bande du collier, sur la jupe
        for k, (x, dy) in enumerate(((-14.6, -0.4), (-13.7, -0.85), (-12.8, -1.1), (-11.9, -1.1), (-11.0, -0.85),
                                     (-10.1, -0.4))):
            za, zb = zr(sg, z1, z1 + 0.3)
            m.cube(B, "chaine%d%s" % (k, suf), (x, y0 + dy - 0.55, za), (x + 0.8, y0 + dy - 0.05, zb), "gold")
        # bande rouge sur le collier
        za, zb = zr(sg, z1, z1 + 0.1)
        boxz(m, B, "collier_rouge" + suf, X_POITRAIL + 0.6, -8.4, y0 + 1.1, y0 + 1.9, sg, z1, z1 + 0.08, "rouge")
    sides(chaine)
    a.jambieres("metal", bord="rouge")


def extra_archimage(a):
    m = a.m
    a.symboles_glow()
    a.sabots_glow()
    # cristal lumineux sur le front, serti d'or
    FACE.box(m, "Skull", "cristal_serti", (2.0, 1.45, -0.8), (3.6, 1.75, 0.8), "gold")
    FACE.box(m, "Skull", "glow_cristal_front", (2.35, 1.7, -0.45), (3.25, 2.6, 0.45), "cristal", spin=45.0)


def extra_chasseur(a):
    m = a.m
    a.yeux_glow(0.7)

    def corne(sg, suf):
        # cornes d'os vers l'arrière, de part et d'autre de la nuque : trois tronçons qui se recourbent
        start = FACE.p(-0.9, -1.7, 4.1 * sg)
        for k, (deg, ln, w) in enumerate(((50.0, 1.7, 1.0), (30.0, 1.3, 0.7), (15.0, 0.9, 0.45))):
            fr = Frame(start, deg)
            fr.box(m, "Skull", "corne%d%s" % (k, suf), (-0.2 if k else -0.6, -w / 2, -w / 2), (ln, w / 2, w / 2), "os")
            start = fr.p(ln - 0.15, 0.0, 0.0)
        # plaques d'os sur la bande oblique du collier
        B = "FrontLeft" if sg < 0 else "FrontRight"
        za, zb = zr(sg, Z_COLLIER[1], Z_COLLIER[1] + 0.35)
        for k, (p0, p1) in enumerate((((-6.0, 32.2), (-7.0, 30.9)), ((-7.4, 30.3), (-8.4, 29.0)))):
            FLAT.strap(m, B, "plaque_os%d%s" % (k, suf), p0, p1, 1.6, za, zb, "os")
    sides(corne)
    # crête d'os sur la housse de croupe
    h1 = Y_HOUSSE[1]
    for k, x in enumerate((4.2, 6.0, 13.2, 14.8)):
        m.cube("Base", "crete%d" % k, (x, h1 + 0.3, -0.4), (x + 0.8, h1 + 1.5, 0.4), "os")
        m.cube("Base", "crete_pointe%d" % k, (x + 0.15, h1 + 1.5, -0.25), (x + 0.65, h1 + 2.3, 0.25), "os")
    a.jambieres("os", bord="ecailles")


EXTRAS = {"royale": extra_royale, "guerrier": extra_guerrier, "druide": extra_druide, "arcanique": extra_arcanique,
          "ingenieur": extra_ingenieur, "industrielle": extra_industrielle, "ruines": extra_ruines,
          "corsaire": extra_corsaire, "archimage": extra_archimage, "chasseur_dragons": extra_chasseur}


def main():
    ids = sys.argv[1:] or list(THEMES)
    for aid in ids:
        n = Armure(aid).build().save()
        print("caravane_armure_%s : %d cubes" % (aid, n))


if __name__ == "__main__":
    main()
