"""bataille_grand_camp (1.40.0, groupe I, 6 couleurs) : grand camp de siege (case 08 de siege.png).

Grand pavillon raye a plusieurs espaces : corps principal a toit conique concave (12 fuseaux alternes couleur de la
faction / blanc sale, doublure sombre) sur un haut mat central (fleuron dore, fanion) ; deuxieme pavillon conique plus
bas a gauche (10 fuseaux, son mat et son fanion), ouvert sur le corps principal ; lambrequins festonnes et dechires
(festons affaisses devant) ; poteaux avant a chapiteau a croisillon de fer (gauche, centre) et grand poteau droit a
fer de lance (fanion) ; poteaux d'angle courts a fleuron dore et haubans de chaine de laiton ; deux bannieres a epees
croisees pendues a des traverses (gauche, droite) ; parois rayees, sombres dedans, croix doree au fond. Dedans : deux
tables couvertes de nappes de parchemin et de cartes (pions, coffrets, rouleaux, papiers epars, encrier, gobelet,
trois bougies allumees), chaises, tabourets, coffres
ferres, caisses empilees, tonneau, deux lanternes suspendues sous le toit ; dehors : tonneaux et caisses aux angles,
dallage de pierre devant, herbes.
Corps ~7 x 5 x 4.6 blocs (etendue 7.7 x 5 x 5.3 avec les haubans et leurs piquets). Os : wave_0..wave_5 (trois
fanions, deux pans en chaine chacun), wave_6 / wave_7 (bannieres), sway_0 / sway_1 (lanternes) + flicker_0 /
flicker_1, flicker_2..4 (bougies), fx_flame_0 / fx_flame_1. Lumiere cuite : degrade orange autour des lanternes et
des bougies sur les tables, le sol, les parois et doublures vues du dedans. light 12.
Collisions : poteaux, mat, tables, chaises, coffres, caisses, tonneaux (on entre sous le pavillon).
    python3 tools/bataille/generate_bataille_grand_camp.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_i as bi  # noqa: E402

P = bi.P
NAME = "bataille_grand_camp"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "wave_5", "wave_6", "wave_7", "sway_0", "sway_1",
            "flicker_0", "flicker_1", "flicker_2", "flicker_3", "flicker_4", "fx_flame_0", "fx_flame_1")
C = (0.45, -0.4)                # centre du corps principal (x, z)
N = 12
PH = math.radians(75.0)
R2, Y2 = 2.15, 2.75             # avant-toit
R1, Y1 = 1.075, 3.55
APEX = 4.25
MAST_H = 4.72
C2 = (-1.95, -0.3)              # pavillon gauche (plus bas)
N2 = 10
PH2 = math.radians(72.0)
R22, Y22 = 1.45, 2.5
R21, Y21 = 0.725, 3.05
APEX2 = 3.62
MAST2_H = 4.12
A = (-1.5, 1.62)                # poteau avant gauche
B = (0.55, 1.86)                # poteau central avant
Cp = (2.72, 1.42)               # grand poteau droit
L = (-3.3, 1.5)                 # poteaux d'angle
Rp = (3.5, 1.2)
CAP_Y = 2.52
HOOKS = ((-0.52, 2.93, 0.98), (1.55, 2.9, 1.0))
SOURCES = tuple({"p": (x, 1.95, z), "r": 2.9, "k": 1.05} for x, _y, z in HOOKS) + (
    {"p": (0.05, 0.9, 0.3), "r": 1.1, "k": 0.55}, {"p": (-1.1, 0.9, -0.12), "r": 1.0, "k": 0.5},
    {"p": (1.15, 0.9, 0.24), "r": 1.0, "k": 0.5})


def build():
    m = bi.Model(NAME)
    r = m.root
    rng = random.Random(8)
    # --- corps principal : toit conique, lambrequin (festons affaisses devant), mat
    bi.cone_roof(m, r, "toit", C, APEX, R1, Y1, R2, Y2, n=N, phase=PH)
    val = [bi.ring_point(C, R2 + 0.04, Y2, PH + 2 * math.pi * k / N) for k in range(N)]
    bi.poly_valance(m, r, "lambrequin", val, 0.5, ("cut_val_a", "cut_val_b"), edges=range(2, 11))
    bi.poly_valance(m, r, "feston", val, 0.7, ("cut_vals_a", "cut_vals_b", "cut_vals_a"), edges=(11, 0, 1),
                    top_up=0.04)
    bi.mast(m, r, "mat", C[0], C[1], MAST_H, w=0.19)
    m.box(r, "mat_coiffe", C[0] - 0.17, APEX - 0.06, C[1] - 0.17, C[0] + 0.17, APEX + 0.12, C[1] + 0.17,
          {"all": "fabric", "+y": "gold"})
    m.box(r, "mat_bague", C[0] - 0.13, APEX + 0.12, C[1] - 0.13, C[0] + 0.13, APEX + 0.2, C[1] + 0.13, "brass")
    bi.pennant(m, "fanion_mat", (C[0] + 0.1, MAST_H - 0.04, C[1]), 0, length=1.05, h=0.44)
    # parois du corps (cotes du fond), sombres dedans ; croix doree au fond
    wall = [bi.ring_point(C, R2 - 0.1, 0.0, PH + 2 * math.pi * k / N) for k in range(N)]
    bi.poly_walls(m, r, "paroi", wall, 0.03, Y2 - 0.04, range(4, 10), c=(C[0], 0, C[1]))
    zc = C[1] - (R2 - 0.1) * math.cos(math.pi / N) + 0.08
    m.plane_xy(r, "croix", C[0] - 0.3, 1.0, C[0] + 0.3, 1.82, zc, "cut_gcross")
    # --- pavillon gauche (deuxieme espace) : toit conique plus bas, mat et fanion, lambrequins, parois
    bi.cone_roof(m, r, "toit_g", C2, APEX2, R21, Y21, R22, Y22, n=N2, phase=PH2, kinds=("b", "a"))
    val2 = [bi.ring_point(C2, R22 + 0.04, Y22, PH2 + 2 * math.pi * k / N2) for k in range(N2)]
    bi.poly_valance(m, r, "lambrequin_g", val2, 0.48, ("cut_val_b", "cut_val_a"), edges=range(1, 7))
    bi.poly_valance(m, r, "feston_g", val2, 0.62, ("cut_vals_b", "cut_vals_a"), edges=(9, 0), top_up=0.04)
    bi.mast(m, r, "mat_g", C2[0], C2[1], MAST2_H, w=0.16)
    m.box(r, "mat_g_coiffe", C2[0] - 0.14, APEX2 - 0.05, C2[1] - 0.14, C2[0] + 0.14, APEX2 + 0.1, C2[1] + 0.14,
          {"all": "fabric", "+y": "gold"})
    bi.pennant(m, "fanion_a", (C2[0] + 0.09, MAST2_H - 0.04, C2[1]), 2, length=0.95, h=0.4)
    wall2 = [bi.ring_point(C2, R22 - 0.1, 0.0, PH2 + 2 * math.pi * k / N2) for k in range(N2)]
    bi.poly_walls(m, r, "paroi_g", wall2, 0.03, Y22 - 0.04, range(2, 7), c=(C2[0], 0, C2[1]))
    # --- poteaux, traverses des bannieres
    bi.post(m, r, "poteau_a", A[0], A[1], 3.12, w=0.24, cap_y=CAP_Y, finial="knob", collars=(1.3,))
    bi.post(m, r, "poteau_b", B[0], B[1], 3.05, w=0.24, cap_y=CAP_Y, finial="knob", collars=(1.3,))
    bi.post(m, r, "poteau_c", Cp[0], Cp[1], 4.18, w=0.24, cap_y=CAP_Y, finial="spear", collars=(3.2, 3.62))
    bi.post(m, r, "poteau_l", L[0], L[1], 2.86, w=0.22, cap_y=2.3, finial="knob")
    bi.post(m, r, "poteau_r", Rp[0], Rp[1], 2.86, w=0.22, cap_y=2.3, finial="knob")
    bi.pennant(m, "fanion_c", (Cp[0] + 0.12, 4.1, Cp[1]), 4, length=0.9, h=0.38)
    m.beam(r, "traverse_l", L[0] + 0.1, 2.38, L[1] - 0.05, A[0] - 0.12, 2.48, L[1] + 0.05)
    bi.rod(m, r, "traverse_r", (Cp[0] + 0.12, 2.43, Cp[1]), (Rp[0] - 0.11, 2.43, Rp[1]), w=0.1, mat="beam_h")
    w6 = m.bone("wave_6", pivot=(-2.75, 2.38, L[1] + 0.09))
    m.plane_xy(w6, "banniere_g", -3.12, 1.15, -2.38, 2.38, L[1] + 0.09, "cut_banner")
    zr = (Cp[1] + Rp[1]) / 2 + 0.08
    w7 = m.bone("wave_7", pivot=(3.11, 2.38, zr))
    m.plane_xy(w7, "banniere_d", 2.86, 1.2, 3.36, 2.38, zr, "cut_banner")
    # haubans de chaine et piquets
    for nm, (x0, z0, y0, x1, z1) in (("l", (L[0] - 0.13, L[1], 2.42, -3.62, L[1] + 0.55)),
                                     ("r", (Rp[0] + 0.13, Rp[1], 2.42, 3.72, Rp[1] + 0.6))):
        bi.chain_line(m, m.detail, "chaine_" + nm, (x0, y0, z0), (x1, 0.12, z1), sag=0.05)
        bi.stake(m, r, "piquet_" + nm, x1, z1 + 0.02, yaw=25)
    # --- lanternes suspendues sous le toit du corps principal
    for k, hook in enumerate(HOOKS):
        bi.lantern(m, r, "lanterne_%d" % k, hook, k, scale=1.35, hang=True, chain=0.26)
    # --- tables a nappes et cartes
    bi.table(m, r, "table_g", (-1.25, -0.25), (0.25, 0.5), h=0.66)
    m.plane_xz(r, "nappe_g", -1.15, -0.2, 0.15, 0.45, 0.672, "cut_nappe")
    m.plane_xy(r, "nappe_g_avant", -1.0, 0.3, 0.0, 0.672, 0.52, "cut_nappe")
    with m.prop("carte_g"):
        m.box(r, "carte_g", -0.95, 0.672, -0.12, -0.2, 0.688, 0.36, {"all": "map", "-y": None}, rot=bi.rot(y=6))
    for i, (x, z, c) in enumerate(((-0.75, 0.1, "gold"), (-0.45, 0.22, "iron"), (-0.6, -0.02, "gold"))):
        with m.prop("pion_%d" % i):
            m.box(m.detail, "pion_%d" % i, x - 0.03, 0.688, z - 0.03, x + 0.03, 0.76, z + 0.03, c)
    bi.candle(m, r, "bougie", (0.05, 0.672, 0.3), 2, h=0.14)
    with m.prop("coffret"):
        bi.box_crate(m, r, "coffret", (-0.12, 0.672, -0.18), (0.18, 0.9, 0.08))
    bi.table(m, r, "table_d", (1.05, -0.35), (2.3, 0.38), h=0.66)
    m.plane_xz(r, "nappe_d", 1.12, -0.3, 2.22, 0.33, 0.672, "cut_nappe")
    m.plane_xy(r, "nappe_d_avant", 1.25, 0.3, 2.1, 0.672, 0.4, "cut_nappe")
    with m.prop("carte_d"):
        m.box(r, "carte_d", 1.3, 0.672, -0.22, 1.95, 0.688, 0.2, {"all": "map", "-y": None}, rot=bi.rot(y=-8))
    for i, (x, z, a) in enumerate(((2.05, 0.15, 20), (1.2, -0.05, -30))):
        with m.prop("rouleau_%d" % i):
            m.box(m.detail, "rouleau_%d" % i, x - 0.13, 0.672, z - 0.03, x + 0.13, 0.73, z + 0.03, "paper",
                  rot=bi.rot(y=a))
    # chaises, tabourets
    bi.chair(m, r, "chaise_0", (-0.85, -0.68), yaw=0.0, seat=0.5)
    bi.chair(m, r, "chaise_1", (-0.1, -0.7), yaw=10.0, seat=0.5)
    bi.chair(m, r, "chaise_2", (1.7, -0.8), yaw=-8.0, arms=True, back=0.6, w=0.5)
    bi.stool(m, r, "tabouret_0", (-2.0, 0.35))
    bi.stool(m, r, "tabouret_1", (0.75, 0.9), yaw=30)
    # coffres, caisses empilees, tonneaux
    bi.chest(m, r, "coffre_0", (-2.2, -1.2), w=0.75, yaw=25.0)
    bi.chest(m, r, "coffre_1", (1.62, -1.32), w=0.72, yaw=-30.0)
    bi.box_crate(m, r, "caisse_0", (-3.0, 0.0, -0.55), (-2.42, 0.6, 0.02))
    bi.box_crate(m, r, "caisse_1", (-2.93, 0.6, -0.48), (-2.49, 1.02, -0.05), yaw=12)
    bi.box_crate(m, r, "caisse_2", (-0.72, 0.0, -1.82), (-0.18, 0.52, -1.28), yaw=-15)
    bi.box_crate(m, r, "caisse_3", (0.1, 0.0, -2.12), (0.6, 0.45, -1.62))
    bi.tonneau(m, r, "tonneau_0", (-2.95, 0.0, 2.05), r=0.3, h=0.8)
    bi.tonneau(m, r, "tonneau_1", (-2.35, 0.0, 2.22), r=0.26, h=0.7)
    bi.box_crate(m, r, "caisse_4", (-2.15, 0.0, 1.62), (-1.7, 0.42, 2.02), yaw=18)
    bi.tonneau(m, r, "tonneau_2", (3.05, 0.0, 2.05), r=0.3, h=0.82)
    bi.box_crate(m, r, "caisse_5", (2.25, 0.0, 1.78), (2.78, 0.5, 2.3), yaw=-12)
    bi.box_crate(m, r, "caisse_6", (3.2, 0.0, 0.1), (3.62, 0.4, 0.52))
    with m.prop("caisse_table"):
        bi.box_crate(m, r, "caisse_table", (1.95, 0.672, -0.3), (2.25, 0.92, -0.02))
    # encombrement des tables : bougies, papiers epars, encrier, petites caisses, gobelet (os detail)
    d = m.detail
    bi.candle(m, d, "bougie_g", (-1.12, 0.672, -0.14), 3, h=0.12)
    bi.candle(m, d, "bougie_d", (1.16, 0.672, 0.25), 4, h=0.15)
    for i, (x, z, a_) in enumerate(((-1.05, 0.3, 20), (-0.12, 0.3, -35), (1.6, 0.27, 10), (2.12, 0.18, -25))):
        with m.prop("papier_%d" % i):
            m.box(d, "papier_%d" % i, x - 0.1, 0.672, z - 0.075, x + 0.1, 0.684, z + 0.075, {"all": "paper", "-y": None},
                  rot=bi.rot(y=a_))
    with m.prop("encrier"):
        m.box(d, "encrier", -1.17, 0.672, 0.05, -1.07, 0.75, 0.15, {"all": "iron", "+y": "end"})
    with m.prop("caisse_table_g"):
        bi.box_crate(m, d, "caisse_table_g", (-0.15, 0.9, -0.16), (0.12, 1.06, 0.05), yaw=14)
    with m.prop("caisse_table_d"):
        bi.box_crate(m, d, "caisse_table_d", (1.98, 0.92, -0.27), (2.22, 1.08, -0.05), yaw=-10)
    with m.prop("gobelet"):
        m.box(d, "gobelet", 1.12, 0.672, -0.24, 1.21, 0.78, -0.15, {"all": "brass", "+y": "end"})
    bi.box_crate(m, r, "caisse_7", (0.85, 0.0, -1.95), (1.35, 0.5, -1.45), yaw=10)
    bi.box_crate(m, r, "caisse_8", (0.93, 0.5, -1.87), (1.3, 0.82, -1.51), yaw=-6)
    bi.tonneau(m, r, "tonneau_3", (-0.95, 0.0, -1.42), r=0.26, h=0.72)
    # --- sol : terre, dallage de pierre devant, herbes, cailloux
    bi.patch(m, r, "sol_terre", (0.0, -0.2), 7.0, 4.6, y=0.012, mat="cut_patch_dirt")
    bi.patch(m, r, "dallage_0", (0.3, 2.0), 2.4, 1.0, y=0.02, mat="cut_patch_stone")
    bi.patch(m, r, "dallage_1", (-0.9, 2.1), 1.4, 0.8, y=0.024, mat="cut_patch_stone", flip=True)
    bi.patch(m, r, "sol_herbe_g", (-3.1, 2.35), 1.0, 0.6, y=0.03)
    bi.patch(m, r, "sol_herbe_d", (3.2, 2.35), 1.0, 0.6, y=0.031, flip=True)
    bi.scatter_grass(m, r, "herbe", ((-3.45, 2.3), (-1.4, 2.3), (1.6, 2.35), (3.55, 2.3), (-3.55, -1.6), (3.6, -1.2),
                                     (-0.25, 2.35), (3.6, 0.9), (-3.6, 0.4), (2.2, 2.4)), rng)
    for i, (x, z) in enumerate(((-1.75, 2.3), (1.1, 2.4), (2.6, 2.45), (-0.5, 2.42))):
        bi.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.06, 0.1), rng)
    # --- collisions
    for (x, z), h in ((A, 3.12), (B, 3.05), (Cp, 4.2), (L, 2.86), (Rp, 2.86)):
        m.collide((x - 0.14, 0.0, z - 0.14, x + 0.14, h, z + 0.14))
    m.collide((C[0] - 0.11, 0.0, C[1] - 0.11, C[0] + 0.11, MAST_H, C[1] + 0.11))
    m.collide((C2[0] - 0.09, 0.0, C2[1] - 0.09, C2[0] + 0.09, MAST2_H, C2[1] + 0.09))
    m.collide((-1.25, 0.0, -0.25, 0.25, 0.66, 0.5))
    m.collide((1.05, 0.0, -0.35, 2.3, 0.66, 0.38))
    for (x, z) in ((-0.85, -0.68), (-0.1, -0.7), (1.7, -0.8)):
        m.collide((x - 0.24, 0.0, z - 0.24, x + 0.24, 0.5, z + 0.24))
    m.collide((-2.62, 0.0, -1.55, -1.78, 0.52, -0.85))
    m.collide((1.22, 0.0, -1.7, 2.02, 0.52, -0.94))
    m.collide((-3.0, 0.0, -0.55, -2.42, 1.02, 0.02))
    m.collide((-0.75, 0.0, -2.12, 0.6, 0.52, -1.25))
    m.collide((-3.25, 0.0, 1.75, -2.65, 0.8, 2.35))
    m.collide((-2.61, 0.0, 1.96, -2.09, 0.7, 2.48))
    m.collide((-2.18, 0.0, 1.6, -1.67, 0.42, 2.05))
    m.collide((2.75, 0.0, 1.75, 3.35, 0.82, 2.35))
    m.collide((2.22, 0.0, 1.75, 2.8, 0.5, 2.33))
    m.collide((3.2, 0.0, 0.1, 3.62, 0.4, 0.52))
    m.collide((0.83, 0.0, -1.97, 1.37, 0.82, -1.43))
    m.collide((-1.22, 0.0, -1.69, -0.68, 0.72, -1.15))
    return m


def main():
    return bi.finish(build(), light=12, required=REQUIRED, sources=SOURCES, yaw=-8, pitch=16, zoom=0.6,
                     max_cubes=600)


if __name__ == "__main__":
    main()
