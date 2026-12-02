"""bataille_fosse_commune (1.39.0, groupe D) : fosse commune (case 18 de bataille.png).

Long monticule de terre retournee a deux bosses (colonnes de voxels arrondies et irregulieres, face avant RAIDE en
falaise de mottes, dessus de terre et de mousse, creux entre les bosses) ; une croix de bois plantee sur chaque bosse (montant et bras
de planches, clou de laiton au croisement, terre tassee au pied) ; fleches plantees de biais dans la terre et autour
(grands empennages blancs et rouges) ;
un gros bloc de pierre et un caillou devant a gauche, ossements epars, plaque de mousse devant, grandes herbes.
~4.5 x 2.2 x 3 blocs. Aucune animation.
    python3 tools/bataille/generate_bataille_fosse_commune.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_d as bd  # noqa: E402

P = bd.P
NAME = "bataille_fosse_commune"


def build():
    m = bd.Model(NAME)
    r = m.root
    rng = random.Random(18)
    top = bd.mound(m, r, "fosse", [(-0.82, -0.05, 1.18, 0.95, 0.92), (0.88, 0.0, 1.12, 0.9, 0.86),
                                   (0.02, -0.1, 0.65, 0.65, 0.5)], 1818, cell=0.25, step=2 * P, rough=0.07,
                   moss=0.08, edge=0.2, clods=24, mosses=12, dips=((0.05, 0.25, 0.45, 0.12),), steep_front=7)
    # croix de bois sur les deux bosses
    for i, (x, z, H, yaw, tilt) in enumerate(((-0.75, -0.12, 1.3, 4.0, (-3.0, 4.0)), (0.9, -0.05, 1.22, -8.0, (2.0, -6.0)))):
        y = top(x, z)
        bd.wood_cross(m, r, "croix_%d" % i, (x, y, z), H=H, arm=0.72, yaw=yaw, tilt=tilt, w=0.17, d=0.13, heap=True)
    # fleches plantees (base sur le sol ou sur la terre)
    for i, (x, z, yaw, lean, L) in enumerate(((-2.0, 0.25, 10.0, 32.0, 0.95), (-1.32, -0.55, -30.0, 6.0, 0.5),
                                             (-0.05, -0.35, 60.0, -18.0, 0.75), (1.5, -0.6, -20.0, -16.0, 0.6),
                                             (1.95, 0.1, 15.0, -34.0, 0.9), (1.12, 0.42, 80.0, -20.0, 0.62))):
        bd.arrow(m, m.detail, "fleche_%d" % i, (x, top(x, z), z), yaw=yaw, lean=lean, L=L,
                 fletch="cut_fletch_r" if i % 2 else "cut_fletch", fs=1.55)
    # bloc de pierre, caillou, ossements
    bd.rock(m, r, "bloc", (-1.62, 0.95), (0.46, 0.34, 0.4), rng=rng, yaw=-14.0)
    bd.rock(m, m.detail, "caillou_0", (-1.05, 1.12), (0.22, 0.12, 0.17), rng=rng)
    bd.rock(m, m.detail, "caillou_1", (1.75, 0.85), (0.14, 0.08, 0.12), rng=rng)
    for i, (x, z, L, a) in enumerate(((-0.35, 1.08, 0.22, 30), (0.2, 1.2, 0.18, -50), (0.55, 1.02, 0.14, 75),
                                      (-0.05, 1.25, 0.12, 10))):
        with m.prop("os_%d" % i):
            m.box(m.detail, "os_%d" % i, x - L / 2, 0.0, z - 0.025, x + L / 2, 0.045, z + 0.025, "bone",
                  rot=bd.rot(y=a))
    # herbes, plaques
    for i, (x, z, h, mat) in enumerate(((-1.75, -0.2, 0.5, "cut_grass_tall"), (-1.45, 0.55, 0.36, "cut_grass_tall"),
                                        (1.85, -0.45, 0.45, "cut_grass_tall"), (1.55, 0.75, 0.42, "cut_grass_tall"),
                                        (0.75, 1.05, 0.3, "cut_grass_tall"), (-0.65, 1.1, 0.26, "cut_grass"),
                                        (0.25, -1.05, 0.3, "cut_grass"), (-1.1, -1.0, 0.28, "cut_grass"),
                                        (1.0, -0.98, 0.26, "cut_grass"), (2.15, 0.45, 0.24, "cut_grass"),
                                        (-2.15, -0.35, 0.26, "cut_grass"), (0.05, 0.9, 0.22, "cut_grass"))):
        bd.grass(m, m.detail, "herbe_%d" % i, (x, 0.0, z), h=h, w=h * 0.9, rng=rng, mat=mat)
    bd.patch(m, m.detail, "mousse_devant", (0.1, 1.05), 1.9, 0.75, y=0.01, mat="cut_patch_grass")
    bd.patch(m, m.detail, "sol_g", (-1.6, 0.4), 0.9, 1.1, y=0.03, mat="cut_patch_earth")
    bd.patch(m, m.detail, "sol_d", (1.7, 0.3), 0.9, 1.0, y=0.03, mat="cut_patch_grass", flip=True)
    # colliders : monticule, croix, bloc
    m.collide((-1.9, 0.0, -0.85, 1.9, 0.3, 0.85))
    m.collide((-1.5, 0.3, -0.6, -0.1, 0.75, 0.55))
    m.collide((0.2, 0.3, -0.6, 1.55, 0.7, 0.55))
    for x, z in ((-0.75, -0.12), (0.9, -0.05)):
        m.collide((x - 0.1, 0.6, z - 0.08, x + 0.1, 2.15, z + 0.08))
    m.collide((-1.88, 0.0, 0.73, -1.36, 0.36, 1.17))
    return m


def main():
    return bd.finish(build(), light=0, yaw=-20, pitch=20, zoom=0.72, icon_zoom=0.62)


if __name__ == "__main__":
    main()
