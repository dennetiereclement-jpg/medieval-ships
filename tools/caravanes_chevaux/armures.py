#!/usr/bin/env python3
"""Les 10 bardes des chevaux de caravane (1.42.0, refaites en 1.48.0) : un .bbmodel + une texture par caravane.

    python3 tools/caravanes_chevaux/armures.py [id ...]

Écrit src/main/resources/assets/medievalships/models/entity/caravane_armure_<id>.bbmodel, sa copie
blockbench/caravane_armure_<id>.bbmodel et textures/entity/caravane_armure_<id>.png.

Contrat (docs/CARAVANES_CHEVAUX.md) : repère brut du cheval (pixels, le cheval regarde -X, sa gauche en -Z), au repos ;
chaque groupe de premier niveau porte le nom exact de l'os qu'il suit ; éléments en coordonnées absolues ; éléments
« glow* » émissifs ; éléments « pan_* » (1.48.0) : pans de tissu qui flottent, chacun pivote autour de son origine
(le milieu de son bord accroché). Les cotes ci-dessous sont nos choix de forme : chaque couche est placée hors de
l'espace que le corps balaie pendant les allures dans le repère de l'os qui la porte (mesuré en local sur le cheval
externe, voir rendu.py --verif, pans compris à leurs angles extrêmes) ; aucune géométrie du cheval externe n'est
recopiée.

Une barde médiévale complète : chanfrein travaillé (bloc frontal, plaque jusqu'au nez, arête, bords rabattus,
oeillères, gardes de joue, ornement frontal du thème), crinet de cinq lames articulées de chaque côté, poitrail de
plaques (bord roulé, bosses, ailes festonnées) tenu par la bricole, flançois sous la sellette, croupière de plaques
(côtés festonnés, dessus à arête), caparaçon de tissu brodé dont le bas est découpé en pans (galon, broderie, découpe et
franges) qui flottent avec l'allure, harnais de cuir (sellette à clefs, traits, avaloire), boucles et rivets.
"""
import math
import os
import shutil
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chevlib as cl  # noqa: E402
import bardes as bd  # noqa: E402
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

    def box(self, m, bone, name, lo, hi, mats, spin=0.0, normal_spin=0.0):
        """Boîte du repère (a, b, z) ; spin tourne autour de z, normal_spin autour de la normale b."""
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        c = (lo + hi) / 2
        R = self.R @ cl.rz_axes(spin) @ cl.rot_bb([0, normal_spin, 0])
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
X_DRAP = (-11.1, -2.0, 15.9)    # avant, raccord sous la sellette, arrière
Y_DRAP = (20.6, 31.33)          # haut du caparaçon (fixe) : du haut des pans au dessus
Y_DESSUS = (31.03, 31.33)       # Middle : dessus du caparaçon entre garrot et rein
X_DESSUS = (-3.0, 3.0)
# pans (pan_*) : accrochés en Y_PAN[1], par-dessus le bas du caparaçon ; deux sous-couches alternées (les voisins ne
# se touchent pas en flottant) ; ils ne tournent que vers l'extérieur (et dans leur plan)
Y_PAN = (14.0, 21.2)
Z_PAN_AV = (9.27, 9.52)
Z_PAN = (9.02, 9.27)
N_PAN_AV, N_PAN, PAN_GAP = 3, 5, 0.15
# flançois (plaque de flanc sous la sellette) : au-dessus du haut des pans (leurs coins montent de 0,8 px en traînant)
Z_FLANC = (9.56, 9.88)
X_FLANC = (-4.2, 1.0)
Y_FLANC = (22.4, 31.0)
Z_TRAIT_AV, Z_TRAIT = (9.9, 10.18), (9.3, 9.58)
Y_TRAIT = (25.6, 26.8)
X_TRAIT = (-5.0, 1.3, 13.4)     # devant (sur le flançois), raccord, arrière (sur le caparaçon)
# croupière (os Base) : par-dessus le caparaçon ; commence 2,4 px derrière le flançois (mouvement Middle/Base)
Z_CROUPE = (9.36, 9.71)
# devant, derrière : la croupière s'arrête à x 16,2 et ne couvre pas l'arrière de la croupe (x 17,06 sur le cheval
# externe), que balaie le tronçon de queue du cheval externe (Bone11, 10 px, presque en travers du corps en fouettant
# la queue, relevé en cabrant)
X_CROUPE = (3.4, 16.2)
Y_CROUPE = (28.6, 32.5, 32.85)  # bas des côtés, dessus
Y_CROUPE_COTE, Z_CROUPE_DESSUS = 31.9, 8.3   # haut des côtés, bord du dessus : un biseau les relie
# poitrail (os des épaules) : plaque devant le poitrail (la gorge, au milieu, reste libre : elle descend quand la tête
# s'abaisse), ailes sur les épaules par-dessus le caparaçon
Z_PEYTRAL = (9.8, 10.5)
X_PEYTRAL = -15.4
Y_PEYTRAL = (24.6, 28.6)
X_AILE, Y_AILE_BAS = -9.3, 23.4
X_GARROT = (-6.4, -5.0)         # BaseFront : courroie de la bricole au garrot
# crinet : cinq lames par côté (imbriquées, chacune un peu plus en dehors que la précédente)
LAMES_B0 = (-2.0, -2.6, -3.2, -3.5, -3.3)

# ---------------------------------------------------------------- thèmes
# metal / finish : plaques ; edge / edge_finish : bords et arêtes ; rivet ; cloth : caparaçon et pans « a » ; cloth2 :
# pans « b » ; lining : doublure ; trim : galons ; pan : (forme du bas, motif a, motif b, franges) ; symbol : motif
# repoussé des flançois ; frontal / bosse / epaule / croupe : ornements ; feston : bas des plaques
THEMES = {
    "royale": dict(nom="Royale", metal="b9c2cf", finish="acier", edge="dcaa3a", edge_finish="or", rivet="f0d070",
                   cloth="203f8c", cloth2="e8dfc6", lining="15306a", trim="dcaa3a", leather="3b2617", glow="ffd77a",
                   gemme="d8283a", motif=mo.FLEUR, pan=("round", mo.FLEUR, mo.FLEUR, "e8b84a"), symbol=mo.LION,
                   symbol_col="dcaa3a", frontal="fleuron", bosse="rosette", epaule="rosette", croupe="fleuron",
                   feston="round"),
    "guerrier": dict(nom="Guerrier", metal="5a5f68", finish="noir", edge="3c3f46", edge_finish="noir", rivet="c8962e",
                     cloth="8e1c1c", cloth2="1e1e22", lining="4a0e0e", trim="c8962e", leather="2f1d12", glow="ffb050",
                     gemme="ff8a3a", motif=mo.CROIX, pan=("point", mo.CROIX, mo.CROIX, None), symbol=mo.EPEES,
                     symbol_col=None, frontal="pointe", bosse="pointe", epaule="pointe", croupe="pointes",
                     feston="point", big_rivets=True),
    "druide": dict(nom="Druide", metal="5e4428", finish="cuir", edge="9a7a34", edge_finish="bronze", rivet="c9a440",
                   cloth="3d6b2a", cloth2="8a6a3a", lining="2c4f1f", trim="c9a440", leather="5a3c22", glow="c8f080",
                   gemme="f0c040", motif=mo.FEUILLE, pan=("leaf", mo.FEUILLE, mo.FEUILLE, "6f9a3a"), symbol=mo.ARBRE,
                   symbol_col="c9a440", frontal="rameau", bosse="feuille", epaule="feuille", croupe="feuillage",
                   feston="round"),
    "arcanique": dict(nom="Arcanique", metal="4a3a78", finish="email", edge="c0c8d8", edge_finish="acier",
                      rivet="e0e4f0", cloth="5b2a8c", cloth2="2a1a40", lining="3a1a5e", trim="c99a3a", leather="2a1a30",
                      glow="c070ff", gemme="d090ff", motif=mo.ETINCELLE, pan=("point", mo.ETINCELLE, mo.ETINCELLE,
                                                                                "c0c8d8"),
                      symbol=mo.ETOILE, symbol_col="c0c8d8", frontal="cristal", bosse="cristal", epaule="rosette",
                      croupe="cristaux", feston="point"),
    "ingenieur": dict(nom="Ingénieur", metal="b07a3a", finish="laiton", edge="b8683a", edge_finish="laiton",
                      rivet="f0c070", cloth="4a2a5e", cloth2="6a4a2a", lining="33203f", trim="c08a3c", leather="2e1e16",
                      glow="ffb060", gemme="ffb040", motif=mo.ROUAGE, pan=("round", mo.ROUAGE, mo.ROUAGE, "c08a3c"),
                      symbol=mo.ENGRENAGE, symbol_col=None, frontal="lunettes", bosse="rouage", epaule="rouage",
                      croupe="tuyaux", feston="round", rouage="laiton"),
    "industrielle": dict(nom="Industrielle", metal="2c2c32", finish="noir", edge="d4a43c", edge_finish="laiton",
                         rivet="d4a43c", cloth="2a2a30", cloth2="2a2a30", lining="1a1a1e", trim="d4a43c",
                         leather="1a1614", glow="ff8a20", gemme="ff8a20", motif=mo.ROUAGE,
                         pan=("square", mo.ROUAGE, None, None), pan_stripes="d4a43c", symbol=mo.FLAMME_ROUE,
                         symbol_col="d4a43c", frontal="event", bosse="rouage", epaule="rouage", croupe="events",
                         feston="square", rouage="gold", big_rivets=True),
    "ruines": dict(nom="Ruines", metal="8a7a4a", finish="bronze", edge="6a6658", edge_finish="pierre", rivet="2fb8a8",
                   cloth="8a6a44", cloth2="2f8a80", lining="5c4a32", trim="2fb8a8", leather="5a3e24", glow="40f0e0",
                   gemme="40e0d0", motif=mo.SPIRALE, pan=("point", mo.SPIRALE, mo.SPIRALE, "e8e0c8"), symbol=mo.VISAGE,
                   symbol_col=None, frontal="plumes", bosse="pierre", epaule="pierre", croupe="mousse", feston="point"),
    "corsaire": dict(nom="Corsaire", metal="3a3a40", finish="noir", edge="d6a640", edge_finish="or", rivet="d6a640",
                     cloth="1a1416", cloth2="8a1418", lining="120e10", trim="d6a640", leather="1e1414", glow="ff9040",
                     gemme="d02030", motif=mo.LOSANGE, pan=("point", mo.LOSANGE, mo.LOSANGE, "d6a640"), symbol=mo.CRANE,
                     symbol_col="d6a640", frontal="crane", bosse="chaine", epaule="rosette", croupe="crane",
                     feston="point"),
    "archimage": dict(nom="Archimage", metal="d9a83e", finish="or", edge="6a3aa0", edge_finish="email", rivet="f4e0a0",
                      cloth="4b1f7a", cloth2="d2a23c", lining="2a1046", trim="e8b84a", leather="2a1640", glow="b860ff",
                      gemme="d090ff", motif=mo.ETOILE[2:5], pan=("wave", mo.ETINCELLE, mo.ETINCELLE, "e8b84a"),
                      symbol=mo.ETOILE, symbol_col="6a3aa0", frontal="cristal", bosse="etoile", epaule="rosette",
                      croupe="cristal", feston="round"),
    "chasseur_dragons": dict(nom="Chasseur de dragons", metal="e0d2b0", finish="os", edge="9a2a1a", edge_finish="cuir",
                             rivet="c88a3a", cloth="7c1a12", cloth2="2a1a12", lining="4a120c", trim="c88a3a",
                             leather="2a1a12", glow="ff7a2a", gemme="ff5a1a", motif=mo.ECAILLE,
                             pan=("fang", mo.ECAILLE, mo.ECAILLE, None), symbol=mo.DRAGON, symbol_col="9a2a1a",
                             frontal="cornes", bosse="griffe", epaule="os", croupe="crete_os", feston="point",
                             scales=True),
}

