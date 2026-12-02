"""bataille_tombe_soldat (1.39.0, groupe D) : tombe de soldat (case 17 de bataille.png).

Monticule de terre retournee ARRONDI et irregulier (colonnes de voxels par pas de 2 px : flancs en mottes de terre,
dessus de terre et de mousse, mottes et plaques de mousse posees de biais) ; une epee plantee dans le haut du
monticule, un peu penchee (lame d'acier a deux pans, garde de laiton, fusee de cuir, pommeau dore) ; a droite un
casque a nasal a moitie enfonce dans la terre, bascule ; grandes herbes a gauche et a droite, touffes et cailloux au
pied, plaques d'herbe irregulieres. ~3 x 2.5 x 2.5 blocs. Aucune animation.
    python3 tools/bataille/generate_bataille_tombe_soldat.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_tombe_soldat"


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(17)
    top = bd.mound(m, r, "tertre", [(-0.1, 0.0, 1.3, 0.95, 0.74), (0.55, 0.12, 0.8, 0.65, 0.6),
                                    (-0.75, -0.1, 0.65, 0.6, 0.55)], 1717, cell=0.25, step=2 * P, rough=0.07,
                   moss=0.08, edge=0.22, clods=20, mosses=10)
    # epee plantee en haut du monticule, penchee vers la gauche
    sx, sz = -0.32, -0.02
    y = top(sx, sz)
    bd.sword(m, r, "epee", (sx, y, sz), yaw=14.0, tilt=(-5.0, 9.0), blade=1.18, bury=y - 0.03)
    # casque a moitie enfonce a droite
    hx, hz = 0.5, 0.1
    bd.helmet(m, r, "casque", (hx, top(hx, hz) - 0.06, hz), yaw=-14.0, tilt=(-20.0, -14.0), s=1.22,
              floor=0.004)
    # grandes herbes, touffes, cailloux, plaques d'herbe
    for i, (x, z, h, mat) in enumerate(((-1.3, 0.05, 0.55, "cut_grass_tall"), (-1.12, -0.42, 0.48, "cut_grass_tall"),
                                        (1.3, -0.1, 0.5, "cut_grass_tall"), (1.15, 0.45, 0.36, "cut_grass_tall"),
                                        (-0.6, 0.98, 0.24, "cut_grass"), (0.3, 1.02, 0.22, "cut_grass"),
                                        (-1.3, 0.62, 0.26, "cut_grass"), (0.95, -0.8, 0.28, "cut_grass"),
                                        (-0.4, -1.0, 0.26, "cut_grass"), (1.45, 0.75, 0.22, "cut_grass"))):
        bd.grass(m, m.detail, "herbe_%d" % i, (x, 0.0, z), h=h, w=h * 0.9, rng=rng, mat=mat)
    for i, (x, z, s) in enumerate(((-1.05, 0.92, (0.2, 0.13, 0.17)), (0.95, 0.95, (0.22, 0.1, 0.16)),
                                   (1.4, 0.35, (0.14, 0.08, 0.12)), (-1.45, -0.3, (0.13, 0.07, 0.11)),
                                   (0.15, 1.12, (0.1, 0.05, 0.08)))):
        bd.rock(m, m.detail, "caillou_%d" % i, (x, z), s, rng=rng)
    bd.patch(m, m.detail, "sol_herbe_0", (-1.0, 0.55), 1.0, 0.8, y=0.01, mat="cut_patch_grass")
    bd.patch(m, m.detail, "sol_herbe_1", (1.0, 0.6), 0.9, 0.7, y=0.01, mat="cut_patch_grass", flip=True)
    bd.patch(m, m.detail, "sol_terre", (0.0, 0.85), 1.6, 0.6, y=0.035, mat="cut_patch_earth")
    # colliders : monticule (deux paliers), epee
    m.collide((-1.2, 0.0, -0.75, 1.1, 0.3, 0.8))
    m.collide((-0.8, 0.3, -0.5, 0.75, 0.55, 0.5))
    m.collide((sx - 0.12, 0.55, sz - 0.1, sx + 0.12, 2.2, sz + 0.1))
    return m


def main():
    return bd.finish(build(), light=0, yaw=-22, pitch=20, zoom=0.8, icon_zoom=0.66)


if __name__ == "__main__":
    main()
