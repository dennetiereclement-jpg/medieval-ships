"""jungle_epave_tente (1.37.0, groupe A) : epave de tente (case 19 de jungle.png).

Tente effondree : deux chevalets de perches croisees ligaturees en haut (gauche et centre) et leur faitiere, poteau
droit tombe en biais (traverse en croix) ; versant arriere (interieur dans l'ombre), versant avant effondre en trois
pans troues et effiloches (le dernier couche au sol), pan droit qui pend vers le poteau tombe, pignon sombre, toile
blanchie au fond a gauche sur un piquet ; caisse devant a gauche,
planches brisees, chiffon rouge, papiers et pierres blanches au sol ; fougeres et herbes.
~4 x 2.7 x 3.3 blocs. Os : wave_0 / wave_3 (pans avant effondres), wave_1 (pan droit), wave_2 (toile du fond),
fx_leaf_0.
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
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3", "fx_leaf_0")


def pole(m, r, name, base, length, R, w=0.18):
    """Poteau d'ecorce (repere tourne autour de sa base) ; renvoie (repere, sommet monde)."""
    fr = m.frame(base, R)
    x, y, z = base
    y0 = y + 0.05 + w * 0.6 * abs(R[1, 0]) + w * 0.6 * abs(R[1, 2])
    with m.prop(name):
        m.box(r, name, x - w / 2, y0, z - w / 2, x + w / 2, y + length, z + w / 2, {"all": "bark", "+y": "end"}, frame=fr)
    return fr, fr.apply((x, y + length, z))


