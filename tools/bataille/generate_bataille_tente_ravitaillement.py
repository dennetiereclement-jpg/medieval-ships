"""bataille_tente_ravitaillement_<etat> (1.41.0, groupe O, 13 variantes) : tente de ravitaillement fonctionnelle.

Silhouette : grand magasin a deux versants (faitage le long de x, 8 x 5.4 blocs, faitage a 4.5, avant-toits a 3.0),
OUVERT sur toute la facade (trois poteaux : deux entrees de 3.7 blocs, rideaux retrousses a embrasses dorees,
lambrequin festonne), pignon droit ferme, et un APPENTIS a gauche (3 x 4.8 blocs, toit en pente de 3.0 a 2.7) qui
abrite tonneaux, sacs et pieces de rechange. Toile creme a les cousus, sangle de renfort au faitage, bande de la
couleur et galon dore pres de l'ourlet ; haubans de corde jusqu'a des piquets ; fanions et etendard a blason (wave_),
deux lanternes suspendues au faitage + une sous l'appentis (sway_ + glow, light 12).
Dedans : STOCK DE BOULETS (bac de madriers, pyramide 3 x 3 + 2 x 2 + 1, un os stock_boulet_<n> par boulet, du sommet
vers la base) a gauche, STOCK DE GRANDES FLECHES (chevalet a deux etages, un os stock_fleche_<n> par fleche, du haut
vers le bas) a droite, etageres du fond (sacs, caisses, cordes, cruches), bureau de l'intendant (registre, tableau des
stocks ; PNJ « intendant » derriere), caisses de provisions, tonneaux, roue et madriers de rechange.
Etats : intacte ; endommagee (toile trouee, poteau du fond casse et versant affaisse, etagere renversee, caisses
eparpillees, stocks entames) ; detruite (tente effondree : poteaux brises, faitage tombe, toile affalee sur le
materiel, debris ; quelques munitions encore prenables). Meme emprise (x -7.6..4.9, z -3.9..4.1 avec les haubans).
Collisions : poteaux, etageres, bureau, bacs, chevalet, caisses, tonneaux (jamais l'entree ni les allees).
    python3 tools/bataille/generate_bataille_tente_ravitaillement.py [intacte|endommagee|detruite]
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_o as bo  # noqa: E402

P = bo.P
TYPE = "ravitaillement"
XW = 4.0                   # demi-largeur du corps
ZF, ZB = 2.6, -2.8         # facade / fond
ZR = (ZF + ZB) / 2         # faitage
YR, YE = 4.5, 3.0          # faitage / avant-toits
XL = -7.0                  # bord exterieur de l'appentis
YL = 2.7                   # avant-toit de l'appentis
OV = 0.28                  # debord du toit
SAG = 0.14
BIN = (-3.65, -1.25, -1.95, 0.45)       # bac a boulets x0, z0, x1, z1
RB = 0.235                              # rayon des boulets
RACK = (2.3, -1.25, 3.7, 0.95)          # chevalet a fleches x0, z0, x1, z1
DESK = (-0.7, -1.65, 0.7, -1.05)


def canvas(m, bone, name, c, w, h, R, mat, inner=None, sub=None, off=0.03):
    """Pan de toile : plan exterieur (mat) et doublure (inner) posee off plus a l'interieur (colonne 2 de R =
    normale vers l'exterieur)."""
    m.sprite(bone, name, tuple(c), w, h, R, mat, sub=sub)
    if inner:
        N = R[:, 2]
        m.sprite(bone, name + "_dessous", tuple(np.array(c) - N * off), w, h, R, inner, sub=sub)


def roof_slope(m, bone, name, side, mats, sag=SAG, x0=-XW - OV, x1=XW + OV, eave_y=YE, n=3):
    """Versant affaisse (3 pans) de l'avant-toit (side +1 : facade, -1 : fond) au faitage."""
    ze = ZF + OV * 0.9 if side > 0 else ZB - OV * 0.9
    ye = eave_y - OV * 0.5
    pts = bo.sag_points((0.0, ye, ze), (0.0, YR + 0.08, ZR), sag, n)
    out = []
    for i in range(n):
        p0, p1 = pts[i], pts[i + 1]
        up = p1 - p0
        R = bo.basis((1.0 * side, 0, 0), up)
        cc = (p0 + p1) / 2
        cc[0] = (x0 + x1) / 2
        L = float(np.linalg.norm(up)) + 0.05
        v0, v1 = (n - 1 - i) / n, (n - i) / n
        canvas(m, bone, "%s_%d" % (name, i), cc, x1 - x0, L, R, mats[0], mats[1], sub=(0, v0, 1, v1))
        out.append((p0, p1))
    return pts