# ---------------------------------------------------------------- atlas d'une armure

ATLAS_SIZES = ((256, 256), (512, 256), (512, 512))


def upper_cloth(w, h, th, key):
    """Haut du caparaçon : drap brodé (semis du thème), galon en haut, ombre en bas (sous le haut des pans)."""
    C, T = hexc(th["cloth"]), hexc(th["trim"])
    a = cl.drape(w, h, C, T, key, th["motif"], T, step=(12, 11), border=(0, 4, 0, 0), folds=9)
    if th.get("pan_stripes"):
        S = hexc(th["pan_stripes"])
        for x in range(w):
            if (x // 9) % 3 == 1:
                a[4:, x, :3] = mix(a[4:, x, :3], S * 0.8, 0.55)
    if th.get("scales"):
        sc = cl.scales(w, h, C * 1.05, key + "sc", edge=hexc("4a100a"))
        a[4:, :, :3] = mix(a[4:, :, :3], sc[4:, :, :3], 0.7)
    a[h - 6:, :, :3] *= np.linspace(0.85, 0.45, 6)[:, None, None]
    return a


def pan_tex(th, key, which):
    """Pan « a », « b » ou doublure (« in ») du thème."""
    shape, mot_a, mot_b, fringe = th["pan"]
    C, C2, T = hexc(th["cloth"]), hexc(th["cloth2"]), hexc(th["trim"])
    F = hexc(fringe) if fringe else None
    if which == "in":
        return bd.pan(28, 60, hexc(th["lining"]), T, key, shape, fringe=F, lining=True)
    col = C if which == "a" else C2
    mot = mot_a if which == "a" else mot_b
    # motif : or sur le drap « a » ; sur le drap « b », la couleur du drap « a » (ou l'or s'ils se ressemblent)
    mcol = T if which == "a" or np.abs(C - C2).sum() < 90 else C
    mask = cl.scale_mask(mot, 2) if mot and len(mot) <= 6 else mot
    stripes = hexc(th["pan_stripes"]) if th.get("pan_stripes") and which == "b" else None
    a = bd.pan(28, 60, col, T, key, shape, motif=mask, motif_col=mcol, fringe=F, stripes=stripes)
    if th.get("scales"):
        sc = cl.scales(28, 60, col * 1.05, key + "sc", edge=hexc("4a100a"))
        body = (a[..., 3] > 0) & (np.mgrid[0:60, 0:28][0] >= 7) & (np.mgrid[0:60, 0:28][0] < 34)
        a[body, :3] = mix(a[body, :3], sc[body, :3], 0.75)
    return a


def plate_tex(th, key, w, h, b=3, rivet_step=6, **kw):
    big = th.get("big_rivets", False)
    return bd.plate(w, h, hexc(th["metal"]), hexc(th["edge"]), key, th["finish"], b=b, rivets=hexc(th["rivet"]),
                    rivet_step=rivet_step + (1 if big else 0), **kw)


def chanfrein_tex(th, key, w, h, front):
    """Plaque de chanfrein : arête au milieu (le long du visage), cannelures rayonnantes, rivets, bord du thème."""
    a = plate_tex(th, key, w, h, b=3, rivet_step=6, ridge="h", dome_k=0.18)
    if not front:
        yy, xx = np.mgrid[0:h, 0:w]
        c = (h - 1) / 2
        for k in (-2, -1, 1, 2):                      # cannelures en éventail vers le nez (u faible)
            line = np.abs((yy - c) - k * 5.0 * (1 - 0.45 * xx / w)) < 0.5
            line &= (xx > 4) & (xx < w - 4)
            a[line, :3] = mix(a[line, :3], bd.WARM, 0.3)
            a[np.roll(line, 1, axis=0), :3] *= 0.8
    return a


def croupe_top_tex(th, key):
    """Dessus de la croupière (u le long du dos, v en travers) : arête au milieu, lames en travers, rivets."""
    return plate_tex(th, key, 64, 84, b=3, rivet_step=7, ridge="h", flutes=5, dome_k=0.12)


def boss_tex(th, key, n=16):
    """Bosse ronde vue de face : métal du bord, bombée, gemme au centre (alpha hors du disque)."""
    E, GEM = hexc(th["edge"]), hexc(th["gemme"])
    a = bd.surface(n, n, E, key, th["edge_finish"], 0.3)
    yy, xx = np.mgrid[0:n, 0:n]
    c = (n - 1) / 2
    d = np.hypot(xx - c, yy - c)
    a[..., :3] *= (1.25 - 0.5 * d / c)[..., None]
    a[(d > c - 1.4) & (d <= c), :3] = E * 0.55
    a[(d > c - 2.4) & (d <= c - 1.4), :3] = mix(E, bd.WARM, 0.4)
    g = d < c * 0.42
    a[g, :3] = GEM
    a[g & (xx + yy < 2 * c - 1), :3] = mix(GEM, bd.WHITE, 0.45)
    a[d > c, 3] = 0
    return a


def ring_tex(T):
    a = np.zeros((8, 8, 4))
    yy, xx = np.mgrid[0:8, 0:8]
    d = np.hypot(xx - 3.5, yy - 3.5)
    ring = (d > 1.6) & (d < 3.9)
    a[ring, :3] = T
    a[ring & (xx + yy < 7), :3] = mix(T, [255, 250, 225], 0.45)
    a[ring & (xx + yy > 8), :3] = T * 0.6
    a[ring, 3] = 255
    return a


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


def regions(aid, th):
    """Les régions de l'atlas : (nom, w, h, mode, densité, peintre)."""
    C, C2, T, L = (hexc(th[k]) for k in ("cloth", "cloth2", "trim", "leather"))
    M, E = hexc(th["metal"]), hexc(th["edge"])
    G, GEM = hexc(th["glow"]), hexc(th["gemme"])
    fe = th["feston"]
    sym = th["symbol"]
    symc = hexc(th["symbol_col"]) if th.get("symbol_col") else None
    regs = [
        ("drap", 108, 64, "full", 6, lambda: upper_cloth(108, 64, th, aid + "dr")),
        ("drap_av", 56, 64, "full", 6, lambda: upper_cloth(56, 64, th, aid + "da")),
        ("croupe_dessus", 64, 84, "full", 5, lambda: croupe_top_tex(th, aid + "cd")),
        ("croupe_biseau", 102, 14, "full", 8, lambda: plate_tex(th, aid + "cz", 102, 14, b=2, rivet_step=7)),
        ("croupe", 102, 26, "full", 8, lambda: plate_tex(th, aid + "cp", 102, 26, rivet_step=7, lames=1,
                                                          scallop=fe, scallop_depth=0.2)),
        ("flanchard", 42, 68, "full", 8, lambda: plate_tex(th, aid + "fl", 42, 68, rivet_step=6, motif=sym,
                                                            motif_col=symc, scallop=fe, scallop_depth=0.08)),
        ("aile", 50, 46, "full", 8, lambda: plate_tex(th, aid + "ai", 50, 46, rivet_step=6, lames=1, scallop=fe,
                                                       scallop_depth=0.12)),
        ("peytral", 46, 34, "full", 8, lambda: plate_tex(th, aid + "pe", 46, 34, rivet_step=6, flutes=4)),
        ("chanfrein_b", 50, 52, "full", 8, lambda: chanfrein_tex(th, aid + "cb", 50, 52, False)),
        ("chanfrein_h", 36, 52, "full", 8, lambda: chanfrein_tex(th, aid + "ch", 36, 52, True)),
        ("bord", 80, 12, "full", 8, lambda: plate_tex(th, aid + "bo", 80, 12, b=2, rivet_step=7)),
        ("joue", 28, 14, "full", 8, lambda: plate_tex(th, aid + "jo", 28, 14, b=2, rivet_step=6, scallop=fe,
                                                       scallop_depth=0.2)),
        ("lame", 14, 26, "full", 8, lambda: bd.lame(14, 26, M, E, aid + "la", th["finish"], hexc(th["rivet"]))),
        ("pan_a", 28, 60, "full", 8, lambda: pan_tex(th, aid + "pa", "a")),
        ("pan_b", 28, 60, "full", 8, lambda: pan_tex(th, aid + "pb", "b")),
        ("pan_in", 28, 60, "full", 8, lambda: pan_tex(th, aid + "pi", "in")),
        ("dessus", 30, 90, "full", 5, lambda: cl.drape(30, 90, C, T, aid + "de", th["motif"], T, step=(10, 11),
                                                        border=(0, 0, 3, 3), folds=6)),
        ("metal", 64, 16, "tile", 4, lambda: bd.surface(64, 16, M, aid + "m", th["finish"])),
        ("edge", 32, 16, "tile", 4, lambda: bd.surface(32, 16, E, aid + "e", th["edge_finish"], 0.4)),
        ("gold", 16, 16, "tile", 4, lambda: cl.gold(16, 16, T, aid + "g")),
        ("leather", 64, 8, "tile", 4, lambda: bd.leather_strap(64, 8, L, aid + "l", stitch=mix(T, L, 0.45),
                                                               studs=T, stud_step=7)),
        ("lining", 32, 32, "tile", 2, lambda: bd.lining(32, 32, hexc(th["lining"]), aid + "li")),
        ("cloth", 48, 24, "tile", 4, lambda: cl.cloth(48, 24, cl._sat(C, 1.15), aid + "c", None, T)),
        ("trim", 64, 8, "tile", 4, lambda: cl.braid(64, 8, T, aid + "t")),
        ("dark", 8, 8, "tile", 2, lambda: cl.flat(8, 8, L * 0.5, aid + "d")),
        ("glow", 16, 16, "tile", 4, lambda: cl.glow(16, 16, G, aid + "w")),
        ("runes", 64, 16, "tile", 4, lambda: cl.runes(64, 16, G, aid + "r")),
        ("gemme", 8, 8, "full", 4, lambda: cl.gem(8, 8, GEM, aid + "gm")),
        ("anneau", 8, 8, "full", 4, lambda: ring_tex(T)),
        ("boucle", 8, 8, "full", 4, lambda: bd.buckle(8, 8, T, aid + "bc")),
        ("bosse", 16, 16, "full", 4, lambda: boss_tex(th, aid + "bs")),
    ]
    extra = ATLAS_EXTRA.get(aid)
    if extra:
        regs += extra(th)
    return regs


def build_atlas(aid, th):
    regs = sorted(regions(aid, th), key=lambda r: (-r[2], -r[1]))
    for w, h in ATLAS_SIZES:
        A = cl.Atlas(w, h, density=4)
        try:
            for name, rw, rh, mode, dens, _ in regs:
                A.alloc(name, rw, rh, mode=mode, density=dens)
        except ValueError:
            continue
        for name, rw, rh, mode, dens, paint in regs:
            A.paint(name, paint())
        return A
    raise ValueError("atlas trop petit pour %s" % aid)


def _extra_druide(th):
    return [("feuilles", 32, 32, "tile", 4, lambda: cl.leaves(32, 32, "fd")),
            ("bois", 32, 16, "tile", 4, lambda: bd.surface(32, 16, hexc("8a6238"), "bois", "bois")),
            ("fleur", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("e88ab8"), "fl1")),
            ("fleur2", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("f4f0e0"), "fl2"))]


