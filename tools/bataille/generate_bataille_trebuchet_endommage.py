"""bataille_trebuchet_endommage (1.40.0, groupe F) : trebuchet endommage (case 02 de siege.png).

Les deux CHEVALETS du trebuchet (de chaque cote, deux grandes jambes inclinees qui se rejoignent au sommet, bagues
et ferrures de fer a croix laiton, traverse basse dont une est cassee et pend) tiennent encore l'axe ; le long BRAS
est retombe en travers : son petit bout depasse au-dessus du sommet, son grand bout ECLATE (echardes) repose au sol
a droite. Dessous, un TAS DE POUTRES effondrees (longerons du chassis, traverses, jambes brisees aux bouts eclates,
ferrures, poutres enchevetrees et blocs courts empiles), une CORDE qui pend du sommet et une CHAINE qui pend du bras ; un grand BOULET de pierre moussu
(batlib_f.stone_ball) au pied du tas ; a gauche une caisse couverte d'un drap rouge ; eclats de pierre blancs et
gris, copeaux rouges, mousse, touffes d'herbe. ~6.5 x 4.6 x 3 blocs (le cote large face au joueur).
Sans variante (atlas bataille_f_rouge). Pas d'os anime. light 0.
    python3 tools/bataille/generate_bataille_trebuchet_endommage.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

P = bf.P
NAME = "bataille_trebuchet_endommage"
REQUIRED = ()
ZF = 0.8                        # chevalets a z = +-ZF
APEX = np.array([-0.45, 4.25])  # sommet (x, y)


def trestles(m, r):
    for side, z in (("av", ZF), ("ar", -ZF)):
        if z > 0:
            lg = bf.beam(m, r, "jambe_g_" + side, (-1.55, 0.036, z), (APEX[0] - 0.08, APEX[1] + 0.32, z), 0.32, 0.26,
                         mat="beam", ground=True)
        else:                   # jambe arriere gauche BRISEE (moignon au bout eclate)
            lg = bf.beam(m, r, "jambe_g_" + side, (-1.55, 0.036, z), (-1.08, 2.35, z), 0.32, 0.26, mat="beam", ground=True,
                         split_b=True, overlap=True, seed=12)
        if z > 0:
            ld = bf.beam(m, r, "jambe_d_" + side, (0.2, 0.018, z), (APEX[0] + 0.12, APEX[1] + 0.28, z), 0.3, 0.22,
                         mat="beam", ground=True)
        else:                   # jambe arriere droite BRISEE elle aussi : le chevalet arriere s'est effondre
            ld = bf.beam(m, r, "jambe_d_" + side, (0.2, 0.018, z), (0.04, 1.9, z), 0.3, 0.22, mat="beam", ground=True,
                         split_b=True, overlap=True, seed=13)
        for i, (leg, f) in enumerate(((lg, 0.3), (lg, 0.62), (ld, 0.28), (ld, 0.64))):
            bf.band(m, m.detail, "bague_%s_%d" % (side, i), leg, leg["L"] * f, 0.09, 0.5 * P, "iron" if i % 2 == 0 else "rope_h")
        key = "+z" if z > 0 else "-z"
        if z > 0:
            bf.plate(m, r, "ferrure_sommet_" + side, (APEX[0], APEX[1] - 0.05, z + 0.16), key, (0.5, 0.6), 0.1)
        if z > 0:
            bf.beam(m, r, "entretoise_" + side, (-0.95, 3.6, z + 0.17), (-0.02, 3.6, z + 0.17), 0.2, 0.12, mat="beam")
        if z > 0:
            bf.plate(m, r, "ferrure_pied_g_" + side, (-1.42, 0.62, z + 0.135), key, (0.3, 0.26), 0.05, cross=False, R=lg["R"])
    # traverse basse : intacte a l'avant, cassee (bout eclate qui pend) a l'arriere
    bf.beam(m, r, "traverse_av", (-1.45, 1.55, ZF + 0.17), (0.22, 1.55, ZF + 0.17), 0.2, 0.12, mat="beam")
    # axe au sommet (le long de z), clavettes
    m.box(r, "axe", APEX[0] - 0.1, APEX[1] - 0.1, -0.42, APEX[0] + 0.1, APEX[1] + 0.1, ZF + 0.32, "iron", ground=False)
    for s in (1,):
        m.box(r, "axe_clavette_%d" % (s > 0), APEX[0] - 0.15, APEX[1] - 0.03, s * (ZF + 0.27) - 0.03, APEX[0] + 0.15,
              APEX[1] + 0.03, s * (ZF + 0.27) + 0.03, "iron", ground=False)


def arm(m, r):
    a, b = np.array([-1.15, 4.82, 0.0]), np.array([3.25, 0.32, 0.1])
    bm = bf.beam(m, r, "bras", a, b, 0.4, 0.34, mat="beam_l", split_b=True, tip=0.24, seed=9, overlap=True, roll=9.0)
    for i, s in enumerate((0.15, 1.15, 1.85, 3.0, 4.3)):
        bf.band(m, m.detail, "bras_bague_%d" % i, bm, s, 0.1, 0.5 * P, "iron")
    for s in (-1, 1):
        bf.rbox(m, r, "bras_flasque_%d" % (s > 0), a + bm["R"] @ np.array([0.72, 0, 0]) + np.array([0, 0, s * 0.215]),
                (0.56, 0.48, 0.05), {"all": "iron", "+z": "plate_x", "-z": "plate_x"}, bm["R"])
    return bm


def heap(m, r):
    """Tas de poutres effondrees (chassis et jambes brisees), quelques ferrures."""
    specs = (((-2.05, 0.155, 0.72), (0.35, 0.155, 0.85), 0.24, False, True, "beam"),
             ((-1.95, 0.12, -0.78), (0.15, 0.12, -0.7), 0.24, True, False, "beam"),
             ((-1.25, 0.405, -1.05), (-1.15, 0.405, 1.15), 0.2, False, True, "beam_g"),
             ((0.35, 0.145, -0.68), (2.55, 0.145, -0.4), 0.22, False, True, "beam"),
             ((0.8, 0.15, 0.55), (1.85, 0.15, 0.92), 0.22, True, False, "beam"),
             ((1.35, 1.05, 0.45), (2.95, 0.17, 0.75), 0.2, True, True, "beam"),
             ((0.0, 0.11, 1.45), (1.3, 0.11, 1.6), 0.2, False, True, "beam_g"))
    out = []
    for i, (a, b, w, sa, sb, mat) in enumerate(specs):
        bm = bf.beam(m, r, "debris_%d" % i, a, b, w, w * 0.9, mat=mat, split_a=sa, split_b=sb, seed=20 + i,
                     ground=min(a[1], b[1]) < w * 0.6, overlap=True)
        out.append(bm)
    for i, (k, f) in enumerate(((3, 0.5), (4, 0.4), (0, 0.6))):
        bm = out[k]
        bf.band(m, m.detail, "debris_ferrure_%d" % i, bm, bm["L"] * f, 0.1, 0.5 * P, "iron")
    # tas plus fourni (case 02) : poutres brisees enchevetrees et blocs courts empiles au pied du chevalet
    # (os detail_tas : pieces secondaires, masquees au loin comme les autres details)
    dt = m.bone("detail_tas")
    more = (((0.05, 0.16, -0.3), (2.15, 0.78, 0.12), 0.22, False, True),
            ((0.65, 0.88, -0.62), (2.55, 0.16, -0.18), 0.2, True, False),
            ((1.15, 0.16, 0.92), (2.35, 0.98, 0.55), 0.2, False, True),
            ((-0.3, 0.62, 0.42), (1.45, 0.16, 0.78), 0.22, True, False),
            ((1.85, 0.16, -0.92), (3.0, 0.72, -0.62), 0.18, False, True),
            ((0.45, 1.32, 0.05), (1.95, 0.42, -0.12), 0.2, True, True),
            ((-0.85, 0.16, -0.42), (0.35, 0.48, -0.08), 0.2, False, True),
            ((2.25, 0.52, 0.02), (3.15, 1.12, -0.3), 0.16, True, True),
            ((0.9, 1.6, -0.05), (1.7, 0.75, -0.12), 0.16, True, True))
    for i, (a, b, w, sa, sb) in enumerate(more):
        bm = bf.beam(m, dt, "tas_%d" % i, a, b, w, w * 0.9, mat=("beam", "beam_l", "beam_g")[i % 3], split_a=sa,
                     split_b=sb, seed=60 + i, overlap=True)
        if i in (0, 2, 5):
            bf.band(m, dt, "tas_ferrure_%d" % i, bm, bm["L"] * 0.45, 0.1, 0.5 * P, "iron")
    for i, (x, z, sx, sy, sz, yaw, y) in enumerate(((-0.75, 1.05, 0.34, 0.22, 0.3, 12, 0.0), (-0.42, 1.12, 0.3, 0.2, 0.28, -18, 0.0),
                                                     (-0.6, 1.08, 0.3, 0.2, 0.26, 30, 0.18), (0.05, 1.0, 0.32, 0.22, 0.3, 8, 0.0),
                                                     (-1.05, 0.98, 0.28, 0.2, 0.26, -35, 0.0), (0.42, 1.18, 0.26, 0.18, 0.24, 40, 0.0))):
        bf.rbox(m, dt, "bloc_%d" % i, (x, y + sy / 2, z), (sx, sy, sz), {"all": "beam", "+x": "end", "-x": "end"},
                bf.ry(yaw), ground=(y == 0.0))
    return out


def build():
    m = bf.Model(NAME)
    r = m.root
    rng = random.Random(1402)
    trestles(m, r)
    bm = arm(m, r)
    heap(m, r)
    # corde qui pend du sommet, chaine qui pend du bras
    bf.rope_line(m, m.bone("detail_corde"), "corde", (APEX[0] + 0.05, APEX[1] - 0.15, 0.32), (0.25, 1.15, 0.45), sag=0.25,
                 n=6)
    p0 = bm["a"] + bm["R"] @ np.array([2.75, -0.2, 0.0])
    bf.chain(m, m.bone("detail_chaine"), "chaine", bf.sag_points(p0, (p0[0] + 0.25, 1.05, 0.05), 0.08, 5), link=0.16, w=0.09,
             t=0.04)
    # boulet de pierre moussu au pied du tas
    bf.stone_ball(m, r, "boulet", (3.05, 0.48, 1.7), 0.95, mats=("ball_moss", "ball", "ball_d"), R=bf.ry(12.0), ground=True)
    # caisse au drap rouge (a gauche)
    bf.crate(m, r, "caisse", -3.0, -2.15, 0.0, 0.6, -0.1, 0.62, plank="crate")
    m.box(r, "drap", -3.06, 0.6, -0.16, -2.09, 0.66, 0.68, {"all": "cloth_s", "-y": None}, ground=False)
    m.box(r, "drap_pan", -3.08, 0.32, 0.65, -2.4, 0.66, 0.7, {"all": "cloth_s"}, ground=False)
    # eclats de pierre blancs / gris, copeaux rouges, gravats
    for i, (x, z, s, yaw, mat) in enumerate(((-1.7, 1.25, 0.13, 20, "block_g"), (-0.8, 1.55, 0.11, -30, "bone"),
                                              (0.6, 1.5, 0.12, 40, "block_g"), (1.45, 1.45, 0.1, 15, "bone"),
                                              (3.45, 0.55, 0.12, -20, "block_g"), (3.3, 0.85, 0.1, 30, "bone"),
                                              (-2.5, 1.0, 0.1, 45, "red_wood"), (1.0, 1.75, 0.08, 10, "red_wood"),
                                              (2.6, -1.35, 0.12, 25, "block"), (-0.2, -1.3, 0.11, -15, "block_g"),
                                              (3.5, 0.2, 0.13, 5, "block_moss"), (-3.3, 0.9, 0.11, 33, "bone"))):
        bf.rock(m, m.detail if i > 5 else r, "eclat_%d" % i, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw, mat=mat)
    bf.debris(m, "gravats", 1.2, 1.15, 2.0, 0.35, n=10, seed=52, mats=("stone", "soil", "stone"), hmax=1.75)
    for i, (x, z, s, k) in enumerate(((-2.6, -0.6, 0.32, "grass_a"), (-1.9, 1.5, 0.28, "grass_b"), (3.3, -0.5, 0.3, "grass_a"),
                                      (0.1, -1.3, 0.28, "grass_dry"), (2.9, 1.5, 0.26, "grass_c"), (-0.6, 1.7, 0.24, "grass_c"),
                                      (1.2, -1.45, 0.3, "grass_a"))):
        bf.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    m.collide((-1.7, 0.0, -ZF - 0.2, 0.35, 4.4, ZF + 0.2))
    m.collide((0.35, 0.0, -1.2, 3.3, 1.3, 1.45))
    m.collide((0.35, 1.3, -0.25, 1.6, 3.3, 0.25))
    m.collide((-3.05, 0.0, -0.15, -2.1, 0.66, 0.7))
    return m


def main():
    return bf.finish(build(), light=0, required=REQUIRED, variants=bf.PLAIN, yaw=-14, pitch=16)


if __name__ == "__main__":
    main()
