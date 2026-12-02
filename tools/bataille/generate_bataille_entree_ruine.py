"""bataille_entree_ruine (1.39.0, groupe C, 6 couleurs) : entree en ruine (case 9 de ref139/bataille.png).

Porte de pierre en encorbellement qu'on PASSE dessous : murs exterieurs bas, piliers interieurs plus hauts, deux
gradins qui resserrent la baie vers le haut, sommet ouvert ou repose une perche (embouts de laiton, liens de corde)
portant une banniere de la couleur (epees croisees, bas dechire en longues lanieres : os wave_0). Tonneaux et caisses
au pied des deux murs, dalles du chemin, eclats, lierre sur le mur gauche, mousse et herbes.
Passage libre : 2.35 blocs de large x 2.7 de haut (la banniere est un tissu sans collision).
~5.6 x 4.0 x 2.4 blocs. Os : wave_0.
    python3 tools/bataille/generate_bataille_entree_ruine.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_c as bc  # noqa: E402

P = bc.P
NAME = "bataille_entree_ruine"
REQUIRED = ("wave_0",)
Z0, Z1 = -0.42, 0.42
XL, XR = -1.25, 1.1          # bords de la baie au sol
POLE_Y = 3.83


def build():
    m = bc.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(9)
    H = (0.42, 0.48, 0.52)
    # ---- cote gauche : mur exterieur bas, pilier interieur, gradins
    lw, ltop = bc.wall(m, r, "mur_g", -2.76, -1.9, 0.0, 2.7, Z0, Z1, rng, heights=H, lengths=(0.42, 0.44), moss_rows=1,
                       moss_p=0.2)
    lp = bc.pier(m, r, "pilier_g", -1.9, XL, 0.0, 3.2, Z0 - P, Z1 + P, rng, heights=H, moss_p=0.1, top_moss=False)
    ls1 = bc.lintel(m, r, "gradin_g1", XL, -0.95, 2.7, 3.2, Z0, Z1, rng, pieces=(0.3,))
    ls2 = bc.lintel(m, r, "gradin_g2", -1.62, -0.45, 3.2, 3.76, Z0 + P, Z1 - P, rng, pieces=(0.58, 0.6), mat="rock")
    # ---- cote droit
    rp = bc.pier(m, r, "pilier_d", XR, 2.1, 0.0, 3.2, Z0 - P, Z1 + P, rng, heights=H, moss_p=0.1, top_moss=False)
    rw, rtop = bc.wall(m, r, "mur_d", 2.1, 2.76, 0.0, 3.08, Z0, Z1, rng, heights=H, lengths=(0.66,), moss_rows=1,
                       moss_p=0.2)
    rs1 = bc.lintel(m, r, "gradin_d1", 0.85, XR, 2.75, 3.2, Z0, Z1, rng, pieces=(0.25,))
    rs2 = bc.lintel(m, r, "gradin_d2", 0.55, 1.72, 3.2, 3.76, Z0 + P, Z1 - P, rng, pieces=(0.58, 0.6), mat="rock")
    # bloc arrache au sommet du pilier droit (pose de travers)
    bc.fallen_block(m, "bloc_haut", (1.9, 3.2, 0.05), (0.4, 0.3, 0.5), yaw=12, tilt=0, mat="rock")
    # ---- perche et banniere (couleur du tissu)
    bc.pole_h(m, r, "perche", -1.12, 1.26, POLE_Y + 0.02, 0.0, th=0.18, ropes=(-0.36, 0.08, 0.5))
    wb = m.bone("wave_0", pivot=(0.07, POLE_Y + 0.02, 0.0))
    bc.banner(m, wb, "banniere", -0.38, 0.52, POLE_Y + 0.02, 0.0, 2.75, "banner_gate", lanes=3, yaw=8.0)
    # ---- mousse et lierre
    for b in ls2 + rs2 + ltop[:2] + rtop[:2]:
        if rng.random() < 0.4:
            bc.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P * rng.choice((1, 1.5)), cover=rng.uniform(0.4, 0.7),
                        over=P / 2, sides=("+z",), fr=0.22, frb=d)
    zf = Z1 + 2 * P + 1.0 / 64
    for b in lw:
        if b.lo[1] > 0.4 and rng.random() < 0.55:
            bc.ivy_patch(m, d, "cut_lierre_mg", b, "+z", b.lo[0] + 0.03, b.hi[0] - 0.03, b.hi[1] + 0.04,
                         (b.hi[1] - b.lo[1]) + 0.1, off=3 * P + rng.choice((0, 1)) / 64.0)
    for i, (x, L) in enumerate(((-2.55, 2.1), (-2.2, 1.4), (-1.62, 0.9), (2.5, 1.1), (-1.0, 0.6))):
        top = 2.72 if x < -1.9 else (3.22 if x < -1.25 else (3.78 if x < 0 else 3.1))
        bc.ivy(m, d, "cut_lierre", (x, top, zf + (i % 2) / 64.0), L, "+z", w=0.44, rng=rng)
    bc.ivy(m, d, "cut_lierre_dos", (-2.3, 2.72, Z0 - 2 * P - 1.0 / 64), 1.5, "+z", w=0.44, rng=rng)
    bc.ivy(m, d, "cut_lierre_flanc", (-2.76 - 2 * P, 2.7, 0.05), 1.7, "-x", w=0.4, rng=rng)
    # ---- tonneaux et caisses au pied des murs
    bc.barrel(m, r, "tonneau_g", (-2.22, 0.0, 0.8), 0.86, 0.36)
    bc.crate(m, r, "caisse_g", -1.78, 0.0, 0.5, -1.28, 0.5, 1.0)
    bc.crate(m, r, "caisse_g2", -1.86, 0.0, -0.98, -1.32, 0.46, -0.5)
    bc.crate(m, r, "caisse_g3", -1.7, 0.5, 0.56, -1.36, 0.8, 0.9, lid=False)
    bc.crate(m, r, "caisse_d", 1.24, 0.0, 0.5, 1.8, 0.54, 1.02)
    bc.crate(m, r, "caisse_d2", 1.3, 0.54, 0.58, 1.66, 0.86, 0.92)
    bc.barrel(m, r, "tonneau_d", (2.25, 0.0, 0.78), 0.8, 0.36)
    bc.barrel(m, r, "tonneau_d2", (2.32, 0.0, -0.8), 0.74, 0.33)
    # planche cassee appuyee contre la caisse gauche
    m.set_group("planche")
    bc.beam(m, r, "planche", -1.07, 0.003, 0.62, -0.92, 0.703, 0.68)
    m.set_group(None)
    m.group_rot["planche"] = [(bc._rz(22.0), (-1.07, 0.0, 0.65))]
    # ---- dalles du chemin, eclats, herbes
    walls = [(-2.8, Z0 - 0.06, XL + 0.02, Z1 + 0.06), (XR - 0.02, Z0 - 0.06, 2.8, Z1 + 0.06),
             (-2.62, 0.4, -1.2, 1.2), (1.18, 0.4, 2.65, 1.2), (-1.9, -1.0, -1.28, -0.46), (1.95, -1.15, 2.7, -0.45)]
    bc.paving(m, d, "dalle", -1.5, 1.35, -1.15, 1.2, rng, 22, size=(0.24, 0.42), th=(2, 2, 3), avoid=walls)
    bc.fallen_block(m, "bloc_tombe", (-0.65, 0.0, 0.95), (0.42, 0.28, 0.36), yaw=14, tilt=6)
    bc.fallen_block(m, "bloc_tombe", (0.85, 0.0, -0.95), (0.4, 0.3, 0.34), yaw=-20, tilt=-5, mat="rock_moss")
    bc.debris(m, d, "eclat", ((-1.05, 1.1), (-0.2, 1.15), (0.35, 0.95), (0.95, 1.12), (-2.75, 1.05), (2.75, 1.1),
                              (-0.4, -0.75), (0.3, -1.05), (-2.6, -0.7), (1.5, -0.75)), rng)
    bc.grass(m, d, "herbe_haute", ((-2.75, 0.7, 0.45), (2.85, 0.4, 0.5), (-1.15, 0.5, 0.38), (1.0, 0.55, 0.42),
                                   (0.6, 1.15, 0.34)), rng, mats=("tall_0", "tall_1"))
    bc.grass(m, d, "herbe", ((-2.5, 1.15), (-1.55, 1.15), (0.1, 1.2), (1.55, 1.15), (2.6, 1.2), (-0.9, -0.6),
                             (0.6, -0.7), (-2.2, -0.8), (1.7, -1.0), (-0.1, 0.6)), rng)
    bc.tuft(m, d, "plante_seche", (0.45, 0.0, 0.62), 0.42, rng, mat=("dry_0", "dry_1"))
    # ---- colliders : murs, gradins, tonneaux et caisses (le passage reste libre)
    m.collide((-2.78, 0.0, -0.47, XL, 2.7, 0.47))
    m.collide((-1.9, 2.7, -0.47, -0.95, 3.2, 0.47))
    m.collide((-1.62, 3.2, -0.42, -0.45, 3.76, 0.42))
    m.collide((XR, 0.0, -0.47, 2.78, 2.75, 0.47))
    m.collide((0.85, 2.75, -0.47, 2.78, 3.2, 0.47))
    m.collide((0.55, 3.2, -0.42, 1.72, 3.76, 0.42))
    m.collide((-2.58, 0.0, 0.44, -1.28, 0.86, 1.16))
    m.collide((1.24, 0.0, 0.42, 2.61, 0.86, 1.14))
    m.collide((-1.86, 0.0, -0.98, -1.32, 0.46, -0.5))
    m.collide((1.99, 0.0, -1.13, 2.65, 0.74, -0.47))
    return m


def main():
    return bc.finish(build(), light=0, required=REQUIRED, variants=True, yaw=-14, pitch=12)


if __name__ == "__main__":
    main()