def _extra_ingenieur(th):
    return [("verre", 16, 16, "full", 4, lambda: cl.lens(16, 16, "lv")),
            ("cuivre", 32, 8, "tile", 4, lambda: cl.metal(32, 8, hexc("b8683a"), "cu", rivet=None, edge=True)),
            ("laiton", 32, 16, "tile", 4, lambda: cl.gold(32, 16, hexc("c8963c"), "la"))]


def _extra_industrielle(th):
    def grille():
        g = cl.glow(16, 16, hexc("ff8a20"), "gr")
        g[::3, :, :3] = hexc("2a1a10")
        return g
    return [("cuivre", 32, 8, "tile", 4, lambda: cl.metal(32, 8, hexc("b8683a"), "cu2", rivet=None)),
            ("grille", 16, 16, "tile", 4, grille)]


def _extra_ruines(th):
    def plume():
        pl = cl.cloth(16, 16, hexc("e8e0c8"), "pl", None, None)
        pl[:, 7:9, :3] = hexc("5a4a3a")
        pl[10:, :, :3] = hexc("2fb8a8")
        return pl
    return [("pierre", 32, 32, "tile", 4, lambda: bd.surface(32, 32, hexc("8a8f84"), "pi", "pierre")),
            ("mousse", 32, 16, "tile", 4, lambda: cl.leaves(32, 16, "mo", base="3f6a2a", light="6f9a3a",
                                                             flowers=("4fd8c8",))),
            ("plume", 16, 16, "tile", 4, plume),
            ("os_perle", 8, 8, "tile", 2, lambda: cl.flat(8, 8, hexc("e8dcc0"), "op"))]


def _extra_corsaire(th):
    def crane():
        a = cl.flat(16, 16, hexc("1a1416"), "crn")
        cl.stamp(a, mo.CRANE, 0, 0, hexc("d6a640"))
        return a
    return [("rouge", 32, 16, "tile", 4, lambda: cl.cloth(32, 16, hexc("8a1418"), "ro", mo.POINT, hexc("d6a640"),
                                                         step=(8, 8))),
            ("chaine", 32, 8, "full", 4, lambda: bd.chain(32, 8, hexc("d6a640"), "ch")),
            ("crane", 16, 16, "full", 4, crane)]


def _extra_archimage(th):
    return [("glowsym", 32, 32, "full", 4, lambda: glow_symbol(th["symbol"], hexc(th["glow"]))),
            ("cristal", 16, 16, "tile", 4, lambda: cl.glow(16, 16, hexc("d090ff"), "cr"))]


def _extra_chasseur(th):
    return [("os", 32, 32, "tile", 4, lambda: cl.bone_tex(32, 32, "os")),
            ("ecailles", 32, 16, "tile", 4, lambda: cl.scales(32, 16, hexc("9a2a1a"), "ec", edge=hexc("4a100a")))]


def _extra_arcanique(th):
    return [("glowsym", 32, 32, "full", 4, lambda: glow_symbol(mo.ROUE, hexc(th["glow"]))),
            ("cristal", 16, 16, "tile", 4, lambda: cl.glow(16, 16, hexc("d090ff"), "cr"))]


