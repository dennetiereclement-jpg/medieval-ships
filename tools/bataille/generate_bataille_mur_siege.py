"""bataille_mur_siege (1.40.0, groupe L, 6 couleurs) : mur de siege brise (case 17 de ref140/siege.png).

Epais mur de pierre pale en partie effondre : a gauche un contrefort bas et un gros massif dont le haut casse monte en
gradins jusqu'a ~4 blocs, puis le mur redescend en marches irregulieres vers le milieu ou une perche aux embouts de
laiton, posee sur deux corbeaux de fer, porte une banniere de la couleur (epees croisees or, bas dechire en pointes,
pampilles dorees : os wave_0) ; a droite une fenetre en arc a demi ruinee et un pilier d'angle. Lierre jaune-vert en
rideau sur le massif gauche et sur le pilier droit, mousse sur les dessus, eboulis de gros blocs au pied (devant),
blocs tombes, eclats, lambeau de tissu a terre sous la banniere, herbes.
~6.2 x 4.0 x 2.4 blocs. Os : wave_0. Colliders : le mur en gradins (fenetre ouverte), les eboulis bas.
    python3 tools/bataille/generate_bataille_mur_siege.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_l as bl  # noqa: E402

P = bl.P
NAME = "bataille_mur_siege"
REQUIRED = ("wave_0",)
Z0, Z1 = -0.5, 0.5
WX0, WX1, WY0, WY1 = 1.7, 2.6, 1.08, 2.32        # fenetre (baie droite, puis arc)
RZ0, RZ1 = -0.36, 0.4                             # partie droite, plus mince
POLE_Y = 2.42


def top_main(x):
    """Haut casse du mur (gauche -> fenetre)."""
    steps = ((-2.0, 2.2), (-1.64, 3.28), (-1.25, 3.72), (-0.54, 4.0), (-0.25, 3.66), (0.18, 2.92), (0.36, 2.64),
             (1.1, 2.5), (WX0, 2.74))
    for xe, h in steps:
        if x < xe:
            return h
    return 2.74


def build():
    m = bl.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(17)
    H = (0.36, 0.42, 0.46)
    # ---- contrefort gauche (plus epais, avance vers l'avant)
    cf, cft = bl.wall(m, r, "contrefort", -2.62, -2.0, 0.0, 2.2, Z0, Z1 + 0.28, rng, heights=H, lengths=(0.3, 0.32),
                      moss_rows=1, moss_p=0.6)
    # ---- mur principal au haut casse en gradins
    mw, mt = bl.wall(m, r, "mur", -2.0, WX0, 0.0, 4.0, Z0, Z1, rng, top=top_main, heights=H, lengths=(0.4, 0.48, 0.56),
                     moss_rows=1, moss_p=0.3, dark_p=0.04)
    # ---- partie droite : allege sous la fenetre, pilier d'angle, arc de la fenetre
    al, _alt = bl.wall(m, r, "allege", WX0, WX1, 0.0, WY0, RZ0, RZ1, rng, heights=H, lengths=(0.38, 0.42), moss_rows=0)
    pil, pilt = bl.wall(m, r, "pilier", WX1, 3.08, 0.0, 3.36, RZ0 - 0.04, RZ1 + 0.04, rng, heights=H,
                        lengths=(0.26, 0.28), moss_rows=1, moss_p=0.8)
    arc = []
    # arc de la fenetre : assises qui resserrent la baie (gradins), clef au milieu
    for k, (y0, y1, xi) in enumerate(((WY1, WY1 + 0.2, 0.3), (WY1 + 0.2, WY1 + 0.38, 0.16))):
        cx = (WX0 + WX1) / 2
        arc.append(m.box(r, "arc_g_%d" % k, WX0 - 0.02, y0, RZ0 + 0.02, cx - xi, y1, RZ1 - 0.02, "rock"))
        arc.append(m.box(r, "arc_d_%d" % k, cx + xi, y0, RZ0 + 0.02, WX1 + 0.02, y1, RZ1 - 0.02, "rock"))
    cx = (WX0 + WX1) / 2
    arc.append(m.box(r, "arc_clef", cx - 0.16, WY1 + 0.32, RZ0, cx + 0.16, WY1 + 0.74, RZ1, "rock_moss"))
    arc.append(m.box(r, "arc_haut_g", WX0 - 0.3, WY1 + 0.38, RZ0 + 0.04, cx - 0.16, WY1 + 0.62, RZ1 - 0.04, "rock_moss"))
    arc.append(m.box(r, "arc_haut_d", cx + 0.16, WY1 + 0.38, RZ0 + 0.04, WX1 + 0.04, WY1 + 0.56, RZ1 - 0.04, "rock"))
    # ---- eboulis de gros blocs au pied, devant (bas, irregulier)
    def rub_l(x, z):
        if x < -2.3:
            return 0.78 if z < 0.95 else 0.4
        if x < -0.4:
            return (0.62 if z < 0.8 else 0.38) + 0.12 * math.sin(x * 3.1)
        if x < 0.05:
            return 0.36
        return None
    rb, rbt = bl.rock_mass(m, r, "eboulis_g", -3.1, 0.1, Z1, 1.2, rub_l, rng, cell=0.42, layers=(0.36, 0.42),
                           top_mat="rock")

    def rub_r(x, z):
        if x < 1.4:
            return None
        if x < 2.2:
            return 0.4 if z < 0.85 else None
        return (0.72 if z < 0.85 else 0.4) + 0.06 * math.sin(x * 4.0)
    rb2, rbt2 = bl.rock_mass(m, r, "eboulis_d", 1.3, 3.1, Z1 + 0.04, 1.14, rub_r, rng, cell=0.44, layers=(0.36, 0.4),
                             top_mat="rock")
    # ---- perche et banniere (corbeaux de fer scelles dans le mur)
    bx0, bx1 = 0.14, 1.32
    zc = Z1 + 0.3
    bl.pole_h(m, r, "perche", bx0, bx1, POLE_Y, zc, th=0.12, ropes=(0.46, 1.0), tie="cloth")
    for sx in (bx0 + 0.12, bx1 - 0.12):
        m.box(r, m.uniq("corbeau"), sx - 0.04, POLE_Y - 0.08, Z1 - 0.02, sx + 0.04, POLE_Y - 0.0, zc - 0.06, "iron_s")
    wb = m.bone("wave_0", pivot=((bx0 + bx1) / 2, POLE_Y - 0.03, zc))
    bl.banner(m, wb, "banniere", 0.36, 1.1, POLE_Y - 0.03, zc, 2.06, "banner_siege", lanes=3, yaw=7.0)
    # lambeau de tissu a terre sous la banniere (plan horizontal)
    m.plane(d, "cut_lambeau", (0.5, 0.012, 0.95), (0.86, 0.012, 1.22), "+y", "banner_siege_1of3")
    # ---- mousse et lierre
    for b in mt + pilt + cft + arc[-3:]:
        if rng.random() < 0.28:
            bl.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P * rng.choice((1, 1.5, 2)), cover=rng.uniform(0.5, 0.9),
                        over=P / 2, sides=("+z",), fr=0.26, frb=d)
    zf = Z1 + 2 * P + 1.0 / 64
    for b in mw:
        cxb = (b.lo[0] + b.hi[0]) / 2
        if -2.0 < cxb < -0.9 and b.lo[1] > 0.5 and rng.random() < 0.85:
            bl.ivy_patch(m, d, "cut_lierre_massif", b, "+z", b.lo[0] + 0.02, b.hi[0] - 0.02, b.hi[1] + 0.05,
                         (b.hi[1] - b.lo[1]) + 0.14, off=3 * P + rng.choice((0, 1)) / 64.0)
    for b in pil:
        if b.lo[1] > 1.4 and rng.random() < 0.8:
            bl.ivy_patch(m, d, "cut_lierre_pilier", b, "+z", b.lo[0] + 0.02, b.hi[0] - 0.02, b.hi[1] + 0.05,
                         (b.hi[1] - b.lo[1]) + 0.12, off=3 * P + 1.0 / 64 + rng.choice((0, 1)) / 64.0)
    for i, (x, top, L) in enumerate(((-1.9, 3.3, 3.0), (-1.55, 3.74, 2.9), (-1.2, 4.02, 2.4), (-0.85, 4.02, 1.7),
                                     (-2.35, 2.22, 1.5), (0.05, 2.94, 1.0), (2.6, 3.38, 2.0), (2.85, 3.38, 2.6),
                                     (1.75, 2.76, 1.2))):
        zz = (zf if x < WX1 else RZ1 + 0.04 + 2 * P + 1.0 / 64) + 2 * P + (i % 2) / 64.0
        bl.ivy(m, d, "cut_lierre", (x, top, zz), L, "+z", w=0.44, rng=rng)
    for i, (z, L) in enumerate(((0.3, 2.4), (-0.1, 2.0))):
        bl.ivy(m, d, "cut_lierre_flanc", (3.12 + 3 * P + (i % 2) / 64.0, 3.36, z * 0.7), L, "+x", w=0.42, rng=rng)
        bl.ivy(m, d, "cut_lierre_flanc_g", (-2.62 - 3 * P - (i % 2) / 64.0, 2.2, z + 0.1), L - 0.6, "-x", w=0.42, rng=rng)
    bl.ivy(m, d, "cut_lierre_dos", (-1.4, 3.74, Z0 - 2 * P - 1.0 / 64), 2.2, "+z", w=0.44, rng=rng)
    bl.ivy(m, d, "cut_lierre_dos", (2.7, 3.38, RZ0 - 0.04 - 2 * P - 1.0 / 64), 1.8, "+z", w=0.44, rng=rng)
    bl.ivy(m, d, "cut_lierre_fenetre", (2.02, WY1 + 0.02, RZ1 - 0.02 + 1.0 / 64), 0.6, "+z", w=0.3, rng=rng)
    # ---- blocs tombes, eclats, herbes
    bl.fallen_block(m, "bloc_tombe", (0.45, 0.0, 1.45), (0.42, 0.3, 0.36), yaw=16, tilt=6)
    bl.fallen_block(m, "bloc_tombe", (1.2, 0.0, 1.35), (0.4, 0.3, 0.36), yaw=-18, tilt=5, mat="rock_moss")
    bl.fallen_block(m, "bloc_tombe", (-1.3, 0.0, 1.48), (0.38, 0.28, 0.34), yaw=26, tilt=-4)
    bl.fallen_block(m, "bloc_tombe", (2.55, 0.0, 1.42), (0.36, 0.26, 0.32), yaw=-28, tilt=4)
    bl.fallen_block(m, "bloc_tombe", (-2.75, 0.0, 1.38), (0.4, 0.3, 0.34), yaw=12, tilt=0)
    bl.fallen_block(m, "bloc_tombe", (-0.4, 0.0, -0.9), (0.42, 0.3, 0.36), yaw=-14, tilt=5)
    bl.fallen_block(m, "bloc_tombe", (1.6, 0.0, -0.85), (0.38, 0.28, 0.34), yaw=20, tilt=-6, mat="rock_moss")
    bl.debris(m, d, "eclat", ((-2.3, 1.45), (-0.8, 1.5), (0.05, 1.4), (0.85, 1.55), (1.65, 1.5), (2.95, 1.35),
                              (-1.9, -0.75), (-1.0, -0.8), (0.6, -0.75), (2.4, -0.8), (3.0, -0.6), (0.3, 1.0, 0.18),
                              (1.05, 0.95, 0.2)), rng)
    bl.grass(m, d, "herbe_haute", ((-3.15, 0.6, 0.48), (3.2, 0.5, 0.46), (0.2, 1.2, 0.36), (1.45, 1.15, 0.4),
                                   (-1.7, 1.3, 0.38)), rng, mats=("tall_0", "tall_1"))
    bl.grass(m, d, "herbe", ((-2.6, 1.4), (-1.5, 1.45), (-0.3, 1.3), (0.75, 1.3), (1.9, 1.3), (2.75, 1.25), (-2.2, -0.8),
                             (-0.2, -0.75), (1.1, -0.75), (2.0, -0.7), (-3.0, 0.2)), rng)
    bl.tuft(m, d, "plante_seche", (-0.1, 0.0, 1.05), 0.36, rng, mat=("dry_0", "dry_1"))
    # ---- colliders : mur en gradins (fenetre ouverte), contrefort, pilier, eboulis
    m.collide((-2.62, 0.0, Z0, -2.0, 2.2, Z1 + 0.28))
    m.collide((-2.0, 0.0, Z0, -1.64, 3.28, Z1))
    m.collide((-1.64, 0.0, Z0, -1.25, 3.72, Z1))
    m.collide((-1.25, 0.0, Z0, -0.54, 4.0, Z1))
    m.collide((-0.54, 0.0, Z0, -0.25, 3.66, Z1))
    m.collide((-0.25, 0.0, Z0, 0.18, 2.92, Z1))
    m.collide((0.18, 0.0, Z0, 1.1, 2.56, Z1))
    m.collide((1.1, 0.0, Z0, WX0, 2.74, Z1))
    m.collide((WX0, 0.0, RZ0, WX1, WY0, RZ1))
    m.collide((WX0 - 0.02, WY1, RZ0, WX1 + 0.02, WY1 + 0.62, RZ1))
    m.collide((WX1, 0.0, RZ0 - 0.04, 3.08, 3.36, RZ1 + 0.04))
    m.collide((-3.1, 0.0, Z1, -2.3, 0.6, 1.2))
    m.collide((-2.3, 0.0, Z1, 0.1, 0.45, 1.2))
    m.collide((1.4, 0.0, Z1, 3.1, 0.5, 1.14))
    return m


def main():
    return bl.finish(build(), light=0, required=REQUIRED, variants=True, yaw=-14, pitch=12)


if __name__ == "__main__":
    main()
