"""jungle_camp_abandonne (1.37.0, groupe A) : petit camp abandonne (case 2 de jungle.png).

Deux poteaux ligatures portant une toile dechiree : pan avant pendant (ondule), toit incline vers l'arriere, pans
lateraux jusqu'au sol ; feu de camp ETEINT (cercle de pierres, buches carbonisees, cendres, batonnets blanchis) ;
lances / fleches appuyees a gauche avec une grande fougere, petite caisse ; a droite deux caisses empilees cerclees
de fer, une petite lanterne allumee posee sur la caisse et une bougie sur une pierre plate (flammes qui
vacillent).
~4.5 x 2.7 x 3.6 blocs. Os : wave_0 (pan avant), wavez_1 / wavez_2 (pans lateraux), flicker_0 (flammes des bougies),
flicker_1 (verre de la lanterne), fx_flame_0 / fx_flame_1, fx_leaf_0. Lumiere cuite : reflet chaud des bougies
et de la lanterne sur les caisses.
    python3 tools/jungle/generate_jungle_camp_abandonne.py
"""
import math
import os

import numpy as np
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import junglelib_a as ja  # noqa: E402

P = ja.P
NAME = "jungle_camp_abandonne"
REQUIRED = ("wave_0", "wavez_1", "wavez_2", "flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1", "fx_leaf_0")
CANDLE = (1.62, 0.3, 1.2)
LANTERN = (1.42, 0.66, 0.12)          # petite lanterne posee sur la caisse de droite
SOURCES = ({"p": CANDLE, "r": 1.5, "k": 1.0}, {"p": (LANTERN[0], LANTERN[1] + 0.2, LANTERN[2]), "r": 1.4, "k": 1.0})
XL, XR, ZP, TOP = -0.78, 1.12, -0.55, 2.55     # poteaux : x gauche, x droit, z, sommet


def campfire(m, r, cx, cz, rng):
    """Feu eteint : cercle de 9 pierres taillees, buches carbonisees croisees, batonnets blanchis, cendres."""
    with m.prop("lit_cendres"):
        m.box(r, "lit_cendres_a", cx - 0.5, 0.0, cz - 0.34, cx + 0.5, 0.04, cz + 0.34, "ash")
    for i in range(10):
        a = i * 36.0 + rng.uniform(-5, 5)
        ar = math.radians(a)
        rx, rz = 0.68, 0.5
        x, z = cx + rx * math.cos(ar), cz - rz * math.sin(ar)
        w, h, d = rng.uniform(0.2, 0.26), rng.uniform(0.1, 0.15), rng.uniform(0.15, 0.19)
        m.box(r, "pierre_feu_%d" % i, x - w / 2, 0.0, z - d / 2, x + w / 2, h, z + d / 2,
              {"all": "block", "-y": None}, rot=ja.rot(y=a + 90 + rng.uniform(-6, 6)))
    for i, (a, tilt) in enumerate(((10, 7), (75, -6), (135, 9), (-40, -8))):
        L = rng.uniform(0.55, 0.66)
        m.box(r, "buche_%d" % i, cx - L / 2, 0.05 + 0.03 * i, cz - 0.04, cx + L / 2, 0.13 + 0.03 * i, cz + 0.04,
              {"all": "char", "+x": "ash", "-x": "ash"}, rot=ja.rot(y=a, z=tilt))
    # batonnets blanchis : faisceau central effile et trois batons qui s'en ecartent (sans se croiser)
    for i, (w, y0, y1) in enumerate(((0.17, 0.05, 0.22), (0.12, 0.2, 0.36), (0.07, 0.34, 0.5))):
        m.box(r, "faisceau_%d" % i, cx - w / 2, y0 + 0.02, cz - w / 2, cx + w / 2, y1, cz + w / 2, {"all": "bone", "+y": "ash"},
              rot=ja.rot(y=20 + 25 * i))
    for i in range(3):
        a = math.radians(i * 120 + 50)
        bx, bz = cx + 0.05 * math.cos(a), cz - 0.05 * math.sin(a)
        m.box(r, "baton_%d" % i, bx - 0.026, 0.1, bz - 0.026, bx + 0.026, 0.48 - 0.06 * i, bz + 0.026,
              {"all": "bone", "+y": "ash"}, rot=ja.rot(x=math.sin(a) * 26, z=-math.cos(a) * 26))
    ja.patch(m, r, "cendres", (cx, cz), 0.95, 0.8, y=0.03, mat="cut_patch_ash")