def _extra_guerrier(th):
    return [("acier", 16, 16, "tile", 4, lambda: bd.surface(16, 16, hexc("9aa0aa"), "pt", "acier"))]


ATLAS_EXTRA = {"druide": _extra_druide, "ingenieur": _extra_ingenieur, "industrielle": _extra_industrielle,
               "ruines": _extra_ruines, "corsaire": _extra_corsaire, "archimage": _extra_archimage,
               "chasseur_dragons": _extra_chasseur, "arcanique": _extra_arcanique, "guerrier": _extra_guerrier}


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


def boxz(m, bone, name, x0, x1, y0, y1, sg, z0, z1, mats, **kw):
    a, b = zr(sg, z0, z1)
    return m.cube(bone, name, (x0, y0, a), (x1, y1, b), mats, **kw)


def side_mats(sg, out, inner=None, edge="edge", top=None, bottom="same"):
    d = {"all": edge, out_face(sg): out, in_face(sg): inner, "up": top if top is not None else edge}
    if bottom != "same":
        d["down"] = bottom
    return d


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

    # ------------------------------------------------------------ petites formes
    def oct_x(self, bone, name, c, r, x0, x1, mats):
        """Octogone (deux carrés à 0 et 45 deg) dans le plan (y, z), épaisseur x0..x1 : bosse devant le poitrail."""
        for k, ang in enumerate((0.0, 45.0)):
            self.m.cube(bone, "%s%d" % (name, k), (x0, c[1] - r * 0.93, c[2] - r * 0.93),
                        (x1, c[1] + r * 0.93, c[2] + r * 0.93), mats, rotation=(ang, 0, 0),
                        origin=((x0 + x1) / 2, c[1], c[2]))

    def oct_z(self, bone, name, c, r, sg, z0, z1, mats):
        """Octogone dans le plan (x, y), de |z| z0 à z1 du côté sg : bosse sur un flanc ou une aile."""
        za, zb = zr(sg, z0, z1)
        for k, ang in enumerate((0.0, 45.0)):
            self.m.cube(bone, "%s%d" % (name, k), (c[0] - r * 0.93, c[1] - r * 0.93, za),
                        (c[0] + r * 0.93, c[1] + r * 0.93, zb), mats, rotation=(0, 0, ang),
                        origin=(c[0], c[1], (za + zb) / 2))

    def oct_face(self, name, a, b0, b1, r, mats, zc=0.0):
        """Octogone posé sur le chanfrein (normale b)."""
        for k, ang in enumerate((0.0, 45.0)):
            FACE.box(self.m, "Skull", "%s%d" % (name, k), (a - r * 0.93, b0, zc - r * 0.93),
                     (a + r * 0.93, b1, zc + r * 0.93), mats, normal_spin=ang)

    def oct_y(self, bone, name, c, r, y0, y1, mats):
        """Octogone à plat (normale y) : sur le dessus de la croupière."""
        for k, ang in enumerate((0.0, 45.0)):
            self.m.cube(bone, "%s%d" % (name, k), (c[0] - r * 0.93, y0, c[2] - r * 0.93),
                        (c[0] + r * 0.93, y1, c[2] + r * 0.93), mats, rotation=(0, ang, 0),
                        origin=(c[0], (y0 + y1) / 2, c[2]))

    # ------------------------------------------------------------ tête (os Skull) : chanfrein et bride
    def tete(self):
        m, B = self.m, "Skull"
        lun = self.th["frontal"] == "lunettes"
        FACE.box(m, B, "chanfrein_front", (0.4, 0.05, -3.2), (4.6, 1.45, 3.2), {"all": "metal", "up": "chanfrein_h"})
        FACE.box(m, B, "chanfrein", (4.6, 0.05, -3.2), (10.6, 0.55, 3.2), {"all": "metal", "up": "chanfrein_b"})
        FACE.box(m, B, "chanfrein_nez", (10.2, 0.05, -3.3), (10.75, 0.75, 3.3), "edge")
        FACE.box(m, B, "chanfrein_arete", (4.6, 0.55, -0.4), (10.2, 0.9, 0.4), "edge")

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            # bord rabattu du chanfrein, au-dessus de l'oeil, jusqu'au nez
            z0, z1 = zr(sg, 3.2, 3.45)
            FACE.box(m, B, "chanfrein_bord" + suf, (0.4, -0.9, z0), (10.6, 0.6, z1), {"all": "edge", o: "bord", i: None})
            if not lun:
                # oeillère : sourcil de plaque et garde en avant de l'oeil
                z0, z1 = zr(sg, 3.45, 3.95)
                FACE.box(m, B, "oeillere" + suf, (1.7, -1.55, z0), (3.8, -0.9, z1), {"all": "edge", i: None})
                z0, z1 = zr(sg, 3.8, 4.25)            # au-dessus des joues du cheval externe (|z| 3,6, bombées)
                FACE.box(m, B, "oeillere_av" + suf, (3.5, -2.35, z0), (3.95, -1.55, z1), {"all": "edge", i: None})
            # garde de joue sous le bord, festonnée
            z0, z1 = zr(sg, 3.22, 3.45)
            FACE.box(m, B, "garde_joue" + suf, (4.4, -2.6, z0), (7.9, -0.9, z1),
                     {"all": "edge", o: "joue", i: None, "down": None})
            # bride : montant de joue par-dessus la garde, muserolle, anneau de mors
            z0, z1 = zr(sg, 3.45, 3.72)
            FACE.strap(m, B, "montant" + suf, (4.5, -0.6), (9.0, -2.9), 0.65, z0, z1, "leather", extend=0.2)
            z0, z1 = zr(sg, 3.45, 3.8)
            FACE.box(m, B, "muserolle" + suf, (8.0, -4.4, z0), (8.8, 0.4, z1), "leather")
            z0, z1 = zr(sg, 3.45, 4.0)
            FACE.box(m, B, "mors" + suf, (8.9, -3.55, z0), (10.0, -2.45, z1), "gold")

        sides(cote)
        getattr(self, "frontal_" + self.th["frontal"])()

    def frontal_fleuron(self):
        """Fleuron d'or à rubis sur le front."""
        self.oct_face("fleuron", 3.2, 1.45, 1.75, 1.05, "gold")
        FACE.box(self.m, "Skull", "fleuron_gemme", (2.8, 1.75, -0.42), (3.6, 2.12, 0.42), {"all": "gold", "up": "gemme"})

    def frontal_pointe(self):
        """Pointe d'acier dressée sur le front (rondelle rivetée, deux étages)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "pointe_base", (2.4, 1.45, -0.85), (4.0, 1.8, 0.85), "edge")
        FACE.box(m, B, "pointe", (2.75, 1.8, -0.45), (3.65, 2.6, 0.45), "acier")
        FACE.box(m, B, "pointe_bout", (3.0, 2.6, -0.2), (3.4, 3.5, 0.2), "acier")

    def frontal_rameau(self):
        """Couronne de feuillage sur le front et bosse de bois."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "rameau", (1.9, 1.45, -2.6), (4.4, 1.85, 2.6), "feuilles")
        self.oct_face("rameau_bosse", 3.15, 1.85, 2.15, 0.75, "bois")
        FACE.box(m, B, "rameau_fleur", (2.85, 2.15, -0.3), (3.45, 2.45, 0.3), "fleur")

    def frontal_cristal(self):
        """Cristal lumineux serti sur le front."""
        self.oct_face("cristal_serti", 3.2, 1.45, 1.75, 0.95, "edge")
        FACE.box(self.m, "Skull", "glow_cristal_front", (2.75, 1.7, -0.45), (3.65, 2.9, 0.45), "cristal",
                 normal_spin=45.0)

    def frontal_lunettes(self):
        """Grosses lunettes de laiton sur les yeux, reliées par une bride sur le front (ingénieur)."""
        m, B = self.m, "Skull"

        def lun(sg, suf):
            ca, cb = 2.6, -0.35
            for k, (spin, d) in enumerate(((0.0, 1.4), (45.0, 1.0))):
                z0, z1 = zr(sg, 3.45, 5.0)
                FACE.box(m, B, "lunette%d%s" % (k, suf), (ca - d, cb - d, z0), (ca + d, cb + d, z1),
                         {"all": "laiton", out_face(sg): "verre"}, spin=spin)
            z0, z1 = zr(sg, 4.75, 5.3)
            FACE.box(m, B, "lunette_cercle" + suf, (ca - 1.7, cb - 1.7, z0), (ca + 1.7, cb + 1.7, z1),
                     {"all": "laiton", out_face(sg): None, in_face(sg): None})
        sides(lun)
        FACE.box(m, B, "lunettes_bride", (2.3, 1.45, -3.3), (3.3, 1.75, 3.3), "leather")
        self.oct_face("lunettes_rivet", 2.8, 1.75, 2.05, 0.5, "laiton")

    def frontal_event(self):
        """Plaque frontale rivetée à évent lumineux et crête d'or (industrielle)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "frontal_plaque", (2.1, 1.45, -1.6), (4.4, 1.7, 1.6), {"all": "edge", "up": "metal"})
        FACE.box(m, B, "glow_event_front", (2.5, 1.7, -1.05), (4.0, 1.75, 1.05), {"all": None, "up": "grille"})
        FACE.box(m, B, "frontal_crete", (1.0, 1.45, -0.18), (4.5, 2.05, 0.18), "edge")

    def frontal_plumes(self):
        """Plumes sur les tempes et pierre turquoise sur le front (ruines)."""
        m, B = self.m, "Skull"

        def plume(sg, suf):
            z0, z1 = zr(sg, 3.7, 4.0)
            FACE.box(m, B, "plume" + suf, (0.55, -0.4, z0), (1.45, 3.0, z1), "plume")
        sides(plume)
        self.oct_face("pierre_front", 3.2, 1.45, 1.75, 0.95, "pierre")
        FACE.box(m, B, "pierre_front_gemme", (2.85, 1.75, -0.38), (3.55, 2.05, 0.38), {"all": "pierre", "up": "gemme"})

    def frontal_crane(self):
        """Plaque frontale au crâne d'or et pointe (corsaire)."""
        m, B = self.m, "Skull"
        FACE.box(m, B, "frontal_crane", (2.1, 1.45, -1.15), (4.4, 1.65, 1.15), {"all": "edge", "up": "crane"})
        FACE.box(m, B, "frontal_pointe", (1.05, 1.45, -0.3), (1.85, 2.05, 0.3), "edge")

    def frontal_cornes(self):
        """Cornes d'os vers l'arrière, crête d'os sur le chanfrein (chasseur de dragons)."""
        m, B = self.m, "Skull"

        def corne(sg, suf):
            start = FACE.p(-0.9, -1.7, 4.1 * sg)
            for k, (deg, ln, w) in enumerate(((50.0, 1.7, 1.0), (30.0, 1.3, 0.7), (15.0, 0.9, 0.45))):
                fr = Frame(start, deg)
                fr.box(m, B, "corne%d%s" % (k, suf), (-0.2 if k else -0.6, -w / 2, -w / 2), (ln, w / 2, w / 2), "os")
                start = fr.p(ln - 0.15, 0.0, 0.0)
        sides(corne)
        FACE.box(m, B, "crete_os", (1.9, 1.45, -0.25), (4.4, 1.95, 0.25), "os")
        FACE.box(m, B, "crete_os_haut", (2.5, 1.95, -0.15), (3.8, 2.5, 0.15), "os")

    # ------------------------------------------------------------ encolure (os MainNeck1) : crinet
    def encolure(self):
        """Crinet : cinq lames imbriquées de chaque côté (à gauche contre l'encolure, à droite hors des crins)."""
        m, B = self.m, "MainNeck1"
        for k, b0 in enumerate(LAMES_B0):
            a0 = 3.8 + 1.38 * k
            a1 = a0 + 1.6
            dz = 0.06 * k
            NECK.box(m, B, "crinet_g%d" % k, (a0, b0, -3.6 - dz), (a1, -0.35, -3.25 - dz),
                     {"all": "edge", "north": "lame", "south": None})
            NECK.box(m, B, "crinet_d%d" % k, (a0, b0, 5.0 + dz), (a1, -0.35, 5.35 + dz),
                     {"all": "edge", "south": "lame", "north": None})

    # ------------------------------------------------------------ poitrail (épaules) et bricole (garrot)
    def poitrail(self):
        m = self.m
        z0, z1 = Z_PEYTRAL
        y0, y1 = Y_PEYTRAL
        X = X_PEYTRAL

        def epaule(sg, suf):
            B = "FrontLeft" if sg < 0 else "FrontRight"
            # plaque de poitrail ; le coin bas intérieur est relevé (en virage sur place, le sein du cheval externe
            # monte jusqu'à y 25,3 et |z| 4,7 dans le repère de l'épaule)
            boxz(m, B, "peytral" + suf, X, X + 0.55, y0, y1, sg, 4.85, z1,
                 {"all": "edge", "west": "peytral", "east": None})
            boxz(m, B, "peytral_int" + suf, X, X + 0.55, 25.45, y1, sg, 3.45, 4.85,
                 {"all": "edge", "west": "metal", "east": None})
            boxz(m, B, "peytral_levre" + suf, X - 0.2, X, y1 - 0.5, y1, sg, 3.45, z1, "edge")
            # aile sur l'épaule, bas festonné, par-dessus le caparaçon
            boxz(m, B, "peytral_aile" + suf, X + 0.55, X_AILE, Y_AILE_BAS, y1, sg, z0, z1,
                 {"all": "edge", out_face(sg): "aile", in_face(sg): None, "down": None})
            # bricole : courroie de l'aile au garrot
            za, zb = zr(sg, z0, z0 + 0.35)
            FLAT.strap(m, B, "bricole" + suf, (-8.4, 29.2), (-5.6, 33.0), 1.1, za, zb, "leather")
            # bosse devant le poitrail, bossette d'attelage sur l'aile
            getattr(self, "bosse_" + self.th["bosse"])(B, sg, suf)
            getattr(self, "epaule_" + self.th["epaule"])(B, sg, suf)

        sides(epaule)
        x0, x1 = X_GARROT
        sides(lambda sg, suf: boxz(m, "BaseFront", "garrot" + suf, x0, x1, 32.6, 33.85, sg, 4.0, 9.2,
                                   {"all": "leather", in_face(sg): None, "down": None}))
        m.cube("BaseFront", "garrot", (x0, 33.85, -4.2), (x1, 34.5, 4.2), {"all": "leather", "down": None})
        m.cube("BaseFront", "garrot_boucle", (x0 + 0.2, 34.5, -0.7), (x1 - 0.2, 34.85, 0.7),
               {"all": "gold", "up": "boucle"})

    # bosses devant le poitrail (centre |z| 7,2, y 26,6 ; x < X_PEYTRAL)
    def _bosse_c(self, sg):
        return (0.0, 26.6, 7.2 * sg)

    def bosse_rosette(self, B, sg, suf):
        c = self._bosse_c(sg)
        self.oct_x(B, "bosse" + suf + "_", c, 1.25, X_PEYTRAL - 0.35, X_PEYTRAL, "edge")
        self.m.cube(B, "bosse_gemme" + suf, (X_PEYTRAL - 0.6, c[1] - 0.5, c[2] - 0.5), (X_PEYTRAL - 0.35, c[1] + 0.5,
                                                                                         c[2] + 0.5),
                    {"all": "gold", "west": "gemme"})

    def bosse_pointe(self, B, sg, suf):
        c = self._bosse_c(sg)
        m = self.m
        m.cube(B, "bosse_base" + suf, (X_PEYTRAL - 0.35, c[1] - 0.95, c[2] - 0.95), (X_PEYTRAL, c[1] + 0.95, c[2] + 0.95),
               "edge")
        m.cube(B, "bosse_pointe" + suf, (X_PEYTRAL - 1.05, c[1] - 0.45, c[2] - 0.45),
               (X_PEYTRAL - 0.35, c[1] + 0.45, c[2] + 0.45), "acier")
        m.cube(B, "bosse_bout" + suf, (X_PEYTRAL - 1.75, c[1] - 0.18, c[2] - 0.18),
               (X_PEYTRAL - 1.05, c[1] + 0.18, c[2] + 0.18), "acier")

    def bosse_feuille(self, B, sg, suf):
        c = self._bosse_c(sg)
        self.oct_x(B, "bosse" + suf + "_", c, 1.2, X_PEYTRAL - 0.35, X_PEYTRAL, "bois")
        self.m.cube(B, "bosse_feuilles" + suf, (X_PEYTRAL - 0.6, c[1] - 0.8, c[2] - 0.8),
                    (X_PEYTRAL - 0.35, c[1] + 0.8, c[2] + 0.8), "feuilles")

    def bosse_cristal(self, B, sg, suf):
        c = self._bosse_c(sg)
        self.oct_x(B, "bosse" + suf + "_", c, 1.2, X_PEYTRAL - 0.3, X_PEYTRAL, "edge")
        self.m.cube(B, "glow_bosse_cristal" + suf, (X_PEYTRAL - 0.9, c[1] - 0.45, c[2] - 0.45),
                    (X_PEYTRAL - 0.3, c[1] + 0.45, c[2] + 0.45), "cristal", rotation=(45, 0, 0),
                    origin=(X_PEYTRAL - 0.6, c[1], c[2]))

    def bosse_rouage(self, B, sg, suf):
        c = self._bosse_c(sg)
        m, mat, r = self.m, self.th.get("rouage", "gold"), 1.3
        for k, ang in enumerate((0.0, 45.0)):
            m.cube(B, "rouage_poitrail%d%s" % (k, suf), (X_PEYTRAL - 0.35, c[1] - r * 0.72, c[2] - r * 0.72),
                   (X_PEYTRAL, c[1] + r * 0.72, c[2] + r * 0.72), mat, rotation=(ang, 0, 0),
                   origin=(X_PEYTRAL - 0.175, c[1], c[2]))
        m.cube(B, "rouage_poitrail_axe" + suf, (X_PEYTRAL - 0.65, c[1] - 0.4, c[2] - 0.4),
               (X_PEYTRAL - 0.35, c[1] + 0.4, c[2] + 0.4), {"all": "gold", "west": "gemme"})

    def bosse_pierre(self, B, sg, suf):
        c = self._bosse_c(sg)
        self.oct_x(B, "bosse" + suf + "_", c, 1.2, X_PEYTRAL - 0.35, X_PEYTRAL, "pierre")
        self.m.cube(B, "bosse_gemme" + suf, (X_PEYTRAL - 0.6, c[1] - 0.5, c[2] - 0.5),
                    (X_PEYTRAL - 0.35, c[1] + 0.5, c[2] + 0.5), {"all": "pierre", "west": "gemme"})

    def bosse_chaine(self, B, sg, suf):
        self.bosse_rosette(B, sg, suf)
        # chaîne d'or en guirlande le long du bas du poitrail
        boxz(self.m, B, "chaine" + suf, X_PEYTRAL - 0.12, X_PEYTRAL - 0.1, Y_PEYTRAL[0] + 0.05, Y_PEYTRAL[0] + 0.85,
             sg, 4.9, 10.4, {"all": None, "west": "chaine", "east": "chaine"})

    def bosse_etoile(self, B, sg, suf):
        c = self._bosse_c(sg)
        self.oct_x(B, "bosse" + suf + "_", c, 1.25, X_PEYTRAL - 0.35, X_PEYTRAL, "gold")
        self.m.cube(B, "glow_bosse" + suf, (X_PEYTRAL - 0.6, c[1] - 0.5, c[2] - 0.5),
                    (X_PEYTRAL - 0.35, c[1] + 0.5, c[2] + 0.5), "cristal")

    def bosse_griffe(self, B, sg, suf):
        c = self._bosse_c(sg)
        m = self.m
        m.cube(B, "griffe_base" + suf, (X_PEYTRAL - 0.35, c[1] - 0.9, c[2] - 1.2), (X_PEYTRAL, c[1] + 0.9, c[2] + 1.2),
               "os")
        for k, dz in enumerate((-0.7, 0.0, 0.7)):
            m.cube(B, "griffe%d%s" % (k, suf), (X_PEYTRAL - 1.2, c[1] - 0.2, c[2] + dz - 0.17),
                   (X_PEYTRAL - 0.35, c[1] + 0.2, c[2] + dz + 0.17), "os", rotation=(0, 0, 25),
                   origin=(X_PEYTRAL - 0.35, c[1], c[2] + dz))

    # bossettes d'attelage sur l'aile (centre x -11,4, y 26,0, au-dessus de |z| 10,5)
    EPAULE_C = (-11.6, 26.1)

    def epaule_rosette(self, B, sg, suf):
        c = self.EPAULE_C
        self.oct_z(B, "bossette" + suf + "_", c, 1.2, sg, Z_PEYTRAL[1], Z_PEYTRAL[1] + 0.35, "edge")
        boxz(self.m, B, "bossette_gemme" + suf, c[0] - 0.5, c[0] + 0.5, c[1] - 0.5, c[1] + 0.5, sg, Z_PEYTRAL[1] + 0.35,
             Z_PEYTRAL[1] + 0.6, {"all": "gold", out_face(sg): "gemme"})

    def epaule_pointe(self, B, sg, suf):
        c, z = self.EPAULE_C, Z_PEYTRAL[1]
        boxz(self.m, B, "bossette_base" + suf, c[0] - 0.9, c[0] + 0.9, c[1] - 0.9, c[1] + 0.9, sg, z, z + 0.35, "edge")
        boxz(self.m, B, "bossette_pointe" + suf, c[0] - 0.4, c[0] + 0.4, c[1] - 0.4, c[1] + 0.4, sg, z + 0.35, z + 1.05,
             "acier")
        boxz(self.m, B, "bossette_bout" + suf, c[0] - 0.16, c[0] + 0.16, c[1] - 0.16, c[1] + 0.16, sg, z + 1.05,
             z + 1.6, "acier")

    def epaule_feuille(self, B, sg, suf):
        c, z = self.EPAULE_C, Z_PEYTRAL[1]
        self.oct_z(B, "bossette" + suf + "_", c, 1.1, sg, z, z + 0.3, "bois")
        boxz(self.m, B, "bossette_feuilles" + suf, c[0] - 0.75, c[0] + 0.75, c[1] - 0.75, c[1] + 0.75, sg, z + 0.3,
             z + 0.55, "feuilles")

    def epaule_rouage(self, B, sg, suf):
        c, z, r = self.EPAULE_C, Z_PEYTRAL[1], 1.5
        mat = self.th.get("rouage", "gold")
        za, zb = zr(sg, z, z + 0.4)
        for k, ang in enumerate((0.0, 45.0)):
            self.m.cube(B, "rouage%d%s" % (k, suf), (c[0] - r * 0.72, c[1] - r * 0.72, za),
                        (c[0] + r * 0.72, c[1] + r * 0.72, zb), mat, rotation=(0, 0, ang),
                        origin=(c[0], c[1], (za + zb) / 2))
        boxz(self.m, B, "rouage_axe" + suf, c[0] - 0.45, c[0] + 0.45, c[1] - 0.45, c[1] + 0.45, sg, z + 0.4, z + 0.7,
             {"all": "gold", out_face(sg): "gemme"})

    def epaule_pierre(self, B, sg, suf):
        c, z = self.EPAULE_C, Z_PEYTRAL[1]
        self.oct_z(B, "bossette" + suf + "_", c, 1.1, sg, z, z + 0.3, "pierre")
        boxz(self.m, B, "bossette_gemme" + suf, c[0] - 0.45, c[0] + 0.45, c[1] - 0.45, c[1] + 0.45, sg, z + 0.3,
             z + 0.5, {"all": "pierre", out_face(sg): "gemme"})

    def epaule_os(self, B, sg, suf):
        c, z = self.EPAULE_C, Z_PEYTRAL[1]
        boxz(self.m, B, "bossette_os" + suf, c[0] - 1.1, c[0] + 1.1, c[1] - 0.8, c[1] + 0.8, sg, z, z + 0.35, "os")
        boxz(self.m, B, "bossette_croc" + suf, c[0] - 0.3, c[0] + 0.3, c[1] - 0.3, c[1] + 0.3, sg, z + 0.35, z + 1.0,
             "os")

    # ------------------------------------------------------------ caparaçon (Middle) et ses pans
    def caparacon(self):
        """Haut du caparaçon (fixe) des épaules à la croupe, dessus fermé entre garrot et rein, et le bas découpé en
        pans (pan_*) : 3 devant et 5 derrière de chaque côté, accrochés au même bord, couleurs alternées."""
        m = self.m
        xa, xm, xr = X_DRAP
        y0, y1 = Y_DRAP

        def flanc(sg, suf):
            o, i = out_face(sg), in_face(sg)
            boxz(m, "Middle", "caparacon_avant" + suf, xa, xm, y0, y1, sg, *Z_DRAP_AV,
                 {"all": "cloth", o: "drap_av", i: "lining", "down": "lining"})
            boxz(m, "Middle", "caparacon" + suf, xm, xr, y0, y1, sg, *Z_DRAP,
                 {"all": "cloth", o: "drap", i: "lining", "down": "lining"})
            k = 0
            for x0, x1, n, (z0, z1) in ((xa, xm, N_PAN_AV, Z_PAN_AV), (xm, xr, N_PAN, Z_PAN)):
                w = (x1 - x0) / n
                half = (z1 - z0) / 2
                for j in range(n):
                    px0 = x0 + j * w + PAN_GAP / 2
                    px1 = px0 + w - PAN_GAP
                    lz = (z0, z0 + half) if k % 2 == 0 else (z0 + half, z1)
                    za, zb = zr(sg, *lz)
                    mats = {"all": None, o: "pan_a" if k % 2 == 0 else "pan_b", i: "pan_in"}
                    m.cube("Middle", "pan%s%d" % (suf, k), (px0, Y_PAN[0], za), (px1, Y_PAN[1], zb),
                           mats, origin=((px0 + px1) / 2, Y_PAN[1], (za + zb) / 2))
                    k += 1

        sides(flanc)
        z = Z_DRAP[1]
        m.cube("Middle", "caparacon_dessus", (X_DESSUS[0], Y_DESSUS[0], -z), (X_DESSUS[1], Y_DESSUS[1], z),
               {"all": "trim", "up": "dessus", "down": "lining"})

    # ------------------------------------------------------------ flançois, harnais (Middle)
    def flancois(self):
        """Plaque de flanc sous la sellette, motif repoussé du thème, bas festonné."""
        m = self.m
        sides(lambda sg, suf: boxz(m, "Middle", "flancois" + suf, X_FLANC[0], X_FLANC[1], Y_FLANC[0], Y_FLANC[1], sg,
                                   *Z_FLANC, {"all": "edge", out_face(sg): "flanchard", in_face(sg): None,
                                              "down": None}))

    def harnais(self):
        """Sellette à clefs d'or, traits le long des flancs, avaloire autour de la croupe."""
        m = self.m
        lea = "leather"
        m.cube("Middle", "sellette", (-2.9, 32.4, -5.0), (-0.45, 33.4, 5.0), {"all": lea, "up": "cloth"})
        m.cube("Middle", "sellette_dessous", (-2.9, Y_DESSUS[1], -4.6), (-0.45, 32.4, 4.6), lea)
        for sg, suf in ((-1, "_g"), (1, "_d")):
            za, zb = zr(sg, 2.4, 2.8)
            m.cube("Middle", "clef" + suf, (-2.7, 33.4, za), (-1.2, 34.9, zb),
                   {"all": None, "north": "anneau", "south": "anneau"})
        m.cube("Middle", "sellette_bouton", (-2.4, 33.4, -0.7), (-1.5, 34.0, 0.7), "gold")

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            t0, t1 = Y_TRAIT
            xa, xj, xr = X_TRAIT
            boxz(m, "Middle", "trait_av" + suf, xa, xj, t0, t1, sg, *Z_TRAIT_AV, {"all": lea, i: None})
            boxz(m, "Middle", "trait" + suf, X_FLANC[1], xr, t0, t1, sg, *Z_TRAIT, {"all": lea, i: None})
            boxz(m, "Middle", "trait_crochet" + suf, xa - 0.9, xa + 0.3, t0 - 0.25, t1 + 0.25, sg, Z_TRAIT_AV[0],
                 Z_TRAIT_AV[1] + 0.15, {"all": "gold", o: "gemme"})
            boxz(m, "Middle", "avaloire" + suf, 8.0, X_DRAP[2], 22.9, 24.1, sg, 9.02, 9.3, {"all": lea, i: None})
            boxz(m, "Middle", "avaloire_hanche" + suf, 12.6, 13.6, 24.1, 26.8, sg, 9.02, 9.28, {"all": lea, i: None})
            boxz(m, "Middle", "avaloire_anneau" + suf, 12.3, 13.9, 22.7, 24.3, sg, 9.3, 9.5,
                 {"all": None, o: "anneau", i: "anneau"})

        sides(cote)

    # ------------------------------------------------------------ croupière (Base)
    def croupiere(self):
        """Croupière de plaques : côtés festonnés par-dessus le caparaçon, dessus à arête, ornement du thème."""
        m = self.m
        x0, xt = X_CROUPE
        yb, yt0, yt1 = Y_CROUPE
        z0, z1 = Z_CROUPE
        yc, zd = Y_CROUPE_COTE, Z_CROUPE_DESSUS

        def cote(sg, suf):
            o, i = out_face(sg), in_face(sg)
            boxz(m, "Base", "croupiere" + suf, x0, xt, yb, yc, sg, z0, z1,
                 {"all": "edge", o: "croupe", i: None, "down": None})
            # biseau entre le côté et le dessus (la croupe est ronde)
            p1, p2 = np.array([yt1 - 0.175, zd]), np.array([yc - 0.1, z1 - 0.175])
            d = p2 - p1
            L = float(np.linalg.norm(d))
            n = np.array([d[1], -d[0]]) / L                      # vers le haut et le dehors
            c = (p1 + p2) / 2 + n * 0.175
            ang = math.degrees(math.atan2(-d[0], d[1]))
            m.cube("Base", "croupiere_biseau" + suf, (x0, c[0] - 0.175, sg * c[1] - L / 2 - 0.15),
                   (xt, c[0] + 0.175, sg * c[1] + L / 2 + 0.15), {"all": "edge", "up": "croupe_biseau", "down": None},
                   rotation=(ang * sg, 0, 0), origin=((x0 + xt) / 2, c[0], sg * c[1]))

        sides(cote)
        m.cube("Base", "croupiere_dessus", (x0, yt0, -zd), (xt, yt1, zd),
               {"all": "edge", "up": "croupe_dessus", "down": None})
        m.cube("Base", "croupiere_arete", (x0 + 0.4, yt1, -0.45), (xt, yt1 + 0.3, 0.45), "edge")
        getattr(self, "croupe_" + self.th["croupe"])()

    Y_ORN = Y_CROUPE[2] + 0.3

    def croupe_fleuron(self):
        y = self.Y_ORN
        self.oct_y("Base", "croupe_fleuron", (10.0, 0, 0), 1.35, y, y + 0.3, "gold")
        self.m.cube("Base", "croupe_fleuron_gemme", (9.55, y + 0.3, -0.45), (10.45, y + 0.6, 0.45),
                    {"all": "gold", "up": "gemme"})

    def croupe_pointes(self):
        y = self.Y_ORN
        for k, x in enumerate((5.2, 9.4, 13.6)):
            self.m.cube("Base", "croupe_pointe%d" % k, (x - 0.4, y, -0.4), (x + 0.4, y + 0.7, 0.4), "acier")
            self.m.cube("Base", "croupe_pointe_bout%d" % k, (x - 0.16, y + 0.7, -0.16), (x + 0.16, y + 1.4, 0.16),
                        "acier")

    def croupe_feuillage(self):
        y = self.Y_ORN
        m = self.m
        m.cube("Base", "feuilles_croupe", (12.6, y - 0.3, -1.5), (14.8, y + 0.4, 1.5), "feuilles")
        m.cube("Base", "fleur_croupe", (13.3, y + 0.4, -0.4), (14.1, y + 0.8, 0.4), "fleur")
        self.oct_y("Base", "croupe_bosse", (6.6, 0, 0), 1.0, y - 0.3, y + 0.05, "bois")

    def croupe_cristaux(self):
        y = self.Y_ORN
        self.oct_y("Base", "croupe_serti", (11.0, 0, 0), 1.2, y - 0.3, y, "edge")
        self.m.cube("Base", "glow_cristal_croupe", (10.6, y, -0.45), (11.5, y + 1.6, 0.45), "cristal",
                    rotation=(0, 45, 0))
        self.m.cube("Base", "glow_cristal_croupe2", (11.6, y, -1.25), (12.2, y + 0.9, -0.65), "cristal",
                    rotation=(0, 30, 0))

    def croupe_tuyaux(self):
        """Tuyaux de cuivre en arceau sur la croupière et manomètre (ingénieur)."""
        m = self.m
        h1 = self.Y_ORN - 0.3
        for sg, suf in ((-1, "_g"), (1, "_d")):
            z0, z1 = zr(sg, 2.2, 3.0)
            m.cube("Base", "tuyau" + suf, (4.6, h1, z0), (5.4, h1 + 2.2, z1), "cuivre")
            z0, z1 = zr(sg, 2.05, 3.15)
            m.cube("Base", "tuyau_bague" + suf, (4.45, h1 + 1.0, z0), (5.55, h1 + 1.4, z1), "laiton")
        m.cube("Base", "tuyau_traverse", (4.6, h1 + 2.2, -3.0), (5.4, h1 + 3.0, 3.0), "cuivre")
        m.cube("Base", "tuyau_vanne", (4.4, h1 + 3.0, -0.9), (5.6, h1 + 3.3, 0.9), "laiton")
        m.cube("Base", "manometre", (13.0, h1 + 0.3, -1.2), (15.4, h1 + 1.0, 1.2), {"all": "laiton", "up": "verre"})

    def croupe_events(self):
        """Évents lumineux sur les côtés de la croupière, cheminée sur le dessus (industrielle)."""
        m = self.m
        z1 = Z_CROUPE[1]

        def event(sg, suf):
            boxz(m, "Base", "glow_event" + suf, 9.4, 13.6, 29.9, 31.6, sg, z1, z1 + 0.06,
                 {"all": None, out_face(sg): "grille"})
            boxz(m, "Base", "event_cadre" + suf, 9.1, 13.9, 31.6, 31.9, sg, z1, z1 + 0.3, "edge")
        sides(event)
        y = self.Y_ORN
        m.cube("Base", "cheminee", (12.9, y - 0.3, -0.6), (14.1, y + 1.4, 0.6), "metal")
        m.cube("Base", "cheminee_bague", (12.75, y + 1.0, -0.75), (14.25, y + 1.35, 0.75), "edge")

    def croupe_mousse(self):
        m = self.m
        y = self.Y_ORN
        m.cube("Base", "mousse_croupe", (4.2, y - 0.3, -2.6), (5.6, y + 0.15, 2.6), "mousse")
        m.cube("Base", "glow_cristal_croupe", (13.6, y - 0.1, -0.45), (14.5, y + 1.4, 0.45), "glow",
               rotation=(0, 45, 0))
        m.cube("Base", "glow_cristal_croupe2", (14.6, y - 0.1, -1.6), (15.3, y + 0.9, -0.9), "glow",
               rotation=(0, 30, 0))

    def croupe_crane(self):
        y = self.Y_ORN
        self.m.cube("Base", "croupe_crane", (9.0, y - 0.3, -1.1), (11.3, y - 0.1, 1.1), {"all": "edge", "up": "crane"})

    def croupe_cristal(self):
        y = self.Y_ORN
        m = self.m
        self.oct_y("Base", "croupe_serti", (10.2, 0, 0), 1.3, y - 0.3, y, "gold")
        m.cube("Base", "glow_croupe_cristal", (9.75, y, -0.45), (10.65, y + 1.3, 0.45), "cristal", rotation=(0, 45, 0))

    def croupe_crete_os(self):
        y = self.Y_ORN
        for k, x in enumerate((4.6, 7.4, 11.4, 14.2)):
            self.m.cube("Base", "crete%d" % k, (x, y, -0.4), (x + 0.8, y + 1.2, 0.4), "os")
            self.m.cube("Base", "crete_pointe%d" % k, (x + 0.15, y + 1.2, -0.25), (x + 0.65, y + 2.0, 0.25), "os")

    def build(self):
        self.tete()
        self.encolure()
        self.poitrail()
        self.caparacon()
        self.flancois()
        self.harnais()
        self.croupiere()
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

    def quads(self):
        return sum(1 for e in self.m.elements for f in e["faces"].values() if f["texture"] is not None)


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

    def glow_flancois(self, region="runes"):
        """Décalque lumineux sur chaque flançois (runes ou symbole)."""
        m = self.m
        z = Z_FLANC[1]
        x0, x1 = X_FLANC
        if region == "runes":
            sides(lambda sg, suf: boxz(m, "Middle", "glow_runes_flancois" + suf, x0 + 0.5, x1 - 0.5, 23.6, 24.6, sg,
                                       z, z + 0.03, {"all": None, out_face(sg): "runes"}))
        else:
            cx, cy, r = (x0 + x1) / 2, 27.0, 2.0
            sides(lambda sg, suf: boxz(m, "Middle", "glow_symbole" + suf, cx - r, cx + r, cy - r, cy + r, sg, z,
                                       z + 0.03, {"all": None, out_face(sg): region}))

    def glow_croupe(self, region="runes"):
        """Frise lumineuse sur les côtés de la croupière."""
        m = self.m
        z = Z_CROUPE[1]
        sides(lambda sg, suf: boxz(m, "Base", "glow_runes_croupe" + suf, 4.4, 14.9, 30.0, 31.2, sg, z, z + 0.03,
                                   {"all": None, out_face(sg): region}))

    def glow_chanfrein(self):
        FACE.box(self.m, "Skull", "glow_runes_chanfrein", (5.0, 0.9, -2.4), (10.0, 0.93, -0.5),
                 {"all": None, "up": "runes"})
        FACE.box(self.m, "Skull", "glow_runes_chanfrein2", (5.0, 0.9, 0.5), (10.0, 0.93, 2.4),
                 {"all": None, "up": "runes"})

    def ornements_crins(self, mats, pas=(2.5, 5.0, 7.5, 10.0), taille=0.8):
        """Petits ornements (perles, fleurs) sur le dessus gauche de l'encolure (les crins tombent à droite)."""
        m = self.m
        for k, a in enumerate(pas):
            NECK.box(m, "MainNeck1", "ornement_crins%d" % k, (a, 0.05, -2.3), (a + taille, 0.05 + taille, -2.3 + taille),
                     mats[k % len(mats)])

    for f in (jambieres, sabots_glow, yeux_glow, glow_flancois, glow_croupe, glow_chanfrein, ornements_crins):
        setattr(Armure, f.__name__, f)


