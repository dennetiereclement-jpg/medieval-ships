"""bataille_poste_commandement (1.39.0, groupe A, 6 couleurs) : poste de commandement (case 13 de bataille.png).

Auvent ouvert : haute perche centrale ligaturee, perches avant gauche et droite (et deux perches d'angle arriere),
faitiere ; deux grands pans de la couleur rapieces de toile secondaire drapes de la perche centrale vers les perches
d'angle, qui s'AFFAISSENT entre les perches (trois pans a angles differents par cote, toit et bord avant), en
lanieres effilochees qui pendent devant (ondulent) ; toit dans l'ombre, fond sombre dedans et de la couleur dehors.
Dessous : table de gauche avec un coffret, des papiers et un encrier ; grande table de droite couverte d'une nappe de
parchemin creme (fixe, toutes couleurs) qui pend devant, d'une carte de campagne, d'une lanterne allumee, d'une caisse
et d'un rouleau ; caisses dans l'ombre au fond ; sol de dalles et de papiers epars, herbes, cailloux.
~5.6 x 3.9 x 3.6 blocs. Os : wave_0 / wave_1 (pans avant), wave_2 (nappe), flicker_0 (lanterne), fx_flame_0.
Lumiere cuite : reflet de la lanterne. light 11.
Collisions : perches, tables, caisses (on passe sous l'auvent).
    python3 tools/bataille/generate_bataille_poste_commandement.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_a as ba  # noqa: E402

P = ba.P
NAME = "bataille_poste_commandement"
REQUIRED = ("wave_0", "wave_1", "wave_2", "flicker_0", "fx_flame_0")
ZF, ZB = 0.78, -1.5
TOPC = (-0.05, 3.5, -0.42)
SAG = 0.3                      # affaissement de la toile entre la perche centrale et les perches avant
XL, YL = -2.42, 2.5
XR, YR = 2.4, 2.72
LAMP = (0.98, 0.64, -0.02)
SOURCES = ({"p": (LAMP[0], LAMP[1] + 0.3, LAMP[2]), "r": 2.0, "k": 1.1},)


def build():
    m = ba.Model(NAME)
    r = m.root
    rng = random.Random(13)
    # --- perches
    poles = {}
    for nm, a, b, w in (("c", (-0.05, 0.0, TOPC[2]), (-0.05, 3.82, TOPC[2]), 0.22),
                        ("g", (-2.52, 0.0, ZF + 0.02), (XL, YL + 0.22, ZF), 0.2),
                        ("d", (2.5, 0.0, ZF), (XR, YR + 0.25, ZF - 0.02), 0.2),
                        ("gf", (-2.62, 0.0, ZB + 0.1), (XL - 0.08, YL - 0.1, ZB + 0.12), 0.16),
                        ("df", (2.62, 0.0, ZB + 0.1), (XR + 0.08, YR - 0.1, ZB + 0.12), 0.16)):
        poles[nm] = ba.rod(m, r, "perche_%s" % nm, a, b, w=w)
    for nm, t in (("c", 0.92), ("g", 0.9), ("d", 0.9)):
        bx, fr, L = poles[nm]
        ba.lash(m, m.detail, "ligature_%s" % nm, fr, L, t, w=0.22)
    for nm, x in (("g", -2.52), ("d", 2.5)):           # socles de pierre au pied des perches avant
        with m.prop("socle_%s" % nm):
            m.box(r, "socle_%s" % nm, x - 0.17, 0.0, ZF - 0.17, x + 0.17, 0.16, ZF + 0.17, {"all": "block", "-y": None},
                  rot=ba.rot(y=18))
    TC = np.array([TOPC[0], 3.5, TOPC[2] + 0.13])
    # cordes de tension (sommet -> perches avant) et faitiere arriere
    for k, (x, y) in enumerate(((XL, YL), (XR, YR))):
        ba.rope_line(m, m.detail, "corde_%d" % k, TC + np.array([0, 0.02, 0.08]), (x, y + 0.04, ZF + 0.04), th=P * 1.5,
                     sag=SAG)
    # --- toit dans l'ombre (vu de dessous) : deux versants de la couleur, affaisses (trois pans par versant)
    for k, (x, y, zz) in enumerate(((XL, YL, ZF), (XR, YR, ZF))):
        a, b = TC + np.array([0, 0.08, 0.0]), np.array([x, y + 0.1, zz + 0.02])
        pts = ba.sag_points(b if k == 0 else a, a if k == 0 else b, SAG, 3)
        segl = [float(np.linalg.norm(pts[i + 1] - pts[i])) for i in range(3)]
        for i in range(3):
            u0, u1 = sum(segl[:i]) / sum(segl), sum(segl[:i + 1]) / sum(segl)
            sub = (1 - u0, 0, 1 - u1, 1) if k else (u0, 0, u1, 1)
            for j, (mat, off) in enumerate((("cut_canopy", 0.025), ("cut_tent_in", -0.025))):
                ba.hang_cloth(m, r, "toit_%d_%d_%d" % (k, i, j), pts[i], pts[i + 1], 2.2, mat, down=(0, -0.62, -1.0),
                              off=off if k else -off, sub=sub, wext=0.22)
    # --- pans avant drapes en courbe, longues lanieres
    w0 = m.bone("wave_0", pivot=((XL + TC[0]) / 2, (YL + TC[1]) / 2 - SAG, ZF + 0.12))
    pts = ba.sag_points((XL - 0.28, YL + 0.02, ZF + 0.12), (TC[0] + 0.02, TC[1], ZF + 0.12), SAG, 3)
    ba.swag(m, w0, "pan_g", pts, 1.05, "cut_canopy", lens=(1.0, 1.12, 0.95))
    w1 = m.bone("wave_1", pivot=((XR + TC[0]) / 2, (YR + TC[1]) / 2 - SAG, ZF + 0.17))
    pts = ba.sag_points((TC[0] - 0.02, TC[1], ZF + 0.17), (XR + 0.3, YR + 0.02, ZF + 0.17), SAG, 3)
    ba.swag(m, w1, "pan_d", pts, 1.05, "cut_canopy", lens=(0.95, 1.12, 1.0), mirror=True)
    # bouts de toile qui pendent le long des perches avant
    m.plane_zy(r, "lambeau_g", ZF - 0.5, 1.2, ZF - 0.12, YL - 0.05, XL - 0.14, "cut_strips", sub=(0.0, 0, 0.35, 1))
    m.plane_zy(r, "lambeau_d", ZF - 0.55, 1.35, ZF - 0.12, YR - 0.05, XR + 0.15, "cut_strips", sub=(0.6, 0, 1.0, 1))
    # fond : sombre dedans, de la couleur dehors (meme decoupe)
    m.plane_xy(r, "fond", -2.3, 0.4, 2.3, 2.15, ZB + 0.02, "cut_wall")
    m.plane_xy(r, "fond_ext", -2.3, 0.4, 2.3, 2.15, ZB - 0.01, "cut_wall_out")
    # --- table de gauche : coffret, papiers, encrier
    ba.table(m, r, "table_g", (-2.05, -0.3), (-0.55, 0.42), h=0.6, stretcher=False)
    with m.prop("coffret"):
        ba.crate(m, r, "coffret", (-1.95, 0.6, -0.22), (-1.4, 0.95, 0.2), brace=None)
    for i, (x, z, a) in enumerate(((-1.12, 0.1, 15), (-0.85, -0.05, -20), (-1.3, 0.28, 40))):
        with m.prop("papier_g_%d" % i):
            m.box(r, "papier_g_%d" % i, x - 0.12, 0.6, z - 0.09, x + 0.12, 0.612 + 0.006 * i, z + 0.09, "paper",
                  rot=ba.rot(y=a))
    with m.prop("encrier"):
        m.box(r, "encrier", -0.82, 0.6, 0.22, -0.72, 0.68, 0.32, "iron")
    # --- table de droite : nappe de parchemin creme, carte, lanterne, caisse, rouleau
    ba.table(m, r, "table_d", (0.25, -0.38), (2.05, 0.5), h=0.62, stretcher=False)
    m.plane_xz(r, "nappe", 0.55, -0.32, 1.55, 0.5, 0.632, "cut_nappe")
    w2 = m.bone("wave_2", pivot=(1.05, 0.62, 0.52))
    m.plane_xy(w2, "nappe_avant", 0.55, 0.26, 1.55, 0.632, 0.535, "cut_nappe", vflip=False)
    with m.prop("carte"):
        m.box(r, "carte", 0.62, 0.632, -0.12, 1.4, 0.65, 0.4, {"all": "map", "-y": None}, rot=ba.rot(y=-6))
    ba.lantern(m, r, "lanterne", LAMP, 0, scale=1.25)
    with m.prop("caisse_table"):
        ba.crate(m, r, "caisse_table", (1.6, 0.62, -0.3), (1.98, 0.95, 0.08), brace=None)
    with m.prop("rouleau"):
        m.box(r, "rouleau", 1.62, 0.62, 0.2, 1.92, 0.68, 0.26, "paper", rot=ba.rot(y=25))
    with m.prop("gobelet"):
        m.box(r, "gobelet", 0.36, 0.62, 0.22, 0.46, 0.74, 0.32, {"all": "iron", "+y": "end"})
    # --- caisses dans l'ombre au fond
    with m.prop("caisses_fond_g"):
        ba.crate(m, r, "caisse_f0", (-1.6, 0.0, -1.42), (-0.95, 0.6, -0.87), brace="x")
        ba.crate(m, r, "caisse_f1", (-1.5, 0.6, -1.35), (-1.05, 1.0, -0.95), brace=None)
    with m.prop("caisse_f2"):
        ba.crate(m, r, "caisse_f2", (0.45, 0.0, -1.38), (1.15, 0.55, -0.85), brace=None)
    ba.barrel(m, r, "tonneau_f", (1.65, 0.0, -1.1), r=0.25, h=0.68)
    # --- sol : dalles et papiers epars, herbes, cailloux
    ba.patch(m, r, "sol_terre", (0.0, 0.0), 4.8, 3.0, y=0.02, mat="cut_patch_dirt")
    m.plane_xz(r, "sol_dalles", -1.3, -0.2, 1.6, 1.25, 0.045, "cut_flags")
    m.plane_xz(r, "sol_dalles_2", -2.1, 0.35, -0.9, 1.3, 0.05, "cut_flags", flip=True)
    ba.patch(m, r, "sol_herbe_g", (-2.5, 1.1), 1.0, 0.8, y=0.06)
    ba.patch(m, r, "sol_herbe_d", (2.45, 1.05), 1.0, 0.8, y=0.065, flip=True)
    ba.scatter_grass(m, r, "herbe", ((-2.75, 1.0), (-2.3, 1.35), (-2.8, 0.1), (2.75, 0.95), (2.35, 1.35), (2.8, 0.0),
                                     (-0.2, 1.45), (1.2, 1.4), (-2.75, -1.0), (2.8, -0.9)), rng)
    for i, (x, z) in enumerate(((-2.1, 1.15), (0.3, 1.5), (1.75, 1.2), (-0.75, 1.42))):
        ba.rock(m, r, "caillou_%d" % i, (x, z), (0.13, 0.07, 0.11), rng)
    # --- collisions
    for nm in poles:
        bx, fr, L = poles[nm]
        p0 = ba.pole_point(fr, L, 0.0)
        m.collide((p0[0] - 0.13, 0.0, p0[2] - 0.13, p0[0] + 0.13, 2.4, p0[2] + 0.13))
    m.collide((-2.05, 0.0, -0.3, -0.55, 0.6, 0.42))
    m.collide((0.25, 0.0, -0.38, 2.05, 0.62, 0.5))
    m.collide((-1.6, 0.0, -1.35, -0.95, 1.0, -0.8))
    m.collide((0.45, 0.0, -1.38, 1.15, 0.55, -0.85))
    m.collide((1.4, 0.0, -1.35, 1.9, 0.68, -0.85))
    return m


def main():
    return ba.finish(build(), light=11, required=REQUIRED, sources=SOURCES, yaw=-6, pitch=18, zoom=0.6)


if __name__ == "__main__":
    main()
