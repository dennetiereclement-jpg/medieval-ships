"""Cheval mécanique impérial (cheval_mecanique, 1.50.0, équipe A1) : planche de référence, case 1.

Armure grise et dorée, chanfrein d'acier, museau de bois, yeux et lucarne frontale orange, crinière de plaques d'acier sombre en
gradins, encolure brune presque droite ; flanc avant à chaudière (trois fentes orange), flanc arrière à grand engrenage
doré ; selle de cuir, paquetage roulé, coffret cerclé de laiton sur la croupe ; jambes d'acier hautes, frettes et
genouillères brunes, hublots orange, sabots bruns.

Proportions relevées sur la case 1 (hauteur des plaques P = 12,2 px) : jambes 1,45 P, corps 2,9 P de long, dessus de la
tête 1,3 P au-dessus des plaques, tête 1,1 P de haut.
"""
import numpy as np

import montlib
from pieces import SIDES, band, bedroll, chest_box, eye, quad_leg, saddle, stirrups

ID = "cheval_mecanique"

BELLY, BACK = 17.4, 28.8   # dessous et dessus du corps
HW = 7.8                   # demi-largeur du corps (poitrail et croupe pleins)
Z0, Z1 = -18.3, 18.3       # poitrail, croupe
PB, PT = 16.4, 29.6        # bas et haut des plaques de flanc
LEG_Z = 14.8               # jambes avant à −LEG_Z, arrière à +LEG_Z
LEG_Y = 19.8               # pivot des jambes (épaule, hanche)
KNEE = 10.4
LEG_X = 4.8
TH = 1.8                   # épaisseur des plaques de flanc


