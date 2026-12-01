"""jungle_bannieres_rituelles (1.37.0, groupe C) : portique rituel (case 13 de jungle.png).

Deux poteaux de bois sur des socles de pierre moussus, traverses courtes ligaturees en croix au sommet, poteau central
plus fin portant un crane et deux os croises, perche horizontale epaisse liee de bandes de corde d'un poteau a l'autre
en passant par le poteau central, deux bannieres tribales rouges a motifs (plans decoupes, bas dechire) qui ondulent, liens de
corde autour des poteaux, fougeres et herbes au pied. ~3.7 x 4.05 x 0.8 blocs (fougeres comprises : 5.5 x 4.05 x 1.9).
Os : wave_0 / wave_1 (bannieres, pivot au bord haut), fx_leaf_0. Colliders : socles, poteaux, poteau central.
    python3 tools/jungle/generate_jungle_bannieres_rituelles.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_c as jc  # noqa: E402

P = jc.P
NAME = "jungle_bannieres_rituelles"
PXC = 1.62                     # centre des poteaux exterieurs
HP = 0.18
TOP = 3.92
ROPE_Y = 3.36
REQUIRED = ("wave_0", "wave_1")


def build():
    m = jc.Model(NAME)
    r = m.root
    rng = random.Random(13)
    # ---- socles de pierre et poteaux exterieurs, traverses ligaturees
    for sx, nx in ((-1, "g"), (1, "d")):
        x = sx * PXC
        m.box(r, "socle_" + nx, x - 0.33, 0.0, -0.3, x + 0.33, 0.52, 0.3, {"all": "block_moss_j", "+y": "block_top"})
        m.box(r, "socle_%s_b" % nx, x - 0.25, 0.52, -0.23, x + 0.25, 0.64, 0.23, {"all": "block_dark_moss", "+y": "block_top"})
        jc.beam(m, r, "poteau_" + nx, x - HP, 0.64, -HP, x + HP, TOP, HP)
        jc.beam(m, r, "traverse_" + nx, x - 0.36, ROPE_Y + 0.08, -0.1, x + 0.36, ROPE_Y + 0.26, 0.1)
        for k, ang in enumerate((40.0, -40.0)):       # ligature en croix sur la face avant
            m.rbox(r, "ligature_%s_%d" % (nx, k), (x, ROPE_Y + 0.17, HP + P + 0.005 * k), (0.07, 0.42, 2 * P), "rope",
                   jc._rz(ang))
        for k, y in enumerate((ROPE_Y - 0.06, 2.42, 1.2)):  # liens de corde autour du poteau
            m.box(r, "lien_%s_%d" % (nx, k), x - HP - P, y - 0.05 - 0.03 * (k == 1), -HP - P, x + HP + P, y + 0.05,
                  HP + P, "rope")
        m.box(m.detail, "mousse_socle_" + nx, x - 0.3, 0.5, -0.27, x + 0.12, 0.56, 0.31, "moss")
    # ---- poteau central, crane, os croises
    jc.beam(m, r, "poteau_c", -0.095, 0.0, -0.095, 0.095, 4.0, 0.095)
    m.box(r, "lien_c", -0.115, ROPE_Y - 0.08, -0.115, 0.115, ROPE_Y + 0.04, 0.115, "rope")
    for k, ang in enumerate((38.0, -38.0)):
        m.rbox(r, "os_croise_%d" % k, (0.0, 3.47, -0.13 - 0.02 * k), (0.09, 0.82, 0.09), "bone", jc._rz(ang))
        for e in (-1, 1):
            c = np.array([0.0, 3.47, -0.13 - 0.02 * k]) + jc._rz(ang) @ np.array([0, e * 0.4, 0])
            m.rbox(r, "os_bout_%d_%d" % (k, e > 0), c, (0.17, 0.1, 0.13), "bone", jc._rz(ang))
    m.box(r, "crane", -0.24, 3.3, -0.2, 0.24, 3.72, 0.24, {"all": "bone", "+z": "skull"})
    m.box(r, "crane_haut", -0.2, 3.72, -0.16, 0.2, 3.79, 0.2, "bone")
    m.box(r, "machoire", -0.17, 3.18, -0.08, 0.17, 3.3, 0.21, {"all": "bone", "+z": "skull"})
    # ---- perche horizontale epaisse (branche ecorcee) d'un poteau a l'autre, liee par des bandes de corde
    jc.beam(m, r, "perche_g", -PXC - 0.22, ROPE_Y - 0.09, -0.09, 0.02, ROPE_Y + 0.09, 0.09, end=True)
    jc.beam(m, r, "perche_d", -0.02, ROPE_Y - 0.09 + P / 2, -0.085, PXC + 0.22, ROPE_Y + 0.09 + P / 2, 0.085, end=True)
    m.box(r, "noeud_perche_g", -0.3, ROPE_Y - 0.06, -0.1, -0.22, ROPE_Y + 0.12, 0.1, "wood_end")
    for k, x in enumerate((-1.2, -0.62, 0.62, 1.2)):
        m.box(r, "bande_perche_%d" % k, x - 0.05, ROPE_Y - 0.11 + (P / 2 if x > 0 else 0), -0.11, x + 0.05,
              ROPE_Y + 0.11 + (P / 2 if x > 0 else 0), 0.11, "rope")
    # ---- bannieres (plans decoupes, wave_ pivot au bord haut)
    for k, (x0, x1, h, mat) in enumerate(((-1.32, -0.36, 2.02, "cut_banner_a"), (0.36, 1.32, 1.82, "cut_banner_b"))):
        cx = (x0 + x1) / 2
        ytop = ROPE_Y - 0.04
        zb = 0.09 + 0.03
        wv = m.bone("wave_%d" % k, pivot=(cx, ytop, zb))
        m.plane(wv, "banniere_%d" % k, (cx, ytop - h / 2, zb), (x1 - x0, h), mat)
        for j, f in enumerate((0.12, 0.5, 0.88)):      # boucles de corde qui tiennent la banniere
            xx = x0 + (x1 - x0) * f
            m.box(wv, "boucle_%d_%d" % (k, j), xx - P, ytop - 0.08, zb - P / 2 - 0.02, xx + P, ytop + 0.16, zb - P / 4,
                  "rope")
    # ---- vegetation
    jc.fern(m, r, "fougere_g", (-2.05, 0.0, 0.2), 1.25, 7, rng, 15, tilt=(20, 52))
    jc.fern(m, r, "fougere_g2", (-1.35, 0.0, 0.5), 0.6, 6, rng, 40)
    jc.fern(m, r, "fougere_d", (2.05, 0.0, 0.15), 1.2, 7, rng, 0, tilt=(20, 52))
    jc.fern(m, r, "fougere_d2", (1.15, 0.0, 0.45), 0.6, 6, rng, 25)
    jc.fern(m, r, "fougere_c", (0.3, 0.0, 0.3), 0.45, 5, rng, 50)
    for k, (x, z, wd, hg) in enumerate(((-1.95, 0.55, 0.6, 0.38), (1.95, 0.5, 0.6, 0.36), (-0.55, 0.35, 0.45, 0.28),
                                        (0.75, 0.3, 0.45, 0.26), (-1.2, -0.35, 0.5, 0.32))):
        jc.bush(m, m.detail, "touffe_%d" % k, (x, 0.0, z), wd, hg, rng)
    for k, (x, z) in enumerate(((-0.8, 0.35), (-0.3, 0.2), (0.6, 0.3), (1.0, -0.2), (-1.1, -0.25), (0.0, -0.3))):
        jc.grass(m, m.detail, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.18, 0.3), 0.38, rng)
    m.fx("fx_leaf_0", (0.0, 3.8, 0.2))
    # ---- colliders
    for sx in (-1, 1):
        x = sx * PXC
        m.collide((x - 0.33, 0.0, -0.3, x + 0.33, 0.64, 0.3))
        m.collide((x - HP, 0.64, -HP, x + HP, TOP, HP))
    m.collide((-0.12, 0.0, -0.12, 0.12, 4.0, 0.12))
    return m


def main():
    return jc.finish(build(), light=0, required=REQUIRED, yaw=-6, pitch=10)


if __name__ == "__main__":
    main()
