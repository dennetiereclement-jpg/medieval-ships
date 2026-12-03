"""bataille_pieu_defense (1.40.0, groupe K, element modulaire) : pieu de defense (taille dans les cases 14 et 15).

Un gros pieu equarri en bois chaud plante de biais, pointe vers l'avant (contre la cavalerie) : fut a fibres en long,
longue pointe blanchie a 4 facettes (bk.stake, comme les poutres des obstacles de siege), frette de fer rivetee et
ligature de corde sombre ; il sort d'une motte de terre tassee (gradins de terre et de mousse) calee par des
cailloux ; touffes d'herbe jaune-vert, plaque de mousse jaune.
~0.6 x 2 x 1 blocs. Collider : le pied du pieu et sa motte. Pas d'os anime.
    python3 tools/bataille/generate_bataille_pieu_defense.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

NAME = "bataille_pieu_defense"
W = 0.3


def build(seed=0, lean=26.0, yaw=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(30 + seed)
    f, hs = bk.stake(m, r, "pieu", (0.0, -0.38), 2.2, W, top="point", lean=(lean, 0.0), yaw=yaw, wood="wood",
                     tip_mat="tipg", tip_len=0.5, rng=rng)
    bk.band(f, r, "pieu_frette", 0.62, 0.76, W, W)
    f.box(r, "pieu_corde", (-W / 2 - 0.03, 1.08, -W / 2 - 0.03), (W / 2 + 0.03, 1.18, W / 2 + 0.03), "rope")
    # motte de terre tassee au pied (gradins), cailloux
    for k, (sx, sz, h, oz) in enumerate(((0.58, 0.62, 0.08, 0.0), (0.42, 0.46, 0.15, 0.03), (0.28, 0.3, 0.21, 0.06))):
        m.box(r, "motte_%d" % k, -sx / 2, 0.0, -0.38 - sz / 2 + oz, sx / 2, h, -0.38 + sz / 2 + oz,
              {"all": "soil", "+y": "moss" if k == 0 else "soil"})
    for k, (x, z, s, yw) in enumerate(((-0.27, -0.1, 0.13, 20), (0.25, -0.62, 0.11, -15), (0.2, -0.05, 0.1, 40),
                                       (-0.22, -0.66, 0.09, 10))):
        bk.rock(m, r, "caillou_%d" % k, (x + rng.uniform(-0.02, 0.02), z), (s, s * 0.6, s * 0.8), yaw=yw)
    m.collide((-0.3, 0.0, -0.7, 0.3, 1.0, 0.1))
    bk.patch(m, r, "plaque_0", (0.0, -0.2), 0.8, 0.9, y=0.018, mat="cut_patch_yellow", yaw=8)
    for k, (x, z, tall) in enumerate(((-0.28, 0.12, True), (0.27, -0.28, False), (0.05, -0.75, True), (-0.3, -0.45, False))):
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.26, 0.36) if tall else rng.uniform(0.18, 0.24), 0.3, rng,
                tall=tall)
    return m


VARIANTS = [dict()] + [dict(seed=k, lean=26.0 + 0.5 * (k % 3), yaw=(k % 2) * 3.0) for k in range(1, 16)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=False, yaw=-40, pitch=16, max_cubes=120)


if __name__ == "__main__":
    main()
