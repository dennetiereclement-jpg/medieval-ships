"""bataille_ruine_batiment (1.39.0, groupe C) : ruine de batiment (case 8 de ref139/bataille.png).

Une porte de pierre en ruine qu'on PASSE dessous (pilier gauche couvert de lierre, epaulement qui deborde, linteau de
trois assises de gros blocs irreguliers, pilier droit en gradins), puis un pan de mur bas casse et, a droite, un haut
pilier isole couronne d'un bloc decale. Mousse sur les dessus, lierre pendant (celui qui pend dans la baie ondule :
os wave_*), dalles du chemin qui traverse la porte, blocs tombes et eclats au pied, plantes seches et herbes.
Passage libre : 1.5 bloc de large x 2.45 de haut (colliders = piliers, linteau, mur bas, pilier isole).
~5.7 x 4.1 x 2.5 blocs. Os : wave_0..wave_2.
    python3 tools/bataille/generate_bataille_ruine_batiment.py
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_c as bc  # noqa: E402

P = bc.P
NAME = "bataille_ruine_batiment"
REQUIRED = ("wave_0", "wave_1", "wave_2")
Z0, Z1 = -0.45, 0.45
OPEN_X0, OPEN_X1, OPEN_Y = -1.48, 0.02, 2.45


def build():
    m = bc.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(8)
    H = (0.5, 0.58, 0.64)                     # grosses pierres (planche : blocs larges et lisses)
    # ---- pilier gauche, epaulement qui deborde a gauche
    left = bc.pier(m, r, "pilier_g", -2.62, OPEN_X0, 0.0, OPEN_Y, Z0, Z1, rng, heights=H, moss_p=0.12, top_moss=False)
    shoulder, _t = bc.wall(m, r, "epaule_g", -2.8, OPEN_X0, OPEN_Y, 3.05, Z0 - P, Z1 + P, rng, heights=(0.6,),
                           lengths=(0.62, 0.7), moss_rows=0)
    # ---- pilier droit de la porte : plein jusqu'a 2.45, puis en retrait
    right = bc.pier(m, r, "pilier_d", OPEN_X1, 1.02, 0.0, 2.3, Z0, Z1, rng, heights=H, moss_p=0.08, top_moss=False)
    right += bc.pier(m, r, "pilier_dh", OPEN_X1, 0.78, 2.3, 3.05, Z0, Z1, rng, heights=(0.37, 0.38), moss_p=0.1,
                     top_moss=False)
    # ---- linteau : trois assises de gros blocs
    l1 = bc.lintel(m, r, "linteau_1", OPEN_X0, OPEN_X1, OPEN_Y, 3.0, Z0 - P, Z1 + P, rng, pieces=(0.82, 0.92))
    l2 = bc.lintel(m, r, "linteau_2", -2.42, 0.92, 3.05, 3.56, Z0, Z1, rng, pieces=(0.66, 0.74, 0.8), jz=(0, 1, 2, 3))
    l3 = bc.lintel(m, r, "linteau_3", -2.3, 0.46, 3.56, 4.02, Z0 + P, Z1 - P, rng, pieces=(0.6, 0.7, 0.78),
                   mat="rock_moss", jz=(0, 1, 2))
    # ---- mur bas casse, pilier isole
    def top(x):
        return 1.46 if x < 1.4 else (0.98 if x < 1.78 else 1.74)
    lowwall, ltops = bc.wall(m, r, "mur_bas", 1.02, 2.1, 0.0, 1.8, Z0 + 0.05, Z1 - 0.05, rng, top=top,
                             heights=(0.5, 0.58), lengths=(0.46, 0.54), moss_rows=1, moss_p=0.6)
    tall = bc.pier(m, r, "pilier_isole", 2.1, 2.9, 0.0, 3.16, Z0, Z1, rng, heights=H, moss_p=0.15, top_moss=True)
    cap = m.box(r, "pilier_isole_bloc", 2.2, 3.16, Z0 + 0.05, 2.84, 3.58, Z1 - 0.02, "rock_moss")
    # ---- mousse sur les dessus (linteau, pilier isole, mur bas), franges devant / derriere
    for b in l3 + [cap] + ltops[:3]:
        if rng.random() < 0.85:
            bc.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P * rng.choice((1, 1.5, 2)), cover=rng.uniform(0.65, 1.0),
                        over=P / 2, sides=("+z", "-z"), fr=0.3, frb=d)
    for b in shoulder[:2]:
        bc.moss_cap(m, r, m.uniq("mousse_ep"), b, rng, th=P, cover=0.7, over=P / 2, sides=("+z",), fr=0.25, frb=d)
    # ---- lierre : nappes et brins sur le pilier gauche (comme la planche), le linteau et le pilier isole
    zf = Z1 + 2 * P + 1.0 / 64
    for b in left:
        if b.lo[1] > 0.3 and rng.random() < 0.45:
            bc.ivy_patch(m, d, "cut_lierre_pg", b, "+z", b.lo[0] + 0.02, b.hi[0] - 0.02, b.hi[1] + 0.05,
                         (b.hi[1] - b.lo[1]) + 0.12, off=3 * P + rng.choice((0, 1)) / 64.0)
    for i, (x, L) in enumerate(((-2.45, 2.2), (-1.95, 2.6), (-1.6, 1.3), (-0.75, 1.0), (-0.45, 1.5), (-0.15, 0.7),
                                (0.55, 0.9))):
        bc.ivy(m, d, "cut_lierre_face", (x, 4.04, zf + (i % 3) / 64.0), L, "+z", w=0.48, rng=rng)
    for i, (x, L) in enumerate(((2.4, 2.4), (2.72, 2.9))):
        bc.ivy(m, d, "cut_lierre_pil", (x, 3.6, zf + (i % 2) / 64.0), L, "+z", w=0.44, rng=rng)
    for i, (x, L) in enumerate(((-1.8, 1.4), (-0.9, 0.8), (0.4, 1.2), (2.4, 2.0))):
        bc.ivy(m, d, "cut_lierre_dos", (x, 4.0 if x < 1 else 3.6, Z0 - 2 * P - 1.0 / 64 - (i % 2) / 64.0), L, "+z",
               w=0.44, rng=rng)
    bc.ivy(m, d, "cut_lierre_flanc", (-2.8 - 2 * P, 3.05, 0.1), 1.6, "-x", w=0.42, rng=rng)
    bc.ivy(m, d, "cut_lierre_flanc", (2.9 + 2 * P, 3.15, -0.15), 2.0, "+x", w=0.4, rng=rng)
    # lierre libre qui pend dans la baie (ondule)
    for i, (x, L, z) in enumerate(((-1.25, 1.1, 0.18), (-0.75, 0.75, -0.05), (-0.3, 1.35, 0.12))):
        y = OPEN_Y - 0.02
        wb = m.bone("wave_%d" % i, pivot=(x, y, z))
        bc.ivy(m, wb, "cut_lierre_baie", (x, y, z), L, "+z", w=0.42, rng=rng)
    # ---- dalles du chemin, blocs tombes, eclats
    walls = [(-2.66, Z0 - 0.06, OPEN_X0 + 0.02, Z1 + 0.06), (OPEN_X1 - 0.02, Z0 - 0.06, 2.94, Z1 + 0.06)]
    bc.paving(m, d, "dalle", -1.85, 0.4, -1.2, 1.24, rng, 24, size=(0.28, 0.48), th=(2, 3, 3), avoid=walls)
    # chemin dalle qui sort de la porte et s'evase vers l'avant (planche : grandes dalles claires au premier plan)
    bc.paving(m, d, "dalle_chemin", -2.3, 1.0, 1.24, 1.85, rng, 14, size=(0.3, 0.5), th=(2, 3), tries=900)
    bc.paving(m, d, "dalle_av", -2.7, 2.8, 0.6, 1.24, rng, 10, size=(0.2, 0.34), th=(2, 3), avoid=walls + [(-1.85, -1.2, 0.4, 1.24)])
    bc.fallen_block(m, "bloc_tombe", (1.38, 0.0, 0.92), (0.52, 0.36, 0.42), yaw=18, tilt=7, mat="rock_moss")
    bc.fallen_block(m, "bloc_tombe", (0.62, 0.0, 0.98), (0.44, 0.3, 0.36), yaw=-14, tilt=-6)
    bc.fallen_block(m, "bloc_tombe", (-2.25, 0.0, 0.9), (0.5, 0.32, 0.4), yaw=9, tilt=5)
    bc.fallen_block(m, "bloc_tombe", (2.55, 0.0, 0.95), (0.42, 0.28, 0.38), yaw=-22, tilt=0)
    bc.fallen_block(m, "bloc_tombe", (1.95, 0.0, -0.95), (0.46, 0.3, 0.4), yaw=30, tilt=6)
    bc.fallen_block(m, "bloc_tombe", (-0.4, 0.0, -1.0), (0.4, 0.26, 0.34), yaw=-8, tilt=-7, mat="rock_moss")
    bc.debris(m, d, "eclat", ((-2.75, 0.62), (-1.62, 0.95), (-0.15, 1.12), (0.95, 0.62), (1.75, 1.1), (2.05, 0.7),
                              (2.85, 0.55), (-2.0, -0.75), (0.35, -0.8), (1.25, -0.7), (2.75, -0.75), (-1.2, -1.0),
                              (0.15, 0.62, 0.2), (-2.55, 1.15, 0.18)), rng)
    # ---- plantes seches (a droite, comme la planche), herbes hautes et courtes
    for i, (x, z, h) in enumerate(((1.62, 0.66, 0.62), (1.95, 0.6, 0.5), (2.25, 0.7, 0.68), (1.12, 0.6, 0.42),
                                   (2.62, 0.62, 0.4), (1.8, 1.02, 0.36))):
        bc.tuft(m, d, "plante_seche_%d" % i, (x, 0.0, z), h, rng, mat=("dry_0", "dry_1"))
    bc.grass(m, d, "herbe_haute", ((-2.75, 0.85, 0.5), (-1.55, 0.6, 0.42), (2.9, 0.9, 0.55), (0.9, 1.15, 0.36),
                                   (-0.95, -0.7, 0.4), (2.6, -0.65, 0.45)), rng, mats=("tall_0", "tall_1"))
    bc.grass(m, d, "herbe", ((-2.1, 1.15), (-1.0, 1.2), (0.0, 0.9), (0.5, 1.2), (1.0, 0.85), (2.75, 1.2), (-2.6, -0.7),
                             (-1.5, -1.05), (0.7, -1.1), (1.5, -1.0), (-0.6, 0.75), (2.2, 1.18)), rng)
    # ---- colliders : les murs (le passage reste libre)
    m.collide((-2.66, 0.0, -0.5, OPEN_X0, 3.05, 0.5))
    m.collide((-2.8, OPEN_Y, -0.5, OPEN_X0, 3.05, 0.5))
    m.collide((OPEN_X0, OPEN_Y, -0.5, 0.95, 4.04, 0.5))
    m.collide((-2.44, 3.05, -0.5, OPEN_X0, 4.04, 0.5))
    m.collide((OPEN_X1, 0.0, -0.5, 1.04, 2.3, 0.5))
    m.collide((OPEN_X1, 2.3, -0.5, 0.8, OPEN_Y, 0.5))
    m.collide((1.02, 0.0, -0.42, 1.4, 1.46, 0.42))
    m.collide((1.4, 0.0, -0.42, 2.1, 1.0, 0.42))
    m.collide((2.1, 0.0, -0.5, 2.92, 3.58, 0.5))
    return m


def main():
    return bc.finish(build(), light=0, required=REQUIRED, variants=False, yaw=-16, pitch=14)


if __name__ == "__main__":
    main()
