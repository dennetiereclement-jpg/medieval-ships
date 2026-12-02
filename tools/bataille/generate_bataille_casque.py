"""bataille_casque (1.39.0, groupe D, element modulaire) : casque abandonne.

Le casque de la tombe de soldat (case 17 de bataille.png) pose au sol, bascule sur le cote : casque a nasal en
acier sombre (calotte en trois gradins, bandes de renfort claires rivetees croisees, bandeau), visiere aux fentes
noires et joues de laiton, interieur sombre visible dessous ; deux touffes d'herbe et un caillou. ~0.6 x 0.5 x 0.6
blocs. Aucune animation.
    python3 tools/bataille/generate_bataille_casque.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_casque"


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(29)
    bd.helmet(m, r, "casque", (0.0, 0.06, 0.0), yaw=-12.0, tilt=(-22.0, -9.0), s=1.0)
    bd.grass(m, m.detail, "herbe_0", (-0.27, 0.0, -0.18), h=0.2, w=0.24, rng=rng)
    bd.grass(m, m.detail, "herbe_1", (0.28, 0.0, 0.12), h=0.16, w=0.2, rng=rng, mat="cut_grass_tall")
    bd.rock(m, m.detail, "caillou", (-0.2, 0.24), (0.08, 0.05, 0.07), rng=rng)
    bd.patch(m, m.detail, "terre", (0.0, 0.02), 0.62, 0.55, y=0.012, mat="cut_patch_earth")
    m.collide((-0.25, 0.0, -0.25, 0.25, 0.42, 0.25))
    return m


def main():
    return bd.finish(build(), light=0, yaw=-28, pitch=24, zoom=1.0, icon_zoom=0.9)


if __name__ == "__main__":
    main()
