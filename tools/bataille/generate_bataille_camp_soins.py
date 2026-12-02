"""bataille_camp_soins (1.39.0, groupe A, 6 couleurs) : camp de soins detruit (case 05 de bataille.png).

Grande tente-pavillon : perche centrale avant haute (ligaturee), perches d'angle inclinees, deux perches de faite
qui crevent la toile a gauche et a droite en POINTES (toile en triangle devant et derriere chaque perche ; la croix de
soins sur la pointe de droite) ; faitiere ; versants de la couleur (le droit porte la grande croix de soins : rouge,
blanche sur « rouge »), doublure sombre, bords avant effiloches en lanieres qui pendent ; banniere a croix qui pend de
l'avant-toit gauche ; parois laterales et fond sombres dedans, de la couleur dehors. Mobilier : tonneau cercle de fer a
gauche sous une lanterne SUSPENDUE a une potence (balancement), lit de camp au fond (matelas, couverture, oreiller),
armoire de caisses au fond a gauche, caisse-armoire a droite portant une lanterne allumee, caisse basse de
bandages devant a droite, bloc de pierre devant a gauche ; terre battue, herbes, cailloux.
~5.2 x 3.6 x 3.9 blocs. Os : wave_0 / wave_1 (bords avant), wave_2 (banniere), wavez_3 / wavez_4 (parois laterales),
sway_0 (lanterne suspendue) + flicker_0 (sa vitre), flicker_1 (lanterne posee), fx_flame_0 / fx_flame_1.
Lumiere cuite : reflet des deux lanternes. light 11.
Collisions : perches, tonneau, caisses, lit, bloc de pierre (on entre sous la tente).
    python3 tools/bataille/generate_bataille_camp_soins.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_a as ba  # noqa: E402

P = ba.P
NAME = "bataille_camp_soins"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wavez_3", "wavez_4", "sway_0", "flicker_0", "flicker_1", "fx_flame_0",
            "fx_flame_1")
ZF, ZB = 0.95, -1.55
RIDGE_Y = 3.22
XL, YL = -2.22, 2.28
XR, YR = 2.5, 2.34
HOOK = (-1.72, 1.98, 0.86)
LAMP = (2.1, 0.96, 0.02)
SOURCES = ({"p": (HOOK[0], 1.3, HOOK[2]), "r": 1.8, "k": 1.0}, {"p": (LAMP[0], LAMP[1] + 0.3, LAMP[2]), "r": 1.8, "k": 1.0})


def build():
    m = ba.Model(NAME)
    r = m.root
    rng = random.Random(5)
    # --- perches
    poles = {}
    for nm, a, b, w in (("c", (0.0, 0.0, ZF + 0.08), (0.0, 3.58, ZF + 0.06), 0.21),
                        ("cf", (-0.1, 0.0, ZB + 0.02), (0.0, RIDGE_Y - 0.06, ZB + 0.02), 0.13),
                        ("g", (-2.36, 0.0, ZF + 0.02), (XL, YL + 0.12, ZF - 0.02), 0.17),
                        ("gf", (-2.34, 0.0, ZB), (XL + 0.02, YL - 0.02, ZB + 0.02), 0.15),
                        ("d", (2.66, 0.0, ZF), (XR, YR + 0.12, ZF - 0.04), 0.17),
                        ("df", (2.62, 0.0, ZB), (XR + 0.02, YR - 0.02, ZB + 0.02), 0.15),
                        ("pg", (-1.05, 0.0, -0.55), (-1.05, 3.42, -0.55), 0.17),
                        ("pd", (1.55, 0.0, -0.42), (1.55, 3.8, -0.42), 0.18)):
        poles[nm] = ba.rod(m, r, "perche_%s" % nm, a, b, w=w)
    for nm, t in (("c", 0.9), ("g", 0.86), ("d", 0.86), ("pg", 0.955), ("pd", 0.96)):
        bx, fr, L = poles[nm]
        ba.lash(m, m.detail, "ligature_%s" % nm, fr, L, t, w=0.2)
    ba.rod(m, r, "faitiere", (0.0, RIDGE_Y, ZF + 0.04), (0.0, RIDGE_Y - 0.04, ZB), w=0.12, mat="beam_h")
    ba.rope_line(m, m.detail, "filiere_g", (XL, YL, ZF - 0.02), (XL + 0.02, YL - 0.02, ZB + 0.02), th=P * 1.5, sag=0.05)
    ba.rope_line(m, m.detail, "filiere_d", (XR, YR, ZF - 0.04), (XR + 0.02, YR - 0.02, ZB + 0.02), th=P * 1.5, sag=0.05)
    # --- versants : gauche uni, droit a la grande croix ; doublure sombre
    top = np.array([0.0, RIDGE_Y + 0.07, 0.0])
    for k, (xe, ye, mat_out) in enumerate(((XL - 0.14, YL - 0.06, "cut_tent_out"), (XR + 0.14, YR - 0.06, "cut_cross_roof"))):
        a, b = np.array([0.0, top[1], ZF + 0.1]), np.array([0.0, top[1], ZB - 0.05])
        down = np.array([xe, ye - top[1], 0.0])
        Ln = float(np.linalg.norm(down))
        for j, (mat, off) in enumerate(((mat_out, 0.025), ("cut_tent_in", -0.025))):
            ba.hang_cloth(m, r, "versant_%d_%d" % (k, j), a if k else b, b if k else a, Ln, mat, down=down, off=off,
                          flip=bool(k) and j == 1)
    # --- pointes de toile percees par les perches de faite : triangle devant (jusqu'a l'avant-toit) et derriere
    #     (jusqu'au versant) ; la croix de soins sur la pointe de droite
    ytop_roof = RIDGE_Y + 0.07
    for k, (x, ytop, z, w, mat) in enumerate(((-1.05, 3.42, -0.55, 1.3, "cut_peak"),
                                             (1.55, 3.8, -0.42, 1.6, "cut_cross_peak"))):
        apex = np.array([x, ytop - 0.2, z + 0.07])
        a, b = apex - np.array([w / 2, 0, 0]), apex + np.array([w / 2, 0, 0])
        xe, ye = (XL - 0.14, YL - 0.06) if x < 0 else (XR + 0.14, YR - 0.06)
        yroof = ytop_roof + (x / xe) * (ye - ytop_roof)
        for j, (tgt_y, tgt_z, mm) in enumerate(((yroof + 0.07, ZF - 0.05, mat), (yroof + 0.07, ZB + 0.2, "cut_peak"))):
            down = np.array([0.0, tgt_y - apex[1], tgt_z - apex[2]])
            ba.hang_cloth(m, r, "pointe_%d_%d" % (k, j), a, b, float(np.linalg.norm(down)), mm, down=down,
                          flip=bool(j))
    # --- bords avant effiloches
    w0 = m.bone("wave_0", pivot=(XL / 2, (YL + RIDGE_Y) / 2, ZF + 0.14))
    ba.hang_cloth(m, w0, "bord_g", (XL - 0.16, YL - 0.05, ZF + 0.14), (0.02, RIDGE_Y + 0.06, ZF + 0.14), 0.62, "cut_strips")
    w1 = m.bone("wave_1", pivot=(XR / 2, (YR + RIDGE_Y) / 2, ZF + 0.17))
    ba.hang_cloth(m, w1, "bord_d", (-0.02, RIDGE_Y + 0.06, ZF + 0.17), (XR + 0.16, YR - 0.05, ZF + 0.17), 0.66,
                  "cut_strips", flip=True)
    # --- banniere a croix (avant-toit gauche)
    w2 = m.bone("wave_2", pivot=(-1.12, 2.5, ZF + 0.22))
    m.plane_xy(w2, "banniere", -1.45, 1.12, -0.8, 2.52, ZF + 0.22, "cut_banner_cross")
    m.box(r, "banniere_baton", -1.52, 2.5, ZF + 0.18, -0.73, 2.56, ZF + 0.26, {"all": "beam_h", "+x": "end", "-x": "end"})
    # --- parois laterales (ombre) et fond
    w3 = m.bone("wavez_3", pivot=(XL + 0.08, YL - 0.05, (ZF + ZB) / 2))
    m.plane_zy(w3, "paroi_g", ZB + 0.05, 0.06, ZF - 0.12, YL - 0.05, XL + 0.08, "cut_wall")
    m.plane_zy(w3, "paroi_g_ext", ZB + 0.05, 0.06, ZF - 0.12, YL - 0.05, XL + 0.05, "cut_wall_out")
    w4 = m.bone("wavez_4", pivot=(XR - 0.06, YR - 0.05, (ZF + ZB) / 2))
    m.plane_zy(w4, "paroi_d", ZB + 0.05, 0.75, ZF - 0.15, YR - 0.05, XR - 0.06, "cut_strips", sub=(1, 0, 0, 1))
    m.plane_xy(r, "fond", XL + 0.1, 0.04, XR - 0.1, YL + 0.1, ZB + 0.14, "cut_wall")
    m.plane_xy(r, "fond_ext", XL + 0.1, 0.04, XR - 0.1, YL + 0.1, ZB + 0.11, "cut_wall_out")
    m.plane_xy(r, "fond_pignon", -1.6, YL - 0.1, 1.6, RIDGE_Y - 0.02, ZB + 0.06, "cut_tent_back")
    m.plane_xy(r, "fond_pignon_ext", -1.6, YL - 0.1, 1.6, RIDGE_Y - 0.02, ZB + 0.03, "cut_tent_back_out")
    # --- a gauche : tonneau, potence et lanterne suspendue, bloc de pierre
    ba.barrel(m, r, "tonneau", (-1.82, 0.0, 0.42), r=0.32, h=0.86)
    m.box(r, "potence", -2.3, HOOK[1] - 0.03, HOOK[2] - 0.035, HOOK[0] + 0.04, HOOK[1] + 0.05, HOOK[2] + 0.035,
          {"all": "beam_h", "+x": "end", "-x": "end"})
    ba.lantern(m, r, "lanterne_g", HOOK, 0, scale=1.15, hang=True, chain=0.12)
    with m.prop("bloc"):
        m.box(r, "bloc", -1.15, 0.0, 1.05, -0.72, 0.36, 1.45, {"all": "block", "-y": None}, rot=ba.rot(y=12))
    # --- fond : lit de camp, armoire de caisses
    ba.bed(m, r, "lit", (-0.38, -1.18), (1.22, -0.48), h=0.44)
    with m.prop("armoire"):
        ba.crate(m, r, "armoire_0", (-1.85, 0.0, -1.35), (-1.2, 0.6, -0.85), brace="x")
        ba.crate(m, r, "armoire_1", (-1.8, 0.6, -1.32), (-1.25, 1.15, -0.88), brace=None)
    with m.prop("tabouret"):
        m.box(r, "tabouret", -0.62, 0.0, -0.2, -0.32, 0.32, 0.1, {"all": "planks_v", "+y": "end"})
    # --- a droite : caisse-armoire et lanterne posee, caisse de bandages
    ba.crate(m, r, "armoire_d", (1.75, 0.0, -0.25), (2.42, 0.96, 0.45), brace="x", bands=True)
    ba.lantern(m, r, "lanterne_d", LAMP, 1, scale=1.15)
    ba.crate(m, r, "caisse_bandages", (1.15, 0.0, 0.62), (1.75, 0.4, 1.12), brace=None)
    ba.bandages(m, r, "bandage", (1.45, 0.4, 0.85), n=3, rng=rng)
    m.box(r, "bande_deroulee", 1.62, 0.0, 1.14, 1.72, 0.02, 1.5, "linen")
    # --- sol
    ba.patch(m, r, "sol_terre", (0.1, 0.0), 4.6, 3.2, y=0.02, mat="cut_patch_dirt")
    ba.patch(m, r, "sol_herbe_g", (-2.3, 1.2), 1.1, 0.9, y=0.05)
    ba.patch(m, r, "sol_herbe_d", (2.4, 1.15), 1.0, 0.85, y=0.055, flip=True)
    ba.scatter_grass(m, r, "herbe", ((-2.55, 1.15), (-2.25, 1.45), (-2.6, 0.2), (2.75, 1.1), (2.4, 1.45), (2.8, 0.1),
                                     (0.65, 1.45), (-0.4, 1.5)), rng)
    for i, (x, z) in enumerate(((-0.35, 1.3), (0.4, 1.38), (-1.5, 1.35), (1.0, 1.42))):
        ba.rock(m, r, "caillou_%d" % i, (x, z), (0.14, 0.07, 0.12), rng)
    # --- collisions
    for nm in poles:
        bx, fr, L = poles[nm]
        p0 = ba.pole_point(fr, L, 0.0)
        m.collide((p0[0] - 0.12, 0.0, p0[2] - 0.12, p0[0] + 0.12, 2.0, p0[2] + 0.12))
    m.collide((-2.14, 0.0, 0.1, -1.5, 0.86, 0.74))
    m.collide((-1.85, 0.0, -1.35, -1.2, 1.15, -0.85))
    m.collide((-0.38, 0.0, -1.18, 1.22, 0.56, -0.48))
    m.collide((1.75, 0.0, -0.25, 2.42, 0.96, 0.45))
    m.collide((1.15, 0.0, 0.62, 1.75, 0.4, 1.12))
    m.collide((-1.15, 0.0, 1.05, -0.72, 0.36, 1.45))
    return m


def main():
    return ba.finish(build(), light=11, required=REQUIRED, sources=SOURCES, yaw=-4, pitch=16, zoom=0.6,
                     main_variant="blanc")


if __name__ == "__main__":
    main()
