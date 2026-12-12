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
    mid = base + (top - base) * 0.5
    m.beam(neck, "encolure", base, mid + (top - base) * 0.05, (9.8, 10.6), "fur", pal="cheval_cou", extra=1.0)
    m.beam(neck, "encolure_col", mid, top, (7.6, 8.4), "fur", pal="cheval_cou", extra=0.6)
    m.beam(neck, "gorge", base + (0, 4.6, -3.8), top + (0, -5.6, -2.0), (7.4, 3.0), "fur", pal="cheval_cou")
    # crinière : grandes plaques grises en gradins, de la nuque au garrot
    nb = 8
    for i in range(nb - 1):  # la dernière plaque, au garrot, gênerait les jambes du cavalier
        t = i / (nb - 1.0)
        p = np.array([0, 46.6 - 12.4 * t, -17.6 + 5.8 * t])
        h = 4.8 - 1.2 * t
        dz = 5.6 - 3.2 * t
        r = (-30 + 12 * t, 0, 0)
        m.cbox(neck, "criniere", p + (0, 0, 2.4 - 0.6 * t), (6.4 + 2.0 * t, h, dz), "acier_sombre", rot=r,
               border=("fer", 1))
        m.cbox(neck, "criniere_meche", p + (0, -h * 0.35, 2.4 - 0.6 * t + dz / 2 - 0.3), (5.2 + 1.8 * t, h * 0.55, 1.4), "fer",
               rot=r)
    # ------------------------------------------------------------------ tête fine (dessinée à l'horizontale, puis inclinée)
    # Repères : front de 9 px (60 % du corps), chanfrein de 11,6 px, museau de 6 px qui s'affine, ganache arrondie ;
    # tête à peu près aussi longue que l'encolure est haute.
    head = m.bone("head", neck, (0, 45.4, -20.6))
    m.box(head, "crane", (-4.0, 41.0, -24.4), (4.0, 46.4, -20.4), "fur", pal="cheval_cou")
    m.box(head, "joue", (-4.3, 37.0, -27.4), (4.3, 42.0, -20.6), "fur", pal="cheval_cou")
    m.box(head, "ganache", (-4.0, 36.0, -25.8), (4.0, 37.2, -21.2), "fur", pal="cheval_cou", bias=0.1)
    # chanfrein d'acier bruni : plaque du front, puis du nez, plus étroite ; filet doré peint sur le bord
    m.box(head, "chanfrein", (-4.5, 42.4, -27.6), (4.5, 47.0, -20.6), "acier", rust=0.06, border=("laiton", 1))
    m.box(head, "chanfrein_nez", (-3.4, 41.4, -32.2), (3.4, 45.8, -27.4), "acier", rust=0.06, border=("laiton", 1))
    # museau de cuir brun, plus étroit que le front, qui s'affine vers le bout
    m.box(head, "museau", (-3.0, 36.4, -35.6), (3.0, 41.6, -27.0), "fur", pal="museau_bois", cell=2)
    m.box(head, "museau_bout", (-2.75, 36.2, -37.6), (2.75, 40.8, -35.4), "fur", pal="museau_bois", cell=2)
    m.box(head, "machoire", (-2.6, 35.2, -36.8), (2.6, 36.6, -26.0), "fur", pal="cheval_cou")
    m.box(head, "bouche", (-2.8, 36.3, -37.7), (2.8, 36.7, -32.0), "noir")
    m.box(head, "naseau_l", (-2.3, 39.0, -37.75), (-1.3, 40.0, -37.55), "noir")
    m.box(head, "naseau_r", (1.3, 39.0, -37.75), (2.3, 40.0, -37.55), "noir")
    # petites oreilles pointues dressées
    for s, k in SIDES:
        o = (s * 2.6, 46.8, -22.0)
        ear = m.bone("ear_" + k, head, o)
        m.box(ear, "oreille_" + k, (s * 1.8, 46.6, -22.8), (s * 3.4, 49.8, -21.4), "acier", rot=(0, 0, s * -6), origin=o)
        m.box(ear, "oreille_pointe_" + k, (s * 2.2, 49.7, -22.5), (s * 3.0, 50.9, -21.7), "acier", rot=(0, 0, s * -6), origin=o)
        m.box(ear, "oreille_creux_" + k, (s * 2.2, 47.0, -22.95), (s * 3.0, 49.2, -22.75), "noir", rot=(0, 0, s * -6), origin=o)
    # lucarne frontale : petit verre orange, cadre doré fin
    g0 = m.bone("glow_0", head, (0, 47.1, -24.6))
    m.box(g0, "glow_front", (-1.1, 47.0, -26.0), (1.1, 47.3, -23.2), "lueur")
    for (a, b) in (((-1.6, 46.9, -26.5), (1.6, 47.4, -26.0)), ((-1.6, 46.9, -23.2), (1.6, 47.4, -22.7)),
                   ((-1.6, 46.9, -26.0), (-1.1, 47.4, -23.2)), ((1.1, 46.9, -26.0), (1.6, 47.4, -23.2))):
        m.box(head, "lucarne_cadre", a, b, "laiton")
    # petit œil lumineux (2 × 2 px) dans un fin cercle de laiton
    for s, k in SIDES:
        eye(m, head, "glow_eye_" + k, (s * 4.5, 43.8, -25.0), s, size=(2.0, 2.0), frame=None)
        m.ring(head, "oeil_cercle_" + k, (s * 4.62, 43.8, -25.0), "x", 1.3, 0.55, 0.35, "laiton", n=8)
    # têtière et mors en lanières d'1 px, petits anneaux
    m.box(head, "muserolle", (-3.25, 36.0, -32.6), (3.25, 41.85, -31.6), "cuir")
    m.box(head, "frontal", (-4.75, 42.2, -22.2), (4.75, 47.25, -21.2), "cuir")
    for s, k in SIDES:
        m.beam(head, "montant_" + k, (s * 4.6, 42.4, -21.7), (s * 3.35, 37.4, -32.1), (0.35, 0.9), "cuir")
        m.ring(head, "anneau_" + k, (s * 4.85, 42.6, -21.7), "x", 0.75, 0.35, 0.35, "laiton", n=8)
        m.ring(head, "mors_" + k, (s * 3.3, 36.6, -33.4), "x", 0.85, 0.4, 0.35, "laiton", n=8)
        m.beam(head, "rene_" + k, (s * 3.3, 35.8, -33.4), (s * 3.1, 34.6, -29.6), 0.4, "laiton")
        m.beam(head, "rene_" + k, (s * 3.1, 34.6, -29.6), (s * 3.0, 35.6, -26.0), 0.4, "laiton")
    m.scale_bone(head, 1.08)
    # port de tête classique : nez 31° sous l'horizontale une fois l'encolure redressée (−44 + 13)
    m.rotate_bone(head, (-44, 0, 0))
    m.rotate_bone(neck, (13, 0, 0), about=(0, 34.0, -11.5))
    # la tête au bout de l'encolure, qui s'affine en montant (gorge)
    m.translate_bone(head, (0, 2.6, -2.4))
    m.beam(neck, "encolure_haut", (0, 40.0, -18.0), (0, 47.6, -20.6), (6.8, 7.2), "fur", pal="cheval_cou")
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
