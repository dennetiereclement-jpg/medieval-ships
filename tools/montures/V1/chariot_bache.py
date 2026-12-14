"""Monture 12 -- CHARIOT BACHE (1.50.0, equipe V1) : grande bache beige en gradins tendue sur trois arceaux de bois
sombre cloutes d'or, cadre de bois a l'avant sous l'auvent de la bache, caisse basse de bois sombre a ferrures de
laiton, marchandises arrimees sous la bache (caisses, tonneaux, sacs), pont avant a quatre lanternes allumees, gros
pare-choc, quatre roues a jante de fer boulonnee et moyeu de laiton ; roues avant directrices sur fusees (chacune
dans son steer_*), passages de roue sous la caisse pour qu'elles braquent sans rien traverser ; embleme au lion PEINT
sur la bache des deux cotes (pas de banniere pendante).
1.54.11 (V1k, revue A2j) : quatre lanternes separees par un jour (au lieu de six jointives), flancs de bache dans une
matiere a part plus claire et plus saturee, interieur de la bache ombre (l'ouverture avant ne s'eclaire plus).

Attelage : 1 chameau_vapeur entre les brancards (hitch_0). Places : 4 (seat_0 et seat_1 sur la banquette du
cocher, seat_2 et seat_3 sur les banquettes laterales sous la bache).
Usage : python3 tools/montures/V1/chariot_bache.py"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vlib as L  # noqa: E402
import vtex  # noqa: E402

MID = "chariot_bache"
# 1.54.8 (V1h) : teinte en jeu par grande zone (tools/montures/teinte_jeu.py, cap moyen), la moitié de l'écart à la photo
# au-delà de 20 %, zones stables d'au moins 5 % : corps S 1,28 (roues, siège et métal : mesure instable)
GAINS_JEU = {"corps": (1.0, 1.141)}
# 1.54.11 (V1k, revue A2j) : teintes par matiere. Flancs de bache (faces est et ouest, « canvas@flanc ») : en jeu luma 98
# et sat 0,20 contre 164 et 0,41 sur la photo ; luma x1,4 voulue, mais la lumiere des entites ne donne que 0,50 a 0,74
# aux faces est et ouest : plafond a 170 en jeu au cap le plus clair, soit un albedo de 230 (gain 1,12), sat x1,6.
# Interieur (canvas_in : faces interieures des flancs, de la voute, des pignons et du fond, panneau ombre_av) : luma x0,45
# (ouverture avant en jeu a 88 contre 46 sur la photo).
GAINS_MATIERE = {"@flanc": (1.12, 1.141 * 1.6), "canvas_in": (0.45, 1.141)}
R = 0.56                    # rayon des roues
ZF, ZR = -1.1, 1.15         # essieux avant et arriere
WX = 1.08                   # plan median des roues
WW = 0.26                   # largeur des roues
FL = 0.95                   # dessus du plancher
YB = 1.4                    # haut de la caisse basse
XB = 0.88                   # flancs de la caisse
XN = 0.62                   # flancs etroits au-dessus des roues avant (passage de roue)
ZWF, ZW = -1.78, -0.42      # passage de roue avant (les roues avant braquent dedans)
ZB1 = 1.8                   # fond de caisse (face interieure du panneau arriere)
ZD0, YD = -2.32, 1.1        # avant et dessus du pont avant
HITCH = (0.0, 0.0, -4.2)
CZ0, CZ1 = -2.6, 1.9        # longueur de la bache (1.53 : en auvent au-dessus des lanternes, comme sur la photo)
CZP = -2.2                  # poteaux d'angle de l'avant (sous l'auvent)
YW0, YW1 = 1.85, 2.72       # flancs droits de la bache
XC = 1.12                   # face exterieure des flancs de bache
RISE = 0.6                  # 1.50.2 : voute de la bache en 7 troncons tournes (sommet exterieur a 3,32)
NARC = 7
BOWS = (-0.85, 0.35, 1.3)
TB = 0.07                   # epaisseur des arceaux


def bow(m, bone, z):
    """Arceau de bois sombre cloute : montant droit puis voute en NARC troncons tournes, posee sur la bache (sa face
    interieure entre dans la toile : pas de faces confondues)."""
    z0, z1 = z - 0.1, z + 0.1
    for sx in (-1, 1):
        lo, hi = sorted((sx * XC, sx * (XC + TB)))
        m.box(bone, "arceau_v", (lo, YW0, z0), (hi, YW1, z1), "dstrap")
        for yy in (2.05, 2.45):
            lo, hi = sorted((sx * (XC + TB), sx * (XC + TB + 0.03)))
            m.box(bone, "clou", (lo, yy - 0.04, z - 0.04), (hi, yy + 0.04, z + 0.04), "gold")
    L.arch(m, bone, "arceau", XC + TB, YW1, RISE + TB, z0, z1, NARC, TB + 0.012, "dstrap", ext=0.03)
    y4 = YW1 + RISE + TB
    m.box(bone, "clou", (-0.04, y4, z - 0.04), (0.04, y4 + 0.03, z + 0.04), "gold")


def build():
    m = L.Model(MID, vtex.Atlas(12, extra=vtex.roues_bois("dore")))   # 1.54.10 (V1i) : roues de bois dore (photo 12)
    m.gains_jeu = GAINS_JEU
    m.gains_matiere = GAINS_MATIERE
    root = m.root
    body = m.bone("body", root, (0, FL, 0))

    def sym(bone, name, xa, xb, y0, y1, z0, z1, mat):
        """Boite en double, a gauche et a droite (xa, xb > 0 cote droit)."""
        for sx in (-1, 1):
            lo, hi = sorted((sx * xa, sx * xb))
            mm = mat
            if isinstance(mat, dict):
                mm = {(("east" if sx > 0 else "west") if k == "out" else
                       ("west" if sx > 0 else "east") if k == "in" else k): v for k, v in mat.items()}
            m.box(bone, name, (lo, y0, z0), (hi, y1, z1), mm)

    # -------------------------------------------------- chassis, plancher
    sym(body, "longeron", 0.41, 0.55, FL - 0.26, FL - 0.12, ZD0 + 0.02, ZB1, "dbeam")
    for z in (ZD0 + 0.2, ZW + 0.06, 0.4, ZB1 - 0.1):
        m.box(body, "traverse", (-0.52, FL - 0.28, z - 0.06), (0.52, FL - 0.12, z + 0.06), "dbeam")
    m.box(body, "plancher_av", (-XN + 0.06, FL - 0.12, ZWF), (XN - 0.06, FL, ZW), {"all": "dplanks", "up": "floor"})
    m.box(body, "plancher", (-XB + 0.08, FL - 0.12, ZW), (XB - 0.08, FL, ZB1), {"all": "dplanks", "up": "floor"})

    # -------------------------------------------------- caisse basse
    sym(body, "flanc", XB - 0.08, XB, FL - 0.24, YB, ZW, ZB1, {"all": "dplanks", "up": None})
    sym(body, "lisse_basse", XB - 0.11, XB - 0.02, FL - 0.3, FL - 0.2, ZW - 0.02, ZB1 + 0.1, "dbeam")
    # passage de roue avant : paroi interieure etroite, coffre au-dessus de la roue
    yw = 2 * R + 0.04
    sym(body, "paroi_pr", XN - 0.06, XN, FL - 0.24, yw, ZWF, ZW, {"all": "dplanks", "up": None})
    sym(body, "coffre_pr", XN - 0.06, XB, yw, YB, ZWF, ZW, {"all": "dplanks", "up": None})
    sym(body, "arc_pr", XB - 0.02, XB + 0.03, yw - 0.03, yw + 0.05, ZWF - 0.02, ZW, "strap")
    sym(body, "lisse_haute", XB - 0.075, XB + 0.075, YB, YB + 0.08, ZWF - 0.02, ZB1 + 0.1, "dstrap")   # 1.53 : clous d'or
    sym(body, "galon", XB, XB + 0.02, 1.06, 1.11, ZW + 0.06, ZB1 - 0.04, "trim")
    for z in (-0.1, 0.9):
        sym(body, "decor", XB, XB + 0.025, 1.14, 1.36, z - 0.12, z + 0.12, {"all": "gold", "out": "gearplate"})
    sym(body, "decor_pr", XB, XB + 0.025, yw + 0.09, YB - 0.01, -1.3, -0.9, "brass")
    # ranchers, haute ridelle de planches sombres (l'habitacle est clos sous la bache), sabliere sous la bache
    ysa = YW0 - 0.08
    for z in BOWS + (ZB1 - 0.06,):
        sym(body, "rancher", XB - 0.04, XB + 0.08, YB + 0.08, ysa, z - 0.06, z + 0.06, "dstrap")
    sym(body, "ridelle", XB - 0.08, XB - 0.04, YB + 0.08, ysa, CZP + 0.56, ZB1, "dplanks")
    sym(body, "sabliere", XB - 0.08, XC - 0.06, ysa, YW0, CZ0 + 0.05, CZ1, "dstrap")
    # tablette exterieure et marchandises arrimees sous la bache
    sym(body, "tablette", XB + 0.075, 1.2, YB, YB + 0.08, ZWF + 0.12, ZB1 + 0.05, "beam")
    for z in (-0.3, 0.3):
        sym(body, "console", XB + 0.03, XB + 0.15, YB - 0.2, YB, z - 0.05, z + 0.05, "dbeam")
    yc = YB + 0.08
    hmax = ysa - yc - 0.01
    cargo = [("crate", -1.45, 0.17, hmax, 0.36), ("barrel", -1.05, 0.085, hmax - 0.02, 0.0),
             ("crate", -0.5, 0.16, 0.22, 0.3), ("sack", -0.22, 0.15, 0.18, 0.22), ("crate", 0.06, 0.17, hmax, 0.3),
             ("barrel", 0.72, 0.085, hmax - 0.02, 0.0), ("crate", 1.02, 0.17, hmax, 0.32),
             ("sack", 1.6, 0.14, 0.2, 0.3)]
    for sx in (-1, 1):
        for (kind, z, w, h, d) in cargo:
            xc = sx * (XB + 0.08 + 0.005 + (w if kind != "barrel" else w * 1.7) / 2)
            if kind == "crate":
                L.crate(m, body, (xc, yc + h / 2, z), (w, h, d))
            elif kind == "barrel":
                L.barrel(m, body, (xc, yc + h / 2, z), w, h)
            else:
                L.sack(m, body, (xc - w / 2, yc, z - d / 2), (xc + w / 2, yc + h, z + d / 2))
    m.box(body, "arriere", (-XB, FL - 0.24, ZB1), (XB, YB, ZB1 + 0.08), "dplanks")
    m.box(body, "galon_ar", (-0.84, 1.06, ZB1 + 0.08), (0.84, 1.11, ZB1 + 0.1), "trim")
    for x in (-0.5, 0.5):
        m.box(body, "penture_ar", (x - 0.05, FL - 0.2, ZB1 + 0.08), (x + 0.05, YB - 0.04, ZB1 + 0.13), "strap")
    m.box(body, "lisse_ar", (-XB + 0.075, YB, ZB1), (XB - 0.075, YB + 0.08, ZB1 + 0.1), "beam")
    m.box(body, "ridelle_ar", (-XB + 0.08, YB + 0.08, ZB1), (XB - 0.08, ysa, ZB1 + 0.04), "dplanks")
    # interieur : banquettes laterales des passagers, cargaison au fond
    sym(body, "banc_lat", 0.44, XB - 0.08, FL, 1.27, -0.3, 1.0, {"all": "planks_v", "up": "beam"})
    sym(body, "coussin_lat", 0.47, XB - 0.1, 1.27, 1.35, -0.26, 0.96, "cushion")
    L.crate(m, body, (-0.42, FL + 0.25, 1.48), (0.6, 0.5, 0.6))
    L.crate(m, body, (0.42, FL + 0.22, 1.5), (0.5, 0.44, 0.5))
    L.barrel(m, body, (0.0, FL + 0.28, 1.56), 0.15, 0.56)
    L.sack(m, body, (0.24, FL + 0.44, 1.33), (0.62, FL + 0.66, 1.68))

    # -------------------------------------------------- bache en gradins, arceaux, cadre avant
    sym(body, "bache_flanc", XC - 0.06, XC, YW0, YW1, CZ0, CZ1, {"all": "canvas", "out": "canvas@flanc",
                                                                 "in": "canvas_in"})
    # 1.50.2 : voute en NARC laies tournees (plus de gradins), pignons avant et arriere en bandes
    L.arch(m, body, "bache", XC, YW1, RISE, CZ0 - 0.02, CZ1 + 0.02, NARC, 0.06, {"all": "canvas", "down": "canvas_in"})
    L.arch_gable(m, body, "bache_pignon", XC, YW1, RISE, CZ0, CZ0 + 0.06, 0.06, {"all": "canvas", "south": "canvas_in"})
    L.arch_gable(m, body, "bache_pignon", XC, YW1, RISE, CZ1 - 0.06, CZ1, 0.06, {"all": "canvas", "north": "canvas_in"})
    m.box(body, "bache_fond", (-XC + 0.06, YW0, CZ1 - 0.06), (XC - 0.06, YW1, CZ1),
          {"all": "canvas", "north": "canvas_in"})
    for z in (CZ0 + 0.1,) + BOWS:
        bow(m, body, z)
    # embleme au lion peint sur la bache, des deux cotes, entre les deux premiers arceaux
    ze = (BOWS[0] + BOWS[1]) / 2
    sym(body, "embleme_bache", XC, XC + 0.02, 1.93, 2.68, ze - 0.37, ze + 0.37, {"all": "canvas@flanc",
                                                                                  "out": "emblem_canvas@flanc"})
    # 1.53.5 (revue en jeu) : le meme lion peint au milieu du fond de la bache, que le cocher voit en vue de pilotage
    # (le fond etait une grande toile nue qui remplissait l'ecran)
    m.box(body, "embleme_bache_ar", (-0.37, 1.93, CZ1), (0.37, 2.68, CZ1 + 0.02), {"all": "canvas",
                                                                                   "south": "emblem_canvas"})
    # medaillon dore en haut de la face avant de la bache
    m.box(body, "medaillon", (-0.15, 2.97, CZ0 - 0.03), (0.15, 3.18, CZ0), {"all": "gold", "north": "medallion"})
    # cadre de bois en retrait sous l'auvent : poteaux, linteau, cle doree, joues
    za = CZP + 0.48
    sym(body, "cadre_pot", 0.72, 0.88, YB + 0.08, YW1 - 0.06, za - 0.08, za + 0.08, "beam")
    for y in (1.6, 2.26):
        sym(body, "cadre_bague", 0.7, 0.9, y, y + 0.07, za - 0.1, za + 0.1, "gold")
    sym(body, "cadre_jouee", 0.88, XC - 0.08, ysa - 0.3, YW1 - 0.06, za - 0.05, za + 0.05, "dplanks_v")
    m.box(body, "cadre_linteau", (-0.72, YW1 - 0.2, za - 0.1), (0.72, YW1 - 0.06, za + 0.1), "beam")
    m.box(body, "cadre_cle", (-0.12, YW1 - 0.24, za - 0.13), (0.12, YW1 - 0.06, za - 0.1), "gold")
    for x in (-0.42, 0.42):
        m.box(body, "cadre_volute", (x - 0.1, YW1 - 0.17, za - 0.125), (x + 0.1, YW1 - 0.09, za - 0.1), "gold")
    m.box(body, "ombre_av", (-XB + 0.09, YB + 0.02, -1.0), (XB - 0.09, YW1 - 0.07, -0.98),
          {"all": None, "north": "canvas_in"})
    # rabats de toile roules de part et d'autre de l'ouverture (ondulent)
    for i, sx in enumerate((-1, 1)):
        cb = m.bone("cloth_%d" % i, body, (sx * 0.6, YW1 - 0.2, za + 0.12))
        lo, hi = sorted((sx * 0.48, sx * 0.7))
        m.box(cb, "rabat", (lo, 1.95, za + 0.1), (hi, YW1 - 0.2, za + 0.14), {"all": "canvas", "south": "canvas_in"})
        m.box(cb, "rabat_roule", (lo - 0.03, 1.88, za + 0.08), (hi + 0.03, 1.96, za + 0.16), "canvas")

    # -------------------------------------------------- pont avant, banquette du cocher, lanternes
    m.box(body, "pont", (-XB, FL - 0.24, ZD0), (XB, YD, ZWF), {"all": "dplanks", "up": "planks"})
    m.box(body, "pont_lisse", (-XB - 0.04, YD, ZD0 - 0.04), (XB + 0.04, YD + 0.06, ZD0 + 0.1), "beam")
    m.box(body, "pare_choc", (-1.0, 0.6, ZD0 - 0.2), (1.0, 0.86, ZD0), "beam")   # 1.50.2 : releve, les brancards passent dessous
    m.box(body, "pare_choc_fer", (-0.94, 0.64, ZD0 - 0.225), (0.94, 0.8, ZD0 - 0.2), "strap")
    sym(body, "embout_pc", 1.0, 1.12, 0.44, 0.88, ZD0 - 0.24, ZD0 + 0.04, "gold")
    sym(body, "coin_pont", XB - 0.05, XB + 0.05, FL - 0.27, YD - 0.03, ZD0 - 0.05, ZD0 + 0.05, "gold")
    m.box(body, "galon_pont", (-0.82, 1.0, ZD0 - 0.02), (0.82, 1.05, ZD0), "trim")
    bench_y = 1.62
    zb = -1.32
    m.box(body, "caisson_cocher", (-0.5, FL, zb - 0.2), (0.5, bench_y - 0.1, zb + 0.2), "planks_v")
    m.box(body, "banc_cocher", (-0.74, bench_y - 0.1, zb - 0.22), (0.74, bench_y - 0.04, zb + 0.22), "lbeam")
    m.box(body, "coussin_cocher", (-0.7, bench_y - 0.04, zb - 0.19), (0.7, bench_y + 0.03, zb + 0.18), "cushion")
    m.box(body, "dossier_cocher", (-0.7, bench_y + 0.03, zb + 0.18), (0.7, bench_y + 0.42, zb + 0.24), "beam")
    m.box(body, "repose_pieds", (-0.6, YD, -2.0), (0.6, YD + 0.1, -1.92), "beam")
    # traverse de tete sous le bord avant de la bache
    yr = ysa
    zr = CZ0
    m.box(body, "traverse_tete", (-XC + 0.06, yr, zr - 0.05), (XC - 0.06, YW0, zr + 0.05), "brassb")
    sym(body, "tete_bout", XC - 0.06, XC + 0.01, yr - 0.02, YW0, zr - 0.07, zr + 0.07, "gold")
    # poteaux d'angle de l'avant, du pont au plafond de la bache, bagues dorees
    sym(body, "poteau_av", 0.9, 1.04, YD + 0.06, YW1 - 0.06, CZP + 0.05, CZP + 0.19, "beam")
    for y in (1.3, 2.3):
        sym(body, "bague_av", 0.88, 1.06, y, y + 0.06, CZP + 0.03, CZP + 0.21, "gold")
    # 1.53 (photo) : grosses lanternes en rang sous l'auvent de la bache, pendues a la traverse de tete, assez loin
    # devant les poteaux pour se balancer librement. 1.54.11 (V1k, revue A2j) : quatre au pas de 9 px (centres a
    # x +-4,5 et +-13,5 px), 3,2 px de jour entre elles, comme sur la photo (six jointives se lisaient comme une grille) ;
    # verre de 0,355 (+18 % et non +25 %) : plus long, la goutte touchait la lisse du pont a 25 deg vers l'arriere
    yl, zl = yr, zr
    hooks = [(x, zl) for x in (-13.5 / 16, -4.5 / 16, 4.5 / 16, 13.5 / 16)]
    for i, (x, z) in enumerate(hooks):
        lb, top = L.lantern(m, body, i, (x, yl, z), w=0.26, gh=0.355, drop=0.0, ring=True, swing=i)   # 1.54.1 : pendule
        m.marker("smoke_%d" % i, top + [0, 0.04, 0], body)

    # -------------------------------------------------- trains et roues
    m.box(root, "essieu_av", (-0.82, R - 0.06, ZF - 0.06), (0.82, R + 0.06, ZF + 0.06), "darkiron")
    m.box(root, "essieu_ar", (-0.88, R - 0.06, ZR - 0.06), (0.88, R + 0.06, ZR + 0.06), "darkiron")
    for z in (ZF, ZR):
        # suspension : lames de ressort et brides (dans la caisse)
        sym(body, "lame", 0.42, 0.54, R + 0.06, R + 0.085, z - 0.42, z + 0.42, "iron")
        sym(body, "lame", 0.44, 0.52, R + 0.085, FL - 0.26, z - 0.28, z + 0.28, "iron")
        sym(body, "bride", 0.38, 0.58, R - 0.09, FL - 0.255, z - 0.09, z + 0.09, "ironriv")
    for sx in (-1, 1):
        # fusees directrices : la roue avant pivote sur son moyeu
        sd = "r" if sx > 0 else "l"
        st = m.bone("steer_f" + sd, root, (sx * WX, R, ZF))
        lo, hi = sorted((sx * 0.82, sx * 0.92))
        m.box(st, "fusee", (lo, R - 0.09, ZF - 0.09), (hi, R + 0.09, ZF + 0.09), "ironriv")
        L.wheel(m, st, "wheel_f" + sd, (sx * WX, R, ZF), R, width=WW, n_rim=10, spokes=6, rim_h=0.16, hub_s=0.4,
                side=sx, spoke_w=0.1)
        L.wheel(m, root, "wheel_b" + sd, (sx * WX, R, ZR), R, width=WW, n_rim=10, spokes=6, rim_h=0.16, hub_s=0.4,
                side=sx, spoke_w=0.1)

    # -------------------------------------------------- brancards vers le chameau (sous le pare-choc)
    zv = ZD0 + 0.06                                   # volee : traverse des brancards, pivot sur la cheville
    m.box(body, "cheville", (-0.04, 0.42, zv - 0.04), (0.04, FL - 0.24, zv + 0.04), "iron")
    m.box(body, "plaque_cheville", (-0.1, FL - 0.3, zv - 0.1), (0.1, FL - 0.24, zv + 0.1), "ironriv")
    shaft = m.bone("shaft", body, (0, 0.36, zv))
    m.box(shaft, "volee", (-0.6, 0.3, zv - 0.06), (0.6, 0.42, zv + 0.06), "beam")   # 1.50.1 : brancards ecartes
    tipz = HITCH[2] - 0.8
    for sx in (-1, 1):
        a = np.array([sx * 0.5, 0.36, zv])
        b = np.array([sx * 1.0, 1.24, tipz])    # les sacoches du chameau passent au large
        at = L.bent_beam(m, shaft, "brancard", a, b, (0, -0.14, 0), 0.12, 0.13, "lbeam")  # 1.50.2 : cintres, bas sous le pare-choc
        m.box(shaft, "bout", (b[0] - 0.08, b[1] - 0.08, b[2] - 0.1), (b[0] + 0.08, b[1] + 0.08, b[2] + 0.03), "gold")
        for t in (0.5, 0.78):              # 1.50.1 : frettes hors de la zone des sacoches
            p = at(t)
            m.box(shaft, "frette", (p[0] - 0.08, p[1] - 0.08, p[2] - 0.04), (p[0] + 0.08, p[1] + 0.08, p[2] + 0.04),
                  "iron")
        lo, hi = sorted((sx * 0.6, sx * 0.64))
        m.box(shaft, "embout_volee", (lo, 0.28, zv - 0.08), (hi, 0.44, zv + 0.08), "gold")
    pal = at(0.1)       # 1.50.1 : recule, sous la queue du chameau ; 1.53 : encore, hors de portee des pattes arriere
    m.box(shaft, "palonnier", (-0.66, pal[1] - 0.06, pal[2] - 0.06), (0.66, pal[1] + 0.06, pal[2] + 0.06), "beam")
    m.marker("hitch_0", HITCH, root)

    # -------------------------------------------------- places
    m.marker("seat_0", (-0.36, bench_y + 0.03, zb), body)
    m.marker("seat_1", (0.36, bench_y + 0.03, zb), body)
    s2 = m.marker("seat_2", (-0.62, 1.35, 0.05), body)
    s2.rot = (0.0, -90.0, 0.0)
    s3 = m.marker("seat_3", (0.62, 1.35, 0.6), body)
    s3.rot = (0.0, 90.0, 0.0)
    L.round_posts(m, ('poteau_av',))                    # 1.50.3 : montants d'angle en quart de rond
    for sx in (-1, 1):                                  # bas de caisse galbe
        L.galbe(m, body, "galbe", XB, FL - 0.3, ZW + 0.02, ZB1 + 0.06, sx, "dplanks", h=0.28, out=0.02, tuck=0.1)
    L.bevel(m, ("lisse_basse",), axis="z")
    return m


FICHE = {
    "id": MID,
    "sorte": "attele",
    "modele": "medievalships:montures/" + MID,
    "taille": [2.6, 3.4],
    "echelle": 1.0,
    "allure": "roues",
    "vitesse": {"pas": 2.4, "course": 6.5, "acceleration": 2.2, "virage": 3.6, "recul": 1.2},
    "pas_hauteur": 1.0,
    "places": 4,
    "camera": {"distance": 9.0, "hauteur": 3.4},
    "sons": {"pas": "medievalships:vehicle.caravan.wheels_slow_loop", "cri": "medievalships:vehicle.caravan.fabric",
             "souffle": "medievalships:vehicle.caravan.harness_jingle", "meca": "medievalships:vehicle.caravan.luggage"},
    "attelage": {"animal": "chameau_vapeur", "nombre": 1, "positions": [list(HITCH)]},
}

WHEELS = ["wheel_fl", "wheel_fr", "wheel_bl", "wheel_br"]
REQUIRED = ["root", "body", "seat_0", "seat_1", "seat_2", "seat_3", "steer_fl", "steer_fr", "shaft", "hitch_0",
            "lantern_0", "glow_0", "smoke_0", "cloth_0"] + WHEELS


def cams():
    t = (0.0, 1.6, -0.2)
    return {
        "ref": L.cam_eye(50, 8.8, 2.1, 1.5, center=(0.0, -0.4), fov=40),     # 1.53 : angle de la photo
        "views": [
            ("Profil gauche", L.cam(90, 4, 14, t, fov=30)),
            ("Face avant", L.cam(0, 8, 13, t, fov=30)),
            ("Arrière", L.cam(180, 10, 12, t, fov=30)),
            ("Trois-quarts arrière droit", L.cam(-140, 18, 13, t, fov=30)),
            ("Dessus", L.cam(90, 80, 15, t, fov=30)),
        ],
    }


def poses():
    c = L.cam(40, 14, 12, (0, 1.2, -0.8), fov=32)
    lo = L.cam(25, -12, 9, (0, 0.9, -1.2), fov=36)
    return [
        ("Braquage 30° à gauche, roues tournées", {"steer_fl": (0, 30, 0), "steer_fr": (0, 30, 0),
                                                  "wheel_fl": (40, 0, 0), "wheel_bl": (40, 0, 0),
                                                  "lantern_0": (20, 0, 20), "lantern_3": (-20, 0, -20)}, c),
        ("Braquage 30° à droite (vu de dessous)", {"steer_fl": (0, -30, 0), "steer_fr": (0, -30, 0),
                                                   "shaft": (0, -15, 0)}, lo),
        ("Caisse en roulis 6° / tangage 4°, rabats", {"body": (4, 0, 6), "cloth_0": (12, 0, 0),
                                                      "cloth_1": (-12, 0, 0)}, c),
    ]


LANTERNS = ["lantern_%d" % i for i in range(4)]
SWINGS = ["swing_%d" % i for i in range(4)]   # 1.54.1 : une par lanterne (1.54.11 : quatre)


def checks():
    """Poses extremes que le socle peut jouer : rien ne doit traverser."""
    out = []
    for a in (-30, 30):
        out.append(("braquage %+d" % a, {"steer_fl": (0, a, 0), "steer_fr": (0, a, 0)}, ["steer_fl", "steer_fr"],
                    ["essieu_av"]))
    for yaw in (-15, 15):
        for pitch in (-10, 10):
            out.append(("brancards lacet %+d tangage %+d" % (yaw, pitch), {"shaft": (pitch, yaw, 0)}, ["shaft"], []))
    for rx, rz in ((4, 6), (-4, -6), (4, -6), (-4, 6)):
        out.append(("caisse %+d / %+d" % (rx, rz), {"body": (rx, 0, rz)}, ["body"], ["essieu"]))
    out += L.swing_checks(SWINGS)   # 1.54.1 : les lanternes dans tout leur cone de 25 deg
    for a in (-25, 25):
        out.append(("rabats %+d" % a, {"cloth_0": (a, 0, 0), "cloth_1": (a, 0, 0)}, ["cloth_0", "cloth_1"], []))
    for a in (-1, 1):   # virage : roues et brancards tournent dans le meme sens
        pose = {"steer_fl": (0, 30 * a, 0), "steer_fr": (0, 30 * a, 0)}
        pose["shaft"] = (0, 15 * a, 0)
        out.append(("braquage %+d et brancards %+d" % (30 * a, 15 * a), pose, ["shaft"], []))
    return out


def main():
    m = build()
    return L.write_all(m, FICHE, cams(), "12_chariot_bache.png", REQUIRED, WHEELS, poses(), checks=checks())


if __name__ == "__main__":
    main()
