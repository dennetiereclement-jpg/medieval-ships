"""jungle_bassin_ancien (1.37.0, groupe C) : bassin circulaire de pierre moussue, eau turquoise, nenuphars et fleur
rose (case 20 de jungle.png).

Margelle en anneau de 12 grosses pierres taillees (deux assises decalees de 15 deg, pierres tournees qui suivent le
cercle), partie arriere surelevee d'une troisieme assise, mousse epaisse sur les dessus et qui retombe sur les faces,
eau turquoise (os bob_0 : nappe, nenuphars et fleurs flottent ensemble), deux fleurs de lotus roses, pierres eboulees
et herbes au pied. ~4 x 1.75 x 4 blocs (margelle 0.95 a l'avant, partie arriere surelevee). Colliders : la margelle (12 boites), interieur libre.
    python3 tools/jungle/generate_jungle_bassin_ancien.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_bassin_ancien"
R_IN, R_OUT = 1.34, 1.95
WATER_Y = 0.70
REQUIRED = ("bob_0",)


def _frame(a):
    """(rotation, axe tangentiel aligne ?) d'une pierre de l'anneau a l'angle a."""
    R = jc._ry(90.0 - a)
    return R, abs(a % 90) < 1e-6


def ring_block(m, bone, name, a, y0, y1, mat, r_in=R_IN, r_out=R_OUT, L=None, ground=False, top=None):
    """Pierre de l'anneau a l'angle a (deg, depuis +x vers +z) : longueur tangentielle L, de r_in a r_out ; tournee
    pour suivre le cercle (boite alignee aux angles droits). Pas de face du dessous (posee au sol ou sur l'assise)."""
    L = L or 2 * r_out * math.tan(math.radians(15)) + 0.03
    rad = math.radians(a)
    rm = (r_in + r_out) / 2
    c = np.array([rm * math.cos(rad), (y0 + y1) / 2, rm * math.sin(rad)])
    mats = {"all": mat, "-y": None, "+y": top or "block_top"}
    R, aligned = _frame(a)
    local = np.array([L, y1 - y0, r_out - r_in])
    if aligned:
        s = np.abs(R @ local)
        b = m.cbox(bone, name, c, s, mats)
    else:
        b = m.rbox(bone, name, c, local, mats, R)
    b.ring = (a, L, r_out - r_in)
    return b


def moss_on(m, bone, name, blk, cover=1.0, off=0.0, th=P):
    """Croute de mousse (meme orientation que la pierre) sur le dessus de la pierre blk, debordant de 1/32."""
    a, L, T = blk.ring
    R, aligned = _frame(a)
    c = (blk.lo + blk.hi) / 2
    cc = c + R @ np.array([off * L, 0, 0])
    cc[1] = blk.hi[1] + (th - P / 2) / 2
    local = np.array([L * cover + P, th + P / 2, T + P])
    if aligned:
        return m.cbox(bone, name, cc, np.abs(R @ local), "moss")
    return m.rbox(bone, name, cc, local, "moss", R)


def drape_on(m, bone, name, blk, w=0.6, h=0.32, off=0.0, mat="cut_drape"):
    """Mousse qui retombe sur la face exterieure de la pierre blk (plan parallele, 1.5 px devant)."""
    a, L, T = blk.ring
    rad = math.radians(a)
    radial = np.array([math.cos(rad), 0, math.sin(rad)])
    tang = np.array([-math.sin(rad), 0, math.cos(rad)])
    c = (blk.lo + blk.hi) / 2
    cc = c + radial * (T / 2 + 1.5 * P) + tang * off
    cc[1] = blk.hi[1] - h / 2 + P / 2
    R, _al = _frame(a)
    return m.plane(bone, name, cc, (w, h), mat, R)


