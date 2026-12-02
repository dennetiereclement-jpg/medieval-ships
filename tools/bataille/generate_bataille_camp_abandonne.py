"""bataille_camp_abandonne (1.39.0, groupe A, 6 couleurs) : camp abandonne (case 03 de bataille.png).

Appentis de toile sur quatre perches : perche gauche inclinee, grande perche centrale en biais devant une perche
droite verticale, perche droite inclinee vers l'arriere, toutes ligaturees de corde au sommet ; faitiere en corde.
Toit de la couleur qui descend vers l'arriere, paroi du fond a gauche (couleur, dans l'ombre), deux pans affaisses
blanc sale devant a gauche (ondulent), pan de la couleur devant a droite et paroi blanc sale tachee de la couleur au
fond a droite (trouee, lanieres). Mobilier : table de campagne a gauche avec petite caisse et bougies allumees (flammes effilees en plans croises),
caisses au fond, lanterne allumee posee au sol devant la perche centrale, pile de caisses et tonneau a droite ;
terre battue, touffes d'herbe, cailloux.
~4.6 x 3.5 x 3.4 blocs. Os : wave_0..wave_4 (toiles pendantes), flicker_0 (vitre de la lanterne), flicker_1..3
(bougies), fx_flame_0 / fx_flame_1. Lumiere cuite : reflet chaud de la lanterne et des bougies. light 11.
Collisions : perches, table, caisses, tonneau (on entre sous l'appentis).
    python3 tools/bataille/generate_bataille_camp_abandonne.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_a as ba  # noqa: E402

P = ba.P
NAME = "bataille_camp_abandonne"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1")
LANTERN = (-0.12, 0.0, 1.02)
CANDLES = ((-1.6, 0.98, 0.24), (-1.36, 0.98, 0.47), (-1.08, 0.62, 0.55))
SOURCES = ({"p": (LANTERN[0], 0.25, LANTERN[2]), "r": 1.7, "k": 1.0},
           {"p": (-1.45, 1.15, 0.36), "r": 1.5, "k": 0.9})
ZB = -1.55          # pied du toit (arriere)


def build():
    m = ba.Model(NAME)
    r = m.root
    rng = random.Random(3)
    # --- perches : gauche, centrale en biais, droite verticale (derriere), droite inclinee ; ligatures
    poles = {}
    for nm, a, b, w in (("g", (-2.08, 0.0, 0.55), (-1.84, 2.62, 0.3), 0.17),
                        ("c", (0.62, 0.0, 0.92), (-0.28, 3.46, 0.16), 0.19),
                        ("v", (-0.02, 0.0, -0.32), (0.04, 3.12, -0.3), 0.16),
                        ("d", (2.2, 0.0, 0.62), (1.42, 3.2, -0.08), 0.18)):
        bx, fr, L = ba.rod(m, r, "perche_%s" % nm, a, b, w=w)
        poles[nm] = (fr, L, np.array(a), np.array(b))
    for nm, t in (("g", 0.9), ("c", 0.86), ("v", 0.9), ("d", 0.9)):
        fr, L, a, b = poles[nm]
        ba.lash(m, m.detail, "ligature_%s" % nm, fr, L, t, w=0.18)
    TG = ba.pole_point(poles["g"][0], poles["g"][1], 0.9)
    TC = ba.pole_point(poles["c"][0], poles["c"][1], 0.86)
    TD = ba.pole_point(poles["d"][0], poles["d"][1], 0.9)
    TC = (TC + ba.pole_point(poles["v"][0], poles["v"][1], 0.9)) / 2
    # faitiere de corde (devant)
    for k, (a, b) in enumerate(((TG, TC), (TC, TD))):
        ba.rope_line(m, m.detail, "faitiere_%d" % k, a + np.array([0, 0.05, 0.1]), b + np.array([0, 0.05, 0.1]),
                     th=P * 1.5, sag=0.06)
    # --- toit de la couleur : deux versants (faitiere -> sol arriere), exterieur et doublure sombre
    for k, (a, b) in enumerate(((TG, TC), (TC, TD))):
        a2, b2 = a + np.array([-0.05 if k == 0 else 0, 0.02, 0]), b + np.array([0.08 if k == 1 else 0, 0.02, 0])
        mid = (a2 + b2) / 2
        down = np.array([0, -(mid[1] - 0.95), ZB - mid[2]])
        Ln = float(np.linalg.norm(down))
        for j, (mat, off) in enumerate((("cut_tent_out", -0.025), ("cut_tent_in", 0.025))):
            ba.hang_cloth(m, r, "toit_%d_%d" % (k, j), a2, b2, Ln, mat, down=down, off=off, flip=bool(k))
    # --- paroi du fond a gauche (couleur, ombre) et paroi blanc sale tachee a droite
    w3 = m.bone("wave_3", pivot=(-1.0, 1.75, -1.0))
    m.plane_xy(w3, "paroi_g", -1.9, 0.3, -0.12, 1.78, -1.0, "cut_wall")
    w4 = m.bone("wave_4", pivot=(0.9, 2.1, -0.55))
    m.plane_xy(w4, "paroi_d", 0.12, 0.95, 1.7, 2.12, -0.55, "cut_sec_wall", flip=True)
    # --- pans affaisses blanc sale (devant gauche) et pan de la couleur (devant droite)
    for k, (fa, fb) in enumerate(((0.0, 0.5), (0.46, 1.0))):
        a = TG + (TC - TG) * fa + np.array([0, -0.02, 0.16])
        b = TG + (TC - TG) * fb + np.array([0, -0.02, 0.16 + 0.03 * k])
        bn = m.bone("wave_%d" % k, pivot=tuple((a + b) / 2))
        ba.hang_cloth(m, bn, "pan_blanc_%d" % k, a, b, 0.95 - 0.1 * k, "cut_sec_swag", flip=bool(k), wext=0.06)
    a, b = TC + np.array([0.05, -0.02, 0.14]), TD + np.array([-0.05, -0.02, 0.14])
    w2 = m.bone("wave_2", pivot=tuple((a + b) / 2))
    ba.hang_cloth(m, w2, "pan_couleur", a, b, 0.75, "cut_swag", sub=(0, 0, 1, 0.85))
    # --- table de campagne a gauche, petite caisse et bougies
    ba.table(m, r, "table", (-2.02, -0.02), (-0.62, 0.72), h=0.62)
    with m.prop("caisse_table"):
        ba.crate(m, r, "caisse_table", (-1.72, 0.62, 0.1), (-1.24, 0.98, 0.6), brace=None)
    for i, c in enumerate(CANDLES):
        ba.candle(m, r, "bougie_%d" % i, c, 1 + i, h=0.17 - 0.03 * i)
    m.fx("fx_flame_1", (-1.48, 1.3, 0.34))
    with m.prop("bol"):
        m.box(r, "bol", -0.98, 0.62, 0.12, -0.78, 0.7, 0.32, {"all": "planks", "+y": "end"})
    with m.prop("parchemin"):
        m.box(r, "parchemin", -0.98, 0.62, 0.48, -0.72, 0.635, 0.66, "paper", rot=ba.rot(y=18))
    # caisses au fond (dans l'ombre)
    ba.crate(m, r, "caisse_fond_g", (-1.66, 0.0, -0.95), (-1.04, 0.62, -0.38), brace="x")
    ba.crate(m, r, "caisse_fond_g2", (-1.58, 0.62, -0.88), (-1.12, 1.0, -0.45), brace=None)
    ba.crate(m, r, "caisse_fond_c", (0.25, 0.0, -1.2), (0.85, 0.5, -0.7), brace=None)
    # --- lanterne posee au sol devant
    ba.lantern(m, r, "lanterne", LANTERN, 0, scale=1.55)
    # --- a droite : pile de caisses, tonneau
    ba.crate(m, r, "caisse_d0", (0.8, 0.0, -0.3), (1.55, 0.6, 0.38), brace="x")
    ba.crate(m, r, "caisse_d1", (1.55, 0.0, -0.36), (2.05, 0.52, 0.2), brace=None)
    ba.crate(m, r, "caisse_d2", (0.95, 0.6, -0.22), (1.5, 1.05, 0.28), brace=None)
    m.box(r, "caisse_d0_cercle", 0.8 + 2 * P, 0.36, 0.38 - P * 0.5, 1.55 - 2 * P, 0.42, 0.38 + P, "iron")
    ba.barrel(m, r, "tonneau", (2.0, 0.0, 0.62), r=0.24, h=0.62)
    with m.prop("seau"):
        m.box(r, "seau", 0.55, 0.0, 0.5, 0.75, 0.2, 0.7, {"all": "planks_v", "+y": "end"})
    # --- sol : terre battue, herbe, cailloux, planche tombee
    ba.patch(m, r, "sol_terre", (0.0, 0.2), 3.9, 2.8, y=0.02, mat="cut_patch_dirt")
    ba.patch(m, r, "sol_herbe_g", (-2.0, 1.05), 1.0, 0.8, y=0.045)
    ba.patch(m, r, "sol_herbe_d", (2.0, 1.1), 1.0, 0.75, y=0.05, flip=True)
    ba.scatter_grass(m, r, "herbe", ((-2.25, 0.95), (-1.95, 1.3), (2.3, 1.05), (1.75, 1.32), (2.4, 0.25), (-2.3, -0.3),
                                     (0.95, 1.35), (-0.9, 1.3)), rng)
    for i, (x, z) in enumerate(((-0.32, 1.45), (0.35, 1.38), (1.3, 1.25), (-1.45, 1.25))):
        ba.rock(m, r, "caillou_%d" % i, (x, z), (0.13, 0.07, 0.11), rng)
    with m.prop("planche_sol"):
        m.box(r, "planche_sol", 0.1, 0.0, 1.2, 0.75, 0.05, 1.32, {"all": "planks", "+x": "end", "-x": "end"},
              rot=ba.rot(y=-14))
    # --- collisions
    for nm in ("g", "c", "v", "d"):
        fr, L, a, b = poles[nm]
        m.collide((min(a[0], b[0]) - 0.1, 0.0, min(a[2], b[2]) - 0.1, max(a[0], b[0]) + 0.1, b[1], max(a[2], b[2]) + 0.1)
                  if nm == "v" else (a[0] - 0.12, 0.0, a[2] - 0.12, a[0] + 0.12, 1.5, a[2] + 0.12))
    m.collide((-2.02, 0.0, -0.02, -0.62, 0.62, 0.72))
    m.collide((-1.66, 0.0, -0.95, -1.04, 1.0, -0.38))
    m.collide((0.8, 0.0, -0.36, 2.05, 0.6, 0.38))
    m.collide((0.95, 0.6, -0.22, 1.5, 1.05, 0.28))
    m.collide((1.76, 0.0, 0.38, 2.24, 0.62, 0.86))
    return m


def main():
    return ba.finish(build(), light=11, required=REQUIRED, sources=SOURCES, yaw=-8, pitch=18, zoom=0.6)


if __name__ == "__main__":
    main()
