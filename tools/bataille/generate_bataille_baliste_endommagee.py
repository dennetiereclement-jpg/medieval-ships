"""bataille_baliste_endommagee (1.41.0, groupe G) : baliste de siege ENDOMMAGEE (etat `endommage` de l'engin).

La baliste de la 1.40.0 (memes pieces, memes textures, meme repere : generate_bataille_baliste) apres un coup dur :
- affut, fut, cadre de l'arc et echeveaux en place ; le treuil et la griffe sont restes en arriere ;
- BRAS GAUCHE CASSE : son premier troncon s'arrete en echardes pres de l'echeveau, le reste du bras (deux troncons,
  bague et pointe de fer) gît au sol devant a gauche, avec un bout de corde ;
- CORDE ROMPUE : le brin droit pend du bras droit (intact) jusqu'au sol ou son bout traine ;
- ROUE AVANT GAUCHE ARRACHEE : couchee au sol a cote, l'essieu repose sur une cale de bois ;
- le CARREAU est tombe : couche au sol devant a droite, la pointe dans l'herbe ;
- autour : planches et echardes, cailloux, terre remuee, herbe.
Pas d'animation (ne tire jamais). Un seul atlas (bataille_g_rouge). ~4 x 2.2 x 3.6 blocs (meme emprise que la baliste).
    python3 tools/bataille/generate_bataille_baliste_endommagee.py
"""
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_g as bg  # noqa: E402
import generate_bataille_baliste as gb  # noqa: E402  (pieces et cotes de la baliste)

P = bg.P
NAME = "bataille_baliste_endommagee"
REQUIRED = ()


def wheels(m, r):
    """Trois roues en place ; la roue avant gauche est arrachee et couchee au sol (contre un caillou)."""
    for i, z in enumerate(gb.WZ):
        for s in (-1, 1):
            if i == 1 and s < 0:
                continue
            bg.siege_wheel(m, r, "roue_%d%s" % (i, "d" if s > 0 else "g"), (s * gb.WX, 0.5, z), gb.WR,
                           R=bg.ry(90.0 * s), phase=7.0 + 13.0 * i + (5.0 if s > 0 else 0.0))
    # roue arrachee : couchee, un peu relevee sur un caillou
    bg.siege_wheel(m, r, "roue_tombee", (-1.42, 0.2, 1.62), gb.WR, R=bg.ry(-25.0) @ bg.rx(-90.0), phase=11.0)
    bg.rock(m, r, "caillou_roue", (-1.0, 1.95), (0.16, 0.1, 0.14), yaw=30.0, mat="block_g")
    # cale de bois sous le bout de l'essieu avant gauche (la roue manque)
    bg.rbox(m, r, "cale_essieu", (-0.7, 0.2225, gb.WZ[1]), (0.3, 0.445, 0.26), {"all": "oak_d", "+y": "end_o"},
            bg.ry(12.0), ground=True)
    m.box(r, "essieu_bout", -0.92, 0.43, gb.WZ[1] - 0.06, -0.78, 0.55, gb.WZ[1] + 0.06, {"all": "iron", "-x": "iron_l"},
          ground=False)