def candles(m, r):
    """Pierre plate et grosse bougie allumee (flammes dans flicker_0, pivot a la base des flammes)."""
    x, y0, z = CANDLE[0], 0.0, CANDLE[2]
    m._prop = "bougies"
    m.box(r, "bougie_pierre", x - 0.22, 0.0, z - 0.16, x + 0.24, 0.09, z + 0.16, "block")
    fl = m.bone("flicker_0", pivot=(x, 0.3, z))
    for i, (dx, dz, h, w) in enumerate(((-0.02, 0.0, 0.26, 0.13),)):
        m.box(r, "bougie_%d" % i, x + dx - w / 2, 0.09, z + dz - w / 2, x + dx + w / 2, 0.09 + h, z + dz + w / 2, "wax")
        m.box(m.detail, "meche_%d" % i, x + dx - P / 4, 0.09 + h, z + dz - P / 4, x + dx + P / 4, 0.09 + h + P, z + dz + P / 4,
              "char")
        m.box(fl, "glow_flamme_%d" % i, x + dx - 0.032, 0.09 + h + P * 0.5, z + dz - 0.032, x + dx + 0.032,
              0.09 + h + 0.15, z + dz + 0.032, "glow_flame")
    m._prop = None
    m.fx("fx_flame_0", (x - 0.07, 0.46, z + 0.02))


def lantern(m, r):
    """Petite lanterne posee : socle, montants, verre lumineux (flicker_1), toit, anneau ; fx_flame_1."""
    x, y, z = LANTERN
    with m.prop("lanterne"):
        m.box(r, "lanterne_socle", x - 0.12, y, z - 0.12, x + 0.12, y + 0.05, z + 0.12, "beam_h")
        for i, (dx, dz) in enumerate(((-1, -1), (1, -1), (-1, 1), (1, 1))):
            m.box(r, "lanterne_montant_%d" % i, x + dx * 0.1 - 0.025, y + 0.04, z + dz * 0.1 - 0.025, x + dx * 0.1 + 0.025,
                  y + 0.33, z + dz * 0.1 + 0.025, "beam_v")
        m.box(r, "lanterne_toit", x - 0.13, y + 0.32, z - 0.13, x + 0.13, y + 0.37, z + 0.13, "beam_h")
        m.box(r, "lanterne_chapeau", x - 0.07, y + 0.37, z - 0.07, x + 0.07, y + 0.42, z + 0.07, "iron")
        m.box(r, "lanterne_anneau", x - 0.05, y + 0.42, z - 0.016, x + 0.05, y + 0.5, z + 0.016, "iron")
    fl = m.bone("flicker_1", pivot=(x, y + 0.18, z))
    m.box(fl, "glow_lanterne", x - 0.085, y + 0.05, z - 0.085, x + 0.085, y + 0.32, z + 0.085, "glow_lantern")
    m.fx("fx_flame_1", (x, y + 0.45, z))


