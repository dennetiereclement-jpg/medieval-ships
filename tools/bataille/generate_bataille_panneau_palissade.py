"""bataille_panneau_palissade (1.40.0, groupe K, element modulaire) : panneau de palissade (taille dans la case 15).

Un troncon de la palissade de camp : cinq pieux ronds serres (memes futs, memes pointes claires a 8 facettes, memes
frettes de fer rivetees que bataille_palissade_camp, fonction bk.palisade), planches sombres derriere les jours,
quelques pierres taillees claires au pied (bk.stone_pile), touffes d'herbe jaune-vert, plaque de mousse.
~2 x 2.6 x 0.6 blocs. Colliders : chaque pieu. Pas d'os anime.
    python3 tools/bataille/generate_bataille_panneau_palissade.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

NAME = "bataille_panneau_palissade"
STAKES = [
    (-0.84, 2.3, 0.36, 1.0, 1.5, 0, "log", 0.0),
    (-0.42, 2.58, 0.36, -1.0, 0.0, 2, "rlog", 0.02),
    (0.0, 2.44, 0.38, 0.0, 0.0, 0, "log", 0.0),
    (0.42, 2.62, 0.34, 1.0, 0.0, -2, "log", -0.02),
    (0.84, 2.26, 0.36, 0.0, -1.5, 0, "rlog", 0.0),
]


def build(seed=0, dz=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(29 + seed)
    stakes = [(x, h, w, ax, az, yaw, wood, z + (dz if i % 2 else 0.0)) for i, (x, h, w, ax, az, yaw, wood, z) in enumerate(STAKES)]
    bk.palisade(m, r, "pieu", stakes, bands=((0.48, 0.62), (1.52, 1.66)), rng=rng)
    pts = [(-0.55, 0.4, 0.3, 0.22, 0.24, 10.0), (0.18, 0.42, 0.26, 0.16, 0.22, -14.0), (0.66, 0.4, 0.22, 0.14, 0.2, 22.0),
           (-0.25, 0.48, 0.16, 0.1, 0.14, 35.0)]
    if seed:
        pts = [(p[0] + rng.uniform(-0.02, 0.02),) + tuple(p[1:5]) + (p[5] + rng.uniform(-5, 5),) for p in pts]
    bk.stone_pile(m, r, "pierre", pts, rng)
    bk.patch(m, r, "plaque_0", (0.0, 0.42), 1.8, 0.5, y=0.018, mat="cut_patch_moss", yaw=6)
    for k, (x, z, tall) in enumerate(((-0.98, 0.32, True), (-0.12, 0.4, False), (0.4, 0.36, True), (0.98, 0.3, False),
                                      (-0.6, -0.3, True), (0.55, -0.3, True))):
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.28, 0.4) if tall else rng.uniform(0.18, 0.24), 0.34, rng,
                tall=tall)
    return m


VARIANTS = [dict()] + [dict(seed=k) for k in range(1, 16)] + [dict(seed=k, dz=0.02) for k in range(8)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=False, yaw=-18, pitch=14, max_cubes=120)


if __name__ == "__main__":
    main()
