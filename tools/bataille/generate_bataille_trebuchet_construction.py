"""bataille_trebuchet_construction (1.40.0, groupe F) : trebuchet en construction (case 03 de siege.png).

Echafaudage du futur trebuchet : deux sablieres au sol et leurs traverses, deux rangees de six POTEAUX (avant /
arriere) ligatures de corde, grande LISSE horizontale a 3.5 blocs (ferrures de fer a croix laiton a chaque poteau),
lisses basses, cadre haut sur les deux grands poteaux du milieu (futur palier de l'axe) avec sa traverse et un
poteau a chapeau taille a droite ; ECHELLE appuyee a gauche, deux grandes ECHARPES (diagonales) dont une devant,
CHAINE qui pend a droite ; devant : etabli couvert d'un drap de lin blanc, tas de blocs de pierre (dont moussus),
bobine de corde (batlib_f.spool), poutres de reserve, mousse et touffes d'herbe. ~6.3 x 4.45 x 3 blocs (plus bas et aere que la 1re version) (le cote large
face au joueur). Sans variante (atlas bataille_f_rouge). Pas d'os anime. light 0.
    python3 tools/bataille/generate_bataille_trebuchet_construction.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

P = bf.P
NAME = "bataille_trebuchet_construction"
REQUIRED = ()
ZR = 0.95                       # rangees de poteaux a z = +-ZR
YL = 3.05                       # grande lisse (dessous) : echafaudage plus bas et plus aere (case 03)
PW = 0.11                       # demi-section des poteaux
POSTS = ((-2.13, 3.3), (-1.3, 3.3), (-0.37, 4.35), (0.47, 4.35), (1.31, 4.0), (2.25, 3.3))
BACK = (0, 2, 3, 5)              # poteaux de la rangee arriere (positions choisies : aucune fente vue de 3/4)


def frame(m, r):
    for nm, z in (("av", ZR), ("ar", -ZR)):
        m.box(r, "sabliere_" + nm, -2.55, 0.0, z - 0.15, 2.6, 0.24, z + 0.15, {"all": "beam", "+x": "end", "-x": "end"})
    for i, x in enumerate((-2.13, 0.47, 2.25)):
        m.box(r, "traverse_sol_%d" % i, x - 0.09, 0.0, -ZR - 0.18, x + 0.09, 0.2, ZR + 0.18,
              {"all": "beam_g", "+z": "end", "-z": "end"})
    for nm, z in (("av", ZR), ("ar", -ZR)):
        for i, (x, top) in enumerate(POSTS):
            if nm == "ar" and i not in BACK:
                continue
            m.box(r, "poteau_%s_%d" % (nm, i), x - PW, 0.22, z - PW, x + PW, top, z + PW,
                  {"all": "beam_v", "+y": "end"})
            if i in (0, 3, 5):
                m.box(r, "ligature_%s_%d" % (nm, i), x - 0.14, 1.85 + 0.07 * (i % 2), z - 0.14, x + 0.14,
                      1.98 + 0.07 * (i % 2), z + 0.14, "rope_h")
        # grande lisse et ferrures
        m.box(r, "lisse_" + nm, -2.5, YL, z - 0.07, 2.6, YL + 0.2, z + 0.07, {"all": "beam", "+x": "end", "-x": "end"})
        key = "+z" if z > 0 else "-z"
        for i, (x, top) in enumerate(POSTS):
            if nm == "ar" and i not in BACK:
                continue
            bf.plate(m, r, "ferrure_%s_%d" % (nm, i), (x, YL + 0.1, z + np.sign(z) * 0.12), key, (0.26, 0.3), 0.06)
        # lisse basse (arriere entiere, avant a gauche seulement)
        if nm == "ar":
            m.box(r, "lisse_basse_" + nm, -2.4, 0.9, z - 0.06, 2.5, 1.05, z + 0.06, {"all": "beam", "+x": "end", "-x": "end"})
        # cadre haut : traverse sur les grands poteaux
        m.box(r, "cadre_" + nm, -0.7, 4.09, z - 0.07, 0.8, 4.27, z + 0.07, {"all": "beam", "+x": "end", "-x": "end"})
        bf.plate(m, r, "ferrure_cadre_" + nm, (-0.37, 4.18, z + np.sign(z) * 0.12), key, (0.22, 0.24), 0.06)
        bf.plate(m, r, "ferrure_cadre2_" + nm, (0.47, 4.18, z + np.sign(z) * 0.12), key, (0.22, 0.24), 0.06)
        if nm == "av":
            m.box(r, "chapeau", 1.17, 3.98, z - 0.14, 1.45, 4.08, z + 0.14, "iron")
            m.box(r, "chapeau_pointe", 1.23, 4.06, z - 0.08, 1.39, 4.24, z + 0.08, {"all": "end", "+y": "end"})
    for i, x in enumerate((0.47,)):             # traverse du haut (le long de z)
        m.box(r, "faitiere_%d" % i, x - 0.09, 4.25, -ZR - 0.25, x + 0.09, 4.43, ZR + 0.25, {"all": "beam", "+z": "end", "-z": "end"})
    # echarpes (diagonales)
    dt = m.bone("detail_echarpes")             # echarpes et contrefiche : pieces fines (masquees au loin)
    bf.beam(m, dt, "echarpe_av", (-0.37, YL - 0.02, ZR + 0.17), (0.47, 0.26, ZR + 0.17), 0.2, 0.08, mat="beam_l")
    bf.beam(m, dt, "echarpe_ar", (1.31, YL - 0.02, -ZR - 0.17), (2.25, 0.26, -ZR - 0.17), 0.18, 0.08, mat="beam_l")
    bf.beam(m, dt, "contrefiche", (0.58, 4.07, ZR - 0.2), (1.2, 3.45, ZR - 0.2), 0.14, 0.12, mat="beam")


def ladder(m, r):
    """Echelle appuyee contre le poteau de gauche (montants dans le plan x-y, ecartes en z)."""
    a, b = np.array([-3.1, 0.0]), np.array([-2.33, 3.26])
    for k, z in enumerate((0.72, 1.24)):
        bf.beam(m, m.detail, "echelle_montant_%d" % k, (a[0], 0.02, z), (b[0], b[1], z), 0.12, 0.09, mat="beam_l", ground=True)
    d = (b - a) / np.linalg.norm(b - a)
    n = 7
    for i in range(n):
        t = 0.35 + i * 0.44
        p = a + d * t
        m.box(m.detail, "echelon_%d" % i, p[0] - 0.04, p[1] - 0.035, 0.62, p[0] + 0.04, p[1] + 0.035, 1.34, "beam",
              ground=False)


def site(m, r, rng):
    # etabli au drap de lin blanc
    bf.crate(m, r, "etabli", -1.0, -0.36, 0.0, 0.62, 1.25, 1.85, plank="crate")
    m.box(r, "drap", -1.03, 0.62, 1.2, -0.33, 0.67, 1.9, {"all": "linen", "-y": None}, ground=False)
    m.box(r, "drap_pan", -0.85, 0.36, 1.87, -0.5, 0.67, 1.92, "linen", ground=False)
    # tas de blocs de pierre
    for i, (x, z, s, h, y, yaw, mat) in enumerate(((1.31, 1.5, 0.5, 0.3, 0.0, 4, "block_g"), (1.72, 1.45, 0.3, 0.28, 0.0, -6, "block_moss"),
                                                    (1.31, 1.92, 0.44, 0.26, 0.0, 5, "block"), (1.31, 1.52, 0.3, 0.26, 0.26, -5, "block_g"),
                                                    (1.9, 1.85, 0.24, 0.22, 0.0, 7, "block_moss"))):
        bf.rbox(m, r if i < 3 else m.detail, "bloc_%d" % i, (x, y + h / 2, z), (s, h, s * 0.9), mat, bf.ry(yaw),
                ground=(y == 0.0))
    bf.spool(m, r, "bobine", (3.0, 0.505, 1.6), r=0.38, length=0.66, axis="x")
    for i, x in enumerate((2.72, 3.28)):
        for k, z in enumerate((1.28, 1.92)):
            m.box(r, "bobine_cale_%d%d" % (i, k), x - 0.07, 0.0, z - 0.07, x + 0.07, 0.18, z + 0.07, "beam_g")
    bf.lumber(m, m.detail, "reserve", (-1.15, -1.6), n=3, L=1.4, s=0.2, yaw=0.0, seed=33)
    for i, (x, z, s, k) in enumerate(((-2.8, 1.8, 0.32, "grass_a"), (-0.1, 1.7, 0.28, "grass_b"), (1.7, 1.25, 0.3, "grass_a"),
                                      (2.9, -0.6, 0.3, "grass_dry"), (-2.9, -0.8, 0.28, "grass_c"), (0.4, -1.4, 0.3, "grass_a"),
                                      (1.9, 1.9, 0.26, "grass_c"), (-1.9, 1.6, 0.28, "grass_b"))):
        bf.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    for i, (x, z) in enumerate(((-1.0, ZR), (1.0, -ZR), (2.0, ZR))):
        m.box(m.detail, "mousse_%d" % i, x - 0.2, 0.24 - P / 2, z - 0.1, x + 0.2, 0.24 + 1.5 * P, z + 0.1, "moss")
    for i, (x, z, s, yaw, mat) in enumerate(((0.1, 2.0, 0.12, 20, "block_g"), (1.6, 2.1, 0.1, -30, "block"),
                                              (-2.4, 2.0, 0.1, 40, "block_g"))):
        bf.rock(m, m.detail, "caillou_%d" % i, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw, mat=mat)


def build():
    m = bf.Model(NAME)
    r = m.root
    rng = random.Random(1403)
    frame(m, r)
    ladder(m, r)
    site(m, r, rng)
    bf.chain(m, m.bone("detail_chaine"), "chaine", bf.sag_points((1.75, YL - 0.01, ZR + 0.1), (1.8, 1.25, ZR + 0.12), 0.02, 4),
             link=0.16, w=0.09, t=0.04)
    for nm, z in (("av", ZR), ("ar", -ZR)):
        m.collide((-2.55, 0.0, z - 0.15, 2.6, YL + 0.22, z + 0.15))
    m.collide((-0.5, YL, -ZR - 0.15, 0.6, 4.43, ZR + 0.15))
    m.collide((-1.5, 0.0, 1.2, -0.3, 0.67, 1.9))
    m.collide((0.35, 0.0, 1.25, 1.4, 0.6, 2.0))
    return m


def main():
    return bf.finish(build(), light=0, required=REQUIRED, variants=bf.PLAIN, yaw=-14, pitch=14)


if __name__ == "__main__":
    main()