def build():
    m = ja.Model(NAME)
    r = m.root
    rng = random.Random(2)
    # --- poteaux, socles de pierre, ligatures, corde faitiere
    for i, x in enumerate((XL, XR)):
        m.beam(r, "poteau_%d" % i, x - 0.085, 0.0, ZP - 0.085, x + 0.085, TOP, ZP + 0.085, kind="bark")
        m.box(r, "socle_%d" % i, x - 0.14, 0.0, ZP - 0.14, x + 0.14, 0.14, ZP + 0.14, "block")
        ja.lashing(m, m.detail, "ligature_%d" % i, (x, TOP - 0.22, ZP), 0.17, h=0.18)
    # --- toile : pan avant (ondule), toit incline vers l'arriere, pans lateraux
    wv = m.bone("wave_0", pivot=((XL + XR) / 2, TOP - 0.18, ZP + 0.13))
    m.plane_xy(wv, "toile_avant", XL - 0.02, 1.45, XR + 0.02, TOP - 0.12, ZP + 0.13, "cut_canvas_swag")
    zb = -1.72
    L = math.hypot(TOP - 0.2, ZP - zb)
    Rt = ja.basis((1, 0, 0), (0, TOP - 0.2, ZP - zb))
    for k, (mat, off) in enumerate((("cut_tent_out", -0.025), ("cut_tent_in", 0.025))):
        c = np.array(((XL + XR) / 2, (TOP - 0.2) / 2 + 0.03, (ZP + zb) / 2)) + Rt[:, 2] * off
        m.sprite(r, "toile_toit_%d" % k, tuple(c), XR - XL + 0.1, L, Rt, mat, flip=True)
    with m.prop("caisse_tente"):
        ja.crate(m, r, "caisse_tente", (0.25, 0.0, -1.3), (0.8, 0.45, -0.85), brace=None)
    for i, (x, xg, nm) in enumerate(((XL, XL - 0.72, "g"), (XR, XR + 0.5, "d"))):
        bn = m.bone("wavez_%d" % (i + 1), pivot=(x, TOP - 0.2, (ZP + zb) / 2))
        L2 = math.hypot(TOP - 0.25, xg - x)
        m.sprite(bn, "toile_pan_%s" % nm, ((x + xg) / 2, (TOP - 0.2) / 2, (ZP + zb) / 2 + 0.05), ZP - zb + 0.15, L2,
                 ja.basis((0, 0, 1), (x - xg, TOP - 0.25, 0)), "cut_canvas_c", flip=bool(i))
    # --- feu eteint au centre devant
    campfire(m, r, 0.22, 0.62, rng)
    # --- a gauche : lances / fleches appuyees, barre transversale, grande fougere, petite caisse, dalles
    for i, (x, zz, lean, h) in enumerate(((-1.25, -0.1, -6, 2.0), (-0.98, -0.2, -27, 2.1))):
        fr = m.frame((x, 0.04, zz), ja.rot(z=-lean, x=-6))
        m._prop = "lance_%d" % i
        m.box(r, "lance_%d" % i, x - 0.03, 0.04, zz - 0.03, x + 0.03, h, zz + 0.03, "beam_v", frame=fr)
        m.box(r, "lance_pointe_%d" % i, x - 0.045, h, zz - 0.015, x + 0.045, h + 0.14, zz + 0.015, "bone", frame=fr)
        for k, a in enumerate((20, 110)):
            m.sprite(r, "plume_%d_%d" % (i, k), (x, h - 0.1, zz), 0.16, 0.24,
                     ja.basis((math.cos(math.radians(a)), 0, -math.sin(math.radians(a))), (0, 1, 0)), "cut_fletch",
                     frame=fr, flip=bool(k))
        m._prop = None
    ja.fern(m, r, "fougere_g", (-2.0, 0.0, -0.3), n=8, L=1.25, W=0.5, rng=rng, elev=(55, 80))
    ja.crate(m, r, "caisse_g", (-1.55, 0.0, 0.55), (-0.82, 0.5, 1.15), brace=None)
    for i, (x, z, w, d) in enumerate(((-1.85, 1.25, 0.32, 0.22), (-2.15, 0.7, 0.24, 0.2), (-0.62, 1.32, 0.28, 0.2))):
        with m.prop("dalle_%d" % i):
            m.box(r, "dalle_%d" % i, x - w / 2, 0.0, z - d / 2, x + w / 2, 0.06 + 0.02 * i, z + d / 2, "block")
    # --- a droite : caisses empilees cerclees de fer, bougies, herbes
    ja.crate(m, r, "caisse_d", (1.25, 0.0, -0.35), (2.22, 0.66, 0.42), brace=None, bands=False)
    for i, y in enumerate((0.12, 0.48)):
        m.box(r, "cercle_d_%d" % i, 1.25 + 1.5 * P, y, 0.42 - P * 0.5, 2.22 - 1.5 * P, y + 0.06, 0.42 + P, "iron")
    ja.crate(m, r, "coffre_d", (1.6, 0.66, -0.25), (2.18, 1.2, 0.27), brace=None)
    m.box(r, "coffre_cercle", 1.6 + 2 * P, 0.94, 0.27 - P * 0.5, 2.18 - 2 * P, 1.0, 0.27 + P, "iron")
    m.box(r, "coffre_fermoir", 1.84, 0.86, 0.27, 1.94, 1.02, 0.31, "iron")
    lantern(m, r)
    candles(m, r)
    for i, (x, z) in enumerate(((2.05, 0.95), (2.25, 0.6), (0.95, 1.25), (-0.3, 1.25), (-2.1, 0.6))):
        ja.grass(m, r, "herbe_%d" % i, (x, 0, z), h=0.26 + 0.07 * (i % 3), w=0.4, rng=rng)
    ja.fern(m, r, "fougere_d", (2.1, 0.0, -0.75), n=5, L=0.9, W=0.36, rng=rng)
    # --- sol : terre battue irreguliere, herbe, cailloux
    ja.patch(m, r, "sol_terre", (0.2, 0.25), 3.2, 2.3, y=0.02, mat="cut_patch_dirt")
    ja.patch(m, r, "sol_herbe_g", (-1.6, 0.7), 1.3, 1.1, y=0.045)
    ja.patch(m, r, "sol_herbe_d", (1.9, 0.75), 1.1, 0.9, y=0.06, flip=True)
    for i, (x, z) in enumerate(((0.95, 1.18), (-0.45, 1.12), (0.55, 1.3))):
        ja.rock(m, r, "caillou_%d" % i, (x, z), (0.14, 0.07, 0.12), rng)
    m.fx("fx_leaf_0", (-2.0, 1.2, -0.3))
    for x in (XL, XR):
        m.collide((x - 0.14, 0.0, ZP - 0.14, x + 0.14, TOP, ZP + 0.14))
    m.collide((1.25, 0.0, -0.35, 2.22, 0.66, 0.42))
    m.collide((1.6, 0.66, -0.25, 2.18, 1.2, 0.27))
    m.collide((-1.55, 0.0, 0.55, -0.82, 0.5, 1.15))
    return m


def main():
    return ja.finish(build(), light=9, required=REQUIRED, sources=SOURCES, yaw=-12, pitch=24)


if __name__ == "__main__":
    main()