_armure_methods()


def extra_druide(a):
    m = a.m
    a.ornements_crins(["fleur", "fleur2", "trim"], pas=(4.8, 6.8, 8.8, 10.8, 12.6), taille=0.9)

    def lierre(sg, suf):
        # lierre fleuri le long de la bricole
        B = "FrontLeft" if sg < 0 else "FrontRight"
        za, zb = zr(sg, Z_PEYTRAL[0] + 0.35, Z_PEYTRAL[0] + 0.7)
        FLAT.strap(m, B, "lierre_bricole" + suf, (-8.1, 29.6), (-6.0, 32.4), 1.2, za, zb, "feuilles")
        za, zb = zr(sg, Z_PEYTRAL[0] + 0.7, Z_PEYTRAL[0] + 0.95)
        m.cube(B, "fleur_bricole" + suf, (-7.4, 30.4, za), (-6.7, 31.1, zb), "fleur")
    sides(lierre)


def extra_arcanique(a):
    a.yeux_glow(0.8)
    a.glow_flancois("runes")
    a.glow_croupe("runes")
    a.glow_chanfrein()
    # cristaux sur le dessus de l'encolure (côté gauche, hors des crins)
    for k, (a0, hgt) in enumerate(((5.0, 1.6), (7.6, 2.2), (10.2, 1.8))):
        NECK.box(a.m, "MainNeck1", "glow_cristal_crins%d" % k, (a0, 0.4, -2.2), (a0 + 0.9, hgt + 0.4, -1.3), "cristal",
                 spin=-18.0)


