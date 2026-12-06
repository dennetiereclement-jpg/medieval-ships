#!/usr/bin/env python3
"""Les 10 armures de chevaux de caravane (1.42.0) : un .bbmodel + une texture par caravane.

    python3 tools/caravanes_chevaux/armures.py [id ...]

Écrit src/main/resources/assets/medievalships/models/entity/caravane_armure_<id>.bbmodel, sa copie
blockbench/caravane_armure_<id>.bbmodel et textures/entity/caravane_armure_<id>.png.

Contrat (docs/CARAVANES_CHEVAUX.md) : repère brut du cheval (pixels, le cheval regarde -X, sa gauche en -Z), au repos ;
chaque groupe de premier niveau porte le nom exact de l'os qu'il suit ; éléments en coordonnées absolues ; éléments
« glow* » émissifs. Les cotes ci-dessous sont nos choix de forme (mesurés pour passer autour du cheval avec du jeu
pendant les allures, voir rendu.py --verif) : aucune géométrie du cheval externe n'est recopiée.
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
# visage (chanfrein) : incliné de 43,5 deg ; s = distance depuis le haut du front vers le bout du nez, h = hauteur au-dessus
# de la surface du chanfrein, z = côté (gauche négatif)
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
        size = hi - lo
        R = self.R @ cl.rz_axes(spin)
        center = self.o + self.R @ v3(self.fa * c[0], c[1], c[2])
        if self.fa < 0:
            pass
        return m.oriented(bone, name, center, R, size, mats)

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


# couches des flancs (|z|, pixels) : chaque os a sa couche, avec assez de jeu pour les roulis des allures
Z_EPAULE = {"bande": (8.3, 8.65), "galon": (8.2, 8.75)}            # FrontLeft / FrontRight
Z_FLANC = {"drap": (9.15, 9.55), "galon": (9.3, 9.7), "sangle": (9.5, 9.85)}   # Middle
Z_CROUPE = {"drap": (8.25, 8.6), "galon": (8.35, 8.7)}             # Base
Y_BRICOLE = (25.8, 28.4)          # au-dessus des pectoraux, sous la gorge
X_BRICOLE_FIN = -7.0              # la bricole s'arrête avant le caparaçon (l'épaule recule jusqu'à 2 px)
X_DESSUS = (-1.0, 4.0)            # dessus du caparaçon (entre la sellette du garrot et la croupière)
X_SANGLE = (-0.2, 1.0)
X_CROUPE_FIN = 14.8               # avant la queue

FACE = Frame(FACE_O, FACE_A, flip_a=True)        # a = s (vers le nez)
SKULL = Frame(FACE_O, 15.0)
NECK = Frame(NECK_O, NECK_A)
AX = cl.rz_axes(0.0)

# ---------------------------------------------------------------- thèmes
THEMES = {
    "royale": dict(nom="Royale", cloth="203f8c", cloth2="182f66", trim="dcaa3a", leather="3b2617", metal="2e2f3a",
                   motif=mo.FLEUR, symbol=mo.LION, emblem=mo.LION, crinet=True, chanfrein="coiffe", glow="ffd77a"),
    "guerrier": dict(nom="Guerrier", cloth="8e1c1c", cloth2="5e1212", trim="d8a23a", leather="2f1d12", metal="8a8f99",
                     motif=mo.CROIX, symbol=mo.EPEES, emblem=mo.EPEES, crinet=False, chanfrein="coussin", glow="ffb050"),
    "druide": dict(nom="Druide", cloth="3d6b2a", cloth2="2c4f1f", trim="c9a440", leather="5a3c22", metal="7a5a34",
                   motif=mo.FEUILLE, symbol=mo.ARBRE, emblem=mo.ARBRE, crinet=False, chanfrein="feuilles", glow="c8f080"),
    "arcanique": dict(nom="Arcanique", cloth="5b2a8c", cloth2="3a1a5e", trim="c99a3a", leather="2a1a30", metal="3b2c4a",
                      motif=mo.ETINCELLE, symbol=mo.ROUE, emblem=mo.ETOILE, crinet=False, chanfrein="plaque",
                      glow="c070ff"),
    "ingenieur": dict(nom="Ingénieur", cloth="4a2a4e", cloth2="3a2620", trim="c08a3c", leather="3a2418", metal="b07a3a",
                      motif=mo.ROUAGE, symbol=mo.ENGRENAGE, emblem=mo.ENGRENAGE, crinet=False, chanfrein="lunettes",
                      glow="ffb060", poitrail="leather", rouage="laiton"),
    "industrielle": dict(nom="Industrielle", cloth="1e1e22", cloth2="2a2a30", trim="d4a43c", leather="1a1614",
                         metal="26262c", motif=mo.ROUAGE, symbol=mo.FLAMME_ROUE, emblem=mo.ENGRENAGE, crinet=True,
                         chanfrein="plaque", glow="ff8a20", rouage="gold"),
    "ruines": dict(nom="Ruines", cloth="8a6a44", cloth2="5c4a32", trim="2fb8a8", leather="5a3e24", metal="7d8578",
                   motif=mo.SPIRALE, symbol=mo.VISAGE, emblem=mo.VISAGE, crinet=False, chanfrein="tribal",
                   glow="40f0e0"),
    "corsaire": dict(nom="Corsaire", cloth="1a1416", cloth2="7a1418", trim="d6a640", leather="1e1414", metal="2a2224",
                     motif=mo.LOSANGE, symbol=mo.CRANE, emblem=mo.CRANE, crinet=True, chanfrein="plaque",
                     glow="ff9040"),
    "archimage": dict(nom="Archimage", cloth="4b1f7a", cloth2="d2a23c", trim="e8b84a", leather="2a1640", metal="d9a83e",
                      motif=mo.ETOILE[2:5], symbol=mo.GRIMOIRE, emblem=mo.ETOILE, crinet=True, chanfrein="plaque",
                      glow="b860ff"),
    "chasseur_dragons": dict(nom="Chasseur de dragons", cloth="7c1a12", cloth2="4a120c", trim="c88a3a",
                             leather="2a1a12", metal="9a2a1a", motif=mo.ECAILLE, symbol=mo.DRAGON, emblem=mo.DRAGON,
                             crinet=True, chanfrein="os", glow="ff7a2a"),
}


# ---------------------------------------------------------------- atlas d'une armure

def build_atlas(aid, th):
    A = cl.Atlas(256, 256, density=2)
    C, C2, T, L, M = (hexc(th[k]) for k in ("cloth", "cloth2", "trim", "leather", "metal"))
    G = hexc(th["glow"])
    A.alloc("cloth", 64, 64)
    A.paint("cloth", cl.cloth(64, 64, C, aid + "c", th["motif"], T, step=(11, 10)))
    A.alloc("panel", 48, 60, mode="full")
    A.paint("panel", cl.panel(48, 60, C, T, cl.scale_mask(th["symbol"], 2), T, aid + "p", th["motif"], T))
    A.alloc("croupe", 44, 60, mode="full")
    A.paint("croupe", cl.panel(44, 60, C, T, None, T, aid + "q", th["motif"], T))
    A.alloc("cloth2", 32, 32)
    A.paint("cloth2", cl.cloth(32, 32, C2, aid + "c2", None, T))
    A.alloc("emblem", 32, 32, mode="full")
    A.paint("emblem", cl.emblem(32, 32, cl.scale_mask(th["emblem"], 1), C2 * 0.9, T, T, aid + "e"))
    A.alloc("crinet", 32, 24, mode="full")
    cr = cl.metal(32, 24, M, aid + "cr", rivet=T, rivet_step=6)
    cr[0:2, :, :3] = T
    cr[-2:, :, :3] = T * 0.8
    A.paint("crinet", cr)
    A.alloc("trim", 64, 8)
    A.paint("trim", cl.braid(64, 8, T, aid + "t"))
    A.alloc("leather", 64, 8)
    A.paint("leather", cl.leather(64, 8, L, aid + "l"))
    A.alloc("metal", 64, 32)
    A.paint("metal", cl.metal(64, 32, M, aid + "m", rivet=T * 0.9))
    A.alloc("gold", 16, 16)
    A.paint("gold", cl.gold(16, 16, T, aid + "g"))
    A.alloc("fringe", 128, 4, density=4)
    A.paint("fringe", cl.fringe(128, 4, C * 0.95, T, aid + "f", period=4))
    A.alloc("glow", 16, 16)
    A.paint("glow", cl.glow(16, 16, G, aid + "w"))
    A.alloc("runes", 64, 16, density=4)
    A.paint("runes", cl.runes(64, 16, G, aid + "r"))
    A.alloc("dark", 16, 16)
    A.paint("dark", cl.flat(16, 16, L * 0.6, aid + "d"))
    extra = ATLAS_EXTRA.get(aid)
    if extra:
        extra(A, th)
    return A


def _extra_druide(A, th):
    A.alloc("feuilles", 32, 32)
    A.paint("feuilles", cl.leaves(32, 32, "fd"))
    A.alloc("bois", 32, 8)
    A.paint("bois", cl.leather(32, 8, hexc("8a6238"), "bois", stitch=hexc("6a4628")))
    A.alloc("fleur", 8, 8)
    A.paint("fleur", cl.flat(8, 8, hexc("e88ab8"), "fl1"))
    A.alloc("fleur2", 8, 8)
    A.paint("fleur2", cl.flat(8, 8, hexc("f4f0e0"), "fl2"))
    # frange de feuilles
    A.paint("fringe", cl.fringe(128, 4, hexc("4f7a2a"), hexc("7fae3e"), "fdf", period=3))


def _extra_ingenieur(A, th):
    A.alloc("verre", 16, 16, mode="full")
    A.paint("verre", cl.lens(16, 16, "lv"))
    A.alloc("cuivre", 32, 8)
    A.paint("cuivre", cl.metal(32, 8, hexc("b8683a"), "cu", rivet=None, edge=True))
    A.alloc("laiton", 32, 16)
    A.paint("laiton", cl.gold(32, 16, hexc("c8963c"), "la"))


def _extra_industrielle(A, th):
    A.alloc("cuivre", 32, 8)
    A.paint("cuivre", cl.metal(32, 8, hexc("b8683a"), "cu2", rivet=None))
    A.alloc("grille", 16, 16)
    g = cl.glow(16, 16, hexc("ff8a20"), "gr")
    g[::3, :, :3] = hexc("2a1a10")
    A.paint("grille", g)


def _extra_ruines(A, th):
    A.alloc("pierre", 32, 32)
    A.paint("pierre", cl.metal(32, 32, hexc("8a8f84"), "pi", rivet=None, scratches=True))
    A.alloc("mousse", 32, 16)
    A.paint("mousse", cl.leaves(32, 16, "mo", base="3f6a2a", light="6f9a3a", flowers=("4fd8c8",)))
    A.alloc("plume", 16, 16)
    pl = cl.cloth(16, 16, hexc("e8e0c8"), "pl", None, None)
    pl[:, 7:9, :3] = hexc("5a4a3a")
    pl[10:, :, :3] = hexc("2fb8a8")
    A.paint("plume", pl)
    A.alloc("os_perle", 8, 8)
    A.paint("os_perle", cl.flat(8, 8, hexc("e8dcc0"), "op"))


def _extra_corsaire(A, th):
    A.alloc("rouge", 32, 32)
    A.paint("rouge", cl.cloth(32, 32, hexc("8a1418"), "ro", mo.POINT, hexc("d6a640"), step=(8, 8)))
    A.alloc("bandes", 32, 16)
    b = cl.cloth(32, 16, hexc("8a1418"), "ba", None, None)
    for y in range(16):
        if (y // 3) % 2:
            b[y, :, :3] = hexc("1a1416") + (b[y, :, :3] - hexc("8a1418")) * 0.5
    A.paint("bandes", b)


def _extra_archimage(A, th):
    A.alloc("glowsym", 32, 32, mode="full")
    A.paint("glowsym", glow_symbol(th["emblem"], hexc(th["glow"])))
    A.alloc("violet", 32, 32)
    A.paint("violet", cl.cloth(32, 32, hexc("4b1f7a"), "vi", mo.ETINCELLE, hexc("e8b84a"), step=(9, 9)))
    A.alloc("cristal", 16, 16)
    A.paint("cristal", cl.glow(16, 16, hexc("d090ff"), "cr"))


def _extra_chasseur(A, th):
    A.alloc("ecailles", 64, 32)
    A.paint("ecailles", cl.scales(64, 32, hexc("9a2a1a"), "ec", edge=hexc("4a100a")))
    A.alloc("os", 32, 32)
    A.paint("os", cl.bone_tex(32, 32, "os"))
    cr = cl.scales(32, 24, hexc("9a2a1a"), "ecc", edge=hexc("4a100a"))
    cr[0:2, :, :3] = hexc(th["trim"])
    cr[-2:, :, :3] = hexc(th["trim"]) * 0.8
    A.paint("crinet", cr)


def _extra_arcanique(A, th):
    A.alloc("glowsym", 32, 32, mode="full")
    A.paint("glowsym", glow_symbol(th["symbol"], hexc(th["glow"])))
    A.alloc("cristal", 16, 16)
    A.paint("cristal", cl.glow(16, 16, hexc("d090ff"), "cr"))


ATLAS_EXTRA = {"druide": _extra_druide, "ingenieur": _extra_ingenieur, "industrielle": _extra_industrielle,
               "ruines": _extra_ruines, "corsaire": _extra_corsaire, "archimage": _extra_archimage,
               "chasseur_dragons": _extra_chasseur, "arcanique": _extra_arcanique}


# ---------------------------------------------------------------- pièces communes

def sides(fn):
    """Appelle fn(sg, suffix) pour la gauche (sg = -1, z négatif) puis la droite (sg = +1)."""
    for sg, suf in ((-1, "_g"), (1, "_d")):
        fn(sg, suf)


def zr(sg, z0, z1):
    """Intervalle z [z0, z1] donné pour la gauche (valeurs négatives) -> côté sg."""
    a, b = (z0, z1) if sg < 0 else (-z1, -z0)
    return min(a, b), max(a, b)


def out_face(sg):
    return "north" if sg < 0 else "south"


def in_face(sg):
    return "south" if sg < 0 else "north"


def boxz(m, bone, name, x0, x1, y0, y1, sg, z0, z1, mats):
    a, b = zr(sg, z0, z1)
    return m.cube(bone, name, (x0, y0, a), (x1, y1, b), mats)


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

    # ------------------------------------------------------------ tête (os Skull)
    def tete(self):
        m, B = self.m, "Skull"
        lea = "leather"
        # frontal au-dessus du front, devant les oreilles
        FACE.box(m, B, "frontal", (1.4, 0.35, -3.15), (2.2, 0.9, 3.15), {"all": lea})

        def cote(sg, suf):
            z0, z1 = zr(sg, -3.6, -3.15)
            FACE.box(m, B, "frontal" + suf, (1.4, -1.7, z0), (2.2, 0.9, z1), lea)
            lun = self.th["chanfrein"] == "lunettes"
            # rosette dorée au bout du frontal (les lunettes la remplacent)
            z0, z1 = zr(sg, -3.95, -3.6)
            if not lun:
                FACE.box(m, B, "rosette" + suf, (1.1, -1.75, z0), (2.5, -0.35, z1), "gold")
                z0, z1 = zr(sg, -4.15, -3.9)
                FACE.box(m, B, "rosette_c" + suf, (1.5, -1.35, z0), (2.1, -0.75, z1), "gold")
            # montant de joue : le long du chanfrein au-dessus de l'oeil puis vers le mors
            z0, z1 = zr(sg, -3.5, -3.2)
            if not lun:
                FACE.strap(m, B, "montant" + suf, (2.3, -0.8), (4.6, -0.8), 0.65, z0, z1, lea)
            FACE.strap(m, B, "montant_b" + suf, (4.5, -0.8), (9.0, -2.9), 0.65, z0, z1, lea, extend=0.2)
            # muserolle (côtés)
            z0, z1 = zr(sg, -3.65, -3.2)
            FACE.box(m, B, "muserolle" + suf, (6.6, -4.4, z0), (7.4, 0.55, z1), lea)
            # anneau de mors
            z0, z1 = zr(sg, -3.85, -3.2)
            FACE.box(m, B, "mors" + suf, (8.6, -3.55, z0), (9.7, -2.45, z1), "gold")

        sides(cote)
        FACE.box(m, B, "muserolle", (6.6, 0.05, -3.2), (7.4, 0.55, 3.2), lea)
        getattr(self, "chanfrein_" + self.th["chanfrein"])()

    def chanfrein_coiffe(self):
        """Coiffe de drap bordée d'or sur le front (caravane royale)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "coiffe", (2.35, 0.05, -2.9), (6.45, 0.5, 2.9), {"all": "cloth2", "up": "cloth"})
        FACE.box(m, B, "coiffe_bord_h", (2.25, 0.1, -3.05), (2.75, 0.62, 3.05), "trim")
        FACE.box(m, B, "coiffe_bord_b", (6.0, 0.1, -3.05), (6.5, 0.62, 3.05), "trim")
        FACE.box(m, B, "coiffe_fleuron", (3.6, 0.5, -1.0), (5.1, 0.85, 1.0), "gold")
        FACE.box(m, B, "coiffe_fleuron_c", (4.05, 0.85, -0.45), (4.65, 1.25, 0.45), "gold")

    def chanfrein_coussin(self):
        """Frontal matelassé rouge à bossette dorée (guerrier)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "coussin", (0.4, 0.62, -3.0), (2.6, 1.2, 3.0), {"all": "cloth", "up": "cloth"})
        FACE.box(m, B, "coussin_bord", (0.3, 0.6, -3.1), (2.7, 0.8, 3.1), "trim")
        FACE.box(m, B, "coussin_bosse", (1.0, 1.2, -0.8), (2.0, 1.55, 0.8), "gold")

    def chanfrein_feuilles(self):
        """Frontal de lierre fleuri (druide)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "lierre", (1.25, 0.62, -3.3), (2.35, 1.2, 3.3), "feuilles")
        FACE.box(m, B, "lierre_fleur", (1.5, 1.2, -0.6), (2.1, 1.6, 0.6), "feuilles")
        FACE.box(m, B, "nasal_bois", (3.2, 0.05, -1.2), (5.8, 0.4, 1.2), "bois")
        FACE.box(m, B, "nasal_gland", (4.1, 0.4, -0.5), (4.9, 0.85, 0.5), "gold")

    def chanfrein_plaque(self):
        """Chanfrein de plaques (arcanique, industrielle, corsaire, archimage)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "chanfrein", (2.4, 0.05, -2.7), (10.4, 0.5, 2.7), {"all": "metal"})
        FACE.box(m, B, "chanfrein_arete", (2.4, 0.5, -0.4), (10.4, 0.85, 0.4), "trim")
        FACE.box(m, B, "chanfrein_haut", (0.45, 0.62, -2.6), (2.3, 1.05, 2.6), "metal")
        FACE.box(m, B, "chanfrein_bord", (2.3, 0.55, -2.85), (2.9, 0.95, 2.85), "trim")

    def chanfrein_lunettes(self):
        """Lunettes mécaniques de laiton sur les yeux (ingénieur)."""
        m, B = self.m, "Skull"

        def lun(sg, suf):
            z0, z1 = zr(sg, -4.6, -3.25)
            FACE.box(m, B, "lunette" + suf, (1.85, -2.3, z0), (3.55, -0.5, z1),
                     {"all": "laiton", out_face(sg): "verre"})
            z0, z1 = zr(sg, -4.85, -4.5)
            FACE.box(m, B, "lunette_cercle" + suf, (1.65, -2.45, z0), (3.75, -0.35, z1),
                     {"all": "laiton", out_face(sg): None, in_face(sg): None})
        sides(lun)
        FACE.box(m, B, "lunettes_pont", (1.8, 0.05, -3.15), (3.3, 0.55, 3.15), "laiton")
        FACE.box(m, B, "nasal", (4.0, 0.05, -1.5), (6.3, 0.45, 1.5), "cuivre")
        FACE.box(m, B, "nasal_rivet", (4.9, 0.45, -0.4), (5.5, 0.75, 0.4), "laiton")

    def chanfrein_tribal(self):
        m, B = self.m, "Skull"
        FACE.box(m, B, "masque_pierre", (2.4, 0.05, -2.4), (6.6, 0.55, 2.4), "pierre")
        FACE.box(m, B, "glow_rune_front", (3.2, 0.55, -1.2), (5.8, 0.7, 1.2), "runes")
        FACE.box(m, B, "frontal_perles", (1.3, 0.62, -3.0), (2.3, 1.05, 3.0), "trim")

    def chanfrein_os(self):
        m, B = self.m, "Skull"
        FACE.box(m, B, "masque_os", (2.4, 0.05, -2.7), (9.8, 0.55, 2.7), "os")
        FACE.box(m, B, "masque_arete", (2.4, 0.55, -0.5), (9.8, 0.95, 0.5), "os")
        FACE.box(m, B, "masque_front", (0.45, 0.62, -2.6), (2.3, 1.05, 2.6), "os")

    # ------------------------------------------------------------ encolure (os MainNeck1)
    def encolure(self):
        m, B = self.m, "MainNeck1"
        if self.th["crinet"]:
            # plaques imbriquées : la première, courte, au-dessus des ganaches ; à droite, à l'extérieur des crins
            plates = [(3.8, 6.2, -2.0), (5.8, 8.7, -3.6), (8.3, 10.8, -3.3)]
            for k, (a0, a1, b0) in enumerate(plates):
                dz = 0.1 * k
                NECK.box(m, B, "crinet_g%d" % k, (a0, b0, -3.6 - dz), (a1, -0.35, -3.25 - dz),
                         {"all": "metal", "north": "crinet"})
                NECK.box(m, B, "crinet_d%d" % k, (a0, b0, 5.0 + dz), (a1, -0.35, 5.35 + dz),
                         {"all": "metal", "south": "crinet"})

    # ------------------------------------------------------------ poitrail, collier, épaules
    def poitrail(self):
        """Bricole : deux moitiés de poitrail portées par les épaules (chacune suit la sienne : le centre du poitrail,
        entre les épaules, est occupé par la gorge quand la tête s'abaisse) + sellette au garrot."""
        m = self.m
        Y0, Y1 = Y_BRICOLE
        (b0, b1), (t0, t1) = Z_EPAULE["bande"], Z_EPAULE["galon"]
        XR = X_BRICOLE_FIN

        def epaule(sg, suf):
            B = "FrontLeft" if sg < 0 else "FrontRight"
            P = self.th.get("poitrail", "cloth")
            boxz(m, B, "poitrail_av" + suf, -14.7, -14.3, Y0, Y1, sg, -b1, -3.3, P)
            boxz(m, B, "poitrail_cote" + suf, -14.3, XR, Y0, Y1, sg, -b1, -b0, P)
            boxz(m, B, "poitrail_galon_h" + suf, -14.85, XR, Y1 - 0.1, Y1 + 0.5, sg, -t1, -t0, "trim")
            boxz(m, B, "poitrail_galon_b" + suf, -14.85, XR, Y0 - 0.5, Y0 + 0.1, sg, -t1, -t0, "trim")
            boxz(m, B, "poitrail_galon_hv" + suf, -14.85, -14.2, Y1 - 0.1, Y1 + 0.5, sg, -t0, -3.35, "trim")
            boxz(m, B, "poitrail_galon_bv" + suf, -14.85, -14.2, Y0 - 0.3, Y0 + 0.1, sg, -t0, -3.35, "trim")
            # médaillon sur le devant de l'épaule
            boxz(m, B, "medaillon" + suf, -15.2, -14.75, Y0 - 0.3, Y0 + 3.7, sg, -7.6, -3.6, {"all": "gold", "west": "emblem"})
            # bossette d'attelage (point d'épaule) : carrée, ou rouage (ingénieur, industrielle)
            if self.th.get("rouage"):
                self.rouage(B, (-9.4, (Y0 + Y1) / 2, 0), sg, -t1 + 0.05, 1.9, self.th["rouage"])
            else:
                boxz(m, B, "bossette" + suf, -11.2, -7.6, Y0 + 0.15, Y1 - 0.15, sg, -t1 - 0.55, -t1 + 0.05, "gold")
                boxz(m, B, "bossette_c" + suf, -10.2, -8.6, Y0 + 0.6, Y1 - 0.6, sg, -t1 - 0.85, -t1 - 0.5, "gold")
            # montant de collier vers le garrot
            boxz(m, B, "collier_montant" + suf, -7.3, -5.6, Y1 + 0.4, 31.4, sg, -b1 + 0.05, -b0 + 0.05, "leather")

        sides(epaule)
        m.cube("BaseFront", "collier_garrot", (-5.4, 33.0, -8.6), (-3.4, 33.6, 8.6), "leather")
        m.cube("BaseFront", "collier_garrot_boucle", (-5.0, 33.6, -1.0), (-3.8, 33.95, 1.0), "gold")

    # ------------------------------------------------------------ caparaçon (Middle) et croupière (Base)
    def caparacon(self):
        m = self.m

        Z = Z_FLANC
        XB = X_CROUPE_FIN

        def flanc(sg, suf):
            p0, p1 = Z["drap"]
            g0, g1 = Z["galon"]
            boxz(m, "Middle", "caparacon" + suf, -4.6, 7.4, 17.7, 32.85, sg, -p1, -p0, {"all": "cloth", out_face(sg): "panel"})
            boxz(m, "Middle", "caparacon_galon_av" + suf, -4.95, -4.35, 17.5, 32.85, sg, -g1, -g0, "trim")
            boxz(m, "Middle", "caparacon_galon_ar" + suf, 7.15, 7.75, 17.5, 32.85, sg, -g1, -g0, "trim")
            boxz(m, "Middle", "caparacon_galon_b" + suf, -4.35, 7.15, 17.5, 18.1, sg, -g1, -g0, "trim")
            boxz(m, "Middle", "caparacon_frange" + suf, -4.6, 7.4, 16.5, 17.5, sg, -p1, -p0 - 0.05,
                 {"all": None, out_face(sg): "fringe", in_face(sg): "fringe"})
            # sangle et anneau de trait
            s0, s1 = Z["sangle"]
            boxz(m, "Middle", "sangle" + suf, X_SANGLE[0], X_SANGLE[1], 17.3, 32.75, sg, -s1, -s0, "leather")
            boxz(m, "Middle", "anneau_trait" + suf, -4.5, -2.7, 23.5, 25.5, sg, -s1 - 0.45, -s1 + 0.05, "metal")
            boxz(m, "Middle", "anneau_trait_c" + suf, -4.0, -3.2, 24.1, 24.9, sg, -s1 - 0.7, -s1 - 0.4, "gold")
            # croupière (Base) : drap de croupe, sous le bord arrière du caparaçon
            c0, c1 = Z_CROUPE["drap"]
            h0, h1 = Z_CROUPE["galon"]
            boxz(m, "Base", "croupiere" + suf, 7.6, XB, 18.6, 33.75, sg, -c1, -c0, {"all": "cloth", out_face(sg): "croupe"})
            boxz(m, "Base", "croupiere_galon_ar" + suf, XB - 0.35, XB + 0.25, 18.4, 33.75, sg, -h1, -h0, "trim")
            boxz(m, "Base", "croupiere_galon_b" + suf, 7.9, XB - 0.35, 18.4, 19.0, sg, -h1, -h0, "trim")
            boxz(m, "Base", "croupiere_frange" + suf, 7.9, XB, 17.4, 18.4, sg, -c1, -c0 - 0.05,
                 {"all": None, out_face(sg): "fringe", in_face(sg): "fringe"})

        sides(flanc)
        zt = Z["drap"][0] - 0.05
        m.cube("Middle", "caparacon_dessus", (X_DESSUS[0], 32.3, -zt), (X_DESSUS[1], 32.7, zt), {"all": "cloth", "up": "cloth"})
        m.cube("Middle", "tapis", (X_DESSUS[0] + 1.4, 32.7, -6.4), (X_DESSUS[1] - 0.2, 33.15, 6.4), "cloth2")
        m.cube("Middle", "tapis_galon", (X_DESSUS[0] + 1.1, 32.7, -6.7), (X_DESSUS[1] + 0.1, 33.0, 6.7), "trim")
        zs = Z["sangle"][1]
        m.cube("Middle", "sangle_dessus", (X_SANGLE[0], 32.75, -zs), (X_SANGLE[1], 33.3, zs), "leather")
        m.cube("Middle", "sangle_ventre", (X_SANGLE[0], 16.9, -zs), (X_SANGLE[1], 17.3, zs), "leather")
        zc = Z_CROUPE["drap"][0]
        m.cube("Base", "croupiere_dessus", (7.2, 33.25, -zc), (XB, 33.65, zc), {"all": "cloth", "up": "cloth"})
        m.cube("Base", "croupiere_medaillon", (9.2, 33.65, -2.0), (13.2, 34.0, 2.0), {"all": "gold", "up": "emblem"})

    def build(self):
        self.tete()
        self.encolure()
        self.poitrail()
        self.caparacon()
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


def glow_symbol(sym, col, k=2, size=32):
    """Symbole lumineux sur fond transparent (décalque émissif)."""
    a = np.zeros((size, size, 4))
    mask = cl.scale_mask(sym, k)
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


def _armure_methods():
    def groupe(self, bone):
        if bone not in self.m.groups:
            self.m.group(bone, sq.BY[bone][2])

    def rouage(self, bone, c, sg, z_in, r, mat):
        """Rouage : deux carrés croisés (8 dents) + moyeu + axe, posé sur le flanc (face extérieure)."""
        m = self.m
        suf = "_g" if sg < 0 else "_d"
        za, zb = zr(sg, z_in - 0.5, z_in)
        for k, ang in enumerate((0.0, 45.0)):
            m.cube(bone, "rouage%d%s" % (k, suf), (c[0] - r * 0.72, c[1] - r * 0.72, za),
                   (c[0] + r * 0.72, c[1] + r * 0.72, zb), mat, rotation=(0, 0, ang), origin=(c[0], c[1], (za + zb) / 2))
        za, zb = zr(sg, z_in - 0.85, z_in - 0.45)
        m.cube(bone, "rouage_moyeu" + suf, (c[0] - r * 0.5, c[1] - r * 0.5, za), (c[0] + r * 0.5, c[1] + r * 0.5, zb),
               "gold")
        za, zb = zr(sg, z_in - 1.15, z_in - 0.8)
        m.cube(bone, "rouage_axe" + suf, (c[0] - 0.35, c[1] - 0.35, za), (c[0] + 0.35, c[1] + 0.35, zb), "dark")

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
            z0, z1 = zr(sg, -3.24, -3.14)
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

    def symboles_glow(self, croupe=True):
        """Symbole lumineux sur chaque flanc (par-dessus celui peint sur le panneau) et sur la croupe."""
        m = self.m
        p1 = Z_FLANC["sangle"][1]
        c1 = Z_CROUPE["drap"][1]

        def flanc(sg, suf):
            boxz(m, "Middle", "glow_symbole" + suf, -2.6, 5.4, 21.26, 29.34, sg, -p1 - 0.07, -p1 - 0.03,
                 {"all": None, out_face(sg): "glowsym"})
            if croupe:
                boxz(m, "Base", "glow_symbole_croupe" + suf, 8.8, 13.8, 23.6, 28.6, sg, -c1 - 0.05, -c1 - 0.02,
                     {"all": None, out_face(sg): "glowsym"})
        sides(flanc)

    def ornements_crins(self, mats, pas=(2.5, 5.0, 7.5, 10.0), taille=0.8):
        """Petits ornements (perles, fleurs) sur le dessus gauche de l'encolure (les crins tombent à droite)."""
        m = self.m
        for k, a in enumerate(pas):
            NECK.box(m, "MainNeck1", "ornement_crins%d" % k, (a, 0.05, -2.3), (a + taille, 0.05 + taille, -2.3 + taille),
                     mats[k % len(mats)])

    for f in (groupe, rouage, jambieres, sabots_glow, yeux_glow, runes_encolure, symboles_glow, ornements_crins):
        setattr(Armure, f.__name__, f)


_armure_methods()


def extra_royale(a):
    pass


def extra_guerrier(a):
    pass


def extra_druide(a):
    m = a.m
    a.ornements_crins(["fleur", "fleur2", "trim"], pas=(4.8, 6.8, 8.8, 10.8, 12.6), taille=0.9)

    def lierre(sg, suf):
        # guirlande de lierre sur les montants du collier
        B = "FrontLeft" if sg < 0 else "FrontRight"
        b1 = Z_EPAULE["bande"][1]
        for k, (y0, y1) in enumerate(((28.3, 29.3), (29.8, 30.8))):
            boxz(m, B, "lierre_collier%d%s" % (k, suf), -7.6, -5.9, y0, y1, sg, -b1 - 0.45, -b1, "feuilles")
    sides(lierre)
    # touffe de feuilles fleurie sur la croupière
    m.cube("Base", "feuilles_croupe", (11.0, 34.0, -1.2), (12.6, 34.6, 1.2), "feuilles")
    m.cube("Base", "fleur_croupe", (11.5, 34.6, -0.4), (12.1, 35.0, 0.4), "fleur")


def extra_arcanique(a):
    m = a.m
    a.yeux_glow(0.8)
    a.runes_encolure()
    a.symboles_glow()
    # cristaux sur le dessus de l'encolure (côté gauche, hors des crins)
    for k, (a0, hgt) in enumerate(((5.0, 1.6), (7.6, 2.2), (10.2, 1.8), (12.6, 1.3))):
        NECK.box(m, "MainNeck1", "glow_cristal_crins%d" % k, (a0, 0.4, -2.2), (a0 + 0.9, hgt + 0.4, -1.3), "cristal",
                 spin=-18.0)
    # gemme lumineuse sur le chanfrein
    FACE.box(m, "Skull", "glow_gemme", (5.6, 0.85, -0.45), (6.5, 1.3, 0.45), "cristal")


def extra_ingenieur(a):
    m = a.m
    # tuyaux de cuivre sur le dos (sur le tapis)
    for sg, suf in ((-1, "_g"), (1, "_d")):
        z0, z1 = zr(sg, -3.0, -2.2)
        m.cube("Middle", "tuyau" + suf, (1.6, 33.15, z0), (2.4, 35.4, z1), "cuivre")
        z0, z1 = zr(sg, -3.15, -2.05)
        m.cube("Middle", "tuyau_bague" + suf, (1.45, 34.2, z0), (2.55, 34.6, z1), "laiton")
    m.cube("Middle", "tuyau_traverse", (1.6, 35.4, -3.0), (2.4, 36.2, 3.0), "cuivre")
    m.cube("Middle", "tuyau_vanne", (1.4, 36.2, -0.9), (2.6, 36.5, 0.9), "laiton")
    m.cube("Middle", "tuyau_volant", (1.2, 36.5, -0.6), (2.8, 36.8, 0.6), "gold")
    # manomètre sur la croupe
    m.cube("Base", "manometre", (10.0, 34.0, -1.2), (12.4, 34.7, 1.2), {"all": "laiton", "up": "verre"})
    a.jambieres("laiton", bord="cuivre")


def extra_industrielle(a):
    m = a.m
    G = Z_EPAULE["galon"][1]
    c1 = Z_CROUPE["drap"][1]

    def piston(sg, suf):
        B = "FrontLeft" if sg < 0 else "FrontRight"
        z0, z1 = zr(sg, -G - 1.2, -G - 0.05)
        m.cube(B, "piston_cylindre" + suf, (-12.6, 28.2, z0), (-11.4, 30.6, z1), "metal")
        z0, z1 = zr(sg, -G - 1.35, -G - 0.05)
        m.cube(B, "piston_bague" + suf, (-12.75, 29.9, z0), (-11.25, 30.3, z1), "gold")
        z0, z1 = zr(sg, -G - 0.85, -G - 0.4)
        m.cube(B, "piston_tige" + suf, (-12.25, 26.2, z0), (-11.75, 28.2, z1), "cuivre")
        # évents lumineux sur la croupe
        boxz(m, "Base", "glow_event" + suf, 9.4, 13.6, 27.2, 29.0, sg, -c1 - 0.25, -c1 - 0.02,
             {"all": "metal", out_face(sg): "grille"})
        boxz(m, "Base", "event_cadre" + suf, 9.1, 13.9, 26.9, 27.2, sg, -c1 - 0.3, -c1 - 0.02, "gold")
    sides(piston)
    a.jambieres("metal", bord="gold")


def extra_ruines(a):
    m = a.m
    a.runes_encolure()
    a.ornements_crins(["trim", "os_perle", "trim", "os_perle"], pas=(4.8, 7.0, 9.2, 11.4), taille=0.7)
    c1 = Z_CROUPE["drap"][1]

    def plumes(sg, suf):
        z0, z1 = zr(sg, -4.45, -4.15)
        FACE.box(m, "Skull", "plume" + suf, (1.35, -5.4, z0), (2.25, -2.0, z1), "plume")
        z0, z1 = zr(sg, -4.5, -4.1)
        FACE.box(m, "Skull", "plume_perle" + suf, (1.45, -2.0, z0), (2.15, -1.4, z1), "trim")
        # bande de runes lumineuses sur la croupière
        boxz(m, "Base", "glow_runes_croupe" + suf, 8.4, 14.2, 29.4, 31.4, sg, -c1 - 0.05, -c1 - 0.02,
             {"all": None, out_face(sg): "runes"})
    sides(plumes)
    # mousse et cristaux turquoise sur la croupe
    m.cube("Base", "mousse_croupe", (8.0, 33.65, -2.6), (9.0, 34.1, 2.6), "mousse")
    m.cube("Base", "glow_cristal_croupe", (11.6, 34.0, -0.45), (12.5, 35.4, 0.45), "glow", rotation=(0, 45, 0))
    m.cube("Base", "glow_cristal_croupe2", (10.3, 34.0, -1.6), (11.0, 34.9, -0.9), "glow", rotation=(0, 30, 0))


def extra_corsaire(a):
    m = a.m
    G = Z_EPAULE["galon"][1]
    Y0 = Y_BRICOLE[0]

    def epaule(sg, suf):
        B = "FrontLeft" if sg < 0 else "FrontRight"
        # épaulière noire bordée de rouge
        z0, z1 = zr(sg, -G - 0.35, -G - 0.05)
        m.cube(B, "epauliere" + suf, (-13.2, 28.3, z0), (-8.2, 30.6, z1), "metal")
        z0, z1 = zr(sg, -G - 0.5, -G - 0.3)
        m.cube(B, "epauliere_bord" + suf, (-13.4, 28.1, z0), (-8.0, 28.6, z1), "rouge")
        # chaîne dorée sous la bricole
        for k, (x, dy) in enumerate(((-13.9, -0.4), (-12.9, -0.85), (-11.9, -1.1), (-10.9, -1.1), (-9.9, -0.85),
                                     (-8.9, -0.4))):
            z0, z1 = zr(sg, -G - 0.4, -G - 0.05)
            m.cube(B, "chaine%d%s" % (k, suf), (x, Y0 + dy - 0.55, z0), (x + 0.8, Y0 + dy - 0.05, z1), "gold")
    sides(epaule)
    a.jambieres("bandes", bord="metal")


def extra_archimage(a):
    m = a.m
    a.symboles_glow()
    a.sabots_glow()
    # cristal lumineux sur le front, serti d'or
    FACE.box(m, "Skull", "cristal_serti", (0.4, 1.05, -0.8), (2.0, 1.35, 0.8), "gold")
    FACE.box(m, "Skull", "glow_cristal_front", (0.75, 1.0, -0.45), (1.65, 1.9, 0.45), "cristal", spin=45.0)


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
    sides(corne)
    # crête d'os sur le dos et la croupe
    for k, x in enumerate((0.9, 2.6)):
        m.cube("Middle", "crete%d" % k, (x, 33.15, -0.4), (x + 0.8, 34.4, 0.4), "os")
        m.cube("Middle", "crete_pointe%d" % k, (x + 0.15, 34.4, -0.25), (x + 0.65, 35.2, 0.25), "os")
    for k, x in enumerate((10.0, 11.6)):
        m.cube("Base", "crete_croupe%d" % k, (x, 34.0, -0.4), (x + 0.8, 35.2, 0.4), "os")
        m.cube("Base", "crete_croupe_pointe%d" % k, (x + 0.15, 35.2, -0.25), (x + 0.65, 36.0, 0.25), "os")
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
