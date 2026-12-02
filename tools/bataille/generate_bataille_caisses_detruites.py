"""bataille_caisses_detruites (1.39.0, groupe B, element modulaire) : petit tas de caisses detruites (cases 02 et 11).

Les caisses de la charrette renversee (meme fonction batlib_b.crate, memes planches dorees a cadre clair, rivets) :
grande caisse au fond a gauche, planches de face ARRACHEES (interieur sombre, bords dechiquetes) ; petite caisse
basculee posee de travers dessus ; caisse ouverte devant a droite, une paroi enfoncee, pommes dedans ; couvercle
tombe, planches cassees aux bouts eclates au sol et appuyees, pommes et chou renverses, touffes d'herbe.
~1.8 x 1.2 x 1.4 blocs (<= 120 cubes). Pas d'os anime.
    python3 tools/bataille/generate_bataille_caisses_detruites.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_b as bb  # noqa: E402

P = bb.P
NAME = "bataille_caisses_detruites"
REQUIRED = ()


def build():
    m = bb.Model(NAME)
    r = m.root
    rng = random.Random(30)
    # grande caisse au fond a gauche, face avant eventree
    ba = m.bone("caisse_a", pivot=(-0.35, 0.0, -0.25), rot=bb.ry(9.0))
    bb.crate(m, ba, "caisse_a", -0.72, 0.02, 0.0, 0.6, -0.56, 0.06, broken=(-0.52, -0.12, 0.18, 0.5))
    # petite caisse basculee dessus (repose sur une arete)
    bc = m.bone("caisse_c", pivot=(-0.18, 0.62, -0.28), rot=bb.ry(-22.0) @ bb.rz(-16.0))
    bb.crate(m, bc, "caisse_c", -0.42, 0.02, 0.62, 1.0, -0.47, -0.05, plank="crate_v", frame="beam", rivets=False)
    # caisse ouverte devant a droite (paroi droite enfoncee : planche cassee qui pend)
    bo = m.bone("caisse_o", pivot=(0.45, 0.0, 0.25), rot=bb.ry(-14.0))
    parts = bb.crate(m, bo, "caisse_o", 0.18, 0.74, 0.0, 0.42, 0.0, 0.5, plank="crate_v", open_top=True, rivets=False)
    pm = bb.goods(m, bo, "pommes", (0.46, 0.25), 4, 0.16, 0.12, seed=4, kinds=("apple", "apple", "cabbage", "apple"))
    for b in pm:
        b.lo[1] += parts["fond"].hi[1]
        b.hi[1] += parts["fond"].hi[1]
    # couvercle tombe (trois planches jointives, legerement decalees) appuye contre la caisse ouverte
    fl = m.bone("couvercle", pivot=(0.98, 0.0, 0.1), rot=bb.ry(-70.0) @ bb.rz(62.0))
    for i in range(3):          # planches qui se chevauchent de 0.02 (celle du milieu 0.02 plus haute)
        m.box(fl, "couvercle_%d" % i, 0.98 + 0.03 * (i == 1), 0.0 + 0.02 * (i == 1), -0.2 + i * 0.155,
              1.5 + 0.04 * (i % 2), 1.5 * P + 0.02 * (i == 1), -0.025 + i * 0.155, {"all": "crate", "+x": "end", "-x": "end"},
              ground=False)
    m.box(fl, "couvercle_traverse", 1.12, 1.5 * P + 0.02, -0.18, 1.24, 2.75 * P + 0.02, 0.29, "beam_l", ground=False)
    # petit tonneau debout derriere a droite
    bb.barrel(m, r, "tonneau", (0.62, 0.0, -0.42), 0.17, 0.44)
    # planches cassees au sol (bouts eclates) et une planche appuyee contre la grande caisse
    for i, (a, b, w, h, sa, sb) in enumerate((((-0.95, 0.05, 0.45), (-0.3, 0.05, 0.62), 0.16, 1.5 * P, False, True),
                                              ((0.0, 0.05, 0.74), (0.5, 0.05, 0.84), 0.14, 1.5 * P, True, True),
                                              ((-1.25, 0.06, 0.15), (-0.74, 0.55, 0.0), 0.15, 1.5 * P, False, True))):
        bb.beam(m, r, "planche_%d" % i, a, b, w, h, mat="crate", roll=90.0 if i < 2 else 0.0, split_a=sa, split_b=sb,
                tip=0.12, seed=i, ground=True)
    # marchandises renversees et eclats
    bb.goods(m, m.detail, "fruits", (0.0, 0.4), 6, 0.3, 0.14, seed=8,
             kinds=("apple", "cabbage", "apple", "carrot", "apple", "cheese"))
    for i, (x, z, yaw, L) in enumerate(((0.62, 0.72, 30.0, 0.16), (-0.62, 0.78, -40.0, 0.12), (0.92, 0.45, 75.0, 0.12))):
        bb.rbox(m, m.detail, "eclat_%d" % i, (x, 0.5 * P + 0.004, z), (L, 1.0 * P, 1.5 * P), {"all": "beam_l", "+x": "end"},
                bb.ry(yaw), ground=True)
    bb.debris(m, "terre", 0.0, 0.1, 0.8, 0.55, n=6, seed=32, mats=("soil", "soil", "stone"), hmax=1.25)
    for i, (x, z, s, k) in enumerate(((-0.92, -0.45, 0.32, "grass_a"), (0.85, -0.3, 0.28, "grass_b"),
                                      (-0.25, 0.72, 0.24, "grass_c"), (0.95, 0.75, 0.26, "grass_dry"))):
        bb.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    m.collide((-0.78, 0.0, -0.66, 0.1, 0.62, 0.16))
    m.collide((0.12, 0.0, -0.06, 0.82, 0.44, 0.6))
    return m


def main():
    return bb.finish(build(), light=0, required=REQUIRED, variants=bb.PLAIN, yaw=-26, pitch=24, max_cubes=120)


if __name__ == "__main__":
    main()
