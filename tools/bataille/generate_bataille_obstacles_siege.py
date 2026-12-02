"""bataille_obstacles_siege (1.40.0, groupe K) : obstacles de siege (case 14 de siege.png).

Une rangee de cinq croix de poutres equarries en bois chaud, chaque poutre taillee en pointe blanchie (gradins de bois
taille a vif, bout presque blanc) en haut et sciee net en bas (bout clair) ; les deux poutres d'une croix decalees en
profondeur et liees au croisement par une ligature de corde sombre et une ferrure ; les croix alternent un peu en
profondeur et en orientation, si bien que les pointes des croix voisines se croisent comme sur la planche. Plaques de mousse jaune-vert, cailloux, touffes d'herbe.
~6 x 2 x 2 blocs. Colliders : chaque croix. Pas d'os anime.
    python3 tools/bataille/generate_bataille_obstacles_siege.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

NAME = "bataille_obstacles_siege"
W = 0.28                      # section des poutres
OFF = 0.08                    # demi-decalage en profondeur des deux poutres d'une croix
# croix : (x, z, rotation, hauteur du croisement, (angle, longueur) poutre A vers la droite, poutre B vers la gauche)
CROSSES = ((-2.32, 0.14, 9.0, 0.98, (40.0, 2.42), (38.0, 2.32)),
           (-1.16, -0.16, -8.0, 1.02, (37.0, 2.36), (41.0, 2.46)),
           (0.0, 0.12, 7.0, 0.96, (41.0, 2.4), (39.0, 2.4)),
           (1.16, -0.14, -10.0, 1.0, (38.0, 2.3), (40.0, 2.44)),
           (2.32, 0.15, 8.0, 0.97, (39.0, 2.44), (37.0, 2.36)))


def xbeam(m, bone, name, C, yawX, sign, ang, L, zoff, rng):
    """Poutre d'une croix : axe dans le plan de la croix (rotation yawX), penchee de ang (sign +1 : le haut vers +x),
    passant par le croisement C (decale de zoff dans la profondeur de la croix), pied au sol, bout bas scie."""
    Ry = bk._ry(yawX)
    R = Ry @ bk._rz(-sign * ang)
    u = R @ np.array([0, 1.0, 0])
    zdir = Ry @ np.array([0, 0, 1.0])
    Cz = np.array(C, float) + zdir * zoff
    t = Cz[1] / u[1]
    base = Cz - u * t
    f, hs = bk.stake(m, bone, name, (base[0], base[2]), L, W, top="point", R=R, wood="wood", tip_mat="tipg",
                     tip_len=0.46, rng=rng, bottom="wood_end")
    yc = float(np.dot(Cz - f.o, u))
    return f, hs, yc


def build(seed=0, da=0.0, dz=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(14)
    jit = random.Random(seed)
    for i, (x, z, yaw, yc, (aa, la), (ab, lb)) in enumerate(CROSSES):
        if seed:
            yaw += jit.uniform(-2.0, 2.0)
            aa += jit.uniform(-1.0, 1.0)
            ab += jit.uniform(-1.0, 1.0)
        aa += da * (i % 2)
        z += dz * (1 if i % 2 else -1)
        C = (x, yc, z)
        fa, hsa, yca = xbeam(m, r, "poutre_%da" % i, C, yaw, 1, aa, la, OFF, rng)
        fb, hsb, ycb = xbeam(m, r, "poutre_%db" % i, C, yaw, -1, ab, lb, -OFF, rng)
        # ligature de corde (enserre les deux poutres) et ferrure en travers devant
        ca = fa.box(r, "corde_%da" % i, (-W / 2 - 0.025, yca - 0.07, -W / 2 - 2 * OFF - 0.02),
                    (W / 2 + 0.025, yca + 0.07, W / 2 + 0.025), "rope")
        cb = fb.box(r, "corde_%db" % i, (-W / 2 - 0.03, ycb - 0.055 + 0.05, -W / 2 - 0.05),
                    (W / 2 + 0.03, ycb + 0.055 + 0.05, W / 2 + 2 * OFF + 0.045), "rope")
        ca.grow_ok = cb.grow_ok = True
        fa.box(r, "ferrure_%d" % i, (-0.07, yca - 0.15, W / 2 + 0.02), (0.07, yca + 0.15, W / 2 + 0.06), "iron")
        m.collide((x - 0.85, 0.0, z - 0.3, x + 0.85, yc + 0.45, z + 0.3))
    # ---- sol : plaques jaune-vert et mousse, cailloux, herbes
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-2.4, 0.55, 1.3, 0.7, "cut_patch_yellow", 10),
                                                  (-0.9, 0.62, 1.4, 0.6, "cut_patch_moss", -8),
                                                  (0.5, 0.58, 1.5, 0.7, "cut_patch_yellow", 25),
                                                  (1.9, 0.6, 1.3, 0.6, "cut_patch_yellow", -20),
                                                  (-1.6, -0.55, 1.2, 0.6, "cut_patch_dirt", 30),
                                                  (1.2, -0.6, 1.4, 0.6, "cut_patch_moss", 12),
                                                  (2.9, 0.1, 0.6, 0.5, "cut_patch_yellow", 40))):
        bk.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.034, 0.05)[k % 3], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((-2.85, 0.6, 0.14, 20), (-1.5, 0.72, 0.12, -15), (-0.35, 0.8, 0.1, 35),
                                        (0.85, 0.82, 0.13, 0), (2.4, 0.78, 0.12, -25), (3.0, -0.3, 0.1, 10),
                                        (-0.7, -0.7, 0.12, 15))):
        bk.rock(m, r, "caillou_%d" % k, (x + jit.uniform(-0.04, 0.04), z), (s, s * 0.6, s * 0.8), yaw=yaw)
    for k, (x, z, tall) in enumerate(((-3.05, 0.25, True), (-2.6, 0.75, False), (-1.75, 0.55, True), (-0.55, 0.62, True),
                                      (0.3, 0.8, False), (1.45, 0.7, True), (2.0, 0.85, False), (2.95, 0.55, True),
                                      (-2.2, -0.5, True), (-0.3, -0.62, True), (0.6, -0.6, False), (2.6, -0.5, True))):
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.28, 0.42) if tall else rng.uniform(0.18, 0.26), 0.4, rng,
                tall=tall)
    for k, (x, z, yaw) in enumerate(((-1.2, 0.85, 20), (1.7, 0.92, -10))):
        m.plane(dt, "fleurs_%d" % k, (x, 0.094, z), (0.24, 0.18), "cut_flowers", bk._ry(yaw))
    return m


VARIANTS = [dict()] + [dict(seed=k) for k in range(1, 30)] + [dict(seed=k, da=0.6, dz=0.02) for k in range(10)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=False, yaw=-8, pitch=16)


if __name__ == "__main__":
    main()
