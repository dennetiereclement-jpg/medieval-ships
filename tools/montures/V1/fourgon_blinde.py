"""Monture 15 -- FOURGON BLINDE (1.50.0, equipe V1) : caisse d'acier rivetee posee haut sur un avant-train tournant,
trois petites fenetres grillagees eclairees de chaque cote, embleme au lion peint sur la tole (aucune banniere
pendante), toit bombe de laiton a trois gradins barre de feuillards de fer, deux cheminees de vapeur, chaine pendue a
l'angle arriere, porte arriere a deux battants et cadenas dore. A l'avant, un pont bas : banquette du conducteur,
caisses arrimees, fanal pose, lanternes allumees aux angles et devant la facade de bois ferre.

Attelage : 1 triceratops_mecanique entre de lourds brancards (hitch_0). Places : 5 (seat_0 conducteur sur le pont,
seat_1 a seat_4 sur les banquettes interieures, face a face).
Usage : python3 tools/montures/V1/fourgon_blinde.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as L  # noqa: E402
import vtex  # noqa: E402

MID = "fourgon_blinde"
R = 0.58
WX = 1.14
WW = 0.34
ZF, ZR = -0.95, 1.1          # essieux
YC = 1.26                    # dessous de la caisse (au-dessus du haut des roues : l'avant-train tourne dessous)
YF = 1.46                    # plancher
XW = 1.14                    # flancs
ZC0, ZC1 = -1.5, 1.62        # caisse blindee
YE = 2.88                    # haut des parois (le toit bombe monte de 0,62 au-dessus)
YD = 1.36                    # dessus du pont avant
ZD0 = -2.8                   # avant du pont
HITCH = (0.0, 0.0, -5.1)
WINS = ((-1.03, -0.47), (-0.2, 0.36), (0.63, 1.19))
YW0, YW1 = 2.1, 2.52         # fenetres


def build():
    m = L.Model(MID, vtex.Atlas(15))
    root = m.root
    body = m.bone("body", root, (0, YC, 0))

    def sym(bone, name, xa, xb, y0, y1, z0, z1, mat, side=(-1, 1)):
        for sx in side:
            lo, hi = sorted((sx * xa, sx * xb))
            mm = mat
            if isinstance(mat, dict):
                mm = {(("east" if sx > 0 else "west") if k == "out" else
                       ("west" if sx > 0 else "east") if k == "in" else k): v for k, v in mat.items()}
            m.box(bone, name, (lo, y0, z0), (hi, y1, z1), mm)

    # -------------------------------------------------- chassis, caisson, plancher
    sym(body, "longeron", 0.45, 0.6, YC - 0.1, YC + 0.02, ZD0 + 0.04, ZC1 - 0.1, "darkiron")
    m.box(body, "caisson", (-XW + 0.02, YC, ZC0 + 0.02), (XW - 0.02, YF, ZC1 - 0.02),
          {"all": "darkiron", "up": "floor"})
    sym(body, "plinthe", XW - 0.02, XW + 0.05, YC + 0.02, 1.52, ZC0, ZC1, {"all": "ironriv", "up": "iron"})

    # -------------------------------------------------- parois d'acier, fenetres, embleme
    sym(body, "paroi", XW - 0.08, XW, YF, YE, ZC0, ZC1, {"all": "steel", "up": None})
    for (y0, y1) in ((YW0 - 0.08, YW0), (YW1, YW1 + 0.08), (YE - 0.12, YE)):
        sym(body, "bande", XW, XW + 0.05, y0, y1, ZC0, ZC1, "ironriv")
    for z in (-1.25, 1.38):
        sym(body, "montant", XW, XW + 0.07, 1.52, YE - 0.12, z - 0.06, z + 0.06, {"all": "darkiron", "out": "ironriv"})
    for (z0, z1) in WINS:
        sym(body, "glow_fenetre", XW, XW + 0.025, YW0, YW1, z0, z1, {"all": "darkiron", "out": "glow_window"})
        sym(body, "cadre_fen", XW, XW + 0.05, YW0, YW1, z0 - 0.05, z0, "iron")
        sym(body, "cadre_fen", XW, XW + 0.05, YW0, YW1, z1, z1 + 0.05, "iron")
        for k in (1, 2):
            z = z0 + (z1 - z0) * k / 3
            sym(body, "barreau", XW + 0.025, XW + 0.045, YW0, YW1, z - 0.015, z + 0.015, "darkiron")
    for sx, face in ((-1, "west"), (1, "east")):
        L.plaque(m, body, (sx * (XW + 0.05), 1.7, 0.08), 0.44, 0.62, face, "emblem_steel", thick=0.1)
    # facade de bois ferre, guichet grillage
    m.box(body, "paroi_av", (-XW + 0.08, YF, ZC0), (XW - 0.08, YE, ZC0 + 0.08), {"all": "dplanks_v", "up": None})
    for (y0, y1) in ((YF, YF + 0.1), (YE - 0.12, YE)):
        m.box(body, "bande_av", (-XW + 0.06, y0, ZC0 - 0.04), (XW - 0.06, y1, ZC0), "ironriv")
    for x in (-0.62, 0.62):
        m.box(body, "penture_av", (x - 0.05, YF + 0.1, ZC0 - 0.03), (x + 0.05, YE - 0.12, ZC0), "strap")
    m.box(body, "glow_guichet", (-0.24, 2.36, ZC0 - 0.02), (0.24, 2.62, ZC0), {"all": "darkiron", "north": "glow_window"})
    for (x0, x1, y0, y1) in ((-0.29, 0.29, 2.31, 2.36), (-0.29, 0.29, 2.62, 2.67), (-0.29, -0.24, 2.36, 2.62),
                             (0.24, 0.29, 2.36, 2.62)):
        m.box(body, "cadre_guichet", (x0, y0, ZC0 - 0.05), (x1, y1, ZC0), "iron")
    for x in (-0.08, 0.08):
        m.box(body, "barreau", (x - 0.015, 2.36, ZC0 - 0.04), (x + 0.015, 2.62, ZC0 - 0.02), "darkiron")
    # arriere : porte a deux battants, feuillards, cadenas
    m.box(body, "paroi_ar", (-XW + 0.08, YF, ZC1 - 0.08), (XW - 0.08, YE, ZC1), {"all": "steel", "up": None})
    for (y0, y1) in ((YF, YF + 0.1), (YE - 0.12, YE)):
        m.box(body, "bande_ar", (-XW + 0.06, y0, ZC1), (XW - 0.06, y1, ZC1 + 0.04), "ironriv")
    for (x0, x1) in ((-0.46, -0.01), (0.01, 0.46)):
        m.box(body, "porte_ar", (x0, YF + 0.1, ZC1), (x1, 2.72, ZC1 + 0.03), {"all": "darkiron", "south": "door"})
    for y in (1.8, 2.4):
        m.box(body, "feuillard_porte", (-0.5, y, ZC1 + 0.03), (0.5, y + 0.07, ZC1 + 0.06), "ironriv")
    m.box(body, "cadenas", (-0.07, 2.02, ZC1 + 0.03), (0.07, 2.16, ZC1 + 0.09), "gold")
    m.box(body, "cadenas_anse", (-0.04, 2.16, ZC1 + 0.05), (0.04, 2.22, ZC1 + 0.07), "iron")
    # angles de fer
    for sx in (-1, 1):
        for (z0, z1) in ((ZC0 - 0.08, ZC0 + 0.06), (ZC1 - 0.06, ZC1 + 0.08)):
            lo, hi = sorted((sx * (XW - 0.06), sx * (XW + 0.09)))
            m.box(body, "angle", (lo, YC - 0.04, z0), (hi, YE, z1), "ironriv")

    # -------------------------------------------------- toit bombe de laiton, feuillards, cheminees, chaine
    m.box(body, "corniche", (-XW - 0.12, YE, ZC0 - 0.12), (XW + 0.12, YE + 0.1, ZC1 + 0.12), "ironriv")
    steps = [(XW + 0.04, YE + 0.1, YE + 0.24, 0.06), (XW - 0.18, YE + 0.24, YE + 0.38, 0.02),
             (XW - 0.46, YE + 0.38, YE + 0.52, -0.02), (XW - 0.76, YE + 0.52, YE + 0.62, -0.06)]
    for k, (w, y0, y1, dz) in enumerate(steps):
        m.box(body, "toit", (-w, y0, ZC0 - dz), (w, y1, ZC1 + dz), "brassplate")
    for z in (-1.1, -0.35, 0.4, 1.15):
        for k, (w, y0, y1, dz) in enumerate(steps):
            hw = 0.08 - 0.02 * k
            m.box(body, "feuillard_toit", (-w - 0.02, y0, z - hw), (w + 0.02, y1 + 0.02, z + hw), "ironriv")
    ytop = YE + 0.62
    for i, z in enumerate((-0.72, 0.78)):
        m.box(body, "cheminee_pied", (-0.13, ytop, z - 0.13), (0.13, ytop + 0.06, z + 0.13), "darkiron")
        m.box(body, "cheminee", (-0.09, ytop + 0.06, z - 0.09), (0.09, ytop + 0.32, z + 0.09), "iron")
        m.box(body, "cheminee_bague", (-0.11, ytop + 0.16, z - 0.11), (0.11, ytop + 0.2, z + 0.11), "brass")
        m.box(body, "cheminee_haut", (-0.12, ytop + 0.32, z - 0.12), (0.12, ytop + 0.38, z + 0.12), "copper")
        m.marker("smoke_%d" % i, (0.0, ytop + 0.42, z), body)
    for sx in (-1, 1):                              # gros coins de fer sur la corniche
        for z in (ZC0 - 0.02, ZC1 + 0.02):
            lo, hi = sorted((sx * (XW - 0.06), sx * (XW + 0.1)))
            m.box(body, "coin_toit", (lo, YE + 0.1, z - 0.08), (hi, YE + 0.3, z + 0.08), "ironriv")
    cx, cz = XW + 0.17, ZC1 + 0.17
    m.box(body, "anneau_chaine", (cx - 0.05, YE + 0.0, cz - 0.03), (cx + 0.05, YE + 0.1, cz + 0.03), "iron")
    L.chain(m, body, (cx, YE - 0.0, cz), (cx, YE - 0.55, cz), link=0.07, th=0.025)
    m.box(body, "crochet_chaine", (cx - 0.04, YE - 0.64, cz - 0.02), (cx + 0.04, YE - 0.55, cz + 0.02), "darkiron")

    # -------------------------------------------------- pont avant : banquette, caisses, fanal
    m.box(body, "pont", (-1.0, YD - 0.12, ZD0), (1.0, YD, ZC0 - 0.08), {"all": "beam", "up": "floor"})
    sym(body, "ridelle_pont", 0.92, 1.0, YD, YD + 0.14, ZD0 + 0.12, ZC0 - 0.12, "dbeam")
    m.box(body, "pare_choc", (-1.08, 1.0, ZD0 - 0.12), (1.08, YD, ZD0), {"all": "iron", "north": "ironriv"})
    for sx in (-1, 1):
        lo, hi = sorted((sx * 1.08, sx * 1.16))
        m.box(body, "embout_pc", (lo, 0.96, ZD0 - 0.14), (hi, YD + 0.04, ZD0 + 0.02), "gold")
        lo, hi = sorted((sx * 0.47, sx * 0.57))
        m.box(body, "console_pont", (lo, 1.04, ZD0 + 0.02), (hi, YD - 0.12, ZD0 + 0.42), "darkiron")
    for x in (-0.6, 0.0, 0.6):
        m.box(body, "plaque_pc", (x - 0.15, 1.05, ZD0 - 0.14), (x + 0.15, 1.3, ZD0 - 0.12),
              {"all": "gold", "north": "gearplate"})
    # banquette du conducteur contre la facade
    m.box(body, "coffre_banc", (-0.98, YD, -2.04), (0.08, 1.6, -1.68), "planks_v")
    L.bench(m, body, -0.98, 0.08, 1.76, -1.84, d=0.42, back=(0.3, 1), mat="dbeam", cushion="leather")
    # caisses arrimees et fanal pose
    L.crate(m, body, (0.6, YD + 0.21, -2.1), (0.42, 0.42, 0.42))
    L.crate(m, body, (0.58, YD + 0.42 + 0.14, -2.08), (0.28, 0.28, 0.28), yaw=12)
    L.crate(m, body, (0.25, YD + 0.16, -2.58), (0.32, 0.32, 0.32))
    L.crate(m, body, (-0.3, YD + 0.13, -2.6), (0.26, 0.26, 0.26), yaw=-8)
    L.barrel(m, body, (0.74, YD + 0.16, -2.6), 0.12, 0.32)
    fx, fz = -0.72, -2.56
    m.box(body, "fanal_socle", (fx - 0.13, YD, fz - 0.13), (fx + 0.13, YD + 0.05, fz + 0.13), "darkiron")
    m.box(body, "glow_fanal", (fx - 0.1, YD + 0.05, fz - 0.1), (fx + 0.1, YD + 0.31, fz + 0.1),
          {"all": "glow_lantern", "up": "glow_flame"})
    for sx in (-1, 1):
        for sz in (-1, 1):
            m.box(body, "fanal_montant", (fx + sx * 0.1 - 0.025, YD + 0.05, fz + sz * 0.1 - 0.025),
                  (fx + sx * 0.1 + 0.025, YD + 0.31, fz + sz * 0.1 + 0.025), "darkiron")
    m.box(body, "fanal_chapeau", (fx - 0.14, YD + 0.31, fz - 0.14), (fx + 0.14, YD + 0.37, fz + 0.14), "iron")
    m.box(body, "fanal_anse", (fx - 0.04, YD + 0.37, fz - 0.04), (fx + 0.04, YD + 0.43, fz + 0.04), "iron")

    # -------------------------------------------------- lanternes : deux aux angles avant, une devant la facade
    hooks = []
    for sx in (-1, 1):
        hook = np.array([sx * (XW + 0.3), YE - 0.05, ZC0 - 0.27])
        m.beam(body, "potence", (sx * (XW + 0.02), YE + 0.02, ZC0 - 0.04), hook + [0, 0.04, 0], 0.05, 0.05,
               "darkiron")
        m.box(body, "potence_bout", hook + [-0.04, 0.0, -0.04], hook + [0.04, 0.08, 0.04], "gold")
        hooks.append((hook, 0.3, 0.34))
    hook = np.array([0.45, 2.66, ZC0 - 0.5])
    m.box(body, "potence", (0.42, 2.66, ZC0 - 0.54), (0.48, 2.72, ZC0 - 0.04), "darkiron")
    m.box(body, "potence_pied", (0.38, 2.58, ZC0 - 0.1), (0.52, 2.74, ZC0 - 0.04), "ironriv")
    m.box(body, "potence_bout", hook + [-0.04, 0.0, -0.08], hook + [0.04, 0.08, -0.04], "gold")
    hooks.append((hook, 0.26, 0.3))
    for i, (hk, w, gh) in enumerate(hooks):
        L.lantern(m, body, i, hk, w=w, gh=gh, drop=0.0)

    # -------------------------------------------------- avant-train tournant, train arriere
    steer = m.bone("steer_front", root, (0, R, ZF))
    m.box(steer, "essieu_av", (-0.95, R - 0.07, ZF - 0.07), (0.95, R + 0.07, ZF + 0.07), "darkiron")
    m.box(steer, "sellette", (-0.66, R + 0.07, ZF - 0.12), (0.66, 1.1, ZF + 0.12), "dbeam")
    m.cbox(steer, "rond", (0, 1.14, ZF), (0.8, 0.06, 0.8), "brass")
    m.cbox(steer, "rond", (0, 1.14, ZF), (0.79, 0.055, 0.79), "brass", rot=(0, 45, 0))
    for sx in (-1, 1):
        m.box(steer, "ressort_av", (sx * 0.76 - 0.06, R + 0.07, ZF - 0.4), (sx * 0.76 + 0.06, R + 0.11, ZF + 0.4),
              "iron")
        m.box(steer, "ressort_av", (sx * 0.76 - 0.05, R + 0.11, ZF - 0.26), (sx * 0.76 + 0.05, R + 0.15, ZF + 0.26),
              "iron")
        L.wheel(m, steer, "wheel_f" + ("r" if sx > 0 else "l"), (sx * WX, R, ZF), R, width=WW, n_rim=12, spokes=8,
                rim_h=0.19, hub_s=0.44, side=sx, spoke_w=0.1)
    m.box(root, "essieu_ar", (-0.95, R - 0.07, ZR - 0.07), (0.95, R + 0.07, ZR + 0.07), "darkiron")
    for sx in (-1, 1):
        for k, w in enumerate((0.9, 0.66, 0.42)):
            sym(body, "lame_ar", 0.46, 0.6, R + 0.07 + 0.04 * k, R + 0.11 + 0.04 * k, ZR - w / 2, ZR + w / 2, "iron",
                side=(sx,))
            sym(body, "lame_ar", 0.46, 0.6, YC - 0.2 - 0.04 * k, YC - 0.16 - 0.04 * k, ZR - w / 2, ZR + w / 2,
                "iron", side=(sx,))
        sym(body, "jumelle", 0.47, 0.59, R + 0.19, YC - 0.28, ZR - 0.06, ZR + 0.06, "ironriv", side=(sx,))
        sym(body, "bride_ar", 0.44, 0.62, YC - 0.16, YC - 0.1, ZR - 0.1, ZR + 0.1, "darkiron", side=(sx,))
        L.wheel(m, root, "wheel_b" + ("r" if sx > 0 else "l"), (sx * WX, R, ZR), R, width=WW, n_rim=12, spokes=8,
                rim_h=0.19, hub_s=0.44, side=sx, spoke_w=0.1)

    # -------------------------------------------------- lourds brancards vers le triceratops
    zv = ZD0 + 0.18
    m.box(body, "cheville", (-0.045, 0.97, zv - 0.045), (0.045, YD - 0.12, zv + 0.045), "iron")
    shaft = m.bone("shaft", body, (0, 0.91, zv))
    m.box(shaft, "volee", (-1.0, 0.84, zv - 0.07), (1.0, 0.97, zv + 0.07), "dbeam")
    tipz = HITCH[2] - 1.0
    for sx in (-1, 1):
        a = np.array([sx * 0.93, 0.91, zv])
        b = np.array([sx * 1.04, 1.12, tipz])
        m.beam(shaft, "brancard", a, b, 0.15, 0.16, "lbeam")
        m.box(shaft, "bout", (b[0] - 0.1, b[1] - 0.1, b[2] - 0.12), (b[0] + 0.1, b[1] + 0.1, b[2] + 0.04), "gold")
        for t in (0.25, 0.5, 0.75):
            p = a + (b - a) * t
            m.box(shaft, "frette", (p[0] - 0.1, p[1] - 0.1, p[2] - 0.045), (p[0] + 0.1, p[1] + 0.1, p[2] + 0.045),
                  "ironriv")
        lo, hi = sorted((sx * 1.0, sx * 1.05))
        m.box(shaft, "embout_volee", (lo, 0.82, zv - 0.09), (hi, 0.99, zv + 0.09), "gold")
    m.marker("hitch_0", HITCH, root)

    # -------------------------------------------------- banquettes interieures et places
    yb = YF + 0.3
    for sx in (-1, 1):
        lo, hi = sorted((sx * (XW - 0.08), sx * (XW - 0.52)))
        m.box(body, "banquette", (lo, YF, -1.3), (hi, yb, 1.6), {"all": "dbeam", "up": "planks"})
        lo, hi = sorted((sx * (XW - 0.1), sx * (XW - 0.5)))
        m.box(body, "coussin", (lo, yb, -1.27), (hi, yb + 0.06, 1.57), "redcloth")
    m.marker("seat_0", (-0.45, 1.76, -1.84), body)
    for i, (x, z, ry) in enumerate(((-0.8, -0.6, -90.0), (-0.8, 0.8, -90.0), (0.8, -0.6, 90.0), (0.8, 0.8, 90.0))):
        s = m.marker("seat_%d" % (i + 1), (x, yb + 0.06, z), body)
        s.rot = (0.0, ry, 0.0)
    return m


FICHE = {
    "id": MID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + MID,
    "taille": [2.6, 3.5],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 1.8, "course": 4.5, "acceleration": 1.4, "virage": 2.6, "recul": 0.9},
    "pas_hauteur": 1.0,
    "places": 5,
    "camera": {"distance": 11.0, "hauteur": 3.8},
    "sons": {"pas": "medievalships:vehicle.caravan.wheels_slow_loop", "cri": "medievalships:vehicle.chain.clank",
             "souffle": "medievalships:vehicle.steam.hiss", "meca": "medievalships:vehicle.metal.pressure_groan"},
    "attelage": {"animal": "triceratops_mecanique", "nombre": 1, "positions": [list(HITCH)]},
    "fumee": "vapeur",
}

WHEELS = ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]
LANTERNS = ["lantern_%d" % i for i in range(3)]
REQUIRED = ["root", "body", "steer_front", "shaft", "hitch_0", "smoke_0", "smoke_1", "glow_0"] + \
    ["seat_%d" % i for i in range(5)] + WHEELS + LANTERNS


def cams():
    t = (0.0, 1.7, -0.3)
    return {
        "ref": L.cam_eye(38, 10.0, 1.3, 4.4, center=(0.0, -0.5), fov=42),
        "views": [
            ("Profil gauche", L.cam(90, 4, 15, t, fov=30)),
            ("Face avant", L.cam(0, 8, 14, t, fov=30)),
            ("Arrière", L.cam(180, 10, 13, t, fov=30)),
            ("Trois-quarts arrière droit", L.cam(-140, 18, 14, t, fov=30)),
            ("Dessus", L.cam(90, 80, 16, t, fov=30)),
        ],
    }


def poses():
    c = L.cam(40, 16, 14, (0, 1.6, -0.6), fov=32)
    return [
        ("Avant-train +30°, brancards +15°", {"steer_front": (0, 30, 0), "shaft": (0, 15, 0)}, c),
        ("Caisse roulis 4° / tangage 3°, lanternes 20°", {"body": (3, 0, 4), "lantern_0": (20, 0, 0),
                                                         "lantern_1": (20, 0, 0), "lantern_2": (0, 0, 20)}, c),
    ]


def checks():
    out = []
    for a in (-30, 30):
        out.append(("braquage %+d" % a, {"steer_front": (0, a, 0)}, ["steer_front"], []))
    for yaw in (-15, 15):
        for pitch in (-10, 10):
            out.append(("brancards lacet %+d tangage %+d" % (yaw, pitch), {"shaft": (pitch, yaw, 0)}, ["shaft"], []))
    for rx, rz in ((3, 4), (-3, -4), (3, -4), (-3, 4)):
        out.append(("caisse %+d / %+d" % (rx, rz), {"body": (rx, 0, rz)}, ["body"], ["essieu"]))
    for a in (-25, 25):
        out.append(("lanternes tangage %+d" % a, {ln: (a, 0, 0) for ln in LANTERNS}, LANTERNS, []))
        out.append(("lanternes roulis %+d" % a, {ln: (0, 0, a) for ln in LANTERNS}, LANTERNS, []))
    for a in (-1, 1):   # virage : avant-train et brancards tournent dans le meme sens
        out.append(("braquage %+d et brancards %+d" % (30 * a, 15 * a),
                    {"steer_front": (0, 30 * a, 0), "shaft": (0, 15 * a, 0)}, ["shaft"], []))
    return out


def main():
    m = build()
    return L.write_all(m, FICHE, cams(), "15_fourgon_blinde.png", REQUIRED, WHEELS, poses(), checks=checks())


if __name__ == "__main__":
    main()
