"""bataille_charrette_renversee (1.39.0, groupe B) : charrette renversee (stock) (case 02).

Caisse bachee en tonneau (voute de planches) couchee sur le flanc, en DIAGONALE : bout gauche avant pres du sol,
bout droit arriere releve et pose sur le tas de marchandises ; douze douelles dorees de longueurs inegales (bouts
casses), trois cercles de fer, fond de planches a droite ; au bout gauche, la grande roue a rayons (batlib_b.wheel)
vue dans l'ouverture ; a droite, caisses empilees (une eventree) et deux tonneaux ; a gauche, coffre rouge cercle de
fer et baton ; devant, bloc de farine, sac, marchandises renversees (pommes, carottes, choux, fromages), cailloux,
touffes d'herbe. ~4.5 x 2.2 x 3 blocs. Os : fx_cartsmoke_0, fx_cartsmoke_1 (fumee seulement si cartSmoke).
    python3 tools/bataille/generate_bataille_charrette_renversee.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_b as bb  # noqa: E402

P = bb.P
NAME = "bataille_charrette_renversee"
REQUIRED = ("fx_cartsmoke_0", "fx_cartsmoke_1")
A_ = np.array([-1.32, 0.0, 0.42])       # centre du bout gauche (y calcule)
B_ = np.array([1.22, 0.0, -0.5])        # centre du bout droit
RISE = 0.62                             # le bout droit est plus haut de RISE
R_IN, T = 0.64, 2.5 * P                 # rayon interieur de la voute, epaisseur des douelles
N = 10


def body(m, r, y0):
    a = A_ + np.array([0, y0, 0])
    b = B_ + np.array([0, y0 + RISE, 0])
    d = b - a
    L = float(np.linalg.norm(d))
    Rb = bb.frame_of(d)
    c = (a + b) / 2
    cb = m.bone("voute", pivot=tuple(c), rot=Rb)
    cx, cy, cz = c
    out = {"bone": cb, "L": L, "c": c, "R": Rb}
    rho = R_IN + T / 2
    chord = 2 * rho * math.tan(math.radians(180.0 / N)) + 0.03
    cuts = (0.0, -0.07, -0.02, -0.12, -0.04, -0.09, 0.0, -0.05, -0.14, -0.03)
    cuts_l = (0.0, -0.03, -0.01, -0.05, -0.02, -0.045, 0.0, -0.03, -0.05, -0.02)
    for k in range(N):
        th = 12.0 + k * 360.0 / N
        x0, x1 = -L / 2 - cuts_l[k], L / 2 + cuts[k]
        pc = np.array([cx + (x0 + x1) / 2, cy + rho * math.cos(math.radians(th)), cz + rho * math.sin(math.radians(th))])
        bb.rbox(m, cb, "douelle_%d" % k, pc, (x1 - x0, T, chord), {"all": "wood", "-y": "wood_d", "+x": "end", "-x": "end"},
                bb.rx(th))
    # cercles de fer (troncons de largeurs alternees), un peu enfonces dans les douelles
    rh = R_IN + T + 0.75 * P - 0.5 * P
    ch = 2 * rh * math.tan(math.radians(180.0 / N)) + 0.03
    for j, xh in enumerate((-L / 2 + 0.06, 0.05, L / 2 - 0.26)):
        for k in range(N):
            th = 12.0 + k * 360.0 / N
            w = (0.12 if k % 2 == 0 else 0.16) + (0.1 if j == 0 else 0.0)      # cercle du bout : large
            pc = np.array([cx + xh, cy + rh * math.cos(math.radians(th)), cz + rh * math.sin(math.radians(th))])
            bb.rbox(m, cb, "cercle_%d_%d" % (j, k), pc, (w, 1.5 * P, ch), "iron", bb.rx(th))
    # fond de planches au bout droit (octogone : deux carres)
    s = R_IN * 0.72
    xf = cx + L / 2 - 0.24
    bb.rbox(m, cb, "fond_a", (xf, cy, cz), (0.06, 2 * s, 2 * s), {"all": "wood_v", "-x": "wood_dv"}, np.eye(3))
    bb.rbox(m, cb, "fond_b", (xf - 0.02, cy, cz), (0.06, 2 * s, 2 * s), {"all": "wood_v", "-x": "wood_dv"}, bb.rx(45.0))
    # roue au bout gauche, dans l'ouverture (axe = axe de la voute)
    kw = dict(th=3 * P, rim=3.5 * P, spokes=8, R=bb.ry(-90.0), skip_spoke=(6,), broken={5: 0.5}, phase=7.0,
              mat="beam_l", hub_mat="wood_l", cap_mat="iron")         # bois clair : lisible dans l'ombre de la voute
    bb.wheel(m, cb, "roue", (cx - L / 2 + 0.3, cy, cz), 0.5, **kw)
    return out


def stock(m, r, rng):
    det = m.detail
    # caisses empilees a droite (sous le bout releve) et devant
    b1 = m.bone("caisse_1", pivot=(1.2, 0.0, 0.35), rot=bb.ry(6.0))
    bb.crate(m, b1, "caisse_1", 0.88, 1.5, 0.0, 0.5, 0.06, 0.64, plank="crate_v")
    b2 = m.bone("caisse_2", pivot=(1.15, 0.47, 0.36), rot=bb.ry(-10.0))
    bb.crate(m, b2, "caisse_2", 0.92, 1.4, 0.47, 0.85, 0.14, 0.58, plank="crate_v", rivets=False)
    b3 = m.bone("caisse_3", pivot=(0.45, 0.0, 0.62), rot=bb.ry(-4.0))
    bb.crate(m, b3, "caisse_3", 0.18, 0.72, 0.0, 0.34, 0.38, 0.86, broken=(0.3, 0.6, 0.1, 0.28))
    b4 = m.bone("caisse_4", pivot=(1.75, 0.0, 0.75), rot=bb.ry(14.0))
    bb.crate(m, b4, "caisse_4", 1.6, 2.0, 0.0, 0.27, 0.56, 0.96, plank="crate_v", open_top=True, rivets=False)
    bb.barrel(m, r, "tonneau_1", (1.86, 0.0, 0.08), 0.2, 0.62)
    bb.barrel(m, r, "tonneau_2", (2.3, 0.0, 0.28), 0.18, 0.5, open_top=True)
    b5 = m.bone("caisse_5", pivot=(1.95, 0.0, -0.45), rot=bb.ry(20.0))
    bb.crate(m, b5, "caisse_5", 1.7, 2.2, 0.0, 0.42, -0.98, -0.5, plank="crate_v", rivets=False)
    # coffre rouge cercle de fer a gauche
    bc = m.bone("coffre", pivot=(-1.72, 0.0, 0.72), rot=bb.ry(-16.0))
    m.box(bc, "coffre", -1.98, 0.0, 0.55, -1.46, 0.34, 0.89, "red_wood")
    m.box(bc, "coffre_couvercle", -2.0, 0.34, 0.53, -1.44, 0.44, 0.91, {"all": "red_wood", "+y": "iron"})
    for i, x in enumerate((-1.88, -1.56)):
        m.box(bc, "coffre_bande_%d" % i, x - 0.035, 0.0, 0.52, x + 0.035, 0.46, 0.92, "iron")
    m.box(bc, "coffre_serrure", -1.76, 0.24, 0.92, -1.68, 0.36, 0.95, "iron")
    # bloc de farine et sac devant
    bf = m.bone("farine", pivot=(-0.15, 0.0, 1.0), rot=bb.ry(12.0))
    m.box(bf, "farine", -0.42, 0.0, 0.84, 0.1, 0.26, 1.18, "flour")
    m.box(bf, "farine_haut", -0.36, 0.26, 0.9, 0.02, 0.3, 1.1, "flour")
    bs = m.bone("sac", pivot=(0.28, 0.0, 1.12), rot=bb.ry(-30.0))
    bb.sack(m, bs, "sac", (0.28, 0.0, 1.12), 0.26, 0.3, 0.22)
    # marchandises renversees (os detail), cailloux, baton
    bb.goods(m, det, "marchandises_g", (-1.0, 1.05), 9, 0.5, 0.25, seed=21)
    bb.goods(m, det, "marchandises_d", (0.95, 1.18), 7, 0.6, 0.15, seed=22,
             kinds=("apple", "carrot", "cheese", "apple", "cabbage", "apple"))
    for i, (x, z, s, yaw) in enumerate(((-0.45, 0.62, 0.2, 14), (-1.35, 1.1, 0.16, -20), (-0.3, 1.45, 0.14, 33),
                                        (-0.75, 1.3, 0.13, 50))):
        bb.rock(m, det, "caillou_%d" % i, (x, z), (s, s * 0.6, s * 0.85), yaw=yaw, mat="block_g")
    bb.beam(m, r, "baton", (-2.12, 0.03, 0.46), (-2.02, 0.95, 0.38), 0.07, 0.07, mat="beam_l", ground=True)
    m.box(r, "baton_chiffon", -2.09, 0.8, 0.35, -1.98, 0.92, 0.46, "cloth_s")
    for i, (x, z, s, k) in enumerate(((-2.0, 0.85, 0.34, "grass_a"), (2.1, 0.35, 0.36, "grass_dry"), (1.95, 1.0, 0.28, "grass_b"),
                                      (-1.5, 0.15, 0.3, "grass_c"), (0.1, 1.3, 0.24, "grass_a"), (2.05, -0.5, 0.32, "grass_a"),
                                      (-0.3, -0.5, 0.3, "grass_b"))):
        bb.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    bb.debris(m, "terre", 0.0, 0.85, 2.0, 0.45, n=9, seed=23, mats=("soil", "stone", "soil"), hmax=1.25)


def build():
    m = bb.Model(NAME)
    r = m.root
    rng = random.Random(2)
    t = bb.Model("essai")
    body(t, t.root, 1.0)
    y0 = 1.0 - bb.min_y(t) + 0.006
    out = body(m, r, y0)
    stock(m, r, rng)
    c = out["c"]
    m.fx("fx_cartsmoke_0", (c[0] - 0.5, c[1] + 0.75, c[2] + 0.2))
    m.fx("fx_cartsmoke_1", (c[0] + 0.7, c[1] + 0.85, c[2] - 0.2))
    # colliders : voute (trois boites en escalier), caisses du tas, coffre
    a = A_ + np.array([0, y0, 0])
    for i in range(3):
        f0, f1 = i / 3, (i + 1) / 3
        p0, p1 = a + (B_ - A_) * f0, a + (B_ - A_) * f1
        yc = y0 + RISE * (f0 + f1) / 2
        m.collide((min(p0[0], p1[0]), 0.0, min(p0[2], p1[2]) - 0.55, max(p0[0], p1[0]), yc + 0.55, max(p0[2], p1[2]) + 0.55))
    m.collide((0.86, 0.0, 0.04, 1.52, 0.88, 0.66))
    m.collide((0.16, 0.0, 0.36, 0.74, 0.36, 0.88))
    m.collide((-2.0, 0.0, 0.5, -1.44, 0.44, 0.94))
    return m


def main():
    return bb.finish(build(), light=0, required=REQUIRED, variants=bb.PLAIN, yaw=-20, pitch=22)


if __name__ == "__main__":
    main()
