"""bataille_palissade_camp (1.40.0, groupe K, 6 couleurs) : palissade de camp (case 15 de siege.png).

Quatorze pieux serres de bois chaud (deux teintes), hauteurs inegales, tailles en longue pointe claire (8 facettes de bois
taille a vif), chacun ceint de deux frettes de fer rivetees (en bas et a mi-hauteur) ; planches sombres derriere les
jours. Deux bannieres de la couleur pendues devant la palissade a des barres a embouts et bagues dorees tenues par des
pattes de fer : la grande au milieu, la petite a droite (galons or, epees croisees or, bas dechire en dents, accrocs).
Pierres taillees claires eboulees au pied (un tas sous la grande banniere, un autre a droite), touffes d'herbe
jaune-vert, plaques de mousse.
~6 x 3.2 x 1.2 blocs. Os : wave_0 (grande banniere), wave_1 (petite banniere). Colliders : chaque pieu.
    python3 tools/bataille/generate_bataille_palissade_camp.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

NAME = "bataille_palissade_camp"
REQUIRED = ("wave_0", "wave_1")
# pieux : (x, longueur, section, inclinaison avant, inclinaison laterale, rotation, bois, z)
STAKES = [
    (-2.74, 2.62, 0.36, 1.0, 2.5, 0, "log", 0.0),
    (-2.32, 2.36, 0.34, -1.0, 0.0, 3, "rlog", 0.03),
    (-1.9, 3.02, 0.38, 0.0, 0.0, 0, "log", 0.0),
    (-1.47, 2.5, 0.34, 1.0, 0.0, -2, "log", 0.02),
    (-1.05, 2.42, 0.36, 0.0, 0.0, 0, "rlog", 0.0),
    (-0.63, 2.86, 0.36, -1.0, 0.0, 2, "log", -0.02),
    (-0.21, 3.18, 0.38, 0.0, 0.0, 0, "rlog", 0.0),
    (0.21, 2.72, 0.34, 1.0, 0.0, 0, "log", 0.02),
    (0.63, 2.62, 0.36, 0.0, 0.0, -3, "rlog", 0.0),
    (1.05, 2.98, 0.38, -1.0, 0.0, 0, "log", 0.0),
    (1.47, 3.1, 0.36, 0.0, 0.0, 2, "log", -0.02),
    (1.89, 2.66, 0.34, 1.0, 0.0, 0, "rlog", 0.02),
    (2.31, 2.84, 0.36, 0.0, 0.0, 0, "log", 0.0),
    (2.73, 2.46, 0.36, -1.0, -2.5, 0, "rlog", 0.0),
]
ZB = 0.26                       # face avant des pieux (pattes des barres)
# bannieres : (x0, x1 de la barre, hauteur de la barre, largeur, hauteur de toile, sprite, x des pattes)
BANNERS = ((-0.66, 0.66, 2.36, 0.98, 1.8, "cut_banner_a", (-0.42, 0.42)),
           (1.66, 2.54, 1.84, 0.74, 1.34, "cut_banner_b", (1.89, 2.31)))


def build(seed=0, dz=0.0, shift=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(15 + seed)
    stakes = [(x + (shift if i % 3 == 1 else 0.0), h, w, ax, az, yaw, wood, z + (dz if i % 2 else 0.0))
              for i, (x, h, w, ax, az, yaw, wood, z) in enumerate(STAKES)]
    bk.palisade(m, r, "pieu", stakes, bands=((0.48, 0.62), (1.52, 1.66)), rng=rng)
    # ---- bannieres sur leurs barres
    zbar = ZB + 0.1
    for k, (x0, x1, y, bw, bh, spr, pattes) in enumerate(BANNERS):
        bk.banner_bar(m, r, "barre_%d" % k, x0, x1, y, zbar, brackets=pattes, zb=ZB - 0.06)
        cx = (x0 + x1) / 2
        zc = zbar + 0.065
        wb = m.bone("wave_%d" % k, pivot=(cx, y - 0.02, zc))
        m.plane(wb, "banniere_%d" % k, (cx, y - 0.02 - bh / 2, zc), (bw, bh), spr)
    # ---- pierres taillees claires au pied (sous la grande banniere, a droite, quelques-unes a gauche)
    pts = [(-0.38, 0.5, 0.42, 0.3, 0.34, 8.0), (0.08, 0.46, 0.36, 0.22, 0.3, -12.0), (0.46, 0.52, 0.3, 0.26, 0.28, 18.0),
           (-0.12, 0.5, 0.32, 0.2, 0.26, 5.0, 0.21), (-0.64, 0.62, 0.26, 0.18, 0.22, -20.0), (0.3, 0.78, 0.2, 0.12, 0.18, 30.0),
           (1.3, 0.52, 0.3, 0.24, 0.28, -6.0), (1.72, 0.5, 0.38, 0.2, 0.3, 14.0), (2.12, 0.54, 0.34, 0.3, 0.3, -18.0),
           (2.55, 0.48, 0.3, 0.2, 0.26, 10.0), (1.9, 0.52, 0.26, 0.16, 0.22, 25.0, 0.2), (2.4, 0.78, 0.2, 0.12, 0.18, -30.0),
           (-2.6, 0.5, 0.26, 0.16, 0.22, 15.0), (-1.75, 0.55, 0.22, 0.14, 0.2, -10.0), (-2.15, 0.72, 0.16, 0.1, 0.14, 35.0)]
    if seed:
        pts = [(p[0] + rng.uniform(-0.02, 0.02),) + tuple(p[1:5]) + (p[5] + rng.uniform(-4, 4),) + tuple(p[6:]) for p in pts]
    bk.stone_pile(m, r, "pierre", pts, rng)
    # ---- sol : plaques, herbes
    for k, (x, z, sx, sz, mat, yaw) in enumerate(((-2.0, 0.52, 1.6, 0.6, "cut_patch_moss", 8),
                                                  (0.0, 0.62, 1.4, 0.6, "cut_patch_dirt", -10),
                                                  (2.0, 0.6, 1.6, 0.6, "cut_patch_moss", 12),
                                                  (-0.9, 0.55, 0.9, 0.45, "cut_patch_yellow", 20),
                                                  (1.0, 0.7, 0.8, 0.4, "cut_patch_yellow", -25))):
        bk.patch(m, r, "plaque_%d" % k, (x, z), sx, sz, y=(0.018, 0.03, 0.022, 0.04, 0.046)[k], mat=mat, yaw=yaw)
    for k, (x, z, tall) in enumerate(((-2.95, 0.42, True), (-2.4, 0.62, False), (-1.55, 0.48, True), (-1.1, 0.62, True),
                                      (-0.62, 0.78, False), (0.7, 0.62, True), (1.05, 0.48, False), (1.5, 0.78, True),
                                      (2.75, 0.7, True), (2.98, 0.35, False), (-2.0, -0.35, True), (0.4, -0.36, True),
                                      (2.2, -0.34, False))):
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.28, 0.44) if tall else rng.uniform(0.18, 0.26), 0.38, rng,
                tall=tall)
    return m


VARIANTS = [dict()] + [dict(seed=k) for k in range(1, 16)] + [dict(seed=k, dz=0.02, shift=0.02) for k in range(10)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=True, required=REQUIRED, yaw=-10, pitch=12)


if __name__ == "__main__":
    main()
