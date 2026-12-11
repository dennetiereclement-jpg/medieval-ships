"""#8 triceratops_mecanique : tricératops mécanique de trait, deux places (équipe A2, 1.50.0).

D'après la case 08 de la planche : grande bête massive (plus grande qu'un cheval) ; tête grise au bec pâle, bride de
cuir doré à boucles de laiton, oeil orange lumineux dans une orbite sombre ; trois cornes ivoire (une courte sur le
nez, deux longues au-dessus des yeux) ; grande collerette grise bordée de pointes ivoire, portant un engrenage doré
(gear_z_1) ; deux chaudières lumineuses de chaque flanc (une sur la plaque d'épaule, une dans un caisson à cadre de
laiton) ; pile de bagages à l'arrière (rouleaux de cuir rouge, sac, caisse claire) et rabat de cuir sur la croupe ;
grosses pattes brunes en piliers, griffes ivoire ; queue courte. Il tire le fourgon blindé : hitch_0 au poitrail.
Deux places (seat_0, seat_1) espacées pour que les jambes du second cavalier n'entrent pas dans le premier.
"""
import math

import montlib

ID = "triceratops_mecanique"

MATS = {
    "skin_hide": ("plain", dict(base="6a5c4e", spots=[("564a3e", 0.24, 1, 3), ("7e7062", 0.10, 1, 2), ("6e5238", 0.12, 1, 3)], noise=6)),
    "skin_hide_dark": ("plain", dict(base="564e44", spots=[("464038", 0.2, 1, 2)], noise=5)),
    "skin_head": ("plain", dict(base="85837e", spots=[("6c6a66", 0.22, 1, 3), ("9c9a94", 0.10, 1, 2), ("7a6a58", 0.08, 1, 2)], noise=6)),
    "skin_beak": ("plain", dict(base="c6c0b4", spots=[("aaa498", 0.16, 1, 2), ("dcd6ca", 0.08, 1, 2)], noise=5)),
    "skin_frill": ("plain", dict(base="7c7a76", spots=[("666460", 0.22, 1, 3), ("8c7258", 0.12, 1, 3), ("94928c", 0.08, 1, 2)], noise=6)),
    "skin_frill_rim": ("plain", dict(base="a8a49c", spots=[("8e8a82", 0.15, 1, 2)], noise=5)),
    "skin_leg": ("plain", dict(base="7a5c40", spots=[("5e4630", 0.22, 1, 3), ("8e6e4e", 0.12, 1, 2), ("6a6050", 0.08, 1, 2)], noise=6)),
    "skin_leg_dark": ("plain", dict(base="5a4430", noise=5)),
    "horn": ("plain", dict(base="d2c4a4", spots=[("b6a684", 0.18, 1, 2), ("e4d8bc", 0.08, 1, 2)], noise=5)),
    "socket": ("plain", dict(base="2e2622", noise=3)),
    "bridle": ("leather", dict(base="9a7434", stitch=False)),
    "saddle": ("leather", dict(base="6e3e22", stitch_col="b88450")),
    "pack": ("leather", dict(base="7a3e24", stitch_col="c08a58")),
    "crate": ("wood", dict(base="b08c5a")),
    "flap": ("leather", dict(base="6a5c4c", stitch_col="9a8a74")),
    # acier plus sombre et patiné que la base commune (les plaques de la référence sont gris foncé, un peu rouillées)
    "steel": ("metal", dict(base="6c7078", spots=[("5a5e66", 0.12, 1, 3), ("7a6450", 0.07, 1, 2)])),
    "steel_dark": ("metal", dict(base="4e5056", rivets=False, spots=[("5e4c3c", 0.06, 1, 2)])),
}

XB = 9.5  # demi-largeur du tronc


