"""jungle_cage_prisonnier (1.37.0, groupe A) : cage de prisonnier (case 7 de jungle.png).

Potence de bois moussue (poteau sur socle de pierre, poutre, jambe de force), ferrure et chaine ; cage de fer rouille
suspendue (barreaux, ceintures, dome de barreaux convergents, plancher) avec un squelette assis ; lanterne allumee
pendue au bout de la poutre ; mousse et lianes pendantes, fougeres au pied.
~3.5 x 3.7 x 1.3 blocs. Os : sway_0 (cage + chaine, pivot au crochet), sway_1 (lanterne, pivot a son crochet),
flicker_0 (verre lumineux de la lanterne, dans sway_1), wave_0 / wave_1 (lianes), fx_flame_0, fx_leaf_0.
Lumiere cuite : reflet chaud de la lanterne sur la poutre et le haut de la cage.
    python3 tools/jungle/generate_jungle_cage_prisonnier.py
"""
import math
import os

import numpy as np
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_cage_prisonnier"
REQUIRED = ("sway_0", "sway_1", "flicker_0", "wave_0", "wave_1", "fx_flame_0", "fx_leaf_0")
BY0, BY1 = 3.25, 3.6           # poutre
HX = 0.25                      # crochet de la cage
LX = 1.5                       # crochet de la lanterne
SOURCES = ({"p": (LX, 2.72, 0.0), "r": 1.7, "k": 1.0},)
CX0, CX1, CZ0, CZ1 = HX - 0.62, HX + 0.62, -0.5, 0.5   # cage
CY0, CY1, CYD = 0.45, 2.08, 2.45                      # plancher, ceinture haute, sommet du dome


def chain(m, bone, name, x, y_top, y_bot, z=0.0):
    """Chaine : ame continue et maillons pleins alternes (de face / de profil) qui se chevauchent ; demi-epaisseurs
    0.031 / 0.05 / 0.07 : toujours plus de 1/64 entre deux faces paralleles."""
    n = max(2, int(round((y_top - y_bot) / 0.12)))
    step = (y_top - y_bot) / n
    m.box(bone, name + "_ame", x - 0.03125, y_bot - 0.02, z - 0.03125, x + 0.03125, y_top + 0.01, z + 0.03125, "iron")
    for i in range(n):
        y1 = y_top - i * step + 0.02
        y0 = y1 - step - 0.04
        if i % 2 == 0:
            m.box(bone, "%s_%d" % (name, i), x - 0.07, y0, z - 0.05, x + 0.07, y1, z + 0.05, "iron")
        else:
            m.box(bone, "%s_%d" % (name, i), x - 0.05, y0, z - 0.07, x + 0.05, y1, z + 0.07, "iron")


