"""bataille_ratelier_armes (1.39.0, groupe C, 6 couleurs) : rateliers d'armes abandonne (case 15 de ref139/bataille.png).

Un ratelier de bois (deux montants coiffes d'une planchette un peu tournee, traverse haute et traverse basse) contre
lequel s'appuient trois lances (hampes inclinees, fers en feuille d'acier, douilles dorees) ; a gauche, un bouclier
peint de la couleur (croix doree, umbo, bordure de fer) appuye de biais ; a droite, deux tonneaux (l'un ouvert, des
baguettes qui en depassent) et un mat en croix portant une banniere de la couleur a bandes dorees (epees croisees,
bas dechire : os wave_0). Dalles, eclats et herbes au pied. ~3.9 x 3.0 x 1.7 blocs. Os : wave_0.
    python3 tools/bataille/generate_bataille_ratelier_armes.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_c as bc  # noqa: E402

P = bc.P
NAME = "bataille_ratelier_armes"
REQUIRED = ("wave_0",)
RZ = -0.18                      # profondeur des montants du ratelier
RX0, RX1 = -1.24, 0.22          # montants
TOP = 1.7
MX, MZ = 1.12, -0.42             # mat de la banniere
BAR_Y = 2.48
# lances : (x du pied, bois de la hampe, inclinaison laterale en degres, longueur) ; reglage choisi pour qu'aucune fente
# parasite n'apparaisse entre les fers, les hampes et les traverses dans les vues de l'audit
BX = 0.84                          # tonneau ouvert (le second est 0.8 plus a droite ; reglage sans fente)
CAPS, CAP_YAW = 0.1, 15.0          # demi-cote et rotation des chapeaux (reglage sans fente parasite a l'audit)
SPEARS = ((-0.983, "wood_v", -2.81, 2.64), (-0.624, "log_v", -3.06, 2.27), (-0.171, "wood_v", -1.26, 2.664))


def build():
    m = bc.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(15)
    # ---- ratelier : montants, traverses, pieds
    for i, x in enumerate((RX0, RX1)):
        bc.beam(m, r, "montant", x - 0.085, 0.0, RZ - 0.085, x + 0.085, TOP, RZ + 0.085)
        if CAPS:                                       # chapeau : petite planche un peu tournee
            g = "chapeau_%d" % i
            m.set_group(g)
            m.box(r, m.uniq("chapeau"), x - CAPS, TOP, RZ - CAPS, x + CAPS, TOP + 0.07, RZ + CAPS,
                  {"all": "wood_h", "+y": "wood_end"})
            m.set_group(None)
            m.group_rot[g] = [(bc._ry(CAP_YAW), (x, TOP, RZ))]
        bc.beam(m, r, "pied", x - 0.1, 0.0, RZ - 0.32, x + 0.1, 0.12, RZ + 0.3)
    bc.beam(m, r, "traverse_haut", RX0 - 0.14, TOP - 0.3, RZ + 0.085, RX1 + 0.18, TOP - 0.1, RZ + 0.2)
    bc.beam(m, r, "traverse_bas", RX0 - 0.1, 0.56, RZ + 0.085, RX1 + 0.12, 0.74, RZ + 0.19)
    for x in (RX0, RX1):
        m.box(r, m.uniq("cheville"), x - 0.03, TOP - 0.22, RZ + 0.2, x + 0.03, TOP - 0.16, RZ + 0.24, "wood_end")
    # ---- trois lances appuyees sur la traverse haute (construites droites puis inclinees)
    for i, (x, shaft, lean_x, L) in enumerate(SPEARS):
        g = "lance_%d" % i
        m.set_group(g)
        bc.spear(m, r, "lance_%d" % i, (x, 0.0, 0.1), L, shaft=shaft, head=0.66)
        m.set_group(None)
        bc.rotate_group(m, g, bc._rz(lean_x) @ bc._rx(-6.6), (x, 0.0, 0.1))
    # ---- bouclier peint appuye contre le montant gauche
    m.set_group("bouclier")
    bc.shield(m, r, "bouclier", (-1.5, 0.0, 0.3), 0.72, 0.92)
    m.set_group(None)
    bc.rotate_group(m, "bouclier", bc._ry(22.0) @ bc._rx(-13.0), (-1.5, 0.0, 0.3))
    # ---- tonneaux (l'un ouvert, baguettes), mat en croix et banniere a bandes dorees
    bc.barrel(m, r, "tonneau_ouvert", (BX, 0.0, 0.16), 0.8, 0.33, lid=False)
    bc.barrel(m, r, "tonneau", (BX + 0.8, 0.0, 0.06), 0.88, 0.31)
    m.box(r, "tonneau_fond", BX - 0.26, 0.66, 0.16 - 0.26, BX + 0.26, 0.7, 0.16 + 0.26, {"all": "log_end", "+y": "dirt"})
    for i, (dx, dz, h, ax, az) in enumerate(((-0.12, -0.02, 1.25, -4.0, 2.0), (0.02, -0.06, 1.12, -9.0, -6.0),
                                             (0.14, 0.02, 1.0, -3.0, -14.0))):
        g = "baguette_%d" % i
        m.set_group(g)
        bc.beam(m, r, "baguette", BX + 0.02 + dx - 0.035, 0.7, 0.16 + dz - 0.035, BX + 0.02 + dx + 0.035, 0.7 + h - 0.6,
                0.16 + dz + 0.035)
        m.set_group(None)
        m.group_rot[g] = [(bc._rz(az) @ bc._rx(ax), (BX + 0.02 + dx, 0.7, 0.16 + dz))]
    bc.beam(m, r, "mat", MX - 0.08, 0.0, MZ - 0.08, MX + 0.08, 2.96, MZ + 0.08)
    bc.pole_h(m, r, "traverse_mat", MX - 0.3, MX + 0.74, BAR_Y, MZ + 0.16, th=0.14, caps=False, ropes=(MX + 0.02, MX + 0.6))
    m.box(r, "ligature", MX - 0.1, BAR_Y - 0.13, MZ - 0.1, MX + 0.1, BAR_Y + 0.11, MZ + 0.1, "rope")
    wb = m.bone("wave_0", pivot=(MX + 0.32, BAR_Y, MZ + 0.16))
    bc.banner(m, wb, "banniere", MX - 0.02, MX + 0.66, BAR_Y, MZ + 0.16, 1.6, "banner_rack", lanes=2, yaw=8.0)
    # ---- dalles, eclats, herbes
    bc.paving(m, d, "dalle", -1.75, 0.4, 0.42, 0.95, rng, 9, size=(0.2, 0.36), th=(1, 2),
              avoid=[(-1.75, 0.0, -1.0, 0.55)])
    bc.debris(m, d, "eclat", ((-1.75, 0.55), (-1.65, 0.85, 0.2), (0.15, 0.8), (1.6, 0.75), (1.75, 0.3), (-0.5, -0.65),
                              (0.9, 0.62, 0.16)), rng)
    bc.grass(m, d, "herbe_haute", ((-1.8, 0.2, 0.5), (1.8, 0.05, 0.62), (1.62, 0.55, 0.5), (0.2, 0.62, 0.38),
                                   (-0.1, -0.5, 0.42)), rng, mats=("tall_0", "tall_1"))
    bc.grass(m, d, "herbe", ((-1.2, 0.85), (-0.7, 0.55), (0.6, 0.72), (1.2, 0.68), (1.85, -0.4), (-1.75, -0.5),
                             (-0.9, -0.6), (0.6, -0.55), (1.4, -0.75)), rng)
    # ---- colliders : ratelier, tonneaux, mat, bouclier (pas les lances ni le tissu)
    m.collide((RX0 - 0.14, 0.0, RZ - 0.11, RX1 + 0.18, TOP, RZ + 0.24))
    m.collide((BX - 0.36, 0.0, -0.25, BX + 1.14, 0.88, 0.49))
    m.collide((MX - 0.08, 0.0, MZ - 0.08, MX + 0.08, 2.96, MZ + 0.08))
    m.collide((-1.9, 0.0, -0.05, -1.12, 0.85, 0.5))
    return m


def main():
    return bc.finish(build(), light=0, required=REQUIRED, variants=True, yaw=-16, pitch=12,
                     nogrow=("montant", "traverse", "pied", "tonneau"))


if __name__ == "__main__":
    main()