def lotus(m, bone, name, x, z, y, s=1.0):
    """Fleur de lotus : deux rangs de petales roses croises, coeur jaune."""
    e = P * s
    m.box(bone, name + "_p1x", x - 3 * e, y, z - e, x + 3 * e, y + 1.5 * e, z + e, "petal")
    m.box(bone, name + "_p1z", x - e, y + P / 4, z - 3 * e, x + e, y + 1.5 * e + P / 4, z + 3 * e, "petal")
    m.box(bone, name + "_p2a", x - 2 * e, y + 1.5 * e, z - 1.5 * e, x + 2 * e, y + 3.5 * e, z + 1.5 * e, "petal")
    m.box(bone, name + "_p2b", x - 1.5 * e, y + 1.5 * e + P / 4, z - 2 * e, x + 1.5 * e, y + 3.5 * e + P / 4, z + 2 * e, "petal")
    m.box(bone, name + "_c", x - 0.6 * e, y + 3.5 * e, z - 0.6 * e, x + 0.6 * e, y + 4.5 * e, z + 0.6 * e, "yellow")


def build(seed=20, l3=0.05):
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(seed)
    stones = []
    # assise 0 : 16 grosses pierres de 22.5 deg ; assise 1 decalee de 11.25 deg ; assise 2 sur l'arriere (de 180 a
    # 360 deg, plus haute au milieu) ; assise 3 : trois pierres au centre arriere (partie surelevee de la planche)
    N = 16
    step = 360.0 / N
    L0 = 2 * R_OUT * math.tan(math.radians(step / 2)) + 0.03

    def back(a):
        return max(0.0, -math.sin(math.radians(a)))      # 0 sur les cotes et a l'avant, 1 a l'arriere
    prev = None
    for k in range(N):
        a = k * step
        h = 0.42 + rng.choice((0, 1, 2)) * P / 2
        if prev is not None and abs(h - prev) < P / 2:
            h += P / 2
        prev = h
        dr = rng.choice((0.0, 0.03, -0.02))
        stones.append(ring_block(m, r, "pierre_a%d" % k, a, 0.0, h, rng.choice(("block_dark_moss", "block_j", "block_dark")),
                                 r_in=R_IN + dr, r_out=R_OUT + dr, L=L0, ground=True))
    prev = None
    for k in range(N):
        a = (k + 0.5) * step
        h = 0.86 + rng.choice((0, 1, 2, 3)) * P / 2 + (0.1 if rng.random() < 0.2 else 0.0)
        if prev is not None and abs(h - prev) < P / 2:
            h += P / 2 if h < 0.95 else -P / 2
        prev = h
        dr = rng.choice((0.0, 0.03, -0.03, 0.05))
        b = ring_block(m, r, "pierre_b%d" % k, a, 0.40, h, rng.choice(("block_moss", "block_moss_j", "block_moss2")),
                       r_in=R_IN + 0.02 + dr * 0.5, r_out=R_OUT - 0.02 + dr, L=L0 - 0.02)
        stones.append(b)
        b.course = 1
    for k in range(9):
        a = 180.0 + step * k
        y1 = 1.18 + 0.14 * back(a) + rng.choice((0.0, P / 2, P, 1.5 * P))
        b = ring_block(m, r, "pierre_c%d" % k, a, 0.84, y1, "block_moss2" if k % 2 else "block_moss_j",
                       r_in=R_IN + 0.06 + 0.02 * (k % 3), r_out=R_OUT - 0.06 - 0.03 * (k % 2), L=L0 + 0.02)
        stones.append(b)
        b.course = 2
    for k, (a, y1) in enumerate(((258.75, 1.72), (281.25, 1.66), (236.25, 1.56))):
        b = ring_block(m, r, "pierre_d%d" % k, a, 1.24, y1, "block_moss2" if k % 2 else "block_moss_j",
                       r_in=R_IN + 0.12 + 0.02 * (k % 2), r_out=R_OUT - 0.14 - 0.03 * (k % 3), L=L0 + l3)
        stones.append(b)
        b.course = 3
    # mousse sur les dessus (croutes partielles) et qui retombe sur les faces exterieures
    for b in stones:
        a = b.ring[0]
        course = getattr(b, "course", 0)
        top_exposed = course == 3 or (course == 2) or (course == 1 and not (170 <= (a % 360) <= 370))
        if course == 0 or not top_exposed:
            continue
        if rng.random() < (0.4 if course < 3 else 0.7):
            cov = rng.uniform(0.3, 0.6)
            moss_on(m, m.detail, "mousse_" + b.name, b, cover=cov, off=rng.choice((-1, 1)) * (1 - cov) * 0.45,
                    th=P * rng.choice((1, 1.5)))
    for b in stones:
        a = b.ring[0] % 360
        if 200 < a < 340 or rng.random() < 0.45:
            continue
        drape_on(m, m.detail, "drape_" + b.name, b, w=rng.uniform(0.3, 0.46), h=rng.uniform(0.22, 0.42),
                 off=rng.uniform(-0.06, 0.06))
    # eau (nappe en croix : deux boites decalees de 1/32), nenuphars, fleurs (os bob_0)
    bob = m.bone("bob_0", pivot=(0.0, WATER_Y, 0.0))
    m.box(bob, "eau_x", -1.55, WATER_Y - 0.24, -1.05, 1.55, WATER_Y, 1.05, "water")
    m.box(bob, "eau_z", -1.05, WATER_Y - 0.26, -1.55, 1.05, WATER_Y - P / 2, 1.55, "water")
    for k, (x, z, s) in enumerate(((-0.62, -0.12, 0.62), (0.52, 0.3, 0.56), (0.0, -0.78, 0.5), (0.9, -0.45, 0.44),
                                   (-0.32, 0.78, 0.4))):
        m.plane(bob, "nenuphar_%d" % k, (x, WATER_Y + P / 2, z), (s, s), "cut_pad", jc._ry(k * 67.0), key="+y")
    lotus(m, bob, "lotus_0", 0.55, 0.32, WATER_Y + P, 1.25)
    lotus(m, bob, "lotus_1", 0.0, -0.75, WATER_Y + P, 0.95)
    # pierres eboulees et herbes au pied (basses, irregulieres)
    for k, (x, z, sx, sy, sz) in enumerate(((-1.95, 1.05, 0.42, 0.3, 0.36), (1.75, 1.35, 0.36, 0.24, 0.3),
                                            (-1.2, 1.85, 0.3, 0.18, 0.26), (2.05, -0.55, 0.3, 0.22, 0.34))):
        jc.rubble(m, r, "eboulis_%d" % k, (x, None, z), (sx, sy, sz), "block_moss" if k % 2 else "block_dark_moss")
    for k in range(14):
        a = math.radians(rng.uniform(-10, 190))
        rr = R_OUT + rng.uniform(0.05, 0.22)
        jc.grass(m, m.detail, "herbe_%d" % k, (rr * math.cos(a), 0.0, rr * math.sin(a)), rng.uniform(0.18, 0.3), 0.34, rng)
    jc.fern(m, r, "fougere_g", (-2.05, 0.0, 0.45), 0.55, 5, rng, 0, tilt=(45, 70))
    jc.fern(m, r, "fougere_d", (2.08, 0.0, 0.6), 0.5, 5, rng, 20, tilt=(45, 70))
    # colliders : margelle (on ne tombe pas dedans par erreur ; interieur libre)
    H = 0.9
    m.collide((-0.95, 0.0, 1.35, 0.95, H, 1.95))
    m.collide((-0.95, 0.0, -1.95, 0.95, 1.6, -1.35))
    m.collide((-1.95, 0.0, -0.95, -1.35, H, 0.95))
    m.collide((1.35, 0.0, -0.95, 1.95, H, 0.95))
    for sx in (-1, 1):
        for sz in (-1, 1):
            hh = 1.1 if sz < 0 else H
            m.collide((sx * 0.92, 0.0, sz * 1.18, sx * 1.36, hh, sz * 1.62))
            m.collide((sx * 1.18, 0.0, sz * 0.92, sx * 1.62, hh, sz * 1.36))
    return m


VARIANTS = [dict(seed=sd, l3=l3) for l3 in (0.05, 0.1, -0.05) for sd in (20, 21, 22, 23, 24, 25)]


def main():
    m, _v = jc.search(build, VARIANTS)
    return jc.finish(m, light=0, required=REQUIRED, yaw=-6, pitch=32)


if __name__ == "__main__":
    main()
