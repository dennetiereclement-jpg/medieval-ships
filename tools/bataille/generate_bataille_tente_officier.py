"""bataille_tente_officier (1.40.0, groupe I, 6 couleurs) : tente d'officier (case 09 de siege.png).

Pavillon rond a toit conique concave (12 fuseaux alternes couleur de la faction / blanc sale, doublure sombre) sur un
mat central a fleuron dore et fanion a queue d'aronde ; lambrequin festonne et dechire tout autour de l'avant-toit ;
devant, bandeau a ourlet dore tendu entre deux poteaux equarris (chapiteaux a croisillon de fer, fleurons dores,
haubans de chaine de laiton jusqu'aux piquets) et banniere a epees croisees bordee d'or au milieu ; rideaux rayes
retrousses par des embrasses dorees de part et d'autre de l'entree ; parois rayees (sombres dedans). Dedans : tapis a
losange, table de strategie couverte d'une nappe de parchemin et d'une carte (pions, livre, bougie), fauteuil derriere
la table, chaise, coffre ferre, lanterne suspendue au mat. Dehors : a gauche une caisse portant une lanterne allumee et
un tonneau, a droite un tonneau et une chaise ; herbes.
Tente ~5 x 4.5 x 4.4 blocs (etendue 6.5 x 4.5 x 5 avec les haubans et leurs piquets). Os : wave_0 / wave_1 (fanion en chaine), wave_2 (banniere), sway_0 (lanterne suspendue) +
flicker_0, flicker_1 (lanterne posee), flicker_2 (bougie), fx_flame_0 / fx_flame_1. Lumiere cuite : degrade orange
autour des lanternes sur la table, le tapis, le sol, les parois et la doublure vues du dedans. light 12.
Collisions : poteaux, mat, table, chaises, coffre, caisse, tonneaux (on entre sous la tente).
    python3 tools/bataille/generate_bataille_tente_officier.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_i as bi  # noqa: E402

P = bi.P
NAME = "bataille_tente_officier"
REQUIRED = ("wave_0", "wave_1", "wave_2", "sway_0", "flicker_0", "flicker_1", "flicker_2", "fx_flame_0", "fx_flame_1")
C = (0.0, -0.2)                 # centre du pavillon (x, z)
N = 12
PH = math.radians(75.0)         # cote 0 = l'entree, face a +z
R2, Y2 = 2.0, 2.42              # avant-toit
R1, Y1 = 1.0, 3.22
APEX = 3.95
MAST_H = 4.22
PX, PZ = 2.3, 1.82              # poteaux avant
BAND_Z = 1.88
HOOK = (0.5, 2.22, C[1] + 0.62)
LAMP = (-1.66, 0.7, 1.56)
SOURCES = ({"p": (HOOK[0], 1.6, HOOK[2]), "r": 2.7, "k": 1.05}, {"p": (LAMP[0], LAMP[1] + 0.3, LAMP[2]), "r": 1.8, "k": 0.9},
           {"p": (0.25, 0.85, 0.5), "r": 1.0, "k": 0.5})


def build():
    m = bi.Model(NAME)
    r = m.root
    rng = random.Random(9)
    # --- toit conique, lambrequin, mat
    eave = bi.cone_roof(m, r, "toit", C, APEX, R1, Y1, R2, Y2, n=N, phase=PH)
    val = [bi.ring_point(C, R2 + 0.04, Y2, PH + 2 * math.pi * k / N) for k in range(N)]
    bi.poly_valance(m, r, "lambrequin", val, 0.5, ("cut_val_a", "cut_val_b"), edges=range(2, 11))
    bi.mast(m, r, "mat", C[0], C[1], MAST_H, w=0.17)
    m.box(r, "mat_coiffe", C[0] - 0.15, APEX - 0.05, C[1] - 0.15, C[0] + 0.15, APEX + 0.1, C[1] + 0.15,
          {"all": "fabric", "+y": "gold"})
    m.box(r, "mat_bague", C[0] - 0.11, APEX + 0.1, C[1] - 0.11, C[0] + 0.11, APEX + 0.17, C[1] + 0.11, "brass")
    bi.pennant(m, "fanion", (C[0] + 0.09, MAST_H - 0.04, C[1]), 0, length=0.95, h=0.4)
    # --- parois rayees (cotes 2 a 10), rideaux retrousses sur les cotes 1 et 11
    wall = [bi.ring_point(C, R2 - 0.1, 0.0, PH + 2 * math.pi * k / N) for k in range(N)]
    bi.poly_walls(m, r, "paroi", wall, 0.03, Y2 - 0.04, range(2, 11), c=(C[0], 0, C[1]))
    for k, flip in ((1, True), (11, False)):
        a, b = wall[k], wall[(k + 1) % N]
        d = b - a
        L = float(np.linalg.norm(d))
        R = bi.basis(d / L, (0, 1, 0))
        cc = (a + b) / 2 + np.array([0, (Y2 - 0.02) / 2 + 0.02, 0])
        m.sprite(r, "rideau_%d" % k, tuple(cc + R[:, 2] * 0.0), L + 0.08, Y2 - 0.04, R, "cut_curtain", flip=flip)
    # --- bandeau avant a ourlet dore entre les poteaux, banniere au milieu
    xs = np.linspace(-PX + 0.12, PX - 0.12, 6)
    for i in range(5):
        m.plane_xy(r, "bandeau_%d" % i, xs[i] - 0.03, Y2 - 0.08, xs[i + 1] + 0.03, Y2 + 0.5, BAND_Z + 0.025 * (i % 2),
                   "cut_val_ga" if i % 2 == 0 else "cut_val_gb")
    m.box(r, "bandeau_tringle", -PX, Y2 + 0.48, BAND_Z - 0.045, PX, Y2 + 0.56, BAND_Z - 0.0, {"all": "beam_h",
          "+x": "end", "-x": "end"})
    for i, x in enumerate((-1.25, 1.25)):
        m.box(m.detail, "agrafe_%d" % i, x - 0.07, Y2 + 0.12, BAND_Z + 0.06, x + 0.07, Y2 + 0.5, BAND_Z + 0.1, "gold")
    w2 = m.bone("wave_2", pivot=(0.0, Y2 + 0.5, BAND_Z + 0.12))
    m.plane_xy(w2, "banniere", -0.46, Y2 - 0.66, 0.46, Y2 + 0.5, BAND_Z + 0.12, "cut_banner_off")
    m.box(r, "banniere_baton", -0.52, Y2 + 0.44, BAND_Z + 0.07, 0.52, Y2 + 0.52, BAND_Z + 0.15,
          {"all": "gold", "+x": "end", "-x": "end"})
    # --- poteaux avant, haubans de chaine
    for sx in (-1, 1):
        x = sx * PX
        bi.post(m, r, "poteau_%s" % ("g" if sx < 0 else "d"), x, PZ, 3.0, w=0.24, cap_y=Y2 + 0.02, finial="knob",
                collars=(1.2,))
        bi.chain_line(m, m.detail, "chaine_%s" % ("g" if sx < 0 else "d"), (x + sx * 0.14, Y2 + 0.15, PZ - 0.05),
                      (x + sx * 0.78, 0.12, PZ + 0.32), sag=0.06)
        bi.stake(m, r, "piquet_%s" % ("g" if sx < 0 else "d"), x + sx * 0.82, PZ + 0.34, yaw=20)
    # haubans de corde a l'arriere
    for k, (xa, za) in enumerate(((-2.0, -2.25), (2.0, -2.25))):
        e = bi.ring_point(C, R2, Y2 - 0.05, PH + 2 * math.pi * (5 if xa < 0 else 8) / N)
        bi.rope_line(m, m.detail, "hauban_%d" % k, e, (xa * 1.22, 0.1, za - 0.1), th=1.5 * P, sag=0.04)
        bi.stake(m, r, "piquet_ar_%d" % k, xa * 1.22, za - 0.12, yaw=35)
    # --- dedans : tapis, table de strategie, fauteuil, chaise, coffre, lanterne suspendue
    m.plane_xz(r, "tapis", -0.85, -0.05, 0.85, 1.12, 0.025, "cut_rug")
    bi.table(m, r, "table", (-0.66, 0.22), (0.66, 0.92), h=0.66, stretcher=True, apron=True)
    m.plane_xz(r, "nappe", -0.6, 0.27, 0.6, 0.87, 0.672, "cut_nappe")
    with m.prop("carte"):
        m.box(r, "carte", -0.42, 0.672, 0.34, 0.3, 0.688, 0.8, {"all": "map", "-y": None}, rot=bi.rot(y=-5))
    for i, (x, z, c) in enumerate(((-0.2, 0.5, "gold"), (0.05, 0.62, "iron"), (-0.3, 0.7, "gold"), (0.18, 0.45, "iron"))):
        with m.prop("pion_%d" % i):
            m.box(r, "pion_%d" % i, x - 0.03, 0.688, z - 0.03, x + 0.03, 0.76, z + 0.03, c)
    with m.prop("livre"):
        m.box(r, "livre", 0.36, 0.672, 0.32, 0.56, 0.72, 0.58, {"all": "paper", "+y": "leather", "-y": "leather",
              "-x": "leather"}, rot=bi.rot(y=12))
    bi.candle(m, r, "bougie", (0.48, 0.672, 0.75), 2, h=0.14)
    bi.chair(m, r, "fauteuil", (0.55, -0.42), yaw=0.0, seat=0.48, w=0.5, d=0.46, back=0.62, arms=True)
    bi.chair(m, r, "chaise_g", (-0.95, 0.15), yaw=-80.0, seat=0.44)
    bi.chest(m, r, "coffre", (-0.85, -1.25), w=0.78, h=0.42, d=0.44, yaw=25.0)
    bi.box_crate(m, r, "caisse_fond", (0.85, 0.0, -1.55), (1.4, 0.5, -1.05), yaw=-20)
    bi.rod(m, r, "potence", (C[0] + 0.06, HOOK[1] + 0.02, C[1] + 0.06), (HOOK[0] + 0.04, HOOK[1] + 0.02, HOOK[2] + 0.04),
           w=0.07, mat="beam_h")
    bi.lantern(m, r, "lanterne_mat", HOOK, 0, scale=1.1, hang=True, chain=0.14)
    # --- dehors a gauche : caisse et lanterne allumee, tonneau ; a droite : tonneau, chaise
    bi.box_crate(m, r, "caisse_g", (-1.95, 0.0, 1.3), (-1.38, 0.7, 1.84))
    bi.lantern(m, r, "lanterne_g", LAMP, 1, scale=1.2)
    bi.tonneau(m, r, "tonneau_g", (-2.62, 0.0, 0.62), r=0.27, h=0.72)
    bi.tonneau(m, r, "tonneau_d", (2.08, 0.0, 1.0), r=0.3, h=0.8)
    bi.chair(m, r, "chaise_d", (1.55, 1.72), yaw=-120.0, seat=0.44)
    with m.prop("gobelet"):
        m.box(r, "gobelet", 2.0, 0.8, 0.95, 2.1, 0.92, 1.05, {"all": "brass", "+y": "end"})
    # --- sol : terre, herbes, cailloux
    bi.patch(m, r, "sol_terre", (0.0, -0.1), 4.6, 4.2, y=0.012, mat="cut_patch_dirt")
    bi.patch(m, r, "sol_herbe_g", (-2.4, 2.0), 1.1, 0.8, y=0.018)
    bi.patch(m, r, "sol_herbe_d", (2.5, 2.0), 1.0, 0.8, y=0.019, flip=True)
    bi.scatter_grass(m, r, "herbe", ((-2.55, 2.1), (-1.6, 2.2), (2.6, 2.1), (1.0, 2.25), (-2.6, -1.4), (2.55, -1.3),
                                     (-0.6, 2.2), (2.75, 0.3), (-2.75, 0.2)), rng)
    for i, (x, z) in enumerate(((-1.05, 2.15), (0.45, 2.25), (2.3, 2.35))):
        bi.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.06, 0.1), rng)
    # --- collisions
    for sx in (-1, 1):
        m.collide((sx * PX - 0.14, 0.0, PZ - 0.14, sx * PX + 0.14, 3.0, PZ + 0.14))
    m.collide((C[0] - 0.1, 0.0, C[1] - 0.1, C[0] + 0.1, MAST_H, C[1] + 0.1))
    m.collide((-0.66, 0.0, 0.22, 0.66, 0.66, 0.92))
    m.collide((0.3, 0.0, -0.66, 0.8, 0.6, -0.18))
    m.collide((-1.18, 0.0, -0.08, -0.72, 0.5, 0.38))
    m.collide((-1.26, 0.0, -1.52, -0.44, 0.52, -0.98))
    m.collide((0.85, 0.0, -1.6, 1.42, 0.5, -1.0))
    m.collide((-1.95, 0.0, 1.3, -1.38, 0.7, 1.84))
    m.collide((-2.89, 0.0, 0.35, -2.35, 0.72, 0.89))
    m.collide((1.78, 0.0, 0.7, 2.38, 0.8, 1.3))
    m.collide((1.33, 0.0, 1.5, 1.77, 0.5, 1.94))
    return m


def main():
    return bi.finish(build(), light=12, required=REQUIRED, sources=SOURCES, yaw=-12, pitch=16, zoom=0.62,
                     max_cubes=400)


if __name__ == "__main__":
    main()