def guy(m, bone, name, top, stake_xz, rng, yaw=0.0):
    """Hauban de corde du haut d'un poteau a un piquet enfonce au sol."""
    bo.rope_line(m, m.detail, name, top, (stake_xz[0], 0.2, stake_xz[1]), th=1.4 * P, sag=0.04)
    bo.stake(m, m.detail, name + "_piquet", stake_xz[0], stake_xz[1], yaw=yaw)


def ball_stock(m, r, state, rng):
    """Bac de madriers et pyramide de boulets ; un os par boulet (ordre de disparition : du sommet vers la base).
    Rend la liste des os et la boite d'interaction."""
    x0, z0, x1, z1 = BIN
    h = 0.34
    t = 0.09
    # madriers du bac (planches debout), coins de fer
    m.beam(r, "bac_fond", x0, 0.0, z0, x1, 0.06, z1, kind="planks")
    for k, (a, b, c, d) in enumerate(((x0, z0, x1, z0 + t), (x0, z1 - t, x1, z1), (x0, z0 + t, x0 + t, z1 - t),
                                      (x1 - t, z0 + t, x1, z1 - t))):
        if state == "detruite" and k == 1:
            continue
        m.beam(r, "bac_madrier_%d" % k, a, 0.0, b, c, h, d, kind="planks")
    for k, (xa, za) in enumerate(((x0, z0), (x1, z0), (x0, z1), (x1, z1))):
        m.box(m.detail, "bac_coin_%d" % k, xa - 0.035, 0.12, za - 0.035, xa + 0.035, h + 0.03, za + 0.035, "iron_s")
    bones = []
    cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
    pos = []
    dd = 2 * RB - 0.03
    layers = ((3, 0.06 + RB), (2, 0.06 + RB + dd * 0.72), (1, 0.06 + RB + dd * 1.44))
    if state == "endommagee":
        layers = layers[:2]
    elif state == "detruite":
        layers = layers[:1]
    for n, y in layers:
        for i in range(n):
            for j in range(n):
                if state == "detruite" and (i, j) in ((2, 2), (0, 2), (2, 1), (1, 2)):
                    continue
                pos.append((cx + (i - (n - 1) / 2) * dd, y, cz + (j - (n - 1) / 2) * dd))
    pos.sort(key=lambda p: (-p[1], p[2], p[0]))          # sommet d'abord, puis l'arriere
    for k, p in enumerate(pos):
        b = m.bone("stock_boulet_%d" % k, r, pivot=p)
        bo.ball(m, b, "boulet_%d" % k, (p[0], p[1] + (k % 3) / 48.0, p[2]), RB)
        bones.append("stock_boulet_%d" % k)
    top = max(p[1] for p in pos) + RB + 0.05
    m.collide((x0, 0.0, z0, x1, h, z1))
    return bones, (x0 - 0.05, 0.0, z0 - 0.05, x1 + 0.05, top, z1 + 0.05)


def arrow_stock(m, r, state, rng):
    """Chevalet a deux etages (fleches couchees le long de z, pointes vers l'avant) ; un os par fleche (ordre de
    disparition : etage du haut d'abord, de l'allee vers le mur)."""
    x0, z0, x1, z1 = RACK
    tops = (0.55, 1.15)
    for k, z in enumerate((z0 + 0.25, z1 - 0.35)):
        if state == "detruite" and k == 1:
            continue
        for s_, x in enumerate((x0, x1 - 0.1)):
            m.beam(r, "chevalet_%d_pied_%d" % (k, s_), x, 0.0, z - 0.05, x + 0.1, 1.2, z + 0.05)
        for j, y in enumerate(tops):
            m.beam(r, "chevalet_%d_barre_%d" % (k, j), x0 + 0.1, y - 0.09, z - 0.06, x1 - 0.1, y, z + 0.06)
        m.beam(r, "chevalet_%d_patin" % k, x0 - 0.05, 0.0, z - 0.1, x1 + 0.05, 0.08, z + 0.1)
        m.box(r, "chevalet_%d_flasque" % k, x0 + 0.1, 0.08, z - 0.04, x1 - 0.1, tops[1] - 0.09, z + 0.04,
              {"all": "planks_v", "+y": "end"})
    if state != "detruite":
        m.box(r, "chevalet_fond", x1 - 0.1, 0.0, z0 + 0.15, x1 - 0.02, tops[1] + 0.05, z1 - 0.25,
              {"all": "planks_v", "+y": "end"})
    bones = []
    spots = []
    nper = 3
    rows = ((1, tops[1]), (0, tops[0]))
    if state == "endommagee":
        rows = ((0, tops[0]),)
    elif state == "detruite":
        rows = ()
    for j, y in rows:
        for i in range(nper):
            x = x0 + 0.3 + i * (x1 - x0 - 0.6) / (nper - 1) + 0.06 * j
            spots.append((x, y + 0.0175, j, i))
    spots.sort(key=lambda s_: (-s_[1], s_[0]))
    for k, (x, y, j, i) in enumerate(spots):
        b = m.bone("stock_fleche_%d" % k, r, pivot=(x, y, (z0 + z1) / 2))
        bo.bolt(m, b, "fleche_%d" % k, (x, y, z0 - 0.15), (x, y, z1 + 0.35), roll=9.0 * k)
        bones.append("stock_fleche_%d" % k)
    if state == "detruite":                         # trois fleches tombees au sol, encore prenables
        for k, (a, b_) in enumerate((((2.0, 0.11, -0.9), (3.4, 0.11, 1.0)), ((2.5, 0.11, -1.3), (3.9, 0.11, 0.4)),
                                     ((1.7, 0.11, 0.1), (3.3, 0.11, 1.5)))):
            bb = m.bone("stock_fleche_%d" % k, r, pivot=tuple((np.array(a) + np.array(b_)) / 2))
            bo.bolt(m, bb, "fleche_%d" % k, a, b_, roll=20.0 * k)
            bones.append("stock_fleche_%d" % k)
    if state != "detruite":
        m.collide((x0 - 0.05, 0.0, z0 + 0.1, x1 + 0.05, 1.2, z1 - 0.2))
    return bones, (x0 - 0.1, 0.0, z0 - 0.25, x1 + 0.1, 1.3 if state != "detruite" else 0.4, z1 + 0.45)