def bow(m, r):
    """Cadre de l'arc sans les chiffons (arraches)."""
    m.box(r, "cadre_bas", -0.62, gb.YS0 - 0.03, gb.ZF0, 0.62, 1.52, gb.ZF1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    m.box(r, "cadre_haut", -0.62, 1.8, gb.ZF0, 0.62, 1.98, gb.ZF1, {"all": "beam_o", "+x": "end_o", "-x": "end_o"})
    for s in (-1, 1):
        m.box(r, "fenetre_%d" % (s > 0), s * 0.15, gb.YS1 - 0.02, gb.ZF0 + 0.01, s * 0.27, 1.82, gb.ZF1 - 0.01, "beam_ov")
        m.box(r, "echeveau_%d" % (s > 0), s * 0.36, 1.5, gb.ZF0 - 0.02, s * 0.56, 1.82, gb.ZF1 + 0.02, "cloth_s")
        for nm, y0, y1 in (("haut", 1.96, 2.03), ("bas", 1.28, gb.YS0 - 0.01)):
            m.box(r, "plaque_%s_%d" % (nm, s > 0), s * 0.33, y0, gb.ZF0 - 0.03, s * 0.59, y1, gb.ZF1 + 0.03, "iron_l")
        m.box(r, "cheville_%d" % (s > 0), s * 0.43, 2.03, gb.ZF0 + 0.05, s * 0.49, 2.1, gb.ZF1 - 0.05, "iron")
    # un lambeau de la gaine rouge pend encore a gauche
    bg.strip(m, 0, -0.56, -0.4, 1.86, 0.3, gb.ZF1 + 0.045, "rag_b")


def arm_segments(m, b, side, p0, upto=3, split_last=False):
    nm = "d" if side > 0 else "g"

    def L(x, z):
        return p0 + np.array([side * x, 0.0, z])
    segs = (((0.0, 0.0), (0.6, -0.07), 0.22, 0.17), ((0.56, -0.065), (1.1, -0.2), 0.18, 0.14),
            ((1.06, -0.19), (1.44, -0.17), 0.14, 0.11))
    for i, (a, c, w, h) in enumerate(segs[:upto]):
        last = split_last and i == upto - 1
        if last:
            c = (a[0] + 0.82 * (c[0] - a[0]), a[1] + 0.82 * (c[1] - a[1]))
        bg.beam(m, b, "bras_%s_%d" % (nm, i), L(*a), L(*c), w, h, mat="beam_ol", end_mat="end_o", split_b=last,
                tip=0.16 if last else None, seed=17 + i)
    d1 = L(0.6, -0.07) - L(0, 0)
    R1 = bg.frame_of(d1)
    if split_last:          # bras casse : ligature courte (les echardes commencent plus loin)
        bg.rbox(m, b, "ligature_%s" % nm, L(0, 0) + R1 @ np.array([0.1, 0, 0]), (0.16, 0.26, 0.21), "cloth_s", R1)
    else:
        bg.rbox(m, b, "ligature_%s" % nm, L(0, 0) + R1 @ np.array([0.33, 0, 0]), (0.26, 0.26, 0.21), "cloth_s", R1)
    return L


def arms(m, r):
    """Bras droit intact (corde rompue qui pend) ; bras gauche casse net, son bout au sol."""
    p0 = gb.PIV.copy()
    L = arm_segments(m, r, 1, p0)
    for i, ((x, z), (x2, z2), sz) in enumerate((((0.58, -0.068), (0.6, -0.07), 0.27), ((1.08, -0.195), (1.1, -0.2), 0.22))):
        Rb = bg.frame_of(L(x2, z2) - L(x, z) + np.array([1e-3, 0, 0]))
        bg.rbox(m, r, "bague_d_%d" % i, L(x, z), (0.09, sz, sz - 0.04), "iron_l", Rb)
    R3 = bg.frame_of(L(1.44, -0.17) - L(1.06, -0.19))
    bg.rbox(m, r, "pointe_d", L(1.44, -0.17), (0.16, 0.2, 0.15), {"all": "iron_l", "+x": "iron", "-x": "iron"}, R3)
    # brin droit rompu : pend de la pointe jusque sur le plancher, bout effiloche
    tipd = np.array([gb.SX, gb.YA - 0.04, gb.ZS])
    bg.rope_line(m, r, "corde_rompue_d", tipd, (1.84, 0.08, 0.74), th=1.5 * P, mat="rope_h", n=1)
    bg.rope_line(m, r, "corde_rompue_d_bout", (1.81, 0.05, 0.76), (1.52, 0.05, 1.02), th=1.5 * P, mat="rope", n=1)
    # bras gauche : premier troncon casse en echardes
    pg = gb.PIV * np.array([-1, 1, 1])
    arm_segments(m, r, -1, pg, upto=1, split_last=True)
    # le reste du bras gauche, au sol devant a gauche (echardes au bout casse, bague, pointe de fer, bout de corde)
    a, b = np.array([-1.05, 0.13, 1.05]), np.array([-1.92, 0.125, 1.42])
    bm = bg.beam(m, r, "bras_g_casse", a, b, 0.18, 0.14, mat="beam_ol", end_mat="end_o", split_a=True, tip=0.18, seed=23,
                 ground=True)
    bg.rbox(m, r, "bague_g_casse", a + bm["R"] @ np.array([0.45, 0, 0]), (0.09, 0.22, 0.18), "iron_l", bm["R"])
    bg.rbox(m, r, "pointe_g", b + bm["R"] @ np.array([-0.02, 0, 0]), (0.16, 0.22, 0.18),
            {"all": "iron_l", "+x": "iron", "-x": "iron"}, bm["R"], ground=True)
    bg.rope_line(m, r, "corde_rompue_g", b + np.array([0.05, 0.06, 0.08]), (-1.6, 0.055, 1.78), th=1.5 * P, mat="rope_h")


def fallen_bolt(m, r):
    """Carreau tombe : couche au sol devant a droite, la pointe dans l'herbe."""
    bg.bolt(m, r, "carreau", (0.9, 0.125, 1.38), (1.95, 0.125, 2.0), shaft=0.09, head_len=0.4, roll=45.0, blade_roll=0.0)
    # eclat du cadre tombe dans la gorge, a travers la fenetre de l'arc (le carreau n'y est plus)
    bg.beam(m, r, "eclat_gorge", (0.0, 1.59, 0.42), (0.0, 1.59, 1.34), 0.18, 0.34, mat="beam_ol", end_mat="end_o",
            split_a=True, split_b=True, tip=0.12, seed=9)


def scenery(m, r):
    rng = random.Random(141)
    # planches et echardes eparpillees
    for i, (a, b, w, h, seed) in enumerate((((-0.2, 0.037, 1.55), (0.45, 0.037, 1.85), 0.07, 0.16, 31),
                                            ((1.25, 0.037, -0.55), (1.6, 0.037, -1.15), 0.07, 0.13, 32),
                                            ((-1.5, 0.037, -0.35), (-1.2, 0.037, -0.95), 0.07, 0.12, 33))):
        bg.beam(m, r, "eclat_%d" % i, a, b, w, h, mat="beam_ol", end_mat="end_o", split_a=True, split_b=True, tip=0.08,
                seed=seed, ground=True)
    for i, (x, z, sx, sy, sz, yaw, mat) in enumerate(((-0.55, 2.0, 0.2, 0.12, 0.16, 20, "block"),
                                                     (1.45, 0.45, 0.16, 0.1, 0.14, -30, "block_g"),
                                                     (-1.65, -0.1, 0.14, 0.08, 0.12, 45, "block_moss"),
                                                     (0.5, -1.75, 0.18, 0.1, 0.14, 10, "block"))):
        bg.rock(m, r if i < 2 else m.detail, "caillou_%d" % i, (x, z), (sx, sy, sz), yaw=yaw, mat=mat)
    for i, (x, z, s, k) in enumerate(((-1.85, 0.4, 0.3, "grass_a"), (1.4, -0.2, 0.3, "grass_b"), (1.05, 1.95, 0.26, "grass_a"),
                                      (-0.5, 1.95, 0.24, "grass_c"), (0.3, -1.75, 0.26, "grass_dry"),
                                      (-1.1, -1.6, 0.24, "grass_b"), (-1.95, 1.0, 0.22, "grass_dry"),
                                      (2.0, 1.75, 0.22, "grass_c"))):
        bg.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=k)
    bg.debris(m, "terre", 0.0, 0.3, 1.7, 1.7, n=10, seed=47, mats=("soil", "soil", "stone"), hmax=1.25)


def build():
    m = bg.Model(NAME)
    m.hole_prune = True
    r = m.root
    gb.chassis(m, r)
    wheels(m, r)
    gb.stock(m, r)
    bow(m, r)
    arms(m, r)
    gb.claw_winch(m, r)              # griffe, treuil et cable au repos (os de la baliste, sans animation)
    fallen_bolt(m, r)
    scenery(m, r)
    m.collide((-1.05, 0.0, -1.5, 1.05, 0.82, 1.35))
    m.collide((-0.65, 0.82, -1.7, 0.65, 2.05, 1.25))
    m.collide((-1.75, 0.0, 1.25, -1.05, 0.3, 2.0))
    return m


def main():
    return bg.finish(build(), light=0, required=REQUIRED, variants=bg.PLAIN, yaw=-148, pitch=18, icon_yaw=-140,
                     icon_pitch=24)


if __name__ == "__main__":
    main()