def build():
    m = montlib.Model(ID, MATS, tex_size=512)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 18, 0), "root")
    B = "body"
    # ------------------------------------------------------------------ tronc massif
    m.box(B, "poitrail", (-8, 11, -17), (8, 23, -12), "skin_hide")
    m.box(B, "tronc", (-XB, 11, -12), (XB, 25, 16), "skin_hide")
    m.box(B, "croupe", (-9, 11.6, 16), (9, 24, 21), "skin_hide")
    m.box(B, "dos", (-8, 25, -10), (8, 26, 15), "skin_hide_dark")
    m.box(B, "ventre", (-2.2, 10.4, -10), (2.2, 11, 14), "skin_hide_dark")
    m.box(B, "garrot", (-7, 23, -16.4), (7, 24.4, -12), "skin_hide_dark")
    m.bone("hitch_0", (0, 15, -17.4), B)
    # ------------------------------------------------------------------ plaques d'épaule et chaudières avant
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * XB, sx * 10.3
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(B, "epauliere_" + s, (lo, 12, -12.4), (hi, 23.4, -1.6), "steel")
        m.box(B, "epauliere_bord_h_" + s, (min(xi, sx * 10.7), 23.0, -12.8), (max(xi, sx * 10.7), 24.0, -1.2), "bronze")
        m.box(B, "epauliere_bord_b_" + s, (min(xi, sx * 10.7), 11.4, -12.8), (max(xi, sx * 10.7), 12.2, -1.2), "bronze")
        for i, z in enumerate((-11.6, -2.4)):
            m.box(B, "epauliere_rivet_%s%d" % (s, i), (min(xo, sx * 10.6), 21.4, z - 0.4), (max(xo, sx * 10.6), 22.2, z + 0.4), "rivet")
        n = "1" if s == "l" else "3"
        m.bone("glow_" + n, (sx * 10.4, 17, -7), B)
        m.boiler(B, "glow_" + n, "chaudiere_av_" + s, sx * 10.3, sx, 13.6, 20.8, -10.6, -3.4)
    # ------------------------------------------------------------------ caissons arrière à cadre de laiton + chaudières
    for s, sx in (("l", -1), ("r", 1)):
        xi, xo = sx * XB, sx * 10.8
        lo, hi = min(xi, xo), max(xi, xo)
        m.box(B, "caisson_" + s, (lo, 15.4, 1.0), (hi, 25.6, 10.4), "steel_dark")
        for nm, a, b_ in (("h", (24.8, 1.0), (25.8, 10.4)), ("b", (15.0, 1.0), (16.0, 10.4))):
            m.box(B, "caisson_cadre_%s_%s" % (nm, s), (min(xi, sx * 11.3), a[0], a[1]), (max(xi, sx * 11.3), b_[0], b_[1]), "gold")
        m.box(B, "caisson_cadre_av_" + s, (min(xi, sx * 11.3), 16.0, 0.6), (max(xi, sx * 11.3), 24.8, 1.8), "gold")
        m.box(B, "caisson_cadre_ar_" + s, (min(xi, sx * 11.3), 16.0, 9.6), (max(xi, sx * 11.3), 24.8, 10.8), "gold")
        n = "2" if s == "l" else "4"
        m.bone("glow_" + n, (sx * 11.0, 20.2, 5.7), B)
        m.boiler(B, "glow_" + n, "chaudiere_ar_" + s, sx * 10.8, sx, 17.2, 23.4, 2.6, 8.8, frame_mat="brass")
        # évent de vapeur sur le caisson (repère smoke_n)
        ex = sx * 10.2
        m.box(B, "event_" + s, (ex - 0.7, 25.8, 4.4), (ex + 0.7, 28.0, 5.8), "brass")
        m.box(B, "event_bague_" + s, (ex - 0.9, 27.6, 4.2), (ex + 0.9, 28.2, 6.0), "bronze")
        m.bone("smoke_" + ("0" if s == "l" else "1"), (ex, 28.4, 5.1), B)
        # plaque de croupe
        m.box(B, "cuissard_" + s, (min(sx * 9.0, sx * 9.8), 12.6, 11.0), (max(sx * 9.0, sx * 9.8), 22.6, 18.6), "steel")
        m.box(B, "cuissard_bord_" + s, (min(sx * 9.8, sx * 10.2), 21.8, 10.8), (max(sx * 9.8, sx * 10.2), 22.8, 18.8), "bronze")
    # ------------------------------------------------------------------ selle double et bagages
    m.bone("saddle", (0, 26, 2), B)
    S = "saddle"
    m.box(S, "tapis", (-8.6, 25.6, -10.4), (8.6, 26.4, 20.4), "saddle")
    m.box(S, "tapis_bord_av", (-8.8, 25.4, -10.8), (8.8, 26.6, -10.2), "bronze")
    m.box(S, "siege0", (-4.8, 26.4, -8.6), (4.8, 28.0, -2.4), "saddle")
    m.box(S, "siege0_creux", (-3.8, 28.0, -7.6), (3.8, 28.15, -3.0), "leather_dark")
    m.box(S, "pommeau0", (-1.0, 28.0, -9.4), (1.0, 30.4, -8.0), "leather_dark")
    m.box(S, "pommeau0_cap", (-1.3, 30.2, -9.6), (1.3, 30.8, -7.8), "brass")
    m.box(S, "coussin_milieu", (-3.4, 26.4, -2.4), (3.4, 27.0, 5.0), "saddle")
    m.box(S, "siege1", (-4.8, 26.4, 5.0), (4.8, 28.0, 12.6), "saddle")
    m.box(S, "siege1_creux", (-3.8, 28.0, 6.2), (3.8, 28.15, 11.8), "leather_dark")
    m.box(S, "troussequin1", (-4.8, 28.0, 12.6), (4.8, 29.6, 13.8), "leather_dark")
    m.bone("seat_0", (0, 28.2, -3.8), S)
    m.bone("seat_1", (0, 28.2, 9.6), S)
    # pile de bagages : rouleau de cuir rouge, gros sac à sangles, rouleau brun, caisse claire au sommet
    m.roll(S, "rouleau_rouge", (0, 28.4, 15.6), 15.0, 2.0, axis="x", mat="roll_red")
    m.box(S, "sac", (-7.2, 26.4, 17.4), (7.2, 31.6, 21.6), "pack")
    m.strap(S, "sac_sangle_a", -7.2, 7.2, 26.4, 31.6, 18.0, 18.9)
    m.strap(S, "sac_sangle_b", -7.2, 7.2, 26.4, 31.6, 20.2, 21.1)
    for s, sx in (("l", -1), ("r", 1)):
        m.box(S, "sac_boucle_" + s, (min(sx * 7.6, sx * 8.0), 28.0, 17.8), (max(sx * 7.6, sx * 8.0), 29.4, 19.1), "brass")
    m.roll(S, "rouleau_brun", (0, 32.0, 16.6), 13.6, 1.8, axis="x", mat="roll_brown", straps=2)
    m.roll(S, "rouleau_haut", (-1.0, 33.6, 19.6), 11.0, 1.6, axis="x", mat="roll_red", straps=1)
    m.box(S, "caisse", (-3.6, 35.2, 15.4), (3.6, 38.4, 20.8), "crate")
    m.box(S, "caisse_couvercle", (-3.8, 38.4, 15.2), (3.8, 39.0, 21.0), "wood_dark")
    m.box(S, "caisse_ferrure", (-3.7, 36.2, 15.3), (3.7, 36.8, 20.9), "iron")
    # rabat de cuir tombant du sac sur l'arrière de la croupe
    m.box(S, "rabat", (-6.4, 23.6, 21.6), (6.4, 30.6, 22.2), "flap")
    m.box(S, "rabat_bord", (-6.6, 23.2, 21.5), (6.6, 23.8, 22.3), "leather_dark")
    # ------------------------------------------------------------------ cou court sous la collerette
    m.bone("neck", (0, 17, -16), B)
    N = "neck"
    m.box(N, "cou", (-6.2, 14.2, -24.0), (6.2, 22, -15.6), "skin_hide")
    m.box(N, "cou_gorge", (-5.4, 10.4, -24.0), (5.4, 14.2, -19.6), "skin_hide")
    m.box(N, "cou_gorge_bas", (-4.6, 9.8, -23.6), (4.6, 10.4, -20.0), "skin_hide_dark")
    for i, z in enumerate((-22.4, -19.6)):
        m.box(N, "cou_pli%d" % i, (-6.5, 14.6, z), (6.5, 21.0, z + 1.0), "skin_hide_dark")
    # ------------------------------------------------------------------ tête : bec pâle, trois cornes, collerette
    fwd = m.offset((0, 0, -4.0))
    fwd.__enter__()
    m.bone("head", (0, 18, -19.4), N)
    H = "head"
    m.box(H, "crane", (-6.4, 12, -30), (6.4, 23.4, -19.4), "skin_head")
    m.box(H, "crane_dessus", (-5.4, 23.4, -29), (5.4, 24.6, -19.8), "skin_head")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "arcade_" + s, (min(sx * 4.6, sx * 6.9), 21.0, -27.6), (max(sx * 4.6, sx * 6.9), 23.2, -22.2), "skin_head")
        m.box(H, "joue_" + s, (min(sx * 6.4, sx * 7.2), 11.6, -27.0), (max(sx * 6.4, sx * 7.2), 17.6, -20.0), "skin_head")
        m.box(H, "orbite_" + s, (min(sx * 6.4, sx * 6.75), 18.2, -27.0), (max(sx * 6.4, sx * 6.75), 21.0, -23.6), "socket")
        m.bone("glow_eye_" + s, (sx * 6.8, 19.5, -25.3), H)
        m.box("glow_eye_" + s, "oeil_" + s, (min(sx * 6.6, sx * 6.95), 18.7, -26.4), (max(sx * 6.6, sx * 6.95), 20.4, -24.2), "glow_eye")
    m.box(H, "museau", (-5.0, 10, -36), (5.0, 20, -30), "skin_head")
    m.box(H, "museau_haut", (-4.0, 20, -35), (4.0, 21.6, -30), "skin_head")
    m.box(H, "bec", (-4.2, 8.4, -38.2), (4.2, 15.6, -36), "skin_beak")
    m.box(H, "bec_haut", (-3.6, 15.6, -37.6), (3.6, 18.4, -36), "skin_beak")
    m.box(H, "bec_crochet", (-3.0, 7.4, -39.2), (3.0, 10.2, -37.4), "skin_beak")
    m.box(H, "bec_cote", (-5.1, 9.8, -35.0), (5.1, 13.0, -31.0), "skin_beak")
    m.horn(H, "corne_nez", (0, 21.0, -33.6), (0, 0.72, -0.69), 8.4, 2.3, 0.7, mat="horn", segs=4, curve=(0, 0.3, 0.1))
    for s, sx in (("l", -1), ("r", 1)):
        m.horn(H, "corne_" + s, (sx * 3.9, 23.6, -24.6), (sx * 0.12, 0.76, -0.64), 17.0, 2.9, 0.7, mat="horn", segs=6,
               curve=(0, 0.2, -0.1))
    m.bone("jaw", (0, 12, -20.6), H)
    m.box("jaw", "machoire", (-4.6, 7.8, -35.4), (4.6, 12, -23.0), "skin_head")
    m.box("jaw", "machoire_bec", (-3.6, 7.2, -36.6), (3.6, 9.2, -33.4), "skin_beak")
    # bride : muserolle à boucle, montant le long de la joue, grande boucle carrée de laiton
    m.box(H, "muserolle", (-5.3, 12.0, -32.4), (5.3, 21.0, -30.8), "bridle")
    for s, sx in (("l", -1), ("r", 1)):
        m.box(H, "muserolle_boucle_" + s, (min(sx * 5.3, sx * 5.8), 12.6, -32.2), (max(sx * 5.3, sx * 5.8), 15.2, -31.0), "brass")
        m.box(H, "montant_" + s, (min(sx * 7.2, sx * 7.6), 13.2, -30.8), (max(sx * 7.2, sx * 7.6), 14.6, -19.6), "bridle")
        m.box(H, "boucle_joue_" + s, (min(sx * 7.2, sx * 7.9), 11.4, -24.4), (max(sx * 7.2, sx * 7.9), 16.4, -20.4), "brass")
        m.box(H, "boucle_joue_creux_" + s, (min(sx * 7.9, sx * 8.0), 12.4, -23.4), (max(sx * 7.9, sx * 8.0), 15.4, -21.4), "bronze")
        m.box(H, "montant_frontal_" + s, (min(sx * 5.4, sx * 6.5), 15.4, -31.2), (max(sx * 5.4, sx * 6.5), 16.6, -29.8), "bridle")
    m.box(H, "frontal", (-5.5, 23.4, -28.2), (5.5, 24.8, -26.8), "bridle")
    # collerette : grand éventail gris bordé de pointes ivoire, engrenage doré sur la face avant
    F = (-21.0, -19.4)
    for nm, y0, y1, w in (("a", 15.6, 20.0, 6.4), ("b", 20.0, 24.0, 9.6), ("c", 24.0, 33.0, 11.6), ("d", 33.0, 37.0, 10.2),
                          ("e", 37.0, 39.4, 7.8), ("f", 39.4, 40.8, 4.4)):
        m.box(H, "collerette_" + nm, (-w, y0, F[0]), (w, y1, F[1]), "skin_frill")
    m.box(H, "collerette_bas", (-6.8, 15.0, F[0] - 0.4), (6.8, 16.2, F[1] + 0.2), "skin_frill_rim")
    m.box(H, "collerette_dos", (-8.0, 22.0, F[1]), (8.0, 34.0, F[1] + 0.6), "skin_frill")
    for i, ang in enumerate((90, 66, 114, 42, 138, 20, 160, 0, 180)):
        a = math.radians(ang)
        cx, cy = 0, 28.6
        r = 12.6 if ang not in (90,) else 12.4
        px, py = cx + r * math.cos(a), cy + r * math.sin(a)
        d = (math.cos(a), math.sin(a), 0)
        m.horn(H, "pointe%d" % i, (px - d[0] * 1.0, py - d[1] * 1.0, (F[0] + F[1]) / 2), d, 3.0, 1.4, 0.7, mat="horn", segs=2)
    m.bone("gear_z_1", (0, 30.6, F[0] - 0.45), H)
    m.gear("gear_z_1", "engrenage", (0, 30.6, F[0] - 0.45), "z", 4.4, 0.9, mat="gold", teeth=10, segs=20, ring=1.4,
           tooth=(1.4, 1.3), hub_mat="bronze", hole_mat="steel_dark")
    fwd.__exit__()
    # ------------------------------------------------------------------ queue courte et épaisse
    m.bone("tail", (0, 18.4, 20.6), B)
    m.box("tail", "queue1", (-3.6, 15.2, 20.2), (3.6, 21.0, 26.4), "skin_hide", rot=(-8, 0, 0), origin=(0, 18.4, 20.6))
    m.bone("tail_2", (0, 17.6, 26.0), "tail")
    m.box("tail_2", "queue2", (-2.8, 15.0, 25.6), (2.8, 19.8, 31.0), "skin_hide", rot=(-14, 0, 0), origin=(0, 17.6, 26.0))
    m.bone("tail_3", (0, 16.4, 30.6), "tail_2")
    m.box("tail_3", "queue3", (-2.0, 14.4, 30.2), (2.0, 18.0, 34.6), "skin_hide_dark", rot=(-20, 0, 0), origin=(0, 16.4, 30.6))
    # ------------------------------------------------------------------ pattes en piliers (dans root : pieds au sol)
    for s, sx in (("l", -1), ("r", 1)):
        for fb, z, xc in (("f", -8.5, 5.6), ("b", 14.5, 5.6)):
            x = sx * xc
            L = "leg_%s%s" % (fb, s)
            m.bone(L, (x, 16, z), "root")
            m.box(L, "cuisse_%s%s" % (fb, s), (x - 3.0, 11.4, z - 3.5), (x + 3.0, 21.0, z + 3.5), "skin_leg")
            m.box(L, "cuisse_bas_%s%s" % (fb, s), (x - 3.2, 7.6, z - 3.9), (x + 3.2, 11.4, z + 3.9), "skin_leg")
            # genou : charnière au bord arrière (le bas de la patte part vers l'arrière, rien ne remonte dans le ventre)
            Lo = L + "_low"
            m.bone(Lo, (x, 8.0, z + 3.5), L)
            m.box(Lo, "genou_%s%s" % (fb, s), (x - 3.1, 6.6, z - 3.6), (x + 3.1, 8.2, z + 3.6), "skin_leg_dark")
            m.box(Lo, "jambe_%s%s" % (fb, s), (x - 3.0, 2.4, z - 3.4), (x + 3.0, 6.6, z + 3.4), "skin_leg")
            m.box(Lo, "pied_%s%s" % (fb, s), (x - 3.7, 0, z - 4.4), (x + 3.7, 2.6, z + 3.8), "skin_leg")
            for i, dx in enumerate((-2.4, 0.0, 2.4)):
                m.box(Lo, "griffe%d_%s%s" % (i, fb, s), (x + dx - 0.8, 0, z - 5.5), (x + dx + 0.8, 1.8, z - 4.4), "horn")
    return m


# cuirs serrés sur la peau, qui plient avec la jointure (rendu.flesh_names)
SKIN = ("muserolle", "frontal", "montant")

# angle de la case de référence (rendu.view_3q)
CAM = dict(az=45, el=11, fov=32, fill=0.95)

FICHE = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [2.2, 2.4],
    "echelle": 1.0,
    "allure": "lourd",
    "vitesse": {"pas": 2.8, "course": 6.0, "acceleration": 1.8, "virage": 4.0, "recul": 1.4},
    "pas_hauteur": 1.0,
    "places": 2,
    "camera": {"distance": 9.0, "hauteur": 3.2},
    "sons": {"pas": "minecraft:entity.ravager.step", "cri": "minecraft:entity.ravager.roar",
             "souffle": "minecraft:entity.ravager.ambient", "meca": "minecraft:block.piston.extend"},
    "fumee": "vapeur",
}
