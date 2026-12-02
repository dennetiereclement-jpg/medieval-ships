"""bataille_bobine_corde (1.40.0, groupe F, element modulaire) : bobine de corde (cases 01 et 03).

La bobine des trebuchets (meme fonction batlib_f.spool, memes textures) couchee sur deux cales de bois : flasques
octogonales en planches, tambour garni de spires de corde, axe de fer qui depasse ; le bout de la corde deroule
tombe au sol et forme une petite boucle ; cales de pierre, touffes d'herbe.
~1 x 1 x 1 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_bobine_corde.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_f as bf  # noqa: E402

P = bf.P
NAME = "bataille_bobine_corde"
REQUIRED = ()
R_ = 0.38


def build():
    m = bf.Model(NAME)
    r = m.root
    rng = random.Random(26)
    cy = 0.505
    bf.spool(m, r, "bobine", (0.0, cy, -0.04), r=R_, length=0.78, axis="x")
    for i, x in enumerate((-0.3, 0.3)):            # cales sous les flasques
        for k, z in enumerate((-0.36, 0.28)):
            m.box(r, "cale_%d%d" % (i, k), x - 0.07, 0.0, z - 0.07, x + 0.07, 0.18, z + 0.07, "beam_g")
    # bout de corde deroule : descend du tambour au sol puis petite boucle
    bf.rope_line(m, m.detail, "bout", (0.12, cy - 0.2, 0.24), (0.18, 0.06, 0.42), th=1.5 * P, n=1)
    loop = [(0.18, 0.05, 0.42), (0.42, 0.075, 0.46), (0.48, 0.055, 0.3), (0.3, 0.08, 0.22), (0.24, 0.06, 0.36)]
    for i in range(len(loop) - 1):
        bf.rope_line(m, m.detail, "boucle_%d" % i, loop[i], loop[i + 1], th=1.5 * P, n=1)
    bf.rock(m, m.detail, "caillou_0", (-0.45, 0.32), (0.12, 0.07, 0.1), yaw=20.0, mat="block_g")
    bf.rock(m, m.detail, "caillou_1", (0.42, -0.4), (0.1, 0.06, 0.09), yaw=-35.0, mat="block")
    for i, (x, z, s, k) in enumerate(((-0.42, -0.42, 0.24, "grass_a"), (0.48, -0.1, 0.22, "grass_b"), (-0.3, 0.45, 0.2, "grass_c"))):
        bf.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    m.collide((-0.45, 0.0, -0.45, 0.45, 0.9, 0.38))
    return m


def main():
    return bf.finish(build(), light=0, required=REQUIRED, variants=bf.PLAIN, yaw=-30, pitch=20, max_cubes=120)


if __name__ == "__main__":
    main()
