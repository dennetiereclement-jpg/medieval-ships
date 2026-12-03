"""bataille_drapeau_victoire (1.40.0, groupe K, 6 couleurs) : drapeau de victoire (case 19 de siege.png).

Une haute hampe de bois chaud equarrie, plantee dans un tas de pierres et penchee vers la droite, coiffee d'un fleuron
dore (bouton et pointe a facettes), trois bagues dorees ; le grand drapeau de la couleur flotte vers la droite (guindant le long
de la hampe, bord haut qui retombe un peu), embleme d'epees croisees or pres de la hampe, bord libre dechire en trois
longues flammes effilochees, accrocs et fentes (alpha 0) ; la toile est en quatre lanes en zigzag (le vent la creuse),
chacune dans un os wave_ ENFANT du precedent : le bout libre cumule les battements de la chaine, le drapeau bat fort.
Une epee plantee de biais dans les pierres a gauche (lame d'acier, garde et pommeau dores, fusee de cuir). Tas de
pierres taillees claires et de cailloux (gros blocs au pied de la hampe, eboulis plus petits autour), mousse, touffes
d'herbe jaune-vert, une touffe d'herbe seche haute.
~3.5 x 4.5 x 2 blocs. Os : wave_0 > wave_1 > wave_2 > wave_3 (chaine). Colliders : le tas, la hampe.
    python3 tools/bataille/generate_bataille_drapeau_victoire.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_k as bk  # noqa: E402

NAME = "bataille_drapeau_victoire"
REQUIRED = ("wave_0", "wave_1", "wave_2", "wave_3")
BASE = (-0.38, 0.02)            # pied de la hampe (x, z)
LEAN = 6.0                      # inclinaison de la hampe vers +x (degres)
POLE_L = 4.32
PW = 0.16                       # section de la hampe
FLAG_W, FLAG_H = 2.36, 1.6


def rock_specs(rng):
    """Tas de pierres : noyau de gros blocs autour du pied de la hampe, couronne moyenne, eboulis en ellipse."""
    out = []
    bx, bz = BASE
    core = ((-0.42, 0.12, 0.6, 0.62, 0.52), (0.3, 0.1, 0.54, 0.52, 0.48), (0.02, -0.42, 0.62, 0.56, 0.46),
            (-0.05, 0.46, 0.52, 0.4, 0.42), (0.42, -0.3, 0.44, 0.44, 0.4), (-0.48, -0.36, 0.46, 0.46, 0.42))
    for k, (dx, dz, s, h, d) in enumerate(core):
        out.append((bx + dx, bz + dz, s, h, d, rng.uniform(-25, 25), 0.0, "block_moss" if k % 3 == 0 else "block"))
    # deux blocs poses sur le noyau
    out.append((bx - 0.25, bz + 0.18, 0.44, 0.3, 0.36, 18.0, 0.54, "block"))
    out.append((bx + 0.26, bz - 0.12, 0.38, 0.28, 0.32, -22.0, 0.46, "block_moss"))
    # couronne moyenne
    for k in range(10):
        a = 2 * math.pi * k / 10 + rng.uniform(-0.2, 0.2)
        rr = rng.uniform(0.78, 0.98)
        x = bx + 0.1 + math.cos(a) * rr * 1.15
        z = bz + math.sin(a) * rr * 0.72
        s = rng.uniform(0.28, 0.4)
        out.append((x, z, s, rng.uniform(0.18, 0.3), s * rng.uniform(0.75, 0.95), rng.uniform(-40, 40), 0.0,
                    ("block", "cobble", "block_moss")[k % 3]))
    # eboulis
    for k in range(16):
        a = 2 * math.pi * k / 16 + rng.uniform(-0.15, 0.15)
        rr = rng.uniform(1.0, 1.12)
        x = bx + 0.15 + math.cos(a) * rr * 1.62
        z = bz + math.sin(a) * rr * 0.92
        s = rng.uniform(0.14, 0.26)
        out.append((x, z, s, rng.uniform(0.08, 0.16), s * rng.uniform(0.7, 1.0), rng.uniform(-45, 45), 0.0,
                    ("cobble", "block", "cobble", "block_moss")[k % 4]))
    return out


def build(seed=0, sx=0.0, sl=0.0):
    m = bk.Model(NAME)
    r, dt = m.root, m.detail
    rng = random.Random(19 + seed)
    # ---- tas de pierres sur un noyau de terre en gradins (cache sous les pierres : entre elles on voit de la terre,
    # jamais le vide)
    for k, (sx_, h, sz) in enumerate(((1.9, 0.12, 1.0), (1.3, 0.32, 0.78), (0.8, 0.5, 0.54))):
        cx = BASE[0] + 0.08
        m.box(r, "noyau_%d" % k, cx - sx_ / 2, 0.0, BASE[1] - sz / 2, cx + sx_ / 2, h, BASE[1] + sz / 2,
              {"all": "soil", "+y": "moss"})
    for k, (x, z, s, h, d, yaw, y, mat) in enumerate(rock_specs(rng)):
        faces = {"all": mat, "-y": None if y <= 1e-6 else mat}
        m.rbox(r, "pierre_%d" % k, (x, y + h / 2 + 0.002, z), (s, h, d), faces, bk._ry(yaw))
    m.collide((BASE[0] - 1.0, 0.0, BASE[1] - 0.62, BASE[0] + 0.85, 0.55, BASE[1] + 0.62))
    # ---- hampe penchee, fleuron dore, bagues
    R = bk._rz(-(LEAN + sl))
    f = bk.Frame(m, (BASE[0] + sx, 0.016, BASE[1]), R)
    f.box(r, "hampe", (-PW / 2, 0.0, -PW / 2), (PW / 2, POLE_L, PW / 2), bk.wood_mat("wood", "y"))
    f.box(r, "fleuron_bague", (-PW / 2 - 0.035, POLE_L - 0.02, -PW / 2 - 0.035), (PW / 2 + 0.035, POLE_L + 0.07, PW / 2 + 0.035),
          "gold")
    f.box(r, "fleuron_bouton", (-0.075, POLE_L + 0.06, -0.075), (0.075, POLE_L + 0.2, 0.075), "gold")
    bk.tip(f, r, "fleuron_pointe", POLE_L + 0.2, 0.15, 0.15, 0.3, mat="gold")      # pointe doree a 4 facettes
    ytop = POLE_L - 0.3
    for k, yb in enumerate((ytop + 0.02, ytop - FLAG_H * 0.5, ytop - FLAG_H + 0.1)):
        f.box(r, "bague_%d" % k, (-PW / 2 - 0.03, yb - 0.08, -PW / 2 - 0.03), (PW / 2 + 0.03, yb + 0.06, PW / 2 + 0.03),
              "gold")
    c = f.pt((0, POLE_L / 2, 0))
    m.collide((c[0] - 0.12, 0.0, BASE[1] - 0.12, c[0] + 0.12, POLE_L, BASE[1] + 0.12))
    # ---- grand drapeau (chaine d'os wave_)
    attach = f.pt((PW / 2 + 0.005, ytop + 0.04, 0.0))
    bk.flag(m, r, "drapeau", attach, FLAG_W, FLAG_H, lanes=4, pleat=12.0, lean=LEAN + sl, droop=4.5)
    # ---- epee plantee a gauche
    Rs = bk._rz(18.0) @ bk._rx(8.0)
    bk.sword(m, r, "epee", (BASE[0] - 0.62, 0.16, BASE[1] + 0.3), Rs, blade=0.86)
    # ---- herbes et mousse
    for k, (x, z, tall) in enumerate(((-1.75, 0.35, True), (-1.4, 0.75, False), (-0.75, 0.82, True), (0.2, 0.86, False),
                                      (0.95, 0.68, True), (1.55, 0.32, False), (1.35, -0.55, True), (-1.5, -0.5, True),
                                      (-0.2, -0.88, False), (-0.95, 0.55, True))):
        bk.tuft(m, dt, "herbe_%d" % k, (x, 0.0, z), rng.uniform(0.26, 0.4) if tall else rng.uniform(0.18, 0.26), 0.36, rng,
                tall=tall)
    bk.tuft(m, dt, "herbe_seche", (1.05, 0.0, 0.25), 0.62, 0.5, rng, tall=True)
    for k, (x, z, sx_, sz, mat, yaw) in enumerate(((-1.2, 0.6, 1.0, 0.6, "cut_patch_moss", 10),
                                                   (0.7, 0.62, 1.1, 0.6, "cut_patch_yellow", -15),
                                                   (-0.3, -0.75, 1.3, 0.5, "cut_patch_moss", 5),
                                                   (1.4, -0.2, 0.8, 0.6, "cut_patch_dirt", 30))):
        bk.patch(m, r, "plaque_%d" % k, (x, z), sx_, sz, y=(0.018, 0.03, 0.022, 0.026)[k], mat=mat, yaw=yaw)
    for k, (x, z, yaw) in enumerate(((-1.05, 0.85, 20), (0.45, 0.95, -10))):
        m.plane(dt, "fleurs_%d" % k, (x, 0.094, z), (0.24, 0.18), "cut_flowers", bk._ry(yaw))
    return m


VARIANTS = [dict()] + [dict(seed=k) for k in range(1, 70)] + [dict(seed=k, sx=0.02, sl=0.5) for k in range(20)]


def main():
    m, _v = bk.search(build, VARIANTS)
    return bk.finish(m, light=0, variant=True, required=REQUIRED, yaw=-14, pitch=12, zoom=0.86)


if __name__ == "__main__":
    main()