def rod(m, r, name, a, b, w=0.17, mat="bark"):
    """Perche d'ecorce de a a b (deplacable d'un bloc)."""
    with m.prop(name):
        return ja.rope_line(m, r, name, a, b, th=w, mat=mat, n=1)


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(19)
    # --- chevalets croises lies en haut (gauche et centre), faitiere, poteau droit tombe, piquet du fond
    L = np.array([-1.0, 2.12, 0.0])            # croisement du chevalet gauche
    C = np.array([0.32, 2.48, -0.55])          # croisement du chevalet central
    for nm, X, s in (("g", L, 1), ("c", C, -1)):
        for k, (dx, dz) in enumerate(((-0.13 * s, 0.45), (0.13 * s, -0.45))):
            base = X + np.array([dx, -X[1] + 0.09, dz])
            top = X + (X - base) * 0.16
            rod(m, r, "chevalet_%s_%d" % (nm, k), tuple(base), tuple(top), w=0.16)
        ja.lashing(m, m.detail, "ligature_%s" % nm, tuple(X), 0.17, h=0.16)
    rod(m, r, "faitiere", tuple(L + np.array([-0.18, 0.02, 0.03])), tuple(C + np.array([0.15, 0.02, -0.06])), w=0.1)
    fd, Cr = pole(m, r, "poteau_d", (1.12, 0.0, 0.28), 1.9, ja.rot(z=-26, x=4))
    fs, S = pole(m, r, "piquet_fond", (-1.98, 0.0, -0.3), 1.3, ja.rot(z=8), w=0.13)
    m._prop = "poteau_d"
    m.box(r, "poteau_d_traverse", 1.12 - 0.3, 1.72, 0.28 - 0.035, 1.12 + 0.3, 1.79, 0.28 + 0.035, "beam_h",
          frame=m.frame((1.12, 1.75, 0.28), ja.rot(z=38), fd))
    m._prop = None
    ja.lashing(m, m.detail, "ligature_d", (1.12, 1.68, 0.28), 0.18, h=0.16, frame=fd)
    u = C - L
    un = u / np.linalg.norm(u)
    W = float(np.linalg.norm(u)) + 0.3
    mid = (L + C) / 2

    def pane(bone, name, top_c, down, length, mat, sub=None, flip=False, off=0.0, wf=1.0, shift=0.0):
        """Pan de toile : bord haut le long de la faitiere (centre top_c decale de shift), descend selon down sur
        length ; largeur W * wf."""
        d = np.array(down, float)
        d = d - un * np.dot(d, un)
        d /= np.linalg.norm(d)
        R = ja.basis(un, -d)
        t0 = np.array(top_c) + un * shift
        c = t0 + d * length / 2 + R[:, 2] * off
        m.sprite(bone, name, tuple(c), W * wf, length, R, mat, sub=sub, flip=flip)
        return t0 + d * length
    # versant arriere jusqu'au sol (exterieur clair, interieur dans l'ombre)
    back = np.array([0.0, -1.0, -0.62])
    lb = (mid[1] - 0.05) / 0.85
    for k, (mat, off) in enumerate((("cut_tent_out", -0.025), ("cut_tent_in", 0.025))):
        pane(r, "toile_arriere_%d" % k, mid + np.array([0, 0.02, -0.03]), back, lb, mat, off=off)
    # versant avant effondre : trois pans de plus en plus raides, le dernier couche au sol
    w0 = m.bone("wave_0", pivot=tuple(mid))
    f1 = pane(w0, "toile_avant_haut", mid + np.array([0, 0.04, 0.05]), (0, -0.62, 0.78), 0.95, "cut_wreck_b",
              sub=(0.2, 0, 1, 0.7), wf=0.72, shift=0.24)
    w3 = m.bone("wave_3", pivot=tuple(f1))
    f2 = pane(w3, "toile_avant_bas", f1 + np.array([0, 0.03, -0.02]), (0.25, -1.0, 0.3), max(0.3, f1[1] - 0.1),
              "cut_wreck_a", wf=0.55, shift=0.12)
    m.plane_xz(r, "toile_sol", -0.55, 0.62, 0.9, 1.3, 0.075, "cut_wreck_b", sub=(0, 0.3, 1, 1))
    # pan droit : du chevalet central vers le poteau tombe, il pend en lambeaux
    B2, C2 = C + np.array([0.04, -0.06, 0.12]), Cr + np.array([-0.04, -0.06, 0.06])
    u2 = C2 - B2
    v2 = -(np.array([0.0, -1.0, 0.25]) - u2 * np.dot([0.0, -1.0, 0.25], u2) / np.dot(u2, u2))
    v2 /= np.linalg.norm(v2)
    H2 = 1.35
    w1 = m.bone("wave_1", pivot=tuple((B2 + C2) / 2))
    m.sprite(w1, "toile_pan_d", tuple((B2 + C2) / 2 - v2 * H2 / 2), float(np.linalg.norm(u2)) + 0.08, H2,
             ja.basis(u2, v2), "cut_wreck_a", flip=True)
    # pignon gauche : fond sombre triangulaire sous le chevalet
    m.plane_zy(r, "toile_pignon", -0.75, 0.06, 0.75, L[1] - 0.1, L[0] - 0.12, "cut_tent_back")
    # toile blanchie au fond a gauche (du piquet au chevalet gauche)
    w2 = m.bone("wave_2", pivot=(-1.5, 1.28, -0.26))
    m.plane_xy(w2, "toile_fond", -1.96, 0.42, -1.12, 1.28, -0.26, "cut_cloth_white", sub=(0, 0, 0.8, 1))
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
    ja.fern(m, r, "fougere_g", (-1.95, 0.0, -0.05), n=7, L=1.05, W=0.42, rng=rng, elev=(50, 78))
    ja.fern(m, r, "fougere_fond", (-0.7, 0.0, -2.0), n=5, L=0.9, W=0.34, rng=rng)
    for i, (x, z) in enumerate(((1.95, 0.95), (2.0, 0.3), (0.95, 1.2), (-0.2, 1.3), (-2.0, 0.9), (1.5, -0.3))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.3 + 0.06 * (i % 3), w=0.42, rng=rng)
    ja.patch(m, r, "sol", (0.0, 0.45), 3.2, 1.8, y=0.02)
    ja.patch(m, r, "sol_terre", (0.3, 0.75), 1.6, 0.9, y=0.045, mat="cut_patch_dirt")
    m.fx("fx_leaf_0", (-1.95, 1.1, -0.05))
    m.collide((-1.22, 0.0, -0.5, -0.8, 2.2, 0.5))
    m.collide((0.1, 0.0, -1.05, 0.55, 2.55, -0.05))
    m.collide((1.05, 0.0, 0.2, 1.3, 0.8, 0.36))
    m.collide((1.25, 0.8, 0.2, 1.55, 1.6, 0.4))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-10, pitch=22)


if __name__ == "__main__":
    main()