def build():
    m = montlib.Model(ID)
    root = m.root
    body = m.bone("body", root, (0, 24.0, 0))
    # ------------------------------------------------------------------ corps (sous l'armure)
    m.box(body, "corps", (-HW, BELLY, Z0), (HW, BACK, Z1), "fur", pal="cheval_cou")
    m.box(body, "corps_garrot", (-HW + 0.6, BACK - 0.2, -16.0), (HW - 0.6, BACK + 0.6, -10.0), "fur", pal="cheval_cou")
    # ------------------------------------------------------------------ armure de flanc
    for s, k in SIDES:
        xin = s * HW
        m.plate(body, "plaque_av_" + k, s, xin, TH, Z0 - 0.6, -1.0, PB, PT, mat="acier_riv",
                chamfer={"av_h": 3.6}, trim=["b"], trim_w=0.7, border=("acier_sombre", 1), rivet_step=6)
        m.plate(body, "plaque_ar_" + k, s, xin, TH, 4.4, Z1 + 0.6, PB, PT, mat="acier_riv",
                chamfer={"ar_h": 3.0}, trim=["b"], trim_w=0.7, border=("acier_sombre", 1), rivet_step=6)
        # jupe de cuir entre les plaques, sangle et boucle
        m.box(body, "jupe_" + k, (min(xin, xin + s * 1.2), PB + 0.4, -1.2), (max(xin, xin + s * 1.2), PT + 0.4, 4.6), "cuir",
              stitch=True)
        m.box(body, "jupe_sangle_" + k, (min(xin + s * 1.2, xin + s * 1.5), PB + 1.6, 1.1), (max(xin + s * 1.2, xin + s * 1.5), PT + 0.4, 2.3),
              "cuir_rouge", stitch=False)
        m.cbox(body, "jupe_boucle_" + k, (xin + s * 1.65, PB + 5.0, 1.7), (0.3, 1.8, 2.0), "laiton")
        m.cbox(body, "jupe_boucle_c_" + k, (xin + s * 1.8, PB + 5.0, 1.7), (0.2, 0.8, 0.8), "fer")
        # chaudière du flanc avant, engrenage du flanc arrière
        m.boiler(body, "glow_%d" % (1 if s < 0 else 2), (xin + s * TH, 23.0, -9.4), s, w=8.6, h=10.4, depth=1.5,
                 bars=2, frame="bronze")
        m.gear(body, "gear_x_%d" % (0 if s < 0 else 1), (xin + s * TH, 23.0, 11.6), "x", s, r=5.6, teeth=8, depth=1.1)
        # col doré en V autour de l'encolure (poitrail -> dessus de l'épaule)
        m.beam(body, "col_dore_" + k, (s * (HW + 2.0), 25.4, Z0 - 1.5), (s * (HW + 2.0), PT + 0.9, -11.4), (0.5, 1.0), "laiton")
        m.beam(body, "col_dore_haut_" + k, (s * (HW + 0.6), PT + 0.9, -11.4), (s * 3.6, PT + 1.1, -11.2), (1.0, 0.9), "laiton")
    # poitrail d'acier, bord doré, petit blason carré
    ZP = Z0 + 0.8
    m.box(body, "poitrail", (-HW - 1.0, 20.2, ZP - 1.6), (HW + 1.0, 24.6, ZP - 0.4), "acier_riv",
          border=("acier_sombre", 1), rivet_step=5)
    m.box(body, "poitrail_bord", (-HW - 1.2, 23.9, ZP - 1.9), (HW + 1.2, 24.9, ZP - 0.3), "laiton")
    m.box(body, "poitrail_bas", (-HW - 1.1, 19.8, ZP - 1.8), (HW + 1.1, 20.6, ZP - 0.3), "laiton")
    m.cbox(body, "poitrail_blason", (0, 22.3, ZP - 1.75), (3.0, 3.0, 0.3), "bronze")
    m.cbox(body, "poitrail_blason_c", (0, 22.3, ZP - 1.95), (1.3, 1.3, 0.3), "laiton")
    # croupière d'acier sous le coffret
    m.box(body, "croupiere", (-HW - 0.4, BACK - 0.1, 10.0), (HW + 0.4, BACK + 0.8, Z1 + 0.6), "acier_riv")
    # ------------------------------------------------------------------ selle, paquetage, coffret
    sb, seat_y, seat_z = saddle(m, body, PT, -4.4, 7.4, 11.4, pommel_h=4.6, cantle_h=4.2)
    for s, k in SIDES:
        x0 = s * (HW + 1.85)
        m.box(sb, "selle_quartier_" + k, (min(x0, x0 + s * 0.7), PT - 4.6, -3.6), (max(x0, x0 + s * 0.7), PT + 0.8, 6.0), "cuir")
        m.box(sb, "selle_fonte_" + k, (min(x0 + s * 0.7, x0 + s * 2.2), PT - 3.2, -3.0), (max(x0 + s * 0.7, x0 + s * 2.2), PT + 0.2, 0.6),
              "cuir_rouge")
        m.cbox(sb, "selle_fonte_boucle_" + k, (x0 + s * 2.3, PT - 1.6, -1.2), (0.3, 1.0, 1.0), "laiton")
    bedroll(m, sb, (0, PT + 3.6, 9.8), 12.4, 2.5, mat="cuir_rouge", straps="cuir")
    m.box(sb, "paquetage_plat", (-5.0, PT + 0.6, 7.8), (5.0, PT + 1.8, 11.4), "cuir", stitch=False)
    chest_box(m, sb, (-4.2, PT + 0.8, 12.0), (4.2, PT + 6.0, 17.4))
    stirrups(m, sb, HW + 2.9, PT - 4.4, 1.2, PB + 1.2)
    m.marker(sb, "seat_0", (0, seat_y, seat_z))
    m.marker(body, "hitch_0", (0, 25.0, ZP - 2.0))
    # ------------------------------------------------------------------ encolure, crinière
    neck = m.bone("neck", body, (0, 27.0, -15.6))
    base, top = np.array([0, 25.6, -14.2]), np.array([0, 43.0, -20.4])
    m.beam(neck, "encolure", base, top, (9.8, 10.6), "fur", pal="cheval_cou", extra=1.0)
    m.beam(neck, "gorge", base + (0, 4.6, -3.8), top + (0, -4.8, -3.2), (8.6, 3.6), "fur", pal="cheval_cou")
    # crinière : grandes plaques grises en gradins, de la nuque au garrot
    nb = 8
    for i in range(nb - 1):  # la dernière plaque, au garrot, gênerait les jambes du cavalier
        t = i / (nb - 1.0)
        p = np.array([0, 49.4 - 14.6 * t, -18.2 + 6.4 * t])
        h = 5.8 - 1.8 * t
        dz = 5.6 - 3.2 * t
        r = (-30 + 12 * t, 0, 0)
        m.cbox(neck, "criniere", p + (0, 0, 2.4 - 0.6 * t), (9.8 - 1.6 * t, h, dz), "acier_sombre", rot=r,
               border=("fer", 1))
        m.cbox(neck, "criniere_meche", p + (0, -h * 0.35, 2.4 - 0.6 * t + dz / 2 - 0.3), (8.2 - 1.4 * t, h * 0.55, 1.4), "fer",
               rot=r)
    # ------------------------------------------------------------------ tête
    head = m.bone("head", neck, (0, 45.4, -20.6))
    m.box(head, "chanfrein", (-4.3, 38.8, -33.4), (4.3, 46.8, -20.4), "acier", rust=0.08, border=("acier_sombre", 1))
    m.box(head, "chanfrein_front", (-3.8, 46.2, -31.8), (3.8, 47.3, -25.0), "acier")
    m.box(head, "museau", (-4.0, 33.0, -38.2), (4.0, 40.6, -27.4), "fur", pal="museau_bois", cell=2)
    m.box(head, "levre", (-3.9, 32.8, -37.9), (3.9, 34.3, -29.0), "fur", pal="cheval_cou")
    m.box(head, "bouche", (-3.95, 34.2, -38.05), (3.95, 34.6, -30.8), "noir")
    m.box(head, "naseau_l", (-3.0, 37.6, -38.35), (-1.5, 38.8, -38.05), "noir")
    m.box(head, "naseau_r", (1.5, 37.6, -38.35), (3.0, 38.8, -38.05), "noir")
    m.box(head, "joue", (-4.1, 35.6, -27.8), (4.1, 40.4, -20.6), "fur", pal="cheval_cou")
    m.box(head, "ganache", (-3.6, 34.4, -26.6), (3.6, 37.0, -21.4), "fur", pal="cheval_cou")
    # oreilles
    for s, k in SIDES:
        o = (s * 2.7, 46.8, -22.6)
        ear = m.bone("ear_" + k, head, o)
        m.box(ear, "oreille_" + k, (s * 1.5, 46.5, -23.9), (s * 3.9, 50.8, -21.5), "acier", rot=(0, 0, s * -8), origin=o)
        m.box(ear, "oreille_pointe_" + k, (s * 1.9, 50.6, -23.5), (s * 3.5, 51.9, -22.0), "acier", rot=(0, 0, s * -8), origin=o)
        m.box(ear, "oreille_creux_" + k, (s * 2.0, 47.0, -24.05), (s * 3.4, 49.8, -23.85), "noir", rot=(0, 0, s * -8), origin=o)
    # lucarne frontale : cadre doré, verre orange
    g0 = m.bone("glow_0", head, (0, 47.4, -28.4))
    m.box(g0, "glow_front", (-1.7, 47.25, -30.6), (1.7, 47.65, -26.2), "lueur")
    for (a, b) in (((-2.6, 47.1, -31.5), (2.6, 47.9, -30.6)), ((-2.6, 47.1, -26.2), (2.6, 47.9, -25.3)),
                   ((-2.6, 47.1, -30.6), (-1.7, 47.9, -26.2)), ((1.7, 47.1, -30.6), (2.6, 47.9, -26.2))):
        m.box(head, "lucarne_cadre", a, b, "laiton")
    # yeux orange
    for s, k in SIDES:
        eye(m, head, "glow_eye_" + k, (s * 4.45, 42.6, -26.6), s, size=(2.8, 2.8), frame=None)
        m.ring(head, "oeil_cercle_" + k, (s * 4.6, 42.6, -26.6), "x", 1.95, 0.8, 0.6, "laiton", n=8)
    # bride dorée : muserolle, montants, frontal, anneaux, rênes
    m.box(head, "muserolle", (-4.35, 32.7, -33.6), (4.35, 40.85, -32.5), "laiton")
    m.box(head, "frontal", (-4.55, 45.4, -23.2), (4.55, 46.2, -22.4), "laiton")
    for s, k in SIDES:
        x = s * 4.45
        m.box(head, "montant_" + k, (min(x - s * 0.1, x + s * 0.25), 36.0, -23.2), (max(x - s * 0.1, x + s * 0.25), 45.6, -22.4), "laiton")
        m.beam(head, "joue_dore_" + k, (s * 4.2, 36.6, -33.0), (s * 4.45, 40.6, -24.4), (0.45, 0.8), "laiton")
        m.ring(head, "anneau_" + k, (s * 4.7, 38.4, -22.8), "x", 1.5, 0.8, 0.6, "laiton", n=8)
        m.cbox(head, "anneau_c_" + k, (s * 4.6, 38.4, -22.8), (0.3, 1.2, 1.2), "fer")
        m.ring(head, "mors_" + k, (s * 4.55, 35.0, -33.0), "x", 1.4, 0.7, 0.5, "laiton", n=8)
        # rênes : boucle pendante sous la ganache
        m.beam(head, "rene_" + k, (s * 4.55, 33.8, -32.8), (s * 4.3, 32.2, -30.4), 0.5, "laiton")
        m.beam(head, "rene_" + k, (s * 4.3, 32.2, -30.4), (s * 4.05, 34.4, -26.2), 0.5, "laiton")
    AV = ("museau", "levre", "bouche", "naseau_l", "naseau_r", "muserolle", "mors_", "rene_", "joue_dore_")
    for e in m.elements:
        if e.bone is head and e.name.startswith(AV):
            for v in (e.frm, e.to, e.origin):
                v[2] -= 2.0
    m.scale_bone(head, 1.42)
    # port de tête classique : nez 31° sous l'horizontale une fois l'encolure redressée (−44 + 13)
    m.rotate_bone(head, (-44, 0, 0))
    m.rotate_bone(neck, (13, 0, 0), about=(0, 34.0, -11.5))
    # tête longue portée haut et en avant (le museau reste loin du poitrail) : l'encolure monte la rejoindre
    m.translate_bone(head, (0, 4.8, -5.0))
    m.beam(neck, "encolure_haut", (0, 40.0, -18.4), (0, 50.0, -24.0), (9.0, 9.4), "fur", pal="cheval_cou")
    # ------------------------------------------------------------------ jambes
    leg_mats = ("acier", "cuir", "acier_sombre", "bois")
    n = 3
    for s, k in SIDES:
        for front, nm, z in ((True, "leg_f" + k, -LEG_Z), (False, "leg_b" + k, LEG_Z)):
            b, lo = quad_leg(m, body, nm, (s * LEG_X, LEG_Y, z), (6.8, 6.8), (6.0, 6.0), (7.8, 6.8, 3.4), KNEE, leg_mats,
                             glow_name="glow_%d" % n, side=s, front=front)
            n += 1
            band(m, b, nm + "_frette", (s * LEG_X, 15.6, z), (6.8, 1.6, 6.8), "cuir", gap=0.2)
            xo = s * (LEG_X + 3.05)
            for yy in (5.0, 8.0):
                for dz in (-1.8, 1.8):
                    m.cbox(lo, "glow_rivet_" + nm, (xo, yy, z + dz), (0.3, 0.7, 0.7), "lueur")
            m.box(lo, nm + "_couronne", (s * LEG_X - 3.4, 3.2, z - 3.2), (s * LEG_X + 3.4, 4.1, z + 2.4), "bois")
    # ------------------------------------------------------------------ queue
    ZT = Z1 + 1.0
    t1 = m.bone("tail", body, (0, 27.6, ZT + 0.4))
    m.beam(t1, "queue_1", (0, 27.8, ZT + 0.6), (0, 22.4, ZT + 5.0), (2.4, 3.0), "fur", pal="crin_gris", extra=0.6)
    t2 = m.bone("tail_2", t1, (0, 22.6, ZT + 4.8))
    m.beam(t2, "queue_2", (0, 22.7, ZT + 4.8), (0, 16.4, ZT + 6.8), (2.4, 3.2), "fur", pal="crin_gris", extra=0.8)
    t3 = m.bone("tail_3", t2, (0, 16.6, ZT + 6.7))
    m.beam(t3, "queue_3", (0, 16.7, ZT + 6.7), (0, 11.4, ZT + 7.3), (2.2, 2.8), "fur", pal="crin_gris", extra=0.6)
    m.beam(t3, "queue_pointe", (0, 11.8, ZT + 7.3), (0, 9.6, ZT + 7.1), (1.8, 1.8), "fur", pal="crin_gris")
    return m


SPEC = {
    "id": ID,
    "sorte": "animal",
    "modele": "medievalships:montures/" + ID,
    "taille": [1.6, 2.3],
    "echelle": 1.0,
    "allure": "quadrupede",
    "vitesse": {"pas": 3.6, "course": 9.0, "acceleration": 3.2, "virage": 6.5, "recul": 1.8},
    "pas_hauteur": 1.0,
    "places": 1,
    "camera": {"distance": 7.0, "hauteur": 2.8},
    "sons": {"pas": "minecraft:entity.horse.step", "cri": "minecraft:entity.horse.ambient",
             "souffle": "minecraft:entity.horse.breathe", "meca": "medievalships:vehicle.steam.clank"},
}