def shelf_goods(m, r, name, x0, x1, z, levels, rng, spill=False):
    """Marchandises sur une etagere : sacs, caisses, cordes, cruches (par niveau)."""
    for k, yl in enumerate(levels):
        y = yl + 0.12
        x = x0 + 0.15
        j = 0
        while x < x1 - 0.35:
            kind = (k + j) % 3
            if kind == 0:
                bo.sack(m, r, "%s_sac_%d_%d" % (name, k, j), (x + 0.2, y, z), w=0.36, h=0.48, d=0.3, yaw=rng.uniform(-4, 4))
                x += 0.52
            elif kind == 1:
                bo.box_crate(m, r, "%s_caisse_%d_%d" % (name, k, j), (x, y, z - 0.2), (x + 0.42, y + 0.36, z + 0.18))
                x += 0.56
            else:
                bo.rope_coil(m, r, "%s_corde_%d_%d" % (name, k, j), (x + 0.2, y, z), r=0.17, h=0.1)
                x += 0.5
            j += 1


def build(state):
    m = bo.Model("bataille_tente_%s_%s" % (TYPE, state))
    r = m.root
    rng = random.Random(141 + len(state))
    t_ = "t" if state != "intacte" else ""
    RT = ("cut_rt_%sout" % t_, "cut_rt_%sin" % t_)
    RW = ("cut_rw_%sout" % t_, "cut_rw_%sin" % t_)
    RP = ("cut_rp_%sout" % t_, "cut_rp_%sin" % t_)
    toit = m.bone("toit", r)
    stocks = []
    npc = []
    probes = []
    if state != "detruite":
        # ---------------------------------------------------------- poteaux, faitage, entraits
        for x in (-XW, 0.0, XW):
            broken = state == "endommagee" and x == XW
            bo.post(m, r, "poteau_av_%d" % (x > 0 if x else 2), x, ZF, YE + 0.05, w=0.24, cap_y=YE - 0.22,
                    finial="knob" if x else "fleuron")
            if broken:
                bo.post(m, r, "poteau_ar_2", x, ZB, 1.55, w=0.22, finial=None)
                bo.pole(m, r, "poteau_ar_2_haut", (x + 0.35, 0.12, ZB - 0.25), (x + 0.9, 0.12, ZB - 1.55), w=0.2,
                        broken=True)
            else:
                bo.post(m, r, "poteau_ar_%d" % (x > 0 if x else 2), x, ZB, YE + 0.05, w=0.22, cap_y=YE - 0.22,
                        finial="knob")
        for x in (-XW, XW):
            bo.post(m, r, "poteau_faite_%d" % (x > 0), x, ZR, YR + 0.05, w=0.24, finial="fleuron")
        bo.rod(m, r, "faitiere", (-XW - 0.15, YR - 0.05, ZR), (XW + 0.15, YR - 0.05, ZR), w=0.16, mat="beam_h")
        for x in (-XW,) + (() if state == "endommagee" else (XW,)):
            m.beam(r, "entrait_%d" % int(x), x - 0.07, YE - 0.2, ZB - 0.03, x + 0.07, YE - 0.065, ZF + 0.03)
        m.beam(r, "sabliere_av", -XW + 0.12, YE - 0.16, ZF - 0.06, XW - 0.12, YE - 0.04, ZF + 0.06)
        m.beam(r, "sabliere_ar", -XW + 0.12, YE - 0.16, ZB - 0.06, (XW if state != "endommagee" else 1.0) - 0.12,
               YE - 0.04, ZB + 0.06)
        for x in (-XW, 0.0, XW):
            m.collide((x - 0.16, 0.0, ZF - 0.16, x + 0.16, YE, ZF + 0.16))
        m.collide((-XW - 0.15, 0.0, ZB - 0.15, -XW + 0.15, YE, ZB + 0.15))
        m.collide((-0.15, 0.0, ZB - 0.15, 0.15, YE, ZB + 0.15))
        m.collide((XW - 0.15, 0.0, ZB - 0.15, XW + 0.15, YE if state == "intacte" else 1.55, ZB + 0.15))
        for x in (-XW, XW):
            m.collide((x - 0.16, 0.0, ZR - 0.16, x + 0.16, YR, ZR + 0.16))
        # ---------------------------------------------------------- toile : versants, fond, pignons
        roof_slope(m, toit, "versant_av", 1, RT)
        if state == "endommagee":
            roof_slope(m, toit, "versant_ar_g", -1, RT, x0=0.0, x1=-XW - OV)
            roof_slope(m, toit, "versant_ar_d", -1, RT, sag=0.42, x0=XW + OV, x1=0.0, eave_y=2.35)
        else:
            roof_slope(m, toit, "versant_ar", -1, RT, x0=XW + OV, x1=-XW - OV)
        R = bo.basis((-1, 0, 0), (0, 1, 0))
        canvas(m, r, "paroi_fond", (0.0, YE / 2, ZB - 0.02), 2 * XW, YE - 0.02, R, RW[0], RW[1], off=0.03)
        R = bo.basis((0, 0, -1), (0, 1, 0))
        canvas(m, r, "paroi_droite", (XW + 0.03, YE / 2, ZR), ZF - ZB, YE - 0.02, R, RW[0], RW[1], off=0.03)
        for sx in (-1, 1):
            R = bo.basis((0, 0, -sx), (0, 1, 0))
            canvas(m, toit, "pignon_%d" % (sx > 0), (sx * (XW + 0.04), (YE + YR) / 2, ZR), ZF - ZB + 0.3, YR - YE,
                   R, RP[0], RP[1], off=0.03)
        # sangles de renfort : faitage, avant-toit
        # lambrequin festonne de la facade (alterne), rideaux retrousses aux poteaux
        bo.valance(m, toit, "lambrequin", (-XW - OV, YE - OV * 0.5, ZF + OV + 0.02), (XW + OV, YE - OV * 0.5, ZF + OV + 0.02),
                   8, 0.25, "cut_val_a", lens=[0.25, 0.22, 0.25, 0.16 if state == "endommagee" else 0.25, 0.25, 0.21,
                                                0.25, 0.24])
        cur = (((-XW + 0.12, ZF - 0.02), 1), ((-0.12, ZF - 0.02), -1), ((0.12, ZF - 0.02), 1), ((XW - 0.12, ZF - 0.02), -1))
        for k, ((x, z), sd) in enumerate(cur):
            if state == "endommagee" and k == 3:
                continue
            w = 0.62
            m.plane_xy(r, "rideau_%d" % k, x if sd > 0 else x - w, 0.06, x + w if sd > 0 else x, YE - 0.18, z + 0.03 * (k % 2),
                       "cut_curtain", flip=sd < 0)
        # appentis (gauche) : poteaux, toit en pente, paroi exterieure et fond
        zl0, zl1 = ZB, ZF - 0.6
        for k, z in enumerate((zl0 + 0.12, (zl0 + zl1) / 2, zl1 - 0.12)):
            bo.post(m, r, "poteau_appentis_%d" % k, XL, z, YL - 0.05, w=0.2, finial=None)
            m.collide((XL - 0.13, 0.0, z - 0.13, XL + 0.13, YL, z + 0.13))
        m.beam(r, "appentis_sabliere", XL - 0.08, YL - 0.23, zl0 - 0.08, XL + 0.08, YL - 0.04, zl1 + 0.04)
        for k, z in enumerate((zl0 + 0.12, zl1 - 0.12)):
            bo.rod(m, r, "appentis_chevron_%d" % k, (XL, YL - 0.1, z), (-XW, YE - 0.1, z), w=0.12, mat="beam_h")
        up = np.array([XW + XL, 0, 0])
        a = np.array([XL - 0.25, YL - 0.08, 0.0])
        b = np.array([-XW, YE + 0.02, 0.0])
        R = bo.basis((0, 0, 1), b - a)
        if R[0, 2] > 0:
            R = bo.basis((0, 0, -1), b - a)
        canvas(m, toit, "appentis_toit", ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (zl0 + zl1) / 2 - 0.05),
               zl1 - zl0 + 0.4, float(np.linalg.norm(b - a)), R, RT[0], RT[1], sub=(0.0, 0.25, 0.7, 1.0))
        R = bo.basis((0, 0, 1), (0, 1, 0))
        canvas(m, r, "appentis_paroi", (XL - 0.04, (YL - 0.1) / 2, (zl0 + zl1) / 2), zl1 - zl0, YL - 0.12, R,
               RW[0], RW[1], sub=(0.2, 0.0, 0.85, 1.0), off=0.03)
        R = bo.basis((-1, 0, 0), (0, 1, 0))
        canvas(m, r, "appentis_fond", ((XL - XW) / 2, (YL - 0.1) / 2, ZB - 0.02), -XW - XL - 0.05, YL - 0.12, R,
               RW[0], RW[1], sub=(0.0, 0.0, 0.4, 1.0), off=0.03)
        bo.valance(m, toit, "lambrequin_appentis", (XL - 0.25, YL - 0.08, zl1 + 0.2), (-XW - 0.3, YE - 0.02, zl1 + 0.2), 3,
                   0.2, "cut_val_b")
        # haubans et piquets
        for k, (top, st) in enumerate((((-XW, YE, ZF), (-XW - 0.6, ZF + 1.3)), ((XW, YE, ZF), (XW + 0.6, ZF + 1.3)),
                                       ((XW, YE, ZB), (XW + 0.6, ZB - 1.0)), ((XW, YR, ZR), (XW + 0.9, ZR + 0.2)),
                                       ((XL, YL, ZF - 0.72), (XL - 0.55, ZF + 0.5)), ((XL, YL, ZB + 0.12), (XL - 0.55, ZB - 0.9)))):
            if state == "endommagee" and k == 2:
                continue
            guy(m, r, "hauban_%d" % k, top, st, rng, yaw=15 * k)
        # fanions (wave_) aux bouts du faitage, etendard a blason au poteau central
        bo.pennant(m, "fanion_g", (-XW + 0.1, YR + 0.42, ZR), 0, length=0.9, h=0.36)
        bo.pennant(m, "fanion_d", (XW + 0.1, YR + 0.42, ZR), 2, length=0.9, h=0.36)
        m.beam(r, "potence_etendard", -0.05, 2.62, ZF + 0.1, 0.05, 2.7, ZF + 0.62)
        w4 = m.bone("wave_4", r, pivot=(0.0, 2.6, ZF + 0.5))
        m.plane_xy(w4, "etendard", -0.34, 1.5, 0.34, 2.6, ZF + 0.5, "cut_etendard")
        # lanternes
        bo.lantern(m, r, "lanterne_g", (-2.0, YR - 0.05, ZR), 0, scale=1.15, hang=True, chain=0.5)
        if state == "intacte":
            bo.lantern(m, r, "lanterne_d", (2.0, YR - 0.05, ZR), 1, scale=1.15, hang=True, chain=0.5)
        else:
            bo.lantern(m, r, "lanterne_d", (1.2, 0.0, 1.3), 1, scale=1.0)
        bo.lantern(m, r, "lanterne_appentis", (-5.9, YL - 0.12, -1.2), 2, scale=1.0, hang=True, chain=0.25)
    # ---------------------------------------------------------- stocks
    bb, box = ball_stock(m, r, state, rng)
    stocks.append({"ammo": "boulet", "box": box, "bones": bb})
    fb, box = arrow_stock(m, r, state, rng)
    stocks.append({"ammo": "fleche", "box": box, "bones": fb})
    # ---------------------------------------------------------- mobilier
    if state != "detruite":
        # etageres du fond
        for k, (x0, x1) in enumerate(((-3.62, -1.8), (1.8, 3.75))):
            if state == "endommagee" and k == 1:
                fr = bo.Frame((2.75, 0.0, -1.0), bo.rot(x=84.0))
                bo.box_crate(m, r, "etagere_renversee_caisse", (2.3, 0.0, -0.9), (2.8, 0.4, -0.45), yaw=25)
                m.beam(r, "etagere_renversee_m0", 1.85, 0.0, -2.5, 1.95, 0.1, -0.55)
                m.beam(r, "etagere_renversee_m1", 3.6, 0.0, -2.5, 3.7, 0.1, -0.55)
                for j, z in enumerate((-2.4, -1.75, -1.05)):
                    m.box(r, "etagere_renversee_planche_%d" % j, 1.95, 0.1, z, 3.6, 0.16, z + 0.45,
                          {"all": "planks", "+x": "end", "-x": "end"})
                bo.sack(m, r, "sac_tombe_0", (2.2, 0.16, -1.6), lying=True, yaw=30)
                bo.sack(m, r, "sac_tombe_1", (3.2, 0.16, -2.2), lying=True, yaw=-60)
                bo.rope_coil(m, r, "corde_tombee", (2.9, 0.16, -1.2), r=0.17, h=0.1)
                m.collide((1.85, 0.0, -2.5, 3.7, 0.3, -0.55))
                del fr
                continue
            bo.shelf(m, r, "etagere_%d" % k, x0, x1, ZB + 0.1, ZB + 0.68)
            shelf_goods(m, m.detail, "etagere_%d" % k, x0 + 0.08, x1 - 0.08, ZB + 0.39, (0.05, 0.75, 1.45), rng)
            m.collide((x0, 0.0, ZB + 0.1, x1, 1.95, ZB + 0.68))
        # bureau de l'intendant, registre, encrier, tableau des stocks, tabouret
        bo.table(m, r, "bureau", (DESK[0], DESK[1]), (DESK[2], DESK[3]), h=0.82, stretcher=False, apron=False)
        m.box(m.detail, "registre", -0.32, 0.82, -1.45, 0.08, 0.88, -1.18, {"all": "leather", "+y": "paper"}, rot=bo.rot(y=8))
        m.box(m.detail, "encrier", 0.3, 0.82, -1.42, 0.38, 0.92, -1.34, "iron_s")
        m.box(m.detail, "plume", 0.33, 0.9, -1.39, 0.35, 1.08, -1.37, "linen")
        m.plane_xy(r, "tableau_stocks", -0.6, 1.25, 0.6, 2.15, ZB + 0.05, "tableau")
        bo.stool(m, m.detail, "tabouret", (0.0, -2.25), h=0.52)
        m.collide((DESK[0], 0.0, DESK[1], DESK[2], 0.82, DESK[3]))
        npc.append({"pos": (0.0, 0.0, -2.2), "yaw": 0.0, "role": "intendant"})
        # caisses de provisions (coins avant), tonneaux
        bo.crate(m, r, "caisse_av_g0", (-3.85, 0.0, 1.35), (-3.0, 0.7, 2.25), bands=True)
        bo.box_crate(m, r, "caisse_av_g1", (-3.75, 0.7, 1.45), (-3.15, 1.15, 2.05), yaw=8)
        bo.sack(m, r, "sac_av_g", (-2.75, 0.0, 2.0), yaw=20)
        bo.crate(m, r, "caisse_av_d0", (3.0, 0.0, 1.35), (3.85, 0.66, 2.2))
        bo.tonneau(m, r, "tonneau_av_d", (3.4, 0.66, 1.78), r=0.26, h=0.6)
        m.collide((-3.85, 0.0, 1.35, -3.0, 1.15, 2.25))
        m.collide((3.0, 0.0, 1.35, 3.85, 1.26, 2.2))
        # appentis : tonneaux debout et couches, pile de sacs, roue et madriers de rechange
        for k, (x, z) in enumerate(((-6.6, -2.3), (-6.6, -1.62), (-6.0, -2.35))):
            if state == "endommagee" and k == 1:
                fr = bo.Frame((-5.75, 0.345, 0.2), bo.rot(z=90.0, y=30.0))
                with m.prop("tonneau_couche"):
                    for i, (hx, hz) in enumerate(((0.3, 0.15), (0.15, 0.3), (0.25, 0.25))):
                        m.box(r, "tonneau_couche_%d" % i, -5.75 - hx, 0.345 - 0.41, 0.2 - hz, -5.75 + hx, 0.345 + 0.41,
                              0.2 + hz, {"all": "barrel_side", "+y": "barrel_top", "-y": "barrel_top"}, frame=fr)
                m.collide((-6.2, 0.0, -0.25, -5.3, 0.6, 0.65))
                continue
            bo.tonneau(m, r, "tonneau_appentis_%d" % k, (x, 0.0, z), r=0.3, h=0.82)
            m.collide((x - 0.3, 0.0, z - 0.3, x + 0.3, 0.82, z + 0.3))
        for k, (x, y, z, ly) in enumerate(((-6.55, 0.0, -0.6, True), (-6.55, 0.0, 0.0, True), (-6.5, 0.34, -0.3, True),
                                           (-6.0, 0.0, 0.7, False), (-6.6, 0.0, 1.0, False))):
            bo.sack(m, r, "sac_appentis_%d" % k, (x, y, z), lying=ly, yaw=90 + 15 * k)
        m.collide((-6.85, 0.0, -0.9, -6.25, 0.68, 0.3))
        m.collide((-6.85, 0.0, 0.5, -5.75, 0.5, 1.25))
        bo.box_crate(m, r, "caisse_appentis", (-6.95, 0.0, -1.35), (-6.35, 0.55, -0.95))
        for k in range(3):
            m.beam(r, "madrier_%d" % k, -6.85 + k * 0.02, 0.04 + k * 0.12, 1.45 + k * 0.03, -4.9 - k * 0.15,
                   0.15 + k * 0.12, 1.65 + k * 0.03)
        m.collide((-6.85, 0.0, 1.4, -4.85, 0.4, 1.72))
        probes = [("entree_g", (-1.9, 3.4)), ("entree_d", (1.9, 3.4)), ("allee", (0.0, 0.4)),
                  ("devant_boulets", (-1.3, -0.4)), ("devant_fleches", (1.5, -0.2)), ("tour_bureau_g", (-1.25, -1.35)),
                  ("tour_bureau_d", (1.25, -1.35)), ("intendant", (0.0, -2.2)), ("appentis", (-4.8, 0.6)),
                  ("fond_appentis", (-5.0, -2.0))]
    else:
        # ---------------------------------------------------------- tente effondree
        for k, (x, z, h) in enumerate(((-XW, ZF, 1.3), (0.0, ZF, 2.1), (XW, ZF, 0.7), (-XW, ZB, 0.9), (XW, ZB, 1.6),
                                       (XL, ZB + 0.12, 1.1))):
            bo.post(m, r, "souche_%d" % k, x, z, h, w=0.22, finial=None)
            m.collide((x - 0.15, 0.0, z - 0.15, x + 0.15, h, z + 0.15))
        bo.pole(m, r, "poteau_tombe_0", (-XW + 0.2, 0.12, ZF - 0.3), (-XW + 1.6, 0.12, ZF - 1.9), w=0.2, broken=True)
        bo.pole(m, r, "poteau_tombe_1", (XW - 0.3, 0.12, ZF - 0.2), (XW - 1.7, 0.12, ZF + 0.9), w=0.2, broken=True)
        bo.pole(m, r, "faitiere_tombee", (XW, 1.6, ZB + 0.2), (-XW - 0.6, 0.12, ZR + 0.4), w=0.16)
        bo.pole(m, r, "poteau_appentis_tombe", (XL + 0.1, 0.12, ZF - 0.7), (XL + 1.2, 0.12, ZF - 2.4), w=0.18, broken=True)
        # toile affalee : grands pans bas, troues, poses sur le materiel
        drapes = (((-1.9, 0.62, -1.9), 4.4, 2.4, (1, 0, 0.05), (0, 0.5, 1.0), RT, (0, 0, 1, 0.6)),
                  ((1.6, 0.85, -1.6), 4.0, 2.2, (1, -0.1, 0), (0, 0.6, 1.0), RT, (0, 0.3, 1, 1)),
                  ((-0.6, 0.35, 1.0), 3.6, 1.8, (1, 0.08, 0), (0, 1.0, 0.25), RT, (0.2, 0.0, 0.9, 0.7)),
                  ((-5.6, 0.75, -1.1), 2.2, 3.2, (0.2, 0.25, -1), (1.0, 0.4, 0), RW, (0, 0, 0.8, 1)),
                  ((XW + 0.15, 0.55, -0.4), 4.2, 1.1, (0, 0, -1), (0.4, 1.0, 0), RW, (0.1, 0.0, 1, 1)))
        for k, (c, w, h, u, v, mats, sub) in enumerate(drapes):
            R = bo.basis(u, v)
            canvas(m, toit, "toile_affalee_%d" % k, c, w, h, R, mats[0], mats[1], sub=sub)
        # caisses brisees, tonneaux renverses, sacs, planches, roue
        bo.crate(m, r, "caisse_brisee", (-3.8, 0.0, 1.3), (-3.0, 0.62, 2.15), brace=None, lid=False)
        bo.box_crate(m, r, "caisse_eparse_0", (-2.6, 0.0, 2.4), (-2.1, 0.42, 2.9), yaw=35)
        bo.box_crate(m, r, "caisse_eparse_1", (2.9, 0.0, 1.6), (3.5, 0.5, 2.2), yaw=-20)
        for k, (x, z, a) in enumerate(((-6.0, -1.8, 20), (-5.3, 0.4, 70), (3.4, -2.1, 10))):
            fr = bo.Frame((x, 0.345, z), bo.rot(z=90.0, y=a))
            with m.prop("tonneau_renverse_%d" % k):
                for i, (hx, hz) in enumerate(((0.3, 0.15), (0.15, 0.3), (0.25, 0.25))):
                    m.box(r, "tonneau_renverse_%d_%d" % (k, i), x - hx, 0.345 - 0.41, z - hz, x + hx, 0.345 + 0.41, z + hz,
                          {"all": "barrel_side", "+y": "barrel_top", "-y": "barrel_top"}, frame=fr)
            m.collide((x - 0.45, 0.0, z - 0.45, x + 0.45, 0.6, z + 0.45))
        for k, (x, z, a) in enumerate(((-6.5, 0.6, 10), (-6.2, 1.2, 80), (0.6, 2.3, 40), (-1.0, -2.3, 120))):
            bo.sack(m, r, "sac_epars_%d" % k, (x, 0.0, z), lying=True, yaw=a)
        for k, (a, b_) in enumerate((((-2.4, 0.13, 2.9), (-0.9, 0.13, 3.4)), ((0.4, 0.13, -2.5), (1.7, 0.13, -2.1)),
                                     ((-6.4, 0.13, -0.4), (-4.6, 0.13, -0.9)))):
            bo.rod(m, r, "planche_%d" % k, a, b_, w=0.06, d=0.24, mat="planks")
        bo.lantern(m, r, "lanterne_tombee", (1.2, 0.0, 2.6), 0, scale=1.0)
        bo.pennant(m, "fanion_dechire", (0.12, 2.0, ZF), 1, length=0.8, h=0.34)
        m.collide((-3.8, 0.0, 1.3, -3.0, 0.62, 2.15))
        m.collide((XW - 0.1, 0.0, -2.6, XW + 0.4, 0.9, 1.8))
        npc.append({"pos": (0.0, 0.0, 1.6), "yaw": 180.0, "role": "intendant"})
        probes = [("devant", (-1.0, 3.6)), ("devant_boulets", (-1.4, 1.0)), ("cote_boulets", (-2.8, 1.0)),
                  ("devant_fleches", (1.6, 1.2)), ("appentis", (-4.9, 2.4)), ("intendant", (0.0, 1.6))]
    # ---------------------------------------------------------- sol : terre battue, herbes, cailloux
    m.plane_xz(r, "sol_battu", XL + 0.05, ZB + 0.05, XW - 0.04, ZF - 0.05, 0.012, "cut_sol")
    bo.patch(m, r, "sol_seuil", (0.0, ZF + 0.3), 7.0, 1.2, y=0.018, mat="cut_patch_dirt")
    bo.patch(m, r, "sol_seuil_appentis", (-5.5, ZF - 0.4), 2.8, 1.1, y=0.02, mat="cut_patch_dirt")
    for k, (x, z) in enumerate(((-4.3, 3.1), (4.4, 3.0), (-7.3, 2.6), (4.6, -3.1), (-7.3, -3.2), (2.5, 3.3), (-2.8, 3.3),
                                (4.5, 0.4))):
        bo.grass(m, r, "herbe_%d" % k, (x, 0, z), h=rng.uniform(0.25, 0.42), w=0.42, rng=rng)
    for k, (x, z) in enumerate(((-1.2, 3.3), (1.0, 3.4), (4.6, 2.2))):
        bo.rock(m, r, "caillou_%d" % k, (x, z), (0.12, 0.06, 0.1), rng)
    return m, stocks, npc, probes