def cage(m, bone, rng):
    t = 0.07
    # plancher et ceinture basse
    m.box(bone, "cage_plancher", CX0 + 0.02, CY0, CZ0 + 0.02, CX1 - 0.02, CY0 + 0.06, CZ1 - 0.02, "iron")
    for nm, (x0, z0, x1, z1) in (("av", (CX0, CZ1 - t, CX1, CZ1)), ("ar", (CX0, CZ0, CX1, CZ0 + t)),
                                 ("g", (CX0, CZ0 + t, CX0 + t, CZ1 - t)), ("d", (CX1 - t, CZ0 + t, CX1, CZ1 - t))):
        m.box(bone, "cage_base_%s" % nm, x0, CY0 - 0.04, z0, x1, CY0 + 0.12, z1, "iron")
        m.box(bone, "cage_milieu_%s" % nm, x0, 1.2, z0, x1, 1.28, z1, "iron")
        m.box(bone, "cage_haut_%s" % nm, x0, CY1 - 0.04, z0, x1, CY1 + 0.06, z1, "iron")
    # montants d'angle et barreaux
    for i, (x, z) in enumerate(((CX0, CZ0), (CX1, CZ0), (CX0, CZ1), (CX1, CZ1))):
        m.box(bone, "cage_angle_%d" % i, x - 0.045, CY0 - 0.04, z - 0.045, x + 0.045, CY1 + 0.08, z + 0.045, "iron")
    # barreaux : plans decoupes (comme les barreaux vanilla) au milieu de l'epaisseur des ceintures
    ya, yb_ = CY0 + 0.1, CY1 - 0.02
    m.plane_xy(bone, "barreaux_av", CX0 + 0.04, ya, CX1 - 0.04, yb_, CZ1 - t / 2, "cut_bars")
    m.plane_xy(bone, "barreaux_ar", CX0 + 0.04, ya, CX1 - 0.04, yb_, CZ0 + t / 2, "cut_bars", flip=True)
    m.plane_zy(bone, "barreaux_g", CZ0 + 0.04, ya, CZ1 - 0.04, yb_, CX0 + t / 2, "cut_bars", sub=(0.1, 0, 0.9, 1))
    m.plane_zy(bone, "barreaux_d", CZ0 + 0.04, ya, CZ1 - 0.04, yb_, CX1 - t / 2, "cut_bars", sub=(0.1, 0, 0.9, 1), flip=True)
    # dome : barreaux convergents vers la plaque du sommet
    cx, cz = (CX0 + CX1) / 2, (CZ0 + CZ1) / 2
    # pans du dome : plans decoupes en trapeze (barreaux convergents)
    y0d, y1d = CY1 + 0.05, CYD - 0.05
    for nm, (u, n_out, half_w, half_d) in (("av", ((1, 0, 0), (0, 0, 1), (CX1 - CX0) / 2, (CZ1 - CZ0) / 2)),
                                           ("ar", ((-1, 0, 0), (0, 0, -1), (CX1 - CX0) / 2, (CZ1 - CZ0) / 2)),
                                           ("g", ((0, 0, 1), (-1, 0, 0), (CZ1 - CZ0) / 2, (CX1 - CX0) / 2)),
                                           ("d", ((0, 0, -1), (1, 0, 0), (CZ1 - CZ0) / 2, (CX1 - CX0) / 2))):
        n_out = np.array(n_out, float)
        bot = np.array([cx, y0d, cz]) + n_out * (half_d - t / 2)
        topc = np.array([cx, y1d, cz]) + n_out * (half_d - t / 2) * 0.22
        v = topc - bot
        m.sprite(bone, "dome_%s" % nm, tuple((bot + topc) / 2), 2 * half_w - 0.02, float(np.linalg.norm(v)),
                 ja.basis(u, v), "cut_dome")
    m.box(bone, "cage_sommet", cx - 0.17, CYD - 0.06, cz - 0.15, cx + 0.17, CYD + 0.02, cz + 0.15, "iron")
    m.box(bone, "cage_anneau", cx - 0.05, CYD + 0.02, cz - 0.025, cx + 0.05, CYD + 0.16, cz + 0.025, "iron")
    # squelette assis au fond, grand crane tourne vers l'avant, os en tas sur le plancher
    sx, sz = cx - 0.02, cz - 0.08
    yb = CY0 + 0.06
    m.box(bone, "os_bassin", sx - 0.16, yb, sz - 0.2, sx + 0.16, yb + 0.1, sz + 0.02, "bone")
    m.box(bone, "os_colonne", sx - 0.04, yb + 0.1, sz - 0.24, sx + 0.04, yb + 0.42, sz - 0.14, "bone")
    for k in range(2):
        y = yb + 0.16 + k * 0.11
        m.box(bone, "os_cote_%d" % k, sx - 0.17 + 0.03 * k, y, sz - 0.26, sx + 0.17 - 0.03 * k, y + 0.05, sz - 0.04, "bone")
    m.box(bone, "os_crane", sx - 0.17, yb + 0.36, sz - 0.12, sx + 0.17, yb + 0.66, sz + 0.2,
          {"all": "bone", "+z": "skull"}, rot=ja.rot(y=6, x=4))
    m.box(bone, "os_machoire", sx - 0.12, yb + 0.3, sz + 0.0, sx + 0.12, yb + 0.37, sz + 0.18, "bone", rot=ja.rot(y=6))
    for side in (-1, 1):      # jambes allongees vers l'avant sur le plancher
        m.box(bone, "os_jambe_%d" % (side + 1), sx + side * 0.13 - 0.04, yb, sz - 0.02, sx + side * 0.13 + 0.04, yb + 0.07,
              sz + 0.48, {"all": "bone", "-y": None}, rot=ja.rot(y=side * 8))
        m.box(bone, "os_pied_%d" % (side + 1), sx + side * 0.16 - 0.05, yb, sz + 0.42, sx + side * 0.16 + 0.05, yb + 0.1,
              sz + 0.5, {"all": "bone", "-y": None}, rot=ja.rot(y=side * 8))
    for i, (x, z, a_) in enumerate(((cx + 0.32, cz - 0.2, 70), (cx - 0.34, cz + 0.05, -30), (cx + 0.05, cz + 0.33, 10))):
        m.box(bone, "os_epars_%d" % i, x - 0.14, yb, z - 0.03, x + 0.14, yb + 0.06, z + 0.03,
              {"all": "bone", "-y": None}, rot=ja.rot(y=a_))


