"""bataille_banniere_bataille (1.39.0, groupe A, 6 couleurs) : banniere de bataille (case 16 de bataille.png).

Hampe de bois plantee (le sommet depasse de la traverse), traverse a bouts en bois de bout, ferrure de fer au
croisement et deux bagues de laiton ; banniere de la couleur suspendue par trois anneaux de corde, embleme d'epees
croisees cerne de sombre (lames creme de 3 px, gardes or de 2 rangs, fusees, pommeaux ; or fonce sur « beige » et
« blanc »), bas en lanieres effilochees de longueurs
inegales (ondule). Au pied : petites pierres et terre autour de la hampe, a gauche un tas de pierres ou est plantee
une epee, a droite un monticule de terre avec une epee rouillee, deux fleches plantees, touffes d'herbe.
~3 x 4.1 x 2 blocs. Os : wave_0 (banniere). light 0.
Collisions : hampe, tas de pierres.
    python3 tools/bataille/generate_bataille_banniere_bataille.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_a as ba  # noqa: E402

P = ba.P
NAME = "bataille_banniere_bataille"
REQUIRED = ("wave_0",)
BAR_Y = 3.38


def build():
    m = ba.Model(NAME)
    r = m.root
    rng = random.Random(16)
    # --- hampe, traverse, ferrure, bagues
    m.beam(r, "hampe", -0.1, 0.0, -0.1, 0.1, 4.05, 0.1)
    m.beam(r, "traverse", -0.96, BAR_Y, -0.09, 0.96, BAR_Y + 0.18, 0.09)
    m.box(r, "ferrure", -0.13, BAR_Y - 0.03, -0.12, 0.13, BAR_Y + 0.21, 0.12, "iron")
    m.box(r, "ferrure_rivet", -0.03, BAR_Y + 0.06, 0.12, 0.03, BAR_Y + 0.12, 0.135, "gold")
    for i, x in enumerate((-0.62, 0.62)):
        m.box(r, "bague_%d" % i, x - 0.07, BAR_Y - 0.02, -0.11, x + 0.07, BAR_Y + 0.2, 0.11, "brass")
    m.box(r, "hampe_bague", -0.12, 1.42, -0.12, 0.12, 1.5, 0.12, "iron")
    # --- banniere suspendue (devant la hampe), anneaux de corde
    wv = m.bone("wave_0", pivot=(0.0, BAR_Y - 0.02, 0.16))
    m.plane_xy(wv, "banniere", -0.5, 1.5, 0.5, BAR_Y - 0.02, 0.16, "cut_banner")
    for i, x in enumerate((-0.4, 0.0, 0.4)):
        m.box(m.detail, "anneau_%d" % i, x - 0.04, BAR_Y - 0.06, -0.12 if i == 1 else -0.115, x + 0.04, BAR_Y + 0.22,
              0.17, "rope_v")
    # --- pied de la hampe : pierres, terre
    ba.stone_pile(m, r, "pierres_pied", (0.0, 0.08), n=4, s=0.2, rng=rng, spread=1.6)
    ba.patch(m, r, "sol_terre", (0.0, 0.1), 1.4, 1.0, y=0.02, mat="cut_patch_dirt")
    ba.patch(m, r, "sol_herbe", (0.05, 0.05), 2.9, 1.7, y=0.04)
    # --- a gauche : tas de pierres et epee plantee
    for i, (x, z, w, h, d, a) in enumerate(((-1.05, 0.15, 0.55, 0.28, 0.46, 12), (-0.68, 0.34, 0.36, 0.2, 0.32, -20),
                                            (-1.35, 0.45, 0.36, 0.18, 0.3, 35), (-0.92, -0.22, 0.4, 0.22, 0.32, 50),
                                            (-1.12, 0.2, 0.32, 0.4, 0.32, -8), (-1.45, -0.05, 0.3, 0.16, 0.34, 70),
                                            (-0.7, 0.0, 0.26, 0.13, 0.24, 25))):
        m.box(r, "tas_%d" % i, x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2, {"all": "block", "-y": None},
              rot=ba.rot(y=a, z=4 * (i % 2) - 2))
    ba.sword(m, r, "epee_g", (-1.1, 0.36, 0.2), yaw=8, lean=(16, -4), L=1.1)
    # --- a droite : monticule de terre et epee rouillee
    for i, (x, z, w, h, d, a) in enumerate(((1.02, 0.18, 0.62, 0.14, 0.46, 10), (1.0, 0.16, 0.38, 0.22, 0.3, -15))):
        m.box(r, "monticule_%d" % i, x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2, {"all": "dirt", "-y": None},
              rot=ba.rot(y=a))
    ba.sword(m, r, "epee_d", (1.0, 0.2, 0.16), yaw=-12, lean=(-14, 6), L=1.05)
    # --- fleches plantees, herbes
    ba.arrow(m, r, "fleche_0", (0.52, 0.0, 0.42), lean=(-12, 10), L=0.55)
    ba.arrow(m, r, "fleche_1", (-0.45, 0.0, 0.62), lean=(10, 14), L=0.45)
    ba.scatter_grass(m, r, "herbe", ((-1.35, -0.45), (-0.5, -0.4), (1.45, -0.2), (1.4, 0.6), (0.45, -0.32),
                                     (-0.35, 0.3), (0.3, 0.72), (-1.5, 0.78), (0.25, -0.55), (-0.25, -0.6),
                                     (0.65, 0.2), (1.6, 0.25), (-1.65, 0.3)), rng, h=(0.22, 0.42))
    for i, (x, z) in enumerate(((0.62, 0.72), (-0.75, 0.78), (1.42, 0.25))):
        ba.rock(m, r, "caillou_%d" % i, (x, z), (0.12, 0.07, 0.1), rng)
    # --- collisions
    m.collide((-0.12, 0.0, -0.12, 0.12, 4.05, 0.12))
    m.collide((-1.35, 0.0, -0.3, -0.6, 0.35, 0.55))
    return m


def main():
    return ba.finish(build(), light=0, required=REQUIRED, yaw=-10, pitch=14, zoom=0.72, icon_zoom=0.52)


if __name__ == "__main__":
    main()