REQ = {"intacte": ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "sway_0", "sway_1", "sway_2", "flicker_0",
                   "flicker_1", "flicker_2", "fx_flame_0", "fx_flame_1", "fx_flame_2"),
       "endommagee": ("wave_0", "wave_1", "wave_2", "wave_3", "wave_4", "sway_0", "sway_2", "flicker_0", "flicker_1",
                      "flicker_2"),
       "detruite": ("wave_1", "wave_2", "flicker_0")}
LIGHT = {"intacte": 12, "endommagee": 10, "detruite": 6}
SOURCES = {"intacte": ({"p": (-2.0, 3.35, ZR), "r": 3.4, "k": 1.0}, {"p": (2.0, 3.35, ZR), "r": 3.4, "k": 1.0},
                       {"p": (-5.9, 2.05, -1.2), "r": 2.2, "k": 0.9}),
           "endommagee": ({"p": (-2.0, 3.0, ZR), "r": 3.2, "k": 1.0}, {"p": (1.2, 0.3, 1.3), "r": 1.8, "k": 0.8},
                          {"p": (-5.9, 2.05, -1.2), "r": 2.2, "k": 0.9}),
           "detruite": ({"p": (1.2, 0.3, 2.6), "r": 1.8, "k": 0.7},)}


def main(states=("intacte", "endommagee", "detruite"), board=True):
    out = []
    for st in states:
        m, stocks, npc, probes = build(st)
        model, rep = bo.finish_state(m, TYPE, st, light=LIGHT[st], required=REQ[st], sources=SOURCES[st],
                                     stocks=stocks, npc=npc, probes=probes)
        out.append((st, model, rep, stocks, ()))
    if board:
        bo.board_type(TYPE, out)
        bo.icons_sheet(TYPE)
    return [(st, rep) for st, _mo, rep, _s, _i in out]


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("intacte", "endommagee", "detruite"))