def lantern(m, bone):
    """Lanterne : chapeau pyramidal, anse, montants de bois, verre lumineux (flicker_0), socle."""
    x, z = LX, 0.0
    yt = BY0 - 0.44
    chain(m, bone, "lanterne_chaine", x, BY0 + 0.02, yt + 0.08, z)
    m.box(bone, "lanterne_anse", x - 0.11, yt + 0.03, z - 0.09, x + 0.11, yt + 0.12, z + 0.09, "iron")
    m.box(bone, "lanterne_chapeau", x - 0.15, yt - 0.04, z - 0.15, x + 0.15, yt + 0.04, z + 0.15, "iron")
    m.box(bone, "lanterne_toit", x - 0.2, yt - 0.11, z - 0.2, x + 0.2, yt - 0.04, z + 0.2, "beam_h")
    yb = yt - 0.6
    for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
        m.box(bone, "lanterne_montant_%d" % i, x + dx * 0.17 - 0.035, yb + 0.06, z + dz * 0.17 - 0.035,
              x + dx * 0.17 + 0.035, yt - 0.11, z + dz * 0.17 + 0.035, "beam_v")
    m.box(bone, "lanterne_socle", x - 0.2, yb, z - 0.2, x + 0.2, yb + 0.08, z + 0.2, "beam_h")
    m.box(bone, "lanterne_pied", x - 0.12, yb - 0.05, z - 0.12, x + 0.12, yb, z + 0.12, "iron")
    fl = m.bone("flicker_0", parent=bone, pivot=(x, (yb + yt) / 2 - 0.05, z))
    m.box(fl, "glow_verre", x - 0.15, yb + 0.08, z - 0.15, x + 0.15, yt - 0.11, z + 0.15, "glow_lantern")
    m.fx("fx_flame_0", (x, yt + 0.06, z))


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(7)
    # --- potence : socle de pierre, poteau, poutre, jambe de force, ferrures
    m.box(r, "socle", -1.46, 0.0, -0.33, -0.8, 0.42, 0.33, "block")
    m.box(r, "socle_mousse", -1.48, 0.38, -0.35, -1.05, 0.45, 0.1, "moss")
    m.beam(r, "poteau", -1.3, 0.42, -0.18, -0.96, BY0, 0.18)
    m.beam(r, "poutre", -1.5, BY0, -0.17, 1.82, BY1, 0.17)
    with m.prop("jambe_force"):
        ja.rope_line(m, r, "jambe_force", (-1.1, 2.32, 0.012), (-0.24, BY0 + 0.12, 0.012), th=0.21, mat="beam_h", n=1)
    m.box(r, "ferrure", HX - 0.12, BY0 - 0.05, -0.2, HX + 0.12, BY1 + 0.04, 0.2, "iron")
    m.box(r, "ferrure_lanterne", LX - 0.08, BY0 - 0.04, -0.19, LX + 0.08, BY1 + 0.03, 0.19, "iron")
    # --- mousse sur la poutre et le poteau, lianes pendantes (ondulent)
    m.box(r, "mousse_poutre_0", -1.0, BY1 - 0.02, -0.19, -0.35, BY1 + 0.06, 0.19, "moss")
    m.box(r, "mousse_poutre_1", 0.55, BY1 - 0.02, -0.19, 1.15, BY1 + 0.05, 0.19, "moss")
    m.plane_xy(r, "mousse_poteau", -1.32, 2.2, -0.94, 3.25, 0.18 + 2 * P, "cut_moss")
    w0 = m.bone("wave_0", pivot=(-0.62, BY0, 0.17 + 2 * P))
    m.plane_xy(w0, "liane_0", -0.85, BY0 - 0.7, -0.45, BY0 + 0.04, 0.17 + 2 * P, "cut_moss", flip=True)
    w1 = m.bone("wave_1", pivot=(0.85, BY0, 0.17 + 3 * P))
    ja.vine(m, w1, "liane_1", (0.85, BY0 + 0.02, 0.17 + 3 * P), 0.85, 0.24)
    ja.vine(m, r, "liane_2", (-1.3 - 2 * P, 3.0, 0.05), 1.4, 0.24, axis="x")
    # --- cage suspendue (sway_0) et lanterne (sway_1)
    sw = m.bone("sway_0", pivot=(HX, BY0 - 0.05, 0.0))
    m.box(sw, "crochet", HX - 0.03, BY0 - 0.2, -0.05, HX + 0.03, BY0 - 0.04, 0.05, "iron")
    chain(m, sw, "chaine", HX, BY0 - 0.18, CYD + 0.12)
    cage(m, sw, rng)
    sl = m.bone("sway_1", pivot=(LX, BY0, 0.0))
    lantern(m, sl)
    # --- vegetation au pied
    ja.fern(m, r, "fougere_g", (-1.75, 0.0, 0.35), n=7, L=1.15, W=0.42, rng=rng)
    ja.fern(m, r, "fougere_d", (1.45, 0.0, 0.25), n=7, L=1.2, W=0.42, rng=rng)
    ja.fern(m, r, "fougere_c", (-0.6, 0.0, 0.45), n=4, L=0.6, W=0.28, rng=rng)
    for i, (x, z) in enumerate(((-0.95, 0.5), (0.9, 0.55), (1.9, 0.4), (-1.9, -0.2))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.3, w=0.4, rng=rng)
    ja.patch(m, r, "sol_g", (-1.2, 0.2), 1.4, 1.1, y=0.02)
    ja.patch(m, r, "sol_d", (1.4, 0.2), 1.3, 1.0, y=0.035, flip=True)
    ja.rock(m, r, "caillou", (-0.55, 0.4), (0.16, 0.07, 0.12), rng)
    m.fx("fx_leaf_0", (1.45, 1.2, 0.25))
    m.collide((-1.46, 0.0, -0.33, -0.8, BY0, 0.33))
    m.collide((-1.5, BY0, -0.17, 1.82, BY1, 0.17))
    m.collide((CX0, CY0 - 0.04, CZ0, CX1, CYD, CZ1))
    return m


def main():
    return ja.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-10, pitch=14)


if __name__ == "__main__":
    main()
