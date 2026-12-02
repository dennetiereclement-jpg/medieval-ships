"""bataille_stock_ravitaillement (1.39.0, groupe C, 6 couleurs) : stock de ravitaillement (case 11 de ref139/bataille.png).

A gauche, un tonneau cercle au sol et un second tonneau pose sur une caisse ; au centre, un mat en croix (traverse
liee de corde, embouts) portant une banniere de la couleur (epees croisees, bas dechire : os wave_0), un gros sac de
toile noue devant, une caisse a cote ; derriere, deux caisses empilees (celle du haut ouverte, planche cassee) ; a
droite, un heaume d'acier arrondi pose sur une caisse basse, un chiffon de la couleur jete sur son bord. Eclats de
pierre, cailloux, paille eparse, debris de planches et herbes au pied (pas de plateforme). ~4.3 x 3.4 x 2.2 blocs. Os : wave_0.
    python3 tools/bataille/generate_bataille_stock_ravitaillement.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_c as bc  # noqa: E402

P = bc.P
NAME = "bataille_stock_ravitaillement"
REQUIRED = ("wave_0",)
PX, PZ = -0.08, -0.36          # mat
BAR_Y = 2.92                   # traverse


def build():
    m = bc.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(11)
    # ---- tonneaux et caisse de gauche
    bc.barrel(m, r, "tonneau_bas", (-1.6, 0.0, 0.36), 0.9, 0.5)
    bc.crate(m, r, "caisse_g", -1.56, 0.0, -0.72, -0.58, 0.9, 0.16)
    bc.barrel(m, r, "tonneau_haut", (-1.07, 0.9, -0.26), 0.95, 0.47)
    # ---- mat en croix et banniere
    bc.beam(m, r, "mat", PX - 0.09, 0.0, PZ - 0.09, PX + 0.09, 3.38, PZ + 0.09)
    bc.pole_h(m, r, "traverse", PX - 0.34, 1.02, BAR_Y, PZ + 0.18, th=0.15, caps=False, ropes=(0.16, 0.86))
    m.box(r, "ligature", PX - 0.11, BAR_Y - 0.14, PZ - 0.11, PX + 0.11, BAR_Y + 0.12, PZ + 0.11, "rope")
    wb = m.bone("wave_0", pivot=(0.5, BAR_Y, PZ + 0.18))
    bc.banner(m, wb, "banniere", 0.13, 0.89, BAR_Y, PZ + 0.18, 1.62, "banner_stock", lanes=2, yaw=8.0)
    # ---- sac de toile, caisse avant
    bc.sack(m, r, "sac", (-0.36, 0.0, 0.42), 0.98, 1.08, 0.78)
    bc.crate(m, r, "caisse_av", 0.14, 0.0, -0.02, 0.9, 0.78, 0.74)
    m.box(r, "caisse_av_couvercle", 0.1, 0.78, 0.0, 0.94, 0.84, 0.66, {"all": "wood_h", "+y": "crate_top"})
    # ---- caisses empilees derriere (celle du haut ouverte)
    bc.crate(m, r, "caisse_ar", -0.56, 0.0, -1.02, 0.12, 0.72, -0.46)
    bc.crate(m, r, "caisse_ar2", -0.5, 0.72, -0.98, 0.04, 1.18, -0.52, lid=False)
    m.set_group("planche")
    bc.beam(m, r, "planche_cassee", -0.44, 1.12, -0.6, -0.02, 1.17, -0.48)
    m.set_group(None)
    m.group_rot["planche"] = [(bc._rz(18.0), (-0.44, 1.12, -0.54))]
    # ---- heaume sur une caisse basse a droite, caisse du fond
    bc.crate(m, r, "caisse_d", 0.98, 0.0, -0.36, 1.96, 0.58, 0.5)
    bc.helmet(m, r, "heaume", (1.34, 0.58, 0.04), 0.38, 0.48)
    # chiffon de la couleur jete sur le bord de la caisse : pan sur le couvercle, pan qui pend devant
    m.box(r, "chiffon_dessus", 1.6, 0.58, 0.18, 1.9, 0.58 + P, 0.5 + P, {"all": "cloth", "+y": "cloth"})
    m.plane(d, "cut_chiffon", (1.6, 0.26, 0.5 + 1.5 * P), (1.9, 0.58 + P, 0.5 + 1.5 * P), "+z", "rag")
    bc.crate(m, r, "caisse_d2", 1.18, 0.0, -1.0, 1.84, 0.5, -0.4)
    # ---- debris de planches, eclats, herbes
    for i, (x, z, yaw) in enumerate(((-0.9, 0.95, 20.0), (1.6, 0.85, -35.0), (0.6, 0.98, 60.0))):
        g = "debris_%d" % i
        m.set_group(g)
        bc.beam(m, d, "debris_planche", x - 0.26, 0.003, z - 0.05, x + 0.26, 0.06, z + 0.05)
        m.set_group(None)
        m.group_rot[g] = [(bc._ry(yaw), (x, 0.03, z))]
    bc.debris(m, d, "eclat", ((-2.05, 0.9), (-1.3, 1.0), (-0.1, 1.05), (1.1, 0.95), (2.05, 0.75), (2.1, -0.2),
                              (-2.1, -0.4), (0.45, -0.85), (-0.25, 0.98, 0.16), (1.9, 1.0, 0.18)), rng)
    # paille eparse (plans couches) et touffes seches, cailloux en plus
    for i, (x0, z0, sx, sz) in enumerate(((-2.2, 0.82, 0.5, 0.4), (-1.1, 0.92, 0.44, 0.34), (0.95, -0.98, 0.4, 0.34),
                                          (-0.95, -1.0, 0.36, 0.3))):
        m.plane(d, "cut_paille_%d" % i, (x0, 0.008 + i / 256.0, z0), (x0 + sx, 0.008 + i / 256.0, z0 + sz), "+y",
                "straw_%d" % (i % 2))
    bc.tuft(m, d, "paille_debout", (-1.95, 0.0, 0.98), 0.3, rng, mat=("dry_0", "dry_1"))
    bc.tuft(m, d, "paille_debout", (0.12, 0.0, 0.92), 0.26, rng, mat=("dry_0", "dry_1"))
    bc.debris(m, d, "caillou", ((-1.62, 1.14), (-0.62, 1.18), (0.82, 1.16), (1.42, 1.12), (2.2, 0.35), (-2.2, 0.2)), rng,
              size=(0.1, 0.18))
    bc.grass(m, d, "herbe_haute", ((-2.05, 0.55, 0.4), (2.15, 0.25, 0.52), (2.05, 0.8, 0.38), (-1.0, 0.95, 0.3)), rng,
             mats=("tall_0", "tall_1"))
    bc.grass(m, d, "herbe", ((-2.0, 1.0), (-1.55, 1.05), (-0.65, 1.12), (0.3, 1.0), (0.95, 0.9), (1.5, 1.0), (2.15, -0.6),
                             (-2.05, -0.8), (-0.9, -0.95), (0.7, -0.95), (1.95, 0.45)), rng)
    # ---- colliders : tonneaux, caisses, sac, mat (pas les petits debris)
    m.collide((-2.06, 0.0, -0.12, -1.14, 0.95, 0.8))
    m.collide((-1.56, 0.0, -0.72, -0.58, 0.9, 0.16))
    m.collide((-1.51, 0.9, -0.7, -0.63, 1.9, 0.18))
    m.collide((PX - 0.09, 0.0, PZ - 0.09, PX + 0.09, 3.38, PZ + 0.09))
    m.collide((-0.85, 0.0, 0.03, 0.14, 1.08, 0.84))
    m.collide((0.14, 0.0, -0.02, 0.9, 0.84, 0.74))
    m.collide((-0.56, 0.0, -1.02, 0.12, 1.18, -0.46))
    m.collide((0.98, 0.0, -1.0, 1.96, 0.58, 0.5))
    m.collide((0.95, 0.58, -0.35, 1.73, 1.28, 0.47))
    return m


def main():
    return bc.finish(build(), light=0, required=REQUIRED, variants=True, yaw=-16, pitch=14, nogrow=("tonneau",))


if __name__ == "__main__":
    main()