def extra_ingenieur(a):
    a.jambieres("laiton", bord="cuivre")


def extra_industrielle(a):
    m = a.m
    z1 = Z_PEYTRAL[1]

    def piston(sg, suf):
        B = "FrontLeft" if sg < 0 else "FrontRight"
        za, zb = zr(sg, z1, z1 + 0.9)
        m.cube(B, "piston_cylindre" + suf, (-14.3, 23.6, za), (-13.1, 26.4, zb), "metal")
        za, zb = zr(sg, z1, z1 + 1.05)
        m.cube(B, "piston_bague" + suf, (-14.45, 25.7, za), (-12.95, 26.1, zb), "edge")
        za, zb = zr(sg, z1 + 0.25, z1 + 0.65)
        m.cube(B, "piston_tige" + suf, (-13.95, 26.4, za), (-13.45, 27.9, zb), "cuivre")
    sides(piston)
    a.glow_flancois("grille")
    a.jambieres("metal", bord="edge")


def extra_ruines(a):
    a.ornements_crins(["trim", "os_perle", "trim", "os_perle"], pas=(4.8, 7.0, 9.2, 11.4), taille=0.7)
    a.glow_flancois("runes")
    a.glow_croupe("runes")


def extra_corsaire(a):
    a.jambieres("metal", bord="rouge")


