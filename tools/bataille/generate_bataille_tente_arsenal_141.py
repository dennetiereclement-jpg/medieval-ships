"""bataille_tente_arsenal_<etat> (1.41.0, groupe O, 13 variantes) : tente d'arsenal fonctionnelle.

(Le nom generate_bataille_tente_arsenal.py est celui de l'ancienne tente d'arsenal 1.40, inchangee.)
Silhouette : PAVILLON CARRE (7.4 x 7.4 blocs) a toit en pyramide concave (fuseaux rayes couleur / blanc sale, deux
anneaux) sur un grand mat central (sommet 5.7, fleuron dore et fanion en chaine), parois rayees sur trois cotes et aux
angles de la facade, entree de 3 blocs a rideaux retrousses, AUVENT avance sur deux perches (porche) avec etendard a
blason ; haubans de corde et piquets ; lanternes suspendues (sway_ + glow, light 12).
Dedans : rangs d'armes ou le jeu dessine de VRAIS objets (« items ») : planche d'epees et planche d'arcs /
arbaletes au fond, couronne de lances autour du mat, mur de boucliers et deux mannequins d'armure a gauche (tete,
torse, jambes, pieds), ratelier de fusils a droite ; crochets VIDES a ces places. Quelques armes MODELISEES pour ne
jamais paraitre vide : mannequin en gambison et heaume, lances dans un tonneau, fusil steampunk (crosse de noyer,
canon d'acier, frettes et manometre de laiton) appuye au ratelier, epee et bouclier sur l'etabli a meule, coffre a
heaume. PNJ « armurier » pres de l'etabli.
Etats : intacte ; endommagee (toile trouee, poteau d'angle casse, mannequin renverse, planche d'epees tombee, armes
au sol) ; detruite (mat brise, toit affale en tas, rateliers brises, armes eparpillees). Meme emprise.
Collisions : mat, poteaux, rateliers, mannequins, etabli, coffres, tonneaux (jamais l'entree ni les allees).
    python3 tools/bataille/generate_bataille_tente_arsenal_141.py [intacte|endommagee|detruite]
"""
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import batlib_o as bo  # noqa: E402

P = bo.P
TYPE = "arsenal"
H = 3.7                    # demi-cote du pavillon
ZC = -0.6                  # centre (mat)
ZF, ZB = ZC + H, ZC - H    # facade 3.1, fond -4.3
YE, YA = 2.95, 5.7         # avant-toit, sommet
OV = 0.3
DOOR = 1.5                 # demi-largeur de l'entree
ZP = ZF + 2.0              # bord avant de l'auvent


def canvas(m, bone, name, c, w, h, R, mat, inner=None, sub=None, off=0.03):
    m.sprite(bone, name, tuple(c), w, h, R, mat, sub=sub)
    if inner:
        m.sprite(bone, name + "_dessous", tuple(np.array(c) - R[:, 2] * off), w, h, R, inner, sub=sub)


def pyramid(m, bone, mats_up, mats_lo, apex_y=YA - 0.25, sag=0.35, skip=()):
    """Toit en pavillon : 4 triangles du sommet a l'anneau (demi-cote 0.5 x celui de l'avant-toit) et 4 trapezes de
    l'anneau a l'avant-toit (profil concave), doublures sombres."""
    he = H + OV
    hr = he * 0.5
    yr = apex_y - (apex_y - YE) * 0.5 + sag * 0.5
    A = np.array([0.0, apex_y, ZC])
    corners = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
    for k in range(4):
        if k in skip:
            continue
        a, b = corners[k], corners[(k + 1) % 4]
        r0 = np.array([a[0] * hr, yr, ZC + a[1] * hr])
        r1 = np.array([b[0] * hr, yr, ZC + b[1] * hr])
        e0 = np.array([a[0] * he, YE - 0.08, ZC + a[1] * he])
        e1 = np.array([b[0] * he, YE - 0.08, ZC + b[1] * he])
        bo._gore(m, bone, "toit_haut_%d" % k, A, A, r0, r1, mats_up[0], bo.GORE_UP[1], mats_up[1], axis=(0, 0, ZC))
        bo._gore(m, bone, "toit_bas_%d" % k, r0, r1, e0, e1, mats_lo[0], bo.GORE_LO[1], mats_lo[1], axis=(0, 0, ZC))
    return he


