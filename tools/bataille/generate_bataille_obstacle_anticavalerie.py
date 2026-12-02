"""bataille_obstacle_anticavalerie (1.39.0, groupe E) : obstacle anti-cavalerie (case 14 de bataille.png).

Trois croix de grosses poutres equarries posees sur leurs pieds, chaque poutre taillee en pointe blanchie (gradins de
bois taille a vif) au bout haut, bout bas scie clair ; les deux poutres d'une croix decalees en profondeur (mi-bois)
et liees au croisement par deux bandes de corde croisees ; une longue poutre de liaison passe dans les croix du
milieu et de droite et depasse a droite, cassee (bout eclate, echardes). Bouclier rouge a croix d'or (fixe, comme la
reference) appuye contre la croix de droite : planche, cerclage d'acier aux coins coupes, umbo d'or. Plaques de mousse
et de terre, boue rougeatre, cailloux, touffes d'herbe jaune-vert, mottes de mousse.
~5 x 2.5 x 2 blocs. Colliders : chaque croix, la poutre de liaison. Pas d'os anime.
    python3 tools/bataille/generate_bataille_obstacle_anticavalerie.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_e as be  # noqa: E402

NAME = "bataille_obstacle_anticavalerie"
W = 0.3
OFF = 0.09                    # demi-decalage en profondeur des deux poutres d'une croix
# croix : (x, z, rotation, hauteur du croisement, (angle, longueur) poutre A vers la droite, poutre B vers la gauche)
CROSSES = ((-1.75, 0.05, 6.0, 0.9, (38.0, 2.35), (42.0, 2.5)),
           (0.25, -0.05, -8.0, 0.95, (34.0, 2.05), (36.0, 2.4)),
           (1.7, 0.0, 10.0, 1.0, (27.0, 2.62), (43.0, 2.45)))


def xbeam(m, bone, name, C, yawX, sign, ang, L, zoff, rng):
    """Poutre d'une croix : axe dans le plan de la croix (rotation yawX), penchee de ang (sign +1 : le haut vers +x),
    passant par le croisement C (decale de zoff dans la profondeur de la croix), pied au sol."""
    Ry = be._ry(yawX)
    R = Ry @ be._rz(-sign * ang)
    u = R @ np.array([0, 1.0, 0])
    zdir = Ry @ np.array([0, 0, 1.0])
    Cz = np.array(C, float) + zdir * zoff
    t = Cz[1] / u[1]
    base = Cz - u * t
    f, hs = be.stake(m, bone, name, (base[0], base[2]), L, W, top="point", R=R, wood="wood", tip_mat="tipg",
                     tip_len=0.52, rng=rng, bottom="tipg")
    yc = float(np.dot(Cz - f.o, u))
    return f, hs, yc


def build(sh=0.0, gx=0.0, da=0.0, dx=0.0, tl=-15.0, seed=0):
    m = be.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(14)
    jit = random.Random(seed)            # petites variations (search) : rotation des croix, position des cailloux
    for i, (x, z, yaw, yc, (aa, la), (ab, lb)) in enumerate(CROSSES):
        if seed:
            yaw += jit.uniform(-2.0, 2.0)
            aa += jit.uniform(-1.0, 1.0)
            ab += jit.uniform(-1.0, 1.0)
        if i == 1:
            aa += da
        if i == 2:
            x += dx
        C = (x, yc, z)
        fa, hsa, yca = xbeam(m, r, "poutre_%da" % i, C, yaw, 1, aa, la, OFF, rng)
        fb, hsb, ycb = xbeam(m, r, "poutre_%db" % i, C, yaw, -1, ab, lb, -OFF, rng)
        # deux bandes de corde croisees au croisement (chacune enserre les deux poutres)
        ca = fa.box(r, "corde_%da" % i, (-W / 2 - 0.025, yca - 0.075, -W / 2 - 2 * OFF - 0.02),
               (W / 2 + 0.025, yca + 0.075, W / 2 + 0.025), "rope")
        cb = fb.box(r, "corde_%db" % i, (-W / 2 - 0.03, ycb - 0.06 + 0.05, -W / 2 - 0.05),
               (W / 2 + 0.03, ycb + 0.06 + 0.05, W / 2 + 2 * OFF + 0.045), "rope")
        ca.grow_ok = cb.grow_ok = True
        m.collide((x - 0.8, 0.0, z - 0.32, x + 0.8, yc + 0.35, z + 0.32))
    # ---- poutre de liaison : du croisement du milieu, a travers la croix de droite, cassee a droite
    a = np.array([CROSSES[1][0] - 0.4, CROSSES[1][3] - 0.04, CROSSES[1][1] + 0.0])
    b = np.array([2.62 + sh, CROSSES[2][3] + 0.16, CROSSES[2][1] + 0.04])
    d = b - a
    Lc = float(np.linalg.norm(d))
    Rc = be.axis_frame(d)
    fc = be.Frame(m, a, Rc)
    wc = 0.24
    fc.box(r, "liaison", (-wc / 2, 0.0, -wc / 2), (wc / 2, Lc, wc / 2), be.wood_mat("wood", "y", end="split_top"))
    be.splinters(fc, r, "liaison_eclat", Lc, wc, wc, rng, n=4, hmax=0.2)
    m.collide((a[0], min(a[1], b[1]) - 0.12, min(a[2], b[2]) - 0.12, b[0], max(a[1], b[1]) + 0.12, max(a[2], b[2]) + 0.12))
    # ---- bouclier appuye contre la croix de droite (rouge / or, cerclage d'acier, umbo d'or)
    if seed:
        gx += jit.uniform(-0.06, 0.06)
        tl += jit.uniform(-3.0, 3.0)
    Rs = be.rot(y=-14.0, x=tl)
    fs = be.Frame(m, (1.42 + gx, 0.0, 0.76), Rs)
    fs.o[1] = -fs.min_y((0, 0.57, 0.0), (1.0, 1.14, 0.12)) + 0.004
    fs.box(r, "bouclier", (-0.44, 0.04, -0.03), (0.44, 1.10, 0.03), {"all": "steel", "+z": "shield", "-z": "wood_v"})
    for k, sx in enumerate((-1, 1)):
        fs.box(r, "cerclage_%d" % k, (min(sx * 0.5, sx * 0.42), 0.12, -0.04), (max(sx * 0.5, sx * 0.42), 1.02, 0.055), "steel")
    for k, (y0, y1) in enumerate(((0.02, 0.1), (1.06, 1.14))):
        fs.box(r, "cerclage_%d" % (k + 2), (-0.36, y0, -0.04), (0.36, y1, 0.055), "steel")
    for k, (sx, y) in enumerate(((-1, 0.09), (1, 0.09), (-1, 1.07), (1, 1.07))):
        fs.cbox(r, "coin_%d" % k, (sx * 0.405, y, 0.0075), (0.07, 0.17, 0.135), "steel",
                be._rz(45 if sx * (1 if y > 0.5 else -1) < 0 else -45))
    fs.box(r, "umbo", (-0.08, 0.53, 0.015), (0.08, 0.69, 0.085), "gold")
    # ---- sol : plaques, boue, cailloux, mottes de mousse, herbes
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-1.6, 0.35, 1.6, 1.0, "cut_patch_moss", 10), (0.2, 0.25, 1.5, 1.0, "cut_patch_dirt", -8),
                                                  (1.5, 0.4, 1.6, 1.0, "cut_patch_moss", 25), (-0.5, 0.75, 0.9, 0.6, "cut_patch_mud", 15),
                                                  (0.9, -0.55, 1.2, 0.7, "cut_patch_moss", -20), (-2.2, -0.35, 0.9, 0.7, "cut_patch_dirt", 30))):
        be.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.034, 0.05)[k % 3], mat=mat, yaw=yaw)
    for k, (x, z, s, yaw) in enumerate(((-2.45, 0.75, 0.2, 20), (-0.75, 0.62, 0.14, -15), (0.15, 0.8, 0.12, 35),
                                        (0.75, 0.82, 0.16, 0), (2.15, 0.7, 0.18, -25), (2.5, 0.25, 0.12, 10),
                                        (-1.15, -0.5, 0.13, 15), (0.35, -0.75, 0.15, -30), (-0.2, 0.42, 0.1, 40))):
        be.rock(m, r, "caillou_%d" % k, (x + jit.uniform(-0.05, 0.05), z + jit.uniform(-0.05, 0.05)), (s, s * 0.6, s * 0.8),
                yaw=yaw)
    for k, (x, z, s) in enumerate(((-2.3, 0.45, 0.26), (-0.95, 0.4, 0.22), (0.55, 0.45, 0.24), (2.3, -0.2, 0.22))):
        m.box(r, "motte_%d" % k, x - s / 2, 0.0, z - s / 2.6, x + s / 2, 0.07 + 0.01 * k, z + s / 2.6, {"all": "soil", "+y": "moss"})
    for k, (x, z, tall) in enumerate(((-2.55, 0.2, True), (-2.0, 0.6, False), (-1.05, 0.7, True), (-0.35, 0.3, True),
                                      (0.5, 0.75, False), (1.2, 0.95, True), (2.0, 0.45, True), (2.6, 0.6, True),
                                      (-1.4, -0.45, True), (-0.1, -0.6, True), (1.4, -0.5, False), (2.45, -0.4, True))):
        be.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.3, 0.46) if tall else rng.uniform(0.2, 0.28), 0.42, rng,
                tall=tall)
    for k, (x, z, yaw) in enumerate(((-0.6, 0.55, 20), (1.85, 0.75, -10))):
        m.plane(dt, "fleurs_%d" % k, (x, 0.094, z), (0.24, 0.18), "cut_flowers", be._ry(yaw))
    return m


VARIANTS = [dict()] + [dict(seed=k) for k in range(1, 40)]


def main():
    m, _v = be.search(build, VARIANTS)
    return be.finish(m, light=0, variant=False, yaw=-8, pitch=16)


if __name__ == "__main__":
    main()
