"""bataille_toile_dechiree (1.39.0, groupe A, 6 couleurs) : toile militaire dechiree (ELEMENT MODULAIRE 26).

Taillee dans les tentes du groupe (memes fonctions de batlib_a, meme toile de la couleur) : deux perches inclinees
(rod) ligaturees au sommet (lash), barre de faite en perche et corde de tension, toile de la couleur tendue entre les
deux perches (trous ourles, lanieres effilochees en bas, bord haut arrache par endroits) qui ondule, doublure
sombre derriere le haut ; piquet et hauban de corde au pied de chaque perche, deux touffes d'herbe.
~2.6 x 2.3 x 0.7 blocs, <= 120 cubes. Os : wave_0 (toile). light 0.
Collisions : les deux perches.
    python3 tools/bataille/generate_bataille_toile_dechiree.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_a as ba  # noqa: E402

P = ba.P
NAME = "bataille_toile_dechiree"
REQUIRED = ("wave_0",)


def build():
    m = ba.Model(NAME)
    r = m.root
    rng = random.Random(26)
    poles = {}
    for nm, a, b in (("g", (-1.12, 0.0, 0.05), (-1.0, 2.2, -0.02)), ("d", (1.14, 0.0, -0.04), (0.98, 2.14, 0.02))):
        poles[nm] = ba.rod(m, r, "perche_%s" % nm, a, b, w=0.16)
    for nm in ("g", "d"):
        bx, fr, L = poles[nm]
        ba.lash(m, m.detail, "ligature_%s" % nm, fr, L, 0.88, w=0.17)
    TG = ba.pole_point(poles["g"][1], poles["g"][2], 0.88)
    TD = ba.pole_point(poles["d"][1], poles["d"][2], 0.88)
    # barre de faite (perche fine posee devant les ligatures) et toile
    ba.rod(m, r, "barre", TG + np.array([-0.08, 0.02, 0.12]), TD + np.array([0.08, 0.02, 0.12]), w=0.08, mat="bark")
    wv = m.bone("wave_0", pivot=tuple((TG + TD) / 2 + np.array([0, -0.03, 0.18])))
    ba.hang_cloth(m, wv, "toile", TG + np.array([0.06, -0.03, 0.19]), TD + np.array([-0.06, -0.03, 0.19]), 1.62,
                  "cut_toile")
    ba.hang_cloth(m, r, "toile_repli", TG + np.array([0.1, 0.0, 0.05]), TD + np.array([-0.1, 0.0, 0.05]), 0.32,
                  "cut_tent_in", sub=(0.1, 0.0, 0.9, 0.4))
    # piquets et haubans
    for k, (nm, sx) in enumerate((("g", -1), ("d", 1))):
        bx, fr, L = poles[nm]
        top = ba.pole_point(fr, L, 0.75)
        st = np.array([sx * 1.32, 0.0, -0.42])
        with m.prop("piquet_%s" % nm):
            ba.rod(m, r, "piquet_%s" % nm, st, st + np.array([-sx * 0.04, 0.26, 0.06]), w=0.07, mat="beam_v")
        ba.rope_line(m, m.detail, "hauban_%s" % nm, st + np.array([0, 0.2, 0.02]), top + np.array([0, 0, -0.08]),
                     th=P * 1.2, n=3)
    ba.patch(m, r, "sol", (0.0, 0.1), 2.6, 0.9, y=0.02, mat="cut_patch_dirt")
    ba.scatter_grass(m, r, "herbe", ((-1.3, 0.25), (1.25, 0.3), (0.2, 0.35)), rng, h=(0.22, 0.36))
    for nm in ("g", "d"):
        bx, fr, L = poles[nm]
        p0 = ba.pole_point(fr, L, 0.0)
        m.collide((p0[0] - 0.1, 0.0, p0[2] - 0.1, p0[0] + 0.1, 2.0, p0[2] + 0.1))
    return m


def main():
    return ba.finish(build(), light=0, required=REQUIRED, yaw=-14, pitch=14, zoom=0.66, icon_zoom=0.66,
                     max_cubes=120)


if __name__ == "__main__":
    main()