def mannequin(m, r, name, x, z, yaw, dressed=False, frame=None):
    """Mannequin d'armure : pied en croix, mat, barre d'epaules, tete ronde ; dressed = gambison de la couleur,
    ceinture, heaume modelise."""
    fr = frame or bo.Frame((x, 0.0, z), bo.rot(y=yaw))
    with m.prop(name):
        m.box(r, name + "_pied_x", x - 0.32, 0.0, z - 0.065, x + 0.32, 0.07, z + 0.065, {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
        m.box(r, name + "_pied_z", x - 0.05, 0.03, z - 0.32, x + 0.05, 0.12, z + 0.32, {"all": "beam_h", "+z": "end", "-z": "end"}, frame=fr)
        m.box(r, name + "_mat", x - 0.04, 0.07, z - 0.04, x + 0.04, 1.55, z + 0.04, {"all": "beam_v", "+y": "end"}, frame=fr)
        m.box(r, name + "_epaules", x - 0.26, 1.42, z - 0.045, x + 0.26, 1.5, z + 0.045, {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
        m.box(r, name + "_hanches", x - 0.17, 0.92, z - 0.04, x + 0.17, 0.98, z + 0.04, {"all": "beam_h", "+x": "end", "-x": "end"}, frame=fr)
        m.box(r, name + "_tete", x - 0.1, 1.58, z - 0.1, x + 0.1, 1.8, z + 0.1, {"all": "linen", "+y": "linen"}, frame=fr)
        m.box(r, name + "_cou", x - 0.035, 1.5, z - 0.035, x + 0.035, 1.58, z + 0.035, "beam_v", frame=fr)
        if dressed:
            m.box(r, name + "_gambison", x - 0.23, 0.9, z - 0.14, x + 0.23, 1.46, z + 0.14, {"all": "fabric", "+y": "leather"}, frame=fr)
            m.box(r, name + "_ceinture", x - 0.24, 0.98, z - 0.15, x + 0.24, 1.04, z + 0.15, "leather", frame=fr)
            m.box(r, name + "_jupe", x - 0.2, 0.62, z - 0.12, x + 0.2, 0.9, z + 0.12, "fabric", frame=fr)
            bo.helmet(m, r, name + "_heaume", (x, 1.6, z), 0.14, 0.22, frame=fr)
    return fr


def rifle(m, r, name, base, R):
    """Fusil medieval steampunk (decor) : crosse de noyer, fut, canon d'acier, frettes de laiton, manometre, rouage."""
    x, y, z = base
    fr = bo.Frame((x, y, z), R)
    with m.prop(name):
        m.box(r, name + "_crosse", x - 0.06, y, z - 0.035, x + 0.06, y + 0.34, z + 0.035, "walnut", frame=fr)
        m.box(r, name + "_fut", x - 0.04, y + 0.34, z - 0.03, x + 0.04, y + 0.86, z + 0.03, "walnut", frame=fr)
        m.box(r, name + "_canon", x - 0.022, y + 0.5, z - 0.022, x + 0.022, y + 1.28, z + 0.022, "steel_s", frame=fr)
        for k, yy in enumerate((0.6, 0.82, 1.18)):
            m.box(r, "%s_frette_%d" % (name, k), x - 0.034, y + yy, z - 0.034, x + 0.034, y + yy + 0.04, z + 0.034, "brass", frame=fr)
        m.box(r, name + "_platine", x - 0.05, y + 0.36, z + 0.03, x + 0.05, y + 0.48, z + 0.05, "brass", frame=fr)
        m.box(r, name + "_manometre", x - 0.045, y + 0.5, z + 0.03, x + 0.045, y + 0.59, z + 0.08, {"all": "brass", "+z": "steel_s"}, frame=fr)
        m.box(r, name + "_rouage", x + 0.04, y + 0.38, z - 0.045, x + 0.07, y + 0.48, z + 0.045, "brass", frame=fr)


def bow(m, r, name, base, R):
    """Arc long (decor) : branches courbes en 6 troncons d'if, poignee de cuir, corde tendue ; base = bas de l'arc."""
    x, y, z = base
    fr = bo.Frame((x, y, z), R)
    L = 1.45
    with m.prop(name):
        for k in range(6):
            t0, t1 = k / 6, (k + 1) / 6
            tc = (t0 + t1) / 2
            dx = 0.16 * math.sin(math.pi * tc)
            ang = math.degrees(math.atan2(0.16 * math.pi * math.cos(math.pi * tc) / 6, L / 6))
            c = (x + dx, y + tc * L, z)
            fk = bo.Frame(c, bo.rot(z=ang), fr)
            th = 0.045 if k in (2, 3) else 0.035
            m.box(r, "%s_branche_%d" % (name, k), c[0] - th / 2, c[1] - L / 12 - 0.012, z - 0.022 - (k % 2) / 128,
                  c[0] + th / 2, c[1] + L / 12 + 0.012, z + 0.022 + (k % 2) / 128, {"all": "shaft", "+y": "end", "-y": "end"},
                  frame=fk)
        m.box(r, name + "_poignee", x + 0.12, y + L * 0.44, z - 0.032, x + 0.2, y + L * 0.56, z + 0.032, "leather", frame=fr)
        m.box(r, name + "_corde", x - 0.012, y + 0.04, z - 0.008, x + 0.008, y + L - 0.04, z + 0.008, "linen", frame=fr)


def crossbow(m, r, name, base, R=None):
    """Arbalete (decor) couchee : arbrier de noyer, arc d'acier en deux branches, corde, etrier, noix de laiton."""
    x, y, z = base
    fr = bo.Frame((x, y, z), R if R is not None else np.eye(3))
    with m.prop(name):
        m.box(r, name + "_arbrier", x - 0.36, y + 0.02, z - 0.035, x + 0.3, y + 0.09, z + 0.035, "walnut", frame=fr)
        m.box(r, name + "_crosse", x - 0.5, y + 0.005, z - 0.045, x - 0.34, y + 0.105, z + 0.045, "walnut", frame=fr)
        for sd in (-1, 1):
            c = (x + 0.27, y + 0.065, z + sd * 0.17)
            fk = bo.Frame(c, bo.rot(y=-sd * 18.0), fr)
            m.box(r, "%s_arc_%d" % (name, sd > 0), c[0] - 0.025, c[1] - 0.022, c[2] - 0.16, c[0] + 0.025, c[1] + 0.022,
                  c[2] + 0.16, "steel_s", frame=fk)
        m.box(r, name + "_corde", x + 0.02, y + 0.09, z - 0.3, x + 0.035, y + 0.105, z + 0.3, "linen", frame=fr)
        m.box(r, name + "_etrier", x + 0.3, y + 0.03, z - 0.065, x + 0.4, y + 0.08, z + 0.065, "iron_s", frame=fr)
        m.box(r, name + "_noix", x - 0.02, y + 0.09, z - 0.025, x + 0.04, y + 0.13, z + 0.025, "brass", frame=fr)


def build(state):
    m = bo.Model("bataille_tente_%s_%s" % (TYPE, state))
    r = m.root
    rng = random.Random(1410 + len(state))
    t_ = "t" if state != "intacte" else ""
    AW = ("cut_aw_%sout" % t_, "cut_aw_%sin" % t_)
    AT = ("cut_at_%sout" % t_, "cut_at_%sin" % t_)
    UP = ("cut_ah_%sout" % t_, "cut_ah_%sin" % t_)
    LO = ("cut_al_%sout" % t_, "cut_al_%sin" % t_)
    toit = m.bone("toit", r)
    items, npc, probes = [], [], []

    def item(pos, rot, scale, cat):
        items.append({"pos": pos, "rot": rot, "scale": scale, "category": cat})

    if state != "detruite":
        # ---------------------------------------------------------- mat, poteaux, sablieres
        bo.post(m, r, "mat", 0.0, ZC, YA, w=0.28, finial="fleuron", collars=(1.15, 2.6))
        m.collide((-0.17, 0.0, ZC - 0.17, 0.17, YA, ZC + 0.17))
        posts = [(-H, ZF), (H, ZF), (H, ZB), (-H, ZB), (-DOOR, ZF), (DOOR, ZF), (0.0, ZB), (-H, ZC), (H, ZC)]
        for k, (x, z) in enumerate(posts):
            if state == "endommagee" and k == 1:
                bo.post(m, r, "poteau_1", x, z, 1.2, w=0.22, finial=None)
                bo.pole(m, r, "poteau_1_haut", (x + 0.3, 0.12, z - 0.15), (x + 0.6, 0.12, z - 1.9), w=0.2, broken=True)
                m.collide((x - 0.15, 0.0, z - 0.15, x + 0.15, 1.2, z + 0.15))
                continue
            bo.post(m, r, "poteau_%d" % k, x, z, YE, w=0.22, cap_y=YE - 0.24, finial=None)
            m.collide((x - 0.15, 0.0, z - 0.15, x + 0.15, YE, z + 0.15))
        for k, (a, b) in enumerate((((-H, ZF), (H, ZF)), ((H, ZF), (H, ZB)), ((H, ZB), (-H, ZB)), ((-H, ZB), (-H, ZF)))):
            if state == "endommagee" and k == 0:
                a = (-H, ZF)
                b = (DOOR + 0.2, ZF)
            x0, x1 = sorted((a[0], b[0]))
            z0, z1 = sorted((a[1], b[1]))
            m.beam(r, "sabliere_%d" % k, x0 - 0.06 + (0.12 if x0 == x1 else 0) * 0, YE - 0.14, z0 - 0.06, x1 + 0.06, YE - 0.02,
                   z1 + 0.06)
        # entrait a lanternes (gauche / droite du mat)
        m.beam(r, "entrait", -H - 0.06, YE - 0.14, ZC - 0.06, H + 0.06, YE - 0.02, ZC + 0.06)
        # ---------------------------------------------------------- toit, parois, rideaux, auvent
        he = pyramid(m, toit, UP, LO)
        for k, (cx, cz, ux, uz, w) in enumerate(((0.0, ZB, -1, 0, 2 * H), (-H, ZC, 0, 1, 2 * H), (H, ZC, 0, -1, 2 * H),
                                                  (-(H + DOOR) / 2, ZF, 1, 0, H - DOOR), ((H + DOOR) / 2, ZF, 1, 0, H - DOOR))):
            R = bo.basis((ux, 0, uz), (0, 1, 0))
            if np.dot(R[:, 2], [cx, 0, cz - ZC]) < 0:
                R = bo.basis((-ux, 0, -uz), (0, 1, 0))
            cc = np.array([cx, YE / 2, cz]) + R[:, 2] * 0.04
            canvas(m, r, "paroi_%d" % k, cc, w + 0.05, YE - 0.04, R, AW[0], AW[1], sub=(0, 0, w / (2 * H), 1))
        for k, (x, sd) in enumerate(((-DOOR + 0.12, 1), (DOOR - 0.12, -1))):
            if state == "endommagee" and k == 1:
                continue
            w = 0.6
            m.plane_xy(r, "rideau_%d" % k, x if sd > 0 else x - w, 0.06, x + w if sd > 0 else x, YE - 0.2, ZF + 0.08,
                       "cut_curtain", flip=sd < 0)
        bo.poly_valance(m, toit, "lambrequin", [(-he, YE - 0.08, ZC + he), (he, YE - 0.08, ZC + he), (he, YE - 0.08, ZC - he),
                                                (-he, YE - 0.08, ZC - he)], 0.26, ("cut_val_a", "cut_val_b"), top_up=0.0)
        # auvent sur deux perches
        for k, x in enumerate((-2.1, 2.1)):
            bo.post(m, r, "perche_auvent_%d" % k, x, ZP, 2.75, w=0.16, finial="knob")
            m.collide((x - 0.12, 0.0, ZP - 0.12, x + 0.12, 2.75, ZP + 0.12))
            bo.rope_line(m, m.detail, "hauban_auvent_%d" % k, (x, 2.72, ZP), (x * 1.35, 0.2, ZP + 1.0), th=1.4 * P, sag=0.03)
            bo.stake(m, m.detail, "piquet_auvent_%d" % k, x * 1.35, ZP + 1.0, yaw=20 * k)
        m.beam(r, "auvent_barre", -2.2, 2.6, ZP - 0.06, 2.2, 2.7, ZP + 0.06)
        a, b = np.array([0.0, 2.72, ZP + 0.12]), np.array([0.0, YE + 0.1, ZF - 0.1])
        R = bo.basis((1, 0, 0), b - a)
        canvas(m, toit, "auvent", (a + b) / 2, 4.6, float(np.linalg.norm(b - a)) + 0.1, R, AT[0], AT[1], sub=(0, 0.1, 0.8, 1))
        bo.valance(m, toit, "lambrequin_auvent", (-2.3, 2.72, ZP + 0.14), (2.3, 2.72, ZP + 0.14), 5, 0.12, "cut_val_b")
        w5 = m.bone("wave_2", r, pivot=(0.0, 2.6, ZP + 0.02))
        m.plane_xy(w5, "etendard", -0.34, 1.48, 0.34, 2.58, ZP + 0.02, "cut_etendard")
        # haubans d'angle
        for k, (x, z) in enumerate(((-H, ZF), (H, ZF), (H, ZB), (-H, ZB))):
            if state == "endommagee" and k == 1:
                continue
            sx, sz = np.sign(x), np.sign(z - ZC)
            bo.rope_line(m, m.detail, "hauban_%d" % k, (x, YE, z), (x + sx * 0.9, 0.2, z + sz * 0.9), th=1.4 * P, sag=0.04)
            bo.stake(m, m.detail, "piquet_%d" % k, x + sx * 0.9, z + sz * 0.9, yaw=30 * k)
        bo.pennant(m, "fanion", (0.16, YA + 0.36, ZC), 0, length=1.0, h=0.4)
        # lanternes
        bo.lantern(m, r, "lanterne_g", (-2.5, YE - 0.14, ZC), 0, scale=1.1, hang=True, chain=0.45)
        if state == "intacte":
            bo.lantern(m, r, "lanterne_d", (2.5, YE - 0.14, ZC), 1, scale=1.1, hang=True, chain=0.45)
        else:
            bo.lantern(m, r, "lanterne_d", (2.0, 0.0, 1.9), 1, scale=1.0)
        # ---------------------------------------------------------- rangs d'armes (crochets vides = items)
        # planche d'epees (fond gauche) et planche d'arcs / arbaletes (fond droit)
        zw = ZB + 0.12
        for k, (x0, x1) in enumerate(((-3.2, -0.45), (0.45, 3.2))):
            fallen = state == "endommagee" and k == 0
            if fallen:
                for j in range(3):
                    m.box(r, "planche_epees_tombee_%d" % j, x0 + 0.75, 0.0 + j * 0.002, zw + 0.5 + j * 0.42, x1 - 0.2, 0.03 + j * 0.002,
                          zw + 0.9 + j * 0.42, {"all": "planks", "+x": "end", "-x": "end"}, rot=bo.rot(y=6 - 4 * j))
                item((x0 + 0.7, 0.08, zw + 0.9), (-90.0, 20.0, 45.0), 0.9, "epee")
                item((x0 + 1.9, 0.08, zw + 1.5), (-90.0, -35.0, 45.0), 0.9, "epee")
                m.collide((x0 + 0.75, 0.0, zw + 0.45, x1 - 0.2, 0.08, zw + 1.8))
                continue
            for j, xx in enumerate((x0, x1 - 0.1)):
                m.beam(r, "planche_%d_montant_%d" % (k, j), xx, 0.0, zw, xx + 0.1, 2.35, zw + 0.1)
            for j, yy in enumerate((0.95, 2.15)):
                m.beam(r, "planche_%d_barre_%d" % (k, j), x0 + 0.1, yy, zw, x1 - 0.1, yy + 0.1, zw + 0.08)
            m.box(r, "planche_%d_fond" % k, x0 + 0.1, 1.05, zw, x1 - 0.1, 2.15, zw + 0.04, {"all": "planks_v", "+z": "planks_v"})
            n = 4
            for j in range(n):
                x = x0 + 0.42 + j * (x1 - x0 - 0.84) / (n - 1)
                m.box(m.detail, "crochet_%d_%d" % (k, j), x - 0.03, 1.9, zw + 0.04, x + 0.03, 1.96, zw + 0.14, "iron_s")
                m.box(m.detail, "crochet_bas_%d_%d" % (k, j), x - 0.03, 1.2, zw + 0.04, x + 0.03, 1.26, zw + 0.14, "iron_s")
                if k == 0:
                    item((x, 1.6, zw + 0.2), (0.0, 0.0, 45.0), 0.95, "epee")
                else:
                    item((x, 1.6, zw + 0.2), (0.0, 0.0, 45.0 if j < 2 else 0.0), 0.95, "arc" if j < 2 else "arbalete")
            m.collide((x0, 0.0, zw, x1, 2.35, zw + 0.2))
        if state != "detruite":
            bow(m, r, "arc_deco", (3.36, 0.02, zw + 0.2), bo.rot(z=7.0))
        # coffre a heaume et banc bas sous les planches
        bo.chest(m, r, "coffre_fond", (0.0, ZB + 0.45), w=0.75, h=0.42, d=0.42)
        bo.helmet(m, r, "heaume_coffre", (0.0, 0.52, ZB + 0.45), 0.15, 0.24)
        m.collide((-0.4, 0.0, ZB + 0.22, 0.4, 0.52, ZB + 0.68))
        # couronne de lances autour du mat
        for k, yy in enumerate((0.18, 1.15)):
            for j, (hx, hz) in enumerate(((0.42, 0.24), (0.24, 0.42))):
                m.box(r, "couronne_%d_%d" % (k, j), -hx, yy + j / 64, ZC - hz, hx, yy + 0.08 - j / 64, ZC + hz,
                      {"all": "beam_h", "+y": "planks", "-y": "planks"})
        nl = 4 if state == "intacte" else 2
        for j in range(nl):
            a = math.radians(45 + 90 * j)
            x, z = 0.5 * math.cos(a), ZC + 0.5 * math.sin(a)
            item((x, 1.25, z), (0.0, -math.degrees(a) + 90.0, 45.0), 1.6, "lance")
        for j, a in enumerate((0.0, 180.0)):
            ar = math.radians(a)
            x, z = 0.47 * math.cos(ar), ZC + 0.47 * math.sin(ar)
            fr = bo.Frame((x, 0.0, z), bo.rot(z=-5.0 * math.cos(ar), x=5.0 * math.sin(ar)))
            with m.prop("lance_couronne_%d" % j):
                bo.spear(m, r, "lance_couronne_%d" % j, (x, 0.03, z), 2.3, frame=fr)
        m.collide((-0.5, 0.0, ZC - 0.5, 0.5, 1.25, ZC + 0.5))
        # mur de boucliers (gauche, vers l'avant) : crochets vides
        xb = -H + 0.12
        m.beam(r, "barre_boucliers", xb, 2.05, ZC + 0.6, xb + 0.08, 2.13, ZF - 0.5)
        nb = 3 if state == "intacte" else 2
        for j in range(3):
            z = ZC + 1.0 + j * 0.8
            m.box(m.detail, "crochet_bouclier_%d" % j, xb, 1.92, z - 0.03, xb + 0.16, 1.98, z + 0.03, "iron_s")
            if j < nb:
                item((xb + 0.12, 1.55, z), (0.0, 90.0, 0.0), 0.8, "bouclier")
        # mannequins d'armure (gauche, vers le fond) : vides (items)
        for k, z in enumerate((ZB + 1.25, ZC - 0.05)):
            x = -H + 0.7
            if state == "endommagee" and k == 1:
                fr = bo.Frame((x + 0.3, 0.36, z), bo.rot(z=-86.0) @ bo.rot(y=90.0))
                mannequin(m, r, "mannequin_renverse", x + 0.3, z, 90.0, frame=fr)
                m.collide((x - 0.1, 0.0, z - 0.35, x + 1.95, 0.35, z + 0.35))
                continue
            mannequin(m, r, "mannequin_%d" % k, x, z, 90.0)
            m.collide((x - 0.3, 0.0, z - 0.3, x + 0.3, 1.8, z + 0.3))
            for cat, yy, sc in (("armure_tete", 1.72, 0.55), ("armure_torse", 1.22, 0.7), ("armure_jambes", 0.72, 0.65),
                                ("armure_pieds", 0.18, 0.5)):
                item((x + 0.22, yy, z), (0.0, 90.0, 0.0), sc, cat)
        # ratelier de fusils (droite, vers le fond) : encoches vides + un fusil modelise appuye
        xr = H - 0.45
        z0, z1 = ZB + 0.6, ZC + 0.4
        for j, z in enumerate((z0, z1)):
            m.beam(r, "ratelier_fusils_montant_%d" % j, xr - 0.05, 0.0, z - 0.05, xr + 0.05, 1.5, z + 0.05)
        m.beam(r, "ratelier_fusils_socle", xr - 0.2, 0.0, z0, xr + 0.2, 0.14, z1)
        m.beam(r, "ratelier_fusils_barre", xr - 0.06, 1.3, z0 + 0.05, xr + 0.06, 1.4, z1 - 0.05)
        nf = 4 if state == "intacte" else 3
        for j in range(4):
            z = z0 + 0.4 + j * (z1 - z0 - 0.8) / 3
            m.box(m.detail, "encoche_fusil_%d" % j, xr - 0.08, 1.4, z - 0.05, xr + 0.08, 1.46, z - 0.03, "brass")
            if j < nf:
                item((xr - 0.12, 0.8, z), (0.0, -90.0, 45.0), 1.3, "fusil")
            elif state == "endommagee":
                item((xr - 1.0, 0.05, z + 0.3), (-90.0, 30.0, 45.0), 1.3, "fusil")
        rifle(m, r, "fusil_deco", (xr - 0.35, 0.02, z1 + 0.25), bo.rot(z=14.0) @ bo.rot(y=90.0))
        bo.box_crate(m, r, "caisse_munitions", (xr - 0.3, 0.0, z1 + 0.5), (xr + 0.3, 0.45, z1 + 1.0))
        m.collide((xr - 0.22, 0.0, z0 - 0.06, xr + 0.22, 1.5, z1 + 0.06))
        m.collide((xr - 0.3, 0.0, z1 + 0.5, xr + 0.3, 0.45, z1 + 1.0))
        # etabli a meule (droite, vers l'avant), epee et bouclier modelises, tonneau de lances, mannequin habille
        bo.table(m, r, "etabli", (H - 0.85, ZF - 1.95), (H - 0.2, ZF - 0.55), h=0.85, stretcher=False, apron=False)
        with m.prop("meule"):
            m.box(r, "meule", H - 0.58, 0.86, ZF - 1.85, H - 0.46, 1.34, ZF - 1.37, "stone")
            m.box(r, "meule_x", H - 0.575, 0.96, ZF - 1.95, H - 0.465, 1.24, ZF - 1.27, "stone")
            m.box(r, "meule_axe", H - 0.66, 1.08, ZF - 1.63, H - 0.38, 1.12, ZF - 1.59, "iron_s")
        crossbow(m, r, "arbalete_deco", (H - 0.62, 0.85, ZF - 0.95), bo.rot(y=90.0))
        bo.sword(m, r, "epee_etabli", (H - 0.98, 0.07, ZF - 0.75), yaw=90.0, lean=(-9.0, 0.0), L=1.0)
        fr = bo.Frame((H - 0.12, 0.0, ZF - 0.3), bo.rot(y=-90.0) @ bo.rot(x=-12.0))
        with m.prop("bouclier_deco"):
            bo.shield(m, r, "bouclier_deco", (H - 0.12, 0.03, ZF - 0.3), 0.6, 0.82, frame=fr)
        m.collide((H - 0.85, 0.0, ZF - 1.95, H - 0.2, 0.85, ZF - 0.55))
        npc.append({"pos": (H - 1.5, 0.0, ZF - 1.3), "yaw": -90.0, "role": "armurier"})
        bo.tonneau(m, r, "tonneau_lances", (-H + 0.55, 0.0, ZF - 0.5), r=0.3, h=0.7)
        for j in range(3):
            a = math.radians(120 * j + 20)
            x, z = -H + 0.55 + 0.1 * math.cos(a), ZF - 0.5 + 0.1 * math.sin(a)
            fr = bo.Frame((x, 0.1, z), bo.rot(z=6.0 * math.cos(a), x=-6.0 * math.sin(a)))
            with m.prop("lance_tonneau_%d" % j):
                bo.spear(m, r, "lance_tonneau_%d" % j, (x, 0.12, z), 2.0 + 0.1 * j, frame=fr)
        m.collide((-H + 0.25, 0.0, ZF - 0.8, -H + 0.85, 0.7, ZF - 0.2))
        mannequin(m, r, "mannequin_habille", -DOOR - 0.75, ZF - 0.55, 30.0, dressed=True)
        m.collide((-DOOR - 1.05, 0.0, ZF - 0.85, -DOOR - 0.45, 1.8, ZF - 0.25))
        probes = [("entree", (0.0, ZP + 1.0)), ("seuil", (0.0, ZF)), ("tour_mat_g", (-1.3, ZC)), ("tour_mat_d", (1.3, ZC)),
                  ("tour_mat_fond", (0.0, ZC - 1.4)), ("devant_mannequins", (-1.9, ZC - 1.2)), ("devant_boucliers", (-2.3, ZC + 1.8)),
                  ("devant_fusils", (H - 1.4, ZC - 1.5)), ("devant_epees", (-1.8, ZB + 1.3)), ("devant_arcs", (1.8, ZB + 1.3)),
                  ("armurier", (H - 1.5, ZF - 1.3))]
    else:
        # ---------------------------------------------------------- pavillon effondre
        bo.post(m, r, "mat_souche", 0.0, ZC, 2.1, w=0.28, finial=None)
        m.collide((-0.17, 0.0, ZC - 0.17, 0.17, 2.1, ZC + 0.17))
        bo.pole(m, r, "mat_tombe", (0.2, 2.0, ZC + 0.1), (2.9, 0.24, ZF + 0.6), w=0.24, broken=True)
        for k, (x, z, h) in enumerate(((-H, ZF, 1.1), (H, ZB, 1.6), (-H, ZB, 0.8), (-DOOR, ZF, 1.9), (H, ZC, 0.6))):
            bo.post(m, r, "souche_%d" % k, x, z, h, w=0.22, finial=None)
            m.collide((x - 0.15, 0.0, z - 0.15, x + 0.15, h, z + 0.15))
        bo.pole(m, r, "poteau_tombe_0", (H - 0.2, 0.12, ZF - 0.1), (H - 1.9, 0.12, ZF - 0.9), w=0.2, broken=True)
        bo.pole(m, r, "perche_tombee", (-2.1, 0.1, ZP), (-0.4, 0.1, ZP - 0.7), w=0.16, broken=True)
        # toit affale : pyramide basse (sommet sur la souche du mat) et pans couches
        he = H + OV
        A = np.array([0.0, 2.25, ZC])
        corners = [(-1, 1), (1, 1), (1, -1), (-1, -1)]
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            ya, yb = (0.25, 0.9, 1.5, 0.6)[k], (0.9, 1.5, 0.6, 0.25)[k]
            e0 = np.array([a[0] * he, ya, ZC + a[1] * he])
            e1 = np.array([b[0] * he, yb, ZC + b[1] * he])
            bo._gore(m, toit, "toit_affale_%d" % k, A, A, e0, e1, UP[0], bo.GORE_UP[1], UP[1], axis=(0, 0, ZC))
        R = bo.basis((1, 0, 0.1), (0, 0.25, 1))
        canvas(m, toit, "auvent_affale", (0.0, 0.3, ZF + 1.0), 4.4, 1.9, R, AT[0], AT[1], sub=(0, 0.1, 0.8, 1))
        # rateliers brises, armes eparpillees (decor modelise), mannequin couche, tonneau renverse
        for k, (a, b) in enumerate((((-3.0, 0.06, ZB + 0.5), (-0.8, 0.06, ZB + 1.1)), ((0.6, 0.06, ZB + 0.4), (2.9, 0.4, ZB + 0.2)),
                                     ((H - 0.4, 0.06, ZB + 0.8), (H - 1.2, 0.06, ZC + 0.6)))):
            bo.pole(m, r, "ratelier_brise_%d" % k, a, b, w=0.1, broken=True)
        for k, (base, R) in enumerate((((-1.8, 0.16, ZF + 0.4), bo.rot(z=-88.0, y=40.0)), ((1.2, 0.16, ZF + 0.9), bo.rot(z=-88.0, y=-25.0)),
                                       ((2.6, 0.16, ZC + 1.6), bo.rot(z=-87.0, y=70.0)))):
            fr = bo.Frame(base, R)
            with m.prop("lance_eparse_%d" % k):
                bo.spear(m, r, "lance_eparse_%d" % k, base, 2.1, frame=fr)
        bo.sword(m, r, "epee_au_sol", (-0.8, 0.11, ZF + 1.6), yaw=30.0, lean=(0.0, 88.0))
        bo.sword(m, r, "epee_plantee", (1.9, 0.08, ZF + 1.3), yaw=-20.0, lean=(8.0, 4.0))
        fr = bo.Frame((-2.6, 0.14, ZF + 0.6), bo.rot(x=-80.0, y=20.0))
        with m.prop("bouclier_au_sol"):
            bo.shield(m, r, "bouclier_au_sol", (-2.6, 0.06, ZF + 0.6), 0.6, 0.82, frame=fr)
        rifle(m, r, "fusil_au_sol", (2.2, 0.12, ZF + 2.2), bo.rot(z=-88.0, y=-40.0))
        bo.helmet(m, r, "heaume_au_sol", (-1.2, 0.0, ZF + 2.3), 0.15, 0.24)
        fr = bo.Frame((-H - 0.3, 0.36, ZC + 0.4), bo.rot(z=-86.0) @ bo.rot(y=30.0))
        mannequin(m, r, "mannequin_couche", -H - 0.3, ZC + 0.4, 30.0, dressed=True, frame=fr)
        bo.chest(m, r, "coffre_fond", (0.3, ZB - 0.4), w=0.75, h=0.42, d=0.42, yaw=25.0)
        m.collide((-0.15, 0.0, ZB - 0.75, 0.75, 0.52, ZB - 0.05))
        bo.lantern(m, r, "lanterne_tombee", (1.0, 0.0, ZP + 0.25), 0, scale=1.0)
        bo.pennant(m, "fanion_dechire", (-DOOR + 0.12, 1.85, ZF), 1, length=0.8, h=0.34)
        npc.append({"pos": (0.0, 0.0, ZF + 1.6), "yaw": 0.0, "role": "armurier"})
        probes = [("armurier", (0.0, ZF + 1.6)), ("devant", (0.0, ZP + 1.0)), ("cote_g", (-H - 1.4, ZC)), ("cote_d", (H + 1.4, ZC)), ("fond", (0.0, ZB - 1.5)),
                  ("debris_avant", (0.0, ZF + 1.4))]
    # ---------------------------------------------------------- sol
    m.plane_xz(r, "sol_battu", -H + 0.04, ZB + 0.04, H - 0.04, ZF - 0.04, 0.012, "cut_sol")
    bo.patch(m, r, "sol_porche", (0.0, ZF + 1.2), 4.2, 2.2, y=0.014, mat="cut_patch_dirt")
    for k, (x, z) in enumerate(((-4.4, ZF + 0.8), (4.3, ZF + 1.2), (-4.5, ZB - 0.5), (4.4, ZB - 0.6), (-2.9, ZP + 0.6),
                                (2.9, ZP + 0.4), (4.5, ZC + 0.3))):
        bo.grass(m, r, "herbe_%d" % k, (x, 0, z), h=rng.uniform(0.25, 0.42), w=0.42, rng=rng)
    for k, (x, z) in enumerate(((-1.4, ZP + 0.7), (1.1, ZP + 0.9), (4.6, ZF + 0.3))):
        bo.rock(m, r, "caillou_%d" % k, (x, z), (0.12, 0.06, 0.1), rng)
    return m, items, npc, probes


REQ = {"intacte": ("wave_0", "wave_1", "wave_2", "sway_0", "sway_1", "flicker_0", "flicker_1", "fx_flame_0", "fx_flame_1"),
       "endommagee": ("wave_0", "wave_1", "wave_2", "sway_0", "flicker_0", "flicker_1"),
       "detruite": ("wave_1", "wave_2", "flicker_0")}
LIGHT = {"intacte": 12, "endommagee": 10, "detruite": 6}
SOURCES = {"intacte": ({"p": (-2.5, 2.2, ZC), "r": 3.0, "k": 1.0}, {"p": (2.5, 2.2, ZC), "r": 3.0, "k": 1.0}),
           "endommagee": ({"p": (-2.5, 2.2, ZC), "r": 3.0, "k": 1.0}, {"p": (2.0, 0.3, 1.9), "r": 1.8, "k": 0.8}),
           "detruite": ({"p": (1.0, 0.3, ZP + 0.25), "r": 1.8, "k": 0.7},)}


def main(states=("intacte", "endommagee", "detruite"), board=True):
    out = []
    for st in states:
        m, items, npc, probes = build(st)
        model, rep = bo.finish_state(m, TYPE, st, light=LIGHT[st], required=REQ[st], sources=SOURCES[st],
                                     items=items if st != "detruite" else (), npc=npc, probes=probes)
        out.append((st, model, rep, (), items if st != "detruite" else ()))
    if board:
        bo.board_type(TYPE, out)
        bo.icons_sheet(TYPE)
    return [(st, rep) for st, _mo, rep, _s, _i in out]


if __name__ == "__main__":
    main(tuple(sys.argv[1:]) or ("intacte", "endommagee", "detruite"))
