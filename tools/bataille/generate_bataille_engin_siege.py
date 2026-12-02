"""bataille_engin_siege (1.39.0, groupe B) : engin de siege detruit (case 20).

Catapulte brisee : chassis de deux longerons et traverses, plancher aux planches cassees ou manquantes, quatre
grosses roues A RAYONS cerclees de fer (batlib_b.wheel, fond sombre entre les rayons ; l'arriere droite a perdu deux
troncons de jante et un rayon), une cinquieme roue arrachee et cassee appuyee a gauche ; chevalet large en deux A
(jambes inclinees, traverses, poutre sommitale, ferrures) ; BRAS tombe en
avant vers la gauche, pointe de fer conique, bout arriere ECLATE ; grosse CHAINE (maillons alternes) qui pend du sommet
jusqu'au poteau de
butee (traverse et ferrure) ; corde qui pend, poutres brisees aux bouts eclates, gravats et pierres, mousse,
touffes d'herbe. ~5 x 3.5 x 3 blocs. Os : fx_cartsmoke_0, fx_cartsmoke_1 (fumee seulement si cartSmoke).
    python3 tools/bataille/generate_bataille_engin_siege.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_b as bb  # noqa: E402

P = bb.P
NAME = "bataille_engin_siege"
REQUIRED = ("fx_cartsmoke_0", "fx_cartsmoke_1")
X0, X1 = -1.48, 1.55             # chassis
ZL = 0.55                       # longerons a +-ZL
YB, YT = 0.62, 0.82             # dessous / dessus des longerons
WR = 0.46                       # rayon des roues
TZ = 0.42                       # chevalets a +-TZ
YTOP = 3.05


def chassis(m, r):
    for nm, z in (("av", ZL), ("ar", -ZL)):
        m.box(r, "longeron_" + nm, X0, YB, z - 0.09, X1, YT, z + 0.09, {"all": "beam", "+x": "end", "-x": "end"})
    for i, x in enumerate((-1.37, 0.05, 1.42)):
        m.box(r, "traverse_%d" % i, x - 0.09, YB - 0.02, -ZL - 0.1, x + 0.09, YT - 0.02, ZL + 0.1,
              {"all": "beam", "+z": "end", "-z": "end"})
    # plancher : planches le long de z, certaines manquantes, une cassee qui pend
    for i, x in enumerate((-0.9, -0.68, -0.22, 0.24, 0.46, 0.92)):    # planches voisines : chevauchement de 0.02
        z0, z1 = -ZL + 0.02, ZL - 0.02 - (0.3 if i == 3 else 0.0)
        m.box(r, "planche_%d" % i, x - 0.12, YT, z0 - 0.02 * (i % 2), x + 0.12, YT + 0.06 + 0.02 * (i % 2), z1 + 0.02 * (i % 2),
              {"all": "wood", "+x": "end", "-x": "end"})
    bb.beam(m, m.bone("detail_planche"), "planche_pend", (0.7, YT + 0.03, 0.2), (0.62, 0.25, 0.42), 0.18, 1.5 * P, mat="wood", roll=90.0,
            split_b=True, tip=0.12, seed=5)
    # essieux
    for i, x in enumerate((-0.7, 1.05)):
        m.box(r, "essieu_%d" % i, x - 0.07, YB - 0.14, -ZL - 0.31, x + 0.07, YB, ZL + 0.31, {"all": "beam", "+z": "end", "-z": "end"})


def wheels(m, r):
    """Quatre grosses roues A RAYONS cerclees de fer (batlib_b.wheel, fond sombre entre les rayons), tournees d'angles
    non ronds ; l'arriere droite a perdu deux troncons de jante et un rayon ; la cinquieme, arrachee et cassee
    (rayon casse), est appuyee a gauche."""
    base = dict(th=3 * P, rim=3.5 * P, hub=0.18, spokes=6, spoke_w=2.5 * P, spoke_d=1.25 * P, n_rim=12, backing=True)
    specs = (("roue_avg", -0.7, ZL + 0.3, bb.rx(-4.3), 7.3, {}),
             ("roue_avd", 1.05, ZL + 0.3, bb.rx(-2.7), 4.1, {}),
             ("roue_arg", -0.7, -ZL - 0.3, bb.ry(180.0) @ bb.rx(-5.1), 13.7, {}),
             ("roue_ard", 1.05, -ZL - 0.3, bb.ry(180.0) @ bb.rx(-7.6), 2.9, dict(skip_rim=(2, 3), skip_spoke=(1,))))
    for nm, x, z, R, ph, extra in specs:
        kw = dict(base, R=R, phase=ph, **extra)
        cy = WR + 0.16
        cy -= bb.wheel_low((x, cy, z), WR, **kw) - 0.004
        bb.wheel(m, r, nm, (x, cy, z), WR, **kw)
    kw = dict(th=3 * P, rim=3.5 * P, hub=0.16, spokes=6, spoke_w=2 * P, spoke_d=1.25 * P, R=bb.ry(32.0) @ bb.rx(-9.0),
              skip_rim=(9, 10), broken={3: 0.3}, phase=3.0)
    cy = WR + 0.16
    cy -= bb.wheel_low((-1.95, cy, 0.55), WR, **kw) - 0.004
    bb.wheel(m, r, "roue_arrachee", (-1.95, cy, 0.55), WR, **kw)


def trestle(m, r):
    dm = m.bone("detail_milieu")             # traverses du milieu : pieces fines masquees au loin
    for side, z in (("av", TZ), ("ar", -TZ)):
        bb.beam(m, r, "jambe_g_" + side, (-1.02, YT - 0.06, z), (-0.2, YTOP + 0.12, z), 0.26, 0.18, mat="beam")
        for nm, xb in (("g", -0.96), ("d", 1.21)):       # semelles ferrees au pied des jambes
            m.box(r, "semelle_%s_%s" % (nm, side), xb - 0.19, YT + 0.005, z - 0.15, xb + 0.19, YT + 0.13, z + 0.15,
                  {"all": "beam", "+x": "end", "-x": "end", "+y": "iron"})
        bb.beam(m, r, "jambe_d_" + side, (1.27, YT - 0.06, z), (0.45, YTOP + 0.12, z), 0.26, 0.18, mat="beam")
        m.box(r, "sommet_" + side, -0.52, YTOP, z - 0.12, 0.88, YTOP + 0.24, z + 0.12, {"all": "beam", "+x": "end", "-x": "end"})
        m.box(dm, "milieu_" + side, -0.76, 1.74, z - 0.12, 1.01, 1.92, z + 0.12, {"all": "beam", "+x": "end", "-x": "end"})
        for i, x in enumerate((-0.42, 0.78)):
            m.box(r, "ferrure_%s_%d" % (side, i), x - 0.07, YTOP - 0.03, z - 0.14, x + 0.07, YTOP + 0.25, z + 0.14, "iron")
    m.box(r, "poutre_sommitale", 0.08, YTOP + 0.22, -TZ - 0.2, 0.3, YTOP + 0.42, TZ + 0.2, {"all": "beam", "+z": "end", "-z": "end"})
    for i, z in enumerate((-TZ - 0.1, TZ + 0.1)):
        m.box(r, "ferrure_sommet_%d" % i, 0.05, YTOP + 0.26, z - 0.05, 0.33, YTOP + 0.45, z + 0.05, "iron")


def arm(m, r):
    """Bras tombe vers la gauche : bout arriere eclate, pointe de fer conique (trois troncons)."""
    a, b = np.array([0.62, 1.03, 0.04]), np.array([-1.8, 2.02, 0.04])
    out = bb.beam(m, r, "bras", a, b, 0.26, 0.26, mat="beam", split_a=True, tip=0.2, seed=7, overlap=True)
    R, L = out["R"], out["L"]
    s0 = L - 0.03
    for i, (ln, s) in enumerate(((0.16, 0.32), (0.15, 0.22), (0.14, 0.12))):
        bb.rbox(m, r, "pointe_%d" % i, a + R @ np.array([s0 + ln / 2, 0, 0]), (ln, s, s), "iron", R)
        s0 += ln - 0.03
    m.box(r, "bras_lien", -0.05, 1.12, -0.12, 0.08, 1.47, 0.2, "rope_h")
    return out


def build():
    m = bb.Model(NAME)
    r = m.root
    rng = random.Random(20)
    chassis(m, r)
    wheels(m, r)
    trestle(m, r)
    arm(m, r)
    # poteau de butee a droite (traverse et ferrure) et chaine qui pend depuis le sommet
    bb.beam(m, r, "poteau_butee", (1.48, YT - 0.05, 0.0), (1.82, 1.72, 0.0), 0.18, 0.18, mat="beam")
    m.box(r, "butee_traverse", 1.68, 1.64, -0.22, 1.96, 1.78, 0.24, {"all": "beam", "+z": "end", "-z": "end"})
    m.box(r, "butee_ferrure", 1.72, 1.78, -0.08, 1.92, 1.86, 0.1, "iron")
    pts = bb.sag_points((0.9, YTOP + 0.1, 0.0), (1.8, 1.84, 0.01), 0.3, 8)
    bb.chain(m, m.bone("detail_chaine"), "chaine", pts, link=0.21, w=0.13, t=0.055)
    # corde qui pend du chevalet
    bb.rope_line(m, m.bone("detail_corde"), "corde", (-0.62, 1.44, 0.18), (-0.78, 0.75, 0.3), sag=0.06, n=3)
    # poutres brisees au sol, gravats, pierres, herbe
    for i, (a, b, w, sa, sb) in enumerate((((-1.35, 0.09, 1.3), (-0.55, 0.09, 1.45), 0.17, True, True),
                                           ((1.85, 0.09, 1.1), (2.4, 0.09, 0.72), 0.16, False, True),
                                           ((0.3, 0.08, -1.25), (1.1, 0.08, -1.05), 0.15, True, False))):
        bb.beam(m, r, "debris_poutre_%d" % i, a, b, w, w, mat="beam_g", split_a=sa, split_b=sb, seed=60 + i, ground=True)
    for i, (x, z, sx, sy, sz, yaw, mat) in enumerate((
            (1.9, -0.1, 0.34, 0.24, 0.3, 15, "block"), (2.15, 0.15, 0.26, 0.18, 0.22, -25, "block_g"),
            (1.65, 1.1, 0.24, 0.16, 0.22, 40, "block"), (-0.2, 1.15, 0.22, 0.14, 0.2, 10, "block_g"),
            (0.55, 1.2, 0.2, 0.12, 0.18, -35, "block_moss"), (-1.0, -1.05, 0.26, 0.16, 0.22, 20, "block"),
            (2.05, -0.75, 0.3, 0.2, 0.26, 5, "block_moss"))):
        bb.rock(m, r if i in (0, 6) else m.detail, "pierre_%d" % i, (x, z), (sx, sy, sz), yaw=yaw, mat=mat)
    bb.debris(m, "gravats", 0.2, 0.9, 2.2, 0.45, n=12, seed=61, mats=("stone", "soil", "stone", "soil"), hmax=1.75)
    for i, (x, z, s, k) in enumerate(((-2.3, 0.1, 0.32, "grass_a"), (2.3, -0.3, 0.36, "grass_dry"), (1.3, 1.25, 0.26, "grass_b"),
                                      (-0.9, 1.25, 0.24, "grass_c"), (0.2, -1.2, 0.3, "grass_a"), (-1.9, -0.8, 0.3, "grass_b"),
                                      (2.25, 0.9, 0.28, "grass_a"))):
        bb.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    for i, (x, z) in enumerate(((-0.45, ZL), (0.5, -ZL))):
        m.box(m.detail, "mousse_%d" % i, x - 0.18, YT - P / 2, z - 0.1, x + 0.18, YT + 1.5 * P, z + 0.1, "moss")
    m.fx("fx_cartsmoke_0", (0.2, 1.0, 0.0))
    m.fx("fx_cartsmoke_1", (-0.6, 1.6, 0.1))
    # colliders : chassis + roues, chevalet, bras
    m.collide((X0, 0.0, -ZL - 0.4, X1, YT + 0.06, ZL + 0.4))
    m.collide((-1.0, YT, -TZ - 0.15, 1.25, YTOP + 0.42, TZ + 0.15))
    m.collide((-1.9, 1.05, -0.12, -0.2, 2.15, 0.2))
    return m


def main():
    return bb.finish(build(), light=0, required=REQUIRED, variants=bb.PLAIN, yaw=-18, pitch=18)


if __name__ == "__main__":
    main()
