"""#7 coureur_vapeur : grand coureur à vapeur, oiseau coureur qui ne vole jamais (équipe A2, 1.50.0).

D'après la case 07 de la planche : grand oiseau bipède, corps et ailes brun-beige, cou et poitrail plus clairs, corps en oeuf, frange de
plumes en dents de scie sous le ventre ; long cou épais ; tête carrée, gros bec jaune-orangé crochu, lunettes d'aviateur de cuir sombre
(verre noir à reflet blanc), rivet de bronze à la tempe, huppe basse rabattue vers l'arrière ; collier de cuir à
boucle de laiton prolongé par une sangle jusqu'à la selle ; ailes repliées sur les flancs (wing_l / wing_r, elles ne
s'ouvrent que pour l'équilibre) ; selle de cuir à pommeau sombre, sac rouge, ballot ocre et boîte d'étain ; grandes
sacoches de cuir portant chacune un engrenage doré (gear_x_1 / gear_x_2) ; queue en éventail de longues plumes
claires ; pattes brun-orangé, cuisses fines, tarses épais à trois doigts et ergot, griffes grises. Aucune lueur sur l'image : aucune ici.
"""
import numpy as np

import montlib

ID = "coureur_vapeur"

MATS = {
    # brun-beige au corps et aux ailes, cou et poitrine plus clairs (case 07)
    "feather": ("feather", dict(base="98784f", spots=[("846642", 0.22, 2, 3), ("a6865a", 0.10, 2, 3)])),
    "feather_light": ("feather", dict(base="b49870", spots=[("a28660", 0.20, 2, 3)])),
    "feather_shade": ("feather", dict(base="86664a", spots=[("74563c", 0.20, 2, 3)])),
    "feather_wing": ("feather", dict(base="7e5e40", spots=[("6a4c32", 0.22, 2, 3), ("927050", 0.10, 2, 3)])),
    "feather_head": ("feather", dict(base="a08460", spots=[("8c7050", 0.22, 2, 3)])),
    "feather_leg": ("feather", dict(base="7a5232", spots=[("664228", 0.22, 2, 3)])),
    "plume": ("feather", dict(base="a88c66", spots=[("967a56", 0.18, 2, 3)])),
    "plume_dark": ("feather", dict(base="6e5036", spots=[("5c4230", 0.2, 2, 3)])),
    "beak": ("plain", dict(base="dc9c2c", spots=[("c88424", 0.14, 2, 3)])),
    "beak_tip": ("plain", dict(base="b8761e")),
    "beak_low": ("plain", dict(base="c8862a")),
    "beak_dark": ("plain", dict(base="8a5a22")),
    "nostril": ("plain", dict(base="3a2414", noise=2)),
    "skin_leg": ("plain", dict(base="a0663a", spots=[("8a5430", 0.18, 2, 3)])),
    "skin_leg_dark": ("plain", dict(base="6e4426")),
    "goggle": ("leather", dict(base="3e281a", stitch=False)),
    "goggle_strap": ("leather", dict(base="6a4426", stitch_col="a07850")),
    "saddle": ("leather", dict(base="7a4626", stitch_col="c08a50")),
    "bag": ("leather", dict(base="6a4428", stitch_col="a8804e")),
    "bag_dark": ("leather", dict(base="4a2e1a", stitch=False)),
    "pack_red": ("leather", dict(base="8a4428", stitch_col="c89060")),
    "pack_ochre": ("leather", dict(base="c89434", stitch_col="e8c070")),
}


def feather(m, bone, name, base, alpha, length, x0, x1, t=2.0, mat="plume", tip="plume_dark"):
    """Longue plume plate : lame de base (y, z) orientée vers l'arrière (+Z) et relevée de alpha degrés, bout en gradin
    plus sombre (les mèches contrastées de la case)."""
    by, bz = base
    o = (0, by, bz)
    m.box(bone, name, (x0, by - t / 2, bz), (x1, by + t / 2, bz + length), mat, rot=(-alpha, 0, 0), origin=o)
    m.box(bone, name + "_bout", (x0 + 0.3, by - t / 2 + 0.5, bz + length), (x1 - 0.3, by + t / 2, bz + length + 1.8), tip,
          rot=(-alpha, 0, 0), origin=o)


