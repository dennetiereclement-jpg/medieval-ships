"""necro_camp_abandonne (1.37.0, groupe D) : camp abandonne (case 2 de necro2.png).

Tente de toile beige (teintee et tachee par la variante) dechiree : toit affaisse en quatre pans (PLANS inclines),
bande haute du pignon qui suit le bord affaisse, pans qui pendent devant (gauche long troue, milieu et droite en
lanieres : os wave_0..2), rideaux de cote (os wavez_0, wavez_1), fond sombre a l'interieur ; poteaux d'angle a
traverse, perche oblique a gauche, croisillon au sommet, poteau central ; rubans de la couleur de la variante noues
aux poteaux et qui pendent (os wave_3..6) ; foyer eteint (anneau de pierres, cendres, buches calcinees, fumee
discrete fx_smoke_0), pierres moussues a gauche, caisse cerclee et pierre violette a droite, touffes d'herbe et petits
debris. ~4.3 x 3.2 x 2.6 blocs. Os animes et points : wave_0..6, wavez_0..1, fx_smoke_0, fx_soul_0 ; only_<variante>_*.
    python3 tools/necro/generate_necro_camp_abandonne.py
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import necrolib_d as nd  # noqa: E402

P = nd.P
T = nd.TENT
NAME = "necro_camp_abandonne"
REQUIRED = tuple("wave_%d" % i for i in range(7)) + ("wavez_0", "wavez_1", "fx_smoke_0", "fx_soul_0",
                                                     "only_necrotique_runes", "only_sang_coulures", "only_impie_poison",
                                                     "only_spectral_givre")
ZF, ZB = T["zf"], T["zb"]
FIRE = (0.2, 1.12)


def tent(m, r):
    """Toile, poteaux, rubans."""
    # pignon (bande haute fixe), toit en quatre pans inclines, fond (double plan : interieur sombre / exterieur toile)
    m.plane(r, "pignon", "+z", T["X0"], T["GY0"], ZF + 0.375 * P, T["X1"], T["GY1"], ZF + 0.375 * P, "canvas_gable")
    pts = [T["L"], T["S1"], T["A"], T["S2"], T["R"]]
    for i, ((x0, y0), (x1, y1)) in enumerate(zip(pts, pts[1:])):
        L = math.hypot(x1 - x0, y1 - y0) + 0.02
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        m.plane(r, "toit_%d" % i, "+y", cx - L / 2, cy, ZB, cx + L / 2, cy, ZF, "canvas_roof", rot=nd.rz(ang))
    m.plane(r, "fond_int", "+z", T["X0"], 0.0, ZB + 0.5 * P, T["X1"], T["GY1"], ZB + 0.5 * P, "tent_back_in")
    m.plane(r, "fond_ext", "+z", T["X0"], 0.0, ZB, T["X1"], T["GY1"], ZB, "tent_back_out")
    # pans qui pendent devant (derriere la bande haute), rideaux de cote
    zfl = ZF - 0.5 * P
    for i, ((x0, x1, top), mat, h) in enumerate(zip(T["flaps"], ("canvas_flap_l", "canvas_flap_c", "canvas_flap_r"),
                                                    (26 / 16.0, 18 / 16.0, 16 / 16.0))):
        w = m.bone("wave_%d" % i, pivot=((x0 + x1) / 2, top, zfl))
        m.plane(w, "pan_%d" % i, "+z", x0, top - h, zfl, x1, top, zfl, mat)
    for i, (x, top) in enumerate(((T["L"][0] - 0.03, T["L"][1]), (T["R"][0] + 0.03, T["R"][1]))):
        w = m.bone("wavez_%d" % i, pivot=(x, top, (ZB + ZF) / 2))
        m.plane(w, "rideau_%d" % i, "+x", x, top - 22 / 16.0, ZB + 0.06, x, top, ZF - 0.06, "canvas_side")
    # poteaux (en retrait du pan avant), traverses, perche oblique, croisillon du sommet, poteau central, faitage
    pz0, pz1 = ZF - 2.75 * P, ZF - 1.0 * P
    parts = {}
    for nm, x, h in (("g", T["L"][0], 2.32), ("d", T["R"][0], 2.38)):
        parts["poteau_" + nm] = m.box(r, "poteau_" + nm, x - 1.25 * P, 0.0, pz0, x + 1.25 * P, h, pz1, "wood_lv")
    parts["traverse_g"] = m.box(r, "traverse_g", T["L"][0] - 0.36, 2.13, pz0 + 0.25 * P, T["L"][0] + 0.22, 2.23,
                                pz1 - 0.25 * P, "wood_l")
    parts["traverse_d"] = m.box(r, "traverse_d", T["R"][0] - 0.18, 2.17, pz0 + 0.25 * P, T["R"][0] + 0.22, 2.27,
                                pz1 - 0.25 * P, "wood_l")
    p0, p1 = np.array([-1.98, 0.07]), np.array([-1.44, 2.12])
    L = float(np.linalg.norm(p1 - p0))
    ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
    nd.rbox(m, r, "perche", ((p0 + p1) / 2).tolist() + [ZF - 2.0 * P], (L, 2.0 * P, 2.0 * P), "wood_l", nd.rz(ang))
    ax, ay = T["A"]
    for i, a in enumerate((52.0, -52.0)):
        nd.rbox(m, r, "croisillon_%d" % i, (ax, ay + 0.04, ZF + (2.0 + 0.5 * i) * P), (0.78, 2.5 * P, 2.0 * P), "wood_l", nd.rz(a))
    m.box(r, "poteau_centre", ax - 1.0 * P, 0.0, ZF - 0.5, ax + 1.0 * P, ay - 0.08, ZF - 0.38, "wood_lv")
    m.box(r, "faitage", ax - 1.0 * P, ay - 0.16, ZB + 2.0 * P, ax + 1.0 * P, ay - 0.08, ZF - 0.5, "wood_l")
    for nm, x in (("ar_g", T["L"][0]), ("ar_d", T["R"][0])):
        m.box(r, "poteau_" + nm, x - 1.0 * P, 0.0, ZB + 1.0 * P, x + 1.0 * P, 2.1, ZB + 3.0 * P, "wood_lv")
    # rubans noues aux poteaux et au sommet, et qui pendent
    for nm, x, y in (("g", T["L"][0], 1.98), ("d", T["R"][0], 2.02)):
        m.box(r, "noeud_" + nm, x - 1.75 * P, y, ZF - 3.5 * P, x + 1.75 * P, y + 0.15, ZF, "cloth_s")
    m.box(r, "noeud_sommet", ax - 0.08, ay - 0.05, ZF + 0.75 * P, ax + 0.08, ay + 0.1, ZF + 4.25 * P, "cloth_s")
    zr = ZF + 0.75 * P
    for i, (x, top, mat, h) in enumerate(((T["L"][0] - 0.16, 2.08, "ribbon", 1.4), (T["L"][0] + 0.02, 2.06, "ribbon_b", 0.85),
                                          (T["R"][0] - 0.06, 2.1, "ribbon", 1.3), (T["R"][0] + 0.13, 2.12, "ribbon_b", 0.8))):
        wd = MATW[mat]
        w = m.bone("wave_%d" % (3 + i), pivot=(x, top, zr))
        m.plane(w, "ruban_%d" % i, "+z", x - wd / 2, top - h, zr, x + wd / 2, top, zr, mat)
    return parts


MATW = {"ribbon": 4 / 16.0, "ribbon_b": 5 / 16.0}


def fire(m, r, rng):
    """Foyer eteint : anneau de pierres, cendres, buches calcinees."""
    cx, cz = FIRE
    stones = []
    for i in range(9):
        a = 2 * math.pi * i / 9 + 0.2
        rr = 0.56 + 0.04 * math.sin(i * 2.3)
        x, z = cx + rr * math.cos(a), cz + rr * 0.85 * math.sin(a)
        sx, sz = 0.28 + 0.03 * (i % 3), 0.26 + 0.02 * ((i + 1) % 3)
        h = 0.2 + 0.03 * ((i * 7) % 4)
        stones.append(m.box(r, "foyer_%d" % i, nd.snap(x - sx / 2), 0.0, nd.snap(z - sz / 2), nd.snap(x + sx / 2), h,
                            nd.snap(z + sz / 2), "block" if i % 4 else "block_moss"))
    m.box(r, "cendres", cx - 0.32, 0.0, cz - 0.26, cx + 0.32, 0.05, cz + 0.26, "ash")
    m.box(r, "cendres_2", cx - 0.18, 0.0, cz - 0.14, cx + 0.2, 0.08, cz + 0.16, "ash")
    for i, (yaw, L, yc, hh) in enumerate(((20.0, 0.5, 0.075, 0.07), (-45.0, 0.44, 0.1175, 0.065), (80.0, 0.4, 0.16, 0.06))):
        nd.rbox(m, r, "buche_%d" % i, (cx + 0.02 * i, yc, cz), (L, hh, 0.08 - 0.01 * i), "char", nd.ry(yaw))
    return stones


def crate(m, r):
    """Caisse cerclee de la planche (lattes verticales dans un cadre, coins de fer), pierre violette dessus."""
    x0, x1, y1, z0, z1 = 1.38, 2.12, 0.74, -0.02, 0.7
    body = m.box(r, "caisse", x0, 0.0, z0, x1, y1, z1, {"all": "wood_lv", "+y": "wood"})
    fw = 2.0 * P
    h = fw / 2
    for i, (cx, cz) in enumerate(((x0, z0), (x1, z0), (x0, z1), (x1, z1))):
        m.box(r, "caisse_poteau%d" % i, cx - h, 0.0, cz - h, cx + h, y1 + P, cz + h, "wood_l")
        m.box(r, "caisse_coin%d" % i, cx - h - 0.5 * P, y1 - 0.12, cz - h - 0.5 * P, cx + h + 0.5 * P, y1 + 0.5 * P,
              cz + h + 0.5 * P, "iron")
    hr = h - 0.5 * P
    for nm, ya, yb in (("haut", y1 - fw, y1 + 0.5 * P), ("milieu", 0.33, 0.33 + fw), ("bas", 0.0, fw)):
        m.box(r, "caisse_rail_av_" + nm, x0 + h, ya, z1 - hr, x1 - h, yb, z1 + hr, "wood_l")
        m.box(r, "caisse_rail_g_" + nm, x0 - hr, ya, z0 + h, x0 + hr, yb, z1 - h, "wood_l")
    pierre = m.box(r, "pierre_violette", 1.6, y1 + 0.5 * P, 0.22, 1.86, y1 + 0.26, 0.48, "block")
    return body, pierre


def build():
    m = nd.Model(NAME)
    r = m.root
    rng = random.Random(2)
    tent(m, r)
    stones = fire(m, r, rng)
    body, pierre = crate(m, r)
    # pierres moussues a gauche
    left = []
    for i, (x0, x1, z0, z1, h, mat) in enumerate(((-1.95, -1.55, 0.6, 1.0, 0.36, "block_moss"),
                                                  (-1.55, -1.12, 0.72, 1.12, 0.42, "block_moss"),
                                                  (-1.3, -0.96, 1.12, 1.42, 0.22, "block"),
                                                  (-2.15, -1.92, 1.0, 1.24, 0.18, "block_d"))):
        left.append(m.box(r, "pierre_g%d" % i, x0, 0.0, z0, x1, h, z1, mat))
    nd.moss_drip(m, "mousse_g0", "+z", -1.93, 0.36, 1.0 + 0.75 * P, 0.24, 0.36, "moss_drip_c")
    nd.moss_drip(m, "mousse_g1", "+z", -1.5, 0.42, 1.12 + 0.75 * P, 0.3, 0.32, "moss_drip_b")
    # herbe, debris bas autour du foyer
    for i, (x, z, s) in enumerate(((-0.9, 1.35, 0.36), (-2.1, 0.5, 0.3), (1.2, 1.25, 0.34), (2.2, 0.95, 0.4),
                                   (2.05, -0.3, 0.3), (-0.6, 0.75, 0.24), (0.95, 0.6, 0.26), (-2.0, -0.6, 0.3))):
        nd.grass(m, "herbe_%d" % i, (x, 0, z), s, yaw=rng.uniform(0, 90), kind=("grass_a", "grass_b", "grass_c")[i % 3])
    nd.debris(m, "debris", FIRE[0], FIRE[1], 1.15, 0.6, n=12, seed=21)
    # details propres a chaque variante
    on = m.bone("only_necrotique_runes")
    nd.rune(m, on, "rune_g1", left[1], "+z", 0.5, s=0.1)
    nd.rune(m, on, "rune_caisse", body, "+x", 0.5, s=0.1)
    nd.rune(m, on, "rune_foyer", stones[2], "+z", 0.5, s=0.07)
    nd.puddle(m, on, "glow_flaque_rune", (FIRE[0] - 0.05, FIRE[1] + 0.02), 0.12, 0.08, "glow_rune")
    os_ = m.bone("only_sang_coulures")
    nd.puddle(m, os_, "flaque_sang", (-0.6, 1.25), 0.2, 0.1, "blood")
    nd.streak(m, os_, "sang_caisse", body, "-x", 0.6, 0.3, mat="blood", drop=0.05)
    nd.streak(m, os_, "sang_pierre", left[1], "+z", 0.3, 0.22, mat="blood")
    oi = m.bone("only_impie_poison")
    nd.puddle(m, oi, "flaque_poison", (0.95, 1.35), 0.2, 0.1, "poison")
    nd.streak(m, oi, "poison_caisse", body, "-x", 0.3, 0.32, mat="poison", drop=0.05)
    nd.streak(m, oi, "poison_pierre", left[0], "+z", 0.6, 0.2, mat="poison")
    og = m.bone("only_spectral_givre")
    for b in (left[0], left[1], pierre, stones[4], stones[6]):
        nd.crust(m, og, "givre_" + b.name, b, "frost", th=0.75 * P, cover=0.8)
    for i, x in enumerate((T["L"][0] - 0.3, T["L"][0] - 0.12, T["R"][0] + 0.1)):
        nd.icicle(m, og, "stalactite_%d" % i, (x, 2.13 if i < 2 else 2.17, ZF - 1.875 * P), 0.1)
    m.fx("fx_smoke_0", (FIRE[0], 0.22, FIRE[1]))
    m.fx("fx_soul_0", (T["A"][0], 1.3, -0.4))
    # colliders : poteaux, caisse
    for x in (T["L"][0], T["R"][0], T["A"][0]):
        m.collide((x - 0.1, 0.0, ZF - 0.5 if x == T["A"][0] else ZF - 0.2, x + 0.1, 2.3, ZF - 0.38 if x == T["A"][0] else ZF - 0.05))
    m.collide((1.36, 0.0, -0.04, 2.14, 0.75, 0.72))
    m.collide((-1.95, 0.0, 0.6, -1.12, 0.4, 1.12))
    return m


def main():
    return nd.finish(build(), light=1, required=REQUIRED, yaw=-14, pitch=16)


if __name__ == "__main__":
    main()