def extra_archimage(a):
    a.glow_flancois("glowsym")
    a.sabots_glow()


def extra_chasseur(a):
    m = a.m
    a.yeux_glow(0.7)

    def plaques(sg, suf):
        # plaques d'os sur la bricole
        B = "FrontLeft" if sg < 0 else "FrontRight"
        za, zb = zr(sg, Z_PEYTRAL[0] + 0.35, Z_PEYTRAL[0] + 0.65)
        for k, (p0, p1) in enumerate((((-8.0, 29.9), (-7.3, 30.9)), ((-6.9, 31.4), (-6.2, 32.4)))):
            FLAT.strap(m, B, "plaque_os%d%s" % (k, suf), p0, p1, 1.5, za, zb, "os")
    sides(plaques)
    a.jambieres("os", bord="ecailles")


EXTRAS = {"druide": extra_druide, "arcanique": extra_arcanique, "ingenieur": extra_ingenieur,
          "industrielle": extra_industrielle, "ruines": extra_ruines, "corsaire": extra_corsaire,
          "archimage": extra_archimage, "chasseur_dragons": extra_chasseur}


def main():
    ids = sys.argv[1:] or list(THEMES)
    for aid in ids:
        a = Armure(aid).build()
        n = a.save()
        print("caravane_armure_%s : %d cubes, %d quads, texture %dx%d" % (aid, n, a.quads(), a.atlas.w, a.atlas.h))


if __name__ == "__main__":
    main()
