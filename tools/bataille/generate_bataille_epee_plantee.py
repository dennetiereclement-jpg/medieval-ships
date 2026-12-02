"""bataille_epee_plantee (1.39.0, groupe D, element modulaire) : epee plantee dans le sol.

L'epee de la tombe de soldat (case 17 de bataille.png) : lame d'acier a deux pans enfoncee dans un petit tas de
terre retournee, legerement penchee ; garde de laiton a quillons evases, fusee de cuir, pommeau dore a huit pans ;
deux touffes d'herbe et un caillou au pied. ~0.4 x 1.6 x 0.3 blocs. Aucune animation.
    python3 tools/bataille/generate_bataille_epee_plantee.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_epee_plantee"


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(28)
    top = bd.mound(m, r, "terre", [(0.0, 0.0, 0.26, 0.21, 0.13)], 281, cell=0.125, step=P, rough=0.02, moss=0.15,
                   clods=3, mosses=1)
    y = top(0.0, 0.0)
    bd.sword(m, r, "epee", (0.0, y, 0.0), yaw=8.0, tilt=(-4.0, 5.0), blade=0.92, bury=y - 0.025)
    bd.grass(m, m.detail, "herbe_0", (0.2, 0.0, 0.1), h=0.22, w=0.26, rng=rng)
    bd.grass(m, m.detail, "herbe_1", (-0.18, 0.0, -0.12), h=0.18, w=0.22, rng=rng, mat="cut_grass_tall")
    bd.rock(m, m.detail, "caillou", (0.12, 0.2), (0.09, 0.06, 0.07), rng=rng)
    m.collide((-0.12, 0.0, -0.1, 0.12, 1.55, 0.1))
    return m


def main():
    return bd.finish(build(), light=0, yaw=-25, pitch=18, zoom=1.05, icon_zoom=0.95)


if __name__ == "__main__":
    main()