def blade_up(m, bone, name, base, tilt, length, x0, x1, t=1.4, mat="plume"):
    """Plume dressée (huppe) : de base vers le haut, couchée vers l'arrière de tilt degrés."""
    by, bz = base
    m.box(bone, name, (x0, by, bz - t / 2), (x1, by + length, bz + t / 2), mat, rot=(tilt, 0, 0), origin=(0, by, bz))


def build():
    m = montlib.Model(ID, MATS, tex_size=256)
    m.bone("root", (0, 0, 0))
    up = m.offset((0, 2, 0))
    up.__enter__()
    m.bone("body", (0, 17, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ corps en oeuf, poitrail bombé
    # arêtes du dos coupées à 45° (le ventre carré reste caché par la frange) ; poitrail arrondi vu de dessus
    # corps dodu en goutte : section octogonale (ventre arrondi sous la frange), gros poitrail bombé
    m.rbox(B, "tronc", (-5.5, 11.2, -8), (5.5, 23.8, 9), "feather", c=2.2, cb=1.6, corners="all")
    m.rbox(B, "poitrine", (-5.4, 11.0, -11.2), (5.4, 22.4, -8), "feather_light", c=1.8, cb=1.8, corners="all")
    m.rbox(B, "poitrine_avant", (-4.4, 11.6, -13.0), (4.4, 20.4, -11.2), "feather_light", c=1.2, axis="y", corners="front")
    m.box(B, "poitrine_bombee", (-3.5, 12.2, -13.8), (3.5, 18.4, -13.0), "feather_light")
    m.rbox(B, "croupion", (-4.8, 12.8, 9), (4.8, 22, 11.4), "feather", c=1.8, corners="top")
    m.box(B, "croupion_bas", (-3.9, 12.2, 11.4), (3.9, 18.6, 12.4), "feather_shade")
    m.box(B, "ventre", (-4.6, 10.0, -9), (4.6, 11.2, 8), "feather_shade")
    # frange de plumes en dents de scie tout autour du bas du corps
    for s, sx in (("l", -1), ("r", 1)):
        for i, z in enumerate((-11.0, -8.0, -5.0, -2.0, 1.0, 4.0, 7.0)):
            y0 = 7.8 if i % 2 == 0 else 8.8
            m.box(B, "frange_%s%d" % (s, i), (min(sx * 5.0, sx * 5.9), y0, z), (max(sx * 5.0, sx * 5.9), 11.6, z + 2.6),
                  "plume_dark" if i % 3 == 1 else "plume")
    for i, c in enumerate((-3.1, -1.05, 1.05, 3.1)):
        m.box(B, "frange_av%d" % i, (c - 1.05, 8.4 if i % 2 == 0 else 9.4, -13.4), (c + 1.05, 12.2, -11.6), "plume")
        m.box(B, "frange_ar%d" % i, (c - 1.05, 10.2 if i % 2 == 0 else 9.6, 10.4), (c + 1.05, 12.4, 12.0),
              "plume_dark" if i % 2 == 0 else "plume")
    # sangle du collier jusqu'à la selle, au-dessus de l'aile
    for s, sx in (("l", -1), ("r", 1)):
        # la sangle du flanc est couchée sur les biseaux (tournée de 45°) : un tronçon sur le tronc, un sur le poitrail
        nrm = np.array([sx * 0.7071, 0.7071, 0.0])
        ctr = np.array([sx * (5.5 - 1.1), 21.6 + 1.1, -4.5]) + nrm * 0.24
        m.cbox(B, "sangle_flanc_" + s, ctr, (0.45, 1.4, 7.0), "goggle_strap", rot=(0, 0, 45 * sx), origin=ctr)
        ctr2 = np.array([sx * (5.1 - 0.9), 20.6 + 0.9, -9.45]) + nrm * 0.24
        m.cbox(B, "sangle_raccord_" + s, ctr2, (0.45, 1.4, 2.9), "goggle_strap", rot=(0, 0, 45 * sx), origin=ctr2)
        cr = ctr + nrm * 0.37 + np.array([0, 0, -1.4])
        m.cbox(B, "sangle_rivet_" + s, cr, (0.3, 1.0, 1.0), "brass", rot=(0, 0, 45 * sx), origin=cr)
    # ------------------------------------------------------------------ ailes repliées, épaisses, en gradins
    for s, sx in (("l", -1), ("r", 1)):
        w = "wing_" + s
        m.bone(w, (sx * 5.7, 20.6, -7.4), B)

        def wb(name, xa, xb, y0, y1, z0, z1, mat, rot=None, origin=None):
            m.box(w, name + "_" + s, (min(sx * xa, sx * xb), y0, z0), (max(sx * xa, sx * xb), y1, z1), mat,
                  rot=rot, origin=origin)
        for nm, xa, xb, y0, y1, z0, z1, mt, cc in (("aile_epaule", 5.5, 7.9, 17.8, 20.8, -8.8, -4.2, "feather_shade", 1.2),
                                                   ("aile_haut", 5.5, 7.5, 15.4, 20.6, -8.4, -1.2, "feather_wing", 1.0)):
            m.rbox(w, nm + "_" + s, (min(sx * xa, sx * xb), y0, z0), (max(sx * xa, sx * xb), y1, z1), mt, c=cc, corners=[(sx, 1)])
        # bordures de l'aile plus sombres que le dessus : mèches contrastées
        wb("aile_marche", 5.5, 7.2, 16.4, 19.6, -1.2, 0.8, "plume_dark")
        wb("aile_bas", 5.5, 7.1, 13.0, 15.6, -7.2, 0.6, "feather_wing")
        wb("aile_pointe", 5.5, 6.7, 11.6, 13.4, -4.8, 1.0, "plume_dark")
        wb("aile_pointe2", 5.5, 6.4, 10.8, 11.8, -3.0, 0.4, "plume_dark")
        wb("aile_gradin", 5.5, 7.6, 14.2, 15.6, -8.0, -5.6, "plume")
        # quelques plumes qui dépassent sous le bord avant de l'aile, pointe vers le bas et l'arrière
        for k, (zf, yb, ln) in enumerate(((-7.0, 13.2, 2.6), (-5.6, 12.4, 2.2))):
            wb("aile_plume%d" % k, 5.7, 6.5, yb - ln, yb, zf, zf + 1.2, "plume_dark" if k == 0 else "plume",
               rot=(-18, 0, 0), origin=(0, yb, zf))
    # ------------------------------------------------------------------ selle, bagages, sacoches à engrenage
    m.bone("saddle", (0, 24.4, 1), B)
    S = "saddle"
    m.box(S, "tapis", (-5.2, 23.4, -4.6), (5.2, 24.4, 9.4), "saddle")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "tapis_pan_" + s, (min(sx * 5.5, sx * 5.9), 19.8, -1.4), (max(sx * 5.5, sx * 5.9), 24.4, 9.2), "saddle")
        # bord du tapis plié sur le biseau du dos, jusqu'au début du biseau
        m.box(S, "tapis_pli_" + s, (min(sx * 3.3, sx * 5.5), 21.6, -4.6), (max(sx * 3.3, sx * 5.5), 23.7, 9.0), "saddle")
    m.box(S, "siege", (-4.4, 24.4, -3.4), (4.4, 25.8, 3.6), "saddle")
    m.box(S, "siege_creux", (-3.4, 25.8, -2.6), (3.4, 25.95, 2.8), "leather_dark")
    m.box(S, "pommeau_pied", (-1.6, 24.4, -4.6), (1.6, 25.8, -3.4), "leather_dark")
    m.box(S, "pommeau", (-1.0, 25.8, -5.2), (1.0, 28.6, -3.8), "steel_dark")
    m.box(S, "pommeau_cap", (-1.3, 28.4, -5.4), (1.3, 29.0, -3.6), "brass")
    m.box(S, "troussequin", (-4.6, 25.8, 3.4), (4.6, 27.4, 4.6), "leather_dark")
    m.rbox(S, "sac_rouge", (-4.4, 24.4, 4.6), (4.4, 27.6, 8.4), "pack_red", c=0.6, axis="x", corners="top")
    m.strap(S, "sac_sangle", -4.4, 4.4, 24.4, 27.6, 6.0, 6.8)
    m.box(S, "ballot_ocre", (-4.2, 27.6, 4.8), (1.6, 30.0, 8.2), "pack_ochre")
    m.box(S, "ballot_ocre_pli", (-4.4, 28.6, 5.0), (1.8, 29.1, 8.0), "pack_ochre")
    m.box(S, "boite", (1.8, 27.6, 5.8), (4.2, 29.6, 8.2), "steel_dark")
    m.box(S, "boite_couvercle", (1.7, 29.6, 5.7), (4.3, 30.0, 8.3), "steel")
    m.box(S, "gourde", (2.2, 27.6, 4.7), (3.8, 28.8, 5.7), "brass")
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * 5.9, sx * 8.5
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(S, "sacoche_" + s, (lo, 12.2, 0.8), (hi, 22.6, 10.2), "bag")
        m.box(S, "sacoche_couvercle_" + s, (min(xi, sx * 8.75), 22.4, 0.6), (max(xi, sx * 8.75), 23.4, 10.4), "bag_dark")
        m.box(S, "sacoche_bande_" + s, (min(xo, sx * 8.8), 12.2, 1.2), (max(xo, sx * 8.8), 22.4, 2.8), "bag_dark")
        m.box(S, "sacoche_bas_" + s, (min(xi, sx * 8.65), 11.8, 1.0), (max(xi, sx * 8.65), 12.4, 10.0), "bag_dark")
        m.box(S, "sacoche_laniere_" + s, (min(sx * 8.0, sx * 8.5), 9.0, 8.8), (max(sx * 8.0, sx * 8.5), 11.8, 9.8), "strap")
        m.box(S, "sacoche_boucle_" + s, (min(sx * 8.5, sx * 8.75), 9.6, 8.7), (max(sx * 8.5, sx * 8.75), 10.8, 9.9), "brass")
        g = "gear_x_" + ("1" if s == "l" else "2")
        gx = sx * 9.25
        m.bone(g, (gx, 17.3, 6.3), S)
        m.gear(g, "engrenage_" + s, (gx, 17.3, 6.3), "x", 3.4, 0.9, mat="gold", teeth=8, segs=12, ring=1.25,
               tooth=(1.3, 1.25), hub_mat="wood_dark")
        m.box(g, "engrenage_centre_" + s, (min(gx, gx + sx * 0.75), 16.7, 5.7), (max(gx, gx + sx * 0.75), 17.9, 6.9), "brass")
    m.bone("seat_0", (0, 26.0, 1.2), S)
    # ------------------------------------------------------------------ cou épais et collier
    fwd = m.offset((0, 0, -1.2))
    fwd.__enter__()
    m.bone("neck", (0, 20.5, -8.5), B)
    N = "neck"
    # cou à section octogonale, collier compris
    m.rbox(N, "cou_base", (-4.2, 17, -13.0), (4.2, 24, -5.4), "feather_light", c=1.4, axis="y")
    m.box(N, "cou_base_avant", (-3.6, 16.4, -14.0), (3.6, 22.6, -13.0), "feather_light")
    # cou en S : le tronçon du milieu penche vers l'avant, le haut se redresse vers l'arrière sous la tête
    m.rbox(N, "cou_mi", (-3.3, 24, -14.4), (3.3, 29.6, -9.6), "feather_light", c=1.1, axis="y", rot=(-10, 0, 0),
           origin=(0, 24, -12.0))
    m.rbox(N, "cou_haut", (-3.3, 29.2, -14.8), (3.3, 33, -9.6), "feather_head", c=1.1, axis="y", rot=(8, 0, 0),
           origin=(0, 29.2, -12.2))
    m.box(N, "cou_avant", (-2.6, 21, -13.6), (2.6, 28.4, -12.8), "feather_light")
    m.rbox(N, "collier", (-4.6, 20.4, -14.2), (4.6, 22.2, -5.0), "goggle_strap", c=1.5, axis="y")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(N, "collier_boucle_" + s, (min(sx * 4.6, sx * 5.1), 19.9, -12.6), (max(sx * 4.6, sx * 5.1), 22.7, -10.4), "brass")
        m.box(N, "collier_rivet_" + s, (min(sx * 5.1, sx * 5.4), 20.7, -12.0), (max(sx * 5.1, sx * 5.4), 21.9, -11.0), "rivet")
    # ------------------------------------------------------------------ grosse tête : bec crochu, lunettes, huppe
    m.bone("head", (0, 32, -12.0), N)
    H = "head"
    # crâne en trapèze (arêtes du haut coupées), bec arrondi, crochet au bout biseauté
    m.rbox(H, "crane", (-4.2, 31, -16.8), (4.2, 40.7, -8.4), "feather_head", c=2.2, corners="top")
    m.box(H, "gorge", (-3.2, 30.0, -16.0), (3.2, 31, -10), "feather_shade")
    m.box(H, "bec_base", (-3.1, 33.0, -17.6), (3.1, 37.8, -16.4), "beak_dark")
    m.rbox(H, "bec", (-2.8, 33.4, -22.8), (2.8, 38.0, -17.6), "beak", c=1.6, corners="top")
    m.rbox(H, "bec_crochet", (-2.1, 32.0, -23.8), (2.1, 34.6, -21.8), "beak_tip", c=1.0, axis="x", corners=[(-1, -1)])
    m.box(H, "bec_bout", (-1.7, 34.6, -23.7), (1.7, 36.6, -22.8), "beak_tip")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "narine_" + s, (min(sx * 2.8, sx * 3.0), 35.8, -21.0), (max(sx * 2.8, sx * 3.0), 36.6, -19.8), "nostril")
    m.bone("jaw", (0, 32.2, -17.0), H)
    m.box("jaw", "bec_bas", (-2.3, 31.4, -21.8), (2.3, 33.4, -17.6), "beak_low")
    m.box("jaw", "bec_bas_base", (-2.8, 31.2, -18.0), (2.8, 33.0, -17.0), "beak_dark")
    # lunettes : bande de cuir autour de la tête, cadres sombres, verres noirs à reflet, rivets de bronze aux tempes
    m.box(H, "sangle_lunettes", (-4.4, 34.4, -16.0), (4.4, 36.6, -8.2), "goggle_strap")
    m.rbox(H, "sangle_crane", (-4.4, 36.6, -12.8), (4.4, 40.9, -11.4), "goggle_strap", c=2.3, corners="top")
    m.box(H, "sangle_front", (-1.2, 37.8, -17.0), (1.2, 40.9, -16.4), "goggle_strap")
    m.box(H, "sangle_front_dessus", (-1.2, 40.7, -16.4), (1.2, 40.9, -12.8), "goggle_strap")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "lunette_" + s, (min(sx * 4.35, sx * 5.0), 33.4, -16.4), (max(sx * 4.35, sx * 5.0), 37.6, -12.6), "goggle")
        m.box(H, "verre_" + s, (min(sx * 5.0, sx * 5.25), 34.0, -15.8), (max(sx * 5.0, sx * 5.25), 37.0, -13.2), "glass")
        m.box(H, "tempe_rivet_" + s, (min(sx * 4.4, sx * 4.9), 34.2, -12.0), (max(sx * 4.4, sx * 4.9), 36.8, -9.8), "bronze")
        m.box(H, "tempe_rivet_coeur_" + s, (min(sx * 4.9, sx * 5.15), 34.9, -11.4), (max(sx * 4.9, sx * 5.15), 36.1, -10.4), "iron")
    # huppe rabattue vers l'arrière, en couches
    blade_up(m, H, "huppe_c", (40.0, -10.8), 68, 3.6, -1.0, 1.0, t=1.4, mat="plume_dark")
    blade_up(m, H, "huppe_l", (39.6, -11.0), 74, 3.2, -3.0, -1.2, t=1.4, mat="plume_dark")
    blade_up(m, H, "huppe_r", (39.6, -11.0), 74, 3.2, 1.2, 3.0, t=1.4, mat="plume_dark")
    blade_up(m, H, "huppe_bas_l", (37.4, -9.2), 80, 3.0, -3.0, -0.8, t=1.4, mat="plume_dark")
    blade_up(m, H, "huppe_bas_r", (37.4, -9.2), 80, 3.0, 0.8, 3.0, t=1.4, mat="plume_dark")
    blade_up(m, H, "huppe_nuque", (34.6, -8.8), 84, 2.6, -2.0, 2.0, t=1.4, mat="plume_dark")
    fwd.__exit__()
    # ------------------------------------------------------------------ queue en éventail de larges plumes
    back = m.offset((0, 0, 1.0))
    back.__enter__()
    m.bone("tail", (0, 18.6, 10.8), B)
    m.box("tail", "croupion_plumes", (-3.8, 15.6, 10.2), (3.8, 22.2, 13.2), "feather")
    m.box("tail", "sous_caudales", (-3.2, 14.0, 10.6), (3.2, 15.8, 12.8), "feather_shade")
    m.bone("tail_2", (0, 19.2, 12.4), "tail")
    feather(m, "tail_2", "plume_q1", (17.6, 12.0), 2, 9.4, -1.5, 1.5, t=2.2, mat="plume_dark", tip="feather_wing")
    feather(m, "tail_2", "plume_q2", (18.6, 12.2), 17, 11.0, -1.8, 1.2, t=2.2)
    feather(m, "tail_2", "plume_q3", (19.6, 12.4), 31, 11.4, -1.2, 1.8, t=2.2)
    m.bone("tail_3", (0, 20.4, 12.6), "tail_2")
    feather(m, "tail_3", "plume_q4", (20.4, 12.4), 42, 10.8, -1.7, 1.3, t=2.2)
    feather(m, "tail_3", "plume_q5", (21.0, 12.4), 51, 9.2, -1.3, 1.7, t=2.2, mat="plume_dark", tip="feather_wing")
    back.__exit__()
    up.__exit__()
    # ------------------------------------------------------------------ longues pattes (dans root : pieds au sol)
    for s, sx in (("l", -1), ("r", 1)):
        x = sx * 3.8
        L = "leg_" + s
        legz = m.offset((0, 0, 1.4))
        legz.__enter__()
        m.bone(L, (x, 16.0, 1.0), "root")
        # pattes coniques à section octogonale : cuisse épaisse, tarse fin, cheville en noeud
        m.rbox(L, "cuisse_" + s, (x - 1.7, 8.0, -1.4), (x + 1.7, 16.4, 3.4), "feather_leg", c=0.8, axis="y")
        m.box(L, "cuisse_frange_" + s, (x - 1.8, 7.4, -1.1), (x + 1.8, 8.2, 3.1), "feather_leg")
        Lo = L + "_low"
        m.bone(Lo, (x, 8.6, 1.2), L)
        m.rbox(Lo, "tarse_" + s, (x - 1.25, 2.0, 0.2), (x + 1.25, 9.2, 2.7), "skin_leg", c=0.5, axis="y")
        m.box(Lo, "tarse_bague_" + s, (x - 1.45, 5.0, 0.0), (x + 1.45, 5.6, 2.9), "skin_leg_dark")
        m.rbox(Lo, "cheville_" + s, (x - 2.1, 1.0, -1.0), (x + 2.1, 2.6, 3.4), "skin_leg", c=0.9, axis="y")
        # trois doigts vers l'avant (les côtés écartés), ergot vers l'arrière, griffes grises
        for i, (dx, yaw) in enumerate(((-1.15, 16 if sx < 0 else 10), (0.0, 0), (1.15, -10 if sx < 0 else -16))):
            tx = x + dx
            o = (tx, 0.7, -0.4)
            # doigt en deux phalanges, la seconde plus fine
            m.box(Lo, "doigt%d_%s" % (i, s), (tx - 0.8, 0, -2.8), (tx + 0.8, 1.6, -0.4), "skin_leg", rot=(0, yaw, 0), origin=o)
            m.box(Lo, "doigt%d_bout_%s" % (i, s), (tx - 0.6, 0, -4.8), (tx + 0.6, 1.3, -2.8), "skin_leg_dark", rot=(0, yaw, 0), origin=o)
            m.box(Lo, "griffe%d_%s" % (i, s), (tx - 0.5, 0, -5.8), (tx + 0.5, 1.1, -4.8), "claw", rot=(0, yaw, 0), origin=o)
        m.box(Lo, "ergot_" + s, (x - 0.55, 0, 3.0), (x + 0.55, 1.1, 4.6), "skin_leg")
        m.box(Lo, "ergot_griffe_" + s, (x - 0.45, 0, 4.6), (x + 0.45, 0.9, 5.4), "claw")
        legz.__exit__()
    return m


# pièces portées serrées sur la peau : elles plient avec la jointure comme le plumage (rendu.flesh_names)
SKIN = ("collier", "sangle_")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=30, el=8, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.0, 2.6],
    "echelle": 1.0,
    "allure": "bipede",
    "vitesse": {"pas": 4.5, "course": 10.5, "acceleration": 4.0, "virage": 8.5, "recul": 2.0},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 6.5, "hauteur": 2.8},
    "sons": {"pas": "minecraft:entity.chicken.step", "cri": "minecraft:entity.parrot.ambient",
             "souffle": "minecraft:entity.chicken.ambient", "meca": "minecraft:block.piston.contract"},
}
