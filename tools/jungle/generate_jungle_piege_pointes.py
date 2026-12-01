"""jungle_piege_pointes (1.37.0, groupe A) : piege a pointes (case 6 de jungle.png).

Fosse eventree (terre retournee, planches brisees, machoires et debris de fer) entouree d'un arc de sept pieux
tailles en pointe claire, penches vers l'exterieur ; fleur rouge au fond, deux palmiers (grand a gauche, petit a
droite), fougeres et herbes.
~4 x 2 x 3 blocs (les pieux ~1.1 bloc, les palmiers au-dessus). Os : fx_leaf_0 / fx_leaf_1 (palmes).
Collision : le socle bas de la fosse seulement (pas les pointes).
    python3 tools/jungle/generate_jungle_piege_pointes.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_piege_pointes"
REQUIRED = ("fx_leaf_0", "fx_leaf_1")
PZ = 0.05        # centre de la fosse (z)
# pieux : (angle autour de la fosse en degres, rayon, inclinaison vers l'exterieur, longueur, section)
STAKES = ((196, 0.95, 46, 1.0, 0.2), (158, 0.82, 26, 1.12, 0.21), (126, 0.62, 14, 0.72, 0.17),
          (93, 0.7, 4, 1.15, 0.22), (58, 0.72, 16, 1.08, 0.21), (24, 0.86, 28, 1.02, 0.2), (-14, 0.98, 46, 0.95, 0.19))


def stake(m, bone, name, ang, rad, tilt, L, w, rng):
    a = math.radians(ang)
    bx, bz = rad * math.cos(a), PZ - rad * math.sin(a) * 0.8
    yaw = ang                     # penche vers l'exterieur (direction de l'angle)
    R = ja.rot(y=yaw) @ ja.rot(z=-tilt) @ ja.rot(y=-yaw) @ ja.rot(y=rng.uniform(-20, 20))
    fr = m.frame((bx, 0.0, bz), R)
    h = w / 2
    y0 = 0.04 + 1.5 * h * math.sin(math.radians(tilt))
    with m.prop(name):
        m.box(bone, name, bx - h, y0, bz - h, bx + h, y0 + L * 0.72, bz + h, {"all": "beam_v", "+y": "end", "-y": None},
              frame=fr)
        y = y0 + L * 0.72
        for k, (f, dy) in enumerate(((0.8, 0.12), (0.56, 0.11), (0.32, 0.1), (0.14, 0.07))):
            hw = h * f
            m.box(bone, "%s_pointe_%d" % (name, k), bx - hw, y - 0.01, bz - hw, bx + hw, y + dy, bz + hw, "pale", frame=fr)
            y += dy - 0.01
        if rng.random() < 0.6:
            m.box(bone, name + "_lien", bx - h - P * 0.6, y0 + L * 0.25, bz - h - P * 0.6, bx + h + P * 0.6, y0 + L * 0.25 + 0.07,
                  bz + h + P * 0.6, "rope_h", frame=fr)
        if rng.random() < 0.5:
            m.box(bone, name + "_mousse", bx - h - P * 0.4, y0 + 0.02, bz + h - 0.02, bx + h * 0.4, y0 + L * 0.3, bz + h + P * 0.6,
                  "moss", frame=fr)


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(6)
    # --- fosse : terre retournee, bord de mottes, planches brisees, machoires de fer
    ja.patch(m, r, "fosse_terre", (0.0, PZ), 2.3, 1.7, y=0.02, mat="cut_patch_dirt")
    m.box(r, "fosse_fond_a", -0.62, 0.0, PZ - 0.38, 0.62, 0.05, PZ + 0.4, "dirt")
    m.box(r, "fosse_fond_b", -0.42, 0.0, PZ - 0.52, 0.42, 0.07, PZ + 0.5, "dirt")
    for i in range(9):
        a = math.radians(i * 40 + rng.uniform(-10, 10))
        x, z = 0.78 * math.cos(a), PZ - 0.58 * math.sin(a)
        if i in (0, 4, 5):
            continue
        with m.prop("motte_%d" % i):
            m.box(r, "motte_%d" % i, x - 0.11, 0.0, z - 0.09, x + 0.11, 0.08 + 0.03 * (i % 3), z + 0.09, "dirt",
                  rot=None)
    for i, (x, z, a, L, tilt) in enumerate(((-0.25, PZ + 0.1, 25, 0.62, 10), (0.2, PZ - 0.12, -35, 0.55, -8),
                                            (0.05, PZ + 0.3, 80, 0.45, 6), (-0.35, PZ - 0.2, -70, 0.4, 0))):
        m.box(r, "planche_%d" % i, x - L / 2, 0.06 + 0.03 * i, z - 0.07, x + L / 2, 0.11 + 0.03 * i, z + 0.07,
              {"all": "planks", "+x": "end", "-x": "end"}, rot=ja.rot(y=a, z=tilt))
    for i, (x, z, a) in enumerate(((-0.05, PZ - 0.02, 15), (0.32, PZ + 0.18, -40), (-0.4, PZ + 0.25, 60))):
        m.box(r, "machoire_%d" % i, x - 0.16, 0.08, z - 0.035, x + 0.16, 0.15, z + 0.035, "iron", rot=ja.rot(y=a, x=12))
        for k in range(3):
            dx = (k - 1) * 0.1
            m.box(r, "dent_%d_%d" % (i, k), x + dx - 0.02, 0.15, z - 0.02, x + dx + 0.02, 0.24, z + 0.02, "iron",
                  rot=ja.rot(y=a, x=12))
    ja.rock(m, r, "caillou_0", (0.55, PZ + 0.55), (0.14, 0.08, 0.12), rng)
    ja.rock(m, r, "caillou_1", (-0.7, PZ + 0.6), (0.12, 0.07, 0.1), rng)
    # --- pieux en arc
    for i, (ang, rad, tilt, L, w) in enumerate(STAKES):
        stake(m, r, "pieu_%d" % i, ang, rad, tilt, L, w, rng)
    # --- fleur rouge au fond
    for k, a in enumerate((15, 105)):
        ar = math.radians(a)
        m.sprite(r, "fleur_%d" % k, (0.12, 0.33, PZ - 0.62), 0.42, 0.42,
                 ja.basis((math.cos(ar), 0, -math.sin(ar)), (0, 1, 0)), "cut_flower", flip=bool(k))
    # --- palmiers : grand a gauche, petit a droite
    top_g = ja.palm(m, r, "palmier_g", (-1.05, 0.0, -0.55), 1.4, lean=(0.12, 0.05), n=10, L=1.4, rng=rng, trunk_w=0.24)
    top_d = ja.palm(m, r, "palmier_d", (1.55, 0.0, -0.35), 1.0, lean=(0.1, 0.0), n=9, L=1.1, rng=rng, trunk_w=0.2)
    # --- fougeres et herbes
    ja.fern(m, r, "fougere_g", (-1.75, 0.0, 0.3), n=6, L=1.0, W=0.38, rng=rng)
    ja.fern(m, r, "fougere_d", (1.9, 0.0, 0.35), n=6, L=0.95, W=0.36, rng=rng)
    ja.fern(m, r, "fougere_fond", (0.45, 0.0, -0.95), n=5, L=0.85, W=0.34, rng=rng)
    for i, (x, z) in enumerate(((-1.3, 0.8), (1.25, 0.85), (-0.2, 1.0), (0.6, 0.95), (-1.9, -0.3), (1.95, -0.6))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.28 + 0.06 * (i % 3), w=0.42, rng=rng)
    ja.patch(m, r, "sol_herbe_g", (-1.4, 0.3), 1.4, 1.4, y=0.035)
    ja.patch(m, r, "sol_herbe_d", (1.45, 0.25), 1.3, 1.3, y=0.05, flip=True)
    m.fx("fx_leaf_0", (top_g[0], top_g[1] + 0.1, top_g[2]))
    m.fx("fx_leaf_1", (top_d[0], top_d[1] + 0.1, top_d[2]))
    m.collide((-1.0, 0.0, PZ - 0.75, 1.0, 0.25, PZ + 0.7))
    return m


def main():
    return ja.finish(build(), light=0, required=REQUIRED, yaw=-6, pitch=24)


if __name__ == "__main__":
    main()
