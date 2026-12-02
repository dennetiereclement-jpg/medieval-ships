"""bataille_tente_dechiree (1.39.0, groupe A, 6 couleurs) : tente de campagne dechiree (case 04 de bataille.png).

Grande tente a faitiere : perche centrale haute ligaturee devant, perche de fond, faitiere ; versants de la couleur
(exterieur et doublure sombre) qui s'AFFAISSENT entre la faitiere et les avant-toits (trois pans par versant, de plus
en plus plats), avant-toits portes a gauche par une perche inclinee et a droite par deux perches inclinees ; bord
avant dechire en lanieres marquees de croix (rouges, blanches sur « rouge ») qui pend en COURBE sous chaque versant
(trois pans a angles differents) ; paroi gauche et fond triangulaire sombres dedans, de la couleur dehors ; bande
pendante a croix entre les deux perches de droite. Feu de camp ALLUME au centre devant (cercle de pierres, buches,
braises, flamme a trois langues et deux langues isolees), caisses et tonneaux sous la tente a gauche et a droite,
chiffon a croix au sol, terre battue, cailloux, herbes.
~5 x 3.3 x 4 blocs. Os : wave_0 / wave_1 (bords avant), wavez_2 (paroi gauche), wave_3 (bande de droite), flicker_0
(flamme principale), flicker_1 / flicker_2 (langues isolees), pulse_0 (braises), fx_ember_0, fx_smoke_0. Lumiere
cuite : reflet du feu. light 13.
Collisions : perches, caisses, tonneaux (on entre sous la tente).
    python3 tools/bataille/generate_bataille_tente_dechiree.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_a as ba  # noqa: E402

P = ba.P
NAME = "bataille_tente_dechiree"
REQUIRED = ("wave_0", "wave_1", "wavez_2", "wave_3", "flicker_0", "flicker_1", "flicker_2", "pulse_0", "fx_ember_0",
            "fx_smoke_0")
FIRE = (-0.3, 1.05)
SOURCES = ({"p": (FIRE[0], 0.4, FIRE[1]), "r": 2.4, "k": 1.25},)
ZF, ZB = 0.42, -1.62           # avant / arriere de la toile
RIDGE_Y = 3.0
XL, YL = -2.18, 2.02           # avant-toit gauche
XR, YR = 1.8, 2.36             # avant-toit droit
SAG = 0.26                     # affaissement de la toile au milieu de chaque versant


def build():
    m = ba.Model(NAME)
    r = m.root
    rng = random.Random(4)
    # --- perches
    poles = {}
    for nm, a, b, w in (("c", (0.08, 0.0, 0.32), (0.06, 3.3, 0.3), 0.2),
                        ("f", (0.07, 0.0, ZB), (0.07, RIDGE_Y - 0.06, ZB), 0.16),
                        ("g", (-2.48, 0.0, 0.6), (XL, YL + 0.12, ZF + 0.02), 0.17),
                        ("gf", (-2.36, 0.0, ZB), (XL + 0.04, YL - 0.02, ZB + 0.04), 0.15),
                        ("d1", (1.5, 0.0, 0.82), (XR - 0.02, YR + 0.1, ZF + 0.12), 0.17),
                        ("d2", (2.48, 0.0, 0.58), (2.32, 2.5, ZF + 0.06), 0.17),
                        ("df", (2.0, 0.0, ZB), (XR + 0.04, YR - 0.02, ZB + 0.04), 0.15)):
        poles[nm] = ba.rod(m, r, "perche_%s" % nm, a, b, w=w)
    for nm, t in (("c", 0.9), ("g", 0.88), ("d1", 0.9), ("d2", 0.9)):
        bx, fr, L = poles[nm]
        ba.lash(m, m.detail, "ligature_%s" % nm, fr, L, t, w=0.19)
    # faitiere et filieres d'avant-toit
    ba.rod(m, r, "faitiere", (0.07, RIDGE_Y, ZF + 0.02), (0.07, RIDGE_Y - 0.03, ZB), w=0.12, mat="beam_h")
    ba.rope_line(m, m.detail, "filiere_g", (XL, YL, ZF), (XL + 0.04, YL - 0.02, ZB + 0.04), th=P * 1.5, sag=0.05)
    ba.rope_line(m, m.detail, "filiere_d", (XR, YR, ZF + 0.08), (XR + 0.04, YR - 0.02, ZB + 0.04), th=P * 1.5, sag=0.05)
    # --- versants affaisses (exterieur clair + doublure sombre) : trois pans par versant, de la faitiere a l'avant-toit
    top = np.array([0.07, RIDGE_Y + 0.07, 0.0])
    profiles = []
    for k, (xe, ye) in enumerate(((XL - 0.12, YL - 0.05), (XR + 0.12, YR - 0.05))):
        prof = ba.sag_points(top, (xe, ye, 0.0), SAG, 3)
        profiles.append(prof)
        segl = [float(np.linalg.norm(prof[i + 1] - prof[i])) for i in range(3)]
        for i in range(3):
            p0, p1 = prof[i], prof[i + 1]
            v0, v1 = sum(segl[:i]) / sum(segl), sum(segl[:i + 1]) / sum(segl)
            a, b = np.array([p0[0], p0[1], ZF + 0.06]), np.array([p0[0], p0[1], ZB - 0.04])
            down = p1 - p0
            Ln = float(np.linalg.norm(down)) + (0.02 if i < 2 else 0.0)
            for j, (mat, off) in enumerate((("cut_tent_out", 0.025), ("cut_tent_in", -0.025))):
                ba.hang_cloth(m, r, "versant_%d_%d_%d" % (k, i, j), a if k else b, b if k else a, Ln, mat, down=down,
                              off=off, flip=bool(k), sub=(0, v0, 1, v1))
    # --- bords avant dechires marques de croix, en courbe sous chaque versant
    w0 = m.bone("wave_0", pivot=((XL + 0.07) / 2, (YL + RIDGE_Y) / 2, ZF + 0.1))
    pts = [p + np.array([0.0, -0.03, ZF + 0.09]) for p in profiles[0][::-1]]
    pts[0] += np.array([-0.03, 0.0, 0.0])
    ba.swag(m, w0, "bord_g", pts, 0.78, "cut_marks", lens=(0.66, 0.8, 0.7))
    w1 = m.bone("wave_1", pivot=((XR + 0.07) / 2, (YR + RIDGE_Y) / 2, ZF + 0.12))
    pts = [p + np.array([0.0, -0.03, ZF + 0.13]) for p in profiles[1]]
    pts[-1] += np.array([0.03, 0.0, 0.0])
    ba.swag(m, w1, "bord_d", pts, 0.74, "cut_marks", lens=(0.68, 0.78, 0.62), mirror=True)
    # --- paroi gauche dans l'ombre, fond triangulaire
    w2 = m.bone("wavez_2", pivot=(XL + 0.06, YL - 0.05, (ZF + ZB) / 2))
    m.plane_zy(w2, "paroi_g", ZB + 0.05, 0.05, ZF - 0.02, YL - 0.05, XL + 0.08, "cut_wall")
    m.plane_zy(w2, "paroi_g_ext", ZB + 0.05, 0.05, ZF - 0.02, YL - 0.05, XL + 0.05, "cut_wall_out")
    m.plane_xy(r, "fond", -2.05, 0.03, 2.2, RIDGE_Y - 0.04, ZB + 0.14, "cut_tent_back")
    m.plane_xy(r, "fond_ext", -2.05, 0.03, 2.2, RIDGE_Y - 0.04, ZB + 0.11, "cut_tent_back_out")
    # --- bande pendante a croix entre les perches de droite
    w3 = m.bone("wave_3", pivot=(2.06, 2.38, ZF + 0.16))
    m.plane_xy(w3, "bande_d", 1.84, 0.95, 2.3, 2.38, ZF + 0.16, "cut_banner_marks")
    ba.rope_line(m, m.detail, "corde_bande", (XR, YR + 0.02, ZF + 0.14), (2.33, 2.42, ZF + 0.12), th=P * 1.4, n=1)
    # --- feu de camp allume
    ba.campfire(m, r, "feu", FIRE, 0, 0, rng, r=0.56)
    ba.patch(m, r, "sol_cendres", FIRE, 1.4, 1.15, y=0.04, mat="cut_patch_ash")
    # --- caisses et tonneaux sous la tente
    ba.crate(m, r, "caisse_g0", (-1.95, 0.0, -0.75), (-1.25, 0.56, -0.15), brace="x")
    ba.crate(m, r, "caisse_g1", (-1.86, 0.56, -0.68), (-1.36, 0.95, -0.25), brace=None)
    ba.barrel(m, r, "tonneau_g", (-1.0, 0.0, -1.05), r=0.26, h=0.7)
    with m.prop("caisse_g2"):
        ba.crate(m, r, "caisse_g2", (-1.85, 0.0, 0.25), (-1.4, 0.4, 0.67), brace=None)
    ba.crate(m, r, "caisse_d0", (1.0, 0.0, -0.45), (1.65, 0.56, 0.15), brace="x")
    with m.prop("caisse_d1"):
        ba.crate(m, r, "caisse_d1", (1.1, 0.56, -0.38), (1.55, 0.92, 0.05), brace=None)
    ba.barrel(m, r, "tonneau_d", (1.95, 0.0, -0.55), r=0.25, h=0.66)
    with m.prop("caisse_d2"):
        ba.crate(m, r, "caisse_d2", (0.95, 0.0, -1.38), (1.6, 0.5, -0.88), brace=None)
    # --- sol : terre battue, chiffon a croix, cailloux, herbes
    ba.patch(m, r, "sol_terre", (0.0, 0.1), 4.2, 3.4, y=0.02, mat="cut_patch_dirt")
    ba.patch(m, r, "sol_herbe_g", (-2.2, 1.0), 1.1, 1.0, y=0.05)
    ba.patch(m, r, "sol_herbe_d", (2.1, 1.05), 1.2, 0.95, y=0.055, flip=True)
    m.plane_xz(r, "chiffon", 1.05, 1.15, 1.45, 1.55, 0.065, "cut_banner_marks", sub=(0, 0.15, 1, 0.65))
    ba.scatter_grass(m, r, "herbe", ((-2.5, 0.9), (-2.25, 1.35), (-2.55, -0.4), (2.5, 1.0), (2.2, 1.4), (2.55, 0.1),
                                     (1.65, 1.5), (-1.3, 1.5), (0.9, 1.6), (-2.4, -1.3)), rng)
    for i, (x, z) in enumerate(((0.55, 1.55), (-0.95, 1.6), (0.15, 1.75), (1.35, 0.85), (-1.6, 1.1))):
        ba.rock(m, r, "caillou_%d" % i, (x, z), (0.13 + 0.02 * (i % 2), 0.07, 0.11), rng)
    # --- collisions
    for nm in ("c", "f", "g", "gf", "d1", "d2", "df"):
        bx, fr, L = poles[nm]
        p0 = ba.pole_point(fr, L, 0.0)
        m.collide((p0[0] - 0.12, 0.0, p0[2] - 0.12, p0[0] + 0.12, 2.0, p0[2] + 0.12))
    m.collide((-1.95, 0.0, -0.75, -1.25, 0.95, -0.15))
    m.collide((-1.85, 0.0, 0.25, -1.4, 0.4, 0.67))
    m.collide((-1.26, 0.0, -1.31, -0.74, 0.7, -0.79))
    m.collide((1.0, 0.0, -0.45, 1.65, 0.92, 0.15))
    m.collide((1.7, 0.0, -0.8, 2.2, 0.66, -0.3))
    m.collide((0.95, 0.0, -1.38, 1.6, 0.5, -0.88))
    return m


def main():
    return ba.finish(build(), light=13, required=REQUIRED, sources=SOURCES, yaw=-6, pitch=18, zoom=0.6,
                     main_variant="blanc")


if __name__ == "__main__":
    main()
