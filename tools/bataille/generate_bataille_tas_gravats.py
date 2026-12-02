"""bataille_tas_gravats (1.39.0, groupe C, element modulaire) : tas de gravats (taille dans les ruines des cases 8 et 10).

Tas de blocs de pierre arraches aux murs (memes pierres biseautees, memes fonctions que la ruine de batiment et le mur
effondre) : un lit de gros blocs irreguliers, une seconde assise, un bloc pose de travers au sommet, deux blocs tombes
au pied, eclats, mousse et herbes. <= 120 cubes. ~2.0 x 0.9 x 1.6 blocs. Pas d'animation.
    python3 tools/bataille/generate_bataille_tas_gravats.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_c as bc  # noqa: E402

P = bc.P
NAME = "bataille_tas_gravats"
REQUIRED = ()


def build():
    m = bc.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(25)
    low = [m.box(r, "bloc_0", -0.95, 0.0, -0.5, -0.3, 0.42, 0.2, "rock"),
           m.box(r, "bloc_1", -0.3, 0.0, -0.6, 0.36, 0.5, 0.1, "rock_moss"),
           m.box(r, "bloc_2", 0.36, 0.0, -0.44, 0.9, 0.36, 0.26, "rock"),
           m.box(r, "bloc_3", -0.62, 0.0, 0.2, 0.08, 0.3, 0.62, "rock"),
           m.box(r, "bloc_4", 0.08, 0.0, 0.1, 0.56, 0.26, 0.5, "rock")]
    mid = [m.box(r, "assise_0", -0.62, 0.42, -0.44, 0.02, 0.8, 0.06, "rock"),
           m.box(r, "assise_1", 0.02, 0.5, -0.5, 0.42, 0.78, -0.08, "rock_moss")]
    bc.fallen_block(m, "bloc_haut", (-0.12, 0.8, -0.2), (0.44, 0.24, 0.34), yaw=24, tilt=0, mat="rock")
    bc.fallen_block(m, "bloc_tombe", (0.74, 0.0, 0.56), (0.36, 0.26, 0.32), yaw=-28, tilt=8, mat="rock")
    bc.fallen_block(m, "bloc_tombe", (-0.86, 0.0, 0.58), (0.3, 0.22, 0.28), yaw=18, tilt=-7, mat="rock_moss")
    bc.fallen_block(m, "bloc_tombe", (0.3, 0.26, 0.34), (0.28, 0.2, 0.24), yaw=-14, tilt=9, mat="rock")
    bc.fallen_block(m, "bloc_tombe", (0.66, 0.36, -0.12), (0.26, 0.2, 0.26), yaw=33, tilt=-6, mat="rock")
    bc.fallen_block(m, "bloc_tombe", (-0.32, 0.3, 0.44), (0.24, 0.18, 0.22), yaw=-40, tilt=5, mat="rock")
    bc.fallen_block(m, "bloc_tombe", (0.2, 0.0, -0.78), (0.3, 0.2, 0.22), yaw=12, tilt=6, mat="rock")
    for b in (low[0], low[2]):
        bc.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P, cover=rng.uniform(0.5, 0.8), over=P / 2, sides=("+z",),
                    fr=0.2, frb=d)
    bc.debris(m, d, "eclat", ((-0.98, 0.32), (-0.35, 0.74), (0.3, 0.7), (0.96, 0.05), (0.62, -0.62), (-0.7, -0.66),
                              (0.05, 0.74, 0.12), (-0.98, -0.2, 0.14)), rng, size=(0.1, 0.2))
    bc.grass(m, d, "herbe", ((-0.98, 0.65), (0.98, 0.42), (0.2, -0.7)), rng)
    bc.grass(m, d, "herbe_haute", ((0.92, -0.35, 0.4), (-0.4, 0.75, 0.32)), rng, mats=("tall_0", "tall_1"))
    m.collide((-0.95, 0.0, -0.6, 0.9, 0.42, 0.62))
    m.collide((-0.62, 0.42, -0.5, 0.42, 0.8, 0.06))
    return m


def main():
    return bc.finish(build(), light=0, required=REQUIRED, variants=False, yaw=-24, pitch=22, max_cubes=120)


if __name__ == "__main__":
    main()
