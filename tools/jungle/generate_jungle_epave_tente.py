"""jungle_epave_tente (1.37.0, groupe A) : epave de tente (case 19 de jungle.png).

Tente effondree : poteau gauche et poteau central ligatures, poteau droit tombe en biais (traverse en croix) ; grande
toile dechiree (trous) tendue entre les sommets et retombant jusqu'au sol, pan droit qui pend vers le poteau tombe,
pan gauche incline (interieur dans l'ombre), toile blanchie au fond a gauche sur un piquet ; caisse devant a gauche,
planches brisees, chiffon rouge, papiers et pierres blanches au sol ; fougeres et herbes.
~4 x 2.7 x 3.3 blocs. Os : wave_0 (grande toile), wave_1 (pan droit), wave_2 (toile du fond), fx_leaf_0.
Collisions : les poteaux seulement.
    python3 tools/jungle/generate_jungle_epave_tente.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_epave_tente"
REQUIRED = ("wave_0", "wave_1", "wave_2", "fx_leaf_0")


def pole(m, r, name, base, length, R, w=0.18):
    """Poteau d'ecorce (repere tourne autour de sa base) ; renvoie (repere, sommet monde)."""
    fr = m.frame(base, R)
    x, y, z = base
    y0 = y + 0.05 + w * 0.6 * abs(R[1, 0]) + w * 0.6 * abs(R[1, 2])
    with m.prop(name):
        m.box(r, name, x - w / 2, y0, z - w / 2, x + w / 2, y + length, z + w / 2, {"all": "bark", "+y": "end"}, frame=fr)
    return fr, fr.apply((x, y + length, z))


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(19)
    # --- poteaux
    fl, A = pole(m, r, "poteau_g", (-1.0, 0.0, 0.1), 2.3, ja.rot(z=4))
    fc, B = pole(m, r, "poteau_c", (0.32, 0.0, -0.55), 2.62, ja.rot(x=-3))
    fd, C = pole(m, r, "poteau_d", (1.12, 0.0, 0.28), 1.9, ja.rot(z=-26, x=4))
    fs, S = pole(m, r, "piquet_fond", (-1.98, 0.0, -0.3), 1.3, ja.rot(z=8), w=0.13)
    m._prop = "poteau_d"
    m.box(r, "poteau_d_traverse", 1.12 - 0.3, 1.72, 0.28 - 0.035, 1.12 + 0.3, 1.79, 0.28 + 0.035, "beam_h",
          frame=m.frame((1.12, 1.75, 0.28), ja.rot(z=38), fd))
    m._prop = None
    for nm, (fr, base, ln) in (("g", (fl, (-1.0, 0.0, 0.1), 2.3)), ("c", (fc, (0.32, 0.0, -0.55), 2.62)),
                               ("d", (fd, (1.12, 0.0, 0.28), 1.9))):
        ja.lashing(m, m.detail, "ligature_%s" % nm, (base[0], ln - 0.22, base[2]), 0.15, h=0.16, frame=fr)
    # --- grande toile : tendue entre les sommets gauche et central, retombe vers l'avant jusqu'au sol
    A_, B_ = A + np.array([0.0, -0.05, 0.06]), B + np.array([0.0, -0.06, 0.06])
    u = B_ - A_
    foot = np.array([0.0, -1.0, 0.55])            # direction de la chute (vers le bas et l'avant)
    v = -(foot - u * np.dot(foot, u) / np.dot(u, u))
    v /= np.linalg.norm(v)
    Hc = 2.35
    c = (A_ + B_) / 2 - v * Hc / 2
    w0 = m.bone("wave_0", pivot=tuple((A_ + B_) / 2))
    m.sprite(w0, "toile_grande", tuple(c), float(np.linalg.norm(u)) + 0.1, Hc, ja.basis(u, v), "cut_tent_out")
    # morceau tombe a plat devant
    m.plane_xz(r, "toile_sol", -0.5, 0.62, 0.85, 1.28, 0.075, "cut_canvas_c", sub=(0, 0.15, 1, 1))
    # pan droit : du sommet central vers le poteau tombe, pendant
    B2, C2 = B + np.array([0.02, -0.08, 0.1]), C + np.array([-0.02, -0.04, 0.05])
    u2 = C2 - B2
    v2 = -(np.array([0.0, -1.0, 0.2]) - u2 * np.dot([0.0, -1.0, 0.2], u2) / np.dot(u2, u2))
    v2 /= np.linalg.norm(v2)
    H2 = 1.25
    w1 = m.bone("wave_1", pivot=tuple((B2 + C2) / 2))
    m.sprite(w1, "toile_pan_d", tuple((B2 + C2) / 2 - v2 * H2 / 2), float(np.linalg.norm(u2)) + 0.08, H2,
             ja.basis(u2, v2), "cut_canvas_a", flip=True)
    # tente gauche en A : pans inclines vers la gauche et vers la droite (exterieur clair, interieur dans l'ombre)
    for side, xg in (("g", -1.72), ("d", -0.38)):
        Lg = math.hypot(A[1] - 0.1, A[0] - xg)
        Rg = ja.basis((0, 0, 1) if side == "g" else (0, 0, -1), (A[0] - xg, A[1] - 0.1, 0))
        for k, (mat, off) in enumerate((("cut_tent_out", -0.025), ("cut_tent_in", 0.025))):
            cc = np.array(((A[0] + xg) / 2, (A[1] + 0.1) / 2, -0.38)) + Rg[:, 2] * off * (1 if side == "g" else -1)
            m.sprite(r, "toile_pan_%s_%d" % (side, k), tuple(cc), 1.0, Lg, Rg, mat, flip=(side == "d"))
    m.plane_xy(r, "toile_fond_tente", -1.7, 0.06, -0.4, A[1] - 0.12, -0.84, "cut_tent_back")
    # toile blanchie au fond a gauche (du piquet au poteau gauche)
    w2 = m.bone("wave_2", pivot=(-1.5, 1.28, -0.26))
    m.plane_xy(w2, "toile_fond", -1.96, 0.42, -1.06, 1.28, -0.26, "cut_cloth_white", sub=(0, 0, 0.8, 1))
    # --- caisse devant a gauche
    with m.prop("caisse"):
        ja.crate(m, r, "caisse", (-1.58, 0.0, 0.42), (-0.86, 0.52, 1.02), brace=None)
    # --- debris : planches brisees, bloc blanc, chiffon rouge, papiers, pierres blanches
    for i, (x, z, a, L, tilt) in enumerate(((-0.05, 0.95, 20, 0.7, 6), (0.55, 1.05, -30, 0.55, -5), (0.3, 0.7, 75, 0.5, 9),
                                            (-0.45, 1.2, -10, 0.45, 0))):
        m.box(r, "planche_%d" % i, x - L / 2, 0.04 + 0.03 * i, z - 0.06, x + L / 2, 0.09 + 0.03 * i, z + 0.06,
              {"all": "planks", "+x": "end", "-x": "end"}, rot=ja.rot(y=a, z=tilt))
    m.box(r, "bloc_blanc", 0.62, 0.0, 0.3, 0.9, 0.24, 0.52, {"all": "paper", "-y": None}, rot=ja.rot(y=-25, z=12))
    m.plane_xz(r, "chiffon_rouge", 0.75, 0.55, 1.0, 0.85, 0.055, "cut_cloth_red")
    for i, (x, z, a) in enumerate(((1.45, 0.75, 30), (1.7, 0.55, -20), (1.25, 1.05, 70))):
        m.box(r, "papier_%d" % i, x - 0.11, 0.0, z - 0.08, x + 0.11, 0.03 + 0.012 * i, z + 0.08, {"all": "paper", "-y": None},
              rot=ja.rot(y=a))
    for i, (x, z, s) in enumerate(((1.62, 0.95, 0.16), (1.9, 0.6, 0.13), (-0.7, 1.25, 0.12))):
        ja.rock(m, r, "pierre_%d" % i, (x, z), (s, s * 0.6, s * 0.8), rng, mat="bone")
    # --- vegetation
    ja.fern(m, r, "fougere_g", (-1.85, 0.0, 0.25), n=8, L=1.35, W=0.46, rng=rng, elev=(50, 78))
    ja.fern(m, r, "fougere_fond", (-0.4, 0.0, -1.1), n=5, L=0.9, W=0.34, rng=rng)
    for i, (x, z) in enumerate(((1.95, 0.95), (2.0, 0.3), (0.95, 1.2), (-0.2, 1.3), (-2.0, 0.9), (1.5, -0.3))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.3 + 0.06 * (i % 3), w=0.42, rng=rng)
    ja.patch(m, r, "sol", (0.0, 0.45), 3.2, 1.8, y=0.02)
    ja.patch(m, r, "sol_terre", (0.3, 0.75), 1.6, 0.9, y=0.045, mat="cut_patch_dirt")
    m.fx("fx_leaf_0", (-1.85, 1.3, 0.25))
    m.collide((-1.09, 0.0, 0.01, -0.91, 2.3, 0.19))
    m.collide((0.23, 0.0, -0.66, 0.41, 2.62, -0.44))
    m.collide((1.05, 0.0, 0.2, 1.3, 0.8, 0.36))
    m.collide((1.25, 0.8, 0.2, 1.55, 1.6, 0.4))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-10, pitch=22)


if __name__ == "__main__":
    main()
