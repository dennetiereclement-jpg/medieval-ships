"""bataille_mur_effondre (1.39.0, groupe C) : mur effondre (case 10 de ref139/bataille.png).

A droite, l'angle d'une tour encore debout (haut massif couvert de lierre, couronne de blocs irreguliers, arrachement
en gradins du cote gauche) ; a gauche, le mur ecroule en tas de gradins (assises cassees qui descendent, bloc isole
au sommet), une assise avancee et de gros blocs tombes devant. Une grosse poutre vieillie (bout arrache en bas, bout
eclate en haut) est appuyee en biais contre la tour. Gravats et eclats au pied, mousse sur les dessus, herbes jaunes
dans le creux sous la poutre. ~5.0 x 3.9 x 2.4 blocs. Pas d'animation.
    python3 tools/bataille/generate_bataille_mur_effondre.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_c as bc  # noqa: E402

P = bc.P
NAME = "bataille_mur_effondre"
REQUIRED = ()
TX0, TX1, TZ0, TZ1 = 1.0, 2.15, -0.6, 0.95      # tour


def build():
    m = bc.Model(NAME)
    r, d = m.root, m.detail
    rng = random.Random(10)
    H = (0.5, 0.58, 0.64)                     # grosses pierres (planche : blocs larges et lisses)
    # ---- angle de tour debout, couronne irreguliere, arrachement en gradins a gauche
    tower = bc.pier(m, r, "tour", TX0, TX1, 0.0, 3.36, TZ0, TZ1, rng, heights=H, moss_p=0.15, top_moss=False)
    crown = [m.box(r, "tour_haut_0", TX0 - 0.05, 3.36, TZ0 + 0.04, 1.62, 3.86, TZ1 - 0.1, "rock_moss"),
             m.box(r, "tour_haut_1", 1.62, 3.36, TZ0, TX1 + 0.04, 3.74, 0.3, "rock"),
             m.box(r, "tour_haut_2", 1.62, 3.36, 0.3, TX1 - 0.06, 3.66, TZ1 + P, "rock_moss")]

    def step_top(x):
        return 2.78 if x < 0.66 else 3.28
    steps, stops = bc.wall(m, r, "arrachement", 0.36, TX0, 0.0, 3.3, -0.55, 0.45, rng, top=step_top, heights=H,
                           lengths=(0.3, 0.34), moss_rows=1, moss_p=0.6)
    # ---- mur ecroule en gradins (fond), assise avancee, gros blocs devant
    def wall_top(x):
        if x < -1.22:
            return 1.32
        if x < -0.96:
            return 2.3
        if x < -0.4:
            return 2.82
        return 2.3
    back, btops = bc.wall(m, r, "mur", -2.3, 0.36, 0.0, 2.85, -0.55, 0.1, rng, top=wall_top, heights=H,
                          lengths=(0.62, 0.7, 0.78), moss_rows=1, moss_p=0.12)

    def front_top(x):
        return 0.98 if x < -1.0 else 1.74
    front, ftops = bc.wall(m, r, "assise_av", -1.76, 0.45, 0.0, 1.8, 0.1, 0.56, rng, top=front_top, heights=H,
                           lengths=(0.64, 0.72), moss_rows=1, moss_p=0.12, jzb=(0,))
    low = [m.box(r, "bloc_bas_0", -2.48, 0.0, 0.55, -1.98, 0.46, 1.06, "rock"),
           m.box(r, "bloc_bas_1", -1.98, 0.0, 0.6, -1.46, 0.5, 1.04, "rock_moss"),
           m.box(r, "bloc_bas_2", -2.36, 0.46, 0.6, -1.86, 0.84, 0.98, "rock")]
    bc.fallen_block(m, "bloc_tombe", (-1.0, 0.0, 1.12), (0.46, 0.34, 0.4), yaw=16, tilt=6)
    bc.fallen_block(m, "bloc_tombe", (1.55, 0.0, 1.3), (0.5, 0.38, 0.42), yaw=-12, tilt=4, mat="rock_moss")
    bc.fallen_block(m, "bloc_tombe", (2.2, 0.0, 1.22), (0.44, 0.36, 0.42), yaw=20, tilt=0)
    bc.fallen_block(m, "bloc_tombe", (-2.1, 0.0, 1.32), (0.36, 0.26, 0.32), yaw=-25, tilt=8)
    bc.fallen_block(m, "bloc_tombe", (0.05, 0.0, 1.28), (0.34, 0.24, 0.3), yaw=35, tilt=-6)
    bc.fallen_block(m, "bloc_tombe", (2.45, 0.0, -0.85), (0.4, 0.3, 0.36), yaw=10, tilt=5)
    bc.fallen_block(m, "bloc_tombe", (-0.42, 0.0, 1.22), (0.44, 0.32, 0.38), yaw=-8, tilt=-5)
    bc.fallen_block(m, "bloc_tombe", (0.75, 0.0, 1.38), (0.4, 0.3, 0.36), yaw=24, tilt=5, mat="rock_moss")
    bc.fallen_block(m, "bloc_tombe", (-1.6, 0.0, 1.32), (0.42, 0.3, 0.36), yaw=12, tilt=0)
    # ---- grosse poutre appuyee contre la tour (groupe tourne autour de son pied)
    ang = 46.0
    L = 3.3
    x0, z0 = -1.32, 0.62
    th = 0.5
    m.set_group("poutre")
    bc.beam(m, r, "poutre", x0, 0.002, z0, x0 + L, 0.002 + th, z0 + th, wood="log")
    bc.beam(m, r, "poutre_eclat", x0 + L, 0.08, z0 + 0.08, x0 + L + 0.2, 0.28, z0 + 0.28, wood="log")
    bc.beam(m, r, "poutre_eclat", x0 + L, 0.24, z0 + 0.2, x0 + L + 0.12, 0.4, z0 + 0.38, wood="log")
    bc.beam(m, r, "poutre_noeud", x0 + 1.2, 0.002 + th, z0 + 0.12, x0 + 1.46, 0.002 + th + 0.06, z0 + 0.3, wood="log")
    bc.beam(m, r, "poutre_ecorce", x0 + 2.1, 0.05, z0 + th, x0 + 2.65, 0.33, z0 + th + 0.05, wood="log")
    m.set_group(None)
    m.group_rot["poutre"] = [(bc._rz(ang), (x0, 0.002, z0))]
    # ---- mousse et lierre
    for b in crown + stops[:3] + btops + ftops[:3]:
        if rng.random() < (0.8 if b in crown else 0.25):
            bc.moss_cap(m, r, m.uniq("mousse"), b, rng, th=P * rng.choice((1, 1.5, 2)), cover=rng.uniform(0.55, 0.95),
                        over=P / 2, sides=("+z",), fr=0.28, frb=d)
    zf = TZ1 + 2 * P + 1.0 / 64
    for b in tower:
        if b.lo[1] > 0.5 and (b.lo[0] + b.hi[0]) / 2 > 1.45 and rng.random() < 0.85:
            bc.ivy_patch(m, d, "cut_lierre_tour", b, "+z", b.lo[0] + 0.02, b.hi[0] - 0.01, b.hi[1] + 0.05,
                         (b.hi[1] - b.lo[1]) + 0.12, off=3 * P + rng.choice((0, 1)) / 64.0)
    for i, (x, Lv) in enumerate(((1.15, 1.4), (1.45, 2.4), (1.75, 3.0), (2.0, 2.6))):
        bc.ivy(m, d, "cut_lierre_tour", (x, 3.88, zf + 2 * P + (i % 2) / 64.0), Lv, "+z", w=0.44, rng=rng)
    for i, (z, Lv) in enumerate(((0.6, 2.8), (0.1, 2.2), (-0.35, 1.6))):
        bc.ivy(m, d, "cut_lierre_flanc", (TX1 + 3 * P + (i % 2) / 64.0, 3.76, z), Lv, "+x", w=0.42, rng=rng)
    bc.ivy(m, d, "cut_lierre_dos", (1.6, 3.8, TZ0 - 2 * P - 1.0 / 64), 2.0, "+z", w=0.44, rng=rng)
    bc.ivy(m, d, "cut_lierre_mur", (-0.7, 2.84, 0.1 + 2 * P + 1.0 / 64), 0.9, "+z", w=0.4, rng=rng)
    # ---- gravats, herbes jaunes sous la poutre, herbes
    bc.debris(m, d, "eclat", ((-2.6, 1.15), (-1.55, 1.2), (-0.45, 1.05), (0.55, 1.1), (0.95, 1.35), (2.6, 1.0),
                              (-2.5, -0.75), (-1.0, -0.8), (0.4, -0.8), (1.4, -0.9), (2.55, 0.3), (-0.2, 0.75, 0.2),
                              (0.7, 0.66, 0.18), (-2.6, 0.3, 0.22)), rng)
    bc.grass(m, d, "herbe_jaune", ((0.15, 0.72, 0.5), (0.55, 0.75, 0.42), (0.85, 0.78, 0.36), (-1.65, 1.15, 0.44),
                                   (-2.7, 0.7, 0.4), (2.6, 0.65, 0.46)), rng, mats=("tall_0", "tall_1"))
    bc.grass(m, d, "herbe", ((-2.3, 1.2), (-1.3, 1.25), (-0.1, 1.05), (1.0, 1.15), (1.95, 1.3), (2.65, 1.25), (-2.0, -0.8),
                             (0.0, -0.85), (1.9, -0.9), (2.6, -0.3)), rng)
    bc.tuft(m, d, "plante_seche", (0.4, 0.0, 0.85), 0.4, rng, mat=("dry_0", "dry_1"))
    # ---- colliders : tour, arrachement, mur en gradins, assise avancee, blocs bas, pied de la poutre
    m.collide((TX0, 0.0, TZ0, TX1, 3.86, TZ1))
    m.collide((0.36, 0.0, -0.55, TX0, 3.28, 0.45))
    m.collide((-2.3, 0.0, -0.55, -1.22, 1.32, 0.1))
    m.collide((-1.22, 0.0, -0.55, 0.36, 2.3, 0.1))
    m.collide((-0.96, 2.3, -0.55, -0.4, 2.82, 0.1))
    m.collide((-1.76, 0.0, 0.1, -1.0, 0.98, 0.56))
    m.collide((-1.0, 0.0, 0.1, 0.45, 1.74, 0.56))
    m.collide((-2.48, 0.0, 0.55, -1.46, 0.84, 1.06))
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m.collide((x0 - th * s, 0.0, z0, x0 + 0.9 * c, 0.9 * s + th * c, z0 + th))
    return m


def main():
    return bc.finish(build(), light=0, required=REQUIRED, variants=False, yaw=-18, pitch=12)


if __name__ == "__main__":
    main()
