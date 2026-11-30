#!/usr/bin/env python3
"""Generateur du GROUPE B (ossements) des decorations necromantiques (1.36.0) : les six modeles, l'atlas du groupe
en 4 variantes, 24 descripteurs, 24 icones, l'audit (zero defaut exige) et les planches de comparaison.

    python3 tools/necro/generate_necro_b.py                 # les six decorations
    python3 tools/necro/generate_necro_b.py crane_geant     # une seule (nom sans le prefixe necro_)
    python3 tools/necro/generate_necro_b.py --no-sheet      # sans les planches
    python3 tools/necro/generate_necro_b.py main_squelettique --search=80 [--start=200]   # recherche de graine
    python3 tools/necro/generate_necro_b.py crane_geant --why                # imprime les cubes autour des trous

Les graines retenues (BEST_SEED) donnent, avec ce code, un audit a ZERO defaut pour chaque variante ; toute
modification de la geometrie demande de relancer --search (la graine ne decale que de quelques 1/64).

Ecrit : models/entity/necro_<nom>.bbmodel (+ blockbench/), textures/entity/necro_b_<variante>.png,
necro/necro_<nom>_<variante>.json, textures/item/necro_<nom>_<variante>.png ; planches dans
<scratchpad>/necro_out/b_<nom>.png. Voir tools/necro/necrolib_b.py (repere, os animes, audit).
"""
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_b as nb  # noqa: E402

B, BM, BV, BD, D = "bone", "bone_moss", "bone_vein", "bone_dark", "socket"
R, RM, RV = "rock", "rock_moss", "rock_vein"


# ---------------------------------------------------------------- reglage fin (recherche du zero defaut)
# Les trous parasites de l'audit dependent de coincidences de silhouettes (deux pieces presque jointives vues sous
# un angle) : chaque modele a une graine SEED qui decale tres legerement (quelques 1/64) amas, cotes, doigts,
# vertebres et roches ; run(..., search=n) essaie n graines et garde la premiere a zero defaut (BEST_SEED fige le
# resultat pour une regeneration identique).
import random as _random  # noqa: E402
SEED = [0]
_J = [None]
BEST_SEED = {"crane_geant": 5, "monticule_ossements": 0, "cage_thoracique": 6, "colonne_vertebrale": 22, "crane_dragon": 15, "main_squelettique": 201}


def jt(a):
    """Decalage aleatoire dans [-a, a] (0 pour la graine 0)."""
    return _J[0].uniform(-a, a) if _J[0] is not None else 0.0


def rs(base):
    return base + 101 * SEED[0]


def fx(m, kind, p, parent=None):
    return m.bone(m.uniq("fx_" + kind), parent=parent, pivot=p)


