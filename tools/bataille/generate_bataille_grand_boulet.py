"""bataille_grand_boulet (1.40.0, groupe F, element modulaire) : grand boulet en pierre (cases 02 et 13).

Le boulet du trebuchet (meme fonction batlib_f.stone_ball, memes textures : noyau et trois dalles croisees de
tailles differentes, pierre grise taillee, mousse jaune-vert) pose au sol et un peu tourne, enfonce dans une petite
cuvette de terre (mottes basses, jamais une plateforme) ; eclats de pierre projetes, cailloux, touffes d'herbe.
~0.9 x 0.9 x 0.9 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_grand_boulet.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

P = bf.P
NAME = "bataille_grand_boulet"
REQUIRED = ()
D = 0.86


def build():
    m = bf.Model(NAME)
    r = m.root
    rng = random.Random(22)
    bf.stone_ball(m, r, "boulet", (0.0, D / 2 + 0.002, 0.0), D, mats=("ball_d", "ball", "ball_moss"), R=bf.ry(17.0),
                  ground=True)
    # cuvette : mottes de terre basses autour du pied
    for i, (x, z, sx, sz, h, yaw) in enumerate(((0.42, 0.18, 0.2, 0.14, 0.045, 20), (-0.4, -0.2, 0.22, 0.14, 0.05, -15),
                                                 (0.1, 0.44, 0.18, 0.12, 0.045, 60), (-0.22, 0.38, 0.14, 0.1, 0.04, 35),
                                                 (0.3, -0.38, 0.16, 0.12, 0.05, -40))):
        bf.rbox(m, r, "motte_%d" % i, (x, h / 2, z), (sx, h, sz), "soil", bf.ry(yaw), ground=True)
    # eclats de pierre et cailloux
    for i, (x, z, s, yaw, mat) in enumerate(((0.62, -0.05, 0.12, 25, "block_g"), (-0.58, 0.22, 0.1, -30, "block"),
                                              (0.2, 0.62, 0.08, 10, "block_g"), (-0.32, -0.55, 0.09, 50, "ball"))):
        bf.rock(m, m.detail, "eclat_%d" % i, (x, z), (s, s * 0.6, s * 0.8), yaw=yaw, mat=mat)
    for i, (x, z, s, k) in enumerate(((-0.5, 0.45, 0.26, "grass_a"), (0.55, 0.42, 0.22, "grass_b"), (0.45, -0.5, 0.24, "grass_c"))):
        bf.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    m.collide((-0.43, 0.0, -0.43, 0.43, D, 0.43))
    return m


def main():
    return bf.finish(build(), light=0, required=REQUIRED, variants=bf.PLAIN, yaw=-28, pitch=20, max_cubes=120)


if __name__ == "__main__":
    main()