def segment(m, bone, name, p0, p1, d, mat=B, roll=6.0, ext=0.0, dz=None):
    """Boite tournee de p0 a p1 (section d x d, ou d x dz), prolongee de ext a chaque bout."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    c = (p0 + p1) / 2
    L = float(np.linalg.norm(p1 - p0)) + 2 * ext
    rot = nb.dir_rot(p1 - p0, roll)
    return m.rbox(bone, name, c, (L, d, d if dz is None else dz), mat, rot)


# ======================================================================== 7. crane geant
def build_crane_geant():
    m = nb.Model("necro_crane_geant")
    m.bounds = ((-2.9, 0, -2.7), (2.9, 3.7, 2.7))
    m.light = 9
    rk = m.bone("roches")
    sk = m.bone("crane", pivot=(0, 1.5, 0))
    # boite cranienne : moitie gauche moussue, moitie droite fendue de veines
    m.box(sk, "base", -1.56, 0.0, -1.5, 1.56, 0.9, 0.62, {"all": B, "-y": None})
    m.box(sk, "voute_g", -1.55, 0.85, -1.7, 0.0, 2.92, 0.75, {"all": BM, "-y": None})
    m.box(sk, "voute_d", 0.0, 0.85, -1.7, 1.55, 2.92, 0.75, {"all": BV, "-y": None})
    m.box(sk, "calotte_g", -1.38, 2.86, -1.52, 0.0, 3.2, 0.7, {"all": BM, "-y": None})
    m.box(sk, "calotte_d", 0.0, 2.86, -1.52, 1.38, 3.2, 0.7, {"all": BV, "-y": None})
    m.box(sk, "sommet", -1.0, 3.14, -1.18, 0.96, 3.42, 0.48, {"all": BV, "-y": None})
    m.box(sk, "occiput", -1.25, 1.05, -1.96, 1.25, 2.8, -1.6, {"all": B})
    m.box(sk, "occiput_b", -0.85, 1.35, -2.12, 0.85, 2.5, -1.9, {"all": BM})
    m.box(sk, "parietal_g", -1.72, 1.3, -1.32, -1.5, 2.62, 0.42, {"all": BM})
    m.box(sk, "parietal_d", 1.5, 1.3, -1.32, 1.72, 2.62, 0.42, {"all": B})
    # front et arcade
    m.box(sk, "front_g", -1.45, 2.25, 0.6, 0.0, 2.95, 1.3, {"all": BM, "-z": None})
    m.box(sk, "front_d", 0.0, 2.25, 0.6, 1.45, 2.95, 1.3, {"all": BV, "-z": None})
    m.box(sk, "arcade", -1.5, 1.95, 0.6, 1.5, 2.3, 1.45, {"all": B, "-y": BD, "-z": None})
    # orbites (fond sombre), parois
    m.box(sk, "paroi_g", -1.5, 1.18, 0.6, -1.18, 2.0, 1.4, {"all": B, "+x": BD, "-z": None})
    m.box(sk, "paroi_m", -0.3, 1.42, 0.6, 0.3, 2.0, 1.42, {"all": B, "+x": BD, "-x": BD, "-z": None})
    m.box(sk, "paroi_d", 1.18, 1.18, 0.6, 1.5, 2.0, 1.4, {"all": B, "-x": BD, "-z": None})
    m.box(sk, "fond_orbites", -1.22, 0.9, 0.68, 1.22, 2.0, 0.8, {"all": D})
    # pommettes, nez
    m.box(sk, "joue_g", -1.5, 0.82, 0.6, -0.22, 1.22, 1.4, {"all": B, "+y": BD, "+x": BD, "-z": None})
    m.box(sk, "joue_d", 0.22, 0.82, 0.6, 1.5, 1.22, 1.4, {"all": B, "+y": BD, "-x": BD, "-z": None})
    m.box(sk, "nez_g", -0.34, 1.18, 0.6, -0.18, 1.5, 1.38, {"all": B, "+x": BD, "-z": None})
    m.box(sk, "nez_d", 0.18, 1.18, 0.6, 0.34, 1.5, 1.38, {"all": B, "-x": BD, "-z": None})
    m.box(sk, "flanc_g", -1.72, 0.0, -1.0, -1.5, 1.0, 1.05, {"all": BM, "-y": None})
    m.box(sk, "flanc_d", 1.5, 0.0, -1.0, 1.72, 1.0, 1.05, {"all": B, "-y": None})
    m.box(sk, "zygoma_g", -1.68, 0.95, 0.35, -1.45, 1.6, 1.15, {"all": BM})
    m.box(sk, "zygoma_d", 1.45, 0.95, 0.35, 1.68, 1.6, 1.15, {"all": B})
    # machoire superieure et dents (bouche sombre derriere)
    m.box(sk, "maxillaire", -1.15, 0.45, 0.5, 1.15, 0.88, 1.3, {"all": B, "-z": None})
    m.box(sk, "bouche", -1.05, 0.04, 0.5, 1.05, 0.5, 0.98, {"all": D, "-y": None})
    for k in range(6):
        x = -0.85 + 0.34 * k
        m.box(sk, "dent_%d" % k, x - 0.13, 0.06 if k % 2 else 0.14, 1.0, x + 0.13, 0.5, 1.26, {"all": B, "-y": None})
    # orbites lumineuses
    eyes = m.bone("pulse_0", parent=sk, pivot=(0, 1.58, 0.9))
    for s, nm in ((-1, "g"), (1, "d")):
        m.box(eyes, "glow_orbite_" + nm, s * 0.74 - 0.32, 1.32, 0.84, s * 0.74 + 0.32, 1.88, 0.92, "glow_eye")
        m.box(eyes, "glow_pupille_" + nm, s * 0.74 - 0.09, 1.52, 0.9, s * 0.74 + 0.09, 1.7, 1.06, "glow_core")
        fx(m, "soul", (s * 0.74, 1.6, 1.12), parent=sk)
        m.lights.append(((s * 0.74, 1.6, 0.95), 1.3))
    # roches empilees a gauche (veines lumineuses), petit tas a droite
    m.box(rk, "pile_0", -2.4, 0.0, -1.3, -1.44, 0.86, 0.3, {"all": RV, "-y": None})
    m.box(rk, "pile_1", -2.26, 0.8, -1.1, -1.5, 1.56, 0.12, {"all": R})
    m.box(rk, "pile_2", -2.1, 1.5, -0.86, -1.56, 2.16, -0.06, {"all": RV})
    m.box(rk, "pile_3", -2.66, 0.0, -0.36, -2.18, 0.56, 0.5, {"all": RM, "-y": None})
    m.box(rk, "pile_4", -2.56, 0.5, -0.9, -2.06, 1.1, -0.3, {"all": R})
    m.box(rk, "pile_5", -1.98, 0.0, 0.24, -1.5, 0.62, 0.7, {"all": RV, "-y": None})
    m.box(rk, "pile_6", -1.86, 2.1, -0.62, -1.58, 2.4, -0.3, {"all": R})
    m.box(rk, "tas_0", 1.6, 0.0, -0.95, 2.24, 0.62, -0.18, {"all": RM, "-y": None})
    m.box(rk, "tas_1", 1.66, 0.56, -0.8, 2.08, 0.94, -0.34, {"all": R})
    nb.rock_bed(m, rk, rs(7), 0.0, 0.0, 2.5, 2.15, n=26, avoid=[(-1.45, -1.55, 1.45, 1.35)])
    # cristaux devant a gauche et a droite
    cl = m.bone("pulse_1", pivot=(-1.75, 0.5, 1.15))
    tips = nb.cluster(m, cl, "g", -2.0 + jt(0.06), 0.1, 1.32 + jt(0.06), [(0, 0, 1.35, 0.4, 6, 8), (-0.27, 0.05, 0.9, 0.3, 6, 20),
                                                     (0.26, 0.06, 0.62, 0.28, 10, 5), (-0.05, 0.62, 0.45, 0.2, 22, 5)])
    fx(m, "smoke", tuple(tips[0] + np.array([0, 0.15, 0])))
    cr = m.bone("pulse_2", pivot=(1.85, 0.5, 0.95))
    tips = nb.cluster(m, cr, "d", 1.95 + jt(0.06), 0.1, 1.0 + jt(0.06), [(0, 0, 1.2, 0.36, 5, -8), (0.24, 0.04, 0.75, 0.28, 8, 22),
                                                    (-0.22, 0.12, 0.55, 0.24, 12, 18)])
    fx(m, "rise", tuple(tips[0] + np.array([0, 0.1, 0])))
    m.collide((-1.72, 0, -2.12, 1.72, 3.44, 1.45))
    m.collide((-2.4, 0, -1.3, -1.44, 2.16, 0.3))
    m.collide((1.6, 0, -0.95, 2.24, 0.94, -0.18))
    return m


# ======================================================================== 8. crane de dragon (museau vers -x)
def build_crane_dragon():
    m = nb.Model("necro_crane_dragon")
    m.bounds = ((-3.9, 0, -2.3), (3.9, 3.9, 2.3))
    m.light = 8
    rk = m.bone("roches")
    sk = m.bone("crane", pivot=(0, 1.3, 0))
    # machoire inferieure posee sur les roches, dents vers le haut
    m.box(sk, "mandibule_av", -2.7, 0.12, 0.42, 0.6, 0.52, 0.74, {"all": B, "-y": None})
    m.box(sk, "mandibule_ar", -2.7, 0.12, -0.74, 0.6, 0.52, -0.42, {"all": B, "-y": None})
    m.box(sk, "menton", -2.98, 0.12, -0.72, -2.55, 0.48, 0.72, {"all": B, "-y": None})
    m.box(sk, "langue", -2.6, 0.12, -0.46, 0.5, 0.34, 0.46, {"all": BD, "-y": None})
    m.box(sk, "charniere_av", 0.3, 0.3, 0.46, 1.04, 1.12, 0.82, {"all": B})
    m.box(sk, "charniere_ar", 0.3, 0.3, -0.82, 1.04, 1.12, -0.46, {"all": B})
    for k in range(8):
        x = -2.62 + 0.34 * k
        for zc in (0.6, -0.6):
            top = 0.9 if k % 2 == 0 else 0.78
            m.box(sk, m.uniq("dent_bas"), x - 0.08, 0.48, zc - 0.09, x + 0.08, top, zc + 0.09, {"all": B, "-y": None})
    # museau releve (gueule ouverte), dents superieures
    m.box(sk, "museau", -3.08, 1.3, -0.7, -0.45, 1.86, 0.7, {"all": B})
    m.box(sk, "chanfrein", -2.42, 1.8, -0.6, -0.45, 2.12, 0.6, {"all": BV, "-y": None})
    m.box(sk, "narine_av", -2.94, 1.86, 0.12, -2.66, 1.92, 0.38, {"all": D, "-y": None})
    m.box(sk, "narine_ar", -2.94, 1.86, -0.38, -2.66, 1.92, -0.12, {"all": D, "-y": None})
    m.box(sk, "gorge", -2.96, 0.46, -0.44, 0.5, 1.34, 0.44, {"all": D})
    for k in range(7):
        x = -2.88 + 0.34 * k
        for zc in (0.57, -0.57):
            bot = 0.86 if k % 2 == 0 else 0.98
            m.box(sk, m.uniq("dent_haut"), x - 0.085, bot, zc - 0.09, x + 0.085, 1.32, zc + 0.09, {"all": B, "+y": None})
    # boite cranienne, orbites (fond sombre traversant), arcades
    m.box(sk, "crane", -0.5, 0.85, -0.95, 1.3, 2.45, 0.95, {"all": B})
    m.box(sk, "calotte", -0.3, 2.4, -0.7, 1.1, 2.72, 0.7, {"all": BV, "-y": None})
    m.box(sk, "nuque", 1.25, 1.0, -0.7, 1.62, 2.22, 0.7, {"all": B})
    m.box(sk, "arcade", -0.6, 2.22, -1.12, 0.6, 2.52, 1.12, {"all": B, "-y": BD})
    m.box(sk, "joue", -0.52, 1.0, -1.08, 0.64, 1.6, 1.08, {"all": B, "+y": BD})
    m.box(sk, "orbite_av", -0.66, 1.52, -1.1, -0.4, 2.27, 1.1, {"all": B, "+x": BD})
    m.box(sk, "orbite_ar", 0.38, 1.52, -1.1, 0.64, 2.27, 1.1, {"all": B, "-x": BD})
    m.box(sk, "fond_orbite", -0.44, 1.56, -0.98, 0.42, 2.25, 0.98, {"all": D})
    eye = m.bone("pulse_0", parent=sk, pivot=(0, 1.9, 0))
    m.box(eye, "glow_oeil", -0.2, 1.72, -1.03, 0.18, 2.08, 1.03, "glow_eye")
    m.box(eye, "glow_pupille", -0.07, 1.84, -1.08, 0.05, 1.96, 1.08, "glow_core")
    fx(m, "soul", (0.0, 1.9, 1.16), parent=sk)
    m.lights += [((0.0, 1.9, 1.0), 1.2), ((0.0, 1.9, -1.0), 1.2)]
    fx(m, "soul", (0.0, 1.9, -1.16), parent=sk)
    # cornes : deux par cote, en segments de plus en plus fins
    for s in (1, -1):
        for j, (p0, p1) in enumerate((((0.7, 2.46, 0.5 * s), (3.1, 3.32, 0.78 * s)),
                                      ((1.28, 1.92, 0.8 * s), (3.3, 2.3, 1.04 * s)))):
            p0, p1 = np.array(p0), np.array(p1)
            for k, (t0, t1, d) in enumerate(((0.0, 0.42, 0.42), (0.38, 0.74, 0.34), (0.7, 1.0, 0.26))):
                segment(m, sk, "corne_%d%d_%d" % ((s + 1) // 2, j, k), p0 + (p1 - p0) * t0, p0 + (p1 - p0) * t1, d,
                        mat=B, roll=7.0 * s + 3 * j)
    m.box(sk, "crete_0", 0.55, 2.66, -0.16, 0.86, 2.92, 0.16, {"all": B, "-y": None})
    m.box(sk, "crete_1", 0.1, 2.66, -0.12, 0.34, 2.82, 0.12, {"all": B, "-y": None})
    # cristaux derriere la machoire, goutte qui tombe d'une corne
    cr = m.bone("pulse_1", pivot=(1.7, 0.7, 0.25))
    tips = nb.cluster(m, cr, "c", 1.85 + jt(0.05), 0.2, 0.25 + jt(0.05), [(0, 0, 1.8, 0.48, 4, 6), (0.35, -0.1, 1.3, 0.38, 6, 14),
                                                    (-0.33, 0.12, 1.35, 0.34, 12, 10), (0.75, 0.55, 0.8, 0.3, 14, 22),
                                                    (-0.2, -0.75, 0.7, 0.28, 14, 6)])
    # goutte qui tombe de la corne haute arriere (son dessus s'enfonce de 0.1 dans la corne)
    m.box(cr, "glow_goutte", 2.6, 1.55, -0.99, 2.67, 2.08, -0.92, "glow_crystal")
    m.box(cr, "glow_goutte_b", 2.59, 1.45, -1.0, 2.68, 1.58, -0.91, "glow_core")
    fx(m, "smoke", tuple(tips[0] + np.array([0, 0.15, 0])))
    fx(m, "rise", tuple(tips[3] + np.array([0, 0.1, 0])))
    nb.rock_bed(m, rk, rs(8), -0.1, 0.05, 3.45, 1.6, n=28, avoid=[(-2.98, -0.74, 1.05, 0.74), (1.2, -0.75, 2.95, 1.15)])
    m.box(rk, "socle_cristaux", 1.2, 0.0, -0.75, 2.4, 0.3, 0.7, {"all": RV, "-y": None})
    m.box(rk, "socle_cristaux_b", 2.2, 0.0, 0.3, 2.95, 0.26, 1.15, {"all": R, "-y": None})
    m.collide((-3.08, 0, -0.74, -0.45, 2.12, 0.74))
    m.collide((-0.66, 0, -1.12, 1.62, 2.9, 1.12))
    return m


# ======================================================================== 9. cage thoracique
CAGE_V2 = os.environ.get("CAGE_V2") is not None   # v2 (5 cotes fines) : trop de trous parasites, non retenue


def build_cage_thoracique():
    m = nb.Model("necro_cage_thoracique")
    m.bounds = ((-3.9, 0, -2.5), (3.9, 4.9, 2.5))
    m.light = 8
    rk = m.bone("roches")
    cage = m.bone("cage", pivot=(0, 2, 0))
    if CAGE_V2:   # 5 cotes plus fines et plus espacees (cristaux visibles, comme l'image)
        X = [-2.64, -1.32, 0.0, 1.32, 2.56]
        H = [3.5, 3.72, 3.5, 3.1, 2.5]
        RR = [1.74, 1.86, 1.78, 1.6, 1.36]
    else:
        X = [-2.75, -1.68, -0.62, 0.42, 1.45, 2.45]
        H = [3.5, 3.72, 3.58, 3.22, 2.82, 2.32]
        RR = [1.74, 1.86, 1.8, 1.64, 1.48, 1.28]
    N = 10
    tops = []
    X = [x + jt(0.04) for x in X]
    RR = [r + jt(0.05) for r in RR]
    for i, (x0, h, r) in enumerate(zip(X, H, RR)):
        lean = 0.22 + jt(0.06)

        def P(t, x0=x0, h=h, r=r, lean=lean):
            return np.array([x0 + lean * math.sin(t), 0.3 + (h - 0.3) * math.sin(t), r * math.cos(t)])
        for k in range(N):
            a, b = P(math.pi * k / N), P(math.pi * (k + 1) / N)
            d = (0.5 if k % 2 == 0 else 0.46) if CAGE_V2 else (0.68 if k % 2 == 0 else 0.64)
            if k == 0:
                a = a + np.array([0, 0.08, 0])
            if k == N - 1:
                b = b + np.array([0, 0.08, 0])
            segment(m, cage, "cote_%d_%d" % (i, k), a, b, d, mat=B if (i + k) % 4 else BM, roll=5.0 + 2 * (k % 3),
                    ext=0.08)
        m.box(cage, "pied_%d_av" % i, x0 - 0.36, 0.0, r - 0.38, x0 + 0.36, 0.38, r + 0.38, {"all": B, "-y": None})
        m.box(cage, "pied_%d_ar" % i, x0 - 0.34, 0.0, -r - 0.4, x0 + 0.38, 0.34, -r + 0.36, {"all": B, "-y": None})
        top = P(math.pi / 2)
        tops.append(top)
        m.cbox(cage, "vertebre_%d" % i, top + np.array([0.0, 0.14, 0]), (0.56, 0.48, 0.62), B)
        m.cbox(cage, "apophyse_%d" % i, top + np.array([0.06, 0.52, 0]), (0.38, 0.4, 0.34), B)
        m.cbox(cage, "crochet_%d" % i, top + np.array([0.22, 0.76, 0.0]), (0.44, 0.22, 0.28), B)
    for i in range(len(tops) - 1):
        a, b = tops[i] + np.array([0, 0.14, 0]), tops[i + 1] + np.array([0, 0.14, 0])
        segment(m, cage, "rachis_%d" % i, a, b, 0.36 if i % 2 else 0.32, mat=B, roll=9.0, ext=-0.12)
    xa, xb = (-0.66, 0.68) if CAGE_V2 else (-1.15, 0.95)
    ca = m.bone("pulse_0", pivot=(xa, 0.5, 0.15))
    tips = nb.cluster(m, ca, "a", xa + jt(0.05), 0.12, 0.15 + jt(0.05), [(0, 0, 1.05, 0.34, 5, 8), (0.22, 0.08, 0.72, 0.26, 14, 16),
                                                     (-0.21, -0.1, 0.62, 0.24, 10, 18), (0.1, 0.55, 0.5, 0.22, 18, 6)])
    fx(m, "smoke", tuple(tips[0] + np.array([0, 0.12, 0])))
    cb = m.bone("pulse_1", pivot=(xb, 0.5, -0.1))
    tips = nb.cluster(m, cb, "b", xb + jt(0.05), 0.12, -0.1 + jt(0.05), [(0, 0, 0.9, 0.34, 6, 8), (0.22, 0.06, 0.62, 0.26, 16, 18),
                                                    (-0.2, 0.1, 0.52, 0.22, 12, 14)])
    fx(m, "rise", tuple(tips[0] + np.array([0, 0.12, 0])))
    m.box(rk, "socle_a", xa - 0.4, 0.0, -0.3, xa + 0.4, 0.22, 0.45, {"all": RV, "-y": None})
    m.box(rk, "socle_b", xb - 0.35, 0.0, -0.45, xb + 0.35, 0.2, 0.25, {"all": RV, "-y": None})
    feet = [(xa - 0.45, -0.35, xa + 0.45, 0.8), (xb - 0.4, -0.5, xb + 0.4, 0.3)]
    for x0, r in zip(X, RR):
        feet += [(x0 - 0.32, r - 0.34, x0 + 0.32, r + 0.34), (x0 - 0.32, -r - 0.34, x0 + 0.32, -r + 0.34)]
    nb.rock_bed(m, rk, rs(9), -0.15, 0.0, 3.35, 2.05, n=30, avoid=feet)
    for x0, h, r in zip(X, H, RR):
        for s in (1, -1):
            m.collide((x0 - 0.28, 0, s * r - 0.28, x0 + 0.32, 1.5, s * r + 0.28))
            m.collide((x0 - 0.2, 1.5, s * r * 0.82 - 0.28, x0 + 0.38, h * 0.72, s * r * 0.82 + 0.28))
    return m


# ======================================================================== 10. main squelettique
def build_main_squelettique():
    m = nb.Model("necro_main_squelettique")
    m.bounds = ((-2.9, 0, -2.0), (2.9, 3.9, 2.0))
    m.light = 7
    rk = m.bone("roches")
    hand = m.bone("main", pivot=(0, 1.0, 0))
    m.box(hand, "radius", -0.46, 0.0, -0.24, 0.02, 0.78, 0.2, {"all": B, "-y": None})
    m.box(hand, "cubitus", -0.06, 0.0, -0.2, 0.44, 0.72, 0.24, {"all": B, "-y": None})
    m.box(hand, "carpe", -0.66, 0.68, -0.26, 0.66, 1.04, 0.26, {"all": B})
    m.box(hand, "paume", -0.82, 0.98, -0.22, 0.82, 1.74, 0.22, {"all": B})
    m.box(hand, "tetes_metacarpes", -0.86, 1.68, -0.19, 0.86, 1.86, 0.25, {"all": B})
    for f, x in enumerate((-0.6, -0.2, 0.2, 0.6)):
        m.box(hand, "metacarpe_%d" % f, x - 0.14, 1.0 + 0.04 * (f % 2), 0.18, x + 0.14, 1.7 - 0.03 * (f % 2), 0.3, {"all": B, "-z": None})
    fingers = [  # base x, direction, lengths, curl (degres, vers +z)
        # doigts presque paralleles et serres : vus de 3/4 ils se recouvrent sur toute leur longueur (aucune
        # poche fermee entre deux doigts), vus de face ils restent separes et ouverts vers le haut
        (-0.57, (-0.07, 1.0, 0.08), (0.55, 0.45, 0.38), (12, 26, 40)),
        (-0.19, (-0.025, 1.0, 0.08), (0.62, 0.5, 0.4), (12, 26, 40)),
        (0.19, (0.025, 1.0, 0.08), (0.58, 0.48, 0.38), (12, 26, 40)),
        (0.57, (0.07, 1.0, 0.08), (0.46, 0.38, 0.3), (12, 26, 40)),
    ]
    tipmax = 0
    for f, (xb, d0, Ls, curls) in enumerate(fingers):
        p = np.array([xb, 1.68, 0.04])
        d0 = np.array(d0, float) + np.array([jt(0.015), 0, jt(0.01)])
        curls = [c + jt(1.0) for c in curls]
        d0 /= np.linalg.norm(d0)
        dprev = None
        for k, (L, cu) in enumerate(zip(Ls, curls)):
            a = math.radians(cu)
            d = np.array([d0[0], d0[1] * math.cos(a), math.sin(a)])
            d /= np.linalg.norm(d)
            q = p + d * L
            wseg = (0.31, 0.29, 0.27)[k] + (0.015 if f % 2 else 0)
            segment(m, hand, "phalange_%d_%d" % (f, k), p, q, wseg, mat=B, roll=5 + 3 * k + f, ext=0.06)
            dprev = d
            p = q
        tipmax = max(tipmax, p[1])
    p = np.array([-0.62, 1.12, 0.05])
    for k, (L, d) in enumerate(((0.6, (-0.9, 0.4, 0.2)), (0.4, (-0.75, 0.6, 0.3)), (0.32, (-0.5, 0.8, 0.35)))):
        d = np.array(d, float)
        d /= np.linalg.norm(d)
        q = p + d * L
        segment(m, hand, "pouce_%d" % k, p, q, (0.32, 0.29, 0.26)[k], mat=B, roll=8 + 2 * k, ext=0.06)
        p = q
    hole = m.bone("pulse_1", pivot=(0, 0.1, 0.38))
    m.box(hole, "glow_trou", -0.42, 0.0, 0.24, 0.42, 0.13, 0.58, {"all": "glow_core", "-y": None})
    m.box(hole, "glow_trou_b", -0.34, 0.0, -0.5, 0.3, 0.11, -0.24, {"all": "glow_crystal", "-y": None})
    fx(m, "smoke", (0.0, 0.3, 0.42))
    m.lights.append(((0.0, 0.15, 0.4), 1.3))
    for k, (x0, z0, x1, z1, h, mat) in enumerate(((-0.98, -0.55, -0.5, 0.35, 0.42, RV), (0.48, -0.5, 0.98, 0.3, 0.38, RV),
                                                  (-0.62, 0.58, -0.06, 0.95, 0.3, R), (0.12, 0.62, 0.7, 0.98, 0.34, RM),
                                                  (-0.5, -0.92, 0.46, -0.52, 0.36, R))):
        m.box(rk, "anneau_%d" % k, x0, 0.0, z0, x1, h, z1, {"all": mat, "-y": None})
    cr = m.bone("pulse_0", pivot=(1.5, 0.6, 0.35))
    tips = nb.cluster(m, cr, "c", 1.55 + jt(0.05), 0.12, 0.3 + jt(0.05), [(0, 0, 1.6, 0.4, 6, 16), (-0.25, 0.08, 1.1, 0.32, 3, 8),
                                                   (0.52, -0.25, 0.75, 0.28, 8, 16), (0.1, 0.6, 0.45, 0.2, 20, 6)], sink=0.18)
    m.box(rk, "socle_cristaux", 1.15, 0.0, -0.45, 2.25, 0.22, 0.6, {"all": RV, "-y": None})
    fx(m, "rise", tuple(tips[0] + np.array([0, 0.1, 0])))
    nb.rock_bed(m, rk, rs(10), 0.0, 0.0, 2.35, 1.45, n=26, avoid=[(-1.0, -0.95, 1.0, 1.0), (1.1, -0.5, 2.3, 0.65)])
    m.collide((-0.82, 0, -0.26, 0.82, 1.74, 0.3))
    m.collide((-1.0, 1.74, -0.2, 1.0, tipmax, 0.7))
    m.collide((1.15, 0, -0.1, 1.95, 1.4, 0.6))
    return m


# ======================================================================== 11. monticule d'ossements
def skull(m, bone, name, c, s, rot):
    """Petit crane : boite cranienne (face avant = image skull_face), machoire, nuque arrondie."""
    x, y, z = c
    piv = (x, y, z)
    m.box(bone, name + "_crane", x - s / 2, y + 0.18 * s, z - s / 2, x + s / 2, y + s, z + s / 2,
          {"all": B, "+z": "skull_face"}, rot=rot, pivot=piv)
    m.box(bone, name + "_machoire", x - 0.38 * s, y, z - 0.12 * s, x + 0.38 * s, y + 0.22 * s, z + 0.44 * s,
          {"all": B}, rot=rot, pivot=piv)
    m.box(bone, name + "_nuque", x - 0.42 * s, y + 0.3 * s, z - 0.58 * s, x + 0.42 * s, y + 0.9 * s, z - 0.3 * s,
          {"all": B}, rot=rot, pivot=piv)


def build_monticule_ossements():
    m = nb.Model("necro_monticule_ossements")
    m.bounds = ((-2.7, 0, -2.0), (2.7, 3.0, 2.0))
    m.light = 6
    rk = m.bone("roches")
    os_ = m.bone("ossements", pivot=(0, 1, 0))
    mats = [R, RV, R, RM, R, RV, RM]
    k = 0
    hw = 0.31
    for xi, x in enumerate((-1.45, -0.9, -0.35, 0.2, 0.75, 1.3)):
        for zi, z in enumerate((-0.75, -0.2, 0.35)):
            if (xi, zi) in ((0, 0), (5, 0)):
                continue
            h = 0.55 + 0.06 * ((xi * 3 + zi * 5) % 3)
            m.box(rk, "palier1_%d" % k, x - hw, 0.0, z - hw, x + hw, h, z + hw, {"all": mats[k % 7], "-y": None})
            k += 1
    for xi, x in enumerate((-0.85, -0.3, 0.25, 0.8)):
        for zi, z in enumerate((-0.62, -0.07)):
            h = 1.15 + 0.06 * ((xi + zi * 2) % 3)
            m.box(rk, "palier2_%d" % k, x - hw, 0.45, z - hw, x + hw, h, z + hw, {"all": mats[k % 7]})
            k += 1
    for x, z, h in ((-0.05, -0.5, 1.72), (0.5, -0.52, 1.66), (0.25, -0.98, 1.6)):
        m.box(rk, "palier3_%d" % k, x - hw, 1.0, z - hw, x + hw, h, z + hw, {"all": mats[k % 7]})
        k += 1
    nb.rock_bed(m, rk, rs(11), 0.0, 0.0, 2.25, 1.5, n=16, hmax=0.3, avoid=[(-1.8, -1.1, 1.65, 0.7)])
    skull(m, os_, "crane_haut", (0.3, 1.6, -0.42), 0.9, nb.tilt_rot(4, -5, 12))
    skull(m, os_, "crane_centre", (-0.2, 0.62, 0.48), 0.92, nb.tilt_rot(-3, 4, -8))
    skull(m, os_, "crane_gauche", (-1.62, 0.12, 0.56), 0.8, nb.tilt_rot(3, 4, 22))
    skull(m, os_, "crane_droite", (1.68, 0.12, 0.5), 0.68, nb.tilt_rot(-4, -3, -26))
    nb.bone_stick(m, os_, "os_0", (-1.24, 0.3, 1.0), (-0.72, 1.45, 0.7), 0.16)
    nb.bone_stick(m, os_, "os_1", (0.62, 0.24, 1.12), (2.0, 0.66, 0.9), 0.16)
    nb.bone_stick(m, os_, "os_2", (1.0, 1.12, -0.22), (1.28, 2.3, -0.06), 0.16)
    nb.bone_stick(m, os_, "os_3", (-0.6, 1.2, -0.5), (-1.02, 2.16, -0.32), 0.15, roll=-9)
    nb.bone_stick(m, os_, "os_4", (-2.04, 0.24, -0.24), (-1.2, 0.52, -0.76), 0.15, roll=11)
    gl = m.bone("pulse_0", pivot=(0.5, 0.3, 1.05))
    tips = nb.cluster(m, gl, "m", 0.5, 0.08, 1.08, [(0, 0, 0.62, 0.32, 8, 6), (0.2, 0.06, 0.45, 0.22, 18, 14),
                                                   (-0.2, 0.04, 0.4, 0.22, 10, 20)])
    fx(m, "smoke", tuple(tips[0] + np.array([0, 0.1, 0])))
    fx(m, "soul", (0.3, 2.15, 0.1))
    m.collide((-1.76, 0, -1.06, 1.61, 0.67, 0.66))
    m.collide((-1.16, 0, -0.93, 1.11, 1.27, 0.24))
    m.collide((-0.36, 0, -1.29, 0.81, 2.62, 0.05))
    return m


# ======================================================================== 12. colonne vertebrale
def build_colonne_vertebrale():
    m = nb.Model("necro_colonne_vertebrale")
    m.bounds = ((-3.6, 0, -1.7), (3.6, 3.4, 1.7))
    m.light = 5
    rk = m.bone("roches")
    sp = m.bone("colonne", pivot=(0, 1.2, 0))
    xc, y0, ry = 0.35, 0.3, 2.05
    ths = [(math.radians(172 - (172 - 92) * k / 7 + jt(1.2)), 2.9) for k in range(8)] + \
          [(math.radians(84 - (84 - 6) * k / 5 + jt(1.2)), 2.15) for k in range(6)]

    def P(t, rx):
        return np.array([xc + rx * math.cos(t), y0 + ry * math.sin(t), 0.0])

    def T(t, rx):
        v = np.array([-rx * math.sin(t), ry * math.cos(t), 0.0])
        return v / np.linalg.norm(v)

    def arc_y(x):
        rx = 2.9 if x < xc else 2.15
        return y0 + ry * math.sqrt(max(0.0, 1 - ((x - xc) / rx) ** 2))
    for k, (t, rx) in enumerate(ths):
        c = P(t, rx)
        rot = nb.dir_rot(T(t, rx), roll=7.0 if k % 2 else -7.0)
        up = nb.xf(c + np.array([0, 1.0, 0]), c, rot) - c
        out = c - np.array([xc, y0, 0])
        sgn = 1.0 if np.dot(up, out) > 0 else -1.0
        mat = BM if k in (3, 9) else B
        m.rbox(sp, "vertebre_%d" % k, c, (0.66, 0.56, 0.6), mat, rot)
        if k % 2 == 0:   # une apophyse sur deux : jamais deux apophyses jointives vues de 3/4
            m.rbox(sp, "apophyse_%d" % k, c + np.array([0.07, sgn * 0.46, 0]), (0.4, 0.6, 0.34), B, rot, pivot=c)
        m.rbox(sp, "apophyse_t_%d" % k, c + np.array([-0.05, sgn * 0.06, 0]), (0.26, 0.24, 1.0), B, rot, pivot=c)
        if k in (5, 9):
            m.rbox(sp, "pendant_%d" % k, c + np.array([0.0, -sgn * 0.46, 0.06]), (0.18, 0.5, 0.2),
                   "moss" if k % 4 == 1 else B, rot, pivot=c)
    # pieds : blocs d'os sous les deux bouts de l'arc (posent la colonne au sol)
    for j, (t, rx) in enumerate((ths[0], ths[-1])):
        c = P(t, rx)
        m.box(sp, "pied_%d" % j, c[0] - 0.36, 0.0, -0.34, c[0] + 0.36, c[1] + 0.05, 0.34, {"all": B, "-y": None})
    for j, xp in enumerate((-0.8, 0.85)):
        ytop = arc_y(xp) - 0.2
        y = 0.08
        k = 0
        while y < ytop - 0.05:
            h = min(0.36, ytop - y + 0.06)
            w = 0.36 if k % 2 == 0 else 0.3
            m.box(sp, "pilier_%d_%d" % (j, k), xp - w / 2, y, -w / 2 + 0.02 * j, xp + w / 2, y + h, w / 2 + 0.02 * j,
                  {"all": BM if (k + j) % 3 == 1 else B, "-y": None if k == 0 else B})
            y += h - 0.05
            k += 1
    for j, (xm, zm, L) in enumerate(((-1.3, 0.2, 0.5), (-0.3, -0.18, 0.42), (1.35, 0.16, 0.5), (1.85, -0.12, 0.36))):
        yb = arc_y(xm) - 0.24
        m.box(sp, "mousse_%d" % j, xm - 0.08, yb - L, zm - 0.09, xm + 0.08, yb + 0.06, zm + 0.09, {"all": "moss"})
    cr = m.bone("pulse_0", pivot=(0.05, 0.4, 0.3))
    tips = nb.cluster(m, cr, "c", 0.05 + jt(0.05), 0.1, 0.32 + jt(0.05), [(0, 0, 0.64, 0.34, 8, 6), (0.19, -0.05, 0.44, 0.2, 10, 16),
                                                   (-0.19, 0.06, 0.38, 0.2, 14, 18)])
    m.box(rk, "socle_cristaux", -0.3, 0.0, 0.05, 0.4, 0.2, 0.62, {"all": RV, "-y": None})
    fx(m, "smoke", tuple(tips[0] + np.array([0, 0.1, 0])))
    nb.rock_bed(m, rk, rs(12), 0.15, 0.0, 3.1, 0.98, n=24, avoid=[(-1.0, -0.22, -0.6, 0.22), (0.65, -0.2, 1.05, 0.24),
                                                               (-0.35, 0.0, 0.45, 0.67)])
    m.collide((-2.95, 0, -0.5, -1.75, 1.1, 0.5))
    m.collide((2.0, 0, -0.5, 2.95, 1.2, 0.5))
    for xp in (-0.8, 0.85):
        m.collide((xp - 0.18, 0, -0.18, xp + 0.18, arc_y(xp) - 0.2, 0.2))
    return m


DETAILS = {   # nombre de chapeaux / coulures / runes par decoration (os only_<variante>_*)
    "crane_geant": dict(caps=9, drips=5, runes=4, streaks=7),
    "crane_dragon": dict(caps=8, drips=5, runes=3, streaks=6, drip_rotated=False),
    "cage_thoracique": dict(caps=10, drips=6, runes=3, streaks=8),
    "main_squelettique": dict(caps=7, drips=3, runes=4, streaks=6, drip_rotated=False),
    "monticule_ossements": dict(caps=9, drips=3, runes=5, streaks=5),
    "colonne_vertebrale": dict(caps=9, drips=5, runes=3, streaks=6),
}

BUILDERS = {
    "crane_geant": build_crane_geant,
    "crane_dragon": build_crane_dragon,
    "cage_thoracique": build_cage_thoracique,
    "main_squelettique": build_main_squelettique,
    "monticule_ossements": build_monticule_ossements,
    "colonne_vertebrale": build_colonne_vertebrale,
}


def build(name, seed):
    SEED[0] = seed
    _J[0] = _random.Random(1000 + seed) if seed else None
    m = BUILDERS[name]()
    m._cull()
    nb.variant_details(m, rs(77), **DETAILS.get(name, {}))
    nb.bake_light(m)
    m.resolve()
    return m


def quick_defects(m, texs):
    """Audit sans ecriture (pour la recherche de graine)."""
    model = m.to_bbmodel()
    return nb.audit(model, texs, m.bounds, verbose=False, early=True)["defects"]


def run(name, sheet=True, it="", search=0):
    """Construit (graine BEST_SEED, ou recherche sur `search` graines), audite, exporte LE modele audite."""
    texs = {v: nb.Atlas(v).arr for v in nb.VARIANTS}      # en memoire (plusieurs generateurs peuvent tourner)
    seed = BEST_SEED.get(name, 0)
    start = int(next((a[8:] for a in sys.argv if a.startswith("--start=")), "1"))
    seeds = [seed] + ([k for k in range(start, start + search) if k != seed] if search else [])
    best = None
    for sd in seeds:
        m = build(name, sd)
        d = quick_defects(m, texs) if search else 0
        if search:
            print("   graine %d: %d defaut(s)" % (sd, d), flush=True)
        if best is None or d < best[0]:
            best = (d, sd, m)
        if d == 0:
            break
    d, seed, m = best
    if search:
        print("   graine retenue %d (%d defaut(s))" % (seed, d), flush=True)
    model = m.export()
    rep = nb.audit(model, texs, m.bounds)
    if rep["defects"] and "--why" in sys.argv:
        for v in nb.VARIANTS:
            nb.hole_culprits(model, texs[v], v=v)
    if sheet:
        out = nb.planche(model, m.name, os.path.join(nb.OUT, "b_%s%s.png" % (name, it)),
                         "%s - %d cubes - graine %d - audit %d defaut(s)" % (m.name, len(model["elements"]), seed,
                                                                             rep["defects"]))
        print("  planche:", out)
    return m, model, rep, seed


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    it = ""
    for a in sys.argv[1:]:
        if a.startswith("--it="):
            it = "_" + a[5:]
    names = args or list(BUILDERS)
    total = 0
    for nm in names:
        print("==", nm)
        search = 0
        for a in sys.argv[1:]:
            if a.startswith("--search="):
                search = int(a[9:])
        m, model, rep, seed = run(nm, sheet="--no-sheet" not in sys.argv, it=it, search=search)
        print("  graine %d" % seed)
        total += rep["defects"]
    print("TOTAL DEFAUTS GROUPE B = %d" % total)
